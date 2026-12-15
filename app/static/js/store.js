import { Api } from "./api.js";

/** What the server has, and choices remembered in this browser. */
export class Store extends EventTarget {
  constructor() {
    super();
    this.collections = [];
    this.folders = [];
    this.requests = [];
    this.environments = [];
    this.workspaces = [];
    /** The workspace that is shown, and the one that will be after loading. */
    this.workspaceId = null;
    this.wantedId = Store.recall("workspace", null);
    this.environmentId = null;
    this.expanded = new Set(Store.recall("expanded", []));
  }

  static recall(key, fallback) {
    try {
      return JSON.parse(localStorage.getItem(`plumbline.${key}`)) ?? fallback;
    } catch {
      return fallback;
    }
  }

  static remember(key, value) {
    try {
      localStorage.setItem(`plumbline.${key}`, JSON.stringify(value));
    } catch {
      // Storage is full or turned off: the choice lasts until the window closes.
    }
  }

  /** Before there were workspaces, tabs and environment had no workspace in their key. */
  static adoptOldChoices(workspaceId) {
    for (const key of ["tabs", "active", "environment"]) {
      const old = Store.recall(key, null);
      if (old === null) continue;
      if (Store.recall(`${key}.${workspaceId}`, null) === null) Store.remember(`${key}.${workspaceId}`, old);
      Store.forget(key);
    }
  }

  static forget(key) {
    try {
      localStorage.removeItem(`plumbline.${key}`);
    } catch {
      // Storage is turned off: there is nothing to forget.
    }
  }

  static forgetWorkspace(id) {
    for (const key of ["tabs", "active", "environment"]) Store.forget(`${key}.${id}`);
  }

  /** Reads the wanted workspace, or the first one when that is gone. */
  async load() {
    const workspaces = await Api.get("workspaces");
    Store.adoptOldChoices(Math.min(...workspaces.map((item) => item.id)));
    if (!workspaces.some((item) => item.id === this.wantedId)) this.wantedId = workspaces[0].id;
    const id = this.wantedId;
    const { collections, folders, requests, environments } = await Api.get(`workspaces/${id}`);
    if (id !== this.wantedId) return; // Another workspace was chosen in the meantime.

    const switched = id !== this.workspaceId;
    Object.assign(this, { workspaces, collections, folders, requests, environments, workspaceId: id });
    if (switched) {
      Store.remember("workspace", id);
      this.environmentId = Store.recall(`environment.${id}`, null);
    }
    if (!this.environment(this.environmentId)) this.environmentId = null;
    if (switched) this.dispatchEvent(new Event("workspace"));
    this.changed();
  }

  async openWorkspace(id) {
    this.wantedId = id;
    try {
      await this.load();
    } catch (error) {
      this.wantedId = this.workspaceId;
      throw error;
    }
  }

  get workspace() { return this.workspaces.find((item) => item.id === this.workspaceId); }

  changed() { this.dispatchEvent(new Event("change")); }

  collection(id) { return this.collections.find((item) => item.id === id); }
  folder(id) { return this.folders.find((item) => item.id === id); }
  environment(id) { return this.environments.find((item) => item.id === id && !item.is_global); }
  get globals() { return this.environments.find((item) => item.is_global); }

  selectEnvironment(id) {
    this.environmentId = id;
    Store.remember(`environment.${this.workspaceId}`, id);
    this.changed();
  }

  toggle(key, open) {
    if (open) this.expanded.add(key);
    else this.expanded.delete(key);
    Store.remember("expanded", [...this.expanded]);
  }

  /** Folders and requests directly in a place, in their order. */
  children(collectionId, folderId) {
    const items = [
      ...this.folders.filter((item) => item.collection_id === collectionId && item.parent_id === folderId)
        .map((item) => ({ kind: "folder", ...item })),
      ...this.requests.filter((item) => item.collection_id === collectionId && item.folder_id === folderId)
        .map((item) => ({ kind: "request", ...item })),
    ];
    return items.sort((a, b) => a.position - b.position || a.kind.localeCompare(b.kind) || a.id - b.id);
  }

  /** Every request in a place, in the order the tree shows them. */
  requestsIn(collectionId, folderId, path = []) {
    return this.children(collectionId, folderId).flatMap((item) =>
      item.kind === "request" ? [{ ...item, path }] : this.requestsIn(collectionId, item.id, [...path, item.name]));
  }

  /** Where a request can be saved: [value, label] pairs for a select. */
  places() {
    const inside = (collection, folderId, depth) => this.children(collection.id, folderId)
      .filter((item) => item.kind === "folder")
      .flatMap((item) => [
        [`${collection.id}/${item.id}`, `${" ".repeat(depth)}${item.name}`],
        ...inside(collection, item.id, depth + 1),
      ]);
    return this.collections.flatMap((item) => [[`${item.id}/`, item.name], ...inside(item, null, 1)]);
  }

  /** Fills in variables like the server does, for the preview under the URL. */
  resolve(text, collectionId, missing = new Set(), depth = 0) {
    const layers = [this.environment(this.environmentId), this.collection(collectionId), this.globals];
    return text.replace(/\{\{\s*([^{}]+?)\s*\}\}/g, (whole, name) => {
      for (const layer of layers) {
        const row = layer?.variables.findLast((item) => item.enabled && item.key.trim() === name);
        if (row && depth < 8) return row.secret ? "•••" : this.resolve(row.value, collectionId, missing, depth + 1);
      }
      if (!/^\$(uuid|guid|randomUUID|timestamp|isoTimestamp|randomInt)$/.test(name)) missing.add(name);
      return whole;
    });
  }
}
