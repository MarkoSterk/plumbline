import { Api } from "./api.js";
import { Dialogs } from "./dialogs.js";
import { Notices } from "./notices.js";
import { Store } from "./store.js";

/** Workspaces that follow a file, and what happened when it was last read. */
export class SharedFiles {
  constructor(store, tabs) {
    Object.assign(this, { store, tabs, outcomes: [] });
  }

  /** The server has read the files before it answered for the first time. */
  async start() {
    this.outcomes = await Notices.attempt(() => Api.get("shared-workspaces")) ?? [];
    await this.tell();
  }

  /** The file the open workspace follows, if it has one. */
  get file() { return this.outcomes.find((item) => item.workspace_id === this.store.workspaceId)?.file; }

  async refresh() {
    await Notices.attempt(async () => {
      this.outcomes = await Api.post("shared-workspaces/refresh");
      await this.store.load();
      await this.tabs.reread();
      if (this.outcomes.every((item) => item.status === "current")) Notices.show("The shared files have not changed.");
      await this.tell();
    });
  }

  async save() {
    const { file } = this;
    const message = `This replaces ${file} with what is saved in this workspace. Unsaved changes in open tabs are not included, and neither are the values of secret variables. Tokens and passwords typed under Credentials are in the file, so check it before you commit it.`;
    if (!await Dialogs.confirm("Save to the shared file?", message, "Save to file")) return;
    await Notices.attempt(async () => {
      const outcome = await Api.post(`shared-workspaces/${this.store.workspaceId}/save`);
      this.outcomes = this.outcomes.map((item) => (item.file === outcome.file ? outcome : item));
      Notices.show(`Saved to ${outcome.file}.`);
    });
  }

  /** Reports what is new, once, also when the page is opened again. */
  async tell() {
    const seen = Store.recall("shared-seen", 0);
    const news = this.outcomes.filter((item) => item.checked_at > seen);
    if (!news.length) return;
    Store.remember("shared-seen", Math.max(...news.map((item) => item.checked_at)));
    for (const item of news) {
      if (item.status === "failed") Notices.show(`${item.file} was not loaded. ${item.message}`, "error");
      if (item.status === "loaded") Notices.show(`Loaded “${item.name}” from ${item.file}.`);
    }
    const notes = news.flatMap((item) => [
      ...(item.copy_name ? [`Your own changes to “${item.name}” are now in the workspace “${item.copy_name}”.`] : []),
      ...item.warnings,
    ]);
    if (notes.length) await Dialogs.warnings("Shared workspace loaded", notes);
  }
}
