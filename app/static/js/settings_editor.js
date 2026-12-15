import { Api } from "./api.js";
import { AuthForm } from "./auth_form.js";
import { Dom } from "./dom.js";
import { Notices } from "./notices.js";
import { RowTable } from "./row_table.js";

/** Edits an environment, a collection or a folder. */
export class SettingsEditor {
  static PATHS = { environment: "environments", collection: "collections", folder: "folders" };
  static TITLES = { environment: "Environment", collection: "Collection", folder: "Folder" };

  constructor(tab, store, tabs) {
    Object.assign(this, { tab, store, tabs });
    this.element = Dom.h("div", { class: "settings-editor fill scroll" });
    this.draw();
  }

  get draft() { return this.tab.draft; }
  attached() {}
  detached() {}

  draw() {
    const { tab, draft } = this;
    const changed = () => this.tabs.changed(tab);
    const isGlobal = tab.kind === "environment" && draft.is_global;
    const has = (key) => key in draft;
    Dom.fill(this.element,
      Dom.h("div", { class: "crumbs" }, Dom.h("h2", {}, isGlobal ? "Globals" : SettingsEditor.TITLES[tab.kind]),
        Dom.h("span", { class: "spacer" }), Dom.button("Save", () => this.save(), { class: "button primary" })),
      !isGlobal && Dom.h("div", { class: "form" },
        Dom.field("Name", Dom.textInput(draft.name, (value) => { draft.name = value; changed(); }, { maxLength: 200 })),
        has("description") && Dom.field("Notes", Dom.h("textarea", {
          rows: 3, value: draft.description, oninput: (event) => { draft.description = event.target.value; changed(); },
        }))),
      has("auth") && Dom.h("h3", {}, "Credentials for its requests"),
      has("auth") && new AuthForm(draft.auth, changed, { canInherit: tab.kind === "folder" }).element,
      has("variables") && Dom.h("h3", {}, "Variables"),
      has("variables") && Dom.h("p", { class: "hint padded" }, SettingsEditor.hint(tab.kind, isGlobal)),
      has("variables") && RowTable.variables(draft.variables, changed).element,
    );
    this.element.querySelectorAll(":scope > :not(.crumbs)").forEach((part) => part.classList.add("measured"));
  }

  static hint(kind, isGlobal) {
    if (isGlobal) return "Used by every request, unless the collection or the environment has a variable of the same name.";
    if (kind === "collection") return "Used by the requests of this collection. An environment's variable of the same name wins.";
    return "Write {{name}} in a URL, header, body or credential to use a variable. Values of secret variables are left out of exports.";
  }

  async save() {
    const { tab } = this;
    const draft = structuredClone(this.draft);
    const saved = await Notices.attempt(() => Api.put(`${SettingsEditor.PATHS[tab.kind]}/${tab.item_id}`, draft));
    if (!saved) return false;
    tab.name = saved.name;
    this.tabs.saved(tab, draft);
    await Notices.attempt(() => this.store.load());
    return true;
  }
}
