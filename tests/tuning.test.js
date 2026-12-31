import assert from "node:assert/strict";
import { test } from "node:test";
import { Window } from "happy-dom";
import { EditSession } from "../custom_components/urdash/frontend/manual.js";
import { contrast, displayed, ink, ordered, tuneElement, tuneGroup } from "../custom_components/urdash/frontend/tuning.js";
import { tuningEditor } from "../custom_components/urdash/frontend/tuning-editor.js";

globalThis.document = new Window().document;
const doc = {theme:{}, views:[{
  id:"living",title:"客廳",
  root:{id:"row",type:"grid",children:[
    {id:"lamp",type:"switch",label:"主燈",bundledIcon:"bulb",iconScale:85},
    {id:"caption",type:"text",text:"晚安"},
    {id:"wall",type:"switch",label:"壁燈"},
  ]},
}]};
const row = "node.living.row.", lamp = "node.living.lamp.";
const order = row+"cardOrder";
const draft = {editable:[
  order,row+"cardGap","node.living.caption.text","node.living.caption.hideNote",
  ...["label","surfaceTone","accentTone","cardPadding","hideIcon"].map(k=>lamp+k),
],orderGroups:{[order]:[["lamp","wall"]]}};

function panel(session,key) {
  const box=document.createElement("div");
  const item=session.fields.get(key);
  tuningEditor(box,session,key,item,item,()=>{},()=>{});
  return box;
}

test("order changes real sibling order, restores notes, preserves device and symbol metadata",()=>{
  const session=new EditSession(draft,doc);
  const list=panel(session,order);
  list.querySelector('[aria-label="上移壁燈"]').click();
  const visible=()=>displayed(session.project(false).views[0].root);
  assert.deepEqual(visible().map(c=>c.id),["wall","caption","lamp"]);
  session.set("node.living.caption.hideNote",true);
  session.set(lamp+"hideIcon",true);
  assert.deepEqual(visible().map(c=>c.id),["wall","lamp"]);
  assert.equal(visible()[1].iconScale,85);
  assert.equal(visible()[1].bundledIcon,"bulb");
  assert.deepEqual(session.project(true),doc);
  session.move(true);
  assert.equal(visible()[1].hideIcon,undefined);
  session.move(false);
  assert.equal(visible()[1].hideIcon,true);
  session.set("node.living.caption.hideNote",null,false);
  assert.equal(visible()[1].text,"晚安");
  list.querySelector('[aria-label="下移壁燈"]').click();
  assert.equal(session.changes.has(order),false);
  assert.deepEqual(ordered(["lamp","fixed"],[["redacted","lamp"]],k=>k),["lamp","fixed"]);
});

test("color controls reject invalid text and warn on low contrast without applying global style",()=>{
  const session=new EditSession(draft,doc);
  const box=panel(session,lamp+"surfaceTone");
  box.querySelector('.tune-swatches button').click();
  const other=panel(session,lamp+"accentTone");
  const field=other.querySelector('input[type="text"]');
  field.value="red";
  field.oninput();
  assert.equal(session.get(lamp+"accentTone").value,null);
  field.value="#25365f";
  field.oninput();
  assert.match(other.querySelector("small").textContent,/低於/);
  assert.equal(session.get(lamp+"accentTone").value,"#25365F");
  const [one,,two]=session.project(false).views[0].root.children;
  const a=document.createElement("div"), b=document.createElement("div");
  tuneElement(a,one);
  tuneElement(b,two);
  assert.equal(a.style.getPropertyValue("--local-ink"),"#ffffff");
  assert.equal(a.style.getPropertyValue("--local-accent"),"#25365F");
  assert.equal(b.getAttribute("style"),null);
  assert.equal(contrast("#ffffff","#000000"),21);
  for(const color of ["#777777","#FEFAB1","#111111"]) assert.ok(contrast(ink(color),color)>=4.5);
});

test("spacing is responsive in both directions and slider input is one undo step",()=>{
  const session=new EditSession(draft,doc);
  const box=panel(session,row+"cardGap");
  const slider=box.querySelector('input[type="range"]');
  for(const value of ["20","32"]) {
    slider.value=value;
    slider.oninput();
  }
  assert.equal(session.history.length,1);
  const shell=document.createElement("div");
  shell.innerHTML='<div class="edition"><div class="edition-cells"></div></div>';
  for(const mobile of [false,true,false]) {
    tuneGroup(shell,session.get(row+"cardGap").value,mobile);
    assert.equal(shell.firstChild.dataset.gap,mobile?"12":"32");
    assert.equal(shell.querySelector(".edition-cells").style.gap,mobile?"12px":"32px");
  }
  session.move(true);
  assert.deepEqual(session.project(false),doc);
});

test("reading edits use server keys, compare without mutation and undo per property",()=>{
  const root={id:"root",type:"grid",children:[{id:"temp",type:"value",bindingId:"outside",label:"氣溫"}]};
  const doc={views:[{id:"v",title:"天氣",root}]};
  const prefix="node.v.temp.";
  const edit=new EditSession({editable:["label","readingScale","readingOffset","readingIcon"].map(k=>prefix+k)},doc);
  assert.equal(edit.fields.has(prefix+"value"),false);
  assert.equal(edit.get(prefix+"readingScale").value,100);
  edit.set(prefix+"readingScale",130);
  edit.set(prefix+"readingOffset",{x:2,y:5});
  assert.deepEqual(edit.project(true),doc);
  edit.move(true);
  assert.equal(edit.project(false).views[0].root.children[0].readingOffset,undefined);
  edit.move(false);
  const value=edit.project(false).views[0].root.children[0];
  assert.deepEqual(value,{...root.children[0],readingScale:130,readingOffset:{x:2,y:5}});
});

test("manual label options are independent, reversible, resettable and invisible to read-only sessions",()=>{
  const root={id:"grid",type:"grid",children:[{id:"days",type:"seriesDay",label:"三日預報"}]};
  const original={views:[{id:"weather",title:"天氣",root}]};
  const prefix="node.weather.days.",rain=prefix+"rainLabelMode",wind=prefix+"windLabelMode";
  const session=new EditSession({editable:[rain,wind]},original);
  assert.equal(new EditSession({editable:[]},original).fields.size,0);
  const options=panel(session,rain);
  const choose=label=>[...options.querySelectorAll("button")].find(b=>b.textContent===label).click();
  choose("圖示");
  assert.equal(session.get(rain).protect,true);
  assert.equal(session.get(wind).value,null);
  assert.equal(session.project(false).views[0].root.children[0].rainLabelMode,"icon");
  assert.deepEqual(session.project(true),original);
  choose("圖示＋文字");
  session.move(true);
  assert.equal(session.get(rain).value,"icon");
  session.move(false);
  assert.equal(session.get(rain).value,"both");
  choose("用預設");
  assert.deepEqual(session.project(false),original);
  assert.equal(session.changes.size,0);
});

test("a scoped AI proposal is a single undo step and rejects cross-region or protected changes in full",()=>{
  const title="view.living.title", size=title+"Scale";
  const session=new EditSession({editable:[...draft.editable,title,size]},doc);
  const change=(field,value)=>({field,value,protect:true});
  session.set(lamp+"label","保留主燈");
  const before=session.project(false);
  const patch=[change(title,"夜間"),change(size,115)];
  assert.throws(()=>session.applyRegion(title,[...patch,change(lamp+"cardPadding",24)]));
  assert.deepEqual(session.project(false),before);
  session.applyRegion(title,patch);
  const after=session.project(false);
  assert.equal(after.views[0].titleScale,115);
  assert.equal(after.views[0].title,"夜間");
  assert.deepEqual(after.views[0].root,before.views[0].root);
  assert.deepEqual(session.project(true),doc);
  assert.throws(()=>session.applyRegion(title,[change(size,85)]));
  session.move(true);
  assert.deepEqual(session.project(false),before);
  session.move(false);
  assert.deepEqual(session.project(false),after);
});

test("forecast field controls, protected proposal, compare, undo and reset keep the original forecast item",()=>{
  const prefix="node.weather.days.";
  const node={id:"days",type:"seriesDay",bindingId:"source",item:{count:3}};
  const original={views:[{id:"weather",weather:{details:true},root:{id:"container",children:[node]}}]};
  const fields=["condition","temperature","low","rain"];
  const values={forecastDays:5,forecastFields:fields,forecastDensity:"compact"};
  const session=new EditSession({editable:Object.keys(values).map(k=>prefix+k)},original);
  session.applyRegion(prefix+"forecastDays",Object.entries(values).map(([k,value])=>({field:prefix+k,value,protect:true})));
  assert.deepEqual(session.project(true),original);
  session.move(true);
  assert.deepEqual(session.project(false),original);
  session.move(false);
  assert.deepEqual(session.project(false).views[0].root.children[0],{...node,...values});
  const fieldPanel=panel(session,prefix+"forecastFields");
  const wind=[...fieldPanel.querySelectorAll("button")].find(b=>b.textContent==="風速");
  assert.equal(wind.getAttribute("aria-pressed"),"false");
  wind.click();
  assert.deepEqual(session.get(prefix+"forecastFields").value,[...fields,"wind"]);
  const days=panel(session,prefix+"forecastDays").querySelector("select");
  assert.equal(days.value,"5");
  days.value="14";
  days.onchange();
  assert.equal(session.get(prefix+"forecastDays").value,14);
  assert.equal(session.project(false).views[0].root.children[0].item.count,3);
});
