/**
 * The values in a JSON text, in the order they are in it, and which of them
 * are open. Only places in the text are stored, in number arrays, so that
 * large responses stay quick and every value looks exactly as it was sent.
 */
export class JsonOutline {
  /** Levels are opened at first while no more lines than this are needed. */
  static FIRST_LINES = 200;

  /** `text` must be valid JSON. */
  constructor(text) {
    this.text = text;
    this.count = 0;
    this.reserve(1024);
    this.read();
    this.open = new Uint8Array(this.count);
    /** The values to show, as their numbers: those inside closed ones are left out. */
    this.lines = new Int32Array(this.count);
    this.lineCount = 0;
    this.openFirst();
  }

  reserve(size) {
    // starts, ends: the place of the value. names: the place of its name, or
    // -1 - index in an array. afters: the next value that is not inside it.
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

  /** "object", "array", "string", "number", "boolean" or "null". */
  kind(item) {
    return { "{": "object", "[": "array", '"': "string", t: "boolean", f: "boolean", n: "null" }[this.text[this.starts[item]]] ?? "number";
  }

  holds(item) { return "{[".includes(this.text[this.starts[item]]); }

  level(item) {
    let level = 0;
    for (let parent = this.parents[item]; parent >= 0; parent = this.parents[parent]) level += 1;
    return level;
  }

  name(item) {
    const at = this.names[item];
    if (item === 0) return "JSON";
    return at < 0 ? String(-1 - at) : JSON.parse(this.text.slice(at, this.skip(at)));
  }

  source(item) { return this.text.slice(this.starts[item], this.ends[item]); }

  /** A single value as it was sent, with escaped letters such as \u0161 made readable. */
  value(item) {
    const source = this.source(item);
    return source.includes("\\") ? JSON.stringify(JSON.parse(source)) : source;
  }

  openFirst() {
    this.open[0] = 1;
    this.arrange();
    for (;;) {
      const closed = this.lines.slice(0, this.lineCount).filter((item) => !this.open[item] && this.sizes[item]);
      const added = closed.reduce((sum, item) => sum + this.sizes[item], 0);
      if (!added || this.lineCount + added > JsonOutline.FIRST_LINES) return;
      for (const item of closed) this.open[item] = 1;
      this.arrange();
    }
  }

  /** Lists the lines again after something was opened or closed. */
  arrange() {
    let line = 0;
    for (let item = 0; item < this.count; item = this.open[item] ? item + 1 : this.afters[item]) {
      this.lines[line] = item;
      line += 1;
    }
    this.lineCount = line;
  }

  toggle(item, open = !this.open[item]) {
    this.open[item] = open ? 1 : 0;
    this.arrange();
  }

  /** Opens or closes a value and everything inside it. The outermost one stays open. */
  toggleAll(item, open) {
    this.open.fill(open ? 1 : 0, item, this.afters[item]);
    this.open[0] = 1;
    this.arrange();
  }

  /** Opens what a value is in, so that it has a line. */
  reveal(item) {
    let changed = false;
    for (let parent = this.parents[item]; parent >= 0; parent = this.parents[parent]) {
      changed ||= !this.open[parent];
      this.open[parent] = 1;
    }
    if (changed) this.arrange();
  }

  /** The line a value is on, or the one of the closed value it is in. */
  line(item) {
    let low = 0;
    let high = this.lineCount - 1;
    while (low < high) {
      const middle = (low + high + 1) >> 1;
      if (this.lines[middle] <= item) low = middle;
      else high = middle - 1;
    }
    return low;
  }

  /** The values whose name or content has the text, at most `limit`. */
  find(text, limit) {
    const needle = text.toLowerCase();
    const found = [];
    for (let item = 1; needle && item < this.count && found.length < limit; item += 1) {
      if ((this.names[item] >= 0 && this.name(item).toLowerCase().includes(needle))
        || (!this.holds(item) && this.value(item).toLowerCase().includes(needle))) found.push(item);
    }
    return found;
  }
}
