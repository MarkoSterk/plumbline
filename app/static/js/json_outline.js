import { Outline } from "./outline.js";

/**
 * The values in a JSON text. Only places in the text are stored, in number
 * arrays, so that large responses stay quick and every value looks exactly
 * as it was sent.
 */
export class JsonOutline extends Outline {
  static KINDS = { "{": "object", "[": "array", '"': "string", t: "boolean", f: "boolean", n: "null" };
  static MARKS = { object: "{}", array: "[]" };

  /** The outline of a JSON object or array; null for any other text. */
  static of(text) {
    if (!/^\s*[{[]/.test(text)) return null;
    try {
      JSON.parse(text);
    } catch {
      return null;
    }
    return new JsonOutline(text);
  }

  /** `text` must be valid JSON. */
  constructor(text) {
    super();
    this.text = text;
    this.count = 0;
    this.reserve(1024);
    this.read();
    this.begin();
  }

  reserve(size) {
    // starts, ends: the place of the value. names: the place of its name, or
    // -1 - index in an array.
    for (const key of ["starts", "ends", "names", "parents", "afters", "sizes"]) {
      const longer = new Int32Array(size);
      if (this[key]) longer.set(this[key]);
      this[key] = longer;
    }
  }

  read() {
    const { text } = this;
    let parent = -1;
    let inObject = false;
    let name = -1;
    for (let at = 0; at < text.length;) {
      const char = text[at];
      if (char === "," || char === ":" || char <= " ") at += 1;
      else if (char === "}" || char === "]") {
        at += 1;
        this.ends[parent] = at;
        this.afters[parent] = this.count;
        parent = this.parents[parent];
        inObject = text[this.starts[parent]] === "{";
      } else if (inObject && name < 0) {
        name = at;
        at = this.skip(at);
      } else {
        if (this.count === this.starts.length) this.reserve(this.count * 2);
        const item = this.count;
        this.count += 1;
        this.starts[item] = at;
        this.parents[item] = parent;
        this.names[item] = inObject ? name : -1 - (this.sizes[parent] ?? 0);
        if (parent >= 0) this.sizes[parent] += 1;
        name = -1;
        if (char === "{" || char === "[") {
          parent = item;
          inObject = char === "{";
          at += 1;
        } else {
          at = this.skip(at);
          this.ends[item] = at;
          this.afters[item] = this.count;
        }
      }
    }
  }

  /** The place after the string, number or word that starts at `at`. */
  skip(at) {
    const { text } = this;
    if (text[at] !== '"') {
      while (at < text.length && !(text[at] <= " ") && !",]}".includes(text[at])) at += 1;
      return at;
    }
    for (let end = text.indexOf('"', at + 1); ; end = text.indexOf('"', end + 1)) {
      let slashes = 0;
      while (text[end - 1 - slashes] === "\\") slashes += 1;
      if (slashes % 2 === 0) return end + 1;
    }
  }

  kind(item) { return JsonOutline.KINDS[this.text[this.starts[item]]] ?? "number"; }

  mark(item) {
    const kind = this.kind(item);
    return [kind, JsonOutline.MARKS[kind] ?? ""];
  }

  name(item) {
    const at = this.names[item];
    if (item === 0) return "JSON";
    return at < 0 ? String(-1 - at) : JSON.parse(this.text.slice(at, this.skip(at)));
  }

  source(item) { return this.text.slice(this.starts[item], this.ends[item]); }

  /** A single value as it was sent, with escaped letters such as š made readable. */
  value(item) {
    const source = this.source(item);
    return source.includes("\\") ? JSON.stringify(JSON.parse(source)) : source;
  }

  parts(item) {
    const kind = this.kind(item);
    const name = [this.names[item] < 0 ? "index" : "name", this.name(item)];
    return kind in JsonOutline.MARKS ? [name] : [name, ["sign", ": "], [kind, this.value(item)]];
  }

  copy(item) { return this.kind(item) === "string" ? JSON.parse(this.source(item)) : this.source(item); }
}
