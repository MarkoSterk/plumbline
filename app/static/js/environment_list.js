import { Api } from "./api.js";
import { Dialogs } from "./dialogs.js";
import { Dom } from "./dom.js";
import { Notices } from "./notices.js";

/** The environments and globals, for choosing and editing them. */
export class EnvironmentList {
  constructor(store, tabs) {
    Object.assign(this, { store, tabs });
    this.list = Dom.h("ul", { class: "tree" });
    this.element = Dom.h("div", { class: "side-panel" },
      Dom.h("div", { class: "side-tools" }, Dom.h("p", { class: "hint" }, "Sets of variables, such as Local and Staging"),
        Dom.iconButton("+", "New environment", () => this.create())),
      this.list);
  }

  async create() {
    const name = await Dialogs.name("New environment", "", "Create");
    if (!name) return;
    await Notices.attempt(async () => {
      const created = await Api.post("environments", { name, workspace_id: this.store.workspaceId });
      await this.store.load();
      this.store.selectEnvironment(created.id);
      this.tabs.openSettings("environment", created);
    });
  }

  async duplicate(item) {
    await Notices.attempt(async () => {
      await Api.post("environments", { name: `${item.name.slice(0, 190)} copy`, variables: item.variables, workspace_id: item.workspace_id });
      await this.store.load();
    });
  }

  async moveToWorkspace(item) {
    const id = await Dialogs.otherWorkspace(this.store, item.name);
    if (!id) return;
    await Notices.attempt(async () => {
      await Api.put(`environments/${item.id}`, { ...item, workspace_id: id });
      await this.store.load();
    });
  }

  async remove(item) {
    if (!await Dialogs.confirm(`Delete “${item.name}”?`, "Its variables are deleted too. This cannot be undone.", "Delete")) return;
    await Notices.attempt(async () => { await Api.remove(`environments/${item.id}`); await this.store.load(); });
  }

  draw() {
    const { store } = this;
    this.list.replaceChildren(...store.environments.map((item) => {
      const inUse = item.id === store.environmentId;
      const more = !item.is_global && Dom.iconButton("⋯", "More actions", () => Dialogs.menu(more, [
        [inUse ? "Stop using" : "Use", () => store.selectEnvironment(inUse ? null : item.id)],
        ["Duplicate", () => this.duplicate(item)],
        ["Export", () => Dom.download(`environments/${item.id}/export`)],
        ...(store.workspaces.length > 1 ? [["Move to workspace", () => this.moveToWorkspace(item)]] : []),
        null,
        ["Delete", () => this.remove(item), "danger"],
      ]), { class: "icon-button more" });
      const count = item.variables.length;
      return Dom.h("li", {}, Dom.h("div", { class: "tree-row" },
        Dom.h("button", { type: "button", class: "leaf", onclick: () => this.tabs.openSettings("environment", item) },
          Dom.h("span", { class: "label" }, item.name),
          Dom.h("span", { class: "hint" }, inUse ? "In use" : `${count} ${count === 1 ? "variable" : "variables"}`)), more));
    }));
  }
}
