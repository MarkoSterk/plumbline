import { Dialogs } from "./dialogs.js";
import { Dom } from "./dom.js";
import { Notices } from "./notices.js";
import { TextSearch } from "./text_search.js";

/**
 * A response body as a tree whose branches open and close. Only the lines in
 * sight are in the page, so that the size of the response hardly matters.
 */
export class BodyTree {
  /** Of every line, in pixels; the same as in the style sheet. */
  static LINE = 20;
  /** Browsers cannot scroll through much more; longer trees scroll in bigger steps. */
  static TALLEST = 10_000_000;
  /** Longer values are cut off here; "Copy value" copies all of them. */
  static LONGEST = 1000;

  /** `outline` is an Outline of the body. */
  constructor(outline) {
    this.outline = outline;
    this.current = 0;
    this.offset = 0;
    this.needle = "";
    this.found = [];
    this.rows = Dom.h("div", { class: "body-rows" });
    this.canvas = Dom.h("div", { role: "none" }, this.rows);
    this.element = Dom.h("div", {
      class: "fill scroll body-tree", tabIndex: 0, role: "tree", "aria-label": "Response body",
      onscroll: () => this.scrolled(),
      onclick: (event) => this.clicked(event),
      oncontextmenu: (event) => this.menu(event),
      onkeydown: (event) => this.key(event),
    });
    this.element.append(this.canvas);
    this.element.addEventListener("wheel", (event) => this.wheel(event), { passive: false });
    // Also called when the tree comes into the page, where it starts at the top.
    new ResizeObserver(() => this.draw()).observe(this.element);
  }

  get height() { return this.outline.lineCount * BodyTree.LINE; }
  get furthest() { return Math.max(0, this.height - this.element.clientHeight); }

  /** How far the tree moves for each pixel of the scroll bar. */
  get pace() {
    const way = Math.min(this.height, BodyTree.TALLEST) - this.element.clientHeight;
    return this.height > BodyTree.TALLEST ? this.furthest / way : 1;
  }

  scrolled() {
    // Where draw() put the scroll bar itself, the exact place is known already.
    if (Math.abs(this.element.scrollTop - this.placed) < 1) return;
    this.offset = this.element.scrollTop * this.pace;
    this.draw();
  }

  wheel(event) {
    if (this.pace === 1 || !event.deltaY || event.shiftKey || event.ctrlKey) return;
    event.preventDefault();
    this.offset += event.deltaY * (event.deltaMode ? BodyTree.LINE : 1);
    this.draw();
  }

  draw() {
    const { element, outline } = this;
    if (!element.clientHeight) return;
    this.canvas.style.height = `${Math.min(this.height, BodyTree.TALLEST)}px`;
    this.offset = Math.min(Math.max(0, this.offset), this.furthest);
    element.scrollTop = this.offset / this.pace;
    this.placed = element.scrollTop;
    const first = Math.floor(this.offset / BodyTree.LINE);
    const last = Math.min(outline.lineCount, first + Math.ceil(element.clientHeight / BodyTree.LINE) + 1);
    this.rows.style.top = `${this.placed + first * BodyTree.LINE - this.offset}px`;
    this.rows.replaceChildren(...Array.from(outline.lines.subarray(first, last), (item) => this.row(item)));
    const active = this.rows.querySelector(".active");
    if (active) element.setAttribute("aria-activedescendant", active.id);
    else element.removeAttribute("aria-activedescendant");
    this.mark();
  }

  row(item) {
    const { outline } = this;
    const [kind, symbol] = outline.mark(item);
    const size = outline.sizes[item];
    const open = Boolean(outline.open[item]);
    const parts = outline.parts(item);
    return Dom.h("div", {
      class: `body-row${item === this.current ? " active" : ""}`, id: `body-${item}`, "data-item": item, role: "treeitem",
      style: `padding-left: ${8 + outline.level(item) * 18}px`,
      "aria-level": outline.level(item) + 1, "aria-expanded": size ? String(open) : null, "aria-selected": String(item === this.current),
    },
    Dom.h("span", { class: size ? `body-toggle${open ? " open" : ""}` : "body-no-toggle", "aria-hidden": "true" }),
    Dom.h("span", { class: `body-mark ${kind}`, "aria-hidden": "true" }, symbol),
    parts.map(([part, text]) => Dom.h("span", { class: `body-part ${part}` }, BodyTree.cut(text))),
    symbol && Dom.h("span", { class: "body-size" }, size ? `(${size} ${size === 1 ? "item" : "items"})` : "(empty)"));
  }

  static cut(text) {
    return text.length > BodyTree.LONGEST ? `${text.slice(0, BodyTree.LONGEST)}… (${text.length} characters)` : text;
  }

  /** Makes an item the current one and scrolls to it when it is out of sight. */
  go(item, { middle = false } = {}) {
    this.current = item;
    const top = this.outline.line(item) * BodyTree.LINE;
    const { clientHeight } = this.element;
    if (top < this.offset || top + BodyTree.LINE > this.offset + clientHeight) {
      if (middle) this.offset = top - clientHeight / 3;
      else this.offset = top < this.offset ? top : top + BodyTree.LINE - clientHeight;
    }
    this.draw();
  }

  toggle(item, open) {
    if (!this.outline.sizes[item]) return;
    this.outline.toggle(item, open);
    this.go(item);
  }

  toggleAll(open, item = 0) {
    this.outline.toggleAll(item, open);
    this.go(this.outline.lines[this.outline.line(this.current)]);
  }

  item(event) {
    const row = event.target.closest(".body-row");
    return row ? Number(row.dataset.item) : null;
  }

  clicked(event) {
    const item = this.item(event);
    // Drawing again would drop text that was just selected.
    if (item === null || !getSelection().isCollapsed) return;
    this.current = item;
    if (this.outline.sizes[item]) this.toggle(item);
    else this.draw();
  }

  menu(event) {
    // The menu key has no row under it, so it is about the current item.
    const item = this.item(event) ?? (event.button === 2 ? null : this.current);
    if (item === null) return;
    event.preventDefault();
    this.go(item);
    const row = this.rows.querySelector(".active").getBoundingClientRect();
    const place = event.button === 2 ? { left: event.clientX, top: event.clientY, bottom: event.clientY } : row;
    const { outline } = this;
    Dialogs.menu({ getBoundingClientRect: () => place, focus: () => this.element.focus() }, [
      ...(outline.sizes[item] ? [
        ["Expand all inside", () => this.toggleAll(true, item)],
        ["Collapse all inside", () => this.toggleAll(false, item)],
        null,
      ] : []),
      ["Copy value", () => this.copy(outline.copy(item))],
      ...(item && outline.name(item) !== null ? [["Copy name", () => this.copy(outline.name(item))]] : []),
    ]);
  }

  copy(text) {
    this.element.focus();
    return Notices.attempt(async () => {
      await navigator.clipboard.writeText(text);
      Notices.show("Copied.");
    });
  }

  key(event) {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const { outline, current } = this;
    const line = outline.line(current);
    const page = Math.max(1, Math.floor(this.element.clientHeight / BodyTree.LINE) - 1);
    const to = (target) => this.go(outline.lines[Math.min(Math.max(0, target), outline.lineCount - 1)]);
    const closable = outline.sizes[current] > 0;
    const actions = {
      ArrowDown: () => to(line + 1),
      ArrowUp: () => to(line - 1),
      PageDown: () => to(line + page),
      PageUp: () => to(line - page),
      Home: () => to(0),
      End: () => to(outline.lineCount - 1),
      ArrowRight: () => (closable && !outline.open[current] ? this.toggle(current, true) : closable && to(line + 1)),
      ArrowLeft: () => (closable && outline.open[current] ? this.toggle(current, false) : current && this.go(outline.parents[current])),
      Enter: () => this.toggle(current),
      " ": () => this.toggle(current),
    };
    if (!actions[event.key]) return;
    event.preventDefault();
    actions[event.key]();
  }

  /** Searches everything, also what is inside closed branches. */
  find(text) {
    this.needle = text;
    this.found = this.outline.find(text, TextSearch.LIMIT);
    this.mark();
    if (!text) TextSearch.mark([], []);
    return this.found.length;
  }

  show(index) {
    this.outline.reveal(this.found[index]);
    this.go(this.found[index], { middle: true });
  }

  mark() {
    if (!this.needle) return;
    const parts = [...this.rows.querySelectorAll(".body-part:not(.index, .sign)")];
    const ranges = parts.flatMap((part) => TextSearch.ranges(part, this.needle));
    const row = this.rows.querySelector(".active");
    TextSearch.mark(ranges, ranges.filter((range) => row?.contains(range.startContainer)));
  }
}
