import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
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
test("live patches preserve slider drag and discard events from other revisions", async () => {
  const host = document.createElement("section"),
    calls = [];
  document.body.append(host);
  const view = new Dashboard(
    host,
    spec,
    (...args) => calls.push(args),
    () => {},
    false,
    "en",
  );
  const event = snapshot();
  view.event(event);
  button(host, "Lighting").click();
  const slider = host.querySelector("[type=range]");
  const node = documentFixture.views[1].root.children.find(
    (n) => n.type === "slider",
  );
  slider.focus();
  slider.onpointerdown();
  slider.value = "35";
  view.event({
    kind: "update",
    revisionId: "r1",
    values: { [node.bindingId]: { status: "ready", value: 90, unit: "%" } },
  });
  assert.equal(host.querySelector("[type=range]"), slider);
  assert.equal(document.activeElement, slider);
  assert.equal(slider.value, "35");
  await slider.onchange();
  assert.deepEqual(calls, [["r1", node.actionId, 35]]);
  view.event({
    kind: "update",
    revisionId: "old",
    values: { [node.bindingId]: { status: "unavailable" } },
  });
  assert.equal(slider.disabled, false);
  view.event({
    kind: "update",
    revisionId: "r1",
    values: { [node.bindingId]: { status: "unavailable" } },
  });
  assert.equal(slider.disabled, true);
  view.dispose();
  host.remove();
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
    closed = 0;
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
          return { status: "completed" };
        case "urdash/projects/get":
          return {
            id: "kitchen",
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
  const form = root.querySelector("form");
  form.querySelector("input").value = "Kitchen";
  form.querySelector("textarea").value = "Show temperature and lights.";
  form.querySelector("[type=checkbox]").click();
  await form.onsubmit({ preventDefault() {} });
  assert.deepEqual(
    calls.find((c) => c.type === "urdash/projects/create").scope,
    ["light.kitchen"],
  );
  assert.match(root.textContent, /22.5 °C/);
  button(root, "Lighting").click();
  const power = root.querySelector("[role=switch]");
  power.checked = true;
  await power.onchange();
  assert.match(root.querySelector("[role=status]").textContent, /Simulated/);
  assert.equal(
    calls.filter((c) => c.type === "urdash/actions/invoke").length,
    0,
  );
  await button(root, "Publish revision").onclick();
  assert.equal(root.querySelector("a").getAttribute("href"), "/urdash/kitchen");
  const command = calls.find((c) => c.type === "urdash/publication/publish");
  assert.equal(command.expectedVersion, 2);
  assert.equal(command.revisionId, "r1");
  assert.ok(command.operationId);
  assert.equal(closed, 1);
  const refinement = [...root.querySelectorAll("details")].find((item) =>
    item.textContent.startsWith("Refine draft"),
  );
  const target = refinement.querySelector("select");
  const light = [...target.options].find(
    (item) => item.textContent === "Main light",
  );
  target.value = light.value;
  refinement.querySelector("textarea").value = "Rename this control";
  await button(refinement, "Generate refinement").onclick();
  const request = calls
    .filter((call) => call.type === "urdash/generation/start")
    .at(-1);
  assert.equal(request.baseRevisionId, "r1");
  assert.equal(request.nodeId, light.value.slice("node:".length));
  assert.equal(request.brief, "Rename this control");
  await button(root, "Compare revisions").onclick();
  assert.match(root.textContent, /Changed: theme/);
  await button(root, "Checkout selected draft").onclick();
  await button(root, "Restore selected publication").onclick();
  assert.equal(
    calls.find((call) => call.type === "urdash/revisions/checkout").revisionId,
    "r1",
  );
  assert.ok(
    calls.find((call) => call.type === "urdash/publication/restore")
      .operationId,
  );
  panel.remove();
  assert.equal(closed, 5);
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
        { id: "grid", label: "Grid", x: 15, y: 30 },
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
  event.values.power = { status: "ready", value: 12, unit: "W" };
  view.event(event);
  assert.match(host.textContent, /Grid → Home · 12 W/);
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
