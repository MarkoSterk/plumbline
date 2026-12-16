import { Dom } from "./dom.js";

/** The test code of a request. */
export class TestsForm {
  static LANGUAGES = [["python", "Python"], ["javascript", "JavaScript"]];

  static EXAMPLES = {
    python: 'with test("The order is paid"):\n    order = response.json()\n    assert order["state"] == "paid"\n    assert response.headers["content-type"] == "application/json"',
    javascript: 'test("The order is paid", () => {\n  const order = response.json();\n  assert.equal(order.state, "paid");\n  assert(response.time < 500, "Too slow");\n});',
  };

  static HINTS = {
    python: "response has status, headers, text, json(), time (ms), size and url. What you print is shown with the results. Python code runs on this computer with your rights, so only run code you trust.",
    javascript: "response has status, headers.get(name), text, json(), time (ms), size and url. console.log is shown with the results. The code runs in a sandbox without access to the network or your files.",
  };

  constructor(tests, onchange) {
    Object.assign(this, { tests, onchange });
    this.element = Dom.h("div", { class: "fill" });
    this.draw();
  }

  draw() {
    const { tests } = this;
    const { language } = tests;
    Dom.fill(this.element,
      Dom.h("div", { class: "toolbar" },
        Dom.select(TestsForm.LANGUAGES, language, (value) => { tests.language = value; this.onchange(); this.draw(); }, { "aria-label": "Language" }),
        Dom.checkbox("Run after every send", tests.enabled, (value) => { tests.enabled = value; this.onchange(); })),
      Dom.code(tests[language], (value) => { tests[language] = value; this.onchange(); }, { "aria-label": "Test code", placeholder: TestsForm.EXAMPLES[language] }),
      Dom.h("p", { class: "hint padded" }, TestsForm.HINTS[language]));
  }
}
