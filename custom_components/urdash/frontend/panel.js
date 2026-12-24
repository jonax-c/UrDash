import { translated } from "./dashboard-language.js";
import { Dashboard, el } from "./dashboard.js";
import { field, operationId, projectTools, referencePicker, scopePicker, transferImport } from "./editor.js";
import { companionShortcut, projectLibrary, promptExamples, studioElement, studioError, studioHeader, studioHeading, studioLink, studioProgress } from "./studio.js";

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
        this.status(studioError(err, "連線中斷，請重新載入。"), "error");
        if (err.code === "stale_revision" && this.editing) {
          this.notice.append(
            " ",
            this.button("重新載入專案", () => this.edit(this.editing)),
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
    this.main.lang = "zh-Hant";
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
        this.frame("已發布的儀表板");
        await this.watch(pid, false);
      } else await this.home(false);
    } catch (e) {
      this.status(studioError(e, "無法開啟儀表板。"));
    }
  }
  async home(focus = true) {
    const epoch = this.frame("打造你的智慧家庭儀表板", {
      page: "library",
      description: "描述你想要的儀表板，核准可用裝置。預覽完成後即可發布。",
    });
    if (focus) this.focusHeading();
    const loading = studioProgress("正在載入工作區", "正在從 Home Assistant 取得專案和可用實體。");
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
      this.status(studioError(error, "無法載入工作區。"), "error");
      this.notice.append(" ", this.button("再試一次", () => this.home()));
      return;
    }
    if (this.epoch !== epoch) return;
    const layout = studioElement("div", "studio-home-grid");
    const form = studioElement("form", "studio-surface studio-composer");
    form.append(el("h2", "新增專案"));
    const title = field(form, "專案名稱");
    const brief = field(form, "描述你的儀表板", "textarea");
    title.required = true;
    title.placeholder = "廚房";
    brief.placeholder = "例如：顯示廚房溫度，並提供燈光調光。";
    title.maxLength = 160;
    brief.maxLength = 4000;
    brief.rows = 4;
    form.append(promptExamples(title, brief));
    const image = referencePicker(form);
    this.releaseReference = image.clear;
    const chosen = scopePicker(form, catalog);
    const actions = studioElement("div", "studio-actions");
    const create = studioElement("button", "primary", "建立並生成");
    create.type = "submit";
    const problem = studioElement("p", "studio-form-error");
    problem.setAttribute("role", "alert");
    actions.append(problem, create);
    form.append(actions);
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (!title.value.trim() || (!brief.value.trim() && !image.file) || !chosen.size) {
        problem.textContent = !title.value.trim()
          ? "請輸入專案名稱。"
          : !brief.value.trim() && !image.file
            ? "請描述想要的儀表板，或選擇一張參考圖。"
            : "請至少核准一個實體。";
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
        if (epoch === this.epoch) problem.textContent = studioError(e, "無法建立專案。");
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
    const locale = fields.brief?.trim() ? {} : { locale: "zh-Hant" };
    body.append("request", JSON.stringify({ ...fields, ...locale }));
    body.append("image", file);
    const result = await this.ha.fetchWithAuth("/api/urdash/reference-generation", { method: "POST", body });
    const data = await result.json();
    if (!result.ok) throw new Error(studioError(data, "無法開始參考圖生成。"));
    return data;
  }
  async generate(pid, version, refinement = {}, existingJob) {
    const title = refinement.baseRevisionId ? "正在修訂草稿" : "正在生成儀表板";
    const epoch = this.frame(title, { page: "generate" });
    this.focusHeading();
    const work = studioProgress("準備生成", existingJob
      ? "正在分析參考圖，並以核准的實體規劃儀表板。"
      : "正在準備提示與核准的實體。");
    this.main.append(work.panel);
    let jobId = existingJob;
    const issue = async (message, failed) => {
      if (epoch !== this.epoch) return;
      await this.edit(pid);
      if (this.editing !== pid) return;
      this.status(
        failed && existingJob ? message + "請重新選擇參考圖再試一次。" : message,
        failed ? "error" : "info",
      );
      if (failed && !existingJob)
        this.notice.append(" ", this.button("重新生成", async () => {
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
      await issue(studioError(error, "無法開始生成。"), true);
      return;
    }
    if (epoch !== this.epoch) return;
    let cancelling = false;
    const cancel = this.button("取消", async () => {
      await this.ws("generation/cancel", { projectId: pid, jobId });
      cancelling = true;
      work.heading.textContent = "正在取消生成";
      work.description.textContent = "生成停止後將返回專案。";
    });
    work.panel.append(cancel);
    while (epoch === this.epoch) {
      let job;
      try {
        job = await this.ws("generation/status", { projectId: pid, jobId });
      } catch {
        if (epoch !== this.epoch) return;
        const reconnecting = "連線中斷，正在等待生成狀態更新。";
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
        await issue(studioError(job.diagnostic, job.status === "failed" ? "生成失敗。" : "已取消生成。"), job.status === "failed");
        return;
      }
      const message = job.status === "queued"
        ? "正在等待生成服務。"
        : existingJob ? "正在分析參考圖並為核准的實體排版。"
          : "正在排版並檢查資料綁定，完成後會開啟預覽。";
      if (!cancelling && work.description.textContent !== message) {
        work.heading.textContent = job.status === "queued" ? "排隊中" : "正在建立預覽";
        work.description.textContent = message;
      }
      await new Promise((resolve) => setTimeout(resolve, 350));
    }
  }
  async edit(pid) {
    const epoch = this.frame("正在開啟專案", { page: "editor" });
    this.editing = pid;
    const loading = studioProgress("正在載入專案", "正在從 Home Assistant 取得草稿與發布資訊。");
    this.main.append(loading.panel);
    let p;
    try {
      p = await this.ws("projects/get", { projectId: pid });
    } catch (error) {
      if (epoch !== this.epoch) return;
      loading.panel.remove();
      this.status(studioError(error, "無法開啟專案。"), "error");
      this.notice.append(" ", this.button("再試一次", () => this.edit(pid)));
      return;
    }
    if (epoch !== this.epoch) return;
    this.pageHeading.querySelector("h1").textContent = p.title;
    this.focusHeading();
    const tools = studioElement("div", "studio-actions studio-project-actions");
    tools.append(this.button("專案", () => this.home()));
    if (p.draft) {
      const op = operationId();
      tools.append(this.button("發布此修訂", async () => {
        await this.ws("publication/publish", {
          projectId: pid,
          expectedVersion: p.version,
          revisionId: p.draft,
          operationId: op,
        });
        await this.edit(pid);
        this.status("已發布儀表板。", "success");
      }, true));
    }
    if (p.published) {
      tools.append(studioLink("開啟已發布的儀表板", "/urdash/" + pid));
      tools.append(companionShortcut(pid));
    }
    this.pageHeading.append(tools);

    const layout = studioElement("div", "studio-editor-grid");
    const preview = studioElement("section", "studio-surface studio-preview");
    const bar = studioElement("div", "studio-preview-heading");
    const title = el("h2", "預覽");
    title.id = "studio-preview-heading";
    preview.setAttribute("aria-labelledby", title.id);
    bar.append(title);
    if (p.draft) {
      bar.append(studioElement("span", "studio-preview-mode", "模擬控制"));
      preview.append(bar);
      for (const warning of p.diagnostics ?? [])
        preview.append(studioElement("p", "studio-warning", warning.message || warning));
    } else {
      const empty = studioElement("div", "studio-preview-empty");
      empty.append(el("h3", "尚無草稿"),
        el("p", "使用文字提示或參考圖生成草稿，發布前可以試用控制項。"));
      if (p.brief?.trim()) empty.append(this.button("再次生成", () => this.generate(pid, p.version), true));
      preview.append(bar, empty);
    }

    const inspector = studioElement("aside", "studio-inspector");
    inspector.setAttribute("aria-label", "專案工具");
    inspector.tabIndex = -1;
    const jump = this.button("專案工具", () => inspector.focus());
    jump.className = "studio-jump-tools";
    tools.append(jump);
    const inspectorLoading = studioElement("p", "studio-surface", "正在載入專案工具…");
    inspectorLoading.setAttribute("role", "status");
    inspector.append(inspectorLoading);
    layout.append(preview, inspector);
    loading.panel.replaceWith(layout);
    const sharing = studioElement("details", "studio-tool");
    sharing.append(el("summary", "分享給檢視者"));
    const users = field(sharing, "檢視者的 Home Assistant 使用者 ID（以逗號分隔）");
    users.value = (p.viewers ?? []).join(", ");
    sharing.append(this.button("儲存檢視權限", async () => {
      await this.ws("projects/share", {
        projectId: pid, expectedVersion: p.version,
        viewers: users.value.split(",").map((value) => value.trim()).filter(Boolean),
      });
      await this.edit(pid);
      this.status("已更新檢視權限。", "success");
    }));
    const toolLoad = projectTools(this, p, inspector).then(() => {
      if (epoch !== this.epoch) return;
      inspector.append(sharing);
      if (p.draft && p.brief?.trim()) inspector.append(this.button("再次生成", () => this.generate(pid, p.version)));
    }).catch((error) => {
      if (epoch !== this.epoch) return;
      inspector.append(sharing, studioElement("p", "studio-warning", studioError(error, "無法載入專案工具。")),
        this.button("重新載入專案", () => this.edit(pid)));
    }).finally(() => inspectorLoading.remove());
    const previewLoad = p.draft && this.watch(pid, true, preview).catch((error) => {
      if (epoch !== this.epoch) return;
      preview.querySelector(".viewport")?.remove();
      preview.append(studioElement("p", "studio-warning", studioError(error, "無法載入預覽。")),
        this.button("重新載入專案", () => this.edit(pid)));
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
      tools.setAttribute("aria-label", "預覽寬度");
      for (const [name, width] of [
        ["符合容器", null],
        ["手機", 390],
        ["平板", 768],
        ["桌面", 1152],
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
      host.append(studioElement("p", "studio-preview-placeholder", "正在載入預覽…"));
    }
    viewport.append(host);
    container.append(viewport);
    const view = new Dashboard(
      host,
      rules,
      async (revisionId, actionId, input, risk, track) => {
        const command = { projectId: pid, revisionId, actionId, input };
        try {
          if (track) command.track = track;
          if (risk === "confirm") {
            const request = await this.ws("actions/prepare", command);
            if (!globalThis.confirm(`要啟動「${request.device}」嗎？`))
              return { status: "canceled" };
            command.confirmation = request.confirmation;
          }
          return await this.ws("actions/invoke", command);
        } catch (e) {
          if (e.code === "stale_revision") await this.navigate();
          throw e;
        }
      },
      (message) => this.status(translated("zh-Hant", message)
        .replace(/^Simulated · /, "模擬 · ")
        .replace(" · Live use requires confirmation", " · 正式操作時須確認")),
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
        if (!result.ok) throw new Error("無法取得圖片。");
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
      this.status("連線中斷，正在等待儀表板重新載入。");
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
          this.status("無法開啟儀表板。", "error");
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
