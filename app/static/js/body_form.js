import { Api } from "./api.js";
import { Dom } from "./dom.js";
import { Notices } from "./notices.js";
import { RowTable } from "./row_table.js";

/** The request body in its different kinds. */
export class BodyForm {
  static MODES = [
    ["none", "None"], ["json", "JSON"], ["text", "Text"], ["form_data", "Form with files"],
    ["urlencoded", "URL-encoded form"], ["graphql", "GraphQL"], ["binary", "File"],
  ];

  static TEXT_TYPES = ["text/plain", "application/xml", "text/html", "text/csv", "application/javascript", "application/yaml"];

  constructor(body, onchange) {
    Object.assign(this, { body, onchange });
    this.element = Dom.h("div", { class: "fill" });
    this.draw();
  }

  set(key, value) { this.body[key] = value; this.onchange(); }

  draw() {
    const tools = Dom.h("div", { class: "toolbar" },
      Dom.select(BodyForm.MODES, this.body.mode, (value) => { this.set("mode", value); this.draw(); }, { "aria-label": "Kind of body" }));
    this.element.replaceChildren(tools, ...this.content(tools));
  }

  content(tools) {
    const { body } = this;
    switch (body.mode) {
      case "json": {
        const area = Dom.code(body.json_text, (value) => this.set("json_text", value), { "aria-label": "JSON body", placeholder: '{\n  "name": "{{name}}"\n}' });
        tools.append(Dom.button("Format", () => this.format(area), { class: "button quiet" }));
        return [area];
      }
      case "text": {
        const types = BodyForm.TEXT_TYPES.includes(body.text_type) ? BodyForm.TEXT_TYPES : [body.text_type, ...BodyForm.TEXT_TYPES];
        tools.append(Dom.select(types.map((type) => [type, type]), body.text_type, (value) => this.set("text_type", value), { "aria-label": "Content type" }));
        return [Dom.code(body.text, (value) => this.set("text", value), { "aria-label": "Text body" })];
      }
      case "urlencoded":
        return [RowTable.pairs(body.urlencoded, this.onchange, "Form fields").element];
      case "form_data":
        return [this.formTable().element];
      case "graphql":
        return [
          Dom.code(body.graphql_query, (value) => this.set("graphql_query", value), { "aria-label": "GraphQL query", placeholder: "query { … }" }),
          Dom.h("div", { class: "label-line" }, "Variables (JSON)"),
          Dom.code(body.graphql_variables, (value) => this.set("graphql_variables", value), { "aria-label": "GraphQL variables", class: "code short" }),
        ];
      case "binary":
        return [Dom.h("div", { class: "form" }, this.filePicker(body.file ? [body.file] : [], false, (files) => this.set("file", files[0] ?? null)))];
      default:
        return [Dom.h("p", { class: "empty" }, "This request has no body.")];
    }
  }

  format(area) {
    try {
      area.value = JSON.stringify(JSON.parse(area.value), null, 2);
      this.set("json_text", area.value);
    } catch (error) {
      Notices.show(`This is not valid JSON yet: ${error.message}`, "error");
    }
  }

  formTable() {
    return new RowTable({
      rows: this.body.form_data, onchange: this.onchange, label: "Form fields", readPaste: true,
      create: () => ({ key: "", value: "", enabled: true, description: "", is_file: false, files: [] }),
      columns: [
        { key: "key", label: "Name" },
        {
          label: "Kind", width: "76px",
          render: (row, changed) => {
            const select = Dom.select([["text", "Text"], ["file", "File"]], row.is_file ? "file" : "text", (value) => {
              row.is_file = value === "file";
              changed();
              select.closest(".row").querySelector(".form-value").replaceChildren(this.formValue(row, changed));
            }, { "aria-label": "Kind" });
            return select;
          },
        },
        {
          label: "Value", width: "minmax(0, 1.8fr)",
          render: (row, changed) => Dom.h("span", { class: "form-value" }, this.formValue(row, changed)),
        },
      ],
    });
  }

  formValue(row, changed) {
    if (!row.is_file) return Dom.textInput(row.value, (value) => { row.value = value; changed(); }, { "aria-label": "Value" });
    return this.filePicker(row.files, true, (files) => { row.files = files; changed(); });
  }

  filePicker(files, multiple, onpick) {
    const names = Dom.h("span", { class: "file-names" });
    const show = () => {
      names.textContent = files.length
        ? files.map((file) => `${file.name} (${Dom.formatBytes(file.size)})`).join(", ") : "No file chosen";
    };
    const input = Dom.h("input", {
      type: "file", multiple, hidden: true,
      onchange: () => Notices.attempt(async () => {
        names.textContent = "Reading…";
        try {
          const stored = [];
          for (const file of input.files) stored.push(await Api.upload(file));
          files = stored.map(({ id, name, size }) => ({ id, name, size }));
          onpick(files);
        } finally {
          input.value = "";
          show();
        }
      }),
    });
    show();
    return Dom.h("span", { class: "file-picker" }, Dom.button("Choose file", () => input.click()), input, names);
  }
}
