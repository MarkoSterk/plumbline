import { Outline } from "./outline.js";

/**
 * The elements in an XML text, with the comments, instructions and loose
 * texts between them. An element that only has text is a single line.
 */
export class XmlOutline extends Outline {
  static TEXTS = [Node.TEXT_NODE, Node.CDATA_SECTION_NODE];

  static isXml(type, text) {
    return type !== "text/html" && (/[/+]xml$/.test(type) || /^\s*<\?xml\s/.test(text));
  }

  /** The outline of a well-formed document; null for any other text. */
  static of(text) {
    // Reading it runs no scripts and loads nothing the document refers to.
    const page = new DOMParser().parseFromString(text.trimStart(), "application/xml");
    const failed = page.getElementsByTagNameNS("http://www.w3.org/1999/xhtml", "parsererror").length > 0;
    return failed ? null : new XmlOutline(page);
  }

  constructor(page) {
    super();
    this.nodes = [];
    this.parents = [];
    this.sizes = [];
    this.afters = [];
    this.add(page, -1);
    this.count = this.nodes.length;
    this.begin();
  }

  add(node, parent) {
    const item = this.nodes.length;
    this.nodes.push(node);
    this.parents.push(parent);
    const inside = XmlOutline.text(node) === null ? XmlOutline.inside(node) : [];
    this.sizes.push(inside.length);
    this.afters.push(0);
    for (const child of inside) this.add(child, item);
    this.afters[item] = this.nodes.length;
  }

  /** What is in a node, without the spaces that only indent it. */
  static inside(node) {
    return [...node.childNodes].filter((child) => !XmlOutline.TEXTS.includes(child.nodeType) || child.data.trim());
  }

  /** The text of a node that has nothing else in it, or null. */
  static text(node) {
    if (node.nodeType === Node.DOCUMENT_TYPE_NODE || node.nodeType === Node.DOCUMENT_NODE) return null;
    if (node.nodeType !== Node.ELEMENT_NODE) return node.data;
    if (!node.firstChild) return null;
    for (let child = node.firstChild; child; child = child.nextSibling) if (!XmlOutline.TEXTS.includes(child.nodeType)) return null;
    return node.textContent;
  }

  /** On one line: line breaks and indentation become single spaces. */
  static flat(text) { return text.replace(/\s+/g, " ").trim(); }

  mark(item) {
    const { nodeType } = this.nodes[item];
    if (this.sizes[item]) return ["element", "<>"];
    return [{ [Node.ELEMENT_NODE]: "string", [Node.TEXT_NODE]: "string", [Node.CDATA_SECTION_NODE]: "string" }[nodeType] ?? "note", ""];
  }

  name(item) {
    const node = this.nodes[item];
    if (node.nodeType === Node.DOCUMENT_NODE) return "XML";
    return node.nodeType === Node.ELEMENT_NODE ? node.nodeName : null;
  }

  parts(item) {
    const node = this.nodes[item];
    const text = XmlOutline.flat(XmlOutline.text(node) ?? "");
    switch (node.nodeType) {
      case Node.DOCUMENT_NODE: return [["index", "XML"]];
      case Node.DOCUMENT_TYPE_NODE: return [["note", `<!DOCTYPE ${node.name}>`]];
      case Node.COMMENT_NODE: return [["note", `<!-- ${text} -->`]];
      case Node.PROCESSING_INSTRUCTION_NODE: return [["note", `<?${node.target} ${text}?>`]];
      case Node.ELEMENT_NODE: return [
        ["name", node.nodeName],
        ...Array.from(node.attributes, ({ name, value }) => [["sign", "  "], ["attribute", name], ["sign", "="], ["number", `"${XmlOutline.flat(value)}"`]]).flat(),
        ...(text ? [["sign", ": "], ["string", text]] : []),
      ];
      default: return [["string", text]];
    }
  }

  /** The text of what is only text, and the XML of everything else. */
  copy(item) {
    const node = this.nodes[item];
    return XmlOutline.text(node) ?? new XMLSerializer().serializeToString(node);
  }
}
