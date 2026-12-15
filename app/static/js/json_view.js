import { Dom } from "./dom.js";

/** Indented, coloured JSON; any other text stays as it is. */
export class JsonView {
  /** Longer texts are shown without colours to stay quick. */
  static COLOUR_LIMIT = 400_000;

  static TOKEN = /("(?:[^"\\]|\\.)*")(\s*:)?|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|\btrue\b|\bfalse\b|\bnull\b/g;

  static render(text) {
    const pre = Dom.h("pre", { class: "text" });
    const pretty = JsonView.indent(text);
    if (pretty === null || pretty.length > JsonView.COLOUR_LIMIT) {
      pre.textContent = pretty ?? text;
      return pre;
    }
    let end = 0;
    for (const match of pretty.matchAll(JsonView.TOKEN)) {
      pre.append(pretty.slice(end, match.index));
      const kind = match[2] !== undefined ? "name" : match[1] ? "string" : "literal";
      pre.append(Dom.h("span", { class: `json-${kind}` }, match[1] ?? match[0]), match[2] ?? "");
      end = match.index + match[0].length;
    }
    pre.append(pretty.slice(end));
    return pre;
  }

  /**
   * Indents without converting values, so that large numbers and repeated
   * names look exactly as the server sent them. Null when it is not JSON.
   */
  static indent(text) {
    try {
      if (typeof JSON.parse(text) !== "object") return null;
    } catch {
      return null;
    }
    let depth = 0;
    const line = () => `\n${"  ".repeat(depth)}`;
    const tokens = text.match(/"(?:[^"\\]|\\.)*"|[{}[\],:]|[^\s{}[\],:"]+/g);
    let out = "";
    tokens.forEach((token, index) => {
      if (token === "{" || token === "[") {
        depth += 1;
        out += token + (/[}\]]/.test(tokens[index + 1][0]) ? "" : line());
      } else if (token === "}" || token === "]") {
        depth -= 1;
        out += (/^[{[]$/.test(tokens[index - 1]) ? "" : line()) + token;
      } else if (token === ",") out += token + line();
      else out += token === ":" ? ": " : token;
    });
    return out;
  }
}
