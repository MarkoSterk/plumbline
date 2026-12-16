import { Api } from "./api.js";
import { Notices } from "./notices.js";
import { TestSandbox } from "./test_sandbox.js";

/** Sends a draft, for the editor and the runner alike. */
export class Exchange {
  /** The server runs Python tests; JavaScript tests run here, in a sandbox. */
  static async send(data) {
    const result = await Api.post("exchanges", data);
    const { tests } = data.draft;
    if (result.response && tests?.enabled && tests.language === "javascript" && tests.javascript.trim()) {
      result.tests = await TestSandbox.run(tests.javascript, result);
      if (result.history_id) await Notices.attempt(() => Api.put(`history/${result.history_id}/tests`, result.tests));
    }
    return result;
  }

  /** The results of checks and of test code. */
  static checks(result) { return [...result.checks, ...(result.tests?.results ?? [])]; }
}
