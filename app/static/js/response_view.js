import { BodyTree } from "./body_tree.js";
import { Dom } from "./dom.js";
import { Exchange } from "./exchange.js";
import { JsonOutline } from "./json_outline.js";
import { JsonView } from "./json_view.js";
import { Notices } from "./notices.js";
import { Store } from "./store.js";
import { TextSearch } from "./text_search.js";
import { XmlOutline } from "./xml_outline.js";

/** Everything about the response of one request. */
export class ResponseView {
  constructor() {
    this.section = "body";
    this.look = null; // Until one is chosen, the first that fits the response.
    this.element = Dom.h("section", { class: "response", "aria-label": "Response" });
    this.clear();
  }

  clear() {
    this.result = null;
    this.element.replaceChildren(Dom.h("div", { class: "blank-state" },
      Dom.h("p", {}, "Send the request to see its response here."),
      Dom.h("p", { class: "hint" }, /Mac|iP/.test(navigator.platform) ? "⌘ Return sends, ⌘ S saves." : "Ctrl+Enter sends, Ctrl+S saves.")));
  }

  waiting(cancel) {
    this.element.replaceChildren(Dom.h("div", { class: "blank-state" },
      Dom.h("p", {}, "Waiting for the response…"), Dom.button("Cancel", cancel)));
  }

  show(result) {
    this.result = result;
    const outline = result.response && ResponseView.outline(result.response);
    this.tree = outline ? new BodyTree(outline) : null;
    // Each new tree opens the way the "Expand/Collapse all" box was last left.
    if (outline) outline.toggleAll(0, Store.recall("tree-expanded", true));
    if (result.error) this.section = this.section === "sent" ? "sent" : "body";
    this.draw();
  }

  static type(response) { return response.content_type.split(";")[0].trim().toLowerCase(); }

  /** The structure of a JSON or XML body; null when it has none. */
  static outline(response) {
    const { body } = response;
    if (response.body_encoding !== "text") return null;
    return JsonOutline.of(body) ?? (XmlOutline.isXml(ResponseView.type(response), body) ? XmlOutline.of(body) : null);
  }

  statusLine() {
    const { response, error } = this.result;
    if (error) return Dom.h("div", { class: "status failed" }, Dom.h("strong", {}, { cancelled: "Cancelled", timeout: "Timed out" }[error.kind] ?? "Not sent"));
    const group = response.status >= 400 ? "failed" : response.status >= 300 ? "moved" : "fine";
    return Dom.h("div", { class: `status ${group}` },
      Dom.h("strong", {}, `${response.status} ${response.reason}`),
      Dom.h("span", {}, Dom.formatMs(this.result.duration_ms)),
      Dom.h("span", { title: `${response.wire_size} bytes received, ${response.size} bytes after decoding` }, Dom.formatBytes(response.size)),
      Dom.h("span", {}, response.http_version));
  }

  draw() {
    const { response, captured, unresolved } = this.result;
    const checks = Exchange.checks(this.result);
    const passed = checks.filter((check) => check.passed).length;
    const sections = [
      ["body", this.result.error ? "Error" : "Body"],
      ...(response ? [["headers", `Headers ${response.headers.length}`]] : []),
      ...(checks.length || captured.length ? [["checks", checks.length ? `Checks ${passed}/${checks.length}` : "Captured"]] : []),
      ["sent", "Sent"],
    ];
    if (!sections.some(([key]) => key === this.section)) this.section = "body";
    const content = { body: () => this.body(), headers: () => this.headers(response.headers), checks: () => this.checks(), sent: () => this.sent() }[this.section]();
    Dom.fill(this.element,
      this.statusLine(),
      unresolved.length > 0 && Dom.h("p", { class: "warning" }, `Sent without a value for ${unresolved.map((name) => `{{${name}}}`).join(", ")}.`),
      Dom.h("div", { class: "section-tabs", role: "tablist" }, sections.map(([key, label]) => Dom.h("button", {
        type: "button", role: "tab", "aria-selected": String(key === this.section),
        class: key === "checks" && passed < checks.length ? "has-failures" : "",
        onclick: () => { this.section = key; this.draw(); },
      }, label))),
      content,
    );
  }

  bytes() {
    const { response } = this.result;
    if (response.body_encoding === "text") return new TextEncoder().encode(response.body);
    return Uint8Array.from(atob(response.body), (char) => char.charCodeAt(0));
  }

  body() {
    const { error, response } = this.result;
    if (error) {
      return Dom.h("div", { class: "fill padded" }, Dom.h("p", { class: "error-message" }, error.message),
        error.detail && Dom.h("pre", { class: "detail" }, error.detail));
    }
    const type = ResponseView.type(response);
    const isText = response.body_encoding === "text";
    const isImage = type.startsWith("image/");
    const canPreview = isImage || type === "text/html";
    const looks = [...(isText ? [...(this.tree ? [["tree", "Tree"]] : []), ["pretty", "Pretty"], ["raw", "Raw"]] : []), ...(canPreview ? [["preview", "Preview"]] : [])];
    const look = looks.some(([key]) => key === this.look) ? this.look : looks[0]?.[0];

    // The tree is kept, so that what was opened stays open while looking elsewhere.
    const view = look === "tree" ? this.tree.element : Dom.h("div", { class: "fill scroll", tabIndex: 0, "aria-label": "Response body" });
    if (look === "tree") this.tree.find("");
    else if (!response.size) view.append(Dom.h("p", { class: "empty" }, "The response has no body."));
    else if (look === "preview") view.append(this.preview(type, isImage));
    else if (isText) view.append(look === "pretty" ? JsonView.render(response.body) : Dom.h("pre", { class: "text" }, response.body));
    else view.append(Dom.h("p", { class: "empty" }, `Binary data (${type || "no type"}, ${Dom.formatBytes(response.size)}). Save it to a file to open it.`));

    return Dom.h("div", { class: "fill" },
      Dom.h("div", { class: "toolbar" },
        looks.length > 1 && Dom.select(looks, look, (value) => { this.look = value; this.draw(); }, { "aria-label": "Show as" }),
        Dom.h("span", { class: "type-name" }, type),
        isText && look !== "preview" && response.size > 0 && this.finder(look === "tree" ? this.tree : new TextSearch(view)),
        Dom.h("span", { class: "spacer" }),
        look === "tree" && this.expander(),
        isText && Dom.button("Copy", () => Notices.attempt(async () => {
          await navigator.clipboard.writeText(response.body);
          Notices.show("Copied the response body.");
        }), { class: "button quiet" }),
        Dom.button("Save", () => this.save(type), { class: "button quiet" })),
      response.truncated && Dom.h("p", { class: "warning" }, "Only the first part of the body is shown."),
      view);
  }

  /** Opens or closes the whole tree; its text says what a click does next. */
  expander() {
    const label = (expanded) => (expanded ? "Collapse All" : "Expand All");
    let expanded = Store.recall("tree-expanded", true);
    const button = Dom.button(label(expanded), () => {
      expanded = !expanded;
      Store.remember("tree-expanded", expanded);
      button.textContent = label(expanded);
      this.tree.toggleAll(expanded);
    }, { class: "button quiet" });
    return button;
  }

  preview(type, isImage) {
    if (isImage) {
      const url = URL.createObjectURL(new Blob([this.bytes()], { type }));
      return Dom.h("img", { class: "preview-image", src: url, alt: "The image in the response", onload: () => URL.revokeObjectURL(url) });
    }
    // An empty sandbox: the page cannot run scripts or reach this one.
    return Dom.h("iframe", { class: "preview-page", sandbox: "", srcdoc: this.result.response.body, title: "Preview of the page" });
  }

  save(type) {
    const { response } = this.result;
    const path = response.url.split(/[?#]/)[0].split("/").slice(3).filter(Boolean).pop() ?? "response";
    const suffix = { "application/json": ".json", "text/html": ".html", "text/plain": ".txt", "application/xml": ".xml", "text/csv": ".csv", "image/png": ".png", "image/jpeg": ".jpg", "application/pdf": ".pdf" }[type] ?? "";
    const url = URL.createObjectURL(new Blob([this.bytes()], { type: "application/octet-stream" }));
    Dom.h("a", { href: url, download: /\.\w+$/.test(path) ? path : path + suffix }).click();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  }

  /** Finds text in the shown body; Return goes to the next match. */
  finder(target) {
    const count = Dom.h("span", { class: "hint", "aria-live": "polite" });
    let total = 0;
    let current = 0;
    const show = () => {
      target.show(current);
      count.textContent = `${current + 1} of ${total}${total === TextSearch.LIMIT ? "+" : ""}`;
    };
    const search = (text) => {
      total = target.find(text);
      current = 0;
      count.textContent = text && !total ? "Not found" : "";
      if (total) show();
    };
    const input = Dom.textInput("", search, {
      type: "search", placeholder: "Find", "aria-label": "Find in the body", class: "find",
      onkeydown: (event) => {
        if (event.key !== "Enter" || event.metaKey || event.ctrlKey || !total) return;
        current = (current + (event.shiftKey ? total - 1 : 1)) % total;
        show();
      },
    });
    return Dom.h("span", { class: "finder" }, input, count);
  }

  headers(headers) {
    return Dom.h("div", { class: "fill scroll", tabIndex: 0 }, Dom.h("dl", { class: "header-list" },
      headers.flatMap((header) => [Dom.h("dt", {}, header.name), Dom.h("dd", {}, header.value)])));
  }

  checks() {
    const { checks, captured, tests } = this.result;
    const list = (items, prefix) => Dom.h("ul", { class: "check-list" }, items.map((check) => Dom.h("li", { class: check.passed ? "passed" : "not-passed" },
      Dom.h("b", {}, check.passed ? "Pass" : "Fail"), Dom.h("span", {}, check.label),
      !check.passed && Dom.h("span", { class: "actual" }, `${prefix}${check.actual}`))));
    return Dom.h("div", { class: "fill scroll padded" },
      checks.length > 0 && list(checks, "Got: "),
      tests && Dom.h("h3", {}, "Tests"),
      tests && list(tests.results, ""),
      tests?.output && Dom.h("pre", { class: "detail" }, tests.output),
      captured.length > 0 && Dom.h("h3", {}, "Captured values"),
      Dom.h("ul", { class: "check-list" }, captured.map((item) => Dom.h("li", { class: item.error ? "not-passed" : "passed" },
        Dom.h("b", {}, item.error ? "Fail" : "Set"), Dom.h("span", {}, `${item.variable} (${item.scope})`),
        Dom.h("span", { class: "actual" }, item.error || item.value)))));
  }

  sent() {
    const { sent, response } = this.result;
    return Dom.h("div", { class: "fill scroll" },
      Dom.h("p", { class: "sent-line" }, Dom.h("b", {}, sent.method), ` ${sent.url}`),
      response?.redirects.length > 0 && Dom.h("ol", { class: "redirects" },
        response.redirects.map((hop) => Dom.h("li", {}, `${hop.status} at ${hop.url}`)), Dom.h("li", {}, `${response.status} at ${response.url}`)),
      this.headers(sent.headers).firstChild,
      sent.body && Dom.h("pre", { class: "text" }, sent.body));
  }
}
