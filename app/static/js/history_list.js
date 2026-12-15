import { Api } from "./api.js";
import { Dialogs } from "./dialogs.js";
import { Dom } from "./dom.js";
import { Notices } from "./notices.js";

/** Sent requests, newest first and grouped by day. */
export class HistoryList {
  constructor(store, tabs) {
    Object.assign(this, { store, tabs });
    this.search = "";
    this.list = Dom.h("ul", { class: "tree" });
    this.element = Dom.h("div", { class: "side-panel" },
      Dom.h("div", { class: "side-tools" },
        Dom.textInput("", (value) => {
          this.search = value;
          clearTimeout(this.timer);
          this.timer = setTimeout(() => this.draw(), 200);
        }, { type: "search", placeholder: "Find a URL", "aria-label": "Find a URL in the history" }),
        Dom.button("Clear", () => this.clear(), { class: "button quiet" })),
      this.list);
  }

  async clear() {
    if (!await Dialogs.confirm("Clear the history?", "Every entry of this workspace is deleted. Saved requests stay.", "Clear history")) return;
    await Notices.attempt(() => Api.remove(`history?workspace_id=${this.store.workspaceId}`));
    await this.draw();
  }

  async draw() {
    const { search } = this;
    const { workspaceId } = this.store;
    const entries = await Notices.attempt(() => Api.get(`history?${new URLSearchParams({ search, workspace_id: workspaceId })}`));
    if (!entries || search !== this.search || workspaceId !== this.store.workspaceId) return;
    const rows = [];
    let day = "";
    for (const entry of entries) {
      const date = new Date(entry.created_at);
      const name = date.toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" });
      if (name !== day) rows.push(Dom.h("li", { class: "day" }, name));
      day = name;
      const time = date.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
      const failed = entry.status === null || entry.status >= 400;
      rows.push(Dom.h("li", {}, Dom.h("div", { class: "tree-row" },
        Dom.h("button", { type: "button", class: "leaf", title: `${time}  ${entry.url}`, onclick: () => this.tabs.openHistory(entry.id) },
          Dom.method(entry.method), Dom.h("span", { class: "label" }, entry.url.replace(/^https?:\/\//, "")),
          Dom.h("span", { class: failed ? "code failed" : "code" }, entry.status ?? "none")),
        Dom.iconButton("×", "Delete this entry", async () => {
          await Notices.attempt(() => Api.remove(`history/${entry.id}`));
          await this.draw();
        }, { class: "icon-button more" }))));
    }
    this.list.replaceChildren(...(rows.length ? rows : [Dom.h("li", { class: "empty" }, search ? "No entry matches." : "Requests you send are listed here.")]));
  }
}
