import { Dashboard, el } from "./dashboard.js";
import { field, operationId, projectTools, scopePicker, transferImport } from "./editor.js";

const contract = fetch(new URL("./contract.json", import.meta.url)).then(
  (response) => response.json(),
);
export class UrDashPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.epoch = 0;
  }
  set hass(value) {
    const changed = this.ha?.connection !== value.connection;
    this.ha = value;
    if (this.isConnected && changed) this.navigate();
    else this.dashboard?.setViewerName(value.user?.name);
  }
  set route(value) {
    if (this.routeInfo?.path === value?.path) return;
    this.routeInfo = value;
    if (this.isConnected && this.ha) this.navigate();
  }
  connectedCallback() {
    if (this.ha) this.navigate();
  }
  disconnectedCallback() {
    this.reset();
  }
  reset() {
    this.epoch++;
    this.dashboard?.dispose();
    this.dashboard = null;
    this.unsubscribe?.().catch(() => {});
    this.unsubscribe = null;
    this.removeDisconnectListener?.();
    this.removeDisconnectListener = null;
  }
  ws(name, fields = {}) {
    return this.ha.callWS({ type: "urdash/" + name, ...fields });
  }
  status(message) {
    if (this.notice) this.notice.textContent = message;
  }
  button(text, fn, primary = false) {
    const btn = el("button", text);
    if (primary) btn.className = "primary";
    btn.onclick = async () => {
      btn.disabled = true;
      try {
        await fn();
      } catch (err) {
        this.status(err.message || "Connection lost. Reload to refresh.");
        if (err.code === "stale_revision" && this.editing) {
          this.notice.append(
            " ",
            this.button("Reload project", () => this.edit(this.editing)),
          );
        }
      } finally {
        btn.disabled = false;
      }
    };
    return btn;
  }
  frame(title) {
    this.reset();
    this.editing = null;
    const css = el("link");
    css.rel = "stylesheet";
    css.href = new URL("./panel.css", import.meta.url);
    this.main = el("main");
    const header = el("header");
    header.append(el("h1", title));
    this.notice = el("div");
    this.notice.setAttribute("role", "status");
    this.main.append(header, this.notice);
    this.shadowRoot.replaceChildren(css, this.main);
    return this.epoch;
  }
  async navigate() {
    await this.openPublished(location.pathname.split("/")[2]);
  }
  async openPublished(pid) {
    try {
      if (pid) {
        this.frame("Published dashboard");
        await this.watch(pid, false);
      } else await this.home();
    } catch (e) {
      this.status(e.message || "Unable to open dashboard.");
    }
  }
  async home() {
    const epoch = this.frame("UrDash");
    const [projects, catalog] = await Promise.all([
      this.ws("projects/list"),
      this.ws("capabilities/list"),
    ]);
    if (this.epoch !== epoch) return;
    const list = el("section");
    list.append(el("h2", "Projects"));
    for (const p of projects) {
      const row = el("div");
      if (p.owner) row.append(this.button(p.title, () => this.edit(p.id)));
      if (p.published) {
        const link = el("a", p.owner ? "Open published dashboard" : p.title);
        link.href = "/urdash/" + p.id;
        row.append(link);
      }
      list.append(row);
    }
    if (!projects.length)
      list.append(el("p", "Your projects will appear here."));
    const form = el("form");
    form.append(el("h2", "Create a project"));
    const title = field(form, "Project name"),
      brief = field(form, "Describe your dashboard", "textarea");
    title.required = true;
    brief.required = true;
    title.maxLength = 160;
    brief.maxLength = 4000;
    const chosen = scopePicker(form, catalog);
    const create = el("button", "Create and generate");
    create.className = "primary";
    form.append(create);
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (!chosen.size) {
        this.status("Select at least one entity.");
        return;
      }
      create.disabled = true;
      try {
        const p = await this.ws("projects/create", {
          title: title.value,
          brief: brief.value,
          scope: [...chosen],
        });
        await this.generate(p.projectId, p.version);
      } catch (e) {
        this.status(e.message || "Could not generate dashboard.");
      } finally {
        create.disabled = false;
      }
    };
    const section = el("section");
    section.append(form);
    this.main.append(list, section, transferImport(this, catalog));
  }
  async generate(pid, version, refinement = {}) {
    const epoch = this.frame("Generating dashboard");
    let jobId;
    try {
      ({ jobId } = await this.ws("generation/start", {
        projectId: pid,
        expectedVersion: version,
        ...refinement,
      }));
    } catch (error) {
      if (epoch === this.epoch) await this.edit(pid);
      throw error;
    }
    if (epoch !== this.epoch) return;
    this.main.append(
      this.button("Cancel", () =>
        this.ws("generation/cancel", { projectId: pid, jobId }),
      ),
    );
    while (epoch === this.epoch) {
      const job = await this.ws("generation/status", { projectId: pid, jobId });
      if (epoch !== this.epoch) return;
      this.status(job.status);
      if (job.status === "completed") {
        await this.edit(pid);
        return;
      }
      if (job.status === "failed" || job.status === "canceled") {
        await this.edit(pid);
        const message =
          job.diagnostic?.message ||
          (job.status === "canceled"
            ? "Generation canceled."
            : "Generation failed.");
        this.status(message);
        if (job.status === "failed")
          this.notice.append(
            " ",
            this.button("Retry generation", async () => {
              const project = await this.ws("projects/get", { projectId: pid });
              await this.generate(pid, project.version, refinement);
            }),
          );
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, 350));
    }
  }
  async edit(pid) {
    const epoch = this.frame("Dashboard editor");
    this.editing = pid;
    const p = await this.ws("projects/get", { projectId: pid });
    if (epoch !== this.epoch) return;
    const tools = el("div");
    tools.className = "tools";
    tools.append(
      this.button("Projects", () => this.home()),
      this.button("Generate again", () => this.generate(pid, p.version)),
    );
    if (p.draft) {
      const op = operationId();
      tools.append(
        this.button(
          "Publish revision",
          async () => {
            const result = await this.ws("publication/publish", {
              projectId: pid,
              expectedVersion: p.version,
              revisionId: p.draft,
              operationId: op,
            });
            await this.edit(pid);
            this.status("Published revision " + result.revisionId);
          },
          true,
        ),
      );
    }
    if (p.published) {
      const link = el("a", "Open published dashboard");
      link.href = "/urdash/" + pid;
      tools.append(link);
    }
    this.main.append(tools);
    const sharing = el(
      "label",
      "Viewer Home Assistant user IDs (comma-separated)",
    );
    const users = el("input");
    users.value = p.viewers.join(", ");
    sharing.append(users);
    this.main.append(
      sharing,
      this.button("Save viewers", async () => {
        await this.ws("projects/share", {
          projectId: pid,
          expectedVersion: p.version,
          viewers: users.value
            .split(",")
            .map((v) => v.trim())
            .filter(Boolean),
        });
        await this.edit(pid);
        this.status("Viewer access updated.");
      }),
    );
    if (p.draft) {
      this.main.append(
        el("p", `Draft ${p.draft} · Preview controls are simulated.`),
      );
      for (const warning of p.diagnostics)
        this.main.append(el("p", warning.message || warning));
      await this.watch(pid, true);
    }
    if (epoch === this.epoch) await projectTools(this, p);
  }
  async watch(pid, preview) {
    const epoch = this.epoch,
      rules = await contract;
    if (epoch !== this.epoch) return;
    const host = el("section");
    host.className = "stage";
    if (preview) {
      const tools = el("nav");
      tools.setAttribute("aria-label", "Preview width");
      for (const [name, width] of [
        ["Phone", 390],
        ["Tablet", 768],
        ["Desktop", 1152],
      ]) {
        tools.append(
          this.button(name, () => {
            host.style.width = width + "px";
            host.style.maxWidth = "none";
          }),
        );
      }
      this.main.append(tools);
    }
    const viewport = el("div");
    viewport.className = "viewport";
    viewport.append(host);
    this.main.append(viewport);
    const view = new Dashboard(
      host,
      rules,
      async (revisionId, actionId, input, risk) => {
        const command = { projectId: pid, revisionId, actionId, input };
        try {
          if (risk === "confirm") {
            const request = await this.ws("actions/prepare", command);
            if (!globalThis.confirm(`Start ${request.device}?`))
              return { status: "canceled" };
            command.confirmation = request.confirmation;
          }
          return await this.ws("actions/invoke", command);
        } catch (e) {
          if (e.code === "stale_revision") await this.navigate();
          throw e;
        }
      },
      (message) => this.status(message),
      preview,
      this.ha.locale?.language,
      (revisionId, bindingId) =>
        this.ws("dashboard/history", {
          projectId: pid,
          preview,
          revisionId,
          bindingId,
        }),
      this.ha.config?.time_zone,
      async (revisionId, assetId, signal) => {
        const query = new URLSearchParams({
          revision: revisionId,
          preview: preview ? "1" : "0",
        });
        const result = await this.ha.fetchWithAuth(
          `/api/urdash/images/${pid}/${assetId}?${query}`,
          { signal },
        );
        if (!result.ok) throw new Error("Image unavailable.");
        return result.blob();
      },
      (revisionId, bindingId) =>
        this.ws("dashboard/details", {
          projectId: pid,
          preview,
          revisionId,
          bindingId,
        }),
      (entityId) =>
        (document.querySelector("home-assistant") || this).dispatchEvent(
          new CustomEvent("hass-more-info", {
            detail: { entityId },
            bubbles: true,
            composed: true,
          }),
        ),
    );
    view.setViewerName(this.ha.user?.name);
    view.relativeStep = (revisionId, actionId, direction) =>
      this.ws("actions/step", { projectId: pid, revisionId, actionId, direction });
    view.fetchCountdown = (revisionId, bindingId) =>
      this.ws("dashboard/calendar", { projectId: pid, revisionId, bindingId, preview });
    this.dashboard = view;
    const connection = this.ha.connection;
    const offline = () => {
      view.clear();
      this.status("Connection lost. Waiting for a fresh dashboard snapshot.");
    };
    connection.addEventListener("disconnected", offline);
    this.removeDisconnectListener = () =>
      connection.removeEventListener("disconnected", offline);
    const unsub = await connection.subscribeMessage(
      (event) => {
        if (epoch !== this.epoch) return;
        if (event.kind === "closed") {
          view.dispose();
          this.status("Dashboard unavailable.");
          return;
        }
        if (event.kind === "snapshot" && !view.revision) this.status("");
        view.event(event);
      },
      { type: "urdash/dashboard/subscribe", projectId: pid, preview },
    );
    if (epoch === this.epoch) this.unsubscribe = unsub;
    else await unsub();
  }
}
customElements.define("urdash-panel", UrDashPanel);
