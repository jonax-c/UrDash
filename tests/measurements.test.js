import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import { Dashboard } from "../custom_components/urdash/frontend/dashboard.js";
import { drawChart, selectSamples } from "../custom_components/urdash/frontend/graphics.js";
import { dailyItems } from "../custom_components/urdash/frontend/series-cards.js";

const contract = JSON.parse(await readFile(new URL("../custom_components/urdash/frontend/contract.json", import.meta.url)));
const env = new Window();
for (const name of ["document", "ResizeObserver"]) globalThis[name] = env[name];
const tick = () => new Promise((resolve) => setImmediate(resolve));
const ready = (value, unit) => ({ status: "ready", value, unit });

function setup(children, values, fetch, preview = true) {
  const host = document.createElement("div");
  document.body.append(host);
  const board = new Dashboard(host, contract, () => assert.fail("Read-only card called a device"),
    () => {}, preview, "en-US", fetch, "America/New_York");
  const snap = {
    kind: "snapshot", revisionId: "measurements",
    document: { schemaVersion: 1, title: "Measure", theme: {}, defaultViewId: "main",
      views: [{ id: "main", title: "Measure", root: { id: "grid", type: "grid", columns: 1, children }}] },
    values, controls: {},
  };
  board.event(snap);
  return { host, board, snap,
    update: (readings) => board.event({ kind: "update", revisionId: snap.revisionId, values: readings }),
    close: () => { board.dispose(); host.remove(); },
  };
}

test("F05 range precedence, conversion, revoke and zero versus missing", () => {
  const gauge = { id: "tank", type: "meter", label: "Water", bindingId: "water", shape: "liquidCircle",
    min: 0, fullScale: { bindingId: "range" }, liquidSurface: { shape: "wave" } };
  const fixture = setup([gauge], { water: ready(1200, "L"), range: ready(2, "m³") });
  const tile = fixture.host.querySelector(".tile");
  const path = () => tile.querySelector(".meter-liquid-wave path").getAttribute("d");
  assert.equal(tile.hasAttribute("data-scale-unavailable"), false);
  const before = path();
  fixture.update({ range: ready(1, "m³") });
  assert.match(tile.textContent, /1,200 L · Above scale/);
  assert.notEqual(path(), before);
  fixture.update({ range: { status: "unavailable" } });
  assert.equal(tile.getAttribute("data-scale-unavailable"), "");
  assert.match(tile.textContent, /1,200 L · Scale unavailable/);
  fixture.update({ water: ready(0, "L"), range: ready(1, "m³") });
  assert.equal(path(), "");
  assert.match(tile.textContent, /0 L/);
  fixture.update({ water: {status: "unavailable"} });
  assert.match(tile.textContent, /Unavailable/);
  fixture.close();

  const preferred = setup([{...gauge, fullScale: {
    target: {value: 2, unit: "kWh"}, bindingId: "range",
  }}], { water: ready(42, "L"), range: ready(100, "L") });
  assert.match(preferred.host.textContent, /42 L · Scale unavailable/);
  preferred.close();
});

test("F07 independent date slots retain missing values and zero across a DST day", () => {
  const series = { points: [
    { time: "2026-03-07T05:00:00Z", value: 10 },
    { time: "2026-03-09T04:00:00Z", value: 0 },
  ] };
  const options = { anchor: "seriesStart", offset: 0, count: 3, field: "value" };
  const children = dailyItems(options, series, "America/New_York");
  assert.deepEqual(children.map(({key, value}) => [key, value]), [
    ["2026-03-07", 10], ["2026-03-08", undefined], ["2026-03-09", 0],
  ]);
  const later = dailyItems({ ...options, anchor: "today", offset: 1, count: 1 }, series,
    "America/New_York", new Date("2026-03-08T15:00:00Z"));
  assert.equal(later[0].value, 0);
});

test("F07 renders independent buckets and ignores work after live and preview access changes", async (t) => {
  for (const preview of [true, false]) {
    const timeline = { status: "ready", unit: "%", timeZone: "America/New_York",
      points: [{time: "2026-03-08T05:00:00Z", value: 0}, {time: "2026-03-10T04:00:00Z", value: 25}] };
    const node = { id: "days", type: "seriesDay", label: "Daily activity", bindingId: "weekly",
      item: { anchor: "seriesStart", offset: 0, count: 3, field: "value", display: "meter", min: 0, max: 100 } };
    let finish;
    const fixture = setup([node], {weekly: {status: "loading"}}, () =>
      new Promise((resolve) => { finish = resolve; }), preview);
    t.after(fixture.close);
    finish(timeline);
    await tick();
    const items = [...fixture.host.querySelectorAll(".series-day")];
    assert.equal(items.length, 3);
    assert.match(items[0].textContent, /0 %/);
    assert.match(items[1].textContent, /Unavailable/);
    assert.equal(items[2].querySelector("meter").getAttribute("value"), "25");
    fixture.update({ weekly: {status: "loading", version: 2} });
    fixture.update({ weekly: {status: "unavailable"} });
    finish(timeline);
    await tick();
    assert.equal(fixture.host.querySelectorAll("meter").length, 0);
    fixture.close();
  }
});

test("F10 a usage card exposes partial coverage and clears on revocation", async () => {
  const node = { id: "usage", type: "periodUsage", label: "Daily usage", bindingId: "period" };
  const data = { status: "ready", value: 128.5, unit: "L", partial: true,
    timeZone: "America/New_York", asOf: "2026-11-01T19:01:00Z" };
  const fixture = setup([node], { period: {status: "loading"} }, async () => data);
  await tick();
  assert.match(fixture.host.textContent, /128\.5 L · Partial through/);
  fixture.update({ period: {status: "unavailable"} });
  assert.match(fixture.host.textContent, /Usage unavailable/);
  fixture.close();
});

test("F08 timestamps and intervals use original source slots despite gaps and viewport resize", () => {
  const start = Date.parse("2026-11-01T04:00:00Z");
  const points = [1, null, 9, 9].map((value, index) => ({
    time: new Date(start + index * 3600000).toISOString(),
    end: new Date(start + (index + 1) * 3600000).toISOString(),
    value,
  }));
  const samples = points.map((point, index) => ({point, index})).filter(({ point }) => point.value !== null);
  assert.equal(selectSamples(samples.toReversed(), {select: "max"})[0].index, 2);
  assert.deepEqual(selectSamples(samples, {select: "timestamp", timestamp: "2026-11-01T01:00:00-04:00"}), []);
  assert.equal(selectSamples(samples, {select: "timestamp", timestamp: "2026-11-01T01:00:00-05:00"})[0].index, 2);
  assert.deepEqual(selectSamples(samples, {select: "interval", interval: {from: points[1].time, to: points[3].time}}).map((sample) => sample.index), [2]);
  const host = document.createElement("div");
  const chart = { shape: "bars", annotations: [{ select: "timestamp", timestamp: "2026-11-01T01:30:00-05:00" }] };
  const series = { status: "ready", points, unit: "EUR/kWh", timeZone: "America/New_York", published: true };
  points.forEach((point, i) => { point.tariffPhase = i <= 1 ? "elapsed" : "upcoming"; });
  drawChart(host, chart, series, "en-US");
  assert.equal(host.querySelector(".chart-annotation").dataset.time, points[2].time);
  assert.equal(host.querySelectorAll("tbody tr").length, 4);
  assert.match(host.querySelectorAll("tbody tr")[1].textContent, /GMT-4.*Missing/);
  assert.match(host.querySelectorAll("tbody tr")[2].textContent, /GMT-5.*Published upcoming tariff/);
  drawChart(host, chart, series, "en-US", {}, {width: 120, resizeOnly: true});
  assert.equal(host.querySelector(".chart-annotation").dataset.time, points[2].time);
  assert.equal(host.querySelectorAll("tbody tr").length, 4);
});

test("reading adjustments preserve live percentages and reveal missing data on hidden secondary readings", async t=>{
  const fixture=setup([
    {id:"load",type:"value",label:"負載",bindingId:"load",readingScale:115,readingOffset:{x:5,y:1},readingIcon:"sun"},
    {id:"secondary",type:"value",label:"濕度",bindingId:"rh",hideReading:true},
  ],{load:ready(27,"%"),rh:ready(42,"%")});
  t.after(fixture.close);
  const [load,rh]=fixture.host.querySelectorAll(".tile");
  assert.match(load.textContent,/27\s*%/);
  assert.ok(load.querySelector(".bundled-node-icon"));
  assert.ok(rh.hasAttribute("data-reading-hidden"));
  fixture.update({load:ready(0,"%"),rh:{status:"unavailable"}});
  await tick();
  assert.match(load.textContent,/0\s*%/);
  assert.ok(load.querySelector("[data-reading-slot]"));
  assert.ok(!rh.hasAttribute("data-reading-hidden"));
  assert.doesNotMatch(rh.textContent,/42/);
});

test("chart geometry follows new source points, preserves annotations and never fills a missing value", async t=>{
  const chart={id:"plot",type:"chart",bindingId:"power",shape:"bars",label:"用電",readingScale:115,
    readingOffset:{x:3,y:-2},annotations:[{select:"max",size:10}]};
  const series={status:"ready",unit:"W",points:[14,28,null].map((value,i)=>({value,time:new Date(1700000000000+i*3600000).toISOString(),end:new Date(1700000000000+(i+1)*3600000).toISOString()}))};
  const fixture=setup([chart],{},async()=>series);
  t.after(fixture.close);
  await tick();
  const output=fixture.host.querySelector(".chart-live");
  assert.equal(output.textContent,"28 W");
  const mark=fixture.host.querySelector(".chart-annotation");
  assert.equal(mark.dataset.time,series.points[1].time);
  assert.ok(Number(mark.querySelector("text").getAttribute("font-size"))>10);
  assert.deepEqual(chart.annotations,[{select:"max",size:10}]);
  series.points[2].value=0;
  fixture.update({power:ready(0,"W")});
  await tick();
  assert.equal(output.textContent,"0 W");
  series.status="unavailable";
  fixture.update({power:{status:"unavailable"}});
  await tick();
  assert.equal(output.textContent,"—");
});

test("revocation clears adjusted chart and percentage immediately, even with an outstanding refresh", async t => {
  for (const preview of [true, false]) {
    const chart = {id:"plot", type:"chart", bindingId:"watts", shape:"bars", label:"功率", readingScale:115};
    const gauge = {id:"load", type:"value", bindingId:"ratio", label:"負載", readingOffset:{x:2,y:3}};
    const points = [{time:"2026-12-27T01:00:00Z",end:"2026-12-27T02:00:00Z",value:812}];
    const series = {status:"ready",points,unit:"W"};
    let resolve, calls=0;
    const fixture=setup([chart,gauge],{watts:{status:"loading"},ratio:ready(73,"%")},()=>{
      calls++;
      return new Promise(done=>{resolve=done;});
    },preview);
    t.after(fixture.close);
    resolve(series);
    await tick();
    assert.equal(fixture.host.querySelector(".chart-live").textContent,"812 W");
    assert.match(fixture.host.textContent,/73\s*%/);
    fixture.update({watts:{status:"loading",version:2}});
    fixture.update({watts:{status:"unavailable"},ratio:{status:"unavailable"}});
    assert.equal(fixture.host.querySelector(".chart-live").textContent,"—");
    assert.doesNotMatch(fixture.host.textContent,/812|73\s*%/);
    assert.equal(fixture.host.querySelector(".chart-svg"),null);
    resolve(series);
    await tick();
    assert.equal(calls,2);
    assert.doesNotMatch(fixture.host.textContent,/812|73\s*%/);
    fixture.update({watts:{status:"loading",version:3},ratio:ready(100,"%")});
    resolve({...series,points:[{...points[0],value:35}]});
    await tick();
    assert.equal(fixture.host.querySelector(".chart-live").textContent,"35 W");
    assert.match(fixture.host.textContent,/100\s*%/);
    fixture.board.clear();
    assert.equal(fixture.host.childElementCount,0);
  }
});

test("reading labels can show text, an accessible icon or both while values stay live", async t=>{
  const modes=["text","icon","both"];
  const fixture=setup(modes.map(mode=>({id:mode,type:"value",bindingId:"sensor",label:"濕度",
    readingIcon:"water",labelMode:mode})),{sensor:ready(42,"%")});
  t.after(fixture.close);
  const [text,icon,both]=fixture.host.querySelectorAll(".tile");
  assert.equal(text.querySelector("svg"),null);
  assert.equal(text.querySelector("strong").textContent,"濕度");
  assert.ok(icon.querySelector('strong[aria-label="濕度"] svg[data-icon="water"]'));
  assert.ok(icon.querySelector(".reading-label-sr"));
  assert.ok(both.querySelector('strong svg[data-icon="water"]'));
  assert.equal(both.querySelector("strong").textContent,"濕度");
  fixture.update({sensor:ready(0,"%")});
  await tick();
  for(const tile of [text,icon,both]) assert.match(tile.textContent,/0\s*%/);
});
