import { UrDashPanel } from "./panel.js";

const PROJECT_ID = /^[a-f0-9]{32}$/;

class UrDashDashboardEditor extends HTMLElement {
  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        :host { display: grid; gap: 16px; color: var(--primary-text-color); }
        label { display: grid; gap: 6px; font-weight: 500; }
        input, select {
          box-sizing: border-box;
          width: 100%;
          min-width: 0;
          min-height: 44px;
          padding: 8px 12px;
          color: inherit;
          background: var(--card-background-color, Canvas);
          border: 1px solid var(--divider-color, currentColor);
          border-radius: 8px;
          font: inherit;
        }
        :focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
        p { color: var(--secondary-text-color); margin: 0; line-height: 1.5; }
        [role="alert"] { color: var(--error-color); }
        [role="alert"]:empty { display: none; }
      </style>
      <label>已發布的專案 ID
        <input name="project" autocomplete="off" spellcheck="false" required aria-describedby="error">
      </label>
      <p id="error" role="alert"></p>
      <label>背景
        <select name="background" aria-describedby="hint">
          <option value="project">預設（專案背景）</option>
          <option value="transparent">透明</option>
        </select>
      </label>
      <p id="hint">透明時會透出 Lovelace 背景。請確認文字在所用主題下仍清楚可讀。</p>
    `;
    this.project = root.querySelector("input");
    this.background = root.querySelector("select");
    this.error = root.querySelector("#error");
    this.project.oninput = this.background.onchange = () => this.updateConfig();
  }

  setConfig(config) {
    this.config = config;
    this.project.value = config.project ?? "";
    this.background.value = config.background ?? "project";
    this.error.textContent = "";
  }

  updateConfig() {
    const project = this.project.value.trim();
    if (!PROJECT_ID.test(project)) {
      this.error.textContent = "請從 UrDash 的 Lovelace 卡片設定複製 32 碼專案 ID。";
      return;
    }
    this.error.textContent = "";
    const config = { ...this.config, project, background: this.background.value };
    this.dispatchEvent(new CustomEvent("config-changed", {
      detail: { config }, bubbles: true, composed: true,
    }));
  }
}

class UrDashDashboardCard extends UrDashPanel {
  static getConfigElement() {
    return document.createElement("urdash-dashboard-editor");
  }

  setConfig(config) {
    if (typeof config?.project !== "string" || !PROJECT_ID.test(config.project))
      throw new Error("請輸入已發布的 UrDash 專案 ID。");
    if (config.background !== undefined && !["project", "transparent"].includes(config.background))
      throw new Error("背景請選擇專案背景（project）或透明（transparent）。");
    // This option belongs to the embed, not to a revision or its subscription.
    this.toggleAttribute("data-transparent", config.background === "transparent");
    if (this.projectId === config.project) return;
    this.projectId = config.project;
    if (this.isConnected && this.ha) void this.navigate();
  }
  async navigate() {
    if (this.projectId) await this.openPublished(this.projectId);
  }
  // Keep the published subscription and action lifecycle, but let Lovelace
  // own the page. Never mount the standalone main/header in the card.
  frame() {
    this.reset();
    const css = document.createElement("link");
    css.rel = "stylesheet";
    css.href = new URL("./panel.css", import.meta.url).href;
    const embed = document.createElement("style");
    embed.textContent = `
      :host {
        display: block;
        height: auto;
        min-width: 0;
        overflow: visible;
        background: transparent;
      }
      .viewport { overflow: visible; }
      /* Match the bare section rule only. Theme selectors keep precedence. */
      :where(.viewport) > section:where(.stage) {
        background: transparent;
        border-radius: 0;
      }
      /* Clear the canvas, including gradient and inline layout paint. Leave
         the theme variables and individual surfaces (e.g. weather art) intact. */
      :host([data-transparent]),
      :host([data-transparent]) .viewport,
      :host([data-transparent]) .viewport > .stage,
      :host([data-transparent]) .stage > .dashboard-shell,
      :host([data-transparent]) .dashboard-shell > .edition,
      :host([data-transparent]) .dashboard-shell > .dashboard-content:is(.grid, .stack, .layer) {
        background: transparent !important;
      }
      .card-status {
        color: var(--primary-text-color, inherit);
        min-height: 0;
        overflow-wrap: anywhere;
      }
      .card-status:empty { height: 0; }
    `;
    this.main = document.createElement("div");
    this.main.lang = "zh-Hant";
    this.notice = document.createElement("div");
    this.notice.className = "card-status";
    this.notice.setAttribute("role", "status");
    this.shadowRoot.replaceChildren(css, embed, this.main, this.notice);
    return this.epoch;
  }

  getCardSize() {
    return 6;
  }
}

customElements.define("urdash-dashboard-editor", UrDashDashboardEditor);
customElements.define("urdash-dashboard", UrDashDashboardCard);
