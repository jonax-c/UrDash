import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import { Dashboard } from "../custom_components/urdash/frontend/dashboard.js";
import { drawChart } from "../custom_components/urdash/frontend/graphics.js";

const env = new Window();
globalThis.document = env.document;
globalThis.ResizeObserver = env.ResizeObserver;
const contract = JSON.parse(await readFile(new URL(
  "../custom_components/urdash/frontend/contract.json", import.meta.url,
)));
const reading = (value) => ({status: "ready", value});
const tick = () => new Promise(resolve => setImmediate(resolve));

function mount({rhythm, explicit = {}, nodes, values = {}, upcoming}) {
  const host = document.createElement("main");
  document.body.append(host);
  const actions = [];
  const board = new Dashboard(host, contract, (...args) => actions.push(args), () => {}, true, "en", undefined, "UTC");
  if (upcoming) board.fetchCountdown = upcoming;
  board.event({
    kind: "snapshot", revisionId: "first", controls: {toggle: {enabled: true}}, values,
    document: {
      schemaVersion: contract.version, title: "Home", defaultViewId: "main",
      theme: {
        accentColor: "#7259F5", colorScheme: "dark",
        presentation: {finish: "layered", cardStyle: "glass", canvas: {type: "solid", color: "#101828"},
          textColor: "#F0F0FF", mutedColor: "#D2DAEB", secondaryColor: "#D78BD6", cardColor: "#212738",
          ...(rhythm ? {defaults: "content-fit", rhythm} : {}), ...explicit},
      },
      views: [{
        id: "main", title: "Home with a long title that must wrap", composition: {layout: "console", heroId: "clock", statusIds: ["weatherReading"]},
        root: {id: "root", type: "grid", columns: 2, children: nodes},
      }],
    },
  });
  return {host, board, actions, close: () => {board.dispose(); host.remove();}};
}

test("content-fit chart defaults hide bar and featured Y axes and preserve explicit axes and grids", () => {
  const host = document.createElement("div");
  const node = {type: "chart", shape: "bars"};
  const points = [35, 41, 46].map((value, i) => ({
    value, time: new Date(Date.UTC(2026, 0, 1, i)).toISOString(),
    end: new Date(Date.UTC(2026, 0, 1, i + 1)).toISOString(),
  }));
  const series = {status: "ready", points, unit: "W", timeZone: "UTC"};
  const options = {contentFit: true, width: 540, composed: true};
  const yLabels = () => [...host.querySelectorAll(".chart-axis-label:not(.chart-time-label)")];
  drawChart(host, node, series, "en", {}, options);
  assert.equal(yLabels().length, 0);
  assert.equal(host.querySelectorAll(".chart-gridline").length, 0);
  assert.equal(host.querySelectorAll(".chart-time-label").length, 5);
  assert.match(host.querySelector("tbody").textContent, /41 W/);
  drawChart(host, {...node, gridlines: {horizontal: {ticks: 3, pattern: "dotted"}}}, series, "en", {}, options);
  assert.equal(yLabels().length, 0);
  assert.equal(host.querySelectorAll(".chart-gridline[stroke-dasharray]").length, 3);
  drawChart(host, {...node, axisLabels: true}, series, "en", {}, options);
  assert.ok(yLabels().length > 0);
  drawChart(host, {...node, shape: "line"}, series, "en", {}, {...options, featured: true});
  assert.equal(yLabels().length, 0);
  drawChart(host, {...node, shape: "line"}, series, "en", {}, options);
  assert.deepEqual(yLabels().map(label => label.textContent), ["35", "40", "45", "50"]);
});

test("summary and task compositions separate the title from different live regions, retaining switch behavior and explicit overrides", () => {
  const nodes = [
    {id: "clock", type: "clock", display: "time", label: "Clock"},
    {id: "conditionArt", type: "icon", bindingId: "conditions", label: "Cloud"},
    {id: "weatherReading", type: "value", bindingId: "conditions", label: "Weather", stateFormat: "condition"},
    {id: "light", type: "switch", bindingId: "power", actionId: "toggle", label: "Reading light", bundledIcon: "bulb"},
  ];
  const input = {nodes, values: {conditions: reading("cloudy"), power: reading(false)}};
  const task = mount({...input, rhythm: "tasks", explicit: {equalHeight: true, controlColor: "#CF578A"}});
  const summary = mount({...input, rhythm: "summary"});
  const legacy = mount(input);
  try {
    assert.equal(task.host.hasAttribute("data-equal-height"), true);
    assert.equal(summary.host.hasAttribute("data-equal-height"), false);
    assert.equal(task.host.style.getPropertyValue("--prompt-control"), "#CF578A");
    assert.equal(summary.host.style.getPropertyValue("--prompt-control"), "#7259F5");
    assert.equal(legacy.host.hasAttribute("data-content-fit"), false);
    assert.equal(summary.host.querySelector(".dashboard-lead-copy [data-card-id=weatherReading]")?.textContent, "Weathercloudy");
    assert.ok(task.host.querySelector(".dashboard-arrangement [data-card-id=weatherReading]"));
    assert.ok(task.host.querySelector(".dashboard-masthead [data-card-id=clock]"));
    assert.equal(task.host.querySelector(".dashboard-scene-frame, [data-card-id=conditionArt]"), null);
    assert.ok(legacy.host.querySelector(".dashboard-scene-frame"));
    for (const {board, host, actions} of [task, summary]) {
      for (const width of [1280, 390]) {
        board.resize(width);
        const control = host.querySelector('input[role="switch"]');
        assert.equal(control.checked, false);
        control.click();
        assert.equal(control.checked, true);
        assert.ok(host.querySelector(".composition-switch-info + .composition-switch"));
        control.click();
        assert.equal(control.checked, false);
      }
      assert.deepEqual(actions, []);
    }
  } finally {
    for (const board of [task, summary, legacy]) board.close();
  }
});

test("upcoming calendar never falls back to an already-started state and clears on revoked reads", async () => {
  let resolve;
  const mounted = mount({
    rhythm: "tasks",
    nodes: [{id: "calendar", type: "details", bindingId: "calendar", label: "Next event", nextEvent: true}],
    values: {calendar: reading("Ongoing private event")},
    upcoming: () => new Promise(done => {resolve = done;}),
  });
  try {
    const {host, board} = mounted;
    assert.match(host.textContent, /Loading/);
    assert.doesNotMatch(host.textContent, /Ongoing private event/);
    resolve({status: "ready", startsAt: new Date(Date.now() - 1000).toISOString(), title: "Started"});
    await tick();
    assert.match(host.textContent, /No upcoming event/);
    assert.doesNotMatch(host.textContent, /Started/);
    board.event({kind: "update", revisionId: "first", values: {calendar: reading("Another ongoing event")}});
    resolve({status: "ready", startsAt: new Date(Date.now() + 120000).toISOString(), title: "Future meeting"});
    await tick();
    assert.match(host.textContent, /Future meeting/);
    board.event({kind: "update", revisionId: "first", values: {calendar: {status: "unavailable"}}});
    assert.doesNotMatch(host.textContent, /Future meeting/);
    assert.match(host.textContent, /Unavailable/);
  } finally {
    mounted.close();
  }
});

test("published icon summaries render from the viewer-safe reading kind without exposing bindings", () => {
  const mounted = mount({
    rhythm: "summary",
    nodes: [
      {id: "weather", type: "icon", label: "Weather", bindingId: "weather", readingKind: "condition"},
      {id: "camera", type: "icon", label: "Entry camera", bindingId: "camera", readingKind: "camera_state"},
    ],
    values: {weather: reading("partlycloudy"), camera: reading("idle")},
  });
  try {
    assert.match(mounted.host.querySelector(".condition-summary").textContent, /partlycloudy/);
    assert.ok(mounted.host.querySelector('button[aria-label="Open Entry camera details"]'));
    assert.equal(mounted.board.doc.bindings, undefined);
  } finally {
    mounted.close();
  }
});
