/** Small helpers for building elements. Text is never read as HTML. */
export class Dom {
  /** Dom.h("button", {class: "x", onclick: fn}, "text", child) */
  static h(tag, properties = {}, ...children) {
    const element = document.createElement(tag);
    for (const [name, value] of Object.entries(properties ?? {})) {
      if (value === undefined || value === null || value === false) continue;
      if (name.startsWith("on")) element.addEventListener(name.slice(2), value);
      else if (name === "class") element.className = value;
      else if (name in element && name !== "list" && name !== "form") element[name] = value;
      else element.setAttribute(name, value === true ? "" : value);
    }
    element.append(...children.flat().filter((child) => child !== null && child !== undefined && child !== false));
    return element;
  }

  /** Replaces what is in the element, leaving out empty values. */
  static fill(element, ...children) {
    element.replaceChildren(...children.flat().filter((child) => child !== null && child !== undefined && child !== false));
  }

  /** Saves an answer of the API as a file. */
  static download(path) {
    Dom.h("a", { href: `/api/${path}`, download: "" }).click();
  }

  static svg(tag, attributes = {}, ...children) {
    const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
    element.append(...children);
    return element;
  }

  static button(label, onclick, properties = {}) {
    return Dom.h("button", { type: "button", class: "button", onclick, ...properties }, label);
  }

  static iconButton(symbol, label, onclick, properties = {}) {
    return Dom.h(
      "button",
      { type: "button", class: "icon-button", "aria-label": label, title: label, onclick, ...properties },
      symbol,
    );
  }

  /** A select with [value, label] pairs. */
  static select(choices, value, onchange, properties = {}) {
    const select = Dom.h(
      "select",
      { onchange: () => onchange(select.value), ...properties },
      choices.map(([key, label]) => Dom.h("option", { value: key }, label)),
    );
    select.value = value;
    return select;
  }

  static checkbox(label, checked, onchange) {
    const input = Dom.h("input", { type: "checkbox", checked, onchange: () => onchange(input.checked) });
    return Dom.h("label", { class: "check" }, input, Dom.h("span", {}, label));
  }

  static field(label, control, hint) {
    return Dom.h("label", { class: "field" }, Dom.h("span", { class: "field-label" }, label), control,
      hint && Dom.h("span", { class: "hint" }, hint));
  }

  static textInput(value, oninput, properties = {}) {
    const input = Dom.h("input", {
      type: "text", autocomplete: "off", spellcheck: false, autocapitalize: "off",
      ...properties, value: value ?? "", oninput: () => oninput(input.value),
    });
    return input;
  }

  /** A code field: Tab indents, Escape first lets Tab leave the field, and a new line keeps the indentation. */
  static code(value, oninput, properties = {}) {
    let leaving = false;
    const area = Dom.h("textarea", {
      class: "code", spellcheck: false, autocapitalize: "off", ...properties,
      oninput: () => oninput(area.value),
      onblur: () => { leaving = false; },
      onkeydown: (event) => {
        if (event.key === "Escape") leaving = true;
        else if (event.key === "Tab" && !event.shiftKey && !leaving) {
          event.preventDefault();
          area.setRangeText("  ", area.selectionStart, area.selectionEnd, "end");
          oninput(area.value);
        } else if (event.key === "Enter" && !event.ctrlKey && !event.metaKey && !event.isComposing) {
          const line = area.value.slice(0, area.selectionStart).split("\n").pop();
          const [indent] = line.match(/^[ \t]*/);
          if (!indent) return;
          event.preventDefault();
          document.execCommand("insertText", false, `\n${indent}`); // Can be undone, unlike setRangeText.
        }
      },
    });
    area.value = value ?? "";
    return area;
  }

  static formatBytes(count) {
    if (count < 1000) return `${count} B`;
    if (count < 1e6) return `${(count / 1000).toFixed(1)} kB`;
    return `${(count / 1e6).toFixed(1)} MB`;
  }

  static formatMs(ms) {
    if (ms >= 10000) return `${(ms / 1000).toFixed(1)} s`;
    return `${ms < 10 ? ms.toFixed(1) : Math.round(ms)} ms`;
  }

  /** The kind of method: reading, writing or removing. */
  static methodClass(method) {
    if (["GET", "HEAD", "OPTIONS"].includes(method)) return "method reads";
    return method === "DELETE" ? "method removes" : "method writes";
  }

  static method(method) {
    const short = { DELETE: "DEL", OPTIONS: "OPT", PATCH: "PTCH" }[method] ?? method.slice(0, 5);
    return Dom.h("span", { class: Dom.methodClass(method), title: method }, short);
  }
}
