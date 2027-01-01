import { regionPrompt } from "./region-editor.js";
import { readingDefaults, readingKeys, outputSelector } from "./reading-position.js";
import { isStructure, isForecastOption, isLabelMode, isTuning, tuneFields, tuningEditor, tuningLabels, tuneText } from "./tuning-editor.js";
// A local transaction over the authorized preview. Only typed differences go to HA.
import { iconAdjuster } from "./icon-adjuster.js";
import { defaults, same } from "./icon-position.js";
import { el } from "./dashboard.js";
import { field, mastLabels, operationId } from "./editor.js";
import { bundledTileIcon, mediaSymbols } from "./status-tiles.js";
import { studioElement as ui, studioError } from "./studio.js";

const captions = { ...mastLabels, ...tuningLabels, ...readingKeys, title: "標題", text: "固定文字", label: "顯示名稱", bundledIcon: "圖示", iconOffset: "位置與大小", iconScale: "圖示大小" };
const isMast=attr=>attr==="titleAnchor" || attr==="artScale";
const limits = { readingLabel:120, title: 160, text: 500, label: 120 };
const copy = value => JSON.parse(JSON.stringify(value));

function index(doc) {
  const map = new Map([["document", doc]]);
  for (const view of doc.views) {
    map.set("view." + view.id, view);
    const visit = node => {
      map.set("node." + view.id + "." + node.id, node);
      node.children?.forEach(visit);
      node.panels?.forEach(panel => visit(panel.root));
    };
    visit(view.root);
  }
  return map;
}

export class EditSession {
  constructor(draft, doc) {
    this.original = copy(doc);
    this.fields = new Map();
    this.changes = new Map();
    this.history = [];
    this.future = [];
    const items = index(doc);
    const windSlots = new Set(doc.views.filter(v=>v.weather?.details).map(v=>"node."+v.id+"."+v.weather.conditionId));
    this.groups = draft.orderGroups ?? {};
    this.parents = new Map();
    this.names = new Map();
    for (const [key,node] of items) {
      if (!key.startsWith("node.")) continue;
      const group=node.children?.map(child=>child.label ?? child.text ?? child.children?.find(n=>n.headingLevel)?.text).filter(Boolean).slice(0,3).join("、");
      this.names.set(node.id,node.readingLabel ?? (windSlots.has(key) ? "風速" : node.label) ?? node.text ?? (node.children?"群組 · "+(group||node.id):node.id));
      for (const child of node.children ?? [])
        this.parents.set(key.slice(0,key.lastIndexOf(".")+1)+child.id,key);
    }
    for (const field of draft.editable) {
      const path = field.split(".");
      const attr = path.pop(), [kind, vid, id] = path;
      const item = items.get(path.join("."));
      if (!item) continue;
      if (isTuning(attr)) {
        if (attr==="cardOrder" && !this.groups[field]?.length) continue;
        if (item.type==="text" && attr!=="hideNote") continue;
        if (item.type==="text" && !draft.editable.includes(path.join(".")+".text")) continue;
      } else if (Object.hasOwn(defaults,attr)) {
        if (!item.bundledIcon || !["value","switch","slider"].includes(item.type)) continue;
      } else if (!Object.hasOwn(mastLabels,attr) && !Object.hasOwn(readingKeys,attr) && !Object.hasOwn(item, attr)) continue;
      if (id && attr === "bundledIcon" && !item.bundledIcon) continue;
      if (kind === "node" && !isTuning(attr) && !["text", "switch", "slider", "value", "meter", "periodUsage", "seriesDay", "chart"].includes(item.type)) continue;
      const title = items.get("view." + vid)?.title;
      const label = kind === "document" ? "儀表板" : title + (id ? " › " + (this.names.get(id)) : "");
      this.fields.set(field, {
        key: path.join("."), attr, id, vid, kind, type:item.type,
        forecastDefault:item.item?.count, forecastDetails:items.get("view."+vid)?.weather?.details, label: label + " · " + captions[attr],
        value: item[attr] ?? defaults[attr] ?? readingDefaults[attr] ?? (attr==="readingLabel"?this.names.get(id):attr==="readingIcon" || isTuning(attr) || Object.hasOwn(mastLabels,attr)?null:""), protect: draft.protected?.includes(field) ?? false,
      });
    }
  }
  get(key) {
    return this.changes.get(key) ?? this.fields.get(key);
  }
  set(key, value, protect = true, merge = false) {
    const original = this.fields.get(key);
    if (!merge || !this.history.length) {
      this.history.push(new Map(this.changes));
      if (this.history.length > 50) this.history.shift();
    }
    this.future = [];
    if ((same(value, original.value) || Array.isArray(value) && JSON.stringify(value)===JSON.stringify(original.value)) && protect === original.protect) this.changes.delete(key);
    else this.changes.set(key, {field:key, value, protect});
  }
  applyRegion(key,changes) {
    const selected=this.fields.get(key);
    const seen=new Set();
    for (const change of changes) {
      const target=this.fields.get(change.field);
      if (!target || target.key!==selected.key || isMast(target.attr)!==isMast(selected.attr) || seen.has(change.field) ||
          (selected.attr==="headerArt") !== (target.attr==="headerArt") ||
          this.get(change.field).protect || change.protect!==true)
        throw new Error("AI 修改超出選取範圍或碰到受保護欄位，已拒絕整次修改。");
      seen.add(change.field);
    }
    changes.forEach(({field,value},i)=>this.set(field,value,true,i!==0));
  }
  move(back) {
    const [src, dst] = back ? [this.history, this.future] : [this.future, this.history];
    if (src.length) {
      dst.push(this.changes);
      this.changes = src.pop();
    }
  }
  project(compare) {
    const doc = copy(this.original);
    const items = index(doc);
    if (!compare) for (const [key, {value}] of this.changes) {
      const {attr, key:path} = this.fields.get(key);
      if (value === null || value && same(value,defaults[attr] ?? readingDefaults[attr]) && !this.get(key).protect) delete items.get(path)[attr];
      else if (value || value === false) items.get(path)[attr] = value;
    }
    return doc;
  }
}

export function mountManual(panel, project, draft, { layout, inspector, tools, bar }) {
  const board = panel.dashboard, host = board.host;
  const enter = panel.button("手動微調", begin);
  bar.append(enter);
  let session, selected, comparing, trial, saving, stale, operation;
  let adjuster, tuneOwner, shortcuts, redrawing, region;
  let sheet, props, notice, save, undo, redo, compare, simulate, summary, toolbar, list, query;
  const epoch = panel.epoch;
  const icons = {...board.contract.bundledIcons, ...mediaSymbols};
  const mode = bar.querySelector(".studio-preview-mode");
  const changed = () => !!session?.changes.size;
  const pending = () => session && (changed() || region?.dirty || redrawing);
  const leave = () => !session || !saving && (!pending() || globalThis.confirm("尚未儲存。要放棄這次微調嗎？"));
  function beforeUnload(event) {
    if (pending()) { event.preventDefault(); event.returnValue = true; }
  }
  function repaint() {
    if (!session || stale || !board.doc) return;
    const refocus = adjuster?.focused();
    adjuster?.detach();
    const editing = selected && !trial && !comparing ? session.fields.get(selected) : null;
    board.adjustingReading = editing?.attr==="readingOffset" ? editing.id : null;
    board.adjustingIcon = editing && adjuster && !board.adjustingReading ? editing.id : null;
    board.doc = session.project(comparing);
    board.editNodes = new Map();
    board.draw();
    for (const [key, item] of session.fields) {
      if (["hideTitle","hideIllustration","titleScale"].includes(item.attr)) continue;
      if (item.attr==="labelMode" && !session.fields.has(item.key+".readingOffset")) {
        if (!trial && !comparing) {
          const detail=board.editNodes.get(item.id);
          if (detail) {
            detail.dataset.manualField=key;
            if (selected===key) detail.dataset.manualSelected="";
          }
        }
        continue;
      }
      if (isTuning(item.attr) && (item.attr!=="cardPadding" || session.fields.has(item.key+".label") || session.fields.has(item.key+".readingLabel"))) continue;
      if (item.attr==="readingScale" || Object.hasOwn(defaults, item.attr) || trial || comparing || item.vid && item.vid !== board.view) continue;
      const element = item.id ? board.editNodes.get(item.id)
        : item.attr === "headerArt" ? host.querySelector('[data-illustration="banner"],.scene-artwork,.dashboard-scene-frame')
        : item.vid && session.fields.has(item.key+".hideTitle") ? host.querySelector(".composition-title, .weather-title")
        : item.vid ? host.querySelector(".composition-title, .weather-title, nav button[aria-pressed=true]")
          : host.querySelector(":scope > h2");
      if (!element) continue;
      const target = item.attr==="readingOffset" ? element.querySelector(outputSelector)
        : ["readingIcon","bundledIcon"].includes(item.attr) ? element.querySelector(".bundled-node-icon") : element;
      if (target) {
        if (item.attr === "headerArt" || item.attr === "title" && target.tagName !== "BUTTON") {
          target.setAttribute("tabindex", "0");
          target.setAttribute("role", "button");
          target.removeAttribute("aria-hidden");
          target.removeAttribute("focusable");
          target.setAttribute("aria-label", "微調" + captions[item.attr]);
          target.dataset.mastTarget = "";
        }
        const geometry = item.key + ".iconOffset";
        target.dataset.manualField = item.attr === "bundledIcon" && session.fields.has(geometry) ? geometry : key;
        if (selected === key || selected === target.dataset.manualField || isTuning(editing?.attr) && tuneOwner?.key===item.key && item.attr!=="bundledIcon") target.dataset.manualSelected = "";
      }
    }
    // The blue frame encloses the complete authorized region, even when
    // the selected property is a glyph or a live number inside that region.
    if (editing) {
      const area=isMast(editing.attr) ? host.querySelector(".edition-plate") : editing.id ? board.editNodes.get(editing.id) : host.querySelector("[data-manual-selected]");
      region.root.hidden=!area || !!session.get(visibilityKey(editing))?.value;
      if (area && !region.root.hidden) {
        for (const part of area.querySelectorAll("[data-manual-selected]")) delete part.dataset.manualSelected;
        area.dataset.manualSelected="";
        area.dataset.regionTarget="";
      }
    }
    for (const button of shortcuts.children) {
      const key = button.dataset.key, item = session.fields.get(key);
      button.hidden = !!(item.vid && item.vid !== board.view);
      const hidden = session.get(visibilityKey(item))?.value;
      if (isMast(item.attr)) {
        button.textContent="標題與插畫";
        button.setAttribute("aria-pressed",String(isMast(editing?.attr) && editing.key===item.key));
        continue;
      }
      button.textContent = (hidden ? "顯示" : "微調") + (item.attr === "title" ? "標題" : "插畫");
      button.setAttribute("aria-pressed", String(key === selected));
    }
    shortcuts.hidden = !!(trial || comparing || !shortcuts.childElementCount);
    if (adjuster && editing) {
      adjuster.attach(board.editNodes.get(editing.id),host);
      if (refocus) adjuster.focus();
    }
  }
  function refresh() {
    const count = session.changes.size;
    const invalid = [...session.changes.values()].some(item => item.value === "");
    undo.disabled = !session.history.length || comparing;
    redo.disabled = !session.future.length || comparing;
    compare.disabled = !count || trial;
    compare.setAttribute("aria-pressed", String(comparing));
    compare.textContent = comparing ? "返回修改" : "比較原稿";
    simulate.textContent = trial ? "回到微調" : "試用";
    if (panel.workspaceBack)
      panel.workspaceBack.textContent = comparing || trial ? "返回微調" : "返回專案編輯";
    simulate.disabled = comparing;
    mode.textContent = comparing ? "原稿" : trial ? "模擬控制" : "點選要微調的元素";
    save.disabled = redrawing || stale || !count || invalid || count > 64 || comparing || saving;
    summary.textContent = stale ? "草稿已更新，請先核對修改" : invalid ? "文字不可留白" :
      count > 64 ? "一次最多可改 64 項" : count ? count + " 項尚未儲存" : "尚無修改";
    sheet.hidden = comparing || trial || !selected;
    layout.toggleAttribute("data-properties", !sheet.hidden);
    toolbar.dataset.mode = trial ? "trial" : comparing ? "compare" : "edit";
    if (!saving) operation = null;
    repaint();
  }
  function updateList() {
    list.replaceChildren();
    const start = el("option", "選擇可編元素");
    start.value = "";
    list.append(start);
    for (const [key, item] of session.fields) {
      if (["hideTitle","hideIllustration","titleScale"].includes(item.attr)) continue;
      if (item.attr === "iconScale" || item.attr==="readingScale") continue;
      if (!item.label.toLowerCase().includes(query.value.toLowerCase())) continue;
      const option = el("option", item.label);
      option.value = key;
      list.append(option);
    }
    list.value = selected ?? "";
  }
  function visibilityKey(item) {
    return item.key + (item.attr === "headerArt" ? ".hideIllustration" : ".hideTitle");
  }
  function toggleVisibility(key) {
    const flag = visibilityKey(session.fields.get(key));
    const initial = session.fields.get(flag);
    const hidden = !session.get(flag).value;
    if (hidden === Boolean(initial.value)) session.set(flag, initial.value, initial.protect);
    else session.set(flag, hidden);
    select(key, undefined, true);
  }
  function protection(key, label) {
    const setting = session.get(key);
    if (setting.value == null) return;
    const lock = field(props, label);
    lock.type = "checkbox";
    lock.parentElement.className = "toggle-line";
    lock.checked = setting.protect;
    lock.onchange = () => { session.set(key, setting.value, lock.checked); refresh(); };
  }
  async function redraw(key, status, button) {
    if (saving || redrawing || stale) return;
    const transaction = session;
    redrawing = true;
    host.inert = toolbar.inert = true;
    const controls = [...sheet.querySelectorAll("button:enabled,input:enabled")];
    for (const control of controls) control.disabled = true;
    status.textContent = "正在重新生成插畫…";
    button.setAttribute("aria-busy", "true");
    try {
      const {art} = await panel.ws("revisions/illustrate", {
        projectId:project.id, expectedVersion:project.version,
        baseRevisionId:draft.id, viewId:transaction.fields.get(key).vid,
      });
      if (epoch !== panel.epoch || transaction !== session || stale) return;
      if (JSON.stringify(art.banner) === JSON.stringify(session.get(key).value?.banner))
        throw new Error("插畫沒有變化，請再試一次。");
      session.set(key, art);
      properties();
      props.querySelector(".mast-progress").textContent = "新插畫已套用至預覽，尚未儲存。";
      refresh();
    } catch (error) {
      if (transaction !== session || stale) return;
      status.textContent = studioError(error, "無法重新生成插畫。") + " 原圖和微調已保留。";
      if (error.code === "stale_revision") conflict();
    } finally {
      if (transaction === session) {
        redrawing = false;
        button.removeAttribute("aria-busy");
        for (const control of controls) control.disabled = false;
        button.disabled = false;
        host.inert = toolbar.inert = false;
        if (!stale) {
          const retry = props.querySelector(".mast-redraw");
          if (retry) retry.focus({preventScroll:true});
          revealSelection();
        }
      }
    }
  }
  async function refineRegion(instruction) {
    if (!instruction || redrawing || saving || stale || !selected || comparing || trial) return;
    const transaction=session, key=selected;
    const pending=[...session.changes.values()];
    if (pending.length>64 || pending.some(edit=>edit.value==="")) {
      region.result("請先完成未填的文字或減少待儲存項目。",true);
      return;
    }
    redrawing=true;
    props.inert=toolbar.inert=host.inert=true;
    region.busy(true);
    try {
      const {changes}=await panel.ws("revisions/refine_region",{
        projectId:project.id,expectedVersion:project.version,baseRevisionId:draft.id,
        field:key,instruction,pending,
      });
      if (epoch!==panel.epoch || session!==transaction || stale || key!==selected) return;
      transaction.applyRegion(key,changes);
      properties();
      const labels=changes.map(c=>{
        const attr=session.fields.get(c.field).attr;
        return isForecastOption(attr) || isStructure(attr) ? captions[attr]+" "+tuneText(attr,c.value,session.names) : captions[attr];
      });
      region.result("已預覽修改："+labels.join("、")+"。尚未儲存，可復原。");
      sheet.scrollTop=0;
    } catch (error) {
      if (epoch!==panel.epoch || session!==transaction || stale) return;
      region.busy(false);
      region.result(studioError(error,"無法套用 AI 修改。")+" 原稿與微調均已保留。",true);
      if (error.code==="stale_revision") conflict();
    } finally {
      if (transaction===session) {
        redrawing=false;
        region.busy(false);
        props.inert=toolbar.inert=host.inert=false;
        if (!stale) {
          refresh();
          revealSelection();
        }
      }
    }
  }
  function properties() {
    adjuster?.detach();
    adjuster = null;
    props.replaceChildren();
    if (!selected) return;
    const key = selected, item = session.fields.get(key);
    const current = session.get(key);
    const forecast=session.fields.has(item.key+".forecastFields");
    const heading=item.attr==="title";
    const group=item.type==="grid" || item.type==="stack";
    const areaName=isMast(item.attr) ? "標題與插畫 · 位置與比例" : group ? session.names.get(item.id) : heading ? "標題 · "+current.value : item.attr==="headerArt" ? "主視覺插畫" :
      session.names.get(item.id) ?? item.label;
    region.reset(item.key+(item.attr==="headerArt"?".art":""),areaName,
      isMast(item.attr) ? "例如：標題移到左下，插畫縮小一半" :
      session.fields.has(item.key+".plotHours") ? "例如：只顯示最近 24 小時，改成折線，隱藏軸線" :
      session.fields.has(item.key+".eventDisplay") ? "例如：顯示下一個事件的剩餘天數" :
      session.fields.has(item.key+".onlyActive") ? "例如：只顯示開啟中的，依房間排序，最多五列" :
      session.fields.has(item.key+".visibleReadings") ? "例如：只顯示太陽能和電池，數值改成 kW" :
      session.fields.has(item.key+".foldBrightness") ? "例如：收起亮度滑桿" :
      group ? "例如：間距加大" :
      forecast ? (item.type==="chart" ? "例如：顯示 6 筆，只留天氣與氣溫" : "例如：改成五天，只留天氣、高低溫與降雨量") : heading ? "例如：標題放大一點" :
      item.attr==="headerArt" ? "例如：改成夜晚的山景" : "例如：改成暖橘色，增加內距");
    const name = ui("div", "manual-path", item.label);
    const parent=session.parents.get(item.key);
    if (parent && session.fields.has(parent+".cardGap") && board.editNodes.has(session.fields.get(parent+".cardGap").id))
      props.append(panel.button("選取上層群組",()=>select(parent+".cardGap")));
    const placement = item.key + ".iconOffset";
    const flag = visibilityKey(item);
    const art = item.attr === "headerArt";
    if ((art || item.attr === "title") && session.fields.has(flag)) {
      const hidden = session.get(flag).value;
      const toggle = panel.button((hidden ? "顯示" : "隱藏") + (art ? "插畫" : "標題"), () => toggleVisibility(key));
      toggle.className = "mast-visibility";
      toggle.setAttribute("aria-pressed",String(!!hidden));
      props.append(name, toggle);
      protection(flag, "保留" + (art ? "插畫" : "標題") + "顯示設定");
      const scaleKey=item.key+".titleScale";
      if (heading && session.fields.has(scaleKey)) {
        const scale=field(props,"標題大小","select");
        for (const [value,label] of [["","依原設計"],["85","85%"],["100","100%"],["115","115%"],["130","130%"]]) {
          const option=el("option",label);
          option.value=value;
          scale.append(option);
        }
        scale.value=session.get(scaleKey).value??"";
        scale.onchange=()=>{
          session.set(scaleKey,scale.value?Number(scale.value):null,!!scale.value);
          properties();
          refresh();
          props.querySelector("select").focus({preventScroll:true});
        };
        protection(scaleKey,"保護標題大小");
      }
      if (art) {
        const status = ui("div", "mast-progress");
        status.setAttribute("role","status");
        const button = panel.button("重新生成插畫", () => redraw(key,status,button));
        button.classList.add("mast-redraw");
        button.disabled = !!hidden;
        props.append(button, status, el("small", hidden ? "顯示插畫後即可重新生成。" :
          "沿用專案提示與風格，僅重繪主視覺。會呼叫已設定的模型服務。"));
        protection(key, "保留這幅插畫，優先於 AI 修訂");
        if (current.value) props.append(panel.button("恢復最初插畫", () => {
          session.set(key, null, false);
          properties();
          refresh();
        }));
        return;
      }
    }
    if (isTuning(item.attr)) {
      const owner=tuneOwner??item;
      name.textContent=isMast(item.attr)?areaName:session.get(owner.key+".label")?.value ?? session.names.get(owner.id);
      props.append(name);
      tuningEditor(props,session,key,item,owner,refresh,choice=>select(choice,owner));
      const back=[owner.key+".readingLabel",owner.key+".label",owner.key+".text"].find(k=>session.fields.has(k));
      if (back) props.append(panel.button("返回文字與圖示",()=>select(back)));
      return;
    }
    const fields=tuneFields(session,item);
    const modes=fields.filter(k=>isLabelMode(session.fields.get(k).attr));
    if (modes.length) props.append(panel.button(modes.length>1 ? "預報明細標籤" : "標籤顯示方式",()=>select(modes[0],item)));
    const structure=fields.filter(k=>isForecastOption(session.fields.get(k).attr));
    if (structure.length) props.append(panel.button("預報內容",()=>select(structure[0],item)));
    const tuning=fields.filter(k=>!modes.includes(k) && !structure.includes(k));
    const openAppearance=()=>select(tuning[0],item);
    const position = item.key + ".readingOffset";
    if (session.fields.has(position)) {
      props.append(el("small","即時數值由 Home Assistant 更新，無法手動輸入。可調整標籤與外觀。"));
      if (item.attr==="readingOffset") {
        props.append(name);
        adjuster=iconAdjuster(props, session, item.key+".",refresh,true);
        const label=[item.key+".readingLabel",item.key+".label"].find(k=>session.fields.has(k));
        if (label) props.append(panel.button("編輯標籤與圖示",()=>select(label)));
        if (tuning.length) props.append(panel.button("外觀與排列",openAppearance));
        return;
      }
      props.append(panel.button("調整讀值位置與字級",()=>select(position)));
    }
    if (item.attr === "iconOffset") {
      const label = session.get(item.key + ".label")?.value;
      if (label) name.textContent = label + " · 位置與大小";
      props.append(name);
      adjuster = iconAdjuster(props, session, item.key + ".", refresh);
      props.append(panel.button("更換圖示", () => select(item.key + ".bundledIcon")));
      return;
    }
    const original = ui("div", "manual-original", "原稿 · " + (item.value || "無圖示"));
    if (!name.parentNode) props.append(name);
    props.append(original);
    if (tuning.length && item.id) props.append(panel.button("外觀與排列",openAppearance));
    if (item.kind === "view" && board.doc.views.length > 1)
      props.append(el("small", "頁面與導覽列共用這個標題。"));
    if (item.attr === "label")
      props.append(el("small", "只改名稱，即時讀值與操作仍來自原裝置。"));
    const check = field(props, "保留手動微調，優先於 AI 修訂");
    check.type = "checkbox";
    check.parentElement.className = "toggle-line";
    check.checked = current.protect;
    check.disabled = !current.value;
    check.onchange = () => {
      session.set(key, session.get(key).value, check.checked);
      refresh();
    };
    if (item.attr === "bundledIcon" || item.attr === "readingIcon") {
      if (item.attr==="readingIcon" && current.value)
        props.append(panel.button("恢復預設圖示",()=>{session.set(key,null,false);refresh();properties();}));
      if (session.fields.has(placement))
        props.append(panel.button("調整位置與大小", () => select(placement)));
      const search = field(props, "搜尋圖示", "input");
      search.type = "search";
      search.placeholder = "名稱、分類或用途";
      const results = ui("div", "manual-icons");
      const count = ui("div", "manual-original");
      count.setAttribute("role", "status");
      function filter() {
        results.replaceChildren();
        const term = search.value.toLowerCase().trim();
        for (const [id, definition] of Object.entries(icons)) {
          const label = definition.usage + " · " + id;
          if (!(label + " " + definition.category).toLowerCase().includes(term)) continue;
          const button = el("button");
          button.type = "button";
          button.title = label;
          button.setAttribute("aria-label", label);
          button.setAttribute("aria-pressed", String(session.get(key).value === id));
          button.append(bundledTileIcon(id, definition));
          button.onclick = () => {
            session.set(key, id, id !== item.value || item.protect);
            check.checked = session.get(key).protect;
            check.disabled = false;
            for (const sibling of results.children)
              sibling.setAttribute("aria-pressed", String(sibling === button));
            refresh();
          };
          results.append(button);
        }
        count.textContent = results.childElementCount + " 個圖示";
      }
      search.oninput = filter;
      filter();
      props.append(count, results);
    } else {
      const input = field(props, captions[item.attr], item.attr === "text" ? "textarea" : "input");
      input.maxLength = limits[item.attr];
      input.value = current.value;
      let typing = false;
      input.onblur = () => { typing = false; };
      input.oninput = () => {
        const value = input.value.trim();
        check.checked = value !== item.value || item.protect;
        check.disabled = !value;
        session.set(key, value, check.checked, typing);
        typing = true;
        refresh();
      };
      input.onkeydown = event => {
        if (event.key === "Escape" && !event.isComposing && typing) {
          event.stopPropagation();
          move(true);
          list.focus();
        }
      };
      const iconKey = item.key + (session.fields.has(item.key+".readingIcon") ? ".readingIcon" : ".bundledIcon");
      if (session.fields.has(iconKey)) {
        const icon = session.get(iconKey).value;
        const change = panel.button("更換圖示", () => select(iconKey));
        if (icon) change.prepend(bundledTileIcon(icon, icons[icon]));
        props.append(change);
        if (session.fields.has(placement))
          props.append(panel.button("調整位置與大小", () => select(placement)));
      }
    }
    props.append(panel.button("重設此欄位", () => {
      session.set(key, item.value, item.protect);
      refresh();
      properties();
    }));
    props.append(check.parentElement);
  }
  function select(key, owner, focusVisibility = false) {
    if (!session.fields.has(key) || stale || redrawing) return;
    trial = comparing = false;
    selected = key;
    tuneOwner=owner??session.fields.get(key);
    const item = session.fields.get(key);
    if (item.vid) board.view = item.vid;
    query.value = "";
    updateList();
    properties();
    refresh();
    sheet.scrollTop = 0;
    notice.textContent = "";
    revealSelection();
    if (focusVisibility || item.attr === "headerArt") props.querySelector(".mast-visibility").focus({preventScroll:true});
    else if (adjuster) adjuster.focus();
    else if (isTuning(item.attr)) props.querySelector('.tune-tabs [aria-pressed="true"]')?.focus({preventScroll:true});
    else props.querySelector("input:not([type=checkbox]),textarea")?.focus({preventScroll:true});
  }
  function revealSelection() {
    const target = host.querySelector("[data-manual-selected]");
    if (!target || sheet.hidden || typeof panel.scrollBy !== "function") return;
    const rect = target.getBoundingClientRect();
    const bounds = panel.getBoundingClientRect();
    const mobile = sheet.getBoundingClientRect().left < host.getBoundingClientRect().right;
    const top = bounds.top + (panel.appBar?.offsetHeight || 0) + 12;
    const bottom = (mobile ? sheet.getBoundingClientRect().top : bounds.bottom) - 20;
    if (rect.bottom > bottom || rect.top < top) {
      panel.scrollBy({top: rect.top - top - Math.max(0, bottom - top - rect.height) * 0.65, behavior: "instant"});
    }
  }
  function move(back) {
    session.move(back);
    properties();
    refresh();
  }
  function capture(event) {
    if (!session || trial || stale) return;
    const nav = event.target.closest("nav button");
    const item = event.target.closest("[data-manual-field]");
    if (event.type === "keydown" && ["Tab", "Escape"].includes(event.key)) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (comparing || event.type !== "click" && !(event.type === "keydown" && ["Enter"," "].includes(event.key))) return;
    if (nav && !item) {
      const view = board.doc.views[[...nav.parentElement.children].indexOf(nav)];
      if (view) { board.view = view.id; repaint(); }
    } else if (item) {
      const key=item.dataset.manualField;
      const position=key.slice(0,key.lastIndexOf(".")+1)+"readingOffset";
      const hourly=session.fields.get(key)?.type==="chart";
      const detail=event.target.closest(hourly ? ".weather-note,.weather-low" : ".weather-note");
      if (detail) {
        const mode=event.target.closest("[data-metric]")?.dataset.metric ??
          (hourly && detail.matches(".weather-note") ? "wind" : "rain");
        const field=key.slice(0,key.lastIndexOf(".")+1)+mode+"LabelMode";
        if (session.fields.has(field)) return select(field);
      }
      select(session.fields.has(position) && event.target.closest(outputSelector+",.series-day,.chart-svg") ? position : key);
    }
    else notice.textContent = event.target.closest('[data-generated-card="media"]')
      ? "複合播放器不可拆分或移動音量，請保留整張播放器，或選取獨立音量讀值。"
      : "請選擇可編元素。即時數值與裝置動作無法改寫。";
  }
  function keys(event) {
    if (redrawing || saving) return;
    if (event.key === "Escape" && !event.isComposing) {
      selected = null;
      comparing = trial = false;
      refresh();
      simulate.focus();
    }
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "z" &&
      !event.target.matches("input,textarea") && !comparing) {
      event.preventDefault();
      move(!event.shiftKey);
    }
  }
  function dispose() {
    if (!session) return;
    globalThis.removeEventListener("beforeunload", beforeUnload);
    globalThis.visualViewport?.removeEventListener("resize", revealSelection);
    for (const type of ["click","pointerdown","keydown","input","change"]) host.removeEventListener(type, capture, true);
    layout.removeEventListener("keydown", keys);
    adjuster?.detach();
    adjuster = null;
    board.adjustingIcon = board.adjustingReading = null;
    if (panel.workspaceBack) panel.workspaceBack.textContent = "返回專案庫";
    sheet.remove();
    toolbar.remove();
    inspector.hidden = tools.hidden = enter.hidden = false;
    mode.textContent = "模擬控制";
    layout.removeAttribute("data-editing");
    layout.removeAttribute("data-properties");
    board.editNodes = null;
    host.inert = false;
    if (!stale && board.doc && board.revision === draft.id) {
      board.doc = session.original;
      board.draw();
    }
    session = null;
  }
  async function submit() {
    if (saving || redrawing || stale || !changed()) return;
    if (trial) { trial = false; refresh(); }
    const clipped = [...host.querySelectorAll("[data-manual-field]")].find(node =>
      Object.hasOwn(limits,session.fields.get(node.dataset.manualField)?.attr) &&
      session.changes.has(node.dataset.manualField) && node.clientWidth > 0 &&
        (node.scrollWidth > node.clientWidth + 2 || node.scrollHeight > node.clientHeight + 2));
    if (clipped) {
      select(clipped.dataset.manualField);
      notice.textContent = "修改後的內容超出範圍，請縮短文字。";
      props.prepend(el("p", notice.textContent));
      return;
    }
    saving = true;
    operation ??= operationId();
    sheet.inert = toolbar.inert = host.inert = true;
    try {
      await panel.ws("revisions/edit", {
        projectId:project.id, expectedVersion:project.version, baseRevisionId:draft.id,
        operationId:operation, changes:[...session.changes.values()],
      });
      if (epoch !== panel.epoch) return;
      dispose();
      await panel.edit(project.id);
      panel.status("已存草稿，尚未發布。", "success");
    } catch (error) {
      if (!session) return;
      notice.textContent = studioError(error, "未儲存，請重試。");
      panel.status(notice.textContent, "error");
      if (error.code === "stale_revision") conflict();
    } finally {
      saving = false;
      sheet.inert = toolbar.inert = host.inert = false;
    }
  }
  function conflict() {
    stale = true;
    adjuster?.detach();
    selected = null;
    refresh();
    sheet.hidden = true;
    toolbar.replaceChildren(summary);
    for (const [key, {value}] of session.changes) {
      const {attr,label}=session.fields.get(key);
      const description = isTuning(attr) ? tuneText(attr,value,session.names) :
        value === null ? "依原設計" : attr === "headerArt" ? "新插畫" :
          typeof value === "boolean" ? (value ? "隱藏" : "顯示") :
            typeof value === "object" ? [value.x,value.y].join(", ") : value;
      toolbar.append(el("p",label+" → "+description));
    }
    toolbar.append(panel.button("查看最新草稿", () => panel.edit(project.id)));
  }
  function begin() {
    if (!board.doc || board.revision !== draft.id) {
      panel.status("請先重新載入最新草稿。", "error");
      return;
    }
    session = new EditSession(draft, board.doc);
    if (!session.fields.size) { session = null; panel.status("此頁沒有可編欄位，請改用修訂草稿。"); return; }
    inspector.hidden = tools.hidden = enter.hidden = true;
    layout.dataset.editing = "";
    panel.status("");
    trial = comparing = saving = stale = redrawing = false;
    selected = null;
    toolbar = ui("div", "manual-toolbar");
    const actions = ui("div","manual-actions");
    summary = ui("span", "manual-summary");
    summary.setAttribute("role", "status");
    notice = ui("div", "manual-notice");
    notice.setAttribute("role", "alert");
    undo = el("button", "復原");
    redo = el("button", "重做");
    undo.onclick = () => move(true);
    redo.onclick = () => move(false);
    compare = el("button", "比較原稿");
    compare.onclick = () => { comparing = !comparing; refresh(); };
    simulate = el("button", "試用");
    simulate.onclick = () => { trial = !trial; refresh(); };
    save = el("button", "儲存為新草稿");
    save.className = "primary";
    save.onclick = submit;
    actions.append(undo, redo, compare, simulate, panel.button("放棄修改", () => {
      if (leave()) { dispose(); enter.focus(); }
    }), save);
    shortcuts = ui("div","mast-shortcuts");
    for (const [key, item] of session.fields) {
      if (item.attr==="titleAnchor") {
        const target=panel.button("標題與插畫",()=>select(key));
        target.dataset.key=key;
        shortcuts.append(target);
        continue;
      }
      if (!["title","headerArt"].includes(item.attr) || !session.fields.has(visibilityKey(item))) continue;
      const button = panel.button("", () => {
        if (session.get(visibilityKey(item)).value) toggleVisibility(key);
        else select(key);
      });
      button.dataset.key = key;
      shortcuts.append(button);
    }
    toolbar.append(summary, actions, notice, shortcuts);
    bar.after(toolbar);
    sheet = ui("aside","manual-sheet studio-surface");
    const top = ui("div", "manual-actions");
    top.append(el("h2", "微調"), panel.button("收合", () => { if (redrawing) return; selected = null; refresh(); simulate.focus({preventScroll:true}); }));
    props = ui("div","manual-properties");
    region=regionPrompt(panel,refineRegion);
    sheet.append(top, region.root, props);
    layout.append(sheet);
    const picker = ui("details","manual-picker");
    picker.append(el("summary","可編元素"));
    query = field(picker,"搜尋元素");
    query.type = "search";
    query.oninput = updateList;
    list = field(picker,"選擇元素","select");
    list.onchange = () => select(list.value);
    picker.ontoggle = () => { if (picker.open) query.focus(); };
    toolbar.append(picker);
    updateList();
    for (const type of ["click","pointerdown","keydown","input","change"]) host.addEventListener(type, capture, true);
    layout.addEventListener("keydown", keys);
    globalThis.addEventListener("beforeunload", beforeUnload);
    globalThis.visualViewport?.addEventListener("resize", revealSelection);
    refresh();
    simulate.focus();
  }
  function snapshot() {
    if (!session || saving) return;
    if (board.revision !== draft.id) { conflict(); return; }
    const fresh = new EditSession(draft, board.doc);
    if ([...session.fields.keys()].some(key => !fresh.fields.has(key))) { stale = true; dispose(); return; }
    session.original = fresh.original;
    repaint();
  }
  return {
    dispose, snapshot, leave,
    get active() { return Boolean(session); },
    back() {
      if (trial || comparing) {
        const origin = trial ? simulate : compare;
        trial = comparing = false;
        refresh();
        origin.focus();
        return;
      }
      if (!leave()) return;
      dispose();
      enter.focus();
    },
  };
}
