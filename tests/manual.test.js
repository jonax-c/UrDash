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

test("title and illustration are independent transactions, including explicit show after a saved hide",()=>{
  const art={banner:[{opacity:80}],ornament:[]};
  const doc={views:[{id:"main",title:"Home",hideTitle:true,root:{id:"cards",children:[]}}]};
  const prefix="view.main.";
  const edit=new EditSession({editable:["hideTitle","headerArt","hideIllustration","title"].map(a=>prefix+a)},doc);
  edit.set(prefix+"title","客廳");
  edit.set(prefix+"headerArt",art);
  edit.set(prefix+"hideIllustration",true);
  edit.set(prefix+"hideTitle",false);
  assert.equal(edit.project(false).views[0].hideTitle,false);
  assert.deepEqual(edit.project(true),doc);
  edit.move(true);
  assert.equal(edit.project(false).views[0].hideTitle,true);
  edit.move(false);
  assert.deepEqual(edit.project(false).views[0],{...doc.views[0],title:"客廳",hideTitle:false,hideIllustration:true,headerArt:art});
});

test("a failed redraw retains pending edits and only a separate save sends the replacement",async()=>{
  const layout=el("div"),tools=el("div"),inspector=el("aside"),bar=el("div"),host=el("div");
  const mode=el("span");
  mode.className="studio-preview-mode";
  bar.append(mode);
  layout.append(tools,bar,host,inspector);
  document.body.append(layout);
  const original={views:[{id:"home",title:"Home",root:{id:"cards",children:[]}}]};
  const replacement={banner:[{opacity:55}],ornament:[]};
  const board={revision:"r",host,contract,view:"home",doc:original,draw(){
    const view=this.doc.views[0];
    host.replaceChildren();
    if (!view.hideTitle) {
      const label=el("h2",view.title);
      label.className="composition-title";
      host.append(label);
    }
    if (!view.hideIllustration) {
      const art=el("div",view.headerArt?"new":"original");
      art.dataset.illustration="banner";
      host.append(art);
    }
  }};
  let tries=0, saved;
  const panel={dashboard:board,button:(label,fn)=>{const b=el("button",label);b.onclick=fn;return b;},
    edit:async()=>{},status:()=>{},ws:async(name,body)=>{
      if(name==="revisions/edit"){saved=body;return;}
      assert.equal(name,"revisions/illustrate");
      assert.deepEqual(body,{projectId:"pid",baseRevisionId:"r",expectedVersion:5,viewId:"home"});
      if(!tries++) throw new Error("unavailable");
      return {art:replacement};
    }};
  const editable=["title","hideTitle","headerArt","hideIllustration"].map(k=>"view.home."+k);
  const api=mountManual(panel,{id:"pid",version:5},{id:"r",editable},{layout,tools,bar,inspector});
  const click=name=>[...layout.querySelectorAll("button")].find(b=>b.textContent===name).click();
  const frame=()=>new Promise(resolve=>setImmediate(resolve));
  const art=()=>host.querySelector("[data-illustration]");
  try {
    click("手動微調");
    host.querySelector("h2").click();
    const input=layout.querySelector(".manual-properties input:not([type=checkbox])");
    input.value="客廳";
    input.dispatchEvent(new win.Event("input"));
    art().click();
    click("重新生成插畫");
    assert.match(layout.querySelector(".mast-progress").textContent,/正在/);
    await frame();
    assert.match(layout.querySelector(".mast-progress").textContent,/已保留/);
    assert.equal(art().textContent,"original");
    assert.equal(host.querySelector("h2").textContent,"客廳");
    click("重新生成插畫");
    await frame();
    assert.equal(art().textContent,"new");
    click("復原");
    assert.equal(art().textContent,"original");
    click("重做");
    click("隱藏插畫");
    host.querySelector("h2").click();
    click("隱藏標題");
    assert.equal(host.childElementCount,0);
    click("比較原稿");
    assert.equal(host.textContent,"Homeoriginal");
    click("返回修改");
    click("顯示插畫");
    assert.equal(host.textContent,"new");
    click("顯示標題");
    assert.equal(host.textContent,"客廳new");
    assert.equal(saved,undefined);
    click("儲存為新草稿");
    await frame();
    assert.deepEqual(saved.changes,[{field:editable[0],value:"客廳",protect:true},
      {field:editable[2],value:replacement,protect:true}]);
  } finally {api.dispose(); layout.remove();}
});
