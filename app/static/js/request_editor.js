import { Api } from "./api.js";
import { AuthForm } from "./auth_form.js";
import { BodyForm } from "./body_form.js";
import { Dialogs } from "./dialogs.js";
import { Dom } from "./dom.js";
import { Drafts } from "./drafts.js";
import { Exchange } from "./exchange.js";
import { Notices } from "./notices.js";
import { PlumbLine } from "./plumb_line.js";
import { ResponseView } from "./response_view.js";
import { RowTable } from "./row_table.js";
import { TestsForm } from "./tests_form.js";

/** Edits and sends one request. */
export class RequestEditor {
  static METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"];
  static CHOICES = JSON.parse(document.getElementById("choices").textContent);
  static SOURCE_NAMES = { status: "Status", time: "Time (ms)", size: "Size (bytes)", header: "Header", json: "JSON value", body: "Body text" };

  constructor(tab, store, tabs) {
    Object.assign(this, { tab, store, tabs, workspaceId: store.workspaceId });
    this.section = "params";
    this.runId = null;
    this.line = new PlumbLine();
    this.response = new ResponseView();
    this.element = Dom.h("div", { class: "request-editor" });
    this.refresh = () => { this.drawResolved(); this.drawCrumbs(); };
    this.draw();
  }

  get draft() { return this.tab.draft; }

  attached() { this.store.addEventListener("change", this.refresh); this.refresh(); }
  detached() { this.store.removeEventListener("change", this.refresh); }

  context() {
    return {
      draft: this.draft, workspace_id: this.workspaceId, environment_id: this.store.environmentId,
      collection_id: this.tab.collection_id ?? null, folder_id: this.tab.folder_id ?? null,
    };
  }

  changed() {
    this.tabs.changed(this.tab);
    this.drawResolved();
    this.drawSectionTabs();
  }

  draw() {
    const { draft } = this;
    const changed = () => this.changed();
    const methods = Dom.h("datalist", { id: `methods-${this.tab.key}` }, RequestEditor.METHODS.map((value) => Dom.h("option", { value })));
    this.method = Dom.textInput(draft.method, (value) => {
      draft.method = value.trim().toUpperCase() || "GET";
      this.method.className = `method-input ${Dom.methodClass(draft.method)}`;
      changed();
    }, {
      "aria-label": "Method", class: `method-input ${Dom.methodClass(draft.method)}`, maxLength: 20,
      // An empty field makes the browser offer every method, not only the current one.
      onfocus: () => { this.method.placeholder = draft.method; this.method.value = ""; },
      onblur: () => { this.method.value = draft.method; },
    });
    this.method.setAttribute("list", methods.id);
    this.url = Dom.textInput(Drafts.shownUrl(draft), (value) => {
      Drafts.applyUrl(draft, value);
      if (this.section === "params") this.drawSection();
      changed();
    }, {
      "aria-label": "URL", class: "url-input", placeholder: "localhost:8000/items or a cURL command",
      onpaste: (event) => this.pasteCurl(event),
      onkeydown: (event) => { if (event.key === "Enter" && !event.metaKey && !event.ctrlKey) this.send(); },
    });
    this.sendButton = Dom.button("Send", () => (this.runId ? this.cancel() : this.send()), { class: "button primary send-button" });
    this.resolved = Dom.h("p", { class: "resolved" });
    this.crumbs = Dom.h("div", { class: "crumbs" });
    this.sectionTabs = Dom.h("div", { class: "section-tabs", role: "tablist", "aria-label": "Parts of the request" });
    this.sectionBody = Dom.h("div", { class: "fill section-body" });
    this.element.replaceChildren(
      this.crumbs,
      Dom.h("div", { class: "address" }, this.method, methods, this.url, this.sendButton),
      this.resolved,
      Dom.h("div", { class: "split" },
        Dom.h("section", { class: "request", "aria-label": "Request" }, this.sectionTabs, this.sectionBody),
        this.line.element, this.response.element),
    );
    this.drawSectionTabs();
    this.drawSection();
    if (this.tab.result) { this.line.show(this.tab.result); this.response.show(this.tab.result); }
  }

  drawCrumbs() {
    const { tab, store } = this;
    const names = [];
    for (let folder = store.folder(tab.folder_id); folder; folder = store.folder(folder.parent_id)) names.unshift(folder.name);
    const collection = store.collection(tab.collection_id);
    if (collection) names.unshift(collection.name);
    Dom.fill(this.crumbs,
      Dom.h("span", { class: "path" }, names.length ? `${names.join(" / ")} / ` : "Not saved in a collection"),
      names.length > 0 && Dom.h("button", { type: "button", class: "rename", title: "Rename", onclick: () => this.rename() }, tab.name),
      Dom.h("span", { class: "spacer" }),
      Dom.button("Code", () => Dialogs.snippet(this.context()), { class: "button quiet" }),
      Dom.button("Cookies", () => Dialogs.cookies(), { class: "button quiet" }),
      Dom.button("Save", () => this.save(), { class: "button" }),
    );
  }

  drawResolved() {
    const missing = new Set();
    const shown = Drafts.shownUrl(this.draft);
    const url = this.store.resolve(shown, this.tab.collection_id, missing);
    this.resolved.replaceChildren(...(url !== shown ? [url] : []),
      ...(missing.size ? [Dom.h("span", { class: "missing" }, `No value for ${[...missing].join(", ")}`)] : []));
    this.resolved.hidden = !this.resolved.childNodes.length;
  }

  drawSectionTabs() {
    const { draft } = this;
    const count = (rows, key) => rows.filter((row) => row.enabled && (key === undefined || row[key])).length || "";
    const sections = [
      ["params", "Query", count(draft.params, "key")], ["headers", "Headers", count(draft.headers, "key")],
      ["auth", "Credentials", ["none", "inherit"].includes(draft.auth.type) ? "" : "●"],
      ["body", "Body", draft.body.mode === "none" ? "" : "●"],
      ["checks", "Checks", count(draft.checks)],
      ["tests", "Tests", draft.tests.enabled && draft.tests[draft.tests.language].trim() ? "●" : ""],
      ["captures", "Capture", count(draft.captures, "variable")],
      ["options", "Options", ""],
    ];
    this.sectionTabs.replaceChildren(...sections.map(([key, label, mark]) => Dom.h("button", {
      type: "button", role: "tab", "aria-selected": String(key === this.section),
      onclick: () => { this.section = key; this.drawSectionTabs(); this.drawSection(); },
    }, label, mark ? Dom.h("sup", {}, String(mark)) : "")));
  }

  drawSection() {
    const { draft } = this;
    const changed = () => this.changed();
    const content = {
      params: () => RowTable.pairs(draft.params, () => { this.url.value = Drafts.shownUrl(draft); changed(); }, "Query parameters").element,
      headers: () => RowTable.pairs(draft.headers, changed, "Headers").element,
      auth: () => new AuthForm(draft.auth, changed).element,
      body: () => new BodyForm(draft.body, changed).element,
      checks: () => Dom.h("div", {}, this.checksTable().element, Dom.h("p", { class: "hint padded" }, "Checks run after every send and in collection runs. A JSON value is named like data.items[0].id.")),
      captures: () => Dom.h("div", {}, this.capturesTable().element, Dom.h("p", { class: "hint padded" }, "Captured values are stored as variables, for example a token from a login that later requests use as {{token}}.")),
      tests: () => new TestsForm(draft.tests, changed).element,
      options: () => this.options(),
    }[this.section]();
    this.sectionBody.replaceChildren(content);
  }

  sourceColumn() {
    return {
      label: "Of the response", width: "minmax(0, .9fr)",
      render: (row, changed) => {
        const select = Dom.select(RequestEditor.CHOICES.sources.map((key) => [key, RequestEditor.SOURCE_NAMES[key] ?? key]), row.source, (value) => {
          row.source = value;
          select.closest(".row").querySelector(".property").disabled = !["json", "header"].includes(value);
          changed();
        }, { "aria-label": "Part of the response" });
        return select;
      },
    };
  }

  propertyColumn() {
    return {
      label: "Name or path",
      render: (row, changed) => Dom.textInput(row.property, (value) => { row.property = value; changed(); },
        { class: "property", "aria-label": "Name or path", disabled: !["json", "header"].includes(row.source) }),
    };
  }

  checksTable() {
    return new RowTable({
      rows: this.draft.checks, onchange: () => this.changed(), label: "Checks",
      create: () => ({ source: "status", property: "", operator: "equals", expected: "", enabled: true }),
      columns: [this.sourceColumn(), this.propertyColumn(), {
        label: "Is", width: "minmax(0, .9fr)",
        render: (row, changed) => Dom.select(RequestEditor.CHOICES.operators.map((key) => [key, key.replaceAll("_", " ")]), row.operator,
          (value) => { row.operator = value; changed(); }, { "aria-label": "Comparison" }),
      }, { key: "expected", label: "Expected" }],
    });
  }

  capturesTable() {
    return new RowTable({
      rows: this.draft.captures, onchange: () => this.changed(), label: "Captured values",
      create: () => ({ source: "json", property: "", variable: "", scope: "environment", enabled: true }),
      columns: [this.sourceColumn(), this.propertyColumn(), { key: "variable", label: "Variable" }, {
        label: "Store in", width: "minmax(0, .9fr)",
        render: (row, changed) => Dom.select([["environment", "Environment"], ["collection", "Collection"], ["global", "Globals"]], row.scope,
          (value) => { row.scope = value; changed(); }, { "aria-label": "Store in" }),
      }],
    });
  }

  options() {
    const { options } = this.draft;
    const set = (key) => (value) => { options[key] = value; this.changed(); };
    const timeout = Dom.h("input", {
      type: "number", min: 0, max: 3600, step: "any", value: options.timeout_seconds,
      oninput: () => { if (timeout.value !== "" && timeout.validity.valid) set("timeout_seconds")(Number(timeout.value)); },
    });
    return Dom.h("div", { class: "form" },
      Dom.checkbox("Follow redirects", options.follow_redirects, set("follow_redirects")),
      Dom.checkbox("Verify TLS certificates", options.verify_tls, set("verify_tls")),
      Dom.checkbox("Send and keep cookies", options.use_cookies, set("use_cookies")),
      Dom.field("Time limit in seconds", timeout, "0 waits as long as it takes."),
      Dom.field("Notes", Dom.h("textarea", {
        rows: 5, value: this.draft.description,
        oninput: (event) => { this.draft.description = event.target.value; this.changed(); },
      })));
  }

  /** A pasted cURL command fills in the whole request. */
  async pasteCurl(event) {
    const text = event.clipboardData.getData("text");
    if (!/^\s*(\$\s*)?curl(\.exe)?\s/.test(text)) return;
    event.preventDefault();
    const result = await Notices.attempt(() => Api.post("imports", { workspace_id: this.workspaceId, content: text }));
    if (!result?.draft) return;
    this.tab.draft = result.draft;
    this.draw();
    this.refresh();
    this.changed();
    result.warnings.forEach((warning) => Notices.show(warning));
  }

  async send() {
    if (this.runId) return;
    const runId = crypto.randomUUID?.() ?? `${Date.now()}-${Math.random()}`;
    this.runId = runId;
    this.sendButton.textContent = "Cancel";
    this.sendButton.classList.add("running");
    this.line.swing();
    this.response.waiting(() => this.cancel());
    const result = await Notices.attempt(() => Exchange.send({ ...this.context(), run_id: runId, request_id: this.tab.request_id ?? null }));
    this.runId = null;
    this.sendButton.textContent = "Send";
    this.sendButton.classList.remove("running");
    if (!result) {
      this.line.rest();
      this.response.clear();
      return;
    }
    this.tab.result = result;
    this.line.show(result);
    this.response.show(result);
    if (result.captured.some((item) => !item.error)) await Notices.attempt(() => this.store.load());
    this.store.dispatchEvent(new Event("sent"));
  }

  cancel() { return Notices.attempt(() => Api.remove(`exchanges/${this.runId}`)); }

  async save() {
    const { tab, store } = this;
    let place = { name: tab.name, collection_id: tab.collection_id, folder_id: tab.folder_id ?? null };
    if (!tab.request_id) {
      const last = this.draft.url.split("/").filter(Boolean).pop();
      place = await Dialogs.place(store, "Save request", "Save", {
        withName: true, name: last ? `${this.draft.method} ${last}` : "New request",
        place: tab.collection_id ? `${tab.collection_id}/${tab.folder_id ?? ""}` : undefined,
      });
      if (!place) return false;
    }
    const draft = structuredClone(this.draft);
    const data = { ...place, draft };
    const saved = await Notices.attempt(() => (tab.request_id ? Api.put(`requests/${tab.request_id}`, data) : Api.post("requests", data)));
    if (!saved) return false;
    Object.assign(tab, { request_id: saved.id, name: saved.name, collection_id: saved.collection_id, folder_id: saved.folder_id });
    this.tabs.saved(tab, draft);
    store.toggle(`collection-${saved.collection_id}`, true);
    await Notices.attempt(() => store.load());
    return true;
  }

  async rename() {
    const name = await Dialogs.name("Rename request", this.tab.name, "Rename");
    if (!name) return;
    this.tab.name = name;
    await this.save();
  }
}
