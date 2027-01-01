import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import { studioProgress } from "../custom_components/urdash/frontend/studio.js";
const assets = new URL("../custom_components/urdash/frontend/", import.meta.url);
const window = new Window({
  url: "https://fixture.invalid/urdash",
  settings: { disableCSSFileLoading: true, disableJavaScriptFileLoading: true },
});
for (const key of ["document", "location", "HTMLElement", "CustomEvent", "customElements", "ResizeObserver"])
  globalThis[key] = window[key];
const oldFetch = globalThis.fetch;
globalThis.fetch = async (uri) => ({ json: async () => JSON.parse(await readFile(uri)) });
try {
  await import("../custom_components/urdash/frontend/panel.js");
} finally {
  globalThis.fetch = oldFetch;
}
const tick = () => new Promise((r) => setImmediate(r));
async function workspace(t, { projects = [], catalog = {}, admin = false, api, motion = () => ({ enabled: true }) } = {}) {
  const panel = document.createElement("urdash-panel");
  panel.hass = {
    user: { is_admin: admin },
    callApi: api,
    callWS: async ({ type, enabled }) => {
      switch (type) {
        case "urdash/projects/list":
          return projects;
        case "urdash/capabilities/list":
          return catalog;
        case "urdash/generation/provider":
          return { name: admin ? "openai" : "deterministic" };
        case "urdash/settings/animations":
          assert.ok(admin);
          return motion(enabled);
        case "config_entries/get":
          assert.ok(admin);
          return [{ entry_id: "entry" }];
        default:
          assert.fail(type);
      }
    },
  };
  document.body.append(panel);
  t.after(() => panel.remove());
  await tick();
  return panel.shadowRoot;
}
test("local examples preserve the composition through empty library and restricted settings", async (t) => {
  const root = await workspace(t);
  const tab = (name) => root.querySelector('[data-space="' + name + '"]').click();
  assert.equal(root.querySelector(".service-hint").hidden, false);
  assert.ok(root.querySelector(".create-submit").disabled);
  assert.match(root.querySelector(".approval-hint").textContent, /權限/);
  const examples = root.querySelectorAll(".studio-example");
  assert.equal(examples.length, 3);
  const brief = root.querySelector("textarea");
  const sketches = new Set();
  for (const option of examples) {
    option.click();
    assert.equal(root.activeElement, brief);
    sketches.add(root.querySelector(".sample-scene img").src);
  }
  assert.equal(sketches.size, 3);
  brief.value = "考慮早晨的採光";
  tab("projects");
  assert.match(root.querySelector(".library-empty").textContent, /開始創作/);
  tab("settings");
  assert.equal(root.querySelector(".settings-form input"), null);
  assert.equal(root.querySelector(".animation-setting"), null);
  tab("create");
  assert.equal(root.querySelector('[aria-current="page"]').dataset.space, "create");
  assert.equal(brief.value, "考慮早晨的採光");
});
test("global animation switch saves separately, handles a failed save and reloads persisted state", async (t) => {
  let stored = true;
  const calls = [];
  const root = await workspace(t, {
    admin: true,
    api: async () => { throw Error("provider flow unavailable"); },
    motion: (enabled) => {
      calls.push(enabled);
      if (enabled === true) throw Error("disconnected");
      if (enabled !== undefined) stored = enabled;
      return { enabled: stored };
    },
  });
  const enter = async () => {
    root.querySelector('[data-space="settings"]').click();
    await tick();
    return root.querySelector('.animation-setting [role="switch"]');
  };
  const toggle = await enter();
  assert.equal(toggle.getAttribute("aria-label"), "動畫");
  assert.equal(toggle.getAttribute("aria-checked"), "true");
  await toggle.onclick();
  assert.equal(toggle.getAttribute("aria-checked"), "false");
  assert.equal(toggle.textContent, "停用");
  assert.match(root.querySelector(".animation-status").textContent, /已儲存/);
  root.querySelector('[data-space="create"]').click();
  assert.equal((await enter()).getAttribute("aria-checked"), "false");
  await toggle.onclick();
  assert.match(root.querySelector(".animation-status").textContent, /無法確認/);
  assert.equal(toggle.getAttribute("aria-checked"), "false");
  assert.deepEqual(calls, [undefined, false, undefined, true]);
});
test("sorting surfaces shared publications with newer drafts without losing filters", async (t) => {
  const root = await workspace(t, {
    projects: [
      { id: "p", owner: true, title: "客廳", draft: "b", published: "a", viewers: ["u"] },
      { id: "t", owner: true, title: "書房", draft: "r" },
    ],
  });
  const order = root.querySelector('[aria-label="專案排序"]');
  assert.equal(root.querySelector(".studio-project-name").textContent, "書房");
  order.value = "shared";
  order.onchange();
  assert.equal(root.querySelector(".studio-project-name").textContent, "客廳");
  assert.match(root.querySelector(".project-labels").textContent, /已發布草稿已分享/);
});
test("settings tests credentials through the HA options flow with no implicit save", async (t) => {
  const steps = [];
  const root = await workspace(t, {
    admin: true,
    api: async (method, path, body) => {
      assert.equal(method, "POST");
      steps.push(body.next_step_id ?? (body.handler ? "init" : "stage"));
      if (body.handler)
        return {
          flow_id: "f",
          data_schema: [
            { name: "base_url", description: { suggested_value: "https://model.invalid/v1" } },
            { name: "model", default: "m" },
          ],
        };
      if (body.next_step_id === "test_connection")
        return { type: "menu", description_placeholders: { result: "Connection successful." } };
      if (body.next_step_id === "save") return { type: "create_entry" };
      return { type: "menu" };
    },
  });
  root.querySelector('[data-space="settings"]').click();
  await tick();
  const card = root.querySelector(".settings-form");
  const [endpoint, model, key] = card.querySelectorAll("input");
  assert.equal(endpoint.value, "https://model.invalid/v1");
  assert.equal(model.value, "m");
  assert.equal(key.type, "password");
  assert.equal(key.value, "");
  const [probe, save] = card.querySelectorAll("button");
  await probe.onclick();
  assert.deepEqual(steps, ["init", "stage", "test_connection"]);
  assert.match(card.textContent, /連線成功/);
  await save.onclick();
  assert.deepEqual(steps.slice(3), ["edit", "stage", "save", "init"]);
});
test("progress history follows actual phase reports, including repair and duplicate polls", () => {
  const { panel, update } = studioProgress("開始", "");
  for (const phase of ["plan", "illustrate", "illustrate", "repair", "compile"]) update(phase);
  assert.deepEqual(
    [...panel.querySelectorAll("li")].map((li) => li.textContent),
    ["美術規劃", "插畫", "調整設計", "編譯"],
  );
  assert.equal(panel.querySelectorAll("[aria-current]").length, 1);
  assert.equal(panel.querySelector("[role=progressbar]").hasAttribute("aria-valuenow"), false);
});
test("approval rows keep accessible padding and gaps in both states at phone and desktop widths", async (t) => {
  const root = await workspace(t, { catalog: { "light.lamp": { label: "書桌燈" } } });
  const style = document.createElement("style");
  style.textContent = await readFile(new URL("studio.css", assets), "utf8");
  root.append(style);
  const row = root.querySelector(".studio-entity");
  assert.equal(window.getComputedStyle(row.parentElement).gridAutoRows, "max-content");
  assert.equal(window.getComputedStyle(row).gridTemplateColumns, "22px minmax(0, 1fr)");
  assert.equal(window.getComputedStyle(row.querySelector("strong")).overflowWrap, "anywhere");
  for (const width of [390, 1280]) {
    window.happyDOM.setWindowSize({ width, height: 900 });
    for (const checked of [false, true]) {
      row.querySelector("input").checked = checked;
      const rules = window.getComputedStyle(row);
      assert.ok(parseInt(rules.minHeight) >= 44, rules.minHeight);
      assert.ok(parseInt(rules.paddingLeft) >= 12, rules.paddingLeft);
      assert.ok(parseInt(rules.gap) >= 12, rules.gap);
    }
  }
});

test("the approval picker finds and selects a weather entity by id", async (t) => {
  const {scopePicker} = await import("../custom_components/urdash/frontend/editor.js");
  const host = document.createElement("div");
  document.body.append(host);
  t.after(() => host.remove());
  const chosen = scopePicker(host, {"weather.openweathermap": {label:"家中天氣"},"weather.elsewhere": {label:"其他"}});
  const search = host.querySelector("input[type=search]");
  search.value = "OpenWeatherMap";
  search.oninput();
  assert.equal(host.querySelectorAll(".studio-entity").length,1);
  host.querySelector("input[type=checkbox]").click();
  assert.deepEqual([...chosen],["weather.openweathermap"]);
});

test("panel menu follows HA width, hidden sidebar and kiosk without remounting the workspace", async (t) => {
  const root = await workspace(t);
  const panel = root.host;
  const bar = root.querySelector(".urdash-app-bar");
  assert.ok(bar.hidden);
  const prompt = root.querySelector("textarea");
  prompt.value = "保留這段描述";
  panel.narrow = true;
  assert.equal(bar.hidden, false);
  assert.equal(bar.querySelector(".urdash-title").textContent, "UrDash");
  const button = bar.querySelector(".urdash-menu");
  assert.equal(button.getAttribute("aria-label"), "開啟 Home Assistant 選單");
  const events = [];
  panel.addEventListener("hass-toggle-menu", (event) => events.push(event));
  for (const tab of ["create", "projects", "settings"]) {
    root.querySelector('[data-space="' + tab + '"]').click();
    button.click();
    assert.equal(root.querySelector("main").dataset.spaceView, tab);
  }
  assert.equal(events.length, 3);
  assert.ok(events.every((event) => event.composed && event.bubbles));
  bar.querySelector(".urdash-title").click();
  assert.equal(root.querySelector("main").dataset.spaceView, "create");
  panel.narrow = false;
  assert.ok(bar.hidden);
  panel.hass = { ...panel.ha, dockedSidebar: "always_hidden" };
  assert.equal(bar.hidden, false);
  panel.hass = { ...panel.ha, kioskMode: true };
  assert.ok(bar.hidden);
  assert.equal(root.querySelector("textarea"), prompt);
  assert.equal(prompt.value, "保留這段描述");
  panel.hass = { ...panel.ha, kioskMode: false };
  panel.frame("正在生成儀表板", { page: "generate" });
  const menu = root.querySelector(".urdash-menu");
  assert.equal(menu.disabled, false);
  menu.click();
  assert.equal(events.length, 4);
});

test("a held icon grip stays centered and transparent under mouse hover and press", async (t) => {
  const studio = document.createElement("div");
  studio.dataset.studio = "";
  const style = document.createElement("style");
  // Simulate concurrent pointer states with classes of equal specificity.
  style.textContent = (await readFile(new URL("studio.css", assets), "utf8"))
    .replaceAll(":active", ".is-active").replaceAll(":hover", ".is-hover");
  const grip = document.createElement("button");
  grip.className = "manual-grip is-hover is-active";
  grip.dataset.dragging = "";
  const regular = document.createElement("button");
  regular.className = "is-hover is-active";
  studio.append(style, grip, regular);
  document.body.append(studio);
  t.after(() => studio.remove());
  assert.equal(window.getComputedStyle(regular).transform, "translateY(1px)");
  const css = window.getComputedStyle(grip);
  assert.equal(css.transform.replaceAll(" ", ""), "translate(-50%,-50%)");
  assert.equal(css.backgroundColor, "transparent");
  assert.equal(css.boxShadow, "none");
  assert.equal(css.width, "44px");
  assert.equal(css.height, "44px");
});

test("project cover, badges and padding route to the same native button without hijacking preview or shortcuts", async (t) => {
  const root = await workspace(t, {
    projects: [
      {id:"own", owner:true, title:"自己的客廳", published:"r"},
      {id:"other", owner:false, title:"家人的客廳", published:"v"},
    ],
  });
  const opened = [];
  root.host.edit = id => opened.push(id);
  const owner = root.querySelector("button.studio-project-name").closest("li");
  const viewer = root.querySelector("a.studio-project-name").closest("li");
  for (const target of [owner, owner.querySelector(".project-cover"), owner.querySelector(".published"), owner.querySelector("button")]) {
    target.click();
    await tick();
  }
  assert.deepEqual(opened, ["own","own","own","own"]);
  assert.equal(owner.querySelectorAll('button,a,[tabindex]').length,2);
  const preview=owner.querySelector("a");
  let previewClicks=0, bubbled=0;
  assert.equal(preview.getAttribute("href"),"/urdash/own");
  preview.addEventListener("click", event=>{previewClicks++;event.preventDefault();});
  owner.addEventListener("click", ()=>bubbled++);
  preview.click();
  assert.equal(previewClicks,1);
  assert.equal(bubbled,0);
  let views=0;
  viewer.querySelector("a.studio-project-name").addEventListener("click", event=>{views++; event.preventDefault();});
  viewer.querySelector(".project-cover").click();
  viewer.querySelector("details summary").click();
  assert.equal(views,1);
  assert.equal(opened.length,4);
});

test("library keeps full titles behind one-line labels and reserves draft space without a fake action", async (t) => {
  const title = "庭院照明" + "Garden".repeat(10);
  const root = await workspace(t, {
    projects: [
      { id: "draft", owner: true, title, draft: "r" },
      { id: "live", owner: true, title, published: "r" },
      { id: "shared", owner: false, title, published: "r" },
    ],
  });
  const style = document.createElement("style");
  style.textContent = await readFile(new URL("studio.css", assets), "utf8");
  root.append(style);
  const list = root.querySelector(".studio-projects");
  assert.equal(window.getComputedStyle(list).alignItems, "stretch");
  const cards = [...list.children];
  assert.equal(cards.length, 3);
  for (const card of cards) {
    const [cover, name, labels] = card.children;
    assert.ok(cover.matches(".project-cover"));
    assert.ok(name.matches(".studio-project-name"));
    assert.equal(name.title, title);
    const label = name.querySelector("span");
    assert.equal(label.textContent, title);
    const textStyle = window.getComputedStyle(label);
    assert.equal(textStyle.whiteSpace, "nowrap");
    assert.equal(textStyle.textOverflow, "ellipsis");
    assert.equal(window.getComputedStyle(card).gridTemplateRows, "auto minmax(44px, auto) auto minmax(44px, auto)");
    assert.ok(labels.matches(".project-labels"));
  }
  const draft = cards.find(card => card.querySelector(".project-labels").textContent === "草稿");
  assert.equal(draft.querySelectorAll("button,a,summary,[tabindex]").length, 1);
  const opened = [];
  root.host.edit = id => opened.push(id);
  draft.click();
  draft.querySelector(".studio-project-name span").click();
  assert.deepEqual(opened, ["draft", "draft"]);
});

test("entity approval keeps long unbroken device and identifier text readable and searchable", async t=>{
  const {scopePicker}=await import("../custom_components/urdash/frontend/editor.js");
  const host=document.createElement("div");
  document.body.append(host);
  t.after(()=>host.remove());
  const id="sensor."+"humidity_".repeat(16)+"west";
  const label="客廳溫度"+"Room".repeat(30);
  const device="Zigbee"+"RoomMonitor".repeat(12);
  const chosen=scopePicker(host,{[id]:{label,device,area:"三樓"}});
  const input=host.querySelector("input[type=search]");
  for(const key of ["west","溫度","RoomMonitor","三樓"]){
    input.value=key;
    input.oninput();
    const row=host.querySelector(".studio-entity");
    assert.equal(row.querySelector("strong").textContent,label);
    assert.deepEqual([...row.querySelectorAll("small")].map(n=>n.textContent),["三樓 · "+device,id]);
    assert.equal(row.querySelector("span").title,[label,"三樓 · "+device,id].join("\n"));
    assert.equal(row.querySelector("input").checked,chosen.has(id));
    row.querySelector("input").click();
  }
  assert.equal(chosen.size,0);
});

test("project thumbnails reuse the generated banner, weather artwork and local icon without interactive elements", async () => {
  const {coverSlot,paintCover} = await import("../custom_components/urdash/frontend/project-cover.js");
  const icons = JSON.parse(await readFile(new URL("contract.json",assets))).bundledIcons;
  const row = {id:"p",owner:true,title:"  燈光",draft:"new",published:"old"};
  const slot = coverSlot(row);
  assert.equal(slot.dataset.initial, "燈");
  assert.equal(slot.dataset.revision,"new");
  assert.equal(coverSlot({...row,owner:false}).dataset.revision,"old");
  paintCover(slot,{accent:"#2645cc",icon:"bulb"},icons);
  assert.equal(slot.querySelector("svg").dataset.icon,"bulb");
  assert.equal(slot.style.getPropertyValue("--cover-tone"),"#2645cc");
  const banner=coverSlot(row);
  paintCover(banner,{
    colors:{primary:"#cb2671",base:"#ffffee"},
    banner:[{shape:"ellipse",points:[20,30,12,15],fill:"primary",stroke:"none",width:1,opacity:80,copies:2,turn:0,dx:44,dy:0}],
  },icons);
  assert.equal(banner.querySelectorAll("ellipse").length,2);
  assert.equal(banner.querySelector("g").getAttribute("fill"),"#cb2671");
  for (const weather of ["alpine","editorial","storybook","nocturne","storm","coast","afterglow"]) {
    const cover=coverSlot(row);
    paintCover(cover,{weather},icons);
    assert.ok(cover.querySelector("svg path"));
    assert.equal(cover.querySelectorAll("img, a, button, [tabindex], animate").length,0);
  }
});

test("covers are lazy and batched and never insert responses into a newer revision", async (t) => {
  const {coverSlot,mountCovers} = await import("../custom_components/urdash/frontend/project-cover.js");
  const old = globalThis.IntersectionObserver;
  let visible;
  globalThis.IntersectionObserver = class {
    constructor(fn){visible=(...slots)=>fn(slots.map(target=>({isIntersecting:true,target})))}
    observe(){}
    unobserve(){}
    disconnect(){}
  };
  t.after(()=>{if(old) globalThis.IntersectionObserver=old; else delete globalThis.IntersectionObserver;});
  const calls=[],library=document.createElement("div"),rules={bundledIcons:{}};
  const slots=Array.from({length:11},(_,i)=>coverSlot({id:"p"+i,owner:true,draft:"v1",title:"範例"}));
  const panel={ha:{connection:{}},ws:async (cmd,{projectIds})=>{
    assert.equal(cmd,"projects/covers");
    calls.push(projectIds);
    return Object.fromEntries(projectIds.map(id=>[id,{revision:"v1",design:{icon:"power"}}]));
  }};
  library.append(...slots);
  let close=mountCovers(panel,library,rules);
  await tick();
  assert.equal(calls.length,0);
  visible(...slots.slice(0,10));
  // Rendering yields between batches. Wait for the last painted cover even on a busy CI worker.
  for (let i=0; i<100 && !slots[9].hasAttribute("data-ready"); i++)
    await new Promise(resolve=>setTimeout(resolve,10));
  assert.deepEqual(calls.map(x=>x.length),[8,2]);
  assert.equal(library.querySelectorAll("svg").length,10);
  close();
  const previous=coverSlot({id:"p0",title:"家",published:"v1"});
  const changed=coverSlot({id:"p1",title:"家",published:"v2"});
  library.replaceChildren(previous,changed);
  close=mountCovers(panel,library,rules);
  visible(previous,changed);
  await tick();
  assert.deepEqual(calls.at(-1),["p1"]);
  assert.equal(previous.querySelector("svg").dataset.icon,"power");
  assert.ok(!changed.hasAttribute("data-ready"));
  assert.notEqual(changed.querySelector("svg").dataset.icon,"power");
  close();
});

test("only the owner can confirm deletion by exact title, cancel sends no request", async (t) => {
  const root = await workspace(t);
  const panel = root.host;
  const project = {id:"d", title:"客廳", version:7, owner:true, scope:[], brief:"燈"};
  const sends = [];
  const ws = panel.ws.bind(panel);
  panel.ws = async (type, fields) => {
    if (type === "projects/get") return project;
    if (type === "revisions/list") return [];
    if (type === "projects/delete") return sends.push(fields);
    return ws(type, fields);
  };
  await panel.edit("d");
  const trigger = root.querySelector(".studio-project-actions .project-delete");
  trigger.click();
  const modal = root.querySelector("dialog[open]");
  const input = modal.querySelector("input");
  const confirm = modal.querySelector(".confirm-delete");
  assert.ok(confirm.disabled);
  input.value = "客";
  input.dispatchEvent(new window.Event("input"));
  assert.ok(confirm.disabled);
  modal.querySelector("button").click();
  assert.equal(modal.open, false);
  assert.deepEqual(sends, []);
  trigger.click();
  const retry = root.querySelector("dialog[open]");
  const valid = retry.querySelector("input");
  assert.equal(valid.value, "");
  valid.value = project.title;
  valid.dispatchEvent(new window.Event("input"));
  assert.equal(retry.querySelector(".confirm-delete").disabled, false);
  await retry.querySelector(".confirm-delete").onclick();
  assert.deepEqual(sends, [{projectId:"d", expectedVersion:7}]);
  assert.equal(root.querySelector("main").dataset.spaceView, "projects");
  project.owner = false;
  let viewed;
  panel.openPublished = id => { viewed = id; };
  await panel.edit("d");
  assert.equal(viewed, "d");
  assert.equal(root.querySelector(".project-delete"), null);
});

async function studioStates(t, markup) {
  const host = document.createElement("main");
  host.dataset.studio = "";
  const style = document.createElement("style");
  style.textContent = (await readFile(new URL("studio.css", assets), "utf8"))
    .replaceAll(":hover", ".is-hover").replaceAll(":focus-visible", ".is-focused");
  host.innerHTML = markup;
  host.append(style);
  document.body.append(host);
  t.after(() => host.remove());
  return (selector) => window.getComputedStyle(host.querySelector(selector));
}

test("disclosure highlights reach both inner edges without moving form fields or clipping keyboard focus", async (t) => {
  const rules = await studioStates(t, `
    <details class="studio-tool"><summary class="is-hover">修訂草稿</summary></details>
    <details class="studio-tool studio-import" open><summary class="is-focused">匯入</summary></details>
    <nav class="studio-nav"><button class="is-focused" aria-current="page">創作</button></nav>
    <details class="manual-picker"><summary class="is-focused">可編元素</summary></details>`);
  const card = rules(".studio-tool");
  const header = rules(".studio-tool summary");
  assert.equal(header.display, "flex");
  assert.equal(header.marginInline, `calc(-1 * ${card.paddingLeft})`);
  assert.equal(header.borderTopLeftRadius, `calc(${card.borderTopLeftRadius} - ${card.borderLeftWidth})`);
  assert.equal(header.borderBottomRightRadius, header.borderTopLeftRadius);
  assert.equal(header.backgroundColor, "#edf0ff");
  const open = rules(".studio-import summary");
  assert.equal(open.borderBottomRightRadius, "0px");
  assert.equal(open.borderTopLeftRadius, header.borderTopLeftRadius);
  const picker = rules(".manual-picker summary");
  assert.equal(open.display, "flex");
  assert.equal(picker.display, "flex");
  for (const s of [open, picker, rules(".studio-nav button")]) {
    assert.ok(parseInt(s.minHeight) >= 44);
    assert.ok(parseInt(s.outlineOffset) + parseInt(s.outlineWidth) <= 0);
  }
});

test("hover preserves pressed choices and icon grid focus stays within the scrollport", async (t) => {
  const rules = await studioStates(t, `
    <button aria-pressed="true">手機</button>
    <button aria-pressed="true" class="is-hover">手機</button>
    <button aria-pressed="false" class="is-hover">平板</button>
    <div class="manual-icons"><button class="is-focused" aria-pressed="true">圖示</button></div>`);
  const selected = rules("button");
  const hovered = rules(".is-hover");
  assert.equal(hovered.backgroundColor, selected.backgroundColor);
  assert.equal(hovered.color, selected.color);
  assert.notEqual(hovered.backgroundColor, rules('[aria-pressed="false"]').backgroundColor);
  const icon = rules(".manual-icons button");
  assert.ok(parseInt(icon.outlineWidth) >= 2);
  assert.ok(parseInt(icon.outlineOffset) + parseInt(icon.outlineWidth) <= 0);
});

test("dragging over the image target does not change its border box or content inset", async (t) => {
  const rules = await studioStates(t, `
    <button class="studio-reference-drop">上傳</button>
    <div class="studio-reference studio-drop-active"><button class="studio-reference-drop is-hover">上傳</button></div>`);
  const idle = rules("button");
  const drag = rules(".studio-drop-active button");
  assert.equal(drag.borderTopWidth, idle.borderTopWidth);
  assert.equal(drag.padding, idle.padding);
  assert.notEqual(drag.backgroundColor, idle.backgroundColor);
});

test("hover on the animation switch preserves distinct on and off surfaces", async (t) => {
  const rules = await studioStates(t, `
    <div class="animation-row">
      <button role="switch" aria-checked="false" class="is-hover">停用</button>
      <button role="switch" aria-checked="true" class="is-hover">啟用</button>
    </div>`);
  const off = rules('[aria-checked="false"]');
  const on = rules('[aria-checked="true"]');
  assert.notEqual(on.backgroundColor, off.backgroundColor);
  assert.equal(on.gap, off.gap);
  assert.equal(on.padding, off.padding);
});

test("a published deep link returns its owner to the same editor and readers to the library, never history.back", async (t) => {
  const root = await workspace(t);
  const panel = root.host;
  const calls = [];
  panel.watch = async () => {};
  for (const owner of [true, false, null]) {
    const ws = panel.ws.bind(panel);
    panel.ws = async (type, fields) => {
      if (type !== "projects/get") return ws(type, fields);
      if (owner === null) throw Error("revoked");
      return {owner};
    };
    panel.edit = async id => calls.push(id);
    window.history.replaceState({}, "", "/urdash/abc");
    await panel.openPublished("abc");
    await tick();
    const back = root.querySelector(".published-heading > button.urdash-back");
    assert.equal(back.type, "button");
    assert.equal(back.textContent, owner ? "返回專案編輯" : "返回專案庫");
    await back.onclick();
    assert.equal(location.pathname, "/urdash");
    assert.deepEqual(calls, ["abc"]);
    if (!owner) assert.equal(root.querySelector("main").dataset.spaceView, "projects");
    panel.ws = ws;
  }
});

test("workspace returns unwind settings and library without clearing the creative brief", async (t) => {
  const root = await workspace(t);
  const back = root.querySelector("main > .urdash-back");
  assert.ok(back.hidden);
  root.querySelector("textarea").value = "雨夜天氣";
  root.host.switchSpace("projects");
  root.host.switchSpace("settings");
  assert.equal(back.textContent, "返回專案庫");
  back.click();
  assert.equal(back.textContent, "返回創作");
  back.click();
  assert.ok(back.hidden);
  assert.equal(root.querySelector("textarea").value, "雨夜天氣");
  assert.equal(root.activeElement,root.querySelector("h1"));
});

test("return guards keep an unsaved provider form on cancellation and discard only after confirmation", async (t) => {
  const root = await workspace(t, {admin:true, api:async () => ({
    flow_id:"local", data_schema:[{name:"base_url"}, {name:"model",default:"original"}],
  })});
  const previous = globalThis.confirm;
  t.after(()=>{globalThis.confirm=previous;});
  let allow=false, count=0;
  globalThis.confirm=()=>{count++;return allow;};
  root.host.switchSpace("settings");
  await tick();
  const model = root.querySelectorAll(".settings-form input")[1];
  model.value="changed";
  const back=root.querySelector("main > .urdash-back");
  back.click();
  assert.equal(root.querySelector("main").dataset.spaceView,"settings");
  assert.equal(model.value,"changed");
  allow=true;
  back.click();
  assert.equal(root.querySelector("main").dataset.spaceView,"create");
  assert.equal(count,2);
  assert.equal(root.querySelector(".settings-form input"),null);
});

test("editor returns preserve collapsed tool inputs and restore summary focus; reject discard of a hidden selection", async (t) => {
  const root=await workspace(t,{catalog:{"light.entry":{label:"玄關"}}});
  const panel=root.host, ws=panel.ws.bind(panel);
  panel.ws=async(type,args)=>{
    if(type==="projects/get")return {id:"abc",owner:true,title:"入口",brief:"燈光",scope:[],version:1,viewers:[]};
    if(type==="revisions/list")return [];
    return ws(type,args);
  };
  await panel.edit("abc");
  const tool=root.querySelector(".studio-inspector .studio-scope").closest("details");
  tool.open=true;
  const search=tool.querySelector("[type=search]");
  tool.querySelector(".studio-entity input").click();
  search.value="missing";
  search.oninput();
  await tool.querySelector(".urdash-back").onclick();
  assert.ok(!tool.open);
  assert.equal(root.activeElement,tool.querySelector("summary"));
  const previous=globalThis.confirm;
  t.after(()=>{globalThis.confirm=previous;});
  globalThis.confirm=()=>false;
  await root.querySelector("main > .urdash-back").onclick();
  assert.equal(panel.editing,"abc");
  assert.match(tool.querySelector(".studio-scope-count").textContent,/1/);
  globalThis.confirm=()=>true;
  await root.querySelector("main > .urdash-back").onclick();
  assert.equal(root.querySelector("main").dataset.spaceView,"projects");
});
