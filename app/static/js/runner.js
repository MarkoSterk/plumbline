import { Api } from "./api.js";
import { Dom } from "./dom.js";
import { Exchange } from "./exchange.js";
import { Notices } from "./notices.js";

/** Sends the saved requests of a collection or folder one after another. */
export class Runner {
  constructor(tab, store, tabs) {
    Object.assign(this, { tab, store, tabs });
    this.rounds = 1;
    this.pause = 0;
    this.stopOnFailure = false;
    this.skipped = new Set();
    this.runId = null;
    this.running = false;
    this.workspaceId = store.workspaceId;
    this.element = Dom.h("div", { class: "settings-editor fill scroll" });
    // Results stay until the person goes back to choosing requests.
    this.showsResults = false;
    this.refresh = () => { if (!this.showsResults) this.drawPlan(); };
    this.draw();
  }

  attached() { this.store.addEventListener("change", this.refresh); this.refresh(); }
  detached() { this.store.removeEventListener("change", this.refresh); }

  requests() { return this.store.requestsIn(this.tab.collection_id, this.tab.folder_id ?? null); }

  draw() {
    const number = (value, properties, set) => {
      const input = Dom.h("input", { type: "number", value, ...properties, oninput: () => { if (input.value !== "" && input.validity.valid) set(Number(input.value)); } });
      return input;
    };
    this.action = Dom.button("Run", () => (this.running ? this.stop() : this.run()), { class: "button primary" });
    this.back = Dom.button("Choose requests", () => this.drawPlan(), { class: "button quiet", hidden: true });
    this.summary = Dom.h("p", { class: "run-summary", "aria-live": "polite" });
    this.list = Dom.h("ol", { class: "run-list" });
    this.element.replaceChildren(
      Dom.h("div", { class: "crumbs" }, Dom.h("h2", {}, `Run ${this.tab.name}`), Dom.h("span", { class: "spacer" }), this.back, this.action),
      Dom.h("div", { class: "form inline measured" },
        Dom.field("Rounds", number(1, { min: 1, max: 1000 }, (value) => { this.rounds = Math.floor(value); })),
        Dom.field("Pause between requests (ms)", number(0, { min: 0, max: 60000 }, (value) => { this.pause = value; })),
        Dom.checkbox("Stop at the first failure", false, (value) => { this.stopOnFailure = value; })),
      this.summary, this.list,
    );
  }

  drawPlan() {
    this.showsResults = false;
    this.back.hidden = true;
    this.action.textContent = "Run";
    this.summary.textContent = "";
    const requests = this.requests();
    this.list.replaceChildren(...(requests.length ? requests.map((request) => Dom.h("li", {},
      Dom.h("input", {
        type: "checkbox", checked: !this.skipped.has(request.id), "aria-label": `Run ${request.name}`,
        onchange: (event) => { if (event.target.checked) this.skipped.delete(request.id); else this.skipped.add(request.id); },
      }),
      Dom.method(request.method), Dom.h("span", { class: "run-name" }, [...request.path, request.name].join(" / ")))) : [
      Dom.h("p", { class: "empty" }, "There are no saved requests here yet."),
    ]));
  }

  async run() {
    const requests = this.requests().filter((request) => !this.skipped.has(request.id));
    if (!requests.length) { Notices.show("Choose at least one request to run."); return; }
    this.running = true;
    this.showsResults = true;
    this.back.hidden = true;
    this.action.textContent = "Stop";
    this.list.replaceChildren();
    const totals = { sent: 0, failed: 0, passedChecks: 0, checks: 0, ms: 0 };
    rounds: for (let round = 1; round <= this.rounds; round += 1) {
      if (this.rounds > 1) this.list.append(Dom.h("li", { class: "round" }, `Round ${round}`));
      for (const request of requests) {
        if (!this.running) break rounds;
        const ok = await this.step(request, totals);
        if (!ok && this.stopOnFailure) break rounds;
        if (this.pause) await new Promise((resolve) => { setTimeout(resolve, this.pause); });
      }
    }
    this.running = false;
    this.action.textContent = "Run again";
    this.back.hidden = false;
    await Notices.attempt(() => this.store.load());
    this.describe(totals, "Finished");
    this.store.dispatchEvent(new Event("sent"));
  }

  async step(request, totals) {
    const outcome = Dom.h("span", { class: "run-outcome" }, "…");
    const row = Dom.h("li", {}, Dom.method(request.method), Dom.h("span", { class: "run-name" }, [...request.path, request.name].join(" / ")), outcome);
    this.list.append(row);
    row.scrollIntoView({ block: "nearest" });
    this.runId = `run-${Date.now()}-${Math.random()}`;
    let result;
    let problem = "";
    try {
      const saved = await Api.get(`requests/${request.id}`);
      result = await Exchange.send({
        run_id: this.runId, workspace_id: this.workspaceId, request_id: request.id, draft: saved.draft, environment_id: this.store.environmentId,
        collection_id: saved.collection_id, folder_id: saved.folder_id,
      });
      problem = result.error?.message ?? "";
    } catch (error) {
      problem = error.message;
    }
    this.runId = null;
    const checks = result ? Exchange.checks(result) : [];
    const failedChecks = checks.filter((check) => !check.passed);
    const failedCaptures = result?.captured.filter((item) => item.error) ?? [];
    const ok = !problem && !failedChecks.length && !failedCaptures.length;
    totals.sent += 1;
    totals.failed += ok ? 0 : 1;
    totals.checks += checks.length;
    totals.passedChecks += checks.length - failedChecks.length;
    totals.ms += result?.duration_ms ?? 0;
    row.classList.add(ok ? "passed" : "not-passed");
    outcome.textContent = problem || [
      result.response.status, Dom.formatMs(result.duration_ms),
      checks.length ? `${checks.length - failedChecks.length}/${checks.length} checks` : "",
    ].filter(Boolean).join("  ");
    for (const check of failedChecks) row.append(Dom.h("p", { class: "run-detail" }, result.checks.includes(check) ? `${check.label}. Got: ${check.actual}` : `${check.label}: ${check.actual}`));
    for (const item of failedCaptures) row.append(Dom.h("p", { class: "run-detail" }, `${item.variable} was not captured: ${item.error}`));
    if (result?.history_id) {
      row.append(Dom.iconButton("↗", `Open ${request.name} with this response`, () => this.tabs.openHistory(result.history_id), { class: "icon-button" }));
    }
    this.describe(totals, "Running");
    return ok;
  }

  describe(totals, state) {
    const checks = totals.checks ? `, ${totals.passedChecks} of ${totals.checks} checks passed` : "";
    this.summary.textContent = `${state}: ${totals.sent} sent, ${totals.failed} failed${checks}, ${Dom.formatMs(totals.ms)} in total.`;
    this.summary.classList.toggle("has-failures", totals.failed > 0);
  }

  async stop() {
    this.running = false;
    if (this.runId) await Notices.attempt(() => Api.remove(`exchanges/${this.runId}`));
  }
}
