import { Dashboard, el } from "./dashboard.js";
import { field, operationId, projectTools, referencePicker, scopePicker, transferImport } from "./editor.js";
import { projectLibrary, promptExamples, studioElement, studioHeader, studioHeading, studioLink, studioProgress } from "./studio.js";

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
    this.releaseReference?.();
    this.releaseReference = null;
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
  status(message, tone = "info") {
    if (this.notice) {
      this.notice.dataset.tone = tone;
      this.notice.textContent = message;
    }
  }
  button(text, fn, primary = false) {
    const btn = el("button", text);
    btn.type = "button";
    if (primary) btn.className = "primary";
    btn.onclick = async () => {
      btn.disabled = true;
      try {
        await fn();
      } catch (err) {
        this.status(err.message || "Connection lost. Reload to refresh.", "error");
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
  frame(title, { page, description } = {}) {
    this.reset();
    this.editing = null;
    const css = el("link");
    css.rel = "stylesheet";
    css.href = new URL("./panel.css", import.meta.url);
    this.main = el("main");
    this.notice = el("div");
    this.notice.setAttribute("role", "status");
    this.toggleAttribute("data-urdash-studio", Boolean(page));
    if (page) {
      const style = el("link");
      style.rel = "stylesheet";
      style.href = new URL("./studio.css", import.meta.url);
      this.main.dataset.studio = page;
      this.pageHeading = studioHeading(title, description, page === "library" ? "studio-hero" : undefined);
      this.notice.className = "studio-notice";
      this.main.append(studioHeader(this), this.pageHeading, this.notice);
      this.shadowRoot.replaceChildren(css, style, this.main);
    } else {
      const header = el("header");
      header.append(el("h1", title));
      this.main.append(header, this.notice);
      this.shadowRoot.replaceChildren(css, this.main);
    }
    return this.epoch;
  }
  focusHeading() {
    this.pageHeading?.querySelector("h1")?.focus();
  }
  async navigate() {
    await this.openPublished(location.pathname.split("/")[2]);
  }
  async openPublished(pid) {
    try {
      if (pid) {
        this.frame("Published dashboard");
        await this.watch(pid, false);
      } else await this.home(false);
    } catch (e) {
      this.status(e.message || "Unable to open dashboard.");
    }
  }
  async home(focus = true) {
    const epoch = this.frame("Build a Home Assistant dashboard", {
      page: "library",
      description: "Describe your dashboard, choose the Home Assistant entities it can use, and preview before publishing.",
    });
    if (focus) this.focusHeading();
    const loading = studioProgress("Loading your workspace", "Getting projects and available entities from Home Assistant.");
    this.main.append(loading.panel);
    let projects, catalog;
    try {
      [projects, catalog] = await Promise.all([
        this.ws("projects/list"),
        this.ws("capabilities/list"),
      ]);
    } catch (error) {
      if (this.epoch !== epoch) return;
      loading.panel.remove();
      this.status(error.message || "Could not load your workspace.", "error");
      this.notice.append(" ", this.button("Try again", () => this.home()));
      return;
    }
    if (this.epoch !== epoch) return;
    const layout = studioElement("div", "studio-home-grid");
    const form = studioElement("form", "studio-surface studio-composer");
    form.append(el("h2", "New project"));
    const title = field(form, "Project name");
    const brief = field(form, "Describe your dashboard", "textarea");
    title.required = true;
    title.placeholder = "Kitchen";
    brief.placeholder = "Show kitchen temperature and give me a quick way to dim the lights.";
    title.maxLength = 160;
    brief.maxLength = 4000;
    brief.rows = 4;
    form.append(promptExamples(title, brief, this.ha.locale?.language));
    const image = referencePicker(form);
    this.releaseReference = image.clear;
    const chosen = scopePicker(form, catalog);
    const actions = studioElement("div", "studio-actions");
    const create = studioElement("button", "primary", "Create and generate");
    create.type = "submit";
    const problem = studioElement("p", "studio-form-error");
    problem.setAttribute("role", "alert");
    actions.append(problem, create);
    form.append(actions);
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (!title.value.trim() || (!brief.value.trim() && !image.file) || !chosen.size) {
        problem.textContent = !title.value.trim()
          ? "Enter a project name."
          : !brief.value.trim() && !image.file
            ? "Describe your dashboard or choose a reference image."
            : "Approve at least one entity to continue.";
        return;
      }
      problem.textContent = "";
      create.disabled = true;
      try {
        const fields = { title: title.value.trim(), brief: brief.value.trim(), scope: [...chosen] };
        const file = image.file;
        const p = file
          ? await this.startReference(fields, file)
          : await this.ws("projects/create", fields);
        if (epoch === this.epoch) await this.generate(p.projectId, p.version, {}, p.jobId);
      } catch (e) {
        if (epoch === this.epoch) problem.textContent = e.message || "Could not create the project.";
      } finally {
        create.disabled = false;
      }
    };
    const library = studioElement("aside", "studio-library-column");
    library.append(projectLibrary(this, projects));
    const importer = transferImport(this, catalog);
    importer.className = "studio-surface studio-import";
    library.append(importer);
    layout.append(form, library);
    loading.panel.replaceWith(layout);
  }
  async startReference(fields, file) {
    const body = new FormData();
    const language = this.ha.locale?.language ?? "";
    const locale = /^zh[-_](?:Hant|TW|HK)\b/i.test(language) ? "zh-Hant" : undefined;
    body.append("request", JSON.stringify({ ...fields, ...(locale && { locale }) }));
    body.append("image", file);
    const result = await this.ha.fetchWithAuth("/api/urdash/reference-generation", { method: "POST", body });
    const data = await result.json();
    if (!result.ok) throw new Error(data.message || "Could not start generation from the reference.");
    return data;
  }
  async generate(pid, version, refinement = {}, existingJob) {
    const title = refinement.baseRevisionId ? "Refining your draft" : "Generating your dashboard";
    const epoch = this.frame(title, { page: "generate" });
    this.focusHeading();
    const work = studioProgress("Starting generation", existingJob
      ? "Analyzing the reference and preparing a dashboard from approved entities."
      : "Preparing the brief and approved entities.");
    this.main.append(work.panel);
    let jobId = existingJob;
    const issue = async (message, failed) => {
      if (epoch !== this.epoch) return;
      await this.edit(pid);
      if (this.editing !== pid) return;
      this.status(
        failed && existingJob ? message + " Choose the reference again to retry." : message,
        failed ? "error" : "info",
      );
      if (failed && !existingJob)
        this.notice.append(" ", this.button("Retry generation", async () => {
          const project = await this.ws("projects/get", { projectId: pid });
          await this.generate(pid, project.version, refinement);
        }));
    };
    try {
      if (!jobId) ({ jobId } = await this.ws("generation/start", {
        projectId: pid,
        expectedVersion: version,
        ...refinement,
      }));
    } catch (error) {
      await issue(error.message || "Could not start generation.", true);
      return;
    }
    if (epoch !== this.epoch) return;
    let cancelling = false;
    const cancel = this.button("Cancel", async () => {
      await this.ws("generation/cancel", { projectId: pid, jobId });
      cancelling = true;
      work.heading.textContent = "Canceling generation";
      work.description.textContent = "Returning to the project when generation stops.";
    });
    work.panel.append(cancel);
    while (epoch === this.epoch) {
      let job;
      try {
        job = await this.ws("generation/status", { projectId: pid, jobId });
      } catch {
        if (epoch !== this.epoch) return;
        const reconnecting = "Connection interrupted. Waiting for an update on this generation.";
        if (work.description.textContent !== reconnecting) work.description.textContent = reconnecting;
        await new Promise((resolve) => setTimeout(resolve, 1500));
        continue;
      }
      if (epoch !== this.epoch) return;
      if (job.status === "completed") {
        await this.edit(pid);
        return;
      }
      if (job.status === "failed" || job.status === "canceled") {
        await issue(job.diagnostic?.message || (job.status === "failed" ? "Generation failed." : "Generation canceled."), job.status === "failed");
        return;
      }
      const message = job.status === "queued"
        ? "Waiting for the generation service."
        : existingJob ? "Analyzing the reference and building a layout from approved entities."
          : "Building the layout and checking its bindings. Your preview will open when it’s ready.";
      if (!cancelling && work.description.textContent !== message) {
        work.heading.textContent = job.status === "queued" ? "In queue" : "Building the preview";
        work.description.textContent = message;
      }
      await new Promise((resolve) => setTimeout(resolve, 350));
    }
  }
  async edit(pid) {
    const epoch = this.frame("Opening project", { page: "editor" });
    this.editing = pid;
    const loading = studioProgress("Loading project", "Getting the draft and publication details from Home Assistant.");
    this.main.append(loading.panel);
    let p;
    try {
      p = await this.ws("projects/get", { projectId: pid });
    } catch (error) {
      if (epoch !== this.epoch) return;
      loading.panel.remove();
      this.status(error.message || "Could not open the project.", "error");
      this.notice.append(" ", this.button("Try again", () => this.edit(pid)));
      return;
    }
    if (epoch !== this.epoch) return;
    this.pageHeading.querySelector("h1").textContent = p.title;
    this.focusHeading();
    const tools = studioElement("div", "studio-actions studio-project-actions");
    tools.append(this.button("Projects", () => this.home()));
    if (p.draft) {
      const op = operationId();
      tools.append(this.button("Publish revision", async () => {
        await this.ws("publication/publish", {
          projectId: pid,
          expectedVersion: p.version,
          revisionId: p.draft,
          operationId: op,
        });
        await this.edit(pid);
        this.status("Dashboard published.", "success");
      }, true));
    }
    if (p.published) tools.append(studioLink("Open published dashboard", "/urdash/" + pid));
    this.pageHeading.append(tools);

    const layout = studioElement("div", "studio-editor-grid");
    const preview = studioElement("section", "studio-surface studio-preview");
    const bar = studioElement("div", "studio-preview-heading");
    const title = el("h2", "Preview");
    title.id = "studio-preview-heading";
    preview.setAttribute("aria-labelledby", title.id);
    bar.append(title);
    if (p.draft) {
      bar.append(studioElement("span", "studio-preview-mode", "Simulated controls"));
      preview.append(bar);
      for (const warning of p.diagnostics ?? [])
        preview.append(studioElement("p", "studio-warning", warning.message || warning));
    } else {
      const empty = studioElement("div", "studio-preview-empty");
      empty.append(el("h3", "No draft yet"),
        el("p", "Generate a draft from a prompt or reference. You can try its controls before publishing."));
      if (p.brief?.trim()) empty.append(this.button("Generate again", () => this.generate(pid, p.version), true));
      preview.append(bar, empty);
    }

    const inspector = studioElement("aside", "studio-inspector");
    inspector.setAttribute("aria-label", "Project tools");
    inspector.tabIndex = -1;
    const jump = this.button("Project tools", () => inspector.focus());
    jump.className = "studio-jump-tools";
    tools.append(jump);
    const inspectorLoading = studioElement("p", "studio-surface", "Loading project tools…");
    inspectorLoading.setAttribute("role", "status");
    inspector.append(inspectorLoading);
    layout.append(preview, inspector);
    loading.panel.replaceWith(layout);
    const sharing = studioElement("details", "studio-tool");
    sharing.append(el("summary", "Share with viewers"));
    const users = field(sharing, "Viewer Home Assistant user IDs (comma-separated)");
    users.value = (p.viewers ?? []).join(", ");
    sharing.append(this.button("Save viewers", async () => {
      await this.ws("projects/share", {
        projectId: pid, expectedVersion: p.version,
        viewers: users.value.split(",").map((value) => value.trim()).filter(Boolean),
      });
      await this.edit(pid);
      this.status("Viewer access updated.", "success");
    }));
    const toolLoad = projectTools(this, p, inspector).then(() => {
      if (epoch !== this.epoch) return;
      inspector.append(sharing);
      if (p.draft && p.brief?.trim()) inspector.append(this.button("Generate again", () => this.generate(pid, p.version)));
    }).catch((error) => {
      if (epoch !== this.epoch) return;
      inspector.append(sharing, studioElement("p", "studio-warning", error.message || "Could not load project tools."),
        this.button("Reload project", () => this.edit(pid)));
    }).finally(() => inspectorLoading.remove());
    const previewLoad = p.draft && this.watch(pid, true, preview).catch((error) => {
      if (epoch !== this.epoch) return;
      preview.querySelector(".viewport")?.remove();
      preview.append(studioElement("p", "studio-warning", error.message || "Could not load the preview."),
        this.button("Reload project", () => this.edit(pid)));
    });
    await Promise.all([previewLoad, toolLoad]);
  }
  async watch(pid, preview, container = this.main) {
    const epoch = this.epoch,
      rules = await contract;
    if (epoch !== this.epoch) return;
    const host = el("section");
    host.className = "stage";
    const viewport = el("div");
    viewport.className = "viewport";
    if (preview) {
      const tools = studioElement("div", "studio-preview-sizes");
      tools.setAttribute("role", "group");
      tools.setAttribute("aria-label", "Preview width");
      for (const [name, width] of [
        ["Fit", null],
        ["Phone", 390],
        ["Tablet", 768],
        ["Desktop", 1152],
      ]) {
        const button = el("button", name);
        button.type = "button";
        button.setAttribute("aria-pressed", String(width === null));
        button.onclick = () => {
          host.style.width = width ? width + "px" : "";
          host.style.maxWidth = width ? "none" : "";
          viewport.scrollLeft = 0;
          for (const choice of tools.children) choice.setAttribute("aria-pressed", String(choice === button));
        };
        tools.append(button);
      }
      container.append(tools);
      viewport.setAttribute("aria-busy", "true");
      host.append(studioElement("p", "studio-preview-placeholder", "Loading preview…"));
    }
    viewport.append(host);
    container.append(viewport);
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
          viewport.removeAttribute("aria-busy");
          this.status("Dashboard unavailable.", "error");
          return;
        }
        if (event.kind === "snapshot" && !view.revision) {
          viewport.removeAttribute("aria-busy");
          this.status("");
        }
        view.event(event);
      },
      { type: "urdash/dashboard/subscribe", projectId: pid, preview },
    );
    if (epoch === this.epoch) this.unsubscribe = unsub;
    else await unsub();
  }
}
customElements.define("urdash-panel", UrDashPanel);
