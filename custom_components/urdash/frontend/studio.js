import { coverSlot } from "./project-cover.js";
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
  "Configure an image-capable OpenAI model in UrDash integration settings.":
    "請在 UrDash 整合設定中選擇支援圖片的模型。",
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

const ui = studioElement;
const images = ["dusk", "solar", "rain"];
function art(index) {
  const img = ui("img", "scene-art");
  img.src = new URL("./scene-" + images[index] + ".svg", import.meta.url).href;
  img.alt = "";
  return img;
}

export function studioHeader(panel) {
  const bar = ui("header", "studio-bar");
  const home = panel.button("UrDash", () =>
    panel.switchSpace ? panel.switchSpace("create") : panel.home(),
  );
  home.className = "studio-brand";
  home.setAttribute("aria-label", "UrDash 創作首頁");
  const mark = ui("img", "studio-mark");
  mark.src = new URL("./mark.svg", import.meta.url).href;
  mark.alt = "";
  home.prepend(mark);
  const nav = ui("nav", "studio-nav");
  nav.setAttribute("aria-label", "工作區");
  for (const [id, label] of [
    ["create", "創作"],
    ["projects", "專案庫"],
    ["settings", "設定"],
  ]) {
    const btn = panel.button(label, () =>
      panel.switchSpace ? panel.switchSpace(id) : panel.home(true, id),
    );
    btn.dataset.space = id;
    nav.append(btn);
  }
  bar.append(home, nav, ui("span", "beta-tag", "Beta 25"));
  return bar;
}

export function studioHeading(title, copy, className = "studio-page-heading") {
  const heading = ui("header", className);
  const text = ui("div", "studio-heading-copy");
  const h1 = el("h1", title);
  h1.tabIndex = -1;
  text.append(h1, el("p", copy || ""));
  heading.append(text);
  return heading;
}

const EXAMPLES = [
  [
    "客廳",
    "做一個沉靜的客廳儀表板，像日落時的紫藍湖景。大時鐘、室溫與柔和的燈光調光列，暖杏色點亮已開啟的燈。",
    "暮色客廳",
    "18:42",
    "室溫 24°",
    "燈光 65%",
  ],
  [
    "能源",
    "用米白圖紙底、墨綠刻度與橘色太陽，左側大字顯示太陽能發電，右側是電池蓄電量，底部鋪滿今日用電長條圖。",
    "日照報表",
    "3.6 kW",
    "太陽能發電",
    "電池 82%",
  ],
  [
    "天氣",
    "做一張雨夜天氣卡，藍色夜景與細雨鋪滿背景，突出目前溫度與濕度，底部一列三日預報。",
    "雨夜天氣",
    "19°",
    "小雨",
    "濕度 81%",
  ],
];

export function promptExamples(title, brief) {
  const group = ui("aside", "studio-examples");
  group.setAttribute("aria-label", "提示範例");
  const figure = ui("div", "sample-scene");
  const buttons = ui("div", "example-row");
  const caption = ui("p", "sample-caption", "點選場景帶入提示，數值為示意。");
  group.append(figure, buttons, caption);
  let last;
  function show(index) {
    const [, , name, stat, a, b] = EXAMPLES[index];
    figure.dataset.scene = images[index];
    figure.replaceChildren(
      art(index),
      ui("span", "sample-name", name),
      ui("strong", "sample-number", stat),
    );
    const info = ui("div", "sample-data");
    info.append(el("span", a), el("span", b));
    figure.append(info);
    for (const [i, btn] of [...buttons.children].entries())
      btn.setAttribute("aria-pressed", String(i === index));
  }
  EXAMPLES.forEach(([name, prompt], index) => {
    const btn = ui("button", "studio-example", name);
    btn.type = "button";
    btn.onclick = () => {
      if (!title.value.trim() || title.value === last) title.value = name;
      last = name;
      brief.value = prompt;
      show(index);
      brief.focus();
      brief.setSelectionRange(brief.value.length, brief.value.length);
    };
    buttons.append(btn);
  });
  show(0);
  return group;
}

export function projectLibrary(panel, projects) {
  const library = ui("section", "studio-library");
  library.setAttribute("aria-label", "專案庫");
  if (!projects.length) {
    const empty = ui("div", "studio-surface library-empty");
    empty.append(
      art(0),
      el("h2", "第一個專案，從一句話開始"),
      el("p", "建立專案後，草稿會保存在這裡。"),
      panel.button("開始創作", () => panel.switchSpace("create"), true),
    );
    library.append(empty);
    return library;
  }
  const filter = ui("input", "studio-project-search");
  filter.type = "search";
  filter.placeholder = "搜尋專案名稱";
  filter.setAttribute("aria-label", "搜尋專案");
  const order = el("select");
  order.setAttribute("aria-label", "專案排序");
  for (const [id, name] of [
    ["new", "最新建立"],
    ["name", "名稱排序"],
    ["shared", "分享優先"],
    ["draft", "草稿優先"],
  ]) {
    const option = el("option", name);
    option.value = id;
    order.append(option);
  }
  const top = ui("div", "library-tools");
  top.append(
    filter,
    order,
    panel.button("新增專案", () => panel.switchSpace("create"), true),
  );
  const list = ui("ul", "studio-projects");
  const noResults = ui("p", "studio-empty", "沒有符合的專案。");
  noResults.setAttribute("role", "status");
  const shared = (p) => p.shared ?? (!p.owner || Boolean(p.viewers?.length));
  const draft = (p) => Boolean(p.draft && p.draft !== p.published);
  const entries = [...projects].reverse().map((project) => {
    const item = ui("li", "studio-project");
    const name = project.owner
      ? panel.button(project.title, () => panel.edit(project.id))
      : studioLink(project.title, "/urdash/" + project.id);
    name.className = "studio-project-name";
    name.title = project.title;
    name.replaceChildren(el("span", project.title));
    const cover = coverSlot(project);
    const state = ui("div", "project-labels");
    if (project.published) state.append(ui("span", "published", "已發布"));
    if (draft(project) || !project.published) state.append(el("span", project.draft ? "草稿" : "待生成"));
    if (shared(project)) state.append(el("span", project.owner ? "已分享" : "分享給我"));
    item.append(cover, name, state);
    // Delegate non-interactive space to the existing native action. Preserve
    // one tab stop for project entry and the viewer-only publication link.
    item.addEventListener("click", (event) => {
      if (event.defaultPrevented || event.target.closest("button, a, details")) return;
      name.click();
    });
    if (project.owner && project.published) {
      const preview = studioLink("開啟儀表板", "/urdash/" + project.id);
      preview.setAttribute("aria-label", "開啟已發布的儀表板：" + project.title);
      preview.addEventListener("click", (event) => event.stopPropagation());
      item.append(preview);
    }
    if (!project.owner && project.published) item.append(companionShortcut(project.id));
    return { project, item };
  });
  function render() {
    const query = filter.value.trim().toLocaleLowerCase();
    const sorted = entries.slice();
    const priority = order.value === "shared" ? shared : draft;
    if (order.value === "name")
      sorted.sort((a, b) => a.project.title.localeCompare(b.project.title, "zh-Hant"));
    else if (order.value !== "new")
      sorted.sort((a, b) => Number(priority(b.project)) - Number(priority(a.project)));
    for (const { project, item } of sorted)
      item.hidden = !project.title.toLocaleLowerCase().includes(query);
    list.replaceChildren(...sorted.map(({ item }) => item));
    noResults.hidden = sorted.some(({ item }) => !item.hidden);
  }
  filter.oninput = order.onchange = render;
  render();
  library.append(top, noResults, list);
  return library;
}

const steps = {
  queued: ["排隊中", "已收到請求，正在等候生成服務。"],
  reference: ["參考圖解析", "辨識配色、材質與版面節奏。"],
  plan: ["美術規劃", "安排閱讀順序，讓最重要的資訊先出現。"],
  illustrate: ["插畫", "繪製場景與細節，為讀值和控制留出空間。"],
  layout: ["版面設計", "安排元件與不同螢幕的欄位。"],
  repair: ["調整設計", "生成結果需要修正，正在重新檢查。"],
  compile: ["編譯", "檢查實體綁定與控制權限，儲存草稿。"],
};
export function studioProgress(title, text) {
  const panel = ui("div", "studio-surface studio-progress");
  const heading = el("h2", title);
  heading.id = "studio-progress-heading";
  const progress = ui("div", "studio-progress-track");
  progress.setAttribute("role", "progressbar");
  progress.setAttribute("aria-labelledby", heading.id);
  const description = el("p", text);
  description.setAttribute("role", "status");
  const history = ui("ol", "progress-steps");
  panel.append(heading, description, progress, history);
  const update = (stage) => {
    const [name, copy] = steps[stage] ?? ["正在生成", "等候服務回報下一個階段。"];
    if (heading.textContent === name && description.textContent === copy) return;
    heading.textContent = name;
    description.textContent = copy;
    panel.dataset.phase = stage;
    if (!steps[stage] || history.lastChild?.textContent === name) return;
    history.lastChild?.removeAttribute("aria-current");
    const row = el("li", name);
    row.setAttribute("aria-current", "step");
    history.append(row);
  };
  return { panel, heading, description, update };
}
export function dashboardPath(projectId) {
  return "/urdash/" + encodeURIComponent(projectId);
}

export function companionLink(projectId) {
  return studioLink("在 Companion 開啟", "homeassistant://navigate" + dashboardPath(projectId));
}

export function companionShortcut(projectId) {
  const entry = document.createElement("details");
  entry.className = "studio-companion";
  entry.append(
    studioElement("summary", "", "手機捷徑"),
    companionLink(projectId),
    studioElement(
      "p",
      "",
      "需安裝 Companion 並登入對應伺服器。若未開啟，請在已登入的 HA 使用以下路徑。此捷徑只導覽，不變更手機設定。",
    ),
    studioElement("code", "", dashboardPath(projectId)),
  );
  return entry;
}
