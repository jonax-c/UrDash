import assert from "node:assert/strict";
import { test } from "node:test";
import { Window } from "happy-dom";
import { calendarDays, energyTopology, energyValue, overviewList } from "../custom_components/urdash/frontend/energy-board.js";

const window = new Window();
globalThis.document = window.document;
const live = (value, unit = "W") => ({ status: "ready", value, unit });

test("001 topology keeps numeric bindings independent, scales units and reverses signed flow", () => {
  const values = { imported: live(1000), exported: live(200), battery: live(-500) };
  const listeners = {};
  const [svg, captions] = energyTopology({
    width: 100, height: 100,
    vertices: [
      { id: "a", label: "Net", x: 30, y: 30, readings: [
        { bindingId: "imported", label: "Afname", unit: "kW" },
        { bindingId: "exported", label: "Teruglevering", unit: "kW" },
      ] },
      { id: "b", label: "Batterij", x: 70, y: 70, readings: [
        { bindingId: "battery", label: "Batterij", unit: "kW", signed: true },
      ] },
    ],
    connections: [{ from: "a", to: "b", bindingId: "battery", positiveDirection: "forward" }],
  }, (id, listener) => (listeners[id] ??= []).push(listener), (id) => values[id]);
  const node = (key) => [...svg.querySelectorAll(`[data-vertex=${key}] text`)].map((part) => part.textContent);
  assert.deepEqual(node("a"), ["1 kW", "0,2 kW"]);
  assert.deepEqual(node("b"), ["-0,5 kW"]);
  assert.match(captions.textContent, /Batterij → Net/);
  values.battery = live(500);
  for (const listener of listeners.battery) listener();
  assert.match(captions.textContent, /Net → Batterij/);
  assert.deepEqual(node("a"), ["1 kW", "0,2 kW"]);
  assert.deepEqual(node("b"), ["+0,5 kW"]);
  assert.equal(energyValue(live(20, "kWh"), { unit: "kW" }), "—");
  assert.equal(energyValue(live(9400), { unit: "W", digits: 1 }), "9.400,0 W");
});

test("001 countdown uses local calendar days and calendar lists sort approved next events", () => {
  const now = new Date("2026-03-29T00:30:00+01:00");
  const next = new Date("2026-03-30T00:15:00+02:00");
  assert.equal(calendarDays(now, next, "Europe/Amsterdam"), 1);
  assert.equal(calendarDays(now, next, "UTC"), 1);
  const entries = { late: { ...live("Tweede"), startsAt: "2026-03-30T00:15:00+02:00" },
    first: { ...live("Eerste"), startsAt: "2026-03-29T12:00:00+02:00" } };
  const node = { label: "Agenda", locale: "nl-NL", items: ["late", "first"].map((bindingId) => ({ label: bindingId, bindingId })) };
  const { list, update } = overviewList({ ...node, display: "calendar" }, (id) => entries[id], "Europe/Amsterdam", () => now);
  update();
  assert.deepEqual([...list.children].map((row) => row.querySelector("span").textContent), ["12:00 Eerste", "00:15 Tweede"]);
  delete entries.first;
  update();
  assert.equal(list.children.length, 1);
  const countdown = overviewList({ ...node, display: "countdown" }, (id) => entries[id], "Europe/Amsterdam", () => now);
  countdown.update();
  assert.match(countdown.list.textContent, /over 1 dag/);
});
