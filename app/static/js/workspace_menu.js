import { Api } from "./api.js";
import { Dialogs } from "./dialogs.js";
import { Dom } from "./dom.js";
import { Notices } from "./notices.js";
import { Store } from "./store.js";

/** The button that names the open workspace, with a menu to change it. */
export class WorkspaceMenu {
  constructor(store, shared, button) {
    Object.assign(this, { store, shared, button });
    this.label = Dom.h("span", { class: "label" });
    button.replaceChildren(this.label, Dom.h("span", { class: "caret", "aria-hidden": "true" }));
    button.onclick = () => Dialogs.menu(button, this.items());
  }

  draw() { this.label.textContent = this.store.workspace?.name ?? "Workspace"; }

  items() {
    const { store, shared } = this;
    return [
      ...store.workspaces.map((item) => [item.name, () => this.open(item.id), item.id === store.workspaceId ? "checked" : "unchecked"]),
      null,
      ["New workspace", () => this.create()],
      ["Rename", () => this.rename()],
      ...(store.workspaces.length > 1 ? [["Delete", () => this.remove(), "danger"]] : []),
      ...(shared.outcomes.length ? [null] : []),
      ...(shared.file ? [["Save to shared file", () => shared.save()]] : []),
      ...(shared.outcomes.length ? [["Load shared files again", () => shared.refresh()]] : []),
    ];
  }

  open(id) { return Notices.attempt(() => this.store.openWorkspace(id)); }

  async create() {
    const name = await Dialogs.name("New workspace", "", "Create");
    if (!name) return;
    await Notices.attempt(async () => this.store.openWorkspace((await Api.post("workspaces", { name })).id));
  }

  async rename() {
    const { id, name } = this.store.workspace;
    const changed = await Dialogs.name("Rename workspace", name, "Rename");
    if (!changed) return;
    await Notices.attempt(async () => { await Api.put(`workspaces/${id}`, { name: changed }); await this.store.load(); });
  }

  async remove() {
    const { id, name } = this.store.workspace;
    const message = "Its collections, requests, environments and history are deleted too. This cannot be undone, so export it first if you may need it."
      + (this.shared.file ? ` It comes back at the next start, because ${this.shared.file} is loaded then.` : "");
    if (!await Dialogs.confirm(`Delete “${name}”?`, message, "Delete workspace")) return;
    await Notices.attempt(async () => {
      await Api.remove(`workspaces/${id}`);
      await this.store.load();
      Store.forgetWorkspace(id);
    });
  }
}
