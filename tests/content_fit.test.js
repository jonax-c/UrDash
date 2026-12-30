import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import { checkBand, measurePage, renderPage, trackPlan } from "../custom_components/urdash/frontend/page-design.js";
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

function mount({rhythm, explicit = {}, nodes, values = {}, upcoming, layout = "console", heroId = "clock", featureId, statusIds = ["weatherReading"], controlGroups, prototype, roomIds, visual, edition}) {
  const host = document.createElement("main");
  document.body.append(host);
  const actions = [];
  const board = new Dashboard(host, contract, (...args) => actions.push(args), () => {}, true, "en", undefined, "UTC");
  if (upcoming) board.fetchCountdown = upcoming;
  board.fetchHistory = async () => ({status:"unavailable"});
  board.event({
    kind: "snapshot", revisionId: "first", controls: {toggle: {enabled: true}, level: {enabled: true, min: 0, max: 100, step: 1}}, values,
    document: {
      schemaVersion: contract.version, title: "Home", defaultViewId: "main",
      theme: {
        accentColor: "#7259F5", colorScheme: "dark",
        presentation: {finish: "layered", cardStyle: "glass", canvas: {type: "solid", color: "#101828"},
          textColor: "#F0F0FF", mutedColor: "#D2DAEB", secondaryColor: "#D78BD6", cardColor: "#212738",
          ...(rhythm ? {defaults: "content-fit", rhythm} : {}), ...explicit},
      },
      views: [{
        id: "main", title: "Home with a long title that must wrap", composition: {layout, heroId, featureId, statusIds, controlGroups, prototype, roomIds, visual, edition},
        root: {id: "root", type: "grid", columns: 2, children: nodes},
      }],
    },
  });
  return {host, board, actions, close: () => {board.dispose(); host.remove();}};
}

test("content-fit charts hide all implicit scaffolding and preserve explicit axes and grids", () => {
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
  assert.equal(host.querySelectorAll(".chart-time-label").length, 0);
  assert.match(host.querySelector("tbody").textContent, /41 W/);
  drawChart(host, {...node, gridlines: {horizontal: {ticks: 3, pattern: "dotted"}}}, series, "en", {}, options);
  assert.equal(yLabels().length, 0);
  assert.equal(host.querySelectorAll(".chart-gridline[stroke-dasharray]").length, 3);
  drawChart(host, {...node, axisLabels: true}, series, "en", {}, options);
  assert.ok(yLabels().length > 0);
  drawChart(host, {...node, shape: "line"}, series, "en", {}, {...options, featured: true});
  assert.equal(yLabels().length, 0);
  for (const shape of ["line","area","range","bars"]) {
    drawChart(host,{...node,shape},series,"en",{},options);
    assert.equal(host.querySelectorAll(".chart-axis-label,.chart-gridline,.chart-axis").length,0);
    drawChart(host,{...node,shape},{status:"unavailable"},"en",{},options);
    assert.ok(host.querySelector(".edition-history-status[role=status] svg"));
    assert.ok(host.textContent.trim());
  }
  drawChart(host,node,{...series,points:points.slice(0,1)},"en",{},options);
  assert.equal(host.querySelector(".chart-single-value").textContent,"35 W");
  assert.ok(Number(host.querySelector(".chart-bar").getAttribute("width")) <= 36);
  assert.equal(host.querySelector(".chart-svg + p"),null);
  drawChart(host, {...node, shape: "line",axisLabels:true}, series, "en", {}, options);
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
    assert.equal(summary.host.querySelector('.dashboard-masthead').dataset.leadCompanion, undefined);
    assert.equal(summary.host.querySelector('[data-section="quick-access"] [data-card-id=weatherReading]')?.textContent, "Weathercloudy");
    assert.equal(task.host.hasAttribute("data-packed-content"), false);
    assert.equal(summary.host.hasAttribute("data-packed-content"), true);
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

test("compact reading, control and detail roles flow into the same field with one copy of each live card", () => {
  const readingIds = ["temperature", "humidity", "temperature2", "humidity2", "carbon"];
  const values = Object.fromEntries(readingIds.map((id, i) => [id, reading(20 + i)]));
  const nodes = [
    ...readingIds.map(id => ({id, type: "value", label: id, bindingId: id})),
    {id: "fan", type: "switch", label: "Fan", bindingId: "power", actionId: "toggle"},
    {id: "door", type: "details", label: "Entry camera", bindingId: "doorState"},
  ];
  const mounted = mount({
    layout: "rooms", rhythm: "tasks", nodes, statusIds: ["humidity", "carbon"],
    heroId: "temperature", values: {...values, power: reading(false), doorState: reading("idle")},
  });
  try {
    const {host, board} = mounted;
    for (const width of [1280, 768, 390]) {
      board.resize(width);
      const hero = host.querySelector(".dashboard-masthead");
      assert.equal(hero.dataset.leadCompanion, "readings");
      assert.ok(hero.querySelector('.dashboard-lead-copy [data-card-id="temperature"]'));
      assert.equal(hero.querySelectorAll('.dashboard-lead-tiles [data-tile-footprint="compact"]').length, 3);
      const field = host.querySelector('[data-section="quick-access"] > .composition-grid');
      assert.ok(field.querySelector('[data-card-id="fan"] [role="switch"]'));
      assert.ok(field.querySelector('[data-card-id="door"] button'));
      assert.equal(field.children.length, 3);
      for (const node of nodes) assert.equal(host.querySelectorAll('[data-card-id="'+node.id+'"]').length, 1);
    }
  } finally {
    mounted.close();
  }
});

test("short summaries can lead with a compact plot while task views keep the field ahead of a full feature", () => {
  const nodes = [
    {id: "clock", type: "clock", display: "time", label: "Clock"},
    {id: "energy", type: "value", label: "Power", bindingId: "watts"},
    {id: "charge", type: "value", label: "Charge", bindingId: "charge"},
    {id: "solar", type: "value", label: "Solar", bindingId: "solar"},
    {id: "history", type: "chart", shape: "bars", label: "History", bindingId: "history"},
  ];
  const input = {layout:"trends", nodes, featureId:"history", statusIds:[], values:{watts:reading(500), charge:reading(80), solar:reading(240)}};
  const summary = mount({...input, rhythm: "summary"});
  const tasks = mount({...input, rhythm: "tasks"});
  try {
    assert.equal(summary.host.querySelector(".dashboard-masthead").dataset.leadCompanion, "feature");
    assert.equal(tasks.host.querySelector(".dashboard-masthead").dataset.leadCompanion, undefined);
    assert.equal(tasks.host.querySelector(".dashboard-arrangement").firstElementChild.dataset.section, "quick-access");
    assert.ok(summary.host.querySelector(".dashboard-masthead [data-card-id=history]"));
    assert.ok(tasks.host.querySelector(".dashboard-arrangement > [data-card-id=history]"));
    for (const {host} of [summary, tasks]) {
      assert.equal(host.querySelectorAll('[data-section="quick-access"] [data-tile-footprint="compact"]').length, 3);
    }
  } finally {
    summary.close();
    tasks.close();
  }
});

test("a sparse summary brings its adjustable device and live reading together without duplicating native controls", () => {
  const nodes = [
    {id:"temperature", type:"value", label:"Temperature", bindingId:"temperature"},
    {id:"air", type:"value", label:"Air quality", bindingId:"air"},
    {id:"light", type:"switch", label:"Light", bindingId:"switch", actionId:"toggle"},
    {id:"brightness", type:"slider", label:"Brightness", bindingId:"brightness", actionId:"level"},
  ];
  const options = {layout:"mosaic", nodes, statusIds:["air"], heroId:"temperature",
    controlGroups:[["light", "brightness"]],
    values:{temperature:reading(21), air:reading(9), switch:reading(true), brightness:reading(25)}};
  const summary = mount({...options, rhythm:"summary"});
  const tasks = mount({...options, rhythm:"tasks"});
  try {
    const lead = summary.host.querySelector('.dashboard-masthead[data-lead-companion="readings-controls"]');
    assert.ok(lead.querySelector('[data-card-id="air"]'));
    assert.ok(lead.querySelector('input[role="switch"]'));
    assert.ok(lead.querySelector('input[type="range"]'));
    assert.equal(summary.host.querySelectorAll('input[role="switch"]').length, 1);
    assert.equal(summary.host.querySelectorAll('input[type="range"]').length, 1);
    assert.ok(tasks.host.querySelector('[data-section="quick-access"] .composition-device-card'));
  } finally {
    summary.close();
    tasks.close();
  }
});

test("scene prototypes alter the lead and semantic reading order while keeping the same live cards and actions", () => {
  const nodes = [
    {id:"clock", type:"clock", display:"time", label:"Clock"},
    {id:"humidity", type:"value", label:"Humidity", bindingId:"humidity"},
    {id:"outside", type:"value", label:"Air quality", bindingId:"outside"},
    {id:"bedroom", type:"value", label:"Bedroom temperature", bindingId:"bedroom"},
    {id:"reading", type:"value", label:"Living light", bindingId:"reading"},
    {id:"on", type:"switch", label:"Dimmer", bindingId:"power", actionId:"toggle"},
    {id:"level", type:"slider", label:"Dimmer brightness", bindingId:"brightness", actionId:"level"},
    {id:"agenda", type:"details", label:"Agenda", bindingId:"event"},
    {id:"history", type:"chart", label:"History", shape:"bars", bindingId:"series", axisLabels:true},
  ];
  const prototypes = ["instrument-deck", "living-ribbon", "paper-worktop", "pantry-index",
    "energy-report", "meter-wall", "night-retreat", "water-stations", "security-wall", "sticker-collage",
    "storybook", "agenda-desk", "garden-journal", "room-atlas"];
  const signatures = new Map();
  for (const prototype of prototypes) {
    const mounted = mount({
      prototype, rhythm:"tasks", nodes, featureId:"history", statusIds:["humidity","outside"],
      roomIds:prototype === "room-atlas" ? ["bedroom", "reading"] : [],
      values:{humidity:reading(65), outside:reading(32), bedroom:reading(22), reading:reading(23),
        power:reading(false), brightness:reading(30), event:reading("Meeting")},
      controlGroups:[["on", "level"]],
      explicit:prototype === "energy-report" ? {equalHeight:true, controlColor:"#CF578A"} : {},
    });
    try {
      const {host, board, actions} = mounted;
      board.resize(390);
      assert.equal(host.dataset.compositionPrototype,prototype);
      assert.equal(host.querySelector(".composition-title").textContent,"Home with a long title that must wrap");
      assert.equal(host.querySelector('[data-section="quick-access"]'),null);
      const geometry = host.querySelector(".scene-masthead").dataset.leadForm;
      const sequence = [...host.querySelectorAll(".scene-body > [data-scene-pattern]")].map(section =>
        [section.dataset.scenePattern, ...[...section.querySelector(".composition-grid").children].map(card => card.dataset.sceneRole)].join("|"));
      signatures.set(prototype, [geometry, ...sequence].join("/"));
      for (const {id} of nodes) assert.equal(host.querySelectorAll('[data-card-id="'+id+'"]').length,1,prototype+"/"+id);
      const control = host.querySelector('input[role="switch"]');
      control.click();
      assert.equal(control.checked,true);
      assert.deepEqual(actions,[]);
      if (prototype === "energy-report") {
        assert.ok(host.hasAttribute("data-equal-height"));
        assert.equal(host.style.getPropertyValue("--prompt-control"),"#CF578A");
        assert.ok(host.querySelector('.scene-body > [data-scene-pattern="sheet"]:first-child .dashboard-feature'));
      }
      if (prototype === "room-atlas") {
        assert.equal(host.querySelectorAll('[data-scene-pattern="map"] [data-scene-role="rooms"]').length,2);
      }
    } finally {
      mounted.close();
    }
  }
  assert.equal(new Set(signatures.values()).size,prototypes.length);
});

test("published visual language is distinct, bounded, decorative and independent of the layout", async () => {
  const drawn = new Map();
  const canvasType = env.HTMLCanvasElement;
  const originalContext = canvasType.prototype.getContext;
  canvasType.prototype.getContext = function (type) {
    assert.equal(type,"2d");
    const commands = [];
    drawn.set(this.dataset.motif,commands);
    return Object.fromEntries(["scale","moveTo","lineTo","bezierCurveTo","setLineDash",
      "beginPath","closePath","fill","stroke","arc","strokeRect"].map(name =>
      [name,(...args) => commands.push([name,args])]));
  };
  const hashes = new Set();
  const nodes = [
    {id:"clock", type:"clock", display:"time", label:"Clock"},
    {id:"temp", type:"value", bindingId:"temp", label:"Room temperature"},
    {id:"lighting", type:"switch", bindingId:"power", actionId:"toggle", label:"Lights"},
  ];
  const values = {temp:reading(22), power:reading(false)};
  try {
    for (const direction of Object.values(contract.visualDirections)) {
      // Change only the authored art to exercise independence from the spatial prototype.
      const mounted = mount({prototype:"instrument-deck", rhythm:"tasks", visual:{...direction, intensity:"expressive", anchor:"lead"}, nodes, values,
        explicit:{equalHeight:true, controlColor:"#AB56D4"}});
      try {
        const {host, board} = mounted;
        const canvas = host.querySelector("canvas.scene-artwork");
        assert.equal(canvas.dataset.motif,direction.motif);
        assert.equal(canvas.dataset.intensity,"expressive");
        assert.equal(canvas.dataset.slot,"lead");
        assert.ok(canvas.closest(".scene-masthead"));
        assert.equal(canvas.getAttribute("aria-hidden"),"true");
        assert.equal(canvas.getAttribute("tabindex"),null);
        assert.deepEqual([canvas.width,canvas.height],[840,320]);
        assert.equal(host.dataset.compositionPrototype,"instrument-deck");
        assert.equal(host.dataset.sceneShape,direction.shape);
        assert.equal(host.dataset.sceneType,direction.type);
        assert.equal(host.dataset.sceneSurface,direction.surface);
        assert.ok(host.hasAttribute("data-equal-height"));
        assert.equal(host.style.getPropertyValue("--prompt-control"),"#AB56D4");
        const drawing = drawn.get(direction.motif);
        assert.ok(drawing.length>12,direction.motif);
        hashes.add(JSON.stringify(drawing));
        assert.equal(host.querySelectorAll('input[role="switch"]').length,1);
        const pauseButton = [...host.querySelectorAll("button")].find(button => button.textContent==="Pause animations");
        if (direction.motion) {
          assert.ok(host.hasAttribute("data-scene-motion"));
          assert.equal(pauseButton,undefined);
          board.event({kind:"motion",animations:false});
          assert.equal(host.hasAttribute("data-scene-motion"),false);
          board.showView("main");
          assert.equal(host.hasAttribute("data-scene-motion"),false);
          board.event({kind:"motion",animations:true});
          assert.ok(host.hasAttribute("data-scene-motion"));
        } else {
          assert.equal(pauseButton,undefined);
          assert.equal(host.hasAttribute("data-scene-motion"),false);
        }
        board.resize(390);
        assert.equal(host.dataset.profile,"phone");
        board.clear();
        assert.equal(host.hasAttribute("data-scene-motif"),false);
        assert.equal(host.hasAttribute("data-scene-intensity"),false);
      } finally {
        mounted.close();
      }
    }
  } finally {
    canvasType.prototype.getContext = originalContext;
  }
  assert.equal(hashes.size,Object.keys(contract.visualDirections).length);
  const css = await readFile(new URL("../custom_components/urdash/frontend/panel.css",import.meta.url),"utf8");
  assert.match(css,/@media \(prefers-reduced-motion: reduce\)\s*\{\s*\[data-content-fit\]\[data-scene-motion\][^{}]+\{\s*animation: none/);
  assert.match(css,/\.scene-artwork\s*\{[^}]+pointer-events: none/s);
});

test("open page renders authored artwork across bands, live readings and a pausable preview", async () => {
  const mark = {shape:"curve", points:[0,0,10,24,80,4], fill:"none", stroke:"primary",
    width:2, copies:3, dx:3, dy:1, turn:0, opacity:80, animated:true};
  const panel = {span:4, columns:1, paint:"paper", shape:"bevel", frame:"outline", align:"start", emphasis:"metric"};
  const edition = {
    page:{titlePosition:"center", arrangement:"surround", ornamentPlacement:"seal", finish:"scan", heading:"pixel",
      roles:{note:"manuscript",leadInk:"highlight",readingInk:"ink"},
      figures:"mono", shadow:"neon", edge:"ink", weight:800, gap:12, radius:8, border:2, tracking:4, motion:"rise",
      colors:{base:"#161230",end:"#182020",paper:"#152537",ink:"#f9f9fa",primary:"#8855ff",secondary:"#3861ff",highlight:"#fbc845"},
      rows:[{panels:[{...panel,members:["temp"]}]},{panels:[{...panel,paint:"primary",shape:"pill",members:["light"]}]}]},
    art:{banner:[mark],ornament:[{...mark,shape:"ellipse",points:[45,45,23,16],animated:false}]},
  };
  const mounted = mount({
    rhythm:"tasks", edition, values:{watts:reading(9),power:reading(false)},
    nodes:[{id:"temp",type:"value",label:"Watts",bindingId:"watts"},
      {id:"light",type:"switch",label:"Light",bindingId:"power",actionId:"toggle",bundledIcon:"bulb"}],
  });
  const {board,host,actions}=mounted;
  try {
    assert.equal(host.querySelectorAll(".edition-band").length,2);
    assert.ok(host.querySelector(".edition-mast [data-shape=bevel]"));
    for (const arrangement of ["spread","spine","frieze","surround","panorama"]) {
      for (const hideTitle of [true,false]) for (const hideIllustration of [true,false]) {
        const design = {...edition,page:{...edition.page,arrangement}};
        const cards = new Map(["temp","light"].map(id=>[id,document.createElement("div")]));
        const sheet = renderPage({title:"Home",hideTitle,hideIllustration,
          headerArt:{...edition.art,banner:[{...mark,copies:1}]},composition:{edition:design}},cards);
        assert.equal(sheet.querySelectorAll(".edition-band").length,2);
        assert.equal(sheet.querySelectorAll(".composition-title").length,hideTitle?0:1);
        assert.equal(sheet.querySelectorAll('[data-illustration="banner"] path').length,hideIllustration?0:1);
        if (hideTitle && hideIllustration) assert.equal(sheet.querySelector(".edition-mast"),null);
        if (hideIllustration) assert.equal(sheet.querySelector("[data-illustration]"),null);
      }
    }
    assert.equal(host.querySelector(".edition").dataset.note,"manuscript");
    assert.match(host.querySelector(".edition").style.getPropertyValue("--ed-note"),/Kaiti TC/);
    assert.equal(host.querySelector(".edition-panel").style.getPropertyValue("--ed-lead"),"#fbc845");
    assert.equal(host.querySelectorAll(".edition-margin + .edition-cells").length,2);
    assert.equal(host.querySelectorAll(".edition-cells [data-illustration],.edition-plate .edition-panel").length,0);
    assert.ok(host.querySelector(".edition > .edition-band [data-shape=pill]"));
    assert.equal(host.querySelectorAll('[data-illustration="banner"] path').length,3);
    assert.equal(host.querySelectorAll('.edition-panel [data-illustration="ornament"]').length,0);
    assert.ok(host.querySelector('[data-moving]'));
    const accentPanel = host.querySelector('.edition-panel[data-paint="primary"]');
    assert.equal(accentPanel.style.getPropertyValue("--ed-plot"), "#000000");
    assert.equal(accentPanel.style.getPropertyValue("--ed-on-highlight"), "#000000");
    assert.equal(host.querySelector('.edition-panel[data-paint="paper"]').style.getPropertyValue("--ed-plot"), edition.page.colors.primary);
    for (const arrangement of ["frieze","panorama"]) {
      const rows = [{panels:edition.page.rows.flatMap(row=>row.panels)},
        {panels:[{...panel,members:["sound"]}]}];
      const design = {...edition,page:{...edition.page,rows,arrangement}};
      const cards = new Map(["temp","light","sound"].map(id=>[id,document.createElement("div")]));
      cards.get("sound").dataset.generatedCard = "media";
      const sheet = renderPage({composition:{edition:design}},cards);
      assert.equal(sheet.hasAttribute("data-player-rail"),arrangement==="frieze");
      assert.equal(sheet.querySelectorAll(".edition-band").length,2);
      assert.equal(sheet.querySelector(".edition-band:last-child .edition-cell"),cards.get("sound"));
    }
    assert.equal(host.querySelector("nav button"),null);
    const mounted = host.querySelector(".edition");
    board.event({kind:"motion",animations:false});
    assert.equal(host.hasAttribute("data-scene-motion"),false);
    board.event({kind:"motion",animations:true});
    assert.equal(host.querySelector(".edition"),mounted);
    assert.ok(host.hasAttribute("data-scene-motion"));
    for (const width of [1280,390]) {
      board.resize(width);
      const control=host.querySelector('input[role="switch"]');
      for (const expected of [true,false]) {
        control.click();
        assert.equal(control.checked,expected);
        assert.ok(host.querySelector(".composition-switch-info + .composition-switch"));
      }
      board.event({kind:"update",revisionId:"first",values:{watts:reading(width)}});
      assert.ok(host.querySelector("[data-card-id=temp]").textContent.includes(width.toLocaleString("en")));
    }
    assert.deepEqual(actions,[]);
    const css=await readFile(new URL("../custom_components/urdash/frontend/panel.css",import.meta.url),"utf8");
    assert.match(css,/@media \(prefers-reduced-motion:no-preference\)\s*\{\s*\[data-scene-motion\] .edition/);
  } finally {
    mounted.close();
  }
});

test("responsive tracks reserve intrinsic widths, wrap, and retain authored proportions when possible",()=>{
  for (const gap of [0,8,28]) {
    for (const width of [298,342,390,456,590,768,980,1216,1280,1660]) {
      for (const weights of [[1,12,2],[5,2,1,4],[1,1],[12]]) {
        const panels = weights.map((span,i)=>({span,minimum:[218,246,308,312][i]}));
        const plan = trackPlan(panels,width,gap);
        assert.equal(plan.length,panels.length);
        for (const [i,box] of plan.entries()) {
          assert.ok(box.width >= Math.min(panels[i].minimum,width));
          assert.ok(box.left + box.width <= width);
          if (i && plan[i-1].line===box.line)
            assert.equal(plan[i-1].left + plan[i-1].width + gap,box.left);
          else assert.equal(box.left,0);
        }
      }
    }
  }
  assert.deepEqual(trackPlan([{minimum:160,span:3},{minimum:220,span:7}],1010,10).map(t=>t.width),[300,700]);
});

test("one overflowing or overlapping band reflows locally without changing control order",()=>{
  const band=document.createElement("div");
  const rect=(left,right)=>({left,right,top:0,bottom:130,width:right-left});
  band.getBoundingClientRect=()=>rect(0,600);
  const first=document.createElement("div"), second=document.createElement("div");
  band.append(first,second);
  first.getBoundingClientRect=()=>rect(0,240);
  second.getBoundingClientRect=()=>rect(250,600);
  checkBand(band);
  assert.equal(band.hasAttribute("data-reflow"),false);
  for (const bounds of [rect(220,600),rect(250,615)]) {
    delete band.dataset.reflow;
    second.getBoundingClientRect=()=>bounds;
    checkBand(band);
    assert.ok(band.hasAttribute("data-reflow"));
    assert.equal(band.firstElementChild,first);
  }
});

test("rendered area, not element count, triggers local density repair",()=>{
  const sheet=document.createElement("div");
  const band=document.createElement("div");
  band.className="edition-band";
  sheet.append(band);
  const rect=(height,width,top=0)=>({width,height,left:0,right:width,top,bottom:top+height});
  band.getBoundingClientRect=()=>rect(300,800);
  for (const h of [300,86]) {
    const panel=document.createElement("div");
    panel.getBoundingClientRect=()=>rect(h,390);
    for (const y of [10,15,45]) {
      const label=document.createElement("strong");
      label.getBoundingClientRect=()=>rect(20,120,y);
      panel.append(label);
    }
    band.append(panel);
  }
  measurePage(sheet);
  assert.equal(band.dataset.coverage,"63");
  assert.equal(band.firstElementChild.dataset.occupied,"15");
  assert.equal(band.firstElementChild.dataset.tail,"235");
  assert.equal(band.firstElementChild.dataset.across,"31");
  assert.ok(band.firstElementChild.hasAttribute("data-distribute"));
  assert.ok(band.hasAttribute("data-balance"));
  assert.ok(band.firstElementChild.hasAttribute("data-tight"));
  assert.ok(!band.lastElementChild.hasAttribute("data-tight"));
  sheet.dataset.equalHeight="";
  delete band.dataset.balance;
  measurePage(sheet);
  assert.ok(!band.hasAttribute("data-balance"));
});

test("sparse chart fills the measured span but retains missing rows and separates runs",()=>{
  const host=document.createElement("div");
  const points=[null,1,2,null,null,null,4,5,null].map((value,i)=>({
    value,time:new Date(Date.UTC(2026,1,1,i)).toISOString(),end:new Date(Date.UTC(2026,1,1,i+1)).toISOString(),
  }));
  const series={points,status:"ready",unit:"W",timeZone:"UTC"};
  const opts={width:540,contentFit:true,composed:true};
  for (const shape of ["bars","range","area","line"]) {
    drawChart(host,{shape},series,"en",{},opts);
    assert.equal(host.querySelectorAll("tr").length,10);
    assert.match(host.querySelector(".chart-coverage").textContent,/5.9/);
    assert.equal(host.querySelectorAll(".chart-break").length,1);
    const bars=host.querySelectorAll(".chart-bar");
    if (shape==="line" || shape==="area") {
      const lines=host.querySelectorAll(".chart-line");
      assert.equal(lines.length,2);
      assert.match(lines[1].getAttribute("d"),/531/);
    } else {
      assert.equal(bars.length,4);
      assert.equal(Number(bars[3].getAttribute("x"))+Number(bars[3].getAttribute("width")),530);
    }
    drawChart(host,{shape,axisLabels:true},series,"en",{},opts);
    assert.equal(host.querySelectorAll(".chart-break").length,0);
    assert.ok(host.querySelector(".chart-axis"));
  }
});
