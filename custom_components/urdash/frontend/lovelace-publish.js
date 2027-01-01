import { el } from "./dashboard.js";

const TYPE = "custom:urdash-dashboard";
const NEW = "new";
const DENIED = "只有 Home Assistant 管理員可以變更儀表板。";
class Refusal extends Error {}

export function requireStorage(config) {
  if (!Array.isArray(config?.views) || config.strategy ||
      config.views.some(view => !view || typeof view !== "object" || Array.isArray(view)))
    throw new Refusal("請選擇已由你管理的儀表板。自動生成的總覽請先在 HA 接管並儲存。");
  // A JS round trip could silently change a large integer in an unrelated card.
  JSON.stringify(config, (_, value) => {
    if (Number.isInteger(value) && !Number.isSafeInteger(value))
      throw new Refusal("此儀表板含超出安全範圍的整數，請改用 HA 手動加入卡片。");
    return value;
  });
  return config;
}

function hasProject(node, project) {
  if (!node || typeof node !== "object") return false;
  return (node.type === TYPE && node.project === project) ||
    Object.values(node).some(child => hasProject(child, project));
}

function supports(view) {
  return !view.panel && !view.strategy &&
    ["masonry","sidebar","sections"].includes(view.type ?? "masonry");
}

export function planInsertion(source, project, target, title = "") {
  const config = structuredClone(requireStorage(source));
  const card = {type:TYPE, project};
  if (target === NEW) {
    const name = title.trim();
    if (!name || name.length > 80) throw new Refusal("請輸入 1 至 80 字的分頁名稱。");
    if (config.views.some(view => view.title?.trim() === name))
      throw new Refusal("已有同名分頁。請另取名稱或選擇現有分頁。");
    const base = "urdash-" + project.slice(0,8);
    let path = base;
    for (let i=2; config.views.some(view => view.path === path); i++) path = base + "-" + i;
    config.views.push({title:name, path, type:"masonry", cards:[card]});
  } else {
    const view = config.views[target];
    if (!Number.isInteger(target) || !view || !supports(view))
      throw new Refusal("這個分頁不支援追加卡片，請新增分頁。");
    if (hasProject(view,project))
      throw new Refusal("這個分頁已加入此專案，不會重複加入。");
    const sections = view.type === "sections";
    const key = sections ? "sections" : "cards";
    if (view[key] !== undefined && !Array.isArray(view[key]))
      throw new Refusal("原分頁格式異常，已停止寫入。");
    (view[key] ??= []).push(sections ? {type:"grid",cards:[card]} : card);
  }
  return config;
}

function guard(ha,path) {
  if (!ha.user?.is_admin) throw new Refusal(DENIED);
  const panel = ha.panels?.[path || "lovelace"];
  if (panel?.component_name !== "lovelace" || panel.config?.mode !== "storage")
    throw new Refusal("只支援 HA 介面管理的儀表板，無法修改 YAML 或內建頁面。");
}

async function read(ha,path) {
  guard(ha,path);
  return requireStorage(await ha.callWS({type:"lovelace/config",url_path:path,force:true}));
}

const equal = (a,b) => JSON.stringify(a) === JSON.stringify(b);

// HA saves a complete document, without a revision token. Re-read immediately
// before committing, never rebase or retry a write on an ambiguous transport error.
export async function checkedSave(ha,path,before,after) {
  guard(ha,path);
  requireStorage(after);
  if (!equal(await read(ha,path),before))
    throw new Refusal("儀表板已被修改。已停止寫入，請重新載入再確認。");
  guard(ha,path);
  try {
    await ha.callWS({type:"lovelace/config/save", url_path:path, config:after});
  } catch (error) {
    if (error.code === "unauthorized") throw new Refusal(DENIED);
    throw new Refusal("HA 未確認儲存。請先檢查儀表板，避免重複加入。未自動重試。");
  }
  const saved = await read(ha,path).catch(()=>null);
  if (!equal(saved,after))
    throw new Refusal("已送出，但無法核對儲存結果。請檢查儀表板，未自動覆寫。");
}

function option(select,value,name,disabled=false) {
  const entry = el("option",name);
  entry.value = String(value);
  entry.disabled = disabled;
  select.append(entry);
}

export function publishToLovelace(panel, project, box) {
  box.classList.add("lovelace-publish");
  const intro = el("p", "加入目前已發布的版本。日後發布會自動同步，檢視權限仍由專案分享管理。");
  box.append(intro);
  if (!panel.ha?.user?.is_admin) {
    box.append(el("p",DENIED + "請將專案分享給管理員，再由對方從卡片選單加入。"));
    return;
  }
  const form = el("div"), result = el("div"), note = el("p");
  note.setAttribute("role","status");
  const field = (name,tag="select") => {
    const label = el("label",name);
    const control = el(tag);
    label.append(control);
    form.append(label);
    return control;
  };
  const dashboards = field("儀表板"), tabs = field("分頁"), title = field("新分頁名稱","input");
  title.maxLength = 80;
  title.value = project.title.slice(0,80);
  const detail = el("p");
  const submit = el("button","確認加入");
  submit.type = "button";
  submit.className = "primary";
  const backup = panel.button("下載原設定備份",()=>{
    const a = el("a");
    a.download = (path || "lovelace") + "-before-urdash.json";
    a.href = URL.createObjectURL(new Blob([JSON.stringify(snapshot,null,2)],{type:"application/json"}));
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  });
  const reload = panel.button("重新載入",load);
  const undo = panel.button("撤回這次加入",()=>save(true));
  const link = el("a","開啟目標儀表板");
  form.append(detail,submit);
  result.append(link,undo);
  box.append(form,note,result,backup,reload);
  let snapshot, written, path, busy=false, started=false;
  const target = () => tabs.value === NEW ? NEW : Number(tabs.value);
  const plan = () => planInsertion(snapshot,project.id,target(),title.value);
  function refresh() {
    const fresh = tabs.value === NEW;
    title.parentElement.hidden = !fresh;
    submit.disabled = true;
    detail.textContent = "";
    if (!snapshot || (!fresh && !tabs.value)) return;
    try {
      plan();
      const elsewhere = snapshot.views.filter(view=>hasProject(view,project.id)).length;
      const destination = fresh ? "新分頁「" + title.value.trim() + "」" : "「" + tabs.selectedOptions[0].textContent + "」";
      detail.textContent = (elsewhere ? "此專案已在其他分頁顯示。" : "") +
        "將加入" + destination + "。可先下載備份，請勿同時編輯儀表板。";
      submit.disabled = false;
    } catch (e) {
      detail.textContent = e.message;
    }
  }
  function state(text) {
    note.textContent = text;
    form.hidden = !!written;
    tabs.parentElement.hidden = !snapshot;
    title.parentElement.hidden = !snapshot || tabs.value !== NEW;
    result.hidden = !written;
    backup.hidden = !snapshot;
    reload.hidden = !!written;
    form.inert = result.inert = busy;
    reload.disabled = busy;
    submit.hidden = !snapshot;
  }
  function fail(error) {
    const reason = error instanceof Refusal ? error.message :
      error.code === "config_not_found" ? "此儀表板尚未儲存設定，請在 HA 編輯並儲存一次。" :
      error.code === "unauthorized" ? DENIED : "無法取得設定。請確認連線及權限後重新載入。";
    state(reason);
  }
  async function choose() {
    path = dashboards.value === "lovelace" ? null : dashboards.value;
    snapshot = written = null;
    detail.textContent = "";
    if (!dashboards.value) return state("請選擇要加入的儀表板。");
    busy = true;
    state("正在讀取分頁…");
    try {
      snapshot = await read(panel.ha,path);
      tabs.replaceChildren();
      snapshot.views.forEach((view,i)=>{
        const available = supports(view);
        option(tabs,i,(view.title || view.path || "分頁 " + (i+1)) + (available ? "" : "（不支援追加）"),!available);
      });
      option(tabs,NEW,"＋ 新增分頁");
      const first = snapshot.views.findIndex(supports);
      tabs.value = first<0 ? NEW : String(first);
      refresh();
      busy = false;
      state("");
    } catch(error) { busy=false; fail(error); }
  }
  async function load() {
    if (busy) return;
    started = busy = true;
    const previous = dashboards.value;
    snapshot = written = null;
    detail.textContent = "";
    dashboards.replaceChildren();
    option(dashboards,"","請選擇儀表板",true);
    state("正在讀取儀表板…");
    try {
      const rows = await panel.ha.callWS({type:"lovelace/dashboards/list"});
      const panels = panel.ha.panels;
      for (const row of [{url_path:"lovelace",title:"總覽"}, ...rows]) {
        const item = panels[row.url_path];
        if (item?.component_name === "lovelace" && item.config?.mode === "storage")
          option(dashboards,row.url_path,(row.title || row.url_path) + " · /" + row.url_path);
      }
      dashboards.value = previous;
      busy=false;
      if (dashboards.value) return choose();
      state(dashboards.options.length>1 ? "請選擇要加入的儀表板。" : "沒有可用的儀表板。請先在 HA 建立並儲存。");
    } catch(error) { busy=false; fail(error); }
  }
  async function save(revert=false) {
    if (busy || !snapshot || !!written !== revert) return;
    busy=true;
    state(revert ? "正在撤回…" : "正在加入並核對設定…");
    try {
      if (revert) {
        await checkedSave(panel.ha,path,written,snapshot);
        written=null;
        refresh();
        busy=false;
        state("已撤回，原設定已還原。");
        return;
      }
      const next = plan(), latest = await panel.ws("projects/get",{projectId:project.id});
      if (!latest.owner || latest.published !== project.published || !box.isConnected)
        throw new Refusal("專案發布版或權限已變更，請重新開啟專案。");
      await checkedSave(panel.ha,path,snapshot,next);
      written=next;
      delete box.dataset.pending;
      const i = target() === NEW ? next.views.length-1 : target();
      link.href = "/" + (path || "lovelace") + "/" + encodeURIComponent(next.views[i].path || i);
      busy=false;
      state("已加入並核對設定。離開此頁前可撤回。");
    } catch(error) {
      busy=false;
      fail(error);
    }
  }
  form.addEventListener("input", () => { box.dataset.pending = ""; });
  dashboards.onchange = choose;
  tabs.onchange = title.oninput = refresh;
  submit.onclick = ()=>save();
  state("");
  box.addEventListener("toggle",()=>{ if (box.open && !started) void load(); });
}
