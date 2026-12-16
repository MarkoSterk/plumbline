/**
 * Runs JavaScript test code where it can do no harm: in a worker of a frame
 * without an origin, which reaches neither this page nor the network.
 */
export class TestSandbox {
  static TIMEOUT = 10_000;
  static OUTPUT_LIMIT = 20_000;

  /** The program of the worker. It answers with {results, output}. */
  static WORKER = `
    self.onmessage = async ({ data: { code, response } }) => {
      const results = [], lines = [], waiting = [];
      const show = (value) => {
        if (typeof value === "string") return value;
        if (value instanceof Error) return String(value);
        try { return JSON.stringify(value) ?? String(value); } catch { return String(value); }
      };
      const print = (...values) => { lines.push(values.map(show).join(" ")); };
      self.console = { log: print, info: print, warn: print, error: print, debug: print };
      const headers = new Headers(response.headers);
      const seen = {
        status: response.status, reason: response.reason, url: response.url, headers,
        text: response.text, size: response.size, time: response.time, json: () => JSON.parse(response.text),
      };
      const assert = (condition, message = "The condition is not true") => { if (!condition) throw new Error(message); };
      assert.equal = (actual, expected, message) => assert(show(actual) === show(expected), message ?? "Expected " + show(expected) + ", got " + show(actual));
      const add = (label, error) => results.push({ label, passed: error === undefined, actual: error === undefined ? "" : show(error instanceof Error && error.name === "Error" ? error.message : error ?? "Failed") });
      const test = (name, check) => {
        const run = (async () => { try { await check(); add(String(name)); } catch (error) { add(String(name), error ?? "Failed"); } })();
        waiting.push(run);
        return run;
      };
      try {
        const AsyncFunction = (async () => {}).constructor;
        await new AsyncFunction("response", "test", "assert", code)(seen, test, assert);
      } catch (error) { add("Test code", error ?? "Failed"); }
      for (let index = 0; index < waiting.length; index += 1) await waiting[index];
      if (!results.length) add("Test code");
      self.postMessage({ results, output: lines.join("\\n") });
    };`;

  static page() {
    const program = JSON.stringify(TestSandbox.WORKER).replaceAll("<", "\\u003c");
    return `<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' blob:; worker-src blob:">
      <script>
        onmessage = ({ data }) => {
          const worker = new Worker(URL.createObjectURL(new Blob([${program}], { type: "text/javascript" })));
          worker.onmessage = (event) => parent.postMessage(event.data, "*");
          worker.onerror = (event) => parent.postMessage({ results: [{ label: "Test code", passed: false, actual: event.message || "The code could not be run" }], output: "" }, "*");
          worker.postMessage(data);
        };
      </script>`;
  }

  static failed(message) {
    return { results: [{ label: "Test code", passed: false, actual: message }], output: "" };
  }

  static run(code, result) {
    const { response } = result;
    const seen = {
      status: response.status, reason: response.reason, url: response.url,
      headers: response.headers.map(({ name, value }) => [name, value]),
      text: response.body_encoding === "text" ? response.body : "", size: response.size, time: result.duration_ms,
    };
    return new Promise((resolve) => {
      const frame = document.createElement("iframe");
      const finish = (report) => {
        clearTimeout(timer);
        window.removeEventListener("message", receive);
        frame.remove(); // Ends the worker too, even in an endless loop.
        resolve(report);
      };
      const receive = (event) => { if (event.source === frame.contentWindow) finish(TestSandbox.clean(event.data)); };
      const timer = setTimeout(() => finish(TestSandbox.failed(`Stopped after ${TestSandbox.TIMEOUT / 1000} seconds.`)), TestSandbox.TIMEOUT);
      window.addEventListener("message", receive);
      frame.sandbox = "allow-scripts";
      frame.hidden = true;
      frame.srcdoc = TestSandbox.page();
      frame.onload = () => frame.contentWindow.postMessage({ code, response: seen }, "*");
      document.body.append(frame);
    });
  }

  /** The code can send anything, so only the expected parts are taken. */
  static clean(report) {
    const results = Array.isArray(report?.results) ? report.results : [];
    return {
      results: results.map((item) => ({ label: String(item?.label), passed: item?.passed === true, actual: String(item?.actual ?? "") })),
      output: String(report?.output ?? "").slice(0, TestSandbox.OUTPUT_LIMIT),
    };
  }
}
