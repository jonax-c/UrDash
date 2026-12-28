import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import { renderComposition } from "../custom_components/urdash/frontend/dashboard-composition.js";
import { Dashboard } from "../custom_components/urdash/frontend/dashboard.js";
import { greetingText, millisecondsToMidnight, watchCountdown } from "../custom_components/urdash/frontend/phase-two.js";

const contract = JSON.parse(await readFile(new URL(
  "../custom_components/urdash/frontend/contract.json", import.meta.url,
)));
const env = new Window();
for (const prop of ["document", "ResizeObserver"]) globalThis[prop] = env[prop];
const ready = (value, unit = "") => ({ status: "ready", value, unit });
const pause = () => new Promise((resolve) => setImmediate(resolve));

function mount(nodes, { preview = false, controls = {}, values = {}, configure = () => {}, theme = {}, composition } = {}) {
  const host = document.createElement("section"), messages = [], calls = [];
  document.body.append(host);
  const board = new Dashboard(host, contract, (...args) => {
    calls.push(args);
    return { status: "accepted" };
  }, (message) => messages.push(message), preview, "en", undefined, "UTC");
  configure(board);
  const doc = {
    schemaVersion: 1, title: "Home", theme, defaultViewId: "main",
    views: [{ id: "main", title: "Home", composition, root: { id: "mainRoot", type: "grid", columns: 1, children: nodes } }],
  };
  board.event({ kind: "snapshot", revisionId: "rev", document: doc, controls, values: structuredClone(values) });
  return {
    board, host, messages, calls, doc,
    update: (data) => board.event({ kind: "update", revisionId: "rev", values: data }),
    dispose: () => { board.dispose(); host.remove(); },
  };
}

test("F02 the same revision resolves private viewer names and replaces a revoked name", () => {
  const greeting = { id: "welcome", type: "clock", label: "Greeting", display: "greeting", viewerName: true };
  const one = mount([greeting], { preview: true, configure: (board) => board.setViewerName(" Alice ") });
  const two = mount([greeting], { configure: (board) => board.setViewerName("<img>") });
  assert.match(one.host.querySelector("time").textContent, /, Alice$/);
  assert.match(two.host.querySelector("time").textContent, /, <img>$/);
  assert.equal(two.host.querySelector("img"), null);
  assert.ok(!JSON.stringify(one.doc).includes("Alice"));
  two.board.setViewerName(null);
  assert.match(two.host.querySelector("time").textContent, /^Good (morning|afternoon|evening)$/);
  assert.equal(greetingText(new Date("2026-01-01T05:30:00Z"), "zh-Hant", "Asia/Taipei"), "午安");
  assert.deepEqual(one.calls.concat(two.calls), []);
  one.dispose();
  two.dispose();
});

test("F04 serializes rapid published steps and uses a bounded local simulation in preview", async () => {
  const speed = { id: "fan", type: "slider", label: "Fan speed", bindingId: "speed", actionId: "speedAction", stepButtons: true };
  const controls = { speedAction: { enabled: true, min: 0, max: 30, step: 10 } };
  const pending = [], requests = [];
  const live = mount([speed], {
    values: { speed: ready(10) }, controls,
    configure: (board) => {
      board.relativeStep = (...args) => {
        requests.push(args);
        return new Promise((resolve) => pending.push(resolve));
      };
    },
  });
  const plus = live.host.querySelector('button[aria-label="Fan speed increase"]');
  plus.click();
  plus.click();
  assert.deepEqual(requests, [["rev", "speedAction", "up"]]);
  pending.shift()({status: "accepted", value: 20});
  await pause();
  assert.equal(requests.length, 2);
  live.update({speed: ready(30)});
  pending.shift()({status: "accepted", value: 30});
  await pause();
  assert.equal(plus.getAttribute("aria-disabled"), "true");
  plus.click();
  assert.equal(requests.length, 2);
  live.update({speed: {status: "unavailable"}});
  assert.equal(plus.getAttribute("aria-disabled"), "true");
  live.dispose();

  const preview = mount([speed], { preview: true, controls, values: { speed: ready(10) } });
  const simulate = preview.host.querySelector('button[aria-label="Fan speed increase"]');
  simulate.click();
  simulate.click();
  simulate.click();
  assert.match(preview.host.querySelector(".reading-value").textContent, /^30 · Simulated$/);
  assert.equal(preview.messages.length, 2);
  assert.deepEqual(preview.calls, []);
  preview.dispose();
});

test("F12 off beats retained brightness, positive levels wake the light, and zero can be simulated", async () => {
  const node = { id: "lamp", type: "slider", label: "Lamp brightness", bindingId: "brightness", actionId: "dim",
    dimmerPowerId: "power", dimmerToggleId: "toggle" };
  for (const preview of [true, false]) {
    const fixture = mount([node], {
      preview, controls: { dim: {enabled: true, min: 0, max: 100, step: 1}, toggle: {enabled: true} },
      values: { power: ready(false), brightness: ready(72, "%") },
    });
    const row = fixture.host.querySelector(".dimmer-row");
    const level = row.querySelector("input"), power = row.querySelector('[role="switch"]');
    const reading = row.querySelector(".reading-value");
    assert.equal(level.value, "0");
    assert.equal(reading.textContent, "Off");
    assert.equal(row.style.getPropertyValue("--dimmer-level"), "0%");
    assert.equal(power.getAttribute("aria-checked"), "false");
    level.value = "35";
    level.oninput();
    await level.onchange();
    if (!preview) fixture.update({ power: ready(true), brightness: ready(35, "%") });
    assert.match(reading.textContent, /^35%/);
    assert.equal(power.getAttribute("aria-checked"), "true");
    level.value = "0";
    level.oninput();
    await level.onchange();
    if (!preview) fixture.update({ power: ready(false) });
    assert.match(reading.textContent, /^Off/);
    assert.deepEqual(fixture.calls, preview ? [] : [["rev", "dim", 35], ["rev", "dim", 0]]);
    fixture.update({power: ready(true), brightness: {status: "unavailable"}});
    assert.equal(reading.textContent, "Unavailable");
    assert.equal(level.disabled, true);
    assert.equal(power.disabled, false);
    fixture.update({power: {status: "unavailable"}});
    assert.equal(power.disabled, true);
    fixture.dispose();
  }
});

test("F01 local midnight follows DST and late calendar data is discarded after revocation", async () => {
  assert.equal(millisecondsToMidnight(new Date("2026-03-08T05:00:00Z"), "America/New_York"), 23 * 3600000);
  assert.equal(millisecondsToMidnight(new Date("2026-11-01T04:00:00Z"), "America/New_York"), 25 * 3600000);
  const output = document.createElement("span");
  let allowed = true, respond;
  const observer = watchCountdown(output, () => allowed, () => new Promise((resolve) => {
    respond = resolve;
  }), "UTC", () => new Date("2026-11-01T23:59:30Z"));
  let operation = observer.refresh();
  respond({ status: "ready", title: "GFT", startsAt: "2026-11-02T00:00:00Z" });
  await operation;
  assert.equal(output.textContent, "GFT · In 1 day");
  operation = observer.refresh();
  allowed = false;
  await observer.refresh();
  respond({ status: "ready", title: "Private", startsAt: "2026-11-02T00:00:00Z" });
  await operation;
  assert.equal(output.textContent, "Unavailable");
  observer.dispose();
});

test("F03 names one match and replaces the summary when the snapshot changes", () => {
  const node = { id: "windows", type: "value", label: "Open contacts", bindingId: "summary" };
  const fixture = mount([node], {values: {summary: {...ready("Hall window"), area: "Hall", matches: 3}}});
  const output = fixture.host.querySelector(".reading-value");
  assert.equal(output.textContent, "Hall window · Hall · +2 more");
  fixture.update({ summary: {...ready("Kitchen door"), matches: 1} });
  assert.equal(output.textContent, "Kitchen door");
  fixture.update({ summary: {...ready(""), matches: 0} });
  assert.equal(output.textContent, "No matches");
  fixture.update({ summary: { status: "unavailable" } });
  assert.equal(output.textContent, "Unavailable");
  assert.deepEqual(fixture.calls, []);
  fixture.dispose();
});

test("F12 the legacy 004 power button and range share one simulated value", async () => {
  const fixture = mount([
    { id: "power", type: "switch", label: "Lamp", bindingId: "on", actionId: "toggle",
      switchTile: { icon: "bulb", variant: "history", captionBindingId: "level" } },
    { id: "brightness", type: "slider", label: "Lamp brightness", bindingId: "level",
      actionId: "dim", historyLevel: true, dimmerPowerId: "on" },
  ], {
    preview: true,
    controls: { toggle: { enabled: true }, dim: { enabled: true, min: 0, max: 100, step: 1 } },
    values: { on: ready(false), level: ready(52, "%") },
  });
  const toggle = fixture.host.querySelector('[role="switch"]');
  const input = fixture.host.querySelector('input[type="range"]');
  assert.equal(input.value, "0");
  await toggle.onclick();
  assert.equal(input.value, "52");
  input.value = "35";
  input.oninput();
  await input.onchange();
  assert.equal(toggle.getAttribute("aria-checked"), "true");
  assert.match(toggle.textContent, /35% · Simulated/);
  await toggle.onclick();
  assert.equal(input.value, "0");
  assert.equal(toggle.getAttribute("aria-checked"), "false");
  fixture.update({on: ready(true), level: ready(28, "%")});
  assert.equal(input.value, "28");
  assert.doesNotMatch(toggle.textContent, /Simulated/);
  assert.deepEqual(fixture.calls, []);
  fixture.dispose();
});

test("prompt theme displays readable gradient glass, a large clock and localized live values", async (t) => {
  const baseTheme = {
    locale: "zh-Hant", colorScheme: "dark", accentColor: "#8054CC",
    presentation: {
      canvas: {type: "linear", angle: 135, stops: [{position: 0, color: "#120E26"}, {position: 100, color: "#2E2359"}]},
      secondaryColor: "#C0BAF0", cardColor: "#271D41", textColor: "#FFFFFF", mutedColor: "#DAD2FB",
      cardStyle: "glass", opacity: .68, blur: 14,
    },
  };
  const nodes = [
    { id: "clock", type: "clock", label: "時間", display: "time", largeClock: true },
    { id: "weather", type: "value", label: "目前天氣", bindingId: "weather", stateFormat: "condition", bundledIcon: "cloud" },
    { id: "hvac", type: "select", label: "冷氣模式", bindingId: "hvac", stateFormat: "hvac", actionId: "hvacMode" },
  ];
  const live = mount(nodes, {
    values: {weather: ready("partlycloudy"), hvac: ready("cool")},
    controls: {hvacMode: {enabled: true, options: ["cool", "heat"]}},
    theme: baseTheme,
  });
  t.after(live.dispose);
  assert.equal(live.host.lang, "zh-Hant");
  assert.equal(live.host.dataset.colorScheme, "dark");
  assert.equal(live.host.dataset.cardStyle, "glass");
  assert.match(live.host.style.getPropertyValue("--prompt-canvas"), /^linear-gradient/);
  assert.equal(live.host.style.getPropertyValue("--prompt-glass-blur"), "14px");
  assert.match(live.host.querySelector("time[data-large-clock]").textContent, /^時間.*:\d{2}$/);
  assert.equal(live.host.querySelector(".reading-value").textContent, "局部多雲");
  assert.equal(live.host.querySelector("svg.bundled-node-icon").dataset.icon, "cloud");
  const select = live.host.querySelector("select");
  assert.deepEqual(Array.from(select.options, (option) => [option.value, option.label || option.textContent]), [
    ["cool", "冷房"], ["heat", "暖房"],
  ]);
  select.value = "heat";
  select.dispatchEvent(new env.Event("change"));
  await pause();
  assert.deepEqual(live.calls, [["rev", "hvacMode", "heat"]]);
  live.update({weather: {status: "unavailable"}});
  assert.equal(live.host.querySelector(".reading-value").textContent, "無法取得");

  const pastel = mount(nodes, {theme: {...baseTheme, presentation: {...baseTheme.presentation,
    cardStyle: "pastel", cardPalette: ["#EFE3FD", "#DDF4F6", "#FCE9DD"], cardTextColor: "#241D35",
  }}});
  t.after(pastel.dispose);
  assert.deepEqual(
    Array.from(pastel.host.querySelectorAll("[data-generated-card]"), (card) => card.style.getPropertyValue("--prompt-card-tint")),
    ["#EFE3FD", "#DDF4F6", "#FCE9DD"],
  );
});

test("composed views mount live cards once and group keyboard switches and ranges", async (t) => {
  const theme = {locale: "zh-Hant", accentColor: "#35634D", presentation: {
    canvas: {type: "solid", color: "#EEEFEF"}, textColor: "#122219", mutedColor: "#40564B",
    secondaryColor: "#32654D", cardColor: "#FFFFFF", cardStyle: "solid",
  }};
  const nodes = [
    {id:"clock", type:"clock", display:"time", label:"現在時間", largeClock:true},
    {id:"chart", type:"chart", shape:"bars", label:"用水", bindingId:"history"},
    {id:"humidity", type:"value", label:"濕度", bindingId:"humidity", bundledIcon:"water"},
    {id:"switch", type:"switch", label:"開窗", bindingId:"opened", actionId:"open", bundledIcon:"switchToggle"},
    {id:"range", type:"slider", label:"亮度", bindingId:"level", actionId:"dim", bundledIcon:"bulb"},
  ];
  const options = {
    theme, composition:{heroId:"clock", featureId:"chart", statusIds:["humidity"]},
    values:{humidity:ready(23, "%"), opened:ready(false), level:ready(30, "%")},
    controls:{open:{enabled:true}, dim:{enabled:true, min:0, max:100, step:1}},
    configure: board => {board.fetchHistory = async () => ({status:"unavailable"});},
  };
  const preview = mount(nodes, {...options, preview:true});
  t.after(preview.dispose);
  assert.ok(preview.host.hasAttribute("data-composed-view"));
  assert.equal(preview.host.querySelector(".composition-hero h2").textContent, "Home");
  assert.ok(preview.host.querySelector(".composition-hero time[data-large-clock]"));
  assert.equal(preview.host.querySelector('[data-part="feature"] h3').textContent, "用水");
  assert.equal(preview.host.querySelectorAll("[data-card-id]").length, nodes.length);
  assert.equal(new Set(Array.from(preview.host.querySelectorAll("[data-card-id]"), x => x.dataset.cardId)).size, nodes.length);
  assert.ok(preview.host.querySelector('[data-part="status"] .composition-icon svg'));
  assert.match(preview.host.querySelector('[data-part="status"] .composition-unit').textContent, /%/u);
  assert.deepEqual(Array.from(preview.host.querySelectorAll(".composition-heading"), x => x.textContent), ["即時資訊", "裝置控制"]);
  const [toggle, range] = preview.host.querySelectorAll("input");
  assert.equal(toggle.getAttribute("role"), "switch");
  toggle.focus();
  assert.equal(document.activeElement, toggle);
  assert.ok(toggle.nextElementSibling.classList.contains("composition-switch-track"));
  toggle.click();
  await pause();
  assert.ok(toggle.checked);
  assert.match(preview.messages.at(-1), /模擬.*開啟/);
  range.value = "60";
  range.dispatchEvent(new env.Event("input"));
  range.dispatchEvent(new env.Event("change"));
  await pause();
  assert.equal(range.style.getPropertyValue("--composition-range"), "60%");
  assert.deepEqual(preview.calls, []);
  preview.update({opened:{status:"unavailable"}, humidity:{status:"unavailable"}});
  assert.ok(toggle.disabled);
  assert.equal(toggle.checked, false);
  assert.match(preview.host.querySelector('[data-part="status"]').textContent, /無法取得/);
  preview.board.resize(390);
  assert.equal(preview.host.dataset.profile, "phone");
  preview.board.resize(768);
  assert.equal(preview.host.dataset.profile, "tablet");

  const live = mount(nodes, options);
  t.after(live.dispose);
  const liveToggle = live.host.querySelector('[role="switch"]');
  liveToggle.click();
  await pause();
  assert.deepEqual(live.calls, [["rev", "open", true]]);
  assert.equal(liveToggle.checked, false);
  live.update({opened:ready(true)});
  assert.equal(liveToggle.checked, true);
});

test("dark composition regions never inherit editor white and layered heroes keep controls live", async (t) => {
  const style = document.createElement("style");
  style.textContent = await readFile(new URL(
    "../custom_components/urdash/frontend/panel.css", import.meta.url,
  ), "utf8");
  document.head.append(style);
  t.after(() => style.remove());
  const nodes = [
    {id:"clock", type:"clock", display:"time", label:"現在時間", largeClock:true},
    {id:"outside", type:"value", label:"室外溫度", bindingId:"outside", bundledIcon:"temperature"},
    {id:"humidity", type:"value", label:"濕度", bindingId:"humidity"},
    {id:"power", type:"switch", label:"燈光", bindingId:"power", actionId:"lightPower", bundledIcon:"bulb"},
  ];
  for (const finish of [undefined, "layered"]) {
    const live = mount(nodes, {
      theme:{locale:"zh-Hant", colorScheme:"dark", accentColor:"#6B4DD0", presentation:{
        canvas:{type:"solid", color:"#120E26"}, cardColor:"#2A2340", textColor:"#FFFFFF",
        mutedColor:"#DAD2FB", secondaryColor:"#C0BAF0", cardStyle:"glass", finish,
      }},
      composition:{layout:"console", heroId:"clock", statusIds:["outside"]},
      values:{outside:ready(22, "°C"), humidity:ready(68, "%"), power:ready(false)},
      controls:{lightPower:{enabled:true}},
    });
    live.host.className = "stage";
    t.after(live.dispose);
    const sections = live.host.querySelectorAll(".composition-section");
    assert.equal(sections.length,2);
    for (const region of sections) assert.equal(env.getComputedStyle(region).backgroundColor, "transparent");
    assert.equal(live.host.hasAttribute("data-layered-surfaces"), Boolean(finish));
    assert.equal(live.host.querySelectorAll("[data-card-id]").length, nodes.length);
    assert.ok(live.host.querySelector(".dashboard-masthead time"));
    if (finish) {
      const art = live.host.querySelector(".dashboard-masthead svg.dashboard-scene-art");
      assert.equal(art?.dataset.icon, "sofa");
      assert.equal(art.getAttribute("aria-hidden"), "true");
      assert.equal(art.getAttribute("focusable"), "false");
      assert.equal(live.host.querySelectorAll(".composition-statuses").length, 1);
      assert.equal(live.host.querySelector(".dashboard-masthead .composition-unit").textContent.trim(), "°C");
      assert.match(env.getComputedStyle(live.host.querySelector('[data-generated-card="switch"]')).background, /gradient/);
      live.board.resize(390);
      assert.equal(live.host.dataset.profile, "phone");
    }
    const toggle = live.host.querySelector('input[role="switch"]');
    toggle.click();
    await pause();
    assert.deepEqual(live.calls, [["rev", "lightPower", true]]);
    live.update({power: ready(true)});
    assert.equal(toggle.checked, true);
  }
});

test("refined dashboards distinguish active, caution, critical and unavailable readings", async (t) => {
  const stylesheet = document.createElement("style");
  stylesheet.textContent = await readFile(new URL(
    "../custom_components/urdash/frontend/panel.css", import.meta.url,
  ), "utf8");
  document.head.append(stylesheet);
  t.after(() => stylesheet.remove());
  const nodes = [
    {id:"power", type:"value", bindingId:"power", label:"燈光"},
    {id:"door", type:"value", bindingId:"door", label:"門", stateFormat:"door"},
    {id:"leak", type:"value", bindingId:"leak", label:"漏水", stateFormat:"moisture"},
  ];
  const view = mount(nodes, {
    theme:{locale:"zh-Hant", presentation:{finish:"layered",cardStyle:"solid",
      canvas:{type:"solid",color:"#F0F4F7"}, textColor:"#172034", mutedColor:"#48556B",
      cardColor:"#FFFFFF", secondaryColor:"#38736C"}},
    values:{power:ready(true), door:ready(true), leak:ready(true)},
    composition:{statusIds:[]},
  });
  view.host.className = "stage";
  t.after(view.dispose);
  assert.equal(view.host.style.getPropertyValue("--accent"), "#195e64");
  assert.equal(env.getComputedStyle(view.host).getPropertyValue("--space-1"), "8px");
  assert.equal(env.getComputedStyle(view.host.querySelector(".reading-value")).fontVariantNumeric, "tabular-nums lining-nums");
  assert.equal(view.host.querySelector('[data-card-id="power"] [data-reading-active]').hasAttribute("data-alert-level"),false);
  assert.equal(view.host.querySelector('[data-alert-level="caution"]').textContent,"門已開啟");
  assert.equal(view.host.querySelector('[data-alert-level="critical"]').textContent,"漏水偵測到漏水");
  view.update({door:ready(false),leak:{status:"unavailable"}});
  assert.equal(view.host.querySelector("[data-alert-level]"),null);
  assert.equal(view.host.querySelector("[data-reading-unavailable] .reading-value").textContent,"無法取得");

  const reduction = Array.from(stylesheet.sheet.cssRules).find(rule =>
    rule.conditionText === "(prefers-reduced-motion: reduce)" && rule.cssText.includes("--control-press-offset"));
  assert.ok(reduction);
  assert.match(reduction.cssText, /--control-press-offset:\s*0px/);
  assert.match(reduction.cssText, /transition:\s*none/);
});

test("on and off switches keep padding, a wrapping text group, and their own touch target", async (t) => {
  const styles = document.createElement("style");
  styles.textContent = await readFile(new URL(
    "../custom_components/urdash/frontend/panel.css", import.meta.url,
  ), "utf8");
  document.head.append(styles);
  t.after(() => styles.remove());
  const nodes = [
    {id:"light",type:"switch",label:"客廳角落閱讀燈",bindingId:"light",actionId:"light",bundledIcon:"bulb"},
    {id:"brightness",type:"slider",label:"亮度",bindingId:"brightness",actionId:"brightness"},
    {id:"single",type:"switch",label:"庭院燈",bindingId:"single",actionId:"single",bundledIcon:"bulb"},
    {id:"mode",type:"select",label:"冷氣模式",bindingId:"mode",actionId:"mode",stateFormat:"hvac"},
  ];
  const fixture = mount(nodes, {
    theme:{locale:"zh-Hant",colorScheme:"dark",presentation:{finish:"layered",cardStyle:"glass",
      canvas:{type:"solid",color:"#21172F"},textColor:"#F5F7FF",mutedColor:"#CAD3E6",
      cardColor:"#373047",secondaryColor:"#AAB0F2"}},
    composition:{layout:"console",statusIds:[],controlGroups:[["light","brightness"]]},
    values:{light:ready(false),brightness:ready(28,"%"),single:ready(false),mode:ready("cool")},
    controls:{light:{enabled:true},brightness:{enabled:true,min:0,max:100,step:1},
      single:{enabled:true},mode:{enabled:true,options:["cool","heat"]}},
  });
  fixture.host.classList.add("stage");
  t.after(fixture.dispose);
  const deck = fixture.host.querySelector('[data-section="controls"]');
  const compound = deck.querySelector(".composition-device-card");
  const nested = compound.querySelector('[data-generated-card="switch"]');
  const single = deck.querySelector('[data-card-id="single"] [data-generated-card="switch"]');
  for (const width of [1280, 390]) {
    fixture.board.resize(width);
    fixture.host.style.width = width + "px";
    assert.equal(fixture.host.dataset.profile, width===390 ? "phone" : "desktop");
    for (const active of [false, true]) {
      fixture.update({light:ready(active),single:ready(active)});
      for (const card of [nested,single]) {
        const info = card.querySelector(":scope > .composition-switch-info");
        const toggle = card.querySelector(":scope > .composition-switch");
        const input = toggle.querySelector('input[role="switch"]');
        const css = env.getComputedStyle(card);
        assert.equal(card.hasAttribute("data-reading-active"),active);
        assert.equal(input.checked,active);
        assert.equal(info.querySelector(".reading-value").textContent,active?"開啟":"關閉");
        assert.ok(info.querySelector(":scope > .composition-icon svg"));
        assert.ok(info.querySelector(":scope > .composition-switch-copy > strong").textContent);
        assert.equal(css.display,"flex");
        assert.equal(css.flexWrap,"wrap");
        assert.equal(css.columnGap,"12px");
        assert.equal(css.rowGap,"8px");
        assert.equal(env.getComputedStyle(info).gap,"8px");
        assert.equal(env.getComputedStyle(toggle).width,"52px");
        assert.equal(env.getComputedStyle(toggle).height,"44px");
        if (card === nested) {
          assert.equal(css.boxShadow,"none");
          assert.equal(css.paddingLeft,"0px");
          assert.equal(env.getComputedStyle(compound).paddingLeft,"16px");
        } else {
          assert.equal(css.paddingLeft,"12px");
          assert.equal(css.paddingRight,"12px");
        }
      }
      const slider = compound.querySelector('input[type="range"]');
      assert.equal(env.getComputedStyle(slider).minHeight,"44px");
      assert.equal(slider.value,"28");
      const select = deck.querySelector("select");
      assert.equal(env.getComputedStyle(select).minHeight,"44px");
      assert.equal(select.value,"cool");
    }
  }
  const hit = nested.querySelector('input[role="switch"]');
  hit.focus();
  assert.equal(document.activeElement,hit);
  hit.click();
  await pause();
  assert.deepEqual(fixture.calls,[["rev","light",false]]);
});

test("compound player preserves live progress, separate actions and preview simulation", async (t) => {
  const theme = {locale:"zh-Hant", presentation:{finish:"layered",cardStyle:"solid",
    canvas:{type:"solid",color:"#F0F4F7"}, textColor:"#172034", mutedColor:"#48556B",
    cardColor:"#FFFFFF", secondaryColor:"#38736C"}};
  const nodes = [
    {id:"title", type:"value", bindingId:"title", label:"曲目"},
    {id:"elapsed", type:"value", bindingId:"elapsed", label:"播放進度"},
    {id:"duration", type:"value", bindingId:"duration", label:"總長"},
    {id:"play", type:"button", actionId:"play", label:"播放"},
    {id:"pause", type:"button", actionId:"pause", label:"暫停"},
    {id:"volume", type:"slider", bindingId:"level", actionId:"volume", label:"音量"},
  ];
  const composition = {layout:"console", statusIds:[],mediaGroups:[{
    media_title:"title",media_position:"elapsed",media_duration:"duration",
    play_media:"play",pause_media:"pause",set_volume:"volume",
  }]};
  for (const preview of [false, true]) {
    const fixture = mount(nodes, {preview,theme,composition,
      values:{title:ready("Evening waves"),elapsed:ready(61,"s"),duration:ready(180,"s"),level:ready(55,"%")},
      controls:{play:{enabled:true},pause:{enabled:true},volume:{enabled:true,min:0,max:100,step:1}},
    });
    t.after(fixture.dispose);
    const player = fixture.host.querySelector('[data-generated-card="media"]');
    assert.equal(fixture.host.querySelectorAll('[data-generated-card="media"]').length,1);
    assert.match(player.textContent,/Evening waves/);
    assert.equal(player.querySelector("progress").value,61);
    assert.equal(player.querySelector(".media-time").textContent,"1:01 / 3:00");
    const buttons = Array.from(player.querySelectorAll(".media-transport button"));
    assert.deepEqual(buttons.map(b => b.textContent),["播放","暫停"]);
    assert.equal(player.querySelector('input[type="range"]').value,"55");
    buttons[0].click();
    await pause();
    buttons[1].click();
    await pause();
    assert.deepEqual(fixture.calls,preview ? [] : [["rev","play",null],["rev","pause",null]]);
    if (preview) assert.match(fixture.messages.at(-1), /模擬/);
    fixture.update({elapsed:ready(75,"s")});
    assert.equal(player.querySelector("progress").value,75);
    fixture.update({duration:{status:"unavailable"}});
    assert.ok(player.querySelector(".media-progress").hidden);
    assert.equal(player.querySelector("progress").getAttribute("aria-valuetext"),null);
  }
});

test("energy comparisons stay as metrics next to the chart and artwork has a dedicated slot", () => {
  const nodes = ["graph","total","solar","grid","battery","price"].map(id =>
    ({id,type:id==="graph"?"chart":"value"}));
  const view = {id:"energy",title:"能源",root:{children:nodes},
    composition:{layout:"trends",heroId:"total",featureId:"graph",statusIds:["solar","battery","price"]}};
  const {hero,body} = renderComposition(view, () => document.createElement("div"),
    label=>label, {layered:true,icons:contract.bundledIcons});
  const chart = body.querySelector('[data-band="trends-lead"]');
  assert.ok(chart.querySelector('.dashboard-feature[data-card-id="graph"]'));
  assert.deepEqual(Array.from(chart.querySelectorAll('[data-section="metrics"] [data-card-id]'),item=>item.dataset.cardId),
    ["total","solar","grid","battery","price"]);
  assert.equal(body.querySelectorAll('[data-part="status"]').length,0);
  const frame = hero.querySelector(".dashboard-scene-frame");
  assert.equal(frame.getAttribute("aria-hidden"),"true");
  assert.ok(frame.querySelector('svg[data-icon="bolt"]'));
  assert.notEqual(frame,hero.querySelector("h2"));
});

test("a control-heavy console packs controls across the width and keeps reading order", () => {
  const nodes = [
    {id:"time", type:"clock"},
    {id:"music", type:"value"},
    ...["power", "brightness", "temperature", "volume"].map(id => ({id,type:"slider"})),
  ];
  const view = {id:"main", title:"Living", root:{children:nodes},
    composition:{layout:"console", heroId:"time", statusIds:[]}};
  const {body} = renderComposition(view, () => document.createElement("div"), label => label, {layered:true});
  const deck = body.querySelector('[data-band="console-deck"]');
  assert.equal(deck.dataset.flow, "stacked");
  assert.deepEqual(Array.from(deck.querySelectorAll("[data-card-id]"), el => el.dataset.cardId),
    ["power", "brightness", "temperature", "volume", "music"]);
});

test("named dashboard compositions keep distinct region order and authorized open contacts", () => {
  const cards = [
    {id:"clock", type:"clock"},
    {id:"water", type:"chart"},
    {id:"alarm", type:"switch"},
    {id:"temperature", type:"value"},
    {id:"humidity", type:"value"},
    {id:"camera", type:"details"},
    {id:"door",type:"value",bindingId:"door"},
    {id:"window",type:"value",bindingId:"window"},
  ];
  const values={door:ready(true),window:ready(false)};
  const listeners=new Map();
  const variants = ["console","counter","trends","rest","waterline","watch","mosaic","desk","garden","rooms"];
  const signatures=new Set();
  for(const layout of variants) {
    const view={id:"main",title:"Home",root:{children:cards},composition:{
      layout,heroId:"clock",featureId:"water",statusIds:["humidity"],
      ...(layout==="watch" ? {openingIds:["door","window"]} : {}),
    }};
    const {hero,body}=renderComposition(view, () => document.createElement("span"), (text) => text, {
      read:(id)=>values[id],
      bind:(id,update)=>listeners.set(id,update),
    });
    const host=document.createElement("div");
    host.append(hero,body);
    assert.deepEqual(
      Array.from(host.querySelectorAll("[data-card-id]"),(card)=>card.dataset.cardId).sort(),
      cards.map(({id})=>id).sort(),
    );
    signatures.add(Array.from(body.children,(band)=>[...band.children].map((region)=>region.dataset.section||region.dataset.part).join(",")).join("|"));
    if(layout==="watch") {
      const door=host.querySelector('[data-card-id="door"]');
      const window=host.querySelector('[data-card-id="window"]');
      assert.ok(!door.hidden);
      assert.ok(window.hidden);
      values.door={status:"unavailable"};
      listeners.get("door")();
      assert.ok(door.hidden);
      assert.match(host.querySelector(".composition-opening-status").textContent,/unavailable/);
      values.door=ready(false);
      listeners.get("door")();
      assert.match(host.querySelector(".composition-opening-status").textContent,/closed/);
    }
  }
  assert.equal(signatures.size,10);
});

test("Reference bands apply independent column limits, semantic icon tones, and measured bar colors", async (t) => {
  const styles = document.createElement("style");
  styles.textContent = await readFile(new URL("../custom_components/urdash/frontend/panel.css", import.meta.url), "utf8");
  document.head.append(styles);
  t.after(() => styles.remove());
  const barColors = ["#5E9A66", "#C69339", "#C5775A"];
  const reference = {
    arrangement:"bands", cardShape:"capsule", typography:"restrained", icons:"disc",
    corners:"rounded", controlTone:"accent", iconColoring:"roles",
    controlColumns:3, statusColumns:5, roomColumns:6,
    glowColors:["#243754", "#392E4C"], iconColors:["#6DAAC5", "#CA6D58"], barColors,
  };
  const start = Date.UTC(2026, 0, 1);
  const points = [2, 7, null, 3, 4, 6, 9].map((value, index) => ({
    time:new Date(start + index * 3600000).toISOString(),
    end:new Date(start + (index + 1) * 3600000).toISOString(),
    value,
  }));
  const fixture = mount([
    {id:"power", type:"chart", label:"今日用電", bindingId:"history", shape:"bars", axisLabels:true},
    {id:"lights", type:"switch", label:"客廳燈光", bindingId:"lights", actionId:"lights", bundledIcon:"bulb"},
    {id:"outside", type:"value", label:"天氣", bindingId:"condition", bundledIcon:"cloud"},
    {id:"inside", type:"value", label:"客廳溫度", bindingId:"temp", bundledIcon:"thermometer"},
  ], {
    theme:{accentColor:"#C69339", locale:"zh-Hant", colorScheme:"dark", presentation:{
      finish:"layered", cardStyle:"glass", cardColor:"#282422", textColor:"#F5F7FF",
      mutedColor:"#CCD2E6", secondaryColor:"#8596B0", canvas:{type:"solid", color:"#151925"}, reference,
    }},
    composition:{layout:"console", featureId:"power", statusIds:["outside"], roomIds:["inside"]},
    configure:board => { board.fetchHistory = async () => ({status:"ready", points, unit:"kWh"}); },
    values:{lights:ready(false), condition:ready("晴"), temp:ready(22,"°C")},
    controls:{lights:{enabled:true}},
  });
  fixture.host.classList.add("stage");
  t.after(fixture.dispose);
  await pause();
  const {host,board} = fixture;
  assert.equal(host.querySelector(".dashboard-scene-frame"), null);
  assert.equal(host.querySelector(".reference-lead .chart-svg").getAttribute("viewBox").split(" ").at(-1), "105");
  assert.deepEqual(new Set([...host.querySelectorAll(".chart-bar")].map(bar => bar.style.fill)), new Set(barColors));
  assert.equal(host.querySelectorAll(".chart-bar").length, 6);
  assert.ok(host.querySelector(".chart-axis"));
  assert.equal(host.style.getPropertyValue("--reference-glow-one"), "#243754");
  assert.equal(host.style.getPropertyValue("--reference-icon-cool-color"), "#6DAAC5");
  assert.equal(host.querySelectorAll('[data-section="rooms"] [data-card-id="inside"]').length, 1);
  assert.equal(host.querySelector('[data-section="status"] svg').dataset.icon, "cloud");
  for (const [width, columns] of [[1280,[3,5,6]], [768,[3,3,3]], [390,[1,2,2]]]) {
    board.resize(width);
    assert.deepEqual(["controls","status","rooms"].map(role =>
      Number(host.style.getPropertyValue("--reference-" + role))), columns);
    for (const on of [false, true]) {
      fixture.update({lights:ready(on)});
      const toggle = host.querySelector('.composition-switch input[role="switch"]');
      const css = env.getComputedStyle(toggle.parentElement);
      assert.equal(toggle.checked,on);
      assert.equal(css.height,"44px");
      assert.equal(css.width,"52px");
    }
  }
  assert.equal(env.getComputedStyle(host).getPropertyValue("--status-positive"), "#C69339");
});

test("Live reference lead uses approved weather and chips, compact bars and whole-tile switches", async (t) => {
  const styles = document.createElement("style");
  styles.textContent = await readFile(new URL("../custom_components/urdash/frontend/panel.css", import.meta.url), "utf8");
  document.head.append(styles);
  t.after(() => styles.remove());
  const barColors = ["#629856", "#D3A246", "#BC6054"];
  const start = Date.UTC(2026, 0, 1);
  const points = [1,5,3,null].map((value, index) => ({
    time:new Date(start + index * 3600000).toISOString(),
    end:new Date(start + (index + 1) * 3600000).toISOString(),
    value,
  }));
  const favorites = Array.from({length:7}, (_, i) => ({
    id:"switch"+i, type:"switch", label:"模擬控制 "+i, bundledIcon:"bulb",
    bindingId:"switch"+i, actionId:"switch"+i,
  }));
  const fixture = mount([
    {id:"greeting",type:"clock",display:"greeting",label:"問候",viewerName:true},
    {id:"energy",type:"chart",bindingId:"energyHistory",label:"用電",shape:"bars",axisLabels:true,
      gridlines:{horizontal:{ticks:4}}},
    {id:"condition",type:"value",bindingId:"condition",label:"天氣",bundledIcon:"cloud"},
    {id:"outside",type:"value",bindingId:"outside",label:"室外",bundledIcon:"thermometer"},
    {id:"lock",type:"value",bindingId:"lock",label:"前門",stateFormat:"door",bundledIcon:"door"},
    ...favorites,
  ], {
    preview:true,
    theme:{accentColor:"#C69339", locale:"zh-Hant", colorScheme:"dark", presentation:{
      finish:"layered", cardStyle:"glass", cardColor:"#282422", textColor:"#F5F7FF",
      mutedColor:"#CCD2E6", secondaryColor:"#8596B0", canvas:{type:"solid", color:"#151925"},
      reference:{arrangement:"bands",cardShape:"capsule",leadContent:"live",barAxes:"time",
        favorites:"tiles",iconColoring:"roles",iconIntensity:"vivid",barColors,controlColumns:3},
    }},
    composition:{layout:"console", heroId:"greeting", featureId:"energy", statusIds:["lock"],
      leadWeatherIds:["condition","outside"]},
    configure:board => {
      board.fetchHistory = async () => ({status:"ready", points, unit:"kWh"});
      board.setViewerName("小林");
    },
    values:{condition:ready("partlycloudy"),outside:ready(21.5,"°C"),lock:ready(false),
      ...Object.fromEntries(favorites.map(node => [node.id,ready(false)]))},
    controls:Object.fromEntries(favorites.map(node => [node.id,{enabled:true}])),
  });
  t.after(fixture.dispose);
  const {host,board} = fixture;
  host.classList.add("stage");
  await pause();
  assert.match(host.querySelector(".reference-lead time").textContent,/小林/);
  assert.match(host.querySelector(".reference-lead-weather").textContent,/局部多雲.*21.5 °C/);
  assert.match(host.querySelector(".reference-lead-chip").textContent,/前門.*已關閉/);
  fixture.update({condition:{status:"unavailable"},outside:{status:"unavailable"},lock:ready(true)});
  assert.ok(host.querySelector(".reference-lead-weather").hidden);
  assert.match(host.querySelector(".reference-lead-chip").textContent,/已開啟/);
  const plot = host.querySelector(".reference-plot-time");
  assert.equal(plot.querySelector("svg").getAttribute("viewBox").split(" ").at(-1),"76");
  assert.equal(plot.querySelector(".chart-axis, .chart-gridline"),null);
  assert.deepEqual([...plot.querySelectorAll(".chart-axis-label")],[...plot.querySelectorAll(".chart-time-label")]);
  assert.ok(plot.querySelector(".chart-time-label"));
  assert.equal(plot.querySelectorAll("tbody tr").length,4);
  assert.deepEqual(new Set([...plot.querySelectorAll(".chart-bar")].map(bar => bar.style.fill)),new Set(barColors));
  assert.equal(host.dataset.referenceIconIntensity,"vivid");
  assert.match(styles.textContent,/--reference-icon-tone\) 62%/);
  for (const width of [1280,390]) {
    board.resize(width);
    assert.equal(host.style.getPropertyValue("--reference-controls"),width===1280?"3":"1");
    const controls = host.querySelectorAll('[data-section="controls"] input[role="switch"]');
    assert.equal(controls.length,7);
    const toggle = controls[0];
    const tile = toggle.closest(".tile");
    assert.equal(env.getComputedStyle(tile).minHeight,"50px");
    assert.equal(env.getComputedStyle(toggle.parentElement).position,"absolute");
    toggle.focus();
    assert.equal(document.activeElement,toggle);
    toggle.click();
    assert.equal(toggle.checked,width===1280);
  }
  assert.deepEqual(fixture.calls,[]);
});

test("a dimmer power button stays at the confirmed endpoint until the light responds", async () => {
  const node = { id:"lamp", type:"slider", label:"Lamp brightness", bindingId:"brightness",
    actionId:"dim", dimmerPowerId:"power", dimmerToggleId:"toggle", stateEffect:"brightness" };
  const fixture = mount([node], {
    theme:{stateMotion:true},
    controls:{dim:{enabled:true,min:0,max:100,step:1}, toggle:{enabled:true}},
    values:{power:ready(false),brightness:ready(72,"%")},
  });
  try {
    const power = fixture.host.querySelector('[role="switch"]');
    const request = power.onclick();
    assert.equal(power.getAttribute("aria-busy"), "true");
    assert.equal(power.dataset.switchState, "off");
    await request;
    assert.equal(power.dataset.switchState, "off");
    fixture.update({power:ready(true)});
    assert.equal(power.dataset.switchState, "on");
    assert.equal(power.getAttribute("aria-busy"), "false");
    assert.ok(power.hasAttribute("data-switch-easing"));
    fixture.update({power:{status:"unavailable"}});
    assert.equal(power.disabled, true);
    assert.ok(!power.hasAttribute("data-switch-state"));
  } finally {
    fixture.dispose();
  }
});
