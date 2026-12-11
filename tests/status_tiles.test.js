import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import { Dashboard } from "../custom_components/urdash/frontend/dashboard.js";

const assets = new URL("../custom_components/urdash/frontend/", import.meta.url);
const contract = JSON.parse(await readFile(new URL("contract.json", assets)));
const window = new Window();
for (const name of ["document", "ResizeObserver"]) globalThis[name] = window[name];

function mount(preview, invoke) {
  const notices = [];
  const host = document.createElement("section");
  document.body.append(host);
  const dashboard = new Dashboard(host, contract, invoke, (message) => notices.push(message), preview, "en");
  const icons = ["cloud", "humidity", "thermometer"];
  const readouts = icons.map((icon, index) => ({
    id: "reading" + index, type: "value", bindingId: "value" + index, label: icon,
    readout: { icon, digits: index === 0 ? 0 : 1, compactUnit: index !== 2, locale: "nl-NL" },
  }));
  const nodes = ["cake", "dog", "graduation", "shield", "washer", "ev"].map((icon, index) => ({
    id: "tile" + index, type: "switch", bindingId: "power" + index,
    label: icon, actionId: "action" + index,
    switchTile: { icon, onText: "Aan", offText: "Uit",
      ...(icon === "dog" && { captionBindingId: "minutes", captionUnit: "Minuten" }),
    },
  }));
  const ready = (value, unit = "") => ({ status: "ready", value, unit });
  const event = {
    kind: "snapshot", revisionId: "rev1",
    document: {
      schemaVersion: 1, title: "Fixture", defaultViewId: "main", theme: {},
      views: [{ id: "main", title: "Overview", root: { id: "root", type: "grid", columns: 1, children: [
        { id: "weather", type: "layer", appearance: "environmentReadouts", children: [
          { id: "heading", type: "text", headingLevel: 3, text: "Welkom" },
          { id: "weather_grid", type: "grid", columns: 3, children: readouts },
        ] },
        { id: "switch_grid", type: "grid", columns: 3, children: nodes },
      ] } }],
    },
    values: { value0: ready(0, "°C"), value1: ready(52, "%"), value2: ready(20.7, "°C"), minutes: ready(52, "min"),
      ...Object.fromEntries(nodes.map((node, index) => [node.bindingId, ready(index === 0 || index === 3)])) },
    controls: Object.fromEntries(nodes.map((node) => [node.actionId, { enabled: true }])),
  };
  dashboard.event(event);
  const update = (values) => dashboard.event({ kind: "update", revisionId: "rev1", values });
  const buttons = () => [...host.querySelectorAll(".dashboard-switch-tile")];
  return { host, dashboard, event, notices, ready, update, buttons };
}

test("three localized live readouts and six named switches keep the native focus order", async () => {
  const fixture = mount(false, () => assert.fail("No action expected"));
  const { host, dashboard, update, ready, buttons } = fixture;
  const reading = () => [...host.querySelectorAll(".environment-value")].map((out) => out.textContent);
  assert.deepEqual(reading(), ["0°C", "52,0%", "20,7 °C"]);
  const [first, dog] = buttons();
  assert.deepEqual(buttons().map((tile) => tile.localName), Array(6).fill("button"));
  assert.deepEqual(buttons().map((tile) => tile.tabIndex), Array(6).fill(0));
  assert.equal(dog.getAttribute("aria-label"), "dog");
  assert.equal(host.querySelector("#" + dog.getAttribute("aria-describedby")).textContent, "52 Minuten");
  assert.ok([...host.querySelectorAll("svg")].every((icon) => icon.getAttribute("aria-hidden") === "true"));
  first.focus();
  dashboard.resize(390);
  assert.equal(document.activeElement, first);
  assert.match(dog.parentElement.style.gridTemplateColumns, /^repeat\(3,/);
  update({ value1: ready(54, "%"), minutes: ready(53) });
  assert.deepEqual(reading(), ["0°C", "54,0%", "20,7 °C"]);
  assert.equal(dog.textContent, "53 Minuten");
  const css = await readFile(new URL("panel.css", assets), "utf8");
  assert.match(css, /\.dashboard-switch-tile:focus-visible\s*\{\s*outline: 3px solid/);
  dashboard.dispose();
  host.remove();
});

test("published native switch submits one target, retains focus and waits for HA state", async () => {
  let finish;
  const calls = [];
  const fixture = mount(false, (...args) => {
    calls.push(args);
    return new Promise((resolve) => { finish = resolve; });
  });
  const { host, dashboard, event, update, ready, buttons } = fixture;
  const [first, dog] = buttons();
  dog.focus();
  const operation = dog.onclick();
  await dog.onclick();
  assert.deepEqual(calls, [["rev1", "action1", true]]);
  assert.equal(dog.getAttribute("aria-busy"), "true");
  assert.equal(dog.getAttribute("aria-checked"), "false");
  update({ power1: ready(true) });
  assert.equal(dog.getAttribute("aria-checked"), "true");
  assert.equal(first.getAttribute("aria-checked"), "true");
  finish({ status: "accepted" });
  await operation;
  assert.equal(document.activeElement, dog);
  assert.equal(dog.getAttribute("aria-busy"), "false");
  update({ power1: { status: "unavailable" } });
  assert.equal(dog.disabled, true);
  assert.equal(dog.textContent, "Unavailable");
  delete event.document.views[0].root.children[1].children[1].actionId;
  dashboard.event(event);
  const readOnly = buttons()[1];
  assert.equal(readOnly.disabled, true);
  await readOnly.onclick();
  assert.equal(calls.length, 1);
  dashboard.dispose();
  host.remove();
});

test("preview simulates a state locally and real input resets it without any invoke", async () => {
  const fixture = mount(true, () => assert.fail("Preview must not invoke HA"));
  const { host, dashboard, update, ready, buttons, notices } = fixture;
  const [, dog] = buttons();
  await dog.onclick();
  assert.equal(dog.getAttribute("aria-checked"), "true");
  assert.equal(dog.textContent, "52 Minuten · Simulated");
  assert.equal(notices[0], "Simulated · dog → true");
  update({ minutes: ready(54) });
  assert.equal(dog.textContent, "54 Minuten · Simulated");
  update({ power1: ready(false) });
  assert.equal(dog.getAttribute("aria-checked"), "false");
  assert.equal(dog.textContent, "54 Minuten");
  dashboard.dispose();
  host.remove();
});
