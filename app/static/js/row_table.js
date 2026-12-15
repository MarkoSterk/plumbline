import { Dom } from "./dom.js";

/**
 * An editable list of rows with an empty row at the end. `columns` describe the
 * cells: {key, label, width, render(row, changed)}; without render, a text field.
 */
export class RowTable {
  constructor({ rows, columns, create, onchange, label, readPaste = false }) {
    Object.assign(this, { rows, columns, create, onchange, readPaste });
    this.element = Dom.h("div", { class: "rows", role: "group", "aria-label": label });
    const widths = columns.map((column) => column.width ?? "minmax(0, 1fr)").join(" ");
    this.element.style.setProperty("--columns", `28px ${widths} 28px`);
    this.draw();
  }

  draw() {
    this.element.replaceChildren(
      Dom.h("div", { class: "row head", "aria-hidden": "true" }, Dom.h("span"),
        this.columns.map((column) => Dom.h("span", {}, column.label)), Dom.h("span")),
      ...this.rows.map((row) => this.drawRow(row)),
    );
    this.addBlank();
  }

  addBlank() { this.element.append(this.drawRow(this.create(), true)); }

  drawRow(row, blank = false) {
    const changed = () => {
      if (blank) {
        blank = false;
        element.classList.remove("blank");
        this.rows.push(row);
        this.addBlank();
      }
      this.onchange();
    };
    const toggle = Dom.h("input", {
      type: "checkbox", checked: row.enabled, "aria-label": "Use this row",
      onchange: () => {
        row.enabled = toggle.checked;
        element.classList.toggle("off", !row.enabled);
        changed();
      },
    });
    const cells = this.columns.map((column) => column.render?.(row, changed) ?? Dom.textInput(
      row[column.key],
      (value) => { row[column.key] = value; changed(); },
      {
        "aria-label": column.label, placeholder: blank ? column.label : "",
        onpaste: (event) => this.paste(event, row, blank),
      },
    ));
    const element = Dom.h("div", { class: `row${blank ? " blank" : ""}${row.enabled ? "" : " off"}` }, toggle, cells,
      Dom.iconButton("×", "Remove row", () => {
        if (blank) return;
        this.rows.splice(this.rows.indexOf(row), 1);
        element.remove();
        this.onchange();
      }, { class: "icon-button remove" }));
    return element;
  }

  /** Several lines of "name: value" or "name=value" become several rows. */
  paste(event, row, blank) {
    const text = event.clipboardData.getData("text");
    if (!this.readPaste || !text.trim().includes("\n")) return;
    const pairs = text.split(/\r?\n/).map((line) => line.match(/^\s*([^:=]+?)\s*[:=]\s*(.*)$/)).filter(Boolean);
    if (!pairs.length) return;
    event.preventDefault();
    const added = pairs.map(([, key, value]) => ({ ...this.create(), key, value }));
    this.rows.splice(blank ? this.rows.length : this.rows.indexOf(row) + 1, 0, ...added);
    this.draw();
    this.onchange();
  }

  static pairs(rows, onchange, label) {
    return new RowTable({
      rows, onchange, label, readPaste: true,
      create: () => ({ key: "", value: "", enabled: true, description: "" }),
      columns: [
        { key: "key", label: "Name" },
        { key: "value", label: "Value", width: "minmax(0, 1.5fr)" },
        { key: "description", label: "Note", width: "minmax(0, .8fr)" },
      ],
    });
  }

  static variables(rows, onchange) {
    return new RowTable({
      rows, onchange, label: "Variables", readPaste: true,
      create: () => ({ key: "", value: "", enabled: true, secret: false }),
      columns: [
        { key: "key", label: "Variable" },
        {
          label: "Value", width: "minmax(0, 1.6fr)",
          render: (row, changed) => Dom.textInput(row.value, (value) => { row.value = value; changed(); }, {
            type: row.secret ? "password" : "text", "aria-label": "Value", class: "variable-value",
          }),
        },
        {
          label: "Secret", width: "64px",
          render: (row, changed) => {
            const box = Dom.h("input", {
              type: "checkbox", checked: row.secret, "aria-label": "Hide the value",
              onchange: () => {
                row.secret = box.checked;
                box.closest(".row").querySelector(".variable-value").type = row.secret ? "password" : "text";
                changed();
              },
            });
            return Dom.h("span", { class: "cell-center" }, box);
          },
        },
      ],
    });
  }
}
