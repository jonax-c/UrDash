import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import { Dashboard } from "../custom_components/urdash/frontend/dashboard.js";
import { greetingText, millisecondsToMidnight, watchCountdown } from "../custom_components/urdash/frontend/phase-two.js";

const contract = JSON.parse(await readFile(new URL(
  "../custom_components/urdash/frontend/contract.json", import.meta.url,
)));
const env = new Window();
for (const prop of ["document", "ResizeObserver"]) globalThis[prop] = env[prop];
const ready = (value, unit = "") => ({ status: "ready", value, unit });
const pause = () => new Promise((resolve) => setImmediate(resolve));

function mount(nodes, { preview = false, controls = {}, values = {}, configure = () => {}, theme = {} } = {}) {
  const host = document.createElement("section"), messages = [], calls = [];
  document.body.append(host);
  const board = new Dashboard(host, contract, (...args) => {
    calls.push(args);
    return { status: "accepted" };
  }, (message) => messages.push(message), preview, "en", undefined, "UTC");
  configure(board);
  const doc = {
    schemaVersion: 1, title: "Home", theme, defaultViewId: "main",
    views: [{ id: "main", title: "Home", root: { id: "mainRoot", type: "grid", columns: 1, children: nodes } }],
  };
  board.event({ kind: "snapshot", revisionId: "rev", document: doc, controls, values });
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
