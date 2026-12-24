import { UrDashPanel } from "./panel.js";

class UrDashDashboardCard extends UrDashPanel {
  setConfig(config) {
    if (typeof config?.project !== "string" || !/^[a-f0-9]{32}$/.test(config.project))
      throw new Error("請輸入已發布的 UrDash 專案 ID。");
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

customElements.define("urdash-dashboard", UrDashDashboardCard);
