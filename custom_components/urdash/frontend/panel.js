import { mountCovers } from "./project-cover.js";
import { mountManual } from "./manual.js";
import { settingsView } from "./studio-settings.js";
import { translated } from "./dashboard-language.js";
import { Dashboard, el } from "./dashboard.js";
import {
  animationChoice,
  field,
  operationId,
  projectTools,
  deleteProjectButton,
  referencePicker,
  scopePicker,
  transferImport,
} from "./editor.js";
import {
  companionLink,
  dashboardPath,
  projectLibrary,
  promptExamples,
  studioElement,
  studioError,
  studioHeader,
  studioHeading,
  studioLink,
  studioProgress,
} from "./studio.js";

const contract = fetch(new URL("./contract.json", import.meta.url)).then((response) => response.json());
export class UrDashPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.epoch = 0;
  }
  set hass(value) {
    const changed = this.ha?.connection !== value.connection;
    this.ha = value;
    this.syncDrawer();
    if (this.isConnected && changed) this.navigate();
    else this.dashboard?.setViewerName(value.user?.name);
  }
  // panel_custom supplies narrow, including changes on rotation. Lovelace
  // embeds use their own frame and never own the HA navigation button.
  set narrow(value) {
    this._narrow = Boolean(value);
    this.syncDrawer();
  }
  get narrow() {
    return this._narrow ?? false;
  }
  syncDrawer() {
    if (!this.appBar) return;
    const show = !this.ha?.kioskMode && (this.narrow || this.ha?.dockedSidebar === "always_hidden");
    this.appBar.hidden = !show;
    this.toggleAttribute("data-ha-drawer", show);
  }
  navigationBar(page) {
    const bar = el("header");
    bar.className = "urdash-app-bar";
    const menu = el("button");
    menu.type = "button";
    menu.className = "urdash-menu";
    menu.setAttribute("aria-label", "開啟 Home Assistant 選單");
    menu.append(el("span"));
    // Same event as ha-menu-button, including on direct loads where HA
    // has not loaded the lazy menu-button component yet.
    menu.onclick = () => menu.dispatchEvent(new CustomEvent("hass-toggle-menu", {
      bubbles: true, composed: true, detail: {},
    }));
    const title = el(page && page !== "generate" ? "button" : "span", "UrDash");
    title.className = "urdash-title";
    if (title.tagName === "BUTTON") {
      title.type = "button";
      title.setAttribute("aria-label", "UrDash 創作首頁");
      title.onclick = () => this.publishedBack ? this.returnFromPublication(true) :
        this.switchSpace ? this.switchSpace("create") : this.home();
    }
    const mark = el("img");
    mark.alt = "";
    mark.src = new URL("./mark.svg", import.meta.url);
    title.prepend(mark);
    bar.append(menu, title);
    this.appBar = bar;
    this.syncDrawer();
    return bar;
  }
  set route(value) {
    if (this.routeInfo?.path === value?.path) return;
    this.routeInfo = value;
    // HA echoes the root route after our in-panel return. Keep the editor
    // (and its draft subscription) that was opened by the return action.
    if (this.main?.dataset.studio && /^\/urdash\/?$/.test(location.pathname)) return;
    if (this.isConnected && this.ha) this.navigate();
  }
  connectedCallback() {
    if (this.ha) this.navigate();
  }
  disconnectedCallback() {
    this.reset();
  }
  reset() {
    this.manual?.dispose();
    this.manual = null;
    this.epoch++;
    this.switchSpace = null;
    this.unsaved = null;
    this.publishedBack = null;
    this.returnProject = null;
    this.workspaceBack = null;
    this.closeLibrary?.();
    this.closeLibrary = null;
    this.closeSettings?.();
    this.closeSettings = null;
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
  backButton(text, action) {
    const button = this.button(text, action);
    button.className = "urdash-back";
    return button;
  }
  canLeave() {
    if (this.manual && !this.manual.leave()) return false;
    const reason = this.unsaved?.();
    return !reason || globalThis.confirm(reason + "尚未儲存。要放棄修改並離開嗎？");
  }
  addToolReturns(container, label) {
    for (const tool of container.querySelectorAll("details.studio-tool")) {
      if (tool.parentElement.closest(".studio-tool")) continue;
      const summary = tool.querySelector("summary");
      tool.append(this.backButton(label, () => {
        // Collapse in place, preserving all inputs, selections and undo.
        tool.open = false;
        summary.focus({preventScroll:true});
        summary.scrollIntoView?.({block:"center"});
      }));
    }
  }
  frame(title, { page, description } = {}) {
    this.reset();
    this.editing = null;
    this.scrollTop = 0;
    const css = el("link");
    css.rel = "stylesheet";
    css.href = new URL("./panel.css", import.meta.url);
    this.main = el("main");
    this.main.lang = "zh-Hant";
    this.notice = el("div");
    this.notice.setAttribute("role", "status");
    this.toggleAttribute("data-urdash-studio", Boolean(page));
    const appBar = this.navigationBar(page);
    if (page) {
      const style = el("link");
      style.rel = "stylesheet";
      style.href = new URL("./studio.css", import.meta.url);
      this.main.dataset.studio = page;
      this.pageHeading = studioHeading(title, description, page === "library" ? "studio-hero" : undefined);
      this.notice.className = "studio-notice";
      const header = studioHeader(this);
      if (page === "generate")
        header.querySelectorAll("button").forEach((button) => (button.disabled = true));
      this.main.append(header);
      if (page !== "generate") {
        const back = this.workspaceBack = this.backButton("返回專案庫", () => {
          if (this.manual?.active) return this.manual.back();
          return this.home(true, "projects");
        });
        back.hidden = page === "library";
        this.main.append(back);
      }
      this.main.addEventListener("click", event => {
        const link = event.target.closest("a[href]");
        if (!link || event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
          event.shiftKey || event.altKey || link.target === "_blank" || link.download ||
          !link.getAttribute("href").startsWith("/")) return;
        if (!this.canLeave()) event.preventDefault();
      }, true);
      this.main.append(this.pageHeading, this.notice);
      this.shadowRoot.replaceChildren(css, style, appBar, this.main);
    } else {
      const header = el("header");
      header.className = "published-heading";
      this.publishedBack = this.backButton("返回專案庫", () => this.returnFromPublication());
      header.append(this.publishedBack, el("h1", title));
      this.main.append(header, this.notice);
      this.shadowRoot.replaceChildren(css, appBar, this.main);
    }
    return this.epoch;
  }
  focusHeading() {
    this.pageHeading?.querySelector("h1")?.focus();
  }
  async navigate() {
    await this.openPublished(location.pathname.split("/")[2]);
  }
  async returnFromPublication(toCreate = false) {
    const epoch = this.epoch;
    const editorId = !toCreate && await this.returnProject;
    if (this.epoch !== epoch) return;
    // Direct links and Companion launches need no prior browser history.
    // Replace the live URL so reload doesn't reopen the dashboard.
    const win = this.ownerDocument.defaultView;
    const root = editorId ? this.edit(editorId) : this.home(true, toCreate ? "create" : "projects");
    if (location.pathname !== "/urdash") {
      win.history.replaceState(win.history.state, "", "/urdash");
      win.dispatchEvent(new CustomEvent("location-changed", {detail:{replace:true}}));
    }
    await root;
  }
  async openPublished(pid) {
    try {
      if (pid) {
        this.frame("已發布的儀表板");
        // Lovelace renders a bare card with no navigation or metadata request.
        if (this.publishedBack) {
          const back = this.publishedBack;
          this.returnProject = this.ws("projects/get", {projectId: pid}).then(project => {
            if (!project?.owner) return null;
            back.textContent = "返回專案編輯";
            return pid;
          }).catch(() => null);
        }
        await this.watch(pid, false);
      } else await this.home(false);
    } catch (e) {
      this.status(studioError(e, "無法開啟儀表板。"));
    }
  }
  async home(focus = true, initial = "create") {
    if (!this.canLeave()) return;
    const epoch = this.frame("一句話，畫出你的家。", { page: "library" });
    const loading = studioProgress("正在載入工作區", "正在取得專案與可以使用的裝置。");
    this.main.append(loading.panel);
    let projects, catalog, provider;
    try {
      [projects, catalog, provider] = await Promise.all([
        this.ws("projects/list", {compact:true}),
        this.ws("capabilities/list"),
        this.ws("generation/provider"),
      ]);
    } catch (error) {
      if (epoch !== this.epoch) return;
      loading.panel.remove();
      this.status(studioError(error, "無法載入工作區，請確認 Home Assistant 連線。"), "error");
      this.notice.append(this.button("再試一次", () => this.home(true, initial)));
      return;
    }
    if (epoch !== this.epoch) return;
    const ui = studioElement;
    const form = ui("form", "studio-composer");
    const desk = ui("div", "creation-desk");
    const paper = ui("div", "studio-surface creation-paper");
    const brief = field(paper, "想看見什麼？", "textarea");
    brief.placeholder = "從「客廳」開始，或寫下想要的色彩、版面和裝置…";
    brief.maxLength = 4000;
    brief.rows = 4;
    const title = field(paper, "專案名稱（選填）");
    title.maxLength = 160;
    title.placeholder = "留空時使用描述開頭";
    const image = referencePicker(paper);
    const motion = animationChoice(paper);
    this.releaseReference = image.clear;
    const examples = promptExamples(title, brief);
    desk.append(paper, examples);
    const info = ui("div", "service-hint");
    const refresh = () => {
      info.replaceChildren();
      info.hidden = provider.name === "openai";
      if (!info.hidden)
        info.append(
          el("span", "目前使用本機範例。可以先試用，若要依風格生成或使用參考圖，請設定 OpenAI。"),
          this.button(this.ha.user?.is_admin ? "設定生成服務" : "查看設定", () =>
            this.switchSpace("settings"),
          ),
        );
    };
    refresh();
    form.append(info, desk);
    const approvals = ui("div", "studio-surface approvals");
    const chosen = scopePicker(approvals, catalog);
    const actions = ui("div", "studio-actions creation-actions");
    const create = ui("button", "primary create-submit", "建立並生成");
    create.type = "submit";
    const problem = ui("p", "studio-form-error");
    problem.setAttribute("role", "alert");
    const hint = ui("p", "approval-hint");
    const sync = () => {
      hint.textContent = chosen.size
        ? "預覽只模擬操作，發布後才會控制裝置。"
        : "勾選至少一個實體，決定這份儀表板能使用哪些資料。";
    };
    approvals.addEventListener("change", () => {
      sync();
      problem.textContent = "";
    });
    sync();
    if (!Object.keys(catalog).length) {
      hint.textContent = "請聯絡管理員加入支援的裝置，或檢查帳號的讀取權限。";
      if (this.ha.user?.is_admin) actions.append(studioLink("管理裝置", "/config/devices/dashboard"));
      actions.append(this.button("重新載入實體", () => this.home()));
      create.disabled = true;
    }
    actions.append(hint, problem, create);
    approvals.append(actions);
    form.append(approvals);
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (create.disabled) return;
      const briefText = brief.value.trim();
      const file = image.file;
      if (!briefText && !file) {
        problem.textContent = "請描述想要的儀表板，或選擇一張參考圖。";
        brief.focus();
        return;
      }
      if (file && provider.name !== "openai") {
        problem.textContent = "請先設定支援圖片的 OpenAI 模型，或移除圖片使用本機範例。";
        info.querySelector("button")?.focus();
        return;
      }
      if (!chosen.size) {
        problem.textContent = "請至少核准一個實體。";
        approvals.querySelector("input")?.focus();
        return;
      }
      problem.textContent = "";
      create.disabled = true;
      create.textContent = file ? "正在上傳參考圖…" : "正在建立專案…";
      try {
        const fields = {
          title:
            title.value.trim() || [...briefText.split(/\s*\n/)[0]].slice(0, 24).join("") || "參考圖設計",
          brief: briefText,
          scope: [...chosen],
        };
        const options = { generateAnimations: motion.checked };
        const p = file ? await this.startReference({ ...fields, ...options }, file) : await this.ws("projects/create", fields);
        if (epoch === this.epoch) await this.generate(p.projectId, p.version, options, p.jobId);
      } catch (e) {
        if (epoch === this.epoch) problem.textContent = studioError(e, "無法建立專案。請檢查連線後再試。");
      } finally {
        create.textContent = "建立並生成";
        create.disabled = false;
      }
    };
    const library = ui("div", "library-page");
    const importer = transferImport(this, catalog);
    importer.className = "studio-tool studio-import";
    let shelf = projectLibrary(this, projects);
    library.append(shelf, importer);
    this.addToolReturns(library, "返回專案庫");
    const settings = settingsView(this, provider, refresh);
    this.closeSettings = settings.close;
    this.unsaved = () => {
      if (settings.dirty?.()) return "生成服務設定";
      if (brief.value.trim() || title.value.trim() || image.file || chosen.size || !motion.checked)
        return "創作內容";
      if (importer.querySelector("input[type=file]")?.files?.length) return "匯入內容";
      return "";
    };
    const pages = {
      create: [form, "一句話，畫出你的家。", "描述你的想法或放入參考圖，再選擇要使用的裝置。"],
      projects: [
        library,
        "專案庫",
        projects.length
          ? "共 " + projects.length + " 個專案，包含分享給你的儀表板。"
          : "儲存草稿，隨時回來繼續設計。",
      ],
      settings: [settings.section, "設定", "管理所有儀表板的動畫與生成服務。"],
    };
    loading.panel.replaceWith(form, library, settings.section);
    const watchLibrary = () => {
      let active = true;
      let release = mountCovers(this, shelf, contract);
      const subscription = this.ha.connection?.subscribeMessage?.(({rows}) => {
        if (!active || !rows || JSON.stringify(projects) === JSON.stringify(rows)) return;
        projects = rows;
        const fresh = projectLibrary(this, rows);
        const current = this.shadowRoot.activeElement;
        const focused = current?.closest(".studio-project")?.querySelector(".project-cover")?.dataset.project;
        const search = fresh.querySelector("input");
        if (search && shelf.querySelector("input")) {
          search.value = shelf.querySelector("input").value;
          fresh.querySelector("select").value = shelf.querySelector("select").value;
          search.oninput();
        }
        release();
        shelf.replaceWith(fresh);
        shelf = fresh;
        release = mountCovers(this, shelf, contract);
        pages.projects[2] = rows.length ? "共 " + rows.length + " 個專案，包含分享給你的儀表板。" : "儲存草稿，隨時回來繼續設計。";
        this.pageHeading.querySelector("p").textContent = pages.projects[2];
        if (focused) {
          const slot = [...fresh.querySelectorAll(".project-cover")].find(s => s.dataset.project === focused);
          (slot?.parentNode.querySelector("." + current.classList[0]) ?? search)?.focus({preventScroll:true});
        } else if (current?.matches(".studio-project-search, .library-tools select")) {
          fresh.querySelector(current.localName)?.focus({preventScroll:true});
        }
      }, {type:"urdash/projects/library"}).catch(() => null);
      this.closeLibrary = () => {
        active = false;
        release();
        subscription?.then(stop => stop?.()).catch(() => {});
        this.closeLibrary = null;
      };
    };
    const trail = ["create"];
    this.switchSpace = (page, move = true) => {
      if (page !== "settings" && settings.dirty?.() &&
          !globalThis.confirm("生成服務設定尚未儲存。要放棄修改並離開嗎？")) return;
      const previous = trail.indexOf(page);
      if (previous < 0) trail.push(page);
      else trail.splice(previous + 1);
      const parent = trail.at(-2);
      const back = this.workspaceBack;
      back.hidden = !parent;
      if (parent) {
        back.textContent = parent === "create" ? "返回創作" : "返回專案庫";
        back.onclick = () => this.switchSpace(parent);
      }
      for (const [id, [part]] of Object.entries(pages)) part.hidden = page !== id;
      for (const tab of this.main.querySelectorAll("[data-space]")) {
        if (tab.dataset.space === page) tab.setAttribute("aria-current", "page");
        else tab.removeAttribute("aria-current");
      }
      this.main.dataset.spaceView = page;
      this.pageHeading.querySelector("h1").textContent = pages[page][1];
      this.pageHeading.querySelector("p").textContent = pages[page][2];
      if (page !== "projects") this.closeLibrary?.();
      else if (!this.closeLibrary) watchLibrary();
      if (page === "settings") void settings.open?.();
      else settings.close?.();
      this.scrollTop = 0;
      if (move) this.focusHeading();
    };
    this.switchSpace(initial, focus);
  }
  async startReference(fields, file) {
    const body = new FormData();
    const locale = fields.brief?.trim() ? {} : { locale: "zh-Hant" };
    body.append("request", JSON.stringify({ ...fields, ...locale }));
    body.append("image", file);
    const result = await this.ha.fetchWithAuth("/api/urdash/reference-generation", {
      method: "POST",
      body,
    });
    const data = await result.json();
    if (!result.ok) throw new Error(studioError(data, "無法開始參考圖生成。"));
    return data;
  }
  async generate(pid, version, refinement = {}, existingJob) {
    const title = refinement.baseRevisionId ? "正在修訂草稿" : "正在生成儀表板";
    const epoch = this.frame(title, { page: "generate" });
    this.focusHeading();
    const work = studioProgress(
      "準備生成",
      existingJob ? "正在分析參考圖，並以核准的實體規劃儀表板。" : "正在準備提示與核准的實體。",
    );
    const illustration = studioElement("img", "progress-art");
    illustration.alt = "";
    illustration.src = new URL("./scene-dusk.svg", import.meta.url).href;
    work.panel.prepend(illustration);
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
        this.notice.append(
          " ",
          this.button("重新生成", async () => {
            const project = await this.ws("projects/get", { projectId: pid });
            await this.generate(pid, project.version, refinement);
          }),
        );
    };
    try {
      if (!jobId)
        ({ jobId } = await this.ws("generation/start", {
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
        await issue(
          studioError(job.diagnostic, job.status === "failed" ? "生成失敗。" : "已取消生成。"),
          job.status === "failed",
        );
        return;
      }
      if (!cancelling) work.update(job.status === "queued" ? "queued" : job.phase || "running");
      await new Promise((resolve) => setTimeout(resolve, 350));
    }
  }
  async edit(pid) {
    if (this.editing !== pid) {
      if (!this.canLeave()) return;
    } else if (this.manual && !this.manual.leave()) return;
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
      this.notice.append(
        " ",
        this.button("再試一次", () => this.edit(pid)),
      );
      return;
    }
    if (epoch !== this.epoch) return;
    if (!p.owner) return this.openPublished(pid);
    this.pageHeading.querySelector("h1").textContent = p.title;
    this.focusHeading();
    const tools = studioElement("div", "studio-actions studio-project-actions");
    this.pageHeading.querySelector("p").textContent =
      p.draft && p.draft !== p.published
        ? "草稿 · 尚未發布這次修改"
        : p.published
          ? "已發布"
          : "等待第一次生成";
    if (p.draft) {
      const op = operationId();
      tools.append(
        this.button(
          "發布此修訂",
          async () => {
            await this.ws("publication/publish", {
              projectId: pid,
              expectedVersion: p.version,
              revisionId: p.draft,
              operationId: op,
            });
            await this.edit(pid);
            this.status("已發布儀表板。", "success");
            const guide = this.main.querySelector(".lovelace-guide");
            if (guide) {
              guide.open = true;
              this.notice.append(
                this.button("加入 Lovelace", () => guide.querySelector("summary").focus()),
              );
            }
          },
          true,
        ),
      );
    }
    if (p.published) {
      const companion = companionLink(pid);
      // Keep the native navigation in the click gesture. Browsers cannot
      // reliably tell us whether the system has a handler for the link.
      companion.addEventListener("click", () => {
        this.status("若未開啟 App，請確認 Companion 已登入同一台伺服器，或到「發布」複製儀表板路徑。");
      });
      tools.append(studioLink("開啟儀表板", dashboardPath(pid)), companion);
    }
    tools.append(deleteProjectButton(this, p));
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
      empty.append(el("h3", "尚無草稿"), el("p", "使用文字提示或參考圖生成草稿，發布前可以試用控制項。"));
      preview.append(bar, empty);
    }

    const inspector = studioElement("aside", "studio-inspector");
    inspector.setAttribute("aria-label", "專案選單");
    const inspectorLoading = studioElement("p", "studio-surface", "正在載入專案選單…");
    inspectorLoading.setAttribute("role", "status");
    inspector.append(inspectorLoading);
    layout.append(preview, inspector);
    loading.panel.replaceWith(layout);
    const sharing = studioElement("details", "studio-tool");
    sharing.append(
      el("summary", "分享給檢視者"),
      el("p", "只有已發布版本可供檢視。每人仍受自己的裝置權限限制。移除 ID 再儲存即可撤回分享。"),
    );
    const users = field(sharing, "檢視者的 Home Assistant 使用者 ID（以逗號分隔）");
    users.value = (p.viewers ?? []).join(", ");
    sharing.append(
      this.button("儲存檢視權限", async () => {
        await this.ws("projects/share", {
          projectId: pid,
          expectedVersion: p.version,
          viewers: users.value
            .split(",")
            .map((value) => value.trim())
            .filter(Boolean),
        });
        await this.edit(pid);
        this.status("已更新檢視權限。", "success");
      }),
    );
    const toolLoad = projectTools(this, p, inspector, sharing)
      .catch((error) => {
        if (epoch !== this.epoch) return;
        inspector.append(
          sharing,
          studioElement("p", "studio-warning", studioError(error, "無法載入專案選單。")),
          this.button("重新載入專案", () => this.edit(pid)),
        );
      })
      .finally(() => {
        inspectorLoading.remove();
        if (epoch !== this.epoch) return;
        this.addToolReturns(inspector, "返回專案選單");
        const initial = [...inspector.querySelectorAll("input, textarea, select")]
          .filter(input => !input.readOnly && input.type !== "search" &&
            !input.closest(".studio-entity-list, .lovelace-publish"));
        const read = field => field.type === "checkbox" ? field.checked : field.value;
        const values = initial.map(read);
        this.unsaved = () => {
          if (initial.some((input, i) => read(input) !== values[i]) ||
              inspector.querySelector(".studio-scope")?.scopeChanged?.() ||
              inspector.querySelector(".studio-reference-preview:not([hidden])") ||
              inspector.querySelector(".lovelace-publish[data-pending]")) return "專案中的變更";
          return "";
        };
      });
    const previewLoad =
      p.draft &&
      this.watch(pid, true, preview).catch((error) => {
        if (epoch !== this.epoch) return;
        preview.querySelector(".viewport")?.remove();
        preview.append(
          studioElement("p", "studio-warning", studioError(error, "無法載入預覽。")),
          this.button("重新載入專案", () => this.edit(pid)),
        );
      });
    const [, draft] = await Promise.all([previewLoad, toolLoad]);
    if (epoch === this.epoch && draft?.editable && this.dashboard && p.owner) {
      this.manual = mountManual(this, p, draft, { layout, inspector, tools, bar });
    }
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
          for (const choice of tools.children)
            choice.setAttribute("aria-pressed", String(choice === button));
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
            if (!globalThis.confirm(`要啟動「${request.device}」嗎？`)) return { status: "canceled" };
            command.confirmation = request.confirmation;
          }
          return await this.ws("actions/invoke", command);
        } catch (e) {
          if (e.code === "stale_revision") await this.navigate();
          throw e;
        }
      },
      (message) =>
        this.status(
          translated("zh-Hant", message)
            .replace(/^Simulated · /, "模擬 · ")
            .replace(" · Live use requires confirmation", " · 正式操作時須確認"),
        ),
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
        const result = await this.ha.fetchWithAuth(`/api/urdash/images/${pid}/${assetId}?${query}`, {
          signal,
        });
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
    this.removeDisconnectListener = () => connection.removeEventListener("disconnected", offline);
    const unsub = await connection.subscribeMessage(
      (event) => {
        if (epoch !== this.epoch) return;
        if (event.kind === "closed") {
          this.manual?.dispose();
          view.dispose();
          viewport.removeAttribute("aria-busy");
          this.status("無法開啟儀表板。", "error");
          return;
        }
        if (event.kind === "snapshot" && !view.revision) {
          viewport.removeAttribute("aria-busy");
          if (!preview || this.notice.dataset.tone === "info") this.status("");
        }
        view.event(event);
        if (event.kind === "snapshot") this.manual?.snapshot();
      },
      { type: "urdash/dashboard/subscribe", projectId: pid, preview },
    );
    if (epoch === this.epoch) this.unsubscribe = unsub;
    else await unsub();
  }
}
customElements.define("urdash-panel", UrDashPanel);
