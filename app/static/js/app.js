import { CollectionTree } from "./collection_tree.js";
import { Dialogs } from "./dialogs.js";
import { Dom } from "./dom.js";
import { EnvironmentList } from "./environment_list.js";
import { HistoryList } from "./history_list.js";
import { Notices } from "./notices.js";
import { SharedFiles } from "./shared_files.js";
import { Store } from "./store.js";
import { Tabs } from "./tabs.js";
import { WorkspaceMenu } from "./workspace_menu.js";

/** Puts the parts of the window together. */
class Workbench {
  constructor() {
    this.store = new Store();
    this.tabs = new Tabs(this.store);
    this.shared = new SharedFiles(this.store, this.tabs);
    this.panels = {
      collections: ["Collections", new CollectionTree(this.store, this.tabs)],
      environments: ["Environments", new EnvironmentList(this.store, this.tabs)],
      history: ["History", new HistoryList(this.store, this.tabs)],
    };
    this.shown = Store.recall("panel", "collections");
    this.picker = document.getElementById("environment");
    this.workspaceMenu = new WorkspaceMenu(this.store, this.shared, document.getElementById("workspace"));
  }

  async start() {
    document.getElementById("new-tab").onclick = () => this.tabs.newRequest();
    document.getElementById("import").onclick = () => this.import();
    document.getElementById("export").onclick = () => Dialogs.export(this.store);
    this.picker.onchange = () => this.store.selectEnvironment(Number(this.picker.value) || null);
    document.addEventListener("keydown", (event) => this.keys(event));

    this.store.addEventListener("workspace", () => this.tabs.switchWorkspace());
    await Notices.attempt(() => this.store.load());
    // Without an answer from the server there is still a tab to work in.
    if (!this.tabs.active) this.tabs.switchWorkspace();
    this.store.addEventListener("change", () => { this.tabs.follow(); this.drawPicker(); this.workspaceMenu.draw(); this.drawPanel(); });
    this.store.addEventListener("activate", () => { if (this.shown === "collections") this.drawPanel(); });
    this.store.addEventListener("sent", () => { if (this.shown === "history") this.drawPanel(); });
    this.drawPicker();
    this.workspaceMenu.draw();
    this.drawSideTabs();
    this.drawPanel();
    // Tabs remembered from last time may show what a shared file has replaced.
    this.tabs.follow();
    await this.shared.start();
  }

  drawSideTabs() {
    document.getElementById("side-tabs").replaceChildren(...Object.entries(this.panels).map(([key, [label]]) => Dom.h("button", {
      type: "button", role: "tab", "aria-selected": String(key === this.shown),
      onclick: () => { this.shown = key; Store.remember("panel", key); this.drawSideTabs(); this.drawPanel(); },
    }, label)));
  }

  drawPanel() {
    const [, panel] = this.panels[this.shown];
    const body = document.getElementById("side-body");
    if (body.firstChild !== panel.element) body.replaceChildren(panel.element);
    panel.draw();
  }

  drawPicker() {
    const choices = this.store.environments.filter((item) => !item.is_global);
    this.picker.replaceChildren(Dom.h("option", { value: "" }, "None"), ...choices.map((item) => Dom.h("option", { value: item.id }, item.name)));
    this.picker.value = this.store.environmentId ?? "";
  }

  async import() {
    const result = await Dialogs.import(this.store);
    if (!result) return;
    if (result.kind === "request") this.tabs.newRequest({ draft: result.draft });
    else {
      if (result.kind === "collection") this.store.toggle(`collection-${result.id}`, true);
      await Notices.attempt(() => (result.kind === "workspace" ? this.store.openWorkspace(result.id) : this.store.load()));
      const count = (number, what) => `${number} ${what}${number === 1 ? "" : "s"}`;
      Notices.show(result.kind === "api"
        ? `Imported ${result.name}: ${count(result.requests, "request")} in ${count(result.collections, "collection")}.`
        : `Imported ${result.name}.`);
    }
    if (result.warnings.length) await Dialogs.warnings("Imported, with gaps", result.warnings);
  }

  keys(event) {
    if (!(event.metaKey || event.ctrlKey) || document.querySelector("dialog[open]")) return;
    const action = { Enter: () => this.tabs.send(), s: () => this.tabs.save() }[event.key];
    if (!action) return;
    event.preventDefault();
    action();
  }
}

new Workbench().start();
