/** Request drafts in the shape the API expects, and the URL field's text. */
export class Drafts {
  static empty() {
    return {
      method: "GET", url: "", params: [], headers: [], auth: Drafts.auth("inherit"),
      body: {
        mode: "none", json_text: "", text: "", text_type: "text/plain", form_data: [],
        urlencoded: [], graphql_query: "", graphql_variables: "", file: null,
      },
      options: { follow_redirects: true, verify_tls: true, use_cookies: true, timeout_seconds: 30 },
      checks: [], captures: [], tests: Drafts.tests(), description: "",
    };
  }

  static auth(type) {
    return { type, token: "", username: "", password: "", key: "", value: "", placement: "header" };
  }

  static tests() { return { language: "python", python: "", javascript: "", enabled: true }; }

  /** Tabs remembered by an earlier version have no tests yet. */
  static complete(tab) {
    if (tab.kind !== "request" || tab.draft.tests) return;
    tab.draft.tests = Drafts.tests();
    const saved = JSON.parse(tab.saved);
    if (saved) tab.saved = JSON.stringify({ ...saved, tests: Drafts.tests() });
  }

  static pair() { return { key: "", value: "", enabled: true, description: "" }; }

  static shownUrl(draft) {
    const query = draft.params.filter((row) => row.enabled && (row.key || row.value))
      .map((row) => (row.value ? `${row.key}=${row.value}` : row.key)).join("&");
    return query ? `${draft.url}?${query}` : draft.url;
  }

  /** Takes the typed URL apart; rows that are turned off or described stay. */
  static applyUrl(draft, text) {
    const mark = text.indexOf("?");
    draft.url = mark < 0 ? text : text.slice(0, mark);
    const pieces = mark < 0 ? [] : text.slice(mark + 1).split("&");
    const typed = pieces.filter((piece, index) => piece || index < pieces.length - 1).map((piece) => {
      const equals = piece.indexOf("=");
      return equals < 0 ? [piece, ""] : [piece.slice(0, equals), piece.slice(equals + 1)];
    });
    const rows = [];
    for (const row of draft.params) {
      if (!row.enabled) rows.push(row);
      else if (typed.length) {
        const [key, value] = typed.shift();
        rows.push({ ...row, key, value });
      }
    }
    for (const [key, value] of typed) rows.push({ ...Drafts.pair(), key, value });
    draft.params = rows;
  }
}
