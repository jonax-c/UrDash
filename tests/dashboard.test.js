import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import { drawChart } from "../custom_components/urdash/frontend/graphics.js";
import {
  Dashboard,
  profile,
} from "../custom_components/urdash/frontend/dashboard.js";

const assets = new URL(
  "../custom_components/urdash/frontend/",
  import.meta.url,
);
const spec = JSON.parse(await readFile(new URL("contract.json", assets)));
const documentFixture = JSON.parse(
  await readFile(new URL("two_views.json", import.meta.url)),
);
const window = new Window({
  url: "https://fixture.invalid/urdash",
  settings: { disableCSSFileLoading: true, disableJavaScriptFileLoading: true },
});
for (const key of [
  "document",
  "location",
  "HTMLElement",
  "CustomEvent",
  "customElements",
  "ResizeObserver",
])
  globalThis[key] = window[key];
const snapshot = () => ({
  kind: "snapshot",
  revisionId: "r1",
  document: structuredClone(documentFixture),
  values: Object.fromEntries(
    Object.entries(documentFixture.bindings).map(([id, b]) => [
      id,
      {
        status: "ready",
        value:
          b.field === "power" ? false : b.field === "brightness" ? 50 : 22.5,
        unit: b.field === "brightness" ? "%" : b.field === "value" ? "°C" : "",
      },
    ]),
  ),
});
function button(root, name) {
  const target = [...root.querySelectorAll("button")].find(
    (b) => b.textContent === name,
  );
  assert.ok(target, name);
  return target;
}

function floorSnapshot() {
  const event = snapshot();
  const [, lighting] = event.document.views;
  event.document.views[0].root = {
    type: "floorPlan",
    id: "floor_plan",
    label: "Floor plan",
    panels: ["Kitchen", "Hall"].map((label, index) => ({
      id: `room_${index}`,
      label,
      region: { x: index * 50, y: 0, width: 50, height: 70 },
      root: {
        type: "stack",
        id: `room_controls_${index}`,
        children: index === 0 ? lighting.root.children.slice(0, 2) : lighting.root.children.slice(2),
      },
    })),
  };
  event.document.views.pop();
  return event;
}

test("floor rooms share keyboard and touch targets across widths and stay bound to their controls", async () => {
  const host = document.createElement("section"), calls = [];
  document.body.append(host);
  const view = new Dashboard(host, spec, (...args) => calls.push(args), () => {}, false, "en");
  view.event(floorSnapshot());
  view.resize(1280);
  const kitchen = button(host, "Kitchen"), hall = button(host, "Hall");
  assert.equal(hall.style.getPropertyValue("--room-x"), "50%");
  kitchen.focus();
  kitchen.dispatchEvent(new window.KeyboardEvent("keydown", { key: "ArrowRight", cancelable: true }));
  assert.equal(document.activeElement, hall);
  assert.equal(hall.getAttribute("aria-selected"), "true");
  view.resize(390);
  assert.equal(host.dataset.profile, "phone");
  assert.equal(document.activeElement, hall);
  const active = () => host.querySelector('[role="tabpanel"]:not([hidden])');
  const relay = active().querySelector('input[aria-label="Relay"]');
  relay.checked = true;
  await relay.onchange();
  assert.equal(calls[0][1], documentFixture.views[1].root.children[2].actionId);
  kitchen.dispatchEvent(new window.PointerEvent("click", { pointerType: "touch", bubbles: true }));
  assert.equal(kitchen.getAttribute("aria-selected"), "true");
  assert.ok(active().querySelector('input[aria-label="Main light"]'));
  assert.equal(hall.tabIndex, -1);
  view.dispose();
  host.remove();
});

test("floor artwork stays quiet while loading and failures leave a separate fallback", async (t) => {
  t.mock.method(URL, "createObjectURL", () => "blob:floor");
  t.mock.method(URL, "revokeObjectURL", () => {});
  const host = document.createElement("section");
  let finish, fail;
  const view = new Dashboard(host, spec, assert.fail, assert.fail, false, "en",
    undefined, undefined, () => new Promise((resolve, reject) => {
      finish = resolve;
      fail = reject;
    }));
  const snapshotWithImage = () => {
    const event = floorSnapshot();
    event.document.views[0].root.backdrop = { assetId: "plan" };
    event.document.assets = { plan: { type: "image", width: 600, height: 360 } };
    return event;
  };
  const note = () => host.querySelector(".floor-image-status");
  const map = () => host.querySelector(".floor-map");
  const frame = () => map().querySelector(".floor-image");
  const unavailable = () => {
    assert.equal(note().hidden, false);
    assert.equal(note().previousElementSibling, map());
    assert.match(note().textContent, /Room controls are available/);
    assert.equal(map().querySelector("figcaption"), null);
    assert.equal(map().querySelectorAll('[role="tab"]').length, 2);
  };

  view.event(snapshotWithImage());
  view.resize(1280);
  assert.equal(note().hidden, true);
  assert.equal(frame().hasAttribute("aria-busy"), true);
  assert.equal(frame().textContent, "");
  assert.equal(Number(map().style.getPropertyValue("--floor-ratio")), 600 / 360);
  finish(new Blob(["approved plan"]));
  await Promise.resolve();
  const img = frame().querySelector("img");
  img.dispatchEvent(new window.Event("load"));
  assert.equal(frame().hasAttribute("aria-busy"), false);
  assert.equal(note().hidden, true);
  assert.equal(img.style.objectFit, "contain");
  img.dispatchEvent(new window.Event("error"));
  unavailable();
  assert.equal(frame().hidden, true);
  assert.equal(frame().hasAttribute("aria-busy"), false);

  view.event(snapshotWithImage());
  fail(new Error("HTTP 404"));
  await Promise.resolve();
  unavailable();
  assert.equal(frame().hidden, true);
  view.resize(390);
  button(host, "Hall").click();
  assert.equal(button(host, "Hall").getAttribute("aria-selected"), "true");

  const noAsset = snapshotWithImage();
  delete noAsset.document.assets;
  view.event(noAsset);
  unavailable();
  assert.equal(frame(), null);
  assert.equal(Number(map().style.getPropertyValue("--floor-ratio")), 16 / 9);

  const portrait = snapshotWithImage();
  portrait.document.assets.plan = { type: "image", width: 300, height: 600 };
  portrait.document.views[0].root.panels[1].region.width = 14;
  view.event(portrait);
  assert.equal(map().dataset.roomLayout, "list");
  view.dispose();
});

test("floor map stylesheet caps the wide map without applying the photo ratio to the room list", async () => {
  const sheet = new window.CSSStyleSheet();
  sheet.replaceSync(await readFile(new URL("panel.css", assets), "utf8"));
  const rules = [...sheet.cssRules];
  const wide = rules.find((rule) => rule.selectorText === '.floor-map[role="tablist"]');
  assert.equal(wide.style.getPropertyValue("aspect-ratio"), "var(--floor-ratio)");
  assert.equal(wide.style.getPropertyValue("max-inline-size"), "min(48rem, calc(24rem * var(--floor-ratio)))");
  const compact = rules.find((rule) => rule.selectorText?.includes('[data-room-layout="list"]') && rule.selectorText?.endsWith('[role="tablist"]'));
  assert.equal(compact.style.getPropertyValue("aspect-ratio"), "auto");
  const hidden = rules.find((rule) => rule.selectorText === ".floor-map > .floor-image[hidden]");
  assert.equal(hidden.style.getPropertyValue("display"), "none");
});

async function loadLovelace() {
  const original = globalThis.fetch;
  globalThis.fetch = async () => ({ json: async () => spec });
  try {
    await import("../custom_components/urdash/frontend/lovelace.js");
  } finally {
    globalThis.fetch = original;
  }
}

test("Lovelace picker lists only current user's publications and rejects stale responses", async () => {
  await loadLovelace();
  const type="urdash-dashboard";
  assert.equal(globalThis.customCards.filter(c=>c.type===type && c.name==="UrDash").length,1);
  const editor=customElements.get(type).getConfigElement();
  editor.setConfig({type:"custom:"+type,...customElements.get(type).getStubConfig()});
  const select=editor.shadowRoot.querySelector('[name="project"]');
  let resolve,changed;
  editor.addEventListener("config-changed",e=>{changed=e.detail.config;});
  editor.hass={connection:{},callWS:()=>new Promise(r=>{resolve=r;})};
  assert.equal(select.disabled,true);
  const rows=[
    {id:"a".repeat(32),title:"草稿",owner:true},
    {id:"b".repeat(32),title:"天氣卡",owner:true,published:"r1"},
    {id:"c".repeat(32),title:"客廳",owner:false,published:"r2"},
  ];
  const requests=[];
  editor.hass={connection:{},callWS:async message=>{requests.push(message);return rows;}};
  resolve([{id:"d".repeat(32),title:"舊帳號",published:"r1"}]);
  await new Promise(r=>setTimeout(r,0));
  assert.deepEqual(requests,[{type:"urdash/projects/list",compact:true}]);
  assert.equal(select.options.length,3);
  assert.doesNotMatch(select.textContent,/草稿|舊帳號/);
  assert.match(select.textContent,/客廳（分享）/);
  select.value=rows[2].id;
  select.dispatchEvent(new window.Event("change"));
  assert.equal(changed.project,rows[2].id);
  editor.setConfig(changed);
  editor.hass={connection:{},callWS:async()=>[]};
  await new Promise(r=>setTimeout(r,0));
  assert.equal(select.disabled,true);
  assert.equal(select.value,rows[2].id);
  assert.doesNotMatch(select.textContent,/客廳/);
  assert.match(editor.shadowRoot.querySelector("#error").textContent,/分享/);
});

test("Lovelace editor round-trips background without changing project or other options", async () => {
  await loadLovelace();
  const editor = customElements.get("urdash-dashboard").getConfigElement();
  const original = Object.freeze({
    type: "custom:urdash-dashboard", project: "b".repeat(32), grid_options: {columns: 6},
  });
  const changes = [];
  editor.addEventListener("config-changed", event => {
    assert.ok(event.bubbles && event.composed);
    changes.push(event.detail.config);
  });
  editor.setConfig(original);
  const choice = editor.shadowRoot.querySelector('[name="background"]');
  const id = editor.shadowRoot.querySelector('[name="project"]');
  assert.equal(choice.value, "project");
  assert.equal(id.value, original.project);
  assert.match(editor.shadowRoot.querySelector("#hint").textContent, /文字.*清楚/);
  choice.value = "transparent";
  choice.dispatchEvent(new window.Event("change"));
  assert.deepEqual(changes, [{ ...original, background: "transparent" }]);
  editor.setConfig(changes[0]);
  assert.equal(choice.value, "transparent");
  choice.value = "project";
  choice.dispatchEvent(new window.Event("change"));
  assert.deepEqual(changes[1], { ...original, background: "project" });
  id.value = "bad";
  id.dispatchEvent(new window.Event("change"));
  assert.equal(changes.length, 2);
  assert.match(editor.shadowRoot.querySelector("[role=alert]").textContent, /選擇.*專案/);
});

test("Lovelace padding editor preserves zero, custom pixels, transparency and the omitted default", async () => {
  await loadLovelace();
  const editor = customElements.get("urdash-dashboard").getConfigElement();
  const original = Object.freeze({
    type: "custom:urdash-dashboard", project: "c".repeat(32), background: "transparent",
    grid_options: {columns: 8},
  });
  const changes = [];
  editor.addEventListener("config-changed", event => changes.push(event.detail.config));
  const field = editor.shadowRoot.querySelector('[name="padding"]');
  const error = editor.shadowRoot.querySelector("#padding-error");
  const input = value => {
    field.value = value;
    field.dispatchEvent(new window.Event("input"));
  };
  editor.setConfig(original);
  assert.equal(field.value, "");
  for (const invalid of ["-1", "1.5", "65"]) {
    input(invalid);
    assert.match(error.textContent, /內距/);
    assert.equal(changes.length, 0);
  }
  for (const padding of [0, 8, 64]) {
    input(String(padding));
    assert.equal(error.textContent, "");
    assert.deepEqual(changes.at(-1), { ...original, padding });
    editor.setConfig(changes.at(-1));
    assert.equal(field.value, String(padding));
  }
  input("");
  assert.deepEqual(changes.at(-1), original);
});

test("Lovelace card subscribes only to the selected publication and clears revoked data", async () => {
  await loadLovelace();
  const element = document.createElement("urdash-dashboard");
  assert.throws(() => element.setConfig({ project: "https://outside.invalid" }), /已發布的 UrDash 專案/);
  const project = "a".repeat(32);
  const requests = [];
  let receive, unsubscribed = 0;
  element.setConfig({ project });
  element.hass = { connection: {
    addEventListener() {}, removeEventListener() {},
    async subscribeMessage(handler, request) {
      receive = handler;
      requests.push(request);
      handler(floorSnapshot());
      return async () => { unsubscribed++; };
    },
  },
  async callWS(request) { requests.push(request); } };
  document.body.append(element);
  await new Promise((resolve) => setImmediate(resolve));
  assert.deepEqual(requests, [{ type: "urdash/dashboard/subscribe", projectId: project, preview: false }]);
  const root = element.shadowRoot;
  element.narrow = true;
  assert.equal(root.querySelector("main, h1, ha-card, .urdash-app-bar"), null);
  assert.equal(element.hasAttribute("data-ha-drawer"), false);
  assert.ok(root.querySelector(".viewport > .stage > .dashboard-shell"));
  assert.equal(root.querySelector(".card-status").textContent, "");
  assert.equal(root.textContent.includes("已發布的儀表板"), false);
  const stage = root.querySelector(".stage");
  assert.equal(element.hasAttribute("data-transparent"), false);
  assert.throws(() => element.setConfig({project, background: "red"}), /背景/);
  assert.equal(element.hasAttribute("data-custom-padding"), false);
  for (const padding of [-1, 65, 0.5, null, false, "0", "8px", NaN, Infinity]) {
    assert.throws(() => element.setConfig({project, padding}), /內距/);
  }
  for (const padding of [0, 12, 64, undefined]) {
    element.setConfig({project, padding});
    assert.equal(element.hasAttribute("data-custom-padding"), padding !== undefined);
    assert.equal(element.style.getPropertyValue("--urdash-embed-padding"),
      padding === undefined ? "" : padding + "px");
    assert.equal(root.querySelector(".stage"), stage);
  }
  for (const background of ["transparent", "project", "transparent", undefined, "transparent"]) {
    element.setConfig({ project, background });
    assert.equal(element.hasAttribute("data-transparent"), background === "transparent");
    assert.equal(root.querySelector(".stage"), stage);
  }
  element.setConfig({project, background: "transparent", padding: 0});
  assert.equal(requests.length, 1);
  assert.equal(unsubscribed, 0);
  const input = element.shadowRoot.querySelector('input[aria-label="Main light"]');
  input.checked = true;
  await input.onchange();
  assert.equal(requests[1].type, "urdash/actions/invoke");
  assert.equal(requests[1].projectId, project);
  assert.equal(requests[1].revisionId, "r1");
  receive({ ...floorSnapshot(), revisionId: "r2" });
  assert.ok(element.hasAttribute("data-transparent"));
  assert.equal(element.style.getPropertyValue("--urdash-embed-padding"), "0px");
  const replacement = root.querySelector('input[aria-label="Main light"]');
  replacement.checked = false;
  await replacement.onchange();
  assert.equal(requests[2].revisionId, "r2");
  assert.equal(root.querySelectorAll(".dashboard-shell").length, 1);
  receive({ kind: "closed", code: "not_found" });
  assert.match(element.shadowRoot.textContent, /無法開啟儀表板/);
  assert.equal(element.shadowRoot.querySelector("input"), null);
  element.remove();
  assert.equal(unsubscribed, 1);

  const page = document.createElement("urdash-panel");
  page.hass = element.ha;
  page.narrow = true;
  await page.openPublished(project);
  assert.equal(page.shadowRoot.querySelector(".urdash-app-bar").hidden, false);
  assert.ok(page.shadowRoot.querySelector(".urdash-menu"));
  assert.equal(page.shadowRoot.querySelector("main > header > h1").textContent, "已發布的儀表板");
  assert.equal(page.shadowRoot.querySelector(".card-status"), null);
  page.reset();
  assert.equal(unsubscribed, 2);
});

test("container breakpoints and layouts include both boundary pixels", () => {
  assert.deepEqual(
    [390, 599, 600, 768, 1023, 1024, 1280].map((w) =>
      profile(w, spec.breakpoints),
    ),
    ["phone", "phone", "tablet", "tablet", "tablet", "desktop", "desktop"],
  );
  const host = document.createElement("section");
  const view = new Dashboard(host, spec, assert.fail, assert.fail, true, "en");
  view.event(snapshot());
  for (const [w, n] of [
    [390, 1],
    [768, 2],
    [1280, 3],
  ]) {
    view.resize(w);
    assert.match(
      host.querySelector(".grid").style.gridTemplateColumns,
      new RegExp("repeat\\(" + n + ","),
    );
  }
  view.dispose();
});
test("published vertical range commits keys, mouse and touch without snapping back before live state", async () => {
  const host = document.createElement("section"),
    calls = [],
    notices = [];
  let succeed, fail;
  const wait = () => new Promise((resolve) => setImmediate(resolve));
  document.body.append(host);
  const view = new Dashboard(
    host,
    spec,
    (...args) => {
      calls.push(args);
      return new Promise((resolve, reject) => {
        succeed = resolve;
        fail = reject;
      });
    },
    (notice) => notices.push(notice),
    false,
    "en",
  );
  const event = snapshot();
  const node = event.document.views[1].root.children.find(
    (n) => n.type === "slider",
  );
  node.orientation = "vertical";
  view.event(event);
  button(host, "Lighting").click();
  const slider = host.querySelector("[type=range]");
  const reading = slider.closest("label").querySelector(".reading-value");
  const observe = (data, revisionId = "r1") =>
    view.event({ kind: "update", revisionId, values: { [node.bindingId]: data } });
  const observePercent = (value) => observe({ status: "ready", value, unit: "%" });
  const dispatchKey = (key) => {
    const event = new window.KeyboardEvent("keydown", {
      key, bubbles: true, cancelable: true,
    });
    slider.dispatchEvent(event);
    assert.equal(event.defaultPrevented, true);
  };
  slider.focus();
  dispatchKey("ArrowUp");
  assert.equal(slider.value, "51");
  assert.equal(reading.textContent, "51 % · Sending…");
  observePercent(51);
  succeed();
  await wait();
  assert.equal(reading.textContent, "51 %");
  dispatchKey("ArrowDown");
  assert.equal(slider.value, "50");
  fail(new Error("Fixture refused the adjustment."));
  await wait();
  assert.equal(notices.at(-1), "Fixture refused the adjustment.");
  assert.equal(slider.value, "51");
  assert.equal(reading.textContent, "51 %");
  for (const [pointerType, value] of [["mouse", 35], ["touch", 67]]) {
    slider.dispatchEvent(new window.PointerEvent("pointerdown", { pointerType }));
    // Native ranges emit input during the drag and change on release.
    slider.value = String(value);
    slider.dispatchEvent(new window.Event("input", { bubbles: true }));
    observePercent(90);
    assert.equal(host.querySelector("[type=range]"), slider);
    assert.equal(slider.value, String(value));
    assert.equal(reading.textContent, `${value} %`);
    slider.dispatchEvent(new window.PointerEvent("pointerup", { pointerType }));
    slider.dispatchEvent(new window.Event("change", { bubbles: true }));
    assert.equal(slider.value, String(value));
    succeed();
    await wait();
    assert.equal(slider.value, String(value));
    assert.match(reading.textContent, /Waiting for live state/);
    observePercent(value);
    assert.equal(reading.textContent, `${value} %`);
  }
  assert.equal(document.activeElement, slider);
  assert.deepEqual(calls, [51, 50, 35, 67].map((value) => ["r1", node.actionId, value]));
  observe({ status: "unavailable" }, "old");
  assert.equal(slider.disabled, false);
  observe({ status: "unavailable" });
  assert.equal(slider.disabled, true);
  view.dispose();
  host.remove();
});
test("preview range keeps simulated key and drag values local until a fresh reading", async () => {
  const host = document.createElement("section"), notices = [];
  const view = new Dashboard(host, spec, assert.fail, (notice) => notices.push(notice), true, "en");
  const event = snapshot();
  const node = event.document.views[1].root.children.find((n) => n.type === "slider");
  node.orientation = "vertical";
  view.event(event);
  button(host, "Lighting").click();
  const slider = host.querySelector("[type=range]");
  const reading = slider.closest("label").querySelector(".reading-value");
  slider.dispatchEvent(new window.KeyboardEvent("keydown", { key: "ArrowUp", cancelable: true }));
  await Promise.resolve();
  assert.equal(slider.value, "51");
  assert.equal(reading.textContent, "51 % · Simulated");
  slider.dispatchEvent(new window.PointerEvent("pointerdown", { pointerType: "touch" }));
  slider.value = "35";
  slider.dispatchEvent(new window.Event("input"));
  slider.dispatchEvent(new window.PointerEvent("pointerup", { pointerType: "touch" }));
  slider.dispatchEvent(new window.Event("change"));
  await Promise.resolve();
  assert.equal(slider.value, "35");
  assert.equal(reading.textContent, "35 % · Simulated");
  assert.deepEqual(notices, [51, 35].map((value) => `Simulated · ${node.label} → ${value}`));
  assert.equal(view.values[node.bindingId].value, 50);
  view.event({
    kind: "update",
    revisionId: "r1",
    values: { [node.bindingId]: { status: "ready", value: 60, unit: "%" } },
  });
  assert.equal(slider.value, "60");
  assert.equal(reading.textContent, "60 %");
  view.dispose();
});
test("prompt form through generated preview and publication uses the HA command contract", async () => {
  // Only JSON from the packaged fixture is available to this offline DOM test.
  const original = globalThis.fetch;
  globalThis.fetch = async (uri) => {
    assert.equal(uri.href, new URL("contract.json", assets).href);
    return { json: async () => spec };
  };
  try {
    await import("../custom_components/urdash/frontend/panel.js");
  } finally {
    globalThis.fetch = original;
  }
  const calls = [];
  let published = false,
    closed = 0,
    polls = 0;
  const ha = {
    connection: {
      addEventListener() {},
      removeEventListener() {},
      subscribeMessage: async (cb, msg) => {
        assert.equal(msg.preview, true);
        cb(snapshot());
        return async () => {
          closed++;
        };
      },
    },
    locale: { language: "en" },
    user: { name: "Studio test", is_admin: true },
    callWS: async (msg) => {
      calls.push(msg);
      switch (msg.type) {
        case "urdash/projects/list":
          return [];
        case "urdash/capabilities/list":
          return { "light.kitchen": { label: "Main light" } };
        case "urdash/projects/create":
          return { projectId: "kitchen", version: 1 };
        case "urdash/generation/start":
          return { jobId: "job" };
        case "urdash/generation/status":
          return { status: polls++ === 0 ? "queued" : "completed" };
        case "urdash/projects/get":
          return {
            id: "kitchen",
            owner: true,
            title: "Kitchen",
            brief: "Show temperature and lights.",
            scope: ["light.kitchen"],
            viewers: [],
            draft: "r1",
            version: 2,
            diagnostics: [],
            published: published ? "r1" : null,
          };
        case "urdash/generation/provider":
          return { name: "openai" };
        case "urdash/revisions/list":
          return [
            { id: "r1", created: "today" },
            { id: "r0", created: "yesterday" },
          ];
        case "urdash/revisions/get": {
          const document = structuredClone(documentFixture);
          if (msg.revisionId === "r0") document.theme.density = "compact";
          return {
            document,
            id: msg.revisionId,
            parent: "r0",
            visualChecks: { phone: "unevaluated" },
          };
        }
        case "urdash/revisions/checkout":
        case "urdash/publication/restore":
          return { revisionId: msg.revisionId };
        case "urdash/publication/publish":
          published = true;
          return { revisionId: "r1" };
        default:
          assert.fail("Unexpected command " + msg.type);
      }
    },
  };
  const panel = document.createElement("urdash-panel");
  panel.hass = ha;
  document.body.append(panel);
  await new Promise((resolve) => setImmediate(resolve));
  const root = panel.shadowRoot;
  assert.equal(root.querySelector("main").dataset.studio, "library");
  assert.equal(root.querySelector("main").lang, "zh-Hant");
  assert.equal(root.querySelector('a[href="/config/integrations/dashboard"]').textContent, "整合設定");
  assert.match(root.querySelector(".studio-library").textContent, /草稿會保存在這裡/);
  const form = root.querySelector("form");
  button(form, "客廳").click();
  assert.match(form.querySelector("textarea").value, /沉靜的客廳儀表板/);
  assert.equal(form.querySelector("input").value, "客廳");
  assert.equal(root.activeElement, form.querySelector("textarea"));
  assert.equal(form.querySelector(".studio-entity input[type=checkbox]").checked, false);
  assert.ok(!calls.some(c => c.type === "urdash/projects/create"));
  form.querySelector("input").value = "Kitchen";
  form.querySelector("textarea").value = "Show temperature and lights.";
  form.querySelector(".studio-entity input[type=checkbox]").click();
  const search = form.querySelector("[type=search]");
  search.value = "missing";
  search.dispatchEvent(new window.Event("input"));
  assert.match(form.textContent, /沒有符合的實體/);
  search.value = "";
  search.dispatchEvent(new window.Event("input"));
  assert.ok(form.querySelector(".studio-entity input[type=checkbox]").checked);
  const motion = form.querySelector('[name="generateAnimations"]');
  assert.ok(motion.checked);
  assert.equal(form.querySelectorAll("[name=generateAnimations]").length, 1);
  assert.equal(form.querySelector(".creation-paper > .studio-reference + .generation-motion input"), motion);
  assert.equal(form.querySelector(".approvals .generation-motion"), null);
  motion.click();
  assert.ok(form.querySelector(".studio-entity input").checked);
  const create = form.onsubmit({ preventDefault() {} });
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(root.querySelector("main").dataset.studio, "generate");
  assert.ok(root.querySelector("[role=progressbar]"));
  assert.match(root.querySelector(".studio-progress").textContent, /排隊中/);
  assert.ok(button(root, "取消"));
  await create;
  assert.deepEqual(
    calls.find((c) => c.type === "urdash/projects/create").scope,
    ["light.kitchen"],
  );
  assert.equal(calls.find(c => c.type === "urdash/generation/start").generateAnimations, false);
  assert.equal(root.querySelector("main").dataset.studio, "editor");
  assert.match(root.textContent, /22.5 °C/);
  assert.match(root.querySelector(".studio-preview").textContent, /模擬控制/);
  const phone = button(root, "手機");
  phone.click();
  assert.equal(phone.getAttribute("aria-pressed"), "true");
  assert.equal(root.querySelector(".stage").style.width, "390px");
  button(root, "符合容器").click();
  assert.equal(phone.getAttribute("aria-pressed"), "false");
  assert.equal(root.querySelector(".stage").style.width, "");
  const menu = () => [...root.querySelectorAll(".studio-inspector > section")].map(group =>
    [...group.children].filter(child => !child.hidden).map(child => child.querySelector("summary, strong")?.textContent ?? child.textContent));
  assert.deepEqual(menu()[0], ["編輯", "生成動畫", "修訂草稿", "從參考圖生成", "專案提示與核准實體", "再次生成"]);
  assert.match(menu()[1][1], /發布此修訂/);
  assert.equal(root.querySelector('a[href^="homeassistant:"]'), null);
  assert.equal(root.querySelector('[aria-label="儀表板路徑"]'), null);
  assert.deepEqual(menu()[2], ["進階", "儀表板照片", "修訂紀錄", "分享給檢視者"]);
  assert.equal(root.querySelectorAll("[name=generateAnimations]").length, 1);
  assert.doesNotMatch(root.textContent, /視覺檢查|專案工具/);
  assert.match(root.querySelector(".project-delete").textContent, /刪除專案/);
  button(root, "Lighting").click();
  const power = root.querySelector("[role=switch]");
  power.checked = true;
  await power.onchange();
  assert.match(root.querySelector("[role=status]").textContent, /模擬/);
  assert.equal(
    calls.filter((c) => c.type === "urdash/actions/invoke").length,
    0,
  );
  await button(root, "發布此修訂").onclick();
  assert.ok(root.querySelector('.studio-project-actions a[href="/urdash/kitchen"]'));
  assert.deepEqual(menu()[1], ["發布", "發布到 Lovelace", "Lovelace 卡片設定（YAML）", "複製儀表板路徑"]);
  const companion = root.querySelector('.studio-project-actions > a[href^="homeassistant:"]');
  assert.equal(companion.getAttribute("href"), "homeassistant://navigate/urdash/kitchen");
  assert.equal(companion.textContent, "在 Companion 開啟");
  assert.equal(root.querySelectorAll('a[href^="homeassistant:"]').length, 1);
  const count = calls.length;
  let native;
  companion.addEventListener("click", event => {
    native = !event.defaultPrevented;
    event.preventDefault(); // stop at the OS handoff in this fixture
  });
  companion.click();
  assert.ok(native);
  assert.match(root.querySelector(".studio-notice").textContent, /若未開啟 App/);
  const copyPath = button(root, "複製儀表板路徑");
  const fallback = root.querySelector('[aria-label="儀表板路徑"]');
  const previous = Object.getOwnPropertyDescriptor(navigator, "clipboard");
  const copied = [];
  try {
    Object.defineProperty(navigator, "clipboard", { configurable: true, value: undefined });
    await copyPath.onclick();
    assert.equal(fallback.hidden, false);
    assert.equal(fallback.readOnly, true);
    assert.equal(fallback.value, "/urdash/kitchen");
    assert.equal(fallback.selectionStart, 0);
    assert.equal(fallback.selectionEnd, fallback.value.length);
    Object.defineProperty(navigator, "clipboard", { configurable: true, value: {writeText: text => copied.push(text)} });
    await copyPath.onclick();
    assert.deepEqual(copied, ["/urdash/kitchen"]);
    assert.equal(fallback.hidden, true);
  } finally {
    if (previous) Object.defineProperty(navigator, "clipboard", previous);
    else delete navigator.clipboard;
  }
  assert.equal(calls.length, count);
  assert.ok(root.querySelector(".lovelace-guide").open);
  const command = calls.find((c) => c.type === "urdash/publication/publish");
  assert.equal(command.expectedVersion, 2);
  assert.equal(command.revisionId, "r1");
  assert.ok(command.operationId);
  assert.equal(closed, 1);
  const refinement = [...root.querySelectorAll("details")].find((item) =>
    item.textContent.startsWith("修訂草稿"),
  );
  const target = refinement.querySelector("select");
  const light = [...target.options].find(
    (item) => item.textContent === "Main light",
  );
  target.value = light.value;
  refinement.querySelector("textarea").value = "Rename this control";
  await button(refinement, "生成修訂").onclick();
  const request = calls
    .filter((call) => call.type === "urdash/generation/start")
    .at(-1);
  assert.equal(request.baseRevisionId, "r1");
  assert.equal(request.generateAnimations, undefined);
  assert.equal(request.nodeId, light.value.slice("node:".length));
  assert.equal(request.brief, "Rename this control");
  await button(root, "比較修訂").onclick();
  assert.match(root.textContent, /變更：主題/);
  await button(root, "切換到選取的草稿").onclick();
  await button(root, "還原選取的發布版本").onclick();
  assert.equal(
    calls.find((call) => call.type === "urdash/revisions/checkout").revisionId,
    "r1",
  );
  assert.ok(
    calls.find((call) => call.type === "urdash/publication/restore")
      .operationId,
  );
  const full = [...root.querySelectorAll("details")].find(item => item.textContent.startsWith("修訂草稿"));
  const motionSetting = root.querySelector("[name=generateAnimations]");
  motionSetting.click();
  full.querySelector("textarea").value = "調整配色";
  const starts = [];
  panel.generate = async (...args) => starts.push(args[2]);
  await button(full, "生成修訂").onclick();
  await button(root, "再次生成").onclick();
  assert.deepEqual(starts.map(request => request.generateAnimations), [motionSetting.checked, motionSetting.checked]);
  panel.remove();
  assert.equal(closed, 5);
});

test("workspace finds existing projects and recovers from generation failures without a second project", async (t) => {
  const calls = [];
  let job = 0;
  const panel = document.createElement("urdash-panel");
  panel.hass = {
    connection: {},
    callWS: async (msg) => {
      calls.push(msg);
      switch (msg.type) {
        case "urdash/projects/list":
          return [
            { id: "kitchen", title: "Kitchen", owner: true },
            { id: "energy", title: "Energy", owner: false, published: "live" },
          ];
        case "urdash/capabilities/list":
          return { "light.kitchen": { label: "Kitchen light" } };
        case "urdash/projects/get":
          return { id: "kitchen", owner: true, title: "Kitchen", brief: "Lights", version: 2,
            scope: ["light.kitchen"], viewers: [], draft: null, diagnostics: [] };
        case "urdash/revisions/list":
          return [];
        case "urdash/generation/provider":
          return { name: "openai" };
        case "urdash/generation/start":
          return { jobId: String(++job) };
        case "urdash/generation/status":
          return job === 1 ? {status:"failed",diagnostic:{code:"generation_timeout",message:"The provider timed out."}} : {status:"canceled"};
        default: assert.fail(msg.type);
      }
    },
  };
  document.body.append(panel);
  t.after(() => panel.remove());
  await new Promise(resolve => setImmediate(resolve));
  const root = panel.shadowRoot;
  const input = root.querySelector('[aria-label="搜尋專案"]');
  input.value = "kit";
  input.dispatchEvent(new window.Event("input"));
  assert.equal(root.querySelectorAll(".studio-project:not([hidden])").length,1);
  input.value = "missing";
  input.dispatchEvent(new window.Event("input"));
  assert.match(root.querySelector(".studio-library [role=status]").textContent,/沒有符合的專案/);
  await panel.edit("kitchen");
  assert.match(root.querySelector(".studio-preview-empty").textContent,/尚無草稿/);
  assert.equal(root.querySelectorAll("[name=generateAnimations]").length, 1);
  assert.equal(root.querySelector(".project-group").children[1].querySelector("input").name, "generateAnimations");
  assert.deepEqual([...root.querySelectorAll('[aria-labelledby="project-advanced"] > details > summary')]
    .map(summary => summary.textContent), ["儀表板照片", "分享給檢視者"]);
  await button(root, "再次生成").onclick();
  assert.match(root.querySelector('.studio-notice[data-tone="error"]').textContent,/生成逾時/);
  await button(root, "重新生成").onclick();
  assert.match(root.querySelector(".studio-notice").textContent,/已取消生成/);
  assert.equal(calls.filter(c => c.type === "urdash/generation/start").length,2);
  assert.equal(calls.filter(c => c.type === "urdash/projects/create").length,0);
});

test("reference upload previews, removes, and submits an image-only generation", async (t) => {
  const revoked = [];
  t.mock.method(URL, "createObjectURL", () => "blob:reference-test");
  t.mock.method(URL, "revokeObjectURL", (url) => revoked.push(url));
  const original = globalThis.FormData;
  globalThis.FormData = window.FormData;
  t.after(() => { globalThis.FormData = original; });
  const panel = document.createElement("urdash-panel");
  const uploads = [];
  panel.hass = {
    connection: {},
    locale: { language: "zh-Hant" },
    callWS: async (msg) => {
      switch (msg.type) {
        case "urdash/projects/list":
        case "urdash/revisions/list":
          return [];
        case "urdash/capabilities/list":
          return { "light.kitchen": { label: "Kitchen light" } };
        case "urdash/projects/get":
          return { id: "reference", owner: true, title: "Reference", brief: "", version: 2,
            scope: ["light.kitchen"], viewers: [], draft: null, diagnostics: [] };
        case "urdash/generation/provider":
          return { name: "openai" };
        case "urdash/generation/status":
          assert.equal(msg.jobId, "image-job");
          return { status: "failed", diagnostic: { code: "generation_timeout", message: "The provider timed out." } };
        default: assert.fail(msg.type);
      }
    },
    fetchWithAuth: async (url, options) => {
      assert.equal(url, "/api/urdash/reference-generation");
      assert.equal(options.method, "POST");
      uploads.push({ request: JSON.parse(options.body.get("request")), file: options.body.get("image") });
      return {ok: true, json: async () => ({projectId: "reference",jobId: "image-job"})};
    },
  };
  document.body.append(panel);
  t.after(() => panel.remove());
  await new Promise(resolve => setImmediate(resolve));
  const root = panel.shadowRoot;
  const form = root.querySelector("form");
  const picker = form.querySelector(".studio-reference");
  const native = picker.querySelector('input[type="file"]');
  const select = picker.querySelector(".studio-reference-drop");
  assert.ok(native.hidden);
  assert.equal(select.type, "button");
  assert.equal(select.getAttribute("aria-label"), "選擇圖片");
  for (const file of ["panel.css", "studio.css"]) {
    const style = document.createElement("style");
    style.textContent = await readFile(new URL(file, assets), "utf8");
    root.append(style);
  }
  const dropStyle = window.getComputedStyle(select);
  assert.equal(dropStyle.flexWrap, "wrap");
  assert.equal(dropStyle.minHeight, "44px");
  assert.equal(dropStyle.gap, "12px");
  assert.equal(dropStyle.width, "100%");
  const activatePicker = t.mock.method(native, "click", () => {});
  select.focus();
  assert.equal(root.activeElement, select);
  select.click();
  assert.equal(activatePicker.mock.callCount(), 1);

  const drop = file => picker.ondrop({preventDefault() {}, dataTransfer: {files: [file]}});
  let overPrevented = false;
  picker.ondragover({preventDefault() { overPrevented = true; }, dataTransfer: {types: ["Files"]}});
  assert.ok(overPrevented);
  assert.ok(picker.classList.contains("studio-drop-active"));
  const invalid = new window.File(["x"], "malformed.svg", {type: "image/svg+xml"});
  const valid = new window.File(["bytes"], "reference.jpg", {type: "image/jpeg"});
  drop(invalid);
  assert.ok(!picker.classList.contains("studio-drop-active"));
  assert.match(picker.querySelector("[role=alert]").textContent, /JPEG、PNG 或 WebP/);
  Object.defineProperty(native, "files", { value: [valid] });
  native.onchange();
  assert.equal(select.getAttribute("aria-label"), "更換圖片");
  assert.equal(picker.querySelector("[role=status]").textContent, "已選擇參考圖。");
  assert.equal(picker.querySelector("img").getAttribute("src"), "blob:reference-test");
  button(picker, "移除").click();
  assert.equal(root.activeElement, select);
  assert.equal(select.getAttribute("aria-label"), "選擇圖片");
  assert.ok(picker.querySelector(".studio-reference-preview").hidden);
  assert.deepEqual(revoked, ["blob:reference-test"]);
  drop(valid);
  form.querySelector("input").value = "Reference";
  form.querySelector(".studio-entity input[type=checkbox]").click();
  await form.onsubmit({preventDefault() {}});
  assert.equal(uploads.length,1);
  assert.deepEqual(uploads[0].request, {title:"Reference",brief:"",scope:["light.kitchen"],locale:"zh-Hant",generateAnimations:true});
  assert.equal(uploads[0].file.name,"reference.jpg");
  assert.deepEqual(revoked, ["blob:reference-test","blob:reference-test"]);
  assert.match(root.querySelector(".studio-notice").textContent, /請重新選擇參考圖/);
  root.querySelector("[name=generateAnimations]").click();
  root.querySelector(".studio-reference").ondrop({preventDefault() {}, dataTransfer: {files: [valid]}});
  await button(root, "使用參考圖生成").onclick();
  assert.equal(uploads[1].request.generateAnimations, false);
});
test("water and utility meters update together and signed flow changes direction", () => {
  const host = document.createElement("section");
  const view = new Dashboard(host, spec, assert.fail, assert.fail, true, "en");
  const event = snapshot();
  const [reading] = Object.keys(event.values);
  event.document.views[0].root.children = [
    {
      id: "tank",
      type: "meter",
      label: "Oil tank",
      shape: "tank",
      min: 0,
      max: 100,
      bindingId: reading,
    },
    {
      id: "bar",
      type: "meter",
      label: "Oil bar",
      shape: "bar",
      min: 0,
      max: 100,
      bindingId: reading,
    },
    {
      id: "power",
      type: "flow",
      label: "Power",
      width: 100,
      height: 60,
      vertices: [
        { id: "grid", label: "Grid", x: 15, y: 30,
          readings:[{bindingId:"gross", label:"Import", unit:"W"}] },
        { id: "home", label: "Home", x: 85, y: 30 },
      ],
      connections: [
        {
          from: "grid",
          to: "home",
          bindingId: "power",
          positiveDirection: "forward",
        },
      ],
    },
  ];
  event.values[reading] = { status: "ready", value: 36, unit: "%" };
  event.values.gross = {status:"ready",value:0.16,unit:"kW"};
  event.values.power = { status: "ready", value: 12, unit: "W" };
  view.event(event);
  assert.match(host.textContent, /Grid → Home · 12 W/);
  assert.match(host.textContent, /Grid · Import · 160 W/);
  assert.deepEqual(
    [...host.querySelectorAll(".meter-track")].map((e) =>
      e.style.getPropertyValue("--fraction"),
    ),
    ["36%", "36%"],
  );
  view.event({
    kind: "update",
    revisionId: "r1",
    values: {
      [reading]: { status: "ready", value: 60, unit: "%" },
      power: { status: "ready", value: -4, unit: "W" },
    },
  });
  assert.match(host.textContent, /Home → Grid · 4 W/);
  assert.match(host.textContent, /Grid · Import · 160 W/);
  view.event({kind:"update", revisionId:"r1",values:{gross:{status:"unavailable"}}});
  assert.match(host.textContent, /Grid · Import · —/);
  assert.match(host.textContent, /Home → Grid · 4 W/);
  assert.deepEqual(
    [...host.querySelectorAll(".meter-track")].map((e) =>
      e.style.getPropertyValue("--fraction"),
    ),
    ["60%", "60%"],
  );
  view.event({
    kind: "update",
    revisionId: "r1",
    values: {
      [reading]: { status: "unavailable" },
      power: { status: "ready", value: 0, unit: "W" },
    },
  });
  assert.equal(
    host.querySelector(".flow-connection").getAttribute("marker-end"),
    null,
  );
  assert.match(host.textContent, /Idle/);
  assert.deepEqual(
    [...host.querySelectorAll(".meter-track")].map((e) =>
      e.style.getPropertyValue("--fraction"),
    ),
    ["0%", "0%"],
  );
  view.dispose();
});

test("chart renders gaps and text, and weather chooses the phase-specific local asset", async () => {
  const host = document.createElement("section");
  const points = [3, null, 5].map((value, index) => ({
    time: new Date(index * 3600000).toISOString(),
    end: new Date((index + 1) * 3600000).toISOString(),
    value,
  }));
  const view = new Dashboard(
    host,
    spec,
    assert.fail,
    assert.fail,
    true,
    "en",
    async () => ({ points, unit: "°C", timeZone: "UTC" }),
  );
  const event = snapshot();
  const night = {
    type: "vector",
    width: 10,
    height: 10,
    layers: [
      {
        id: "sky",
        shapes: [{ kind: "circle", cx: 5, cy: 5, r: 2, fill: "#123456" }],
      },
    ],
  };
  event.document.assets = { night };
  event.document.views[0].root.children = [
    {
      id: "chart",
      type: "chart",
      label: "Temperature history",
      bindingId: "history",
      shape: "sparkline",
      thresholds: [{ atLeast: 5, color: "#224488", label: "Warm band" }],
    },
    {
      id: "icon",
      type: "icon",
      bindingId: "condition",
      variants: [
        { condition: "clear-night", phase: "night", assetId: "night" },
      ],
    },
  ];
  event.values.condition = { status: "ready", value: "clear-night" };
  view.event(event);
  await Promise.resolve();
  assert.equal(host.querySelectorAll(".chart-line").length, 2);
  assert.match(host.textContent, /Missing/);
  assert.match(host.textContent, /5 °C · Warm band/);
  assert.equal(
    host.querySelector(".dashboard-icon").getAttribute("aria-label"),
    "Clear night",
  );
  assert.equal(
    host.querySelector(".dashboard-icon circle").getAttribute("fill"),
    "#123456",
  );
  view.event({
    kind: "update",
    revisionId: "r1",
    values: { condition: { status: "unavailable" } },
  });
  assert.equal(host.querySelector(".dashboard-icon svg"), null);
  assert.equal(
    host.querySelector(".dashboard-icon").getAttribute("aria-label"),
    "Weather unavailable",
  );
  view.dispose();
});

test("switching tabs during a pending action retains its original target", async () => {
  const host = document.createElement("section"),
    calls = [];
  let finish;
  const call = new Promise((resolve) => {
    finish = resolve;
  });
  const view = new Dashboard(
    host,
    spec,
    (...args) => {
      calls.push(args);
      return call;
    },
    () => {},
    false,
    "en",
  );
  const event = snapshot();
  const panels = ["room_one", "room_two"].map((id) => ({
    id,
    label: id,
    root: {
      id: "button_" + id,
      type: "button",
      label: "Activate " + id,
      actionId: id,
    },
  }));
  event.document.views[0].root.children = [
    { id: "rooms", type: "tabs", label: "Rooms", panels },
  ];
  event.controls = { room_one: { enabled: true }, room_two: { enabled: true } };
  view.event(event);
  const switchTo = host.querySelectorAll("[role=tab]")[1];
  const first = button(host, "Activate room_one");
  const sending = first.onclick();
  assert.equal(first.getAttribute("aria-busy"), "true");
  switchTo.click();
  assert.equal(switchTo.getAttribute("aria-selected"), "true");
  assert.equal(first.closest("[role=tabpanel]").hidden, true);
  finish();
  await sending;
  assert.deepEqual(calls, [["r1", "room_one", null]]);
  view.dispose();
});

test("layout spans and surfaces follow active profile without replacing focused nodes", () => {
  const host = document.createElement("section");
  document.body.append(host);
  const dashboard = new Dashboard(
    host,
    spec,
    assert.fail,
    assert.fail,
    true,
    "en",
  );
  const event = snapshot();
  const root = event.document.views[0].root;
  root.responsive.desktop = { columns: 16 };
  root.children.push({
    id: "rail",
    type: "layer",
    anchor: "top",
    children: [],
    responsive: {
      desktop: {
        placement: { column: 2, columns: 8, rows: 2 },
        surface: { radius: 12 },
      },
      phone: { anchor: "bottom" },
    },
  });
  dashboard.event(event);
  const nav = button(host, "Lighting");
  nav.focus();
  const layer = host.querySelector(".layer");
  dashboard.resize(1200);
  assert.match(
    host.querySelector(".grid").style.gridTemplateColumns,
    /repeat\(16,/,
  );
  assert.equal(layer.style.gridColumn, "2 / span 8");
  assert.equal(layer.style.borderRadius, "12px");
  assert.equal(layer.dataset.anchor, "top");
  dashboard.resize(390);
  assert.equal(layer.style.gridColumn, "");
  assert.equal(layer.style.borderRadius, "");
  assert.equal(layer.dataset.anchor, "bottom");
  assert.equal(document.activeElement, nav);
  dashboard.dispose();
  host.remove();
});

test("Boolean styling preserves the accessible switch state and clears when unavailable", () => {
  const host = document.createElement("section");
  const dashboard = new Dashboard(
    host,
    spec,
    assert.fail,
    assert.fail,
    true,
    "de",
  );
  const event = snapshot();
  const light = event.document.views[1].root.children.find(
    (node) => node.type === "switch",
  );
  light.stateStyle = {
    default: { text: "AN", fill: "#226622" },
    rules: [{ equals: false, text: "AUS", fill: "#226622" }],
  };
  dashboard.event(event);
  button(host, "Lighting").click();
  const control = host.querySelector('[role="switch"]');
  const tile = control.closest(".tile");
  assert.equal(control.checked, false);
  assert.match(tile.textContent, /AUS/);
  assert.equal(tile.style.getPropertyValue("--state-fill"), "#226622");
  dashboard.event({
    kind: "update",
    revisionId: "r1",
    values: { [light.bindingId]: { status: "unavailable" } },
  });
  assert.equal(control.disabled, true);
  assert.match(tile.textContent, /Unavailable/);
  assert.equal(tile.style.getPropertyValue("--state-fill"), "");
  dashboard.dispose();
});

test("weather tracks retain their node on unrelated updates, switch variants, and clear immediately for reduced motion", (t) => {
  const previous = new Map();
  const callbacks = new Map();
  let frameNumber = 0;
  let intersection;
  let documentHidden = true;
  const previousHidden = Object.getOwnPropertyDescriptor(document, "hidden");
  Object.defineProperty(document, "hidden", {
    configurable: true,
    get: () => documentHidden,
  });
  const preference = new window.EventTarget();
  preference.matches = false;
  for (const [key, replacement] of Object.entries({
    matchMedia: () => preference,
    IntersectionObserver: class {
      constructor(callback) {
        intersection = callback;
      }
      observe() {}
      disconnect() {}
    },
    requestAnimationFrame: (fn) => {
      callbacks.set(++frameNumber, fn);
      return frameNumber;
    },
    cancelAnimationFrame: (id) => {
      callbacks.delete(id);
    },
  })) {
    previous.set(key, globalThis[key]);
    globalThis[key] = replacement;
  }
  t.after(() => {
    if (previousHidden)
      Object.defineProperty(document, "hidden", previousHidden);
    else delete document.hidden;
    for (const [key, value] of previous) {
      if (value === undefined) delete globalThis[key];
      else globalThis[key] = value;
    }
  });
  function tick() {
    const frames = [...callbacks.values()];
    callbacks.clear();
    for (const callback of frames) callback();
  }
  const host = document.createElement("section");
  const dashboard = new Dashboard(
    host,
    spec,
    assert.fail,
    assert.fail,
    true,
    "en",
  );
  const event = snapshot();
  const artwork = (travel, fill) => ({
    type: "vector",
    width: 20,
    height: 20,
    layers: [
      {
        id: "particles",
        shapes: [{ kind: "circle", cx: 5, cy: 5, r: 2, fill }],
      },
    ],
    animations: [
      {
        layerId: "particles",
        property: "translate",
        from: [0, 0],
        to: [0, travel],
        durationMs: 1200,
        repeat: "loop",
      },
    ],
  });
  event.document.assets = {
    rain: artwork(6, "#224455"),
    snow: artwork(3, "#ddeeff"),
  };
  event.document.views[0].root.children.push({
    type: "icon",
    id: "weather",
    label: "Weather",
    bindingId: "condition",
    variants: [
      { condition: "rainy", assetId: "rain" },
      { condition: "snowy", assetId: "snow" },
    ],
  });
  event.values.condition = { status: "ready", value: "rainy" };
  dashboard.event(event);
  const art = host.querySelector(".dashboard-icon");
  assert.equal(callbacks.size, 0);
  intersection([{ isIntersecting: true }]);
  assert.equal(callbacks.size, 0);
  const drawing = art.querySelector("svg");
  let paused = 0,
    resumed = 0;
  drawing.pauseAnimations = () => paused++;
  drawing.unpauseAnimations = () => resumed++;
  documentHidden = false;
  document.dispatchEvent(new window.Event("visibilitychange"));
  tick();
  const track = [...art.querySelectorAll("[attributeName]")][0];
  assert.equal(track.getAttribute("to"), "0 6");
  documentHidden = true;
  document.dispatchEvent(new window.Event("visibilitychange"));
  assert.equal(paused, 1);
  intersection([{ isIntersecting: false }]);
  documentHidden = false;
  document.dispatchEvent(new window.Event("visibilitychange"));
  assert.equal(resumed, 1);
  intersection([{ isIntersecting: true }]);
  assert.equal(resumed, 2);
  assert.equal(art.querySelector("[attributeName]"), track);
  const value = (values) =>
    dashboard.event({ kind: "update", revisionId: "r1", values });
  value({ anything: { status: "ready", value: 25 } });
  assert.equal(art.querySelector("[attributeName]"), track);
  const select = host.querySelector(
    'select[aria-label="Weather artwork preview"]',
  );
  select.value = "1";
  select.onchange();
  tick();
  assert.equal(art.getAttribute("aria-label"), "Snowy");
  assert.equal(art.querySelector("[attributeName]").getAttribute("to"), "0 3");
  assert.doesNotMatch(host.textContent, /Pause animations|暫停動畫/);
  dashboard.event({kind: "motion", animations: false});
  assert.equal(art.querySelector("[attributeName]"), null);
  assert.equal(art.getAttribute("aria-label"), "Snowy");
  dashboard.event({kind: "motion", animations: true});
  tick();
  assert.ok(art.querySelector("[attributeName]"));
  preference.matches = true;
  preference.dispatchEvent(new window.Event("change"));
  assert.equal(art.querySelector("[attributeName]"), null);
  assert.equal(art.getAttribute("aria-label"), "Snowy");
  select.value = "";
  select.onchange();
  assert.equal(art.getAttribute("aria-label"), "Rainy");
  assert.equal(art.querySelector("[attributeName]"), null);
  dashboard.dispose();
  assert.equal(art.children.length, 0);
  assert.equal(callbacks.size, 0);
});

test("photo keeps its aspect ratio without access and authorized object URLs are revoked", async (t) => {
  const host = document.createElement("section");
  const revoked = [];
  t.mock.method(URL, "createObjectURL", () => "blob:approved");
  t.mock.method(URL, "revokeObjectURL", (url) => revoked.push(url));
  let grant = false;
  const dashboard = new Dashboard(
    host,
    spec,
    assert.fail,
    assert.fail,
    true,
    "en",
    undefined,
    undefined,
    async () => {
      if (!grant) throw new Error("Unavailable");
      return new Blob(["fixture"]);
    },
  );
  const event = snapshot();
  event.document.assets = {
    approved: { type: "image", width: 400, height: 300 },
  };
  event.document.views[0].root.children.push({
    id: "photo",
    type: "image",
    assetId: "approved",
    fit: "cover",
    alt: "Entry photo",
    focalPoint: [20, 30],
    responsive: { desktop: { placement: { aspectRatio: "1 / 1" } } },
  });
  dashboard.event(event);
  dashboard.resize(1280);
  await Promise.resolve();
  assert.match(host.textContent, /Image unavailable/);
  assert.equal(host.querySelector("figure").hasAttribute("aria-busy"), false);
  const frame = host.querySelector("figure");
  assert.equal(frame.style.getPropertyValue("--asset-aspect-ratio"), "400 / 300");
  assert.equal(frame.style.aspectRatio, "1 / 1");
  assert.equal(frame.style.maxHeight, "none");
  dashboard.resize(390);
  assert.equal(frame.style.aspectRatio, "");
  assert.equal(frame.style.maxHeight, "");
  assert.equal(frame.style.getPropertyValue("--asset-aspect-ratio"), "400 / 300");
  grant = true;
  dashboard.event(event);
  await Promise.resolve();
  const image = host.querySelector("img");
  assert.equal(image.alt, "Entry photo");
  assert.equal(image.style.objectPosition, "20% 30%");
  assert.equal(image.getAttribute("src"), "blob:approved");
  assert.equal(image.parentElement.getAttribute("aria-busy"), "true");
  image.onload();
  assert.equal(image.parentElement.hasAttribute("aria-busy"), false);
  image.onerror();
  assert.match(host.textContent, /Image unavailable/);
  assert.equal(host.querySelector("figure").hasAttribute("aria-busy"), false);
  dashboard.dispose();
  assert.deepEqual(revoked, ["blob:approved"]);
});

test("native details recheck authorization and close after a permission-safe snapshot", async () => {
  const host = document.createElement("section");
  const native = [];
  let grant = true;
  const dashboard = new Dashboard(
    host,
    spec,
    assert.fail,
    () => {},
    false,
    "en",
    undefined,
    "Asia/Taipei",
    undefined,
    async (revision, binding) => {
      assert.equal(revision, "r1");
      assert.equal(binding, "entry");
      if (!grant) throw new Error("Not found");
      return { entityId: "camera.entry" };
    },
    (id) => native.push(id),
  );
  const event = snapshot();
  const root = event.document.views[0].root;
  root.children.push({
    type: "details",
    id: "entry",
    bindingId: "entry",
    label: "Entry camera",
  });
  event.values.entry = { status: "ready", value: "idle", unit: "" };
  dashboard.event(event);
  await button(host, "Open details").onclick();
  assert.deepEqual(native, ["camera.entry"]);
  button(host, "Lighting").click();
  assert.deepEqual(native, ["camera.entry", null]);
  button(host, "Overview").click();
  await button(host, "Open details").onclick();
  grant = false;
  await button(host, "Open details").onclick();
  assert.deepEqual(native, ["camera.entry", null, "camera.entry"]);
  delete event.values.entry;
  root.children.splice(-1, 1, {
    type: "text",
    id: "entry",
    text: "Unavailable",
  });
  dashboard.event(event);
  assert.deepEqual(native, ["camera.entry", null, "camera.entry", null]);
  assert.match(host.textContent, /Unavailable/);
  assert.doesNotMatch(host.textContent, /Entry camera/);
  dashboard.dispose();
});

test("moving a price across a threshold changes its bar, label and no adjacent bar", () => {
  const host = document.createElement("section");
  const values = [2, 5, 10];
  const render = () => {
    const points = values.map((value, index) => ({
      time: new Date(index * 3600000).toISOString(),
      end: new Date((index + 1) * 3600000).toISOString(),
      value,
    }));
    drawChart(
      host,
      {
        shape: "bars",
        thresholds: [{ atLeast: 6, color: "#ad3b20", label: "Peak" }],
      },
      { points, unit: "€/kWh", timeZone: "UTC" },
      "en",
    );
    return Array.from(host.querySelectorAll(".chart-bar"), (bar) => ({
      height: Number(bar.getAttribute("height")),
      color: bar.style.fill,
    }));
  };
  const from = render();
  values[1] = 7;
  const to = render();
  assert.deepEqual(to[0], from[0]);
  assert.deepEqual(to[2], from[2]);
  assert.ok(to[1].height > from[1].height);
  assert.notEqual(to[1].color, from[1].color);
  assert.match(host.textContent, /7 €\/kWh · Peak/);
});


test("a generated energy plot keeps axes, readable ticks and time zone on narrow screens", () => {
  const chart = { type: "chart", shape: "bars", axisLabels: true };
  const series = {
    status: "ready", unit: "kWh", timeZone: "Asia/Taipei",
    points: [
      { time: "2026-12-16T00:00:00Z", end: "2026-12-16T01:00:00Z", value: 1 },
      { time: "2026-12-16T01:00:00Z", end: "2026-12-16T02:00:00Z", value: 3 },
    ],
  };
  const host = document.createElement("div");
  drawChart(host, chart, series, "zh-Hant", {}, { composed: true, width: 640 });
  assert.equal(host.querySelectorAll(".chart-gridline").length, 4);
  assert.equal(host.querySelectorAll(".chart-axis-label").length, 9);
  assert.ok(host.querySelector(".chart-axis"));
  assert.match(host.querySelector("tbody").textContent, /kWh/);
  assert.deepEqual(Array.from(host.querySelectorAll("th"), th => th.textContent), ["時段", "讀值"]);
  drawChart(host, chart, series, "zh-Hant", {}, { composed: true, width: 240, resizeOnly: true });
  assert.deepEqual(Array.from(host.querySelectorAll(".chart-axis-label"), tick => tick.textContent),
    ["0", "1", "2", "3", "08:00", "09:00", "10:00"]);
  assert.equal(host.querySelectorAll(".chart-bar").length, 2);
});

test("generic weather badges keep their size and fall back for missing or broken vectors", async (t) => {
  const stylesheet = document.createElement("style");
  stylesheet.textContent = await readFile(new URL("panel.css", assets), "utf8");
  document.head.append(stylesheet);
  t.after(() => stylesheet.remove());
  const theme = {locale:"zh-Hant", accentColor:"#365c81", presentation:{
    canvas:{type:"solid",color:"#eff4fa"}, textColor:"#1c283a", mutedColor:"#3d5472",
    secondaryColor:"#345777", cardColor:"#ffffff", cardStyle:"solid",
  }};
  const weather = {
    type:"icon", id:"weather_art", label:"天氣圖示", bindingId:"condition",
    variants:[
      {condition:"rainy",assetId:"missing"},
      {condition:"snowy",assetId:"broken"},
      {condition:"sunny",assetId:"sun"},
    ],
  };
  const vector = (fill) => ({type:"vector",width:32,height:32,layers:[
    {id:"symbol",shapes:[{kind:"circle",cx:16,cy:16,r:10,fill}]},
  ]});
  for(const layout of ["console","garden","rooms"]) {
    const host=document.createElement("section");
    document.body.append(host);
    const board=new Dashboard(host,spec,assert.fail,assert.fail,true,"en");
    t.after(() => {board.dispose(); host.remove();});
    const event=snapshot();
    event.document.theme=theme;
    event.document.assets={broken:vector(null),sun:vector("#f0a000"),undefined:vector("#123456")};
    const view=event.document.views[0];
    view.composition={layout,statusIds:[]};
    view.root.children.push(weather);
    event.values.condition={status:"ready",value:"rainy"};
    board.event(event);
    const badge=host.querySelector(".dashboard-icon");
    const control=host.querySelector('[data-card-id="weather_art"] select');
    assert.ok(!badge.closest("[data-generated-card]"), layout);
    assert.equal(badge.dataset.iconSource,"bundled");
    assert.ok(badge.querySelector('[data-icon="rainCloud"] path'));
    assert.equal(badge.getAttribute("aria-label"),"下雨");

    for(const width of [1280,768,390]) {
      host.style.width=width+"px";
      board.resize(width);
      const css=window.getComputedStyle(badge);
      assert.equal(css.getPropertyValue("max-inline-size"),"56px");
      assert.equal(css.getPropertyValue("block-size"),"56px");
      assert.equal(css.getPropertyValue("max-block-size"),"56px");
    }

    control.value="1";
    control.dispatchEvent(new window.Event("change"));
    assert.equal(badge.dataset.iconSource,"bundled");
    assert.ok(badge.querySelector('[data-icon="snowCloud"] path'));
    control.value="2";
    control.dispatchEvent(new window.Event("change"));
    assert.equal(badge.dataset.iconSource,"vector");
    assert.ok(badge.querySelector("circle"));
    control.value="";
    control.dispatchEvent(new window.Event("change"));
    board.event({kind:"update", revisionId:"r1", values:{condition:{status:"unavailable"}}});
    assert.equal(badge.dataset.iconSource,"glyph");
    assert.equal(badge.textContent,"—");
    assert.equal(badge.getAttribute("aria-label"),"無法取得天氣");
  }
});

test("live transitions deduplicate, cancel on mute, and never replay skipped samples", async (t) => {
  const preference = new window.EventTarget();
  preference.matches = false;
  const media = globalThis.matchMedia;
  globalThis.matchMedia = () => preference;
  const host = document.createElement("section");
  document.body.append(host);
  const board = new Dashboard(host, spec, assert.fail, () => {}, false, "zh-Hant");
  t.after(() => {
    board.dispose();
    host.remove();
    if (media) globalThis.matchMedia = media;
    else delete globalThis.matchMedia;
  });
  const shot = snapshot();
  shot.document.theme.stateMotion = true;
  const node = shot.document.views[0].root.children[1];
  node.stateEffect = "reading";
  const send = (value) => board.event({kind:"update",revisionId:"r1",
    values:{[node.bindingId]:value === null ? {status:"unavailable"} : {status:"ready",value,unit:"°C"}}});
  board.event(shot);
  const reading = host.querySelector(".reading-value");
  const calls = [];
  const animate = reading.animate.bind(reading);
  reading.animate = (...params) => {
    const animation = animate(...params);
    calls.push(animation);
    return animation;
  };
  send(22.5);
  assert.equal(calls.length, 0);
  send(25);
  send(25);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].id, "urdash-reading");
  board.event({kind:"motion",animations:false});
  assert.equal(calls[0].playState, "idle");
  send(26);
  assert.match(reading.textContent, /26/);
  board.event({kind:"motion",animations:true});
  send(26);
  assert.equal(calls.length, 1);
  send(27);
  preference.matches = true;
  preference.dispatchEvent(new window.Event("change"));
  assert.equal(calls[1].playState, "idle");
  send(28);
  assert.equal(calls.length, 2);
  preference.matches = false;
  preference.dispatchEvent(new window.Event("change"));
  send(29);
  send(null);
  assert.equal(calls[2].playState,"idle");
  send(30);
  assert.equal(calls.length,3);
  send(31);
  board.showView("lighting");
  assert.equal(calls[3].playState,"idle");
  assert.equal(board.motion.running.size,0);
});

test("switches interpolate stable endpoints without pulsing, including preview and static designs", async (t) => {
  const host = document.createElement("section");
  document.body.append(host);
  const board = new Dashboard(host, spec, assert.fail, () => {}, true, "zh-Hant");
  t.after(() => { board.dispose(); host.remove(); });
  for (const effect of [undefined, "fade", "glow", "static"]) {
    const shot = snapshot();
    const enabled = effect !== "static";
    shot.document.theme.stateMotion = enabled;
    if (enabled && effect) shot.document.theme.switchEffect = effect;
    shot.document.defaultViewId = "lighting";
    if (enabled) shot.document.views[1].root.children[0].stateEffect = "light";
    board.event(shot);
    board.event({kind:"motion",animations:true});
    const power = host.querySelector('input[aria-label="Main light"]');
    const card = power.closest(".tile");
    assert.equal(card.dataset.switchState, "off");
    assert.equal(card.dataset.switchEffect, enabled && effect || "transition");
    assert.equal(card.hasAttribute("data-switch-easing"),false);
    for (const state of [true,false,true]) {
      power.checked = state;
      await power.onchange();
      assert.equal(power.checked,state);
      assert.equal(card.dataset.switchState, state ? "on" : "off");
      assert.equal(card.hasAttribute("data-switch-easing"),enabled);
      assert.equal(board.motion.running.size,0);
    }
    board.event({kind:"motion",animations:false});
    assert.ok(host.hasAttribute("data-motion-muted"));
    board.clear();
  }
});

test("an in-flight light command cannot bounce through a temporary state", async (t) => {
  const host = document.createElement("section");
  document.body.append(host);
  let accept;
  const board = new Dashboard(host, spec, () => new Promise(resolve => { accept = resolve; }), () => {}, false, "zh-Hant");
  t.after(() => { board.dispose(); host.remove(); });
  const shot = snapshot();
  shot.document.theme.stateMotion = true;
  shot.document.defaultViewId = "lighting";
  const node = shot.document.views[1].root.children[0];
  node.stateEffect = "light";
  board.event(shot);
  const input = host.querySelector('input[aria-label="Main light"]');
  const card = input.closest(".tile");
  const caption = card.querySelector(".reading-value");
  const before = caption.textContent;
  input.checked = true;
  const command = input.onchange();
  assert.equal(input.getAttribute("aria-busy"),"true");
  assert.equal(input.disabled,true);
  assert.equal(caption.textContent,before);
  assert.equal(card.dataset.switchState,"off");
  const report = reading => board.event({kind:"update",revisionId:"r1",values:{[node.bindingId]:reading}});
  report({status:"ready",value:true});
  assert.equal(card.dataset.switchState,"on");
  accept({});
  await command;
  assert.equal(input.getAttribute("aria-busy"),"false");
  assert.equal(card.dataset.switchState,"on");
  assert.equal(board.motion.running.size,0);
  report({status:"unavailable"});
  assert.ok(!card.hasAttribute("data-switch-state"));
  report({status:"ready",value:false});
  assert.ok(!card.hasAttribute("data-switch-easing"));
});
