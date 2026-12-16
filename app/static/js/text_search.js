/** Finds text in an element and marks it there. */
export class TextSearch {
  static LIMIT = 1000;

  constructor(view) {
    this.view = view;
    this.ranges = [];
  }

  /** Returns how many places have the text. */
  find(text) {
    this.ranges = TextSearch.ranges(this.view, text);
    TextSearch.mark(this.ranges, []);
    return this.ranges.length;
  }

  show(index) {
    const { view, ranges } = this;
    TextSearch.mark(ranges, [ranges[index]]);
    const place = ranges[index].getBoundingClientRect();
    const frame = view.getBoundingClientRect();
    if (place.top < frame.top || place.bottom > frame.bottom) view.scrollTop += place.top - frame.top - frame.height / 3;
  }

  static mark(ranges, current) {
    if (!window.Highlight) return;
    CSS.highlights.set("found", new Highlight(...ranges));
    CSS.highlights.set("found-now", new Highlight(...current));
  }

  static ranges(element, text) {
    const ranges = [];
    const needle = text.toLowerCase();
    const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
    while (needle && ranges.length < TextSearch.LIMIT && walker.nextNode()) {
      const hay = walker.currentNode.data.toLowerCase();
      for (let at = hay.indexOf(needle); at >= 0 && ranges.length < TextSearch.LIMIT; at = hay.indexOf(needle, at + needle.length)) {
        const range = new Range();
        range.setStart(walker.currentNode, Math.min(at, walker.currentNode.length));
        range.setEnd(walker.currentNode, Math.min(at + needle.length, walker.currentNode.length));
        ranges.push(range);
      }
    }
    return ranges;
  }
}
