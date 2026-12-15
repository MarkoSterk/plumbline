/** Calls to the application's own API. */
export class Api {
  static async request(method, path, body) {
    const options = { method, headers: {} };
    if (body instanceof FormData) options.body = body;
    else if (body !== undefined) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
    let response;
    try {
      response = await fetch(`/api/${path}`, options);
    } catch {
      throw new Error("Plumbline's own server does not answer. Is it still running?");
    }
    if (response.ok) return response.status === 204 ? null : response.json();
    const problem = await response.json().catch(() => ({}));
    const first = Array.isArray(problem.data) ? problem.data[0] : null;
    const place = first?.loc?.slice(1).join(" › ");
    throw new Error(
      first ? `${place}: ${first.msg}` : problem.detail || problem.message || `Error ${response.status}`,
    );
  }

  static get(path) { return Api.request("GET", path); }
  static post(path, body) { return Api.request("POST", path, body); }
  static put(path, body) { return Api.request("PUT", path, body); }
  static remove(path) { return Api.request("DELETE", path); }

  static upload(file) {
    const form = new FormData();
    form.append("file", file);
    return Api.post("files", form);
  }
}
