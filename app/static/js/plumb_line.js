import { Dom } from "./dom.js";

/**
 * The line between request and response. At rest the bob hangs still, while a
 * request runs it swings, and afterwards the line is divided by where time went.
 */
export class PlumbLine {
  static PHASES = [["connect", "connect"], ["tls", "TLS"], ["send", "send"], ["wait", "wait"], ["download", "read"]];

  constructor() {
    this.line = Dom.h("div", { class: "line" });
    this.total = Dom.h("div", { class: "line-total" });
    const bob = Dom.svg("svg", { viewBox: "0 0 20 34", class: "bob", "aria-hidden": "true" },
      Dom.svg("path", { d: "M10 0v7" }), Dom.svg("path", { d: "M3 7h14l-2 14-5 12-5-12z" }));
    this.element = Dom.h("div", { class: "plumb" }, Dom.h("div", { class: "pendulum" }, this.line, bob), this.total);
    this.rest();
  }

  rest() {
    this.element.className = "plumb";
    this.line.replaceChildren(Dom.h("div", { class: "phase idle" }));
    this.total.textContent = "";
  }

  swing() {
    this.rest();
    this.element.classList.add("swinging");
  }

  show(result) {
    this.rest();
    this.total.textContent = Dom.formatMs(result.duration_ms);
    if (result.error) this.element.classList.add("broken");
    const phases = PlumbLine.PHASES.filter(([key]) => result.timing[key] > 0);
    if (!phases.length) return;
    this.line.replaceChildren(...phases.map(([key, label]) => {
      const ms = result.timing[key];
      const segment = Dom.h("div", { class: `phase ${key}`, title: `${label}: ${Dom.formatMs(ms)}` },
        Dom.h("span", {}, label, Dom.h("b", {}, Dom.formatMs(ms))));
      segment.style.flexGrow = String(Math.sqrt(ms));
      return segment;
    }));
  }
}
