import { el } from "./dashboard.js";

const ERRORS = {
  stale_revision: "專案已有新版本，請重新載入後再試。",
  forbidden: "此操作需要專案擁有者權限。",
  not_found: "找不到該專案、修訂或生成工作。",
  capability_unavailable: "有實體已無法使用。請重新載入並檢查核准範圍。",
  operation_conflict: "已有生成工作正在進行，請稍後再試。",
  provider_unavailable: "生成服務無法完成請求。請檢查 UrDash 整合設定後再試。",
  generation_timeout: "生成逾時，請再試一次。",
  generation_interrupted: "Home Assistant 重新啟動，請重新生成。",
  invalid_document: "生成結果未通過驗證。請調整提示後再試。",
  asset_limit: "此專案的照片已達容量上限。",
};

const REQUEST_ERRORS = {
  "Reference upload timed out.": "參考圖上傳逾時，請再試一次。",
  "Choose a reference image no larger than 8 MiB.": "請選擇不超過 8 MiB 的參考圖。",
  "Choose an image no larger than 8 MiB.": "請選擇不超過 8 MiB 的圖片。",
  "Choose a still image of at most 16 megapixels.": "請選擇不超過 1,600 萬像素的靜態圖片。",
  "Choose a valid JPEG, PNG, or WebP image.": "請選擇有效的 JPEG、PNG 或 WebP 圖片。",
  "The reference has too much detail. Choose a smaller image.": "參考圖細節過多，請改用較小的圖片。",
  "Configure an image-capable OpenAI model in UrDash integration settings.": "請在 UrDash 整合設定中選擇支援圖片的模型。",
  "Reload the project before generating again.": ERRORS.stale_revision,
  "Refresh the entity list.": ERRORS.capability_unavailable,
};

export function studioError(problem, fallback) {
  const message = problem?.message;
  if (Object.hasOwn(ERRORS, problem?.code)) return ERRORS[problem.code];
  if (Object.hasOwn(REQUEST_ERRORS, message)) return REQUEST_ERRORS[message];
  return message && /[\p{Script=Han}]/u.test(message) ? message : fallback;
}

export function studioElement(tag, className, text) {
  const element = el(tag, text);
  element.className = className;
  return element;
}

export function studioLink(text, href) {
  const link = studioElement("a", "studio-link", text);
  link.href = href;
  return link;
}

export function studioHeader(panel) {
  const bar = studioElement("header", "studio-bar");
  const home = panel.button("UrDash", () => panel.home());
  home.className = "studio-brand";
  home.setAttribute("aria-label", "UrDash 專案");
  const mark = studioElement("span", "studio-mark");
  mark.setAttribute("aria-hidden", "true");
  home.prepend(mark);
  bar.append(home);
  if (panel.ha?.user?.is_admin) {
    const settings = studioLink("整合設定", "/config/integrations/dashboard");
    settings.classList.add("studio-settings");
    bar.append(settings);
  }
  return bar;
}

export function studioHeading(title, copy, className = "studio-page-heading") {
  const heading = studioElement("header", className);
  const text = studioElement("div", "studio-heading-copy");
  const h1 = el("h1", title);
  h1.tabIndex = -1;
  text.append(h1);
  if (copy) text.append(el("p", copy));
  heading.append(text);
  return heading;
}

const EXAMPLES = [
  ["客廳", "做一個沉靜的客廳儀表板，顯示時鐘、室溫與燈光控制。"],
  ["能源", "做一個能源儀表板，呈現今日用電、太陽能發電與電池電量。"],
  ["天氣", "做一張天氣卡，顯示目前天氣、濕度與三日預報。"],
];

export function promptExamples(title, brief) {
  const group = studioElement("div", "studio-examples");
  group.setAttribute("role", "group");
  group.setAttribute("aria-label", "提示範例");
  group.append(studioElement("span", "studio-caption", "套用範例"));
  for (const [name, prompt] of EXAMPLES) {
    const button = studioElement("button", "studio-example", name);
    button.type = "button";
    button.onclick = () => {
      if (!title.value.trim()) title.value = name;
      brief.value = prompt;
      brief.focus();
      brief.setSelectionRange(brief.value.length, brief.value.length);
    };
    group.append(button);
  }
  return group;
}

export function projectLibrary(panel, projects) {
  const library = studioElement("section", "studio-surface studio-library");
  const heading = el("h2", "專案");
  heading.id = "studio-projects-heading";
  library.setAttribute("aria-labelledby", heading.id);
  library.append(heading);
  if (!projects.length) {
    const empty = studioElement("p", "studio-empty", "建立專案後，草稿會保存在這裡，方便稍後繼續編輯。");
    library.append(empty);
    return library;
  }
  const filter = studioElement("input", "studio-project-search");
  filter.type = "search";
  filter.placeholder = "搜尋專案";
  filter.setAttribute("aria-label", "搜尋專案");
  const list = studioElement("ul", "studio-projects");
  const noResults = studioElement("p", "studio-empty", "沒有符合的專案。");
  noResults.setAttribute("role", "status");
  noResults.hidden = true;
  const entries = [...projects].reverse();
  for (const project of entries) {
    const item = studioElement("li", "studio-project");
    const name = project.owner
      ? panel.button(project.title, () => panel.edit(project.id))
      : studioLink(project.title, "/urdash/" + project.id);
    name.className = "studio-project-name";
    const state = project.published ? "已發布" : project.draft ? "草稿" : "待生成";
    const badge = studioElement("span", "studio-project-state", state);
    badge.dataset.state = project.published ? "published" : "draft";
    item.append(name, badge);
    if (project.owner && project.published) {
      const preview = studioLink("開啟儀表板", "/urdash/" + project.id);
      preview.setAttribute("aria-label", "開啟已發布的儀表板：" + project.title);
      item.append(preview);
    }
    if (!project.owner && project.published) item.append(companionShortcut(project.id));
    list.append(item);
  }
  filter.oninput = () => {
    const query = filter.value.trim().toLocaleLowerCase();
    for (const [index, item] of Array.from(list.children).entries()) {
      item.hidden = !entries[index].title.toLocaleLowerCase().includes(query);
    }
    noResults.hidden = Array.from(list.children).some(item => !item.hidden);
  };
  library.append(filter, list, noResults);
  return library;
}

export function studioProgress(title, text) {
  const panel = studioElement("div", "studio-surface studio-progress");
  const heading = el("h2", title);
  heading.id = "studio-progress-heading";
  const progress = studioElement("div", "studio-progress-track");
  progress.setAttribute("role", "progressbar");
  progress.setAttribute("aria-labelledby", heading.id);
  const description = el("p", text);
  description.setAttribute("role", "status");
  panel.append(heading, description, progress);
  return { panel, heading, description };
}

export function companionShortcut(projectId) {
  const path = "/urdash/" + encodeURIComponent(projectId);
  const entry = document.createElement("details");
  entry.className = "studio-companion";
  entry.append(studioElement("summary", "", "手機捷徑"),
    studioLink("在 Companion 開啟", "homeassistant://navigate" + path),
    studioElement("p", "", "需安裝 Companion 並登入對應伺服器。若未開啟，請在已登入的 HA 使用以下路徑。此捷徑只導覽，不變更手機設定。"),
    studioElement("code", "", path));
  return entry;
}
