import { Api } from "./api.js";
import { Dom } from "./dom.js";
import { Notices } from "./notices.js";

/** Modal dialogs. Each resolves with a value, or undefined when dismissed. */
export class Dialogs {
  /** `build(close)` returns the content and the buttons. */
  static open(title, build, { wide = false, dismiss = "Cancel" } = {}) {
    return new Promise((resolve) => {
      let answer;
      const close = (value) => { answer = value; dialog.close(); };
      const { content, actions, submit } = build(close);
      const form = Dom.h("form", { method: "dialog", onsubmit: (event) => { event.preventDefault(); submit?.(); } },
        Dom.h("h2", {}, title), content,
        Dom.h("div", { class: "actions" }, dismiss && Dom.button(dismiss, () => close(undefined), { class: "button quiet" }), actions));
      const dialog = Dom.h("dialog", {
        class: wide ? "wide" : "", "aria-label": title,
        onclose: () => { dialog.remove(); resolve(answer); },
      }, form);
      document.body.append(dialog);
      dialog.showModal();
      dialog.querySelector("[data-focus]")?.focus();
    });
  }

  static submitButton(label, kind = "primary") {
    return Dom.h("button", { type: "submit", class: `button ${kind}` }, label);
  }

  static confirm(title, message, action) {
    return Dialogs.open(title, (close) => ({
      content: Dom.h("p", {}, message),
      actions: Dialogs.submitButton(action, "danger"),
      submit: () => close(true),
    }));
  }

  static warnings(title, warnings) {
    return Dialogs.open(title, (close) => ({
      content: Dom.h("ul", { class: "warnings" }, warnings.map((text) => Dom.h("li", {}, text))),
      actions: Dialogs.submitButton("OK"), submit: () => close(true),
    }), { dismiss: null });
  }

  static name(title, value, action) {
    return Dialogs.open(title, (close) => {
      let name = value;
      return {
        content: Dom.field("Name", Dom.textInput(value, (text) => { name = text; }, { "data-focus": true, maxLength: 200, required: true })),
        actions: Dialogs.submitButton(action),
        submit: () => name.trim() && close(name.trim()),
      };
    });
  }

  static place(store, title, action, { name, place, withName = false }) {
    return Dialogs.open(title, (close) => {
      const places = [...store.places(), ["new", "New collection…"]];
      let chosen = places.some(([key]) => key === place) ? place : places[0][0];
      let collectionName = "";
      const extra = Dom.field("Collection name", Dom.textInput("", (text) => { collectionName = text; }, { maxLength: 200 }));
      const show = () => { extra.hidden = chosen !== "new"; };
      show();
      return {
        content: Dom.h("div", { class: "form" },
          withName && Dom.field("Name", Dom.textInput(name, (text) => { name = text; }, { "data-focus": true, maxLength: 200, required: true })),
          Dom.field("In", Dom.select(places, chosen, (value) => { chosen = value; show(); })), extra),
        actions: Dialogs.submitButton(action),
        submit: () => Notices.attempt(async () => {
          if (withName && !name.trim()) return;
          let [collectionId, folderId] = chosen.split("/").map((part) => Number(part) || null);
          if (chosen === "new") {
            const created = await Api.post("collections", { workspace_id: store.workspaceId, name: collectionName.trim() || "My collection" });
            [collectionId, folderId] = [created.id, null];
          }
          close({ name: name?.trim(), collection_id: collectionId, folder_id: folderId });
        }),
      };
    });
  }

  static import(store) {
    return Dialogs.open("Import", (close) => {
      const area = Dom.h("textarea", { class: "code", rows: 10, spellcheck: false, "data-focus": true, placeholder: "http://localhost:4790/openapi/specs.json" });
      const file = Dom.h("input", {
        type: "file", accept: ".json,.yaml,.yml,.txt", hidden: true,
        onchange: async () => { if (file.files[0]) area.value = await file.files[0].text(); },
      });
      return {
        content: Dom.h("div", {
          class: "form",
          ondragover: (event) => event.preventDefault(),
          ondrop: async (event) => {
            if (!event.dataTransfer.files[0]) return;
            event.preventDefault();
            area.value = await event.dataTransfer.files[0].text();
          },
        },
        Dom.h("p", { class: "hint" }, "Paste the URL of an OpenAPI document to get a collection for each group of the API, with all its requests. A cURL command works too, and so do the contents of an OpenAPI document (JSON or YAML), of a collection or environment file in the Postman format, or of a workspace file. You can also drop or choose the file."),
        area, Dom.h("span", {}, Dom.button("Choose file", () => file.click()), file)),
        actions: Dialogs.submitButton("Import"),
        submit: () => Notices.attempt(async () => close(await Api.post("imports", { workspace_id: store.workspaceId, content: area.value }))),
      };
    }, { wide: true });
  }

  /** One file with everything in a workspace, or in all of them. */
  static export(store) {
    return Dialogs.open("Export everything", (close) => {
      let source = `workspaces/${store.workspaceId}/export`;
      let secrets = false;
      return {
        content: Dom.h("div", { class: "form" },
          Dom.h("p", {}, "Saves every collection, request and environment, and the globals, in one file. Import the file to get them back as a new workspace."),
          store.workspaces.length > 1 && Dom.field("From", Dom.select(
            [[source, `This workspace (${store.workspace.name})`], ["workspaces/export", `All ${store.workspaces.length} workspaces`]],
            source, (value) => { source = value; })),
          Dom.checkbox("Include the values of secret variables", false, (value) => { secrets = value; }),
          Dom.h("p", { class: "hint" }, "Tokens and passwords typed under Credentials are always in the file, so take care who gets it. Attached files and the history are not.")),
        actions: Dialogs.submitButton("Export"),
        submit: () => { Dom.download(`${source}?include_secrets=${secrets}`); close(true); },
      };
    });
  }

  /** Asks where something goes; resolves with the id of another workspace. */
  static otherWorkspace(store, name) {
    return Dialogs.open(`Move “${name}” to another workspace`, (close) => {
      const others = store.workspaces.filter((item) => item.id !== store.workspaceId);
      let chosen = others[0].id;
      return {
        content: Dom.field("Workspace", Dom.select(others.map((item) => [item.id, item.name]), chosen, (value) => { chosen = Number(value); })),
        actions: Dialogs.submitButton("Move"),
        submit: () => close(chosen),
      };
    });
  }

  static snippet(context) {
    return Dialogs.open("Request as code", (close) => {
      const code = Dom.h("pre", { class: "snippet", tabIndex: 0 });
      const load = (language) => Notices.attempt(async () => {
        code.textContent = "";
        code.textContent = (await Api.post("exchanges/snippet", { ...context, language })).code;
      });
      load("curl");
      return {
        content: Dom.h("div", { class: "form" },
          Dom.field("Language", Dom.select([["curl", "cURL"], ["python", "Python (httpx)"], ["javascript", "JavaScript (fetch)"]], "curl", load)),
          code, Dom.h("p", { class: "hint" }, "Variables and credentials are filled in, so take care where you paste it.")),
        actions: Dialogs.submitButton("Copy"),
        submit: () => Notices.attempt(async () => {
          await navigator.clipboard.writeText(code.textContent);
          Notices.show("Copied.");
          close(true);
        }),
      };
    }, { wide: true, dismiss: "Close" });
  }

  static async cookies() {
    const cookies = await Notices.attempt(() => Api.get("cookies"));
    if (!cookies) return;
    await Dialogs.open("Cookies", (close) => ({
      content: cookies.length
        ? Dom.h("dl", { class: "header-list boxed" }, cookies.flatMap((item) => [Dom.h("dt", {}, `${item.domain}${item.path} ${item.name}`), Dom.h("dd", {}, item.value)]))
        : Dom.h("p", {}, "No API has set a cookie since Plumbline started."),
      actions: cookies.length ? Dialogs.submitButton("Forget all", "danger") : null,
      submit: () => Notices.attempt(async () => { await Api.remove("cookies"); close(true); }),
    }), { wide: true, dismiss: "Close" });
  }

  /** A menu next to a button. Items are [label, action] pairs or null for a line. */
  static menu(anchor, items) {
    const menu = Dom.h("div", { class: "menu", role: "menu" }, items.map((item) => item
      ? Dom.h("button", { type: "button", role: "menuitem", class: item[2] ?? "", onclick: () => { close(); item[1](); } }, item[0])
      : Dom.h("hr")));
    const close = () => {
      menu.remove();
      document.removeEventListener("pointerdown", outside, true);
      document.removeEventListener("keydown", keys, true);
    };
    const outside = (event) => { if (!menu.contains(event.target)) close(); };
    const keys = (event) => {
      const buttons = [...menu.querySelectorAll("button")];
      const index = buttons.indexOf(document.activeElement);
      if (event.key === "Escape" || event.key === "Tab") { close(); anchor.focus(); }
      else if (event.key === "ArrowDown") buttons[(index + 1) % buttons.length].focus();
      else if (event.key === "ArrowUp") buttons[(index + buttons.length - 1) % buttons.length].focus();
      else return;
      event.preventDefault();
    };
    document.body.append(menu);
    const place = anchor.getBoundingClientRect();
    menu.style.left = `${Math.min(place.left, innerWidth - menu.offsetWidth - 8)}px`;
    menu.style.top = `${place.bottom + menu.offsetHeight + 8 > innerHeight ? Math.max(8, place.top - menu.offsetHeight) : place.bottom}px`;
    document.addEventListener("pointerdown", outside, true);
    document.addEventListener("keydown", keys, true);
    menu.querySelector("button").focus();
  }
}
