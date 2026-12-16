/**
 * The items of a structured text, in the order they are in it, and which of
 * them are open. Subclasses fill in the items and say how each one looks.
 */
export class Outline {
  /** Levels are opened at first while no more lines than this are needed. */
  static FIRST_LINES = 200;

  /**
   * Called once the subclass has set `count` and, for each item, its
   * `parents`, its `sizes` (how many items are directly in it) and its
   * `afters` (the next item that is not inside it). Item 0 holds all others.
   */
  begin() {
    this.open = new Uint8Array(this.count);
    /** The items to show: those inside closed ones are left out. */
    this.lines = new Int32Array(this.count);
    this.lineCount = 0;
    this.open[0] = 1;
    this.arrange();
    for (;;) {
      const closed = this.lines.slice(0, this.lineCount).filter((item) => !this.open[item] && this.sizes[item]);
      const added = closed.reduce((sum, item) => sum + this.sizes[item], 0);
      if (!added || this.lineCount + added > Outline.FIRST_LINES) return;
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

  /** Opens or closes an item and everything inside it. The outermost one stays open. */
  toggleAll(item, open) {
    this.open.fill(open ? 1 : 0, item, this.afters[item]);
    this.open[0] = 1;
    this.arrange();
  }

  /** Opens what an item is in, so that it has a line. */
  reveal(item) {
    let changed = false;
    for (let parent = this.parents[item]; parent >= 0; parent = this.parents[parent]) {
      changed ||= !this.open[parent];
      this.open[parent] = 1;
    }
    if (changed) this.arrange();
  }

  level(item) {
    let level = 0;
    for (let parent = this.parents[item]; parent >= 0; parent = this.parents[parent]) level += 1;
    return level;
  }

  /** The line an item is on, or the one of the closed item it is in. */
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

  /** The items that show the text, at most `limit`. */
  find(text, limit) {
    const needle = text.toLowerCase();
    const found = [];
    for (let item = 1; needle && item < this.count && found.length < limit; item += 1) {
      if (this.parts(item).some(([kind, part]) => !Outline.SILENT.has(kind) && part.toLowerCase().includes(needle))) found.push(item);
    }
    return found;
  }

  /** Kinds of parts that are only there for reading along, so they are not searched. */
  static SILENT = new Set(["index", "sign"]);

  /** What the line of an item says, as [kind, text] pairs. */
  parts(item) { throw new Error(`No parts for ${item}`); }

  /** The kind of an item, and the symbol in front of it: empty for a square. */
  mark(item) { throw new Error(`No mark for ${item}`); }

  /** An item as text for the clipboard. */
  copy(item) { throw new Error(`No copy of ${item}`); }

  /** The name of an item, or null when it has none. */
  name(item) { throw new Error(`No name for ${item}`); }
}
