import { el } from "./dashboard.js";
import { contrast, ink } from "./tuning.js";

const labelStyles = {text:"文字標籤",icon:"圖示",both:"圖示＋文字"};
export const isLabelMode = attr => ["labelMode","rainLabelMode","windLabelMode"].includes(attr);
const forecastNames = {condition:"天氣",temperature:"高溫",low:"低溫",rain:"降水量",probability:"降雨機率",wind:"風速"};
const densities={compact:"精簡",detailed:"詳細"};
export const isForecastOption = attr=>["forecastDays","forecastSlots","forecastFields","forecastDensity"].includes(attr);
const layouts={
  plotHours:"圖表時段",plotStyle:"圖表類型",plotAxes:"座標軸",onlyActive:"開啟狀態篩選",roomSort:"房間排序",rowLimit:"列數上限",
  visibleReadings:"保留讀數",displayPower:"功率單位",foldBrightness:"亮度滑桿",eventDisplay:"行程倒數",titleAnchor:"標題位置",artScale:"插畫比例",
};
const values={line:"折線",bars:"長條",area:"面積",visible:"顯示",hidden:"隱藏",on:"只顯示開啟中",all:"全部",original:"原順序",
  collapsed:"收合",expanded:"展開",days:"剩餘天數",date:"日期","bottom-left":"左下","bottom-right":"右下","top-left":"左上","top-right":"右上"};
export const isStructure=attr=>Object.hasOwn(layouts,attr);
export const tuningLabels = {
  ...layouts,
  forecastDays:"預報天數",forecastSlots:"預報筆數",forecastFields:"顯示欄位",forecastDensity:"詳細程度",
  labelMode:"標籤顯示", rainLabelMode:"降水量標籤", windLabelMode:"風速標籤",
  surfaceTone:"卡面主色", accentTone:"強調色", cardPadding:"卡片內距",
  cardGap:"群組間距", hideReading:"讀值顯隱", hideIcon:"圖示顯隱", hideNote:"說明顯隱", cardOrder:"卡片排序",
};
export const isTuning = attr => Object.hasOwn(tuningLabels,attr);
const palette = ["#25365E","#5C49BF","#0D716B","#C44E34","#FFD18F","#FCF6E8"];
export function tuneText(attr,value,names) {
  if (value == null) return "依原設計";
  if (attr==="visibleReadings") return value.map(id=>names?.get(id)??id).join("、");
  if (attr==="plotHours") return value+" 小時";
  if (attr==="artScale") return value+"%";
  if (attr==="rowLimit") return value+" 列";
  if (attr==="roomSort" && value==="area") return "依房間";
  if (isStructure(attr)) return values[value]??value;
  if (isLabelMode(attr)) return labelStyles[value];
  if (attr==="forecastDays") return value+" 天";
  if (attr==="forecastSlots") return value+" 筆";
  if (attr==="forecastDensity") return densities[value];
  if (attr==="forecastFields") return value.map(f=>f==="temperature"?"氣溫":forecastNames[f]).join("、");
  if (attr === "cardOrder") return value.map(row=>row.map(id=>names?.get(id)??id).join(" → ")).join("／");
  if (attr.startsWith("hide")) return "隱藏";
  return typeof value === "number" ? value + " px" : value;
}

function button(parent,title,act) {
  const element = el("button",title);
  element.type = "button";
  element.onclick = act;
  parent.append(element);
  return element;
}

export function tuneFields(session, item) {
  const parent = session.parents.get(item.key);
  return Object.keys(tuningLabels).map(attr=>{
    const group = attr==="cardOrder" || attr==="cardGap";
    return (group && parent && !session.fields.has(item.key+"."+attr) ? parent : item.key)+"."+attr;
  }).filter(key=>session.fields.has(key));
}

export function tuningEditor(root,session,key,item,owner,refresh,switchTo) {
  const {attr} = item;
  const read = () => session.get(key).value;
  const tabBar = el("div");
  tabBar.className="tune-tabs";
  for (const choice of tuneFields(session,owner)) {
    if (isForecastOption(session.fields.get(choice).attr)!==isForecastOption(attr)) continue;
    if (isLabelMode(session.fields.get(choice).attr) !== isLabelMode(attr)) continue;
    const tab = button(tabBar,tuningLabels[session.fields.get(choice).attr],()=>switchTo(choice));
    tab.setAttribute("aria-pressed",String(choice===key));
  }
  const box = el("div"), help = el("small");
  box.className="tune-box";
  help.setAttribute("role","status");
  const label = el("label","保護"+tuningLabels[attr]);
  label.className="toggle-line";
  const locked = el("input");
  locked.type="checkbox";
  label.prepend(locked);
  const heading=el("div");
  heading.className="tune-heading";
  const title=el("strong",tuningLabels[attr]);
  heading.append(title);
  const reset=button(heading,"用預設",()=>change(null));
  root.append(tabBar,box,label);
  box.append(heading);
  let paint;
  function update() {
    locked.checked=!!session.get(key).protect;
    locked.disabled=reset.disabled=read()==null;
    paint();
  }
  function change(value,merge=false,protect=value!=null) {
    if (JSON.stringify(read())===JSON.stringify(value) && session.get(key).protect===protect) return;
    session.set(key,value,protect,merge);
    refresh();
    update();
  }
  locked.onchange=()=>change(read(),false,locked.checked);

  if (isStructure(attr)) {
    const value=el("output");
    box.append(value);
    paint=()=>{value.textContent=tuneText(attr,read(),session.names);};
    help.textContent="從上方輸入區塊提示調整。請先解除要重改的欄位保護，或選「用預設」。";
  } else if (attr==="forecastFields") {
    const hourly=item.type==="chart";
    const names={...forecastNames};
    if (hourly) {
      names.temperature="氣溫";
      delete names.low;
    }
    const keys=Object.keys(names);
    const defaultFields=keys.filter(f=>f!=="probability" && (item.forecastDetails || !["rain","wind"].includes(f) || (hourly && f==="rain")));
    const group=el("div");
    group.className="tune-tabs";
    group.setAttribute("role","group");
    group.setAttribute("aria-label","顯示欄位");
    box.append(group);
    const options=keys.map(f=>{
      const option=button(group,names[f],()=>{
        const current=read()??defaultFields;
        const next=keys.filter(k=>k===f ? !current.includes(k) : current.includes(k));
        if(next.length) change(next);
      });
      return {option,f};
    });
    paint=()=>{
      const current=read()??defaultFields;
      for(const {option,f} of options){
        option.setAttribute("aria-pressed",String(current.includes(f)));
        option.disabled=current.length===1 && current.includes(f);
      }
    };
    help.textContent="日期或時間固定顯示，至少保留一項讀值。資料不足時顯示 —。";
  } else if (isForecastOption(attr)) {
    const size=attr==="forecastDays"?14:48;
    const choices=attr==="forecastDensity"?Object.entries(densities):
      Array.from({length:size},(_,i)=>[String(i+1),tuneText(attr,i+1)]);
    const input=el("select");
    input.setAttribute("aria-label",title.textContent);
    for (const [value,text] of choices) {
      const option=el("option",text);
      option.value=value;
      input.append(option);
    }
    input.onchange=()=>change(attr==="forecastDensity"?input.value:Number(input.value));
    box.append(input);
    paint=()=>{input.value=String(read()??(attr==="forecastDensity"?"detailed":item.forecastDefault??6));};
    help.textContent=attr==="forecastDensity"?"調整排版密度，內容請在「顯示欄位」選擇。":"實際可用的預報範圍與時間間隔由天氣來源決定。";
  } else if (isLabelMode(attr)) {
    const choices=el("div");
    choices.className="tune-tabs label-choices";
    choices.setAttribute("role","group");
    choices.setAttribute("aria-label",title.textContent);
    const options=Object.entries(labelStyles).map(([value,text])=>{
      const option=button(choices,text,()=>change(value));
      return {option,value};
    });
    paint=()=>{
      const active=read() ?? (attr==="labelMode" ? null : "text");
      for (const {option,value} of options) option.setAttribute("aria-pressed",String(value===active));
    };
    box.append(choices);
    help.textContent="只改標籤，數值與單位仍由 Home Assistant 更新。選「用預設」恢復原設計。";
  } else if (attr.endsWith("Tone")) {
    const theme=session.original.theme;
    const fallback=attr==="surfaceTone" ? theme.presentation?.cardColor ?? (theme.colorScheme==="dark"?"#182342":"#FFFFFF") : theme.accentColor ?? "#303FC5";
    const swatches=el("div"),custom=el("div");
    swatches.className="tune-swatches";
    custom.className="tune-custom";
    const picker=el("input"), hex=el("input");
    picker.type="color";
    picker.setAttribute("aria-label","自訂"+title.textContent);
    hex.type="text";
    hex.maxLength=7;
    hex.setAttribute("aria-label",title.textContent+"色碼");
    hex.spellcheck=false;
    const choices=palette.map(color=>{
      const b=button(swatches,"",()=>change(color));
      b.style.setProperty("--swatch",color);
      b.setAttribute("aria-label",title.textContent+" "+color);
      return b;
    });
    let merge=false;
    picker.oninput=()=>{change(picker.value.toUpperCase(),merge);merge=true;};
    picker.onchange=picker.onblur=()=>{merge=false;};
    hex.oninput=()=>{
      if (/^#[\da-f]{6}$/i.test(hex.value)) {
        change(hex.value.toUpperCase());
        paint();
      } else help.textContent="請輸入 # 加六位色碼，例如 #25365E。未完成的色碼不會套用。";
    };
    hex.onblur=()=>paint();
    custom.append(picker,hex);
    box.append(swatches,custom);
    paint=()=>{
      const color=read()??fallback;
      picker.value=color;
      hex.value=color.toUpperCase();
      choices.forEach((b,i)=>b.setAttribute("aria-pressed",String(read()===palette[i])));
      const surface=session.get(item.key+".surfaceTone")?.value;
      const accent=session.get(item.key+".accentTone")?.value;
      if (!read()) {
        help.textContent="沿用原設計。色票為建議色，請在預覽確認材質與狀態。";
        return;
      }
      const ratio=contrast(ink(color),color).toFixed(2);
      help.textContent=(attr==="surfaceTone"?"文字":"圖示前景")+"對比 "+ratio+"∶1。";
      if (surface && accent) {
        const pair=contrast(surface,accent);
        help.textContent+="兩色對比 "+pair.toFixed(2)+"∶1。"+(pair<3?"低於 3∶1，建議更換強調色。":"");
      } else help.textContent+="請在預覽確認原背景與開關兩態。";
    };
  } else if (attr==="cardPadding" || attr==="cardGap") {
    const slider=el("input"), value=el("output");
    slider.type="range";
    slider.min=8;
    slider.max=32;
    slider.step=1;
    slider.setAttribute("aria-label",title.textContent);
    let merge=false;
    slider.oninput=()=>{change(Number(slider.value),merge);merge=true;};
    slider.onchange=slider.onblur=()=>{merge=false;};
    box.append(value,slider);
    paint=()=>{
      slider.value=read()??12;
      value.textContent=tuneText(attr,read());
      const cap=attr==="cardPadding"?14:12;
      help.textContent=(attr==="cardGap"?"套用到同一群組。":"")+"手機最多 "+cap+" px，保留寬版設定。";
    };
  } else if (attr==="hideIcon" && session.get(item.key+".labelMode")?.value) {
    button(box,"調整標籤顯示方式",()=>switchTo(item.key+".labelMode"));
    paint=()=>{help.textContent="標籤樣式已指定圖示顯示方式。選「文字標籤」可隱藏圖示，選「用預設」則恢復原本的圖示設定。";};
  } else if (attr.startsWith("hide")) {
    const toggle=button(box,"",()=>change(read()?null:true));
    paint=()=>{
      toggle.textContent=(read()?"顯示":"隱藏")+(attr==="hideIcon"?"圖示":attr==="hideReading"?"讀值":"說明");
      help.textContent="只影響外觀，裝置綁定保持不變。隱藏後可從「可編元素」找回。";
    };
  } else {
    const list=el("div");
    list.className="tune-sort";
    box.append(list);
    const original=session.groups[key];
    const name=id=>session.get("node."+item.vid+"."+id+".readingLabel")?.value ?? session.get("node."+item.vid+"."+id+".label")?.value ?? session.names.get(id) ?? id;
    paint=()=>{
      list.replaceChildren();
      const groups=read()??original;
      groups.forEach((ids,group)=>{
        const block=el("div");
        for (const [i,id] of ids.entries()) {
          const row=el("div");
          row.className="tune-row";
          row.append(el("span",name(id)));
          for (const delta of [-1,1]) {
            const action=delta===1?"下移":"上移";
            const b=button(row,delta===1?"↓":"↑",()=>{
              const next=groups.map(order=>order.slice());
              const order=next[group];
              [order[i],order[i+delta]]=[order[i+delta],order[i]];
              change(JSON.stringify(next)===JSON.stringify(original)?null:next);
              const moved=list.children[group].children[i+delta];
              (moved.querySelector('[data-step="'+delta+'"]:enabled')??moved.querySelector("button:enabled"))?.focus();
              help.textContent=name(id)+" 已移到第 "+(i+delta+1)+" 位。";
            });
            b.dataset.step=delta;
            b.setAttribute("aria-label",action+name(id));
            b.disabled=!ids[i+delta];
          }
          block.append(row);
        }
        list.append(block);
      });
      help.textContent="同組內上移或下移，鍵盤可用 Tab 選擇後按 Enter。";
    };
  }
  box.append(help);
  update();
}
