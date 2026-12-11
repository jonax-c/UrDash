import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import {
  drawChart, meter, styleLabel,
} from "../custom_components/urdash/frontend/graphics.js";

const window = new Window();
globalThis.document = window.document;
const stops = [
  { offset: 0, color: "#23BF62" },
  { offset: 1, color: "#67CDE0", opacity: 0.12 },
];

function data(values, condition) {
  const hour = (index) => new Date(Date.UTC(2026, 0, 1, index)).toISOString();
  return {
    status: "ready", unit: "°C", timeZone: "UTC",
    points: values.map((value, index) => ({
      time: hour(index), end: hour(index + 1), value, condition,
    })),
  };
}
function render(node, values, condition) {
  const host = document.createElement("section");
  drawChart(host, node, data(values, condition), "en");
  return host;
}

test("U01 plots independent time and value tick lines and preserves baseline documents", () => {
  const host = render({ shape: "bars", gridlines: {
    horizontal: { ticks: 3, pattern: "dotted", width: 2, color: "#436568" },
    vertical: { ticks: 2, pattern: "dashed" },
  } }, [4, 9, -2]);
  const h = [...host.querySelectorAll("[data-axis=horizontal]")];
  const v = [...host.querySelectorAll("[data-axis=vertical]")];
  assert.deepEqual(h.map((line) => line.getAttribute("y1")), ["95", "53", "11"]);
  assert.deepEqual(v.map((line) => line.getAttribute("x1")), ["10", "310"]);
  assert.equal(h[0].getAttribute("stroke-dasharray"), "0 8");
  assert.equal(h[0].getAttribute("stroke-linecap"), "round");
  assert.equal(v[0].getAttribute("stroke-dasharray"), "4 3");
  assert.equal(h[0].getAttribute("stroke"), "#436568");
  assert.equal(host.querySelector("svg").firstElementChild, h[0]);
  assert.equal(render({ shape: "bars" }, [4]).querySelector(".chart-gridline"), null);
});

test("U02 labels a selected signed bar and prioritizes forecast annotation collisions", () => {
  const bars = render({ shape: "bars", annotations: [
    { select: "max", fill: "#123456" },
    { select: "min", position: "below" },
    { select: "index", index: 1 },
  ] }, [-4, null, 9]);
  assert.deepEqual([...bars.querySelectorAll(".chart-annotation")].map((node) =>
    [node.getAttribute("data-index"), node.textContent]), [["2", "9"], ["0", "-4"]]);
  const [top, bottom] = [...bars.querySelectorAll(".chart-annotation")].map((node) =>
    Number(node.getAttribute("transform").match(/ ([\d.]+)\)/)[1]));
  const valueEnd = Number(bars.querySelectorAll(".chart-bar")[1].getAttribute("y"));
  assert.ok(top + 14 < valueEnd);
  assert.ok(bottom > 90 && bottom + 14 <= 112);
  assert.match(bars.querySelector("tbody").textContent, /Missing/);

  const forecast = render({ shape: "line", annotations: [
    { select: "last", position: "right", content: "both", fill: "#234567", stack: "horizontal" },
    { select: "all", position: "right", content: "both" },
  ] }, Array(24).fill(22), "sunny");
  const badges = [...forecast.querySelectorAll(".chart-annotation")];
  assert.equal(badges[0].getAttribute("data-index"), "23");
  assert.ok(badges.length < 24);
  assert.equal(badges[0].querySelectorAll("text").length, 2);
  assert.match(forecast.querySelector("table").textContent, /22 °C · Sunny/);
  for (const badge of badges)
    assert.match(badge.getAttribute("transform"), /^translate\([\d.]+ [\d.]+\)$/);
});

test("U02 preserves legible forecast labels and the open data table during resize", () => {
  const host = document.createElement("section");
  document.body.append(host);
  const node = { shape: "line", annotations: [
    { select: "all", size: 11, unit: "degrees", content: "both" },
  ] };
  const series = data([22, null, 27, 25, 24, 23], "sunny");
  drawChart(host, node, series, "en", {}, { width: 320 });
  const details = host.querySelector("details");
  details.open = true;
  const summary = details.querySelector("summary");
  summary.focus();
  const wideGraph = host.querySelector("svg");
  drawChart(host, node, series, "en", {}, { width: 144, resizeOnly: true });

  assert.equal(host.querySelector("details"), details);
  assert.equal(details.open, true);
  assert.equal(document.activeElement, summary);
  const narrow = host.querySelector("svg");
  assert.notEqual(narrow, wideGraph);
  assert.ok(Number(narrow.getAttribute("viewBox").split(" ")[3]) > 112);
  const labels = [...narrow.querySelectorAll(".chart-annotation text")];
  assert.ok(labels.length >= 6);
  for (const label of labels)
    assert.ok(Number(label.getAttribute("font-size")) * (144 / 320) >= 11);
  assert.ok(labels.some((label) => label.textContent === "22°"));
  assert.match(details.textContent, /27 °C/);
  host.remove();
});

test("U03 U05 U06 keep curved runs bounded, mark endpoints and isolate the two paints", () => {
  const host = render({ shape: "area", interpolation: "smooth", strokeGradient: stops,
    areaFill: { baseline: "plotMin", direction: "down", opacity: 0.55, stops },
    markers: { start: { radius: 2 }, end: { radius: 4, outline: "#234567" } },
  }, [8, 20, null, 14, 11]);
  const runs = [...host.querySelectorAll(".chart-line")];
  assert.equal(runs.length, 2);
  const d = runs[0].getAttribute("d");
  assert.match(d, /^M40,95 C60,95 80,11 100,11$/);
  assert.match(runs[1].getAttribute("d"), /^M220,[\d.]+ C/);
  assert.equal(runs[0].style.stroke, runs[1].style.stroke);
  assert.equal(runs[0].style.strokeWidth, "3px");
  assert.equal(runs[0].getAttribute("vector-effect"), "non-scaling-stroke");
  const [stroke, fill] = host.querySelectorAll("linearGradient");
  assert.equal(stroke.getAttribute("gradientUnits"), "userSpaceOnUse");
  assert.equal(stroke.getAttribute("x2"), "310");
  assert.equal(fill.getAttribute("x2"), "10");
  const area = host.querySelector(".chart-area");
  assert.notEqual(area.style.fill, runs[0].style.stroke);
  assert.equal(area.style.opacity, "0.55");
  assert.match(area.getAttribute("d"), /L100,95 L40,95 Z$/);
  assert.deepEqual([...host.querySelectorAll(".chart-marker")].map((dot) =>
    [dot.getAttribute("data-endpoint"), dot.getAttribute("r")]), [["start", "2"], ["end", "4"]]);
  assert.match(host.querySelector("tbody").textContent, /Missing/);
});

test("U04 U07 U08 preserve heading text, clip shallow waves, track missing bars and step segments", async () => {
  const title = document.createElement("h3");
  title.textContent = "Small heading";
  styleLabel(title, { letterSpacing: 0.18, casing: "uppercase" });
  assert.equal(title.style.letterSpacing, "0.18em");
  assert.equal(title.style.textTransform, "uppercase");
  assert.equal(title.textContent, "Small heading");
  const activity = render({ shape: "bars", barTrack: { fillWidth: 0.5, trackWidth: 1, gap: 0.2 } }, [7, null, 9]);
  const tracks = [...activity.querySelectorAll(".chart-bar-track")];
  assert.equal(tracks.length, 3);
  assert.ok(tracks.every((track) => track.getAttribute("height") === "84" && track.getAttribute("width") === "80"));
  assert.equal(activity.querySelector(".chart-bar").getAttribute("width"), "50");
  assert.equal(activity.querySelectorAll(".chart-bar").length, 2);
  assert.equal(render({ shape: "bars", barTrack: {} }, [null, null]).querySelectorAll(".chart-bar-track").length, 2);

  const host = document.createElement("div");
  const liquid = meter(host, { shape: "liquidCircle", liquidSurface: { shape: "wave", amplitude: 3, wavelength: 60 } });
  const path = host.querySelector(".meter-liquid-wave path");
  liquid(0);
  assert.equal(path.getAttribute("d"), "");
  liquid(1);
  assert.equal(path.getAttribute("d"), "M0,0 H100 V100 H0 Z");
  liquid(0.5);
  const heights = [...path.getAttribute("d").matchAll(/,(\d+\.\d+)/g)].map(([, y]) => Number(y));
  assert.ok(Math.min(...heights) >= 47 && Math.max(...heights) <= 53);
  assert.ok(Math.min(...heights) < 48 && Math.max(...heights) > 52);

  const charge = meter(host, { shape: "segments", segments: 3,
    segmentStyle: { heights: [0.35, 0.6, 1], gap: 6, active: "#112233", inactive: "#CCCCCC" },
  });
  charge(0.7);
  const segments = host.querySelector("[data-stepped=true]");
  assert.equal(segments.style.gap, "6px");
  assert.deepEqual([...segments.children].map((segment) =>
    [segment.style.getPropertyValue("--segment-size"), segment.dataset.filled]),
  [["35%", "true"], ["60%", "true"], ["100%", "false"]]);
  const css = await readFile(new URL("../custom_components/urdash/frontend/panel.css", import.meta.url), "utf8");
  assert.match(css, /\[data-stepped="true"\] \{[^}]*align-items: end[^}]*height: 2.5rem/);
  assert.match(css, /\[data-stepped="true"\] i \{[^}]*flex: 0 1 0.75rem[^}]*border-radius: 0.5rem/);
  assert.match(css, /\.meter-track\s*\{[^}]*overflow: hidden/);
  assert.match(css, /\[data-shape="liquidCircle"\] \{\s*border-radius: 50%/);
});
