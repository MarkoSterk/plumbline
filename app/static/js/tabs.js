import { Api } from "./api.js";
import { Dialogs } from "./dialogs.js";
import { Dom } from "./dom.js";
import { Drafts } from "./drafts.js";
import { Notices } from "./notices.js";
import { RequestEditor } from "./request_editor.js";
import { Runner } from "./runner.js";
import { SettingsEditor } from "./settings_editor.js";
import { Store } from "./store.js";

/** The open editors. Their unsaved changes survive closing the window. */
export class Tabs {
  constructor(store) {
    this.store = store;
    this.strip = document.getElementById("tabs");
    this.area = document.getElementById("editor");
    this.workspaceId = null;
    this.tabs = [];
    this.nextKey = 1;
    this.editors = new Map();
    this.active = null;
  }

  /** Puts the tabs of the last workspace away and shows those of the current one. */
  switchWorkspace() {
    if (this.active) {
      this.editors.get(this.active).detached();
      this.rememberNow();
    }
    for (const editor of this.editors.values()) if (editor.running) editor.stop();
    this.editors.clear();
    this.active = null;
    this.workspaceId = this.store.workspaceId;
    this.tabs = Store.recall(`tabs.${this.workspaceId}`, []);
    this.nextKey = Math.max(0, ...this.tabs.map((tab) => tab.key)) + 1;
    this.restore();
  }

  /** Reopens the tabs of last time, without those whose item is gone. */
  restore() {
    this.tabs.forEach(Drafts.complete);
    const exists = {
      request: (tab) => !tab.request_id || this.store.requests.some((item) => item.id === tab.request_id),
      environment: (tab) => this.store.environments.some((item) => item.id === tab.item_id),
      collection: (tab) => this.store.collection(tab.item_id),
      folder: (tab) => this.store.folder(tab.item_id),
      runner: (tab) => this.store.collection(tab.collection_id),
    };
    for (const tab of this.tabs) {
      if (exists[tab.kind](tab)) continue;
      // Unsaved work on a deleted request is kept as a new request.
      if (tab.kind === "request" && Tabs.isDirty(tab)) Object.assign(tab, { request_id: null, collection_id: null, folder_id: null });
      else tab.gone = true;
    }
    this.tabs = this.tabs.filter((tab) => !tab.gone);
    if (!this.tabs.length) this.newRequest();
    else this.activate(this.tabs.find((tab) => tab.key === Store.recall(`active.${this.workspaceId}`, 0)) ?? this.tabs[0]);
    this.reread();
  }

  /** Saved requests without own changes show what the server has now. */
  async reread() {
    await Promise.all(this.tabs.filter((tab) => tab.kind === "request" && tab.request_id).map(async (tab) => {
      const item = await Api.get(`requests/${tab.request_id}`).catch(() => null);
      const saved = JSON.stringify(item?.draft);
      // Looked at after the answer: the tab may have been edited or closed by now.
      if (!item || saved === tab.saved || Tabs.isDirty(tab) || !this.tabs.includes(tab)) return;
      Object.assign(tab, { draft: item.draft, saved });
      const editor = this.editors.get(tab);
      if (editor) { editor.draw(); editor.refresh(); }
      this.changed(tab);
    }));
  }

  /** Requests that are not saved yet are told apart by their path. */
  static title(tab) {
    if (tab.kind !== "request" || tab.request_id || !tab.draft.url) return tab.name;
    const path = tab.draft.url.replace(/^\w+:\/\//, "").replace(/^[^/]*/, "");
    return path.length > 1 ? path : tab.draft.url;
  }

  static isDirty(tab) { return tab.draft !== undefined && JSON.stringify(tab.draft) !== tab.saved; }

  remember() {
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.rememberNow(), 250);
  }

  rememberNow() {
    clearTimeout(this.timer);
    Store.remember(`tabs.${this.workspaceId}`, this.tabs.map(({ result, ...tab }) => tab));
    Store.remember(`active.${this.workspaceId}`, this.active?.key ?? 0);
  }

  add(tab) {
    tab.key = this.nextKey;
    this.nextKey += 1;
    this.tabs.push(tab);
    this.activate(tab);
    return tab;
  }

  newRequest(values = {}) {
    const draft = values.draft ?? Drafts.empty();
    this.add({ kind: "request", name: "New request", request_id: null, ...values, draft, saved: JSON.stringify(values.draft ? null : draft) });
    const editor = this.editors.get(this.active);
    if (!draft.url) editor.url.focus();
  }

  async openRequest(id) {
    const open = this.tabs.find((tab) => tab.kind === "request" && tab.request_id === id);
    if (open) { this.activate(open); return; }
    const item = await Notices.attempt(() => Api.get(`requests/${id}`));
    if (!item) return;
    this.add({
      kind: "request", request_id: id, name: item.name, collection_id: item.collection_id, folder_id: item.folder_id,
      draft: item.draft, saved: JSON.stringify(item.draft),
    });
  }

  async openHistory(id) {
    const entry = await Notices.attempt(() => Api.get(`history/${id}`));
    if (!entry) return;
    const request = this.store.requests.find((item) => item.id === entry.request_id);
    this.newRequest({
      name: request?.name ?? "From history", draft: entry.draft, result: entry.result,
      collection_id: request?.collection_id ?? null, folder_id: request?.folder_id ?? null,
    });
  }

  openSettings(kind, item) {
    const open = this.tabs.find((tab) => tab.kind === kind && tab.item_id === item.id);
    if (open) { this.activate(open); return; }
    const { id, position, ...draft } = structuredClone(item);
    delete draft.kind;
    this.add({ kind, item_id: id, name: item.name, draft, saved: JSON.stringify(draft) });
  }

  openRunner(collectionId, folderId, name) {
    const open = this.tabs.find((tab) => tab.kind === "runner" && tab.collection_id === collectionId && tab.folder_id === folderId);
    if (open) this.activate(open);
    else this.add({ kind: "runner", collection_id: collectionId, folder_id: folderId, name });
  }

  editor(tab) {
    if (!this.editors.has(tab)) {
      const Editor = { request: RequestEditor, runner: Runner }[tab.kind] ?? SettingsEditor;
      this.editors.set(tab, new Editor(tab, this.store, this));
    }
    return this.editors.get(tab);
  }

  activate(tab) {
    if (this.active) this.editors.get(this.active)?.detached();
    this.active = tab;
    const editor = this.editor(tab);
    this.area.replaceChildren(editor.element);
    editor.attached();
    this.draw();
    this.remember();
    this.store.dispatchEvent(new Event("activate"));
  }

  changed(tab) {
    const element = this.strip.querySelector(`[data-key="${tab.key}"]`);
    element?.classList.toggle("dirty", Tabs.isDirty(tab));
    const title = element?.querySelector(".tab-title");
    if (title) title.textContent = Tabs.title(tab);
    const method = element?.querySelector(".method");
    if (method) method.replaceWith(Dom.method(tab.draft.method));
    this.remember();
  }

  saved(tab, draft) {
    tab.saved = JSON.stringify(draft);
    this.draw();
    this.remember();
  }

  /** After changes on the server, clean tabs show the new state. */
  follow() {
    for (const tab of [...this.tabs]) {
      if (tab.kind === "request" && tab.request_id) {
        const item = this.store.requests.find((request) => request.id === tab.request_id);
        if (item) Object.assign(tab, { name: item.name, collection_id: item.collection_id, folder_id: item.folder_id });
        else if (Tabs.isDirty(tab)) Object.assign(tab, { request_id: null, collection_id: null, folder_id: null });
        else this.close(tab, true);
      } else if (SettingsEditor.PATHS[tab.kind]) {
        const list = { environment: this.store.environments, collection: this.store.collections, folder: this.store.folders }[tab.kind];
        const item = list.find((entry) => entry.id === tab.item_id);
        if (!item) { this.close(tab, true); continue; }
        const { id, position, ...draft } = structuredClone(item);
        const dirty = Tabs.isDirty(tab);
        // The place is not edited here, so it always follows the server.
        for (const key of ["collection_id", "parent_id", "workspace_id"]) if (key in item) tab.draft[key] = item[key];
        if (dirty || JSON.stringify(draft) === tab.saved) continue;
        Object.assign(tab, { draft, saved: JSON.stringify(draft), name: item.name });
        this.editors.get(tab)?.draw();
      } else if (tab.kind === "runner" && !(tab.folder_id ? this.store.folder(tab.folder_id) : this.store.collection(tab.collection_id))) {
        this.close(tab, true);
      }
    }
    this.draw();
    this.remember();
  }

  async close(tab, force = false) {
    if (!force && Tabs.isDirty(tab) && !(tab.kind === "request" && !tab.draft.url)) {
      if (!await Dialogs.confirm("Close without saving?", `The changes to “${Tabs.title(tab)}” will be lost.`, "Close without saving")) return;
    }
    const index = this.tabs.indexOf(tab);
    if (index < 0) return;
    const editor = this.editors.get(tab);
    if (tab.kind === "runner" && editor?.running) editor.stop();
    this.tabs.splice(index, 1);
    this.editors.delete(tab);
    if (this.active !== tab) this.draw();
    else {
      editor.detached();
      this.active = null;
      if (this.tabs.length) this.activate(this.tabs[Math.min(index, this.tabs.length - 1)]);
      else this.newRequest();
    }
    this.remember();
  }

  draw() {
    const icons = { environment: "{ }", collection: "▤", folder: "▢", runner: "▷" };
    this.strip.replaceChildren(...this.tabs.map((tab) => Dom.h("div", {
      class: `tab${tab === this.active ? " active" : ""}${Tabs.isDirty(tab) ? " dirty" : ""}`, "data-key": tab.key,
      onauxclick: (event) => { if (event.button === 1) this.close(tab); },
    },
    Dom.h("button", { type: "button", class: "tab-name", title: tab.kind === "request" ? tab.draft.url || tab.name : tab.name, "aria-current": tab === this.active ? "true" : null, onclick: () => this.activate(tab) },
      tab.kind === "request" ? Dom.method(tab.draft.method) : Dom.h("span", { class: "tab-icon" }, icons[tab.kind]),
      Dom.h("span", { class: "tab-title" }, Tabs.title(tab))),
    Dom.iconButton("×", `Close ${Tabs.title(tab)}`, () => this.close(tab), { class: "icon-button close" }))));
    this.strip.querySelector(".active")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }

  save() { return this.editor(this.active).save?.(); }
  send() { return this.editor(this.active).send?.(); }
}
