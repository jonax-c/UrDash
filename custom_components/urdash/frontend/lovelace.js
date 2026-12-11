import { UrDashPanel } from "./panel.js";

class UrDashDashboardCard extends UrDashPanel {
  setConfig(config) {
    if (typeof config?.project !== "string" || !/^[a-f0-9]{32}$/.test(config.project))
      throw new Error("Enter the ID of a published UrDash project.");
    if (this.projectId === config.project) return;
    this.projectId = config.project;
    if (this.isConnected && this.ha) void this.navigate();
  }
  async navigate() {
    if (this.projectId) await this.openPublished(this.projectId);
  }
  getCardSize() {
    return 6;
  }
}

customElements.define("urdash-dashboard", UrDashDashboardCard);
