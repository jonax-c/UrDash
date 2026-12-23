/** Offline acceptance on viewer projections. Never starts a job or contacts HA. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { Window } from "happy-dom";
import { Dashboard } from "../custom_components/urdash/frontend/dashboard.js";

const { URL, process, console, setImmediate, structuredClone } = globalThis;
const read = path => JSON.parse(readFileSync(path, "utf8"));
const contract = read(new URL("../custom_components/urdash/frontend/contract.json", import.meta.url));
const records = read(process.argv[2]);
const env = new Window({settings: {disableCSSFileLoading:true, disableJavaScriptFileLoading:true}});
const { document } = env;
globalThis.document = document;
globalThis.ResizeObserver = env.ResizeObserver;
globalThis.matchMedia = () => ({matches:false,addEventListener(){},removeEventListener(){}});
const style = document.createElement("style");
style.textContent = readFileSync(new URL("../custom_components/urdash/frontend/panel.css",import.meta.url),"utf8");
document.head.append(style);

function switches(host, board, view) {
  const results = [];
  for (const node of view.root.children.filter(node => node.type === "switch")) {
    const target = host.querySelector(`[data-card-id="${node.id}"] [data-generated-card="switch"]`);
    const input = target.querySelector('input[role="switch"]');
    const info = target.querySelector(".composition-switch-info");
    const css = env.getComputedStyle(target);
    assert.equal(info.nextElementSibling, input.parentElement);
    assert.equal(env.getComputedStyle(input.parentElement).height, "44px");
    assert.ok(parseFloat(css.paddingInlineStart || css.paddingLeft || css.padding) >= 4);
    assert.ok(parseFloat(css.gap) >= 8);
    const states = [false,true].map(value => {
      board.event({kind:"update", revisionId:board.revision, values:{
        [node.bindingId]: {status:"ready", value, unit:""},
      }});
      assert.equal(input.checked, value);
      return info.querySelector(".reading-value").textContent;
    });
    assert.deepEqual(states, ["關閉","開啟"]);
    results.push({gap:css.gap,states});
  }
  assert.equal(results.length,host.querySelectorAll('input[role="switch"]').length);
  return results;
}

async function inspect(record, width, replay) {
  const {snapshot, series, viewer, upcoming} = structuredClone(record);
  const host = document.createElement("section");
  host.className="stage";
  host.style.width=width+"px";
  document.body.append(host);
  const board = new Dashboard(host,contract,assert.fail,assert.fail,false,"zh-Hant",
    async (_,id) => replay ?? series[id] ?? {status:"unavailable"},"Asia/Taipei");
  try {
    board.setViewerName(viewer);
    board.fetchCountdown = async (_,id) => upcoming[id] ?? {status:"unavailable"};
    board.event(snapshot);
    board.resize(width);
    await new Promise(resolve=>setImmediate(resolve));
    assert.equal(board.revision,snapshot.revisionId);
    assert.equal(host.lang,"zh-Hant");
    assert.equal(host.dataset.profile, width===390 ? "phone" : width===768 ? "tablet" : "desktop");
    const view = snapshot.document.views[0];
    const page = host.querySelector(".edition");
    const art = host.querySelector('[data-illustration="banner"]');
    const panels = [...host.querySelectorAll(".edition-panel")];
    if (page) {
      assert.ok(art.childElementCount > 0 && panels.length > 0);
      assert.ok(!host.dataset.compositionPrototype);
      assert.ok(panels.every(p=>p.querySelector(".edition-cell") && p.querySelector('[data-illustration="ornament"] > g')));
      if (page.dataset.motion !== "still") {
        assert.ok(art.querySelector("[data-moving]") || page.querySelector("[data-moving]"));
        const pause = host.querySelector("nav button[aria-pressed]");
        for (const expected of [false,true]) {
          pause.click();
          assert.equal(host.hasAttribute("data-scene-motion"),expected);
        }
      }
    } else assert.ok(host.querySelector("[data-weather-layout]"));
    const bars = [...host.querySelectorAll(".chart-bar")];
    for (const bar of bars) {
      const svg = bar.closest("svg");
      assert.equal(svg.querySelectorAll(".chart-axis-label:not(.chart-time-label),.chart-gridline").length,0);
      const paint = bar.closest(".edition-panel").style;
      assert.notEqual(paint.getPropertyValue("--ed-plot"),paint.getPropertyValue("--ed-surface"));
    }
    if (replay) assert.ok(bars.length);
    const geometry = view.composition?.edition?.art.banner.map(({shape,points,copies,dx,dy,turn}) =>
      [shape,points,copies,dx,dy,turn]);
    return {
      width, revision:snapshot.revisionId, page:page ? {...page.dataset} : null,
      geometry:geometry && createHash("sha256").update(JSON.stringify(geometry)).digest("hex"),
      marks:art?.querySelectorAll("g > *").length,
      panels:panels.map(p=>({...p.dataset})),
      clock:host.querySelectorAll('time[data-generated-card="clock"]').length,
      forecast:host.querySelectorAll(".series-day,.weather-forecast table tbody tr").length,
      bars:bars.length, replay:Boolean(replay),
      switches:page ? switches(host,board,view) : [],
    };
  } finally {
    board.dispose();
    host.remove();
  }
}

const output=[];
const completed = records.find(r=>r.case==="short-03")?.series.prompt_chart_series;
for (const record of records) {
  const series = record.series.prompt_chart_series;
  for (const width of [1280,768,390]) {
    const live = await inspect(record,width);
    if (["style-01","style-03","style-04","style-09"].includes(record.case)) assert.equal(live.clock,1);
    if (["style-05","style-07"].includes(record.case)) assert.equal(live.forecast,3);
    if (["style-02","style-08"].includes(record.case)) {
      const nodes = record.snapshot.document.views[0].root.children;
      assert.ok(nodes.some(n => n.type === "chart" && n.shape === "bars" && n.axisLabels === false));
      if (series?.status === "ready") assert.ok(live.bars);
    }
    output.push({case:record.case,...live});
    // The first hour of a local day has no completed hourly statistics. A
    // separate rendering uses the same sensor's rolling series for chart QA.
    if (["style-02","style-08","test-03"].includes(record.case) && series?.status==="unavailable"
      && completed?.status==="ready" && series.unit===completed.unit) {
      output.push({case:record.case,...await inspect(record,width,completed)});
    }
  }
}
console.log(JSON.stringify(output,null,2));
await env.happyDOM.close();
