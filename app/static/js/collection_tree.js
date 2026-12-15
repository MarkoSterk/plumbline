import { Api } from "./api.js";
import { Dialogs } from "./dialogs.js";
import { Dom } from "./dom.js";
import { Notices } from "./notices.js";

/** Collections with their folders and requests. */
export class CollectionTree {
  constructor(store, tabs) {
    Object.assign(this, { store, tabs });
    this.filter = "";
    this.dragged = null;
    this.list = Dom.h("ul", { class: "tree" });
    this.element = Dom.h("div", { class: "side-panel" },
      Dom.h("div", { class: "side-tools" },
        Dom.textInput("", (value) => { this.filter = value.trim().toLowerCase(); this.draw(); }, { type: "search", placeholder: "Filter requests", "aria-label": "Filter requests" }),
        Dom.iconButton("+", "New collection", () => this.newCollection())),
      this.list);
  }

  act(action) {
    return Notices.attempt(async () => {
      const result = await action();
      await this.store.load();
      return result ?? true;
    });
  }

  async newCollection() {
    const name = await Dialogs.name("New collection", "", "Create");
    if (!name) return;
    const created = await this.act(() => Api.post("collections", { name, workspace_id: this.store.workspaceId }));
    if (created) this.store.toggle(`collection-${created.id}`, true);
  }

  async newFolder(collectionId, parentId) {
    const name = await Dialogs.name("New folder", "", "Create");
    if (!name) return;
    this.store.toggle(parentId ? `folder-${parentId}` : `collection-${collectionId}`, true);
    await this.act(() => Api.post("folders", { name, collection_id: collectionId, parent_id: parentId }));
  }

  async remove(kind, item, message) {
    if (await Dialogs.confirm(`Delete “${item.name}”?`, message, "Delete")) await this.act(() => Api.remove(`${kind}s/${item.id}`));
  }

  async move(kind, item) {
    const place = await Dialogs.place(this.store, `Move “${item.name}”`, "Move", {
      place: `${item.collection_id}/${(kind === "folder" ? item.parent_id : item.folder_id) ?? ""}`,
    });
    if (place) await this.act(() => Api.post("tree/move", { item: { kind, id: item.id }, collection_id: place.collection_id, folder_id: place.folder_id }));
  }

  async moveToWorkspace(item) {
    const id = await Dialogs.otherWorkspace(this.store, item.name);
    if (id) await this.act(() => Api.put(`collections/${item.id}`, { ...item, workspace_id: id }));
  }

  collectionMenu(item) {
    return [
      ["New request", () => this.tabs.newRequest({ collection_id: item.id, folder_id: null })],
      ["New folder", () => this.newFolder(item.id, null)],
      ["Run", () => this.tabs.openRunner(item.id, null, item.name)],
      null,
      ["Credentials, variables, name", () => this.tabs.openSettings("collection", item)],
      ["Duplicate", () => this.act(() => Api.post(`collections/${item.id}/duplicate`))],
      ["Export", () => Dom.download(`collections/${item.id}/export`)],
      ...(this.store.workspaces.length > 1 ? [["Move to workspace", () => this.moveToWorkspace(item)]] : []),
      null,
      ["Delete", () => this.remove("collection", item, "Its folders and requests are deleted too. This cannot be undone."), "danger"],
    ];
  }

  folderMenu(item) {
    return [
      ["New request", () => this.tabs.newRequest({ collection_id: item.collection_id, folder_id: item.id })],
      ["New folder", () => this.newFolder(item.collection_id, item.id)],
      ["Run", () => this.tabs.openRunner(item.collection_id, item.id, item.name)],
      null,
      ["Credentials and name", () => this.tabs.openSettings("folder", item)],
      ["Move", () => this.move("folder", item)],
      null,
      ["Delete", () => this.remove("folder", item, "The requests and folders in it are deleted too. This cannot be undone."), "danger"],
    ];
  }

  requestMenu(item) {
    return [
      ["Open", () => this.tabs.openRequest(item.id)],
      ["Duplicate", () => this.act(() => Api.post(`requests/${item.id}/duplicate`))],
      ["Move", () => this.move("request", item)],
      null,
      ["Delete", () => this.remove("request", item, "This cannot be undone."), "danger"],
    ];
  }

  draw() {
    const { store } = this;
    const shown = store.collections.map((item) => this.drawBranch("collection", item, item.id, null)).filter(Boolean);
    this.list.replaceChildren(...shown);
    if (!store.collections.length) {
      this.list.append(Dom.h("li", { class: "empty" }, Dom.h("p", {}, "Collections keep requests together, with shared credentials and variables."),
        Dom.button("New collection", () => this.newCollection())));
    } else if (!shown.length) this.list.append(Dom.h("li", { class: "empty" }, "No request matches."));
  }

  matches(item) { return !this.filter || `${item.name} ${item.method ?? ""} ${item.url ?? ""}`.toLowerCase().includes(this.filter); }

  drawBranch(kind, item, collectionId, folderId, always = false) {
    const { store } = this;
    const key = `${kind}-${item.id}`;
    const showAll = always || (this.filter && this.matches(item));
    const children = store.children(collectionId, folderId)
      .map((child) => (child.kind === "folder" ? this.drawBranch("folder", child, collectionId, child.id, showAll) : showAll || this.matches(child) ? this.drawRequest(child) : null))
      .filter(Boolean);
    if (this.filter && !children.length && !showAll) return null;
    const open = Boolean(this.filter) || store.expanded.has(key);
    const list = Dom.h("ul", { hidden: !open }, children.length ? children : Dom.h("li", { class: "nothing" }, "Empty"));
    const toggle = Dom.h("button", {
      type: "button", class: "branch", "aria-expanded": String(open), title: item.name,
      onclick: () => {
        list.hidden = !list.hidden;
        toggle.setAttribute("aria-expanded", String(!list.hidden));
        store.toggle(key, !list.hidden);
      },
    }, Dom.h("span", { class: "label" }, item.name));
    const place = { collection_id: collectionId, folder_id: folderId };
    const row = this.row(toggle, kind === "collection" ? () => this.collectionMenu(item) : () => this.folderMenu(item), kind === "folder" ? { kind, id: item.id } : null, place);
    return Dom.h("li", { class: kind }, row, list);
  }

  drawRequest(item) {
    const active = this.tabs.active?.kind === "request" && this.tabs.active.request_id === item.id;
    const open = Dom.h("button", { type: "button", class: "leaf", title: item.url || item.name, onclick: () => this.tabs.openRequest(item.id) },
      Dom.method(item.method), Dom.h("span", { class: "label" }, item.name));
    const drag = { kind: "request", id: item.id };
    const row = this.row(open, () => this.requestMenu(item), drag, { collection_id: item.collection_id, folder_id: item.folder_id, before: drag });
    row.classList.toggle("active", active);
    return Dom.h("li", {}, row);
  }

  /** A line with a menu that can be dragged and dropped onto. */
  row(main, menu, drag, place) {
    const more = Dom.iconButton("⋯", "More actions", () => Dialogs.menu(more, menu()), { class: "icon-button more" });
    const row = Dom.h("div", {
      class: "tree-row", draggable: Boolean(drag),
      oncontextmenu: (event) => { event.preventDefault(); Dialogs.menu(more, menu()); },
      ondragstart: (event) => { this.dragged = drag; event.dataTransfer.effectAllowed = "move"; event.dataTransfer.setData("text/plain", main.textContent); },
      ondragend: () => { this.dragged = null; },
      ondragover: (event) => {
        if (!this.dragged || (drag && drag.kind === this.dragged.kind && drag.id === this.dragged.id)) return;
        event.preventDefault();
        row.classList.add(place.before ? "drop-before" : "drop-into");
      },
      ondragleave: () => row.classList.remove("drop-before", "drop-into"),
      ondrop: (event) => {
        event.preventDefault();
        row.classList.remove("drop-before", "drop-into");
        const item = this.dragged;
        if (item) this.act(() => Api.post("tree/move", { item, ...place }));
      },
    }, main, more);
    return row;
  }
}
