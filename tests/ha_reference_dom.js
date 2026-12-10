import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { Window } from "happy-dom";
import { Dashboard } from "../custom_components/urdash/frontend/dashboard.js";
import { drawChart } from "../custom_components/urdash/frontend/graphics.js";

const input = process.argv[2];
const report = JSON.parse(await readFile(input, "utf8"));
const contract = JSON.parse(
  await readFile(
    new URL(
      "../custom_components/urdash/frontend/contract.json",
      import.meta.url,
    ),
  ),
);
const env = new Window({
  settings: { disableCSSFileLoading: true, disableJavaScriptFileLoading: true },
});
for (const name of ["document", "ResizeObserver"]) globalThis[name] = env[name];
const layouts = {
  "001": { first: [".flow-svg", ".chart-bar"], last: ['[role="switch"]'] },
  "002": {
    first: [
      ".meter-ring-fill",
      '[data-shape="segments"]',
      ".chart-bar",
      ".chart-line",
    ],
  },
  "003": {
    first: [".dashboard-icon", '[data-shape="round"]'],
    last: ['[aria-orientation="vertical"]'],
    dock: true,
  },
  "004": { first: ["time", ".chart-area"], last: ['[type="range"]'] },
  "005": {
    first: [
      ".layer-with-backdrop",
      ".layer-backdrop",
      ".project-image",
      ".chart-line",
      ".chart-bar",
    ],
    columns: 16,
  },
  "006": {
    first: [
      '[data-shape="bar"]',
      ".project-image",
      '[data-shape="pill"]',
      'button[aria-label^="Open"]',
    ],
    last: ['[role="tablist"]'],
  },
  "007": { first: [".chart-bar"] },
  "008": {
    first: ["time", '[data-shape="tank"]', '[data-shape="liquidCircle"]'],
    last: ['[role="switch"]'],
    dock: true,
  },
};
function expected(host, selectors) {
  for (const selector of selectors)
    assert.ok(host.querySelector(selector), selector);
}
function summary(host) {
  const root = host.querySelector(".dashboard-content");
  return {
    navigation: host.querySelector(".dashboard-shell").dataset.navigation,
    columns: root.style.gridTemplateColumns,
    controls: [...host.querySelectorAll("button, input, select")].map(
      (element) => [
        element.localName,
        element.getAttribute("aria-label") || element.textContent,
      ],
    ),
    headings: [...host.querySelectorAll("h2, h3")].map(
      (element) => element.textContent,
    ),
    charts: [...host.querySelectorAll("table")].map(
      (table) => table.rows.length,
    ),
    meters: [...host.querySelectorAll(".meter-track")].map(
      (meter) => meter.dataset.shape,
    ),
  };
}

for (const fixture of report.cases) {
  const host = document.createElement("section");
  document.body.append(host);
  const calls = [];
  const snapshot = structuredClone(fixture.snapshot);
  const rule = layouts[fixture.case];
  const dashboard = new Dashboard(
    host,
    contract,
    (...args) => calls.push(args),
    () => {},
    false,
    "en",
    async (_revision, key) => fixture.series[key] || { status: "unavailable" },
    "Asia/Taipei",
  );
  dashboard.event(snapshot);
  const wait = () => new Promise((resolve) => setImmediate(resolve));
  await wait();
  const layoutsByWidth = {};
  for (const width of fixture.widths) {
    dashboard.showView(snapshot.document.views[0].id);
    dashboard.resize(width);
    await wait();
    expected(host, rule.first);
    const info = summary(host);
    assert.match(
      info.columns,
      new RegExp(
        width === 390 ? "repeat\\(1," : `repeat\\(${rule.columns || 3},`,
      ),
    );
    if (rule.dock)
      assert.equal(info.navigation, width === 390 ? "dock" : "rail");
    const markup = [host.innerHTML];
    if (rule.last) {
      dashboard.showView(snapshot.document.views.at(-1).id);
      dashboard.resize(width);
      await wait();
      expected(host, rule.last);
      markup.push(host.innerHTML);
      info.controls.push(...summary(host).controls);
    }
    layoutsByWidth[width] = info;
    await writeFile(
      join(dirname(input), `${fixture.case}-${width}.html`),
      markup.join("\n<!-- Next view -->\n"),
    );
  }
  const update = (event) => dashboard.event(event);
  dashboard.showView(snapshot.document.views[0].id);
  await wait();
  if (fixture.case === "001") {
    assert.match(host.textContent, /Grid → Home/);
    update(fixture.updates[0]);
    assert.match(host.textContent, /Home → Grid/);
    update(fixture.updates[1]);
    assert.match(host.textContent, /Idle/);
  }
  if (fixture.case === "002") {
    assert.equal(host.querySelectorAll(".chart-bar").length, 7);
    const before = document.createElement("div");
    drawChart(before, { shape: "sparkline" }, fixture.beforeFocusGap, "en");
    assert.equal(before.querySelectorAll(".chart-line").length, 1);
    assert.ok(host.querySelectorAll(".chart-line").length > 1);
    assert.match(host.textContent, /5\/7/);
    update(fixture.updates[0]);
    assert.match(host.textContent, /6\/7/);
    assert.match(host.textContent, /3\/7/);
  }
  if (fixture.case === "003") {
    assert.match(host.textContent, /No Home Assistant operation/);
    assert.ok(
      [...host.querySelectorAll("button")].find(
        (button) => button.textContent === "Phone controls",
      )?.disabled,
    );
    dashboard.showView(snapshot.document.views.at(-1).id);
    const slider = [
      ...host.querySelectorAll('input[aria-orientation="vertical"]'),
    ].find((node) => /volume/i.test(node.getAttribute("aria-label")));
    assert.ok(slider);
    slider.focus();
    const baseline = Number(slider.value);
    slider.onkeydown(new env.KeyboardEvent("keydown", { key: "ArrowUp" }));
    await wait();
    assert.equal(calls.at(-1)[2], baseline + 1);
    assert.equal(document.activeElement, slider);
  }
  if (fixture.case === "007") {
    const chart = snapshot.document.views[0].root.children.find(
      (node) => node.thresholds,
    );
    const before = document.createElement("div");
    drawChart(before, chart, fixture.beforeThreshold, "en");
    const up = host.querySelectorAll(".chart-bar");
    const down = before.querySelectorAll(".chart-bar");
    assert.equal(up.length, down.length);
    const changed = [...up].filter(
      (bar, i) => bar.style.fill !== down[i].style.fill,
    );
    assert.equal(changed.length, 1);
    const index = [...up].indexOf(changed[0]);
    assert.ok(
      Number(changed[0].getAttribute("height")) >
        Number(down[index].getAttribute("height")),
    );
  }
  if (fixture.case === "008") {
    update(fixture.updates[0]);
    assert.deepEqual(
      [
        ...host.querySelectorAll(
          '.meter-track[data-shape="tank"],.meter-track[data-shape="bar"]',
        ),
      ].map((element) => element.style.getPropertyValue("--fraction")),
      ["60%", "60%"],
    );
    assert.match(host.textContent, /130 m³/);
    assert.match(host.textContent, /14 L/);
    dashboard.showView(snapshot.document.views.at(-1).id);
    update(fixture.updates[1]);
    assert.match(host.textContent, /AUS/);
  }
  dashboard.dispose();
  host.remove();
  await writeFile(
    join(dirname(input), `${fixture.case}-layout.json`),
    JSON.stringify(layoutsByWidth, null, 2),
  );
}
console.log(
  "PASS DOM composition and responsive structure for references 001–008 (1280 and 390 CSS pixels)",
);
await env.happyDOM.close();
