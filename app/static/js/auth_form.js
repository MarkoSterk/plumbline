import { Dom } from "./dom.js";

/** Credentials of a request, folder or collection. */
export class AuthForm {
  constructor(auth, onchange, { canInherit = true } = {}) {
    Object.assign(this, { auth, onchange });
    this.choices = [
      ...(canInherit ? [["inherit", "Same as the folder or collection"]] : []),
      ["none", "None"], ["bearer", "Bearer token"], ["basic", "Basic (user name and password)"], ["api_key", "API key"],
    ];
    this.element = Dom.h("div", { class: "form" });
    this.draw();
  }

  input(key, properties) {
    return Dom.textInput(this.auth[key], (value) => { this.auth[key] = value; this.onchange(); }, { class: "mono", ...properties });
  }

  secret(key) {
    const input = this.input(key, { type: "password" });
    const show = Dom.button("Show", () => {
      const hidden = input.type === "password";
      input.type = hidden ? "text" : "password";
      show.textContent = hidden ? "Hide" : "Show";
    }, { class: "button quiet" });
    return Dom.h("span", { class: "joined" }, input, show);
  }

  fields() {
    switch (this.auth.type) {
      case "bearer":
        return [Dom.field("Token", this.secret("token"), "Sent as Authorization: Bearer …")];
      case "basic":
        return [Dom.field("User name", this.input("username")), Dom.field("Password", this.secret("password"))];
      case "api_key":
        return [
          Dom.field("Name", this.input("key", { placeholder: "X-API-Key" })),
          Dom.field("Value", this.secret("value")),
          Dom.field("Send in", Dom.select([["header", "Header"], ["query", "Query parameter"]], this.auth.placement,
            (value) => { this.auth.placement = value; this.onchange(); })),
        ];
      case "inherit":
        return [Dom.h("p", { class: "hint" }, "Set credentials once on the collection or a folder and every request in it uses them.")];
      default:
        return [];
    }
  }

  draw() {
    this.element.replaceChildren(
      Dom.field("Credentials", Dom.select(this.choices, this.auth.type, (value) => {
        this.auth.type = value;
        this.draw();
        this.onchange();
      })),
      ...this.fields(),
    );
  }
}
