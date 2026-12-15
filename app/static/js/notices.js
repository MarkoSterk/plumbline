import { Dom } from "./dom.js";

/** Short messages in the corner of the window. */
export class Notices {
  static show(message, kind = "info") {
    const note = Dom.h("div", { class: `notice ${kind}` }, Dom.h("span", {}, message),
      Dom.iconButton("×", "Dismiss", () => note.remove()));
    document.getElementById("notices").append(note);
    setTimeout(() => note.remove(), kind === "error" ? 9000 : 3500);
  }

  /** Runs an action and shows its error, if any. Returns undefined then. */
  static async attempt(action) {
    try {
      return await action();
    } catch (error) {
      console.error(error);
      Notices.show(error.message, "error");
      return undefined;
    }
  }
}
