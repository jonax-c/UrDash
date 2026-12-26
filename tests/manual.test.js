import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import { Dashboard, el } from "../custom_components/urdash/frontend/dashboard.js";
import { EditSession, mountManual } from "../custom_components/urdash/frontend/manual.js";

const win = new Window();
for (const name of ["document","ResizeObserver","HTMLElement","MutationObserver"]) globalThis[name] = win[name];
globalThis.addEventListener = win.addEventListener.bind(win);
globalThis.removeEventListener = win.removeEventListener.bind(win);
const json = async path => JSON.parse(await readFile(new URL(path,import.meta.url)));
const source = await json("./two_views.json");
const contract = await json("../custom_components/urdash/frontend/contract.json");
const lamp = source.views[1].root.children[0];
lamp.bundledIcon = "bulb";
const key = "node.lighting."+lamp.id+".";
const draft = {id:"r1",editable:["document.title","view.lighting.title",key+"label",key+"bundledIcon","node.overview.readings.text"]};

test("typed local edits, IME grouping, original comparison and reset keep live documents intact",()=>{
  const session = new EditSession(draft,source);
  session.set(key+"label","客");
  session.set(key+"label","客廳主燈",true,true);
  session.set(key+"bundledIcon","media_paused");
  assert.equal(session.history.length,2);
  assert.deepEqual(session.project(true),source);
  assert.equal(session.project(false).views[1].root.children[0].label,"客廳主燈");
  session.move(true);
  assert.equal(session.get(key+"bundledIcon").value,"bulb");
  session.move(false);
  assert.equal(session.get(key+"bundledIcon").value,"media_paused");
  session.set(key+"label","Main light",false);
  assert.equal(session.changes.size,1);
  for(let i=0;i<80;i++)session.set("document.title","v"+i);
  assert.equal(session.history.length,50);
  assert.equal(lamp.label,"Main light");
});

test("weather title edits retain weather settings, reject missing targets and retain field locks",()=>{
  const view={id:"lighting",title:"風",weather:{effect:"live"},root:{id:"cards",children:[]}};
  const session=new EditSession({...draft,protected:["view.lighting.title"]},{views:[view]});
  assert.equal(session.fields.size,1);
  assert.equal(session.get("view.lighting.title").protect,true);
  session.set("view.lighting.title","風起");
  assert.deepEqual(session.project(false).views[0],{...view,title:"風起"});
});

test("click selects without operating, searchable 246 glyphs, trial stays simulated, save posts only typed changes",async()=>{
  const layout=el("div"),tools=el("div"),inspector=el("aside"),bar=el("div"),host=el("div");
  const mode=el("span");
  mode.className="studio-preview-mode";
  bar.append(mode);
  layout.append(tools,bar,host,inspector);
  document.body.append(layout);
  let invoked=0, sent, simulated=0;
  const board=new Dashboard(host,contract,()=>invoked++,()=>simulated++,true,"en");
  board.event({kind:"snapshot",revisionId:"r1",document:structuredClone(source),values:{[lamp.bindingId]:{status:"ready",value:false}},controls:{[lamp.actionId]:{enabled:true}}});
  board.showView("lighting");
  const panel={dashboard:board,button:(label,fn)=>{const b=el("button",label);b.onclick=fn;return b;},edit:async()=>{},status:()=>{},ws:async(name,body)=>{sent={name,body};}};
  const api=mountManual(panel,{id:"project",version:4},draft,{layout,tools,bar,inspector});
  const click=name=>[...layout.querySelectorAll("button")].find(b=>b.textContent===name).click();
  const toggle=()=>host.querySelector("[role=switch]");
  click("手動微調");
  toggle().click();
  assert.equal(invoked+simulated,0);
  const input=layout.querySelector(".manual-properties input:not([type=checkbox])");
  input.value="主燈";
  input.dispatchEvent(new win.Event("input"));
  assert.equal(toggle().getAttribute("aria-label"),"主燈");
  click("更換圖示");
  assert.equal(layout.querySelectorAll(".manual-icons button").length,246);
  layout.querySelector('.manual-icons [aria-label$="sofa"]').click();
  click("試用");
  toggle().click();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(invoked,0);
  assert.equal(simulated,1);
  click("回到微調");
  click("儲存為新草稿");
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(sent.name,"revisions/edit");
  assert.deepEqual(sent.body.changes,[{field:key+"label",value:"主燈",protect:true},{field:key+"bundledIcon",value:"sofa",protect:true}]);
  assert.ok(!sent.body.document);
  assert.equal(layout.querySelector(".manual-toolbar"),null);
  api.dispose();
  board.dispose();
  layout.remove();
});

test("icon placement intersects optical bounds with an eight pixel cap and never rewrites stored geometry", async () => {
  const {fitIcon} = await import("../custom_components/urdash/frontend/icon-position.js");
  const {pointerOffset} = await import("../custom_components/urdash/frontend/icon-adjuster.js");
  const rect = {left:40, top:40, width:20, height:20};
  const desired = {x:8,y:-8};
  const fit = (start, end) => fitIcon(rect,{left:start,top:start,right:end,bottom:end},desired,115);
  assert.equal(fit(0,100).x,8);
  const narrow = fit(37,63);
  assert.deepEqual([narrow.x,narrow.y,narrow.percent,narrow.limited],[1,-1,115,true]);
  assert.equal(fit(40,60).percent,100);
  assert.equal(fit(45,55),null);
  assert.equal(fit(0,100).y,-8);
  assert.deepEqual(pointerOffset(desired,-6,9),{x:0,y:0});
  assert.deepEqual(pointerOffset({x:1,y:0},0,3.4),{x:1,y:3});
});

test("placement can be compared, undone per gesture, redone and reset as one edit", () => {
  const offset = key+"iconOffset", size = key+"iconScale";
  const session = new EditSession({ ...draft,editable:[offset,size] },source);
  session.set(offset,{x:3,y:-2});
  session.set(size,115);
  assert.deepEqual(session.project(true),source);
  session.move(true);
  assert.equal(session.get(size).value,100);
  assert.deepEqual(session.get(offset).value,{x:3,y:-2});
  session.move(false);
  assert.equal(session.project(false).views[1].root.children[0].iconScale,115);
  session.set(offset,{x:0,y:0},false);
  session.set(size,100,false,true);
  assert.equal(session.changes.size,0);
  session.move(true);
  assert.equal(session.get(size).protect,true);
  assert.equal(session.changes.size,2);
  assert.deepEqual(session.project(true),source);
});

test("icon grip cancels captured pointers, snaps to center, and preserves an untouched constrained axis", async () => {
  const {iconAdjuster} = await import("../custom_components/urdash/frontend/icon-adjuster.js");
  const offset = key+"iconOffset", size = key+"iconScale";
  const session = new EditSession({...draft,editable:[offset,size]},source);
  session.set(offset,{x:4,y:-8});
  const viewport = el("div"), host = el("div"), slot = el("span"), icon = el("span"), props = el("div");
  viewport.className = "viewport";
  slot.className = "composition-icon";
  icon.className = "bundled-node-icon";
  slot.append(icon);
  host.append(slot);
  viewport.append(host,props);
  document.body.append(viewport);
  slot.getBoundingClientRect = () => ({left:0,top:0,right:32,bottom:32});
  icon.getBoundingClientRect = () => ({left:7,top:7,right:25,bottom:25,width:18,height:18});
  const adjuster = iconAdjuster(props,session,key,()=>{});
  adjuster.attach(host,host);
  try {
    const grip = viewport.querySelector(".manual-grip");
    assert.equal(grip.hidden,false);
    grip.setPointerCapture = () => {};
    grip.hasPointerCapture = () => false;
    const pointer = {pointerId:3,clientX:16,clientY:16,button:0,isPrimary:true,preventDefault(){}};
    const keydown = key => grip.onkeydown({key,preventDefault(){},stopPropagation(){}});
    for (const cancel of [()=>grip.onpointercancel(pointer),()=>grip.onlostpointercapture(pointer),()=>keydown("Escape")]) {
      grip.onpointerdown(pointer);
      grip.onpointermove({...pointer,clientX:14,clientY:21});
      assert.ok(grip.hasAttribute("data-center-x") && grip.hasAttribute("data-center-y"));
      cancel();
      grip.onpointerup(pointer);
      assert.match(icon.style.transform, /translate\(4px,\s*-5px\)/);
      assert.equal(session.history.length,1);
      assert.deepEqual(session.get(offset).value,{x:4,y:-8});
    }
    keydown("ArrowLeft");
    assert.deepEqual(session.get(offset).value,{x:3,y:-8});
    grip.onpointerdown(pointer);
    for (const clientX of [20,15,12,-50]) grip.onpointermove({...pointer,clientX});
    grip.onpointerup(pointer);
    assert.deepEqual(session.get(offset).value,{x:-5,y:-8});
    assert.equal(session.history.length,3);
    session.move(true);
    assert.deepEqual(session.get(offset).value,{x:3,y:-8});
  } finally {
    adjuster.detach();
    viewport.remove();
  }
});
