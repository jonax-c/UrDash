import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {test} from "node:test";
import {Window} from "happy-dom";
import {Dashboard} from "../custom_components/urdash/frontend/dashboard.js";
import {companionLink, companionShortcut} from "../custom_components/urdash/frontend/studio.js";
import {elapsed} from "../custom_components/urdash/frontend/playback.js";

const contract = JSON.parse(readFileSync(new URL("../custom_components/urdash/frontend/contract.json", import.meta.url)));
const env = new Window();
globalThis.document = env.document;
globalThis.ResizeObserver = env.ResizeObserver;
const state = (patch={}) => ({ status:"ready",value:30, unit:"s",
  playback:{rate:0,track:"song",observed:1000,duration:135,...patch} });

test("F09 bounded elapsed time follows HA timestamp, pause and invalid timing", () => {
  assert.equal(elapsed(state({rate:1}),4500),33.5);
  assert.equal(elapsed(state({rate:1}),500),30);
  assert.equal(elapsed(state({rate:1,observed:null}),9000),30);
  assert.equal(elapsed(state(),9000),30);
  assert.equal(elapsed(state({rate:1}),999999),135);
  assert.equal(elapsed(state({duration:null})),null);
});

function mount(t, preview=false) {
  const host=document.createElement("main");
  const calls=[], messages=[];
  const board = new Dashboard(host,contract,(...args)=>calls.push(args),msg=>messages.push(msg),preview,"zh-Hant");
  t.after(()=>board.dispose());
  board.event({kind:"snapshot",revisionId:"rev",controls:{move:{enabled:true,risk:"normal"}},
    values:{pos:state()},document:{theme:{},schemaVersion:1,defaultViewId:"a",views:[{id:"a",title:"Music",root:{
      id:"col",type:"stack",children:[{id:"track",type:"slider",label:"書房",actionId:"move",bindingId:"pos",playback:true}],
    }}]}});
  const track=host.querySelector("input");
  const emit=type=>track.dispatchEvent(new env.Event(type));
  const change=value=>{track.value=String(value);emit("input");};
  const report=reading=>board.event({kind:"update",revisionId:"rev",values:{pos:reading}});
  return {host,track,board,calls,messages,emit,change,report};
}

test("F09 touch preview, release once, confirm only by report; native cancellation and disposal", async t => {
  const {track,board,calls,emit,change,report}=mount(t);
  assert.match(track.getAttribute("aria-label"),/播放進度.*書房/);
  emit("pointerdown");
  change(41);
  change(65);
  report({...state(),value:31});
  assert.equal(track.getAttribute("aria-valuetext"),"已播放 65 秒，共 135 秒");
  assert.deepEqual(calls,[]);
  emit("change");
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(calls,[["rev","move",65,"normal","song"]]);
  assert.equal(track.value,"31");
  report({...state(),value:65});
  assert.equal(track.value,"65");
  change(67);emit("pointercancel");emit("change");
  emit("pointerdown");change(71);report(state({track:"other"}));emit("change");
  emit("pointerdown");change(82);board.clear();emit("change");
  assert.equal(calls.length,1);
});

test("F09 keyboard seconds and preview isolation, revoked control, unknown duration", async t => {
  const {track,board,host,report,calls,messages}=mount(t,true);
  track.dispatchEvent(new env.KeyboardEvent("keydown",{key:"ArrowRight",cancelable:true}));
  await new Promise(resolve=>setImmediate(resolve));
  assert.match(messages.join(" "),/31/);
  assert.deepEqual(calls,[]);
  board.controls={};
  report(state());
  assert.equal(track.disabled,true);
  assert.equal(host.querySelector("progress").value,30);
  report(state({duration:null}));
  assert.equal(host.querySelector("progress").hasAttribute("value"),false);
  assert.match(host.textContent,/無法定位/);
});

test("F06 navigation has no service, entity, token or arbitrary handler",()=>{
  const link=companionShortcut("abc123");
  assert.equal(link.querySelector("a").getAttribute("href"),"homeassistant://navigate/urdash/abc123");
  assert.equal(link.querySelector("code").textContent,"/urdash/abc123");
  assert.match(link.textContent,/不變更手機設定/);
});

test("F06 direct editor link and viewer shortcut encode a project as a single route segment", () => {
  const id = "project/a?token=x#action";
  const link = companionLink(id);
  assert.equal(link.getAttribute("href"), "homeassistant://navigate/urdash/project%2Fa%3Ftoken%3Dx%23action");
  assert.equal(link.href, companionShortcut(id).querySelector("a").href);
});

test("F09 leaves space for the focus outline between timing, range and preview text", t => {
  const {host, track} = mount(t);
  const sheet = document.createElement("style");
  sheet.textContent = readFileSync(new URL("../custom_components/urdash/frontend/panel.css", import.meta.url), "utf8");
  document.head.append(sheet);
  document.body.append(host);
  t.after(() => { host.remove(); sheet.remove(); });
  const focus = [...sheet.sheet.cssRules].find(rule => rule.selectorText === ".playback-control input:focus-visible");
  const outline = parseFloat(focus.style.outlineWidth) + parseFloat(focus.style.outlineOffset);
  assert.ok(outline > 0);
  const style = env.getComputedStyle(track);
  assert.ok(parseFloat(style.minHeight) >= 44);
  for (const space of [style.marginTop, style.marginBottom]) {
    assert.ok(parseFloat(space) >= outline + 4, "Keep four pixels clear outside the focus ring");
  }
});
