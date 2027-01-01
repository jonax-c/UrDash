// Use HA's options flow. The editor never fetches or persists a stored key.
import { el } from "./dashboard.js";
import { field } from "./editor.js";
import { studioElement as ui, studioLink } from "./studio.js";

const labels = {
  new_origin: "端點的主機、通訊協定或連接埠已變更。請重新輸入金鑰。",
  invalid_key: "請填入 API 金鑰。",
  invalid_model: "請輸入端點提供的模型名稱。",
  invalid_base_url: "請填入 HTTP 或 HTTPS 基礎網址，移除帳密、查詢參數和 /responses。",
};
export function probeMessage(message = "") {
  if (message.startsWith("Connection successful"))
    return ["success", "連線成功。這個模型已回傳正確的結構化內容。"];
  const problem = [
    [/401|403/, "端點拒絕了金鑰。請檢查金鑰與帳號權限。"],
    [/selected model/, "找不到這個模型，或帳號無權使用。請核對模型名稱。"],
    [/timed out/, "等待回應逾時。請檢查網路或稍後再試。"],
    [/429/, "請求過多或額度不足。請確認用量後再試。"],
    [/Structured Outputs|Responses/, "模型或端點不支援所需的 Responses 結構化輸出。"],
  ].find(([pattern]) => pattern.test(message));
  return ["error", problem?.[1] ?? "無法連上生成服務。請確認網址與網路狀態。"];
}

function animationSetting(panel) {
  const box = ui("div", "studio-surface animation-setting");
  const row = ui("div", "animation-row");
  const toggle = el("button");
  toggle.type = "button";
  toggle.setAttribute("role", "switch");
  toggle.setAttribute("aria-label", "動畫");
  toggle.setAttribute("aria-describedby", "animation-help");
  const help = el("p", "控制所有人的預覽、已發布儀表板與 Lovelace 卡片是否播放動畫。生成時未勾選「生成動畫」的卡片會維持靜態。裝置開啟「減少動態」時，仍會顯示靜態畫面。");
  help.id = "animation-help";
  const status = ui("small", "animation-status");
  status.setAttribute("role", "status");
  row.append(el("h2", "動畫"), toggle);
  box.append(row, help, status);
  let request = 0;
  async function sync(enabled) {
    const token = ++request;
    const saving = enabled !== undefined;
    toggle.setAttribute("aria-disabled", "true");
    status.textContent = saving ? "正在儲存…" : "正在讀取…";
    if (!saving) toggle.hidden = true;
    try {
      const result = await panel.ws("settings/animations", saving ? { enabled } : {});
      if (request !== token) return;
      toggle.setAttribute("aria-checked", String(result.enabled));
      toggle.textContent = result.enabled ? "啟用" : "停用";
      toggle.hidden = false;
      status.textContent = saving ? "已儲存，所有儀表板已套用。" : "切換後自動儲存。";
    } catch {
      if (request !== token) return;
      status.textContent = saving ? "無法確認是否已儲存。" : "無法讀取動畫設定。";
      status.append(panel.button("重新讀取", () => sync()));
    } finally {
      if (request === token) toggle.removeAttribute("aria-disabled");
    }
  }
  toggle.onclick = () => {
    if (!toggle.hasAttribute("aria-disabled")) return sync(toggle.getAttribute("aria-checked") !== "true");
  };
  return { box, load: () => sync() };
}

export function settingsView(panel, current, changed) {
  const section = ui("div", "settings-grid");
  const guide = ui("div", "settings-guide");
  const service = ui("strong", "service-name", current.name === "openai" ? "OpenAI" : "本機範例");
  guide.append(
    ui("span", "kicker", "使用中的生成服務"),
    service,
    el("p", "本機範例可先試用裝置綁定。自由構圖、參考圖與自然語言修訂需要支援對應能力的模型。"),
  );
  const card = ui("div", "studio-surface settings-form");
  section.append(guide, card);
  if (!panel.ha.user?.is_admin) {
    card.append(
      el("h2", "由管理員設定"),
      el("p", "你可以使用目前的生成服務。若要更換模型或測試連線，請聯絡 Home Assistant 管理員。"),
    );
    return { section };
  }
  const motion = animationSetting(panel);
  const preferences = ui("div", "settings-fields");
  guide.replaceWith(preferences);
  preferences.append(motion.box, guide);
  guide.append(studioLink("整合設定", "/config/integrations/dashboard"));
  const base = "config/config_entries/options/flow";
  const api = (path, data) => panel.ha.callApi("POST", path, data);
  let opened = false;
  let session = 0;
  let flowUrl, dirty;

  const close = () => {
    session++;
    opened = false;
    if (flowUrl) void panel.ha.callApi("DELETE", flowUrl).catch(() => {});
    flowUrl = null;
    dirty = null;
    card.replaceChildren();
    card.oninput = null;
  };
  const open = async () => {
    if (opened) return;
    opened = true;
    void motion.load();
    const token = ++session;
    card.replaceChildren(ui("p", "studio-caption", "正在讀取服務設定…"));
    try {
      const [entry] = await panel.ha.callWS({ type: "config_entries/get", domain: "urdash" });
      if (token !== session) return;
      const flow = await api(base, { handler: entry.entry_id });
      const schema = Object.fromEntries(flow.data_schema.map((row) => [row.name, row]));
      const url = base + "/" + flow.flow_id;
      if (token !== session) {
        await panel.ha.callApi("DELETE", url).catch(() => {});
        return;
      }
      flowUrl = url;
      const choose = (next_step_id) => api(url, { next_step_id });
      card.replaceChildren(el("h2", "生成服務"));
      const provider = field(card, "服務供應商", "select");
      for (const [id, label] of [
        ["deterministic", "本機範例"],
        ["openai", "OpenAI 或相容服務"],
      ]) {
        const option = el("option", label);
        option.value = id;
        provider.append(option);
      }
      provider.value = current.name;
      const cloud = ui("div", "settings-fields");
      const endpoint = field(cloud, "API 端點（留空使用官方端點）");
      endpoint.placeholder = "https://api.openai.com/v1";
      endpoint.value = schema.base_url.description?.suggested_value ?? "";
      const model = field(cloud, "模型名稱");
      model.value = schema.model.default;
      const key = field(cloud, "API 金鑰");
      const saved = [provider.value, endpoint.value, model.value];
      dirty = () => provider.value !== saved[0] || endpoint.value !== saved[1] ||
        model.value !== saved[2] || Boolean(key.value);
      key.type = "password";
      key.autocomplete = "new-password";
      key.placeholder = "留空沿用已儲存的金鑰";
      cloud.append(
        el("small", "請確認端點可信。測試只會送出小型請求，生成時才會送出提示、核准的能力與選取的參考圖。"),
      );
      const warning = ui("p", "studio-warning", "切換到本機範例並儲存，會移除已儲存的金鑰。");
      const result = ui("p", "studio-notice");
      result.setAttribute("role", "status");
      const actions = ui("div", "studio-actions");
      const show = (tone, text) => {
        result.dataset.tone = tone;
        result.textContent = text;
      };
      let review = false;
      const submit = async (save) => {
        const values = {
          provider: provider.value,
          model: model.value.trim(),
          base_url: endpoint.value.trim(),
          api_key: key.value.trim(),
        };
        for (const input of card.querySelectorAll("input,select,button")) input.disabled = true;
        show("info", save ? "正在儲存…" : "正在測試端點與模型…");
        try {
          if (review) {
            await choose("edit");
            review = false;
          }
          const staged = await api(url, values);
          if (token !== session) return;
          if (staged.type !== "menu") {
            const code = Object.values(staged.errors ?? {})[0];
            show("error", labels[code] ?? "請確認欄位後再試。");
            return;
          }
          review = true;
          const reply = await choose(save ? "save" : "test_connection");
          if (!save) {
            show(...probeMessage(reply.description_placeholders?.result));
            return;
          }
          if (reply.type !== "create_entry") throw Error();
          dirty = null;
          key.value = "";
          current.name = values.provider;
          changed();
          if (token !== session) return;
          flowUrl = null;
          opened = false;
          await open();
          service.textContent = current.name === "openai" ? "OpenAI" : "本機範例";
          panel.status("設定已儲存。下一次生成會使用新設定。", "success");
        } catch {
          show("error", "設定連線已中斷，請重新讀取後再試。");
          result.append(
            panel.button("重新讀取", () => {
              close();
              return open();
            }),
          );
        } finally {
          for (const input of card.querySelectorAll("input,select,button")) input.disabled = false;
        }
      };
      const test = panel.button("測試連線", () => submit(false));
      actions.append(
        test,
        panel.button("儲存設定", () => submit(true), true),
      );
      card.append(cloud, warning, actions, result);
      provider.onchange = () => {
        cloud.hidden = test.hidden = provider.value !== "openai";
        warning.hidden = !cloud.hidden || current.name !== "openai";
        result.textContent = "";
      };
      provider.onchange();
      card.oninput = () => {
        result.textContent = "";
      };
    } catch {
      if (token !== session) return;
      close();
      card.replaceChildren(
        el("p", "無法讀取設定。請重試或從 Home Assistant 的整合設定開啟 UrDash。"),
        panel.button("重新讀取", open),
      );
    }
  };
  return { section, open, close, dirty: () => dirty?.() };
}
