import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { Window } from "happy-dom";
import {
  Dashboard,
  profile,
} from "../custom_components/urdash/frontend/dashboard.js";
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
const styles = await readFile(new URL("../custom_components/urdash/frontend/panel.css", import.meta.url), "utf8");
const env = new Window({
  settings: { disableCSSFileLoading: true, disableJavaScriptFileLoading: true },
});
for (const name of ["document", "ResizeObserver"]) globalThis[name] = env[name];
const layouts = {
  "001": { first: [".environment-readouts", ".dashboard-switch-tile", ".flow-svg", ".chart-bar", '[role="switch"]'] },
  "002": {
    columns: 2,
    first: [
      ".meter-ring-fill",
      '[data-shape="segments"]',
      ".chart-bar",
      ".chart-line",
    ],
  },
  "003": {
    first: [
      ".sculpted-header",
      '[data-appearance="sculptedTransport"]',
      '[data-sculpted-temperature]',
      '[data-sculpted-level="percent"]',
      '[data-sculpted-level="speaker"]',
      '[data-dock-icon="profile"]',
    ],
    last: [".chart-bar"],
    dock: true,
    tabletDock: true,
  },
  "004": { first: [".sensor-greeting time", ".sensor-history-card .chart-area", '[data-history-level] input'] },
  "005": {
    first: [
      '[data-appearance="wideIntro"]', '[data-appearance="wideFrame"]',
      '[data-appearance="wideWeatherPhoto"] .layer-backdrop', ".wide-weather-temperature",
      ".wide-hourly .chart-line", ".wide-daily .wide-day-range",
      '[data-appearance="wideMedia"] input[type="range"]',
      '[data-appearance="wideRoomPhoto"] .layer-backdrop',
    ],
  },
  "006": {
    first: [
      ".kiosk-clock", '[data-appearance="kioskRoomPhoto"] .layer-backdrop',
      '[data-shape="bar"]', '[data-kiosk-details="calendar"]',
      '[data-kiosk-details="camera"]', '[data-appearance="kioskEquipment"] .kiosk-stepper',
    ],
  },
  "007": { first: [".chart-bar", ".dark-hour-label", '[data-appearance="darkRooms"]', '[data-appearance="darkOverviewTabs"]'] },
  "008": {
    first: [".utilities-clock", ".utilities-status-clock", '[data-shape="tank"]', '[data-shape="liquidCircle"]'],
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
    const type = profile(width, contract.breakpoints);
    const columns = { phone: 1, tablet: rule.tabletColumns || 2, desktop: rule.columns || 3 }[type];
    if (["001", "002", "003", "004", "005", "006", "007", "008"].includes(fixture.case)) {
      assert.equal(info.columns, "");
      assert.match(styles, /\[data-appearance="energyBoard"\] \{[^}]*grid-template-columns: 373fr 240fr 373fr/);
      assert.equal(host.dataset.profile, type);
    } else {
      assert.match(info.columns, new RegExp(`repeat\\(${columns},`));
    }
    if (rule.dock)
      assert.equal(
        info.navigation,
        fixture.case === "003" ? "dock"
          : { phone: "dock", tablet: rule.tabletDock ? "dock" : "bar", desktop: "rail" }[type],
      );
    if (fixture.case === "008") {
      assert.ok(host.hasAttribute("data-utilities-board"));
      assert.equal(host.querySelectorAll("time.utilities-clock").length, 1);
      assert.equal(host.querySelector('[role="tab"][aria-selected="true"]').textContent, "Heizung");
      assert.match(styles, /utilitiesMatrix"\] \{\s*grid-template-columns: repeat\(4,/);
      assert.match(styles, /data-profile="phone"\].*utilitiesMatrix.*grid-template-columns: minmax\(0, 1fr\)/);
    }
    if (fixture.case === "005") {
      const frame = host.querySelector('[data-appearance="wideFrame"]');
      assert.equal(frame.querySelectorAll(".layer-backdrop").length, 4);
      assert.equal(frame.querySelectorAll(".wide-forecasts > [role=group]").length, 2);
      assert.match(styles, /\[data-appearance="wideFrame"\] \{\s*grid-template-columns: repeat\(16,/);
      assert.match(styles, /\[data-profile="desktop"\] \[data-appearance="wideWeatherPhoto"\] \{ grid-column: 1 \/ 14/);
      assert.match(styles, /\[data-profile="phone"\] \.wide-forecasts,[^}]*grid-template-columns: minmax\(0, 1fr\)/);
    }
    if (fixture.case === "006") {
      assert.ok(host.hasAttribute("data-room-ev-kiosk"));
      assert.deepEqual(
        [...host.querySelector('[data-appearance="kioskColumns"]').children].map((node) => node.dataset.appearance),
        ["kioskRoomPhoto", "kioskCenter", "kioskRight"],
      );
      assert.match(styles, /kioskColumns"\] \{\s*grid-template-columns: repeat\(3,/);
      assert.match(styles, /data-room-ev-kiosk\] \[data-appearance\^="kiosk"\] button \{[^}]*aspect-ratio: auto/);
      assert.match(styles, /data-profile="phone"\] \[data-appearance="kioskColumns"\] \{ grid-template-columns: minmax\(0, 1fr\)/);
    }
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
    const root = host.querySelector('[data-appearance="energyBoard"]');
    assert.equal(root.children.length, 6);
    assert.ok(root.querySelector(".board-clock time"));
    const presence = root.querySelector(".board-presence");
    assert.match(presence.textContent, /ThuisAfwezig/);
    assert.deepEqual([...presence.querySelectorAll("svg")].map((icon) => icon.dataset.icon), ["male", "female"]);
    assert.match(root.querySelector(".board-clock span").textContent, /^\p{Lu}\p{L}+, \d+ \p{Lu}\p{L}+ \d{4}$/u);
    const countdown = root.querySelector(".board-countdown").textContent;
    assert.match(countdown, /GFTover 6 dagen.*Huisvuilover 13 dagen.*Papier & Kartonover 28 dagen/);
    assert.equal(host.querySelectorAll(".chart-bar").length >= 20, true);
    assert.equal(host.querySelectorAll(".chart-axis-label").length, 9);
    const badge = host.querySelector(".chart-annotation");
    assert.equal(badge.textContent, "2");
    const badgeShape = badge.querySelector("rect");
    assert.equal(badgeShape.getAttribute("rx"), "0");
    assert.equal(badgeShape.getAttribute("width"), badgeShape.getAttribute("height"));
    assert.match(root.querySelector(".board-history tbody").textContent, /0,41 kWh/);
    const readings = host.querySelector(".environment-readouts");
    assert.equal(readings.querySelector("h3").textContent, "Welkom");
    assert.deepEqual([...readings.querySelectorAll(".environment-value")].map((out) => out.textContent), ["0°C", "52,0%", "20,7 °C"]);
    const switches = [...host.querySelectorAll(".dashboard-switch-tile:not([data-variant])")];
    assert.deepEqual(switches.map((tile) => tile.querySelector("svg").dataset.icon), ["cake", "dog", "graduation", "shield", "washer", "ev"]);
    assert.deepEqual(switches.map((tile) => tile.getAttribute("aria-checked")), ["true", "false", "false", "true", "false", "false"]);
    assert.equal(root.querySelectorAll("[data-variant=lamp]").length, 6);
    assert.equal(root.querySelector('[aria-label=Studio]').getAttribute("aria-checked"), "true");
    assert.equal(root.querySelectorAll(".board-door[data-state=closed]").length, 3);
    assert.equal(root.querySelectorAll(".board-calendar li").length, 5);
    assert.equal(root.querySelectorAll(".board-calendar time.board-a11y").length, 3);
    assert.match(root.querySelector(".board-calendar time").textContent, /25 jan/);
    assert.match(root.querySelector(".board-calendar [data-new-day] time").textContent, /26 jan/);
    assert.equal(root.querySelector("[data-vertex=battery] svg").dataset.icon, "grid");
    assert.equal(root.querySelector("[data-vertex=solar] svg").dataset.icon, "solar");
    assert.equal(root.querySelector(".topology-connection[data-from=grid]").getAttribute("d"), "M 125 36 L 125 97 C 125 143 117 155 106 155 L 210 155");
    assert.match(root.querySelector(".topology-connection[data-from=battery]").getAttribute("d"), /^M 39 155 L 106 155 L 210 155$/);
    const value = (key) => root.querySelector(`[data-vertex=${key}] .topology-reading`).textContent;
    assert.deepEqual(["solar", "grid", "car", "battery", "house"].map(value), ["0 kW", "1 kW", "0 kW", "+0,5 kW", "0,6 kW"]);
    update(fixture.updates[0]);
    assert.equal(value("grid"), "-0,7 kW");
    assert.equal(value("house"), "0,6 kW");
    update(fixture.updates[1]);
    assert.equal(value("grid"), "0 kW");
    assert.match(root.querySelector('[data-appearance=energyPeaks]').textContent, /9.400,0 W.*616,0 W/);
  }
  if (fixture.case === "002") {
    assert.equal(snapshot.document.views.length, 1);
    const board = host.querySelector('[data-appearance="widgetBoard"]');
    const byName = (name) => board.querySelector(`[data-appearance=${name}]`);
    const reads = (parent) => [...parent.querySelectorAll(".widget-metric-value")].map((el) => el.textContent);
    assert.equal(byName("widgetHero").querySelector("h2").textContent, "Same Style. More to Love.");
    assert.match(styles, /grid-template-columns: minmax\(0, 544fr\) minmax\(0, 322fr\)/);
    const [activity, system, habits, focus] = ["widgetActivityCard", "widgetSystemCard", "widgetHabitsCard", "widgetFocusCard"].map(byName);
    assert.deepEqual([...activity.querySelectorAll(".widget-day")].map((el) => el.textContent), ["M", "T", "W", "T", "F", "S", "S"]);
    assert.equal(activity.querySelectorAll(".chart-bar-track").length, 7);
    assert.equal(activity.querySelectorAll(".chart-bar").length, 7);
    const stats = byName("widgetActivityStats");
    assert.deepEqual(reads(stats), ["4 / 7", "8,240"]);
    assert.deepEqual([...stats.querySelectorAll(".widget-metric-label")].map((el) => el.textContent), ["ACTIVE DAYS", "AVG STEPS"]);
    assert.match(styles, /\[data-appearance="widgetActivityStats"\] \{\s*grid-template-columns: 48% minmax\(0, 1fr\)/);
    assert.match(styles, /\[data-appearance="widgetActivityStats"\] \[data-widget-metric\] \{\s*text-align: start/);
    assert.match(styles, /\[data-appearance="widgetActivityStats"\] > :last-child \{\s*padding-inline-start:/);
    assert.equal(system.querySelectorAll('[data-shape="segments"] i').length, 8);
    assert.equal(system.querySelectorAll('[data-filled="true"]').length, 5);
    assert.equal(system.querySelector(".widget-heading[data-online=true] span").textContent, "ONLINE");
    assert.deepEqual(reads(system), ["78%", "GOOD", "56 GB", "18%"]);
    assert.equal(habits.querySelectorAll(".widget-ring-art .meter-ring-fill").length, 4);
    assert.equal(habits.querySelectorAll(".widget-ring-art .meter-ring-track").length, 4);
    assert.match(styles, /\.widget-ring-art :is\(\.meter-ring-track, \.meter-ring-fill\) \{\s*stroke-width: 2\.5/);
    assert.match(styles, /\.widget-ring-art \.meter-ring-track \{\s*stroke: #dbe2e2/);
    assert.deepEqual(reads(habits), ["5/7", "4/7", "6/7", "3/7"]);
    assert.equal(habits.querySelector('[role="switch"]').getAttribute("aria-label"), "WATER");
    assert.deepEqual(reads(focus), ["72%"]);
    const marker = focus.querySelector('.chart-marker[data-endpoint="end"]');
    const [start, ...curves] = focus.querySelector(".chart-line").getAttribute("d").slice(1).split(" C");
    let [endX, endY] = start.split(",").map(Number);
    let lastSlope;
    assert.equal(curves.length, 7);
    for (const curve of curves) {
      const [x1, y1, x2, y2, x, y] = curve.split(/[ ,]/).map(Number);
      assert.ok([y1, y2].every((point) => point >= Math.min(endY, y) && point <= Math.max(endY, y)));
      const nextSlope = (y1 - endY) / (x1 - endX);
      if (lastSlope !== undefined) assert.ok(Math.abs(nextSlope - lastSlope) < 1e-9);
      lastSlope = (y - y2) / (x - x2);
      [endX, endY] = [x, y];
    }
    assert.deepEqual([Number(marker.getAttribute("cx")), Number(marker.getAttribute("cy"))], [endX, endY]);
    assert.match(styles, /\[data-widget-chart="focus"\] \.chart-marker\[data-endpoint="end"\] \{\s*r: 8px;\s*fill: #ebedf1;\s*stroke: var\(--widget-sage\)/);
    const gap = document.createElement("div");
    drawChart(gap, { shape: "sparkline", interpolation: "smooth", widgetChart: { display: "focus" } }, fixture.focusGap, "en");
    assert.equal(gap.querySelectorAll(".chart-line").length, 2);
    assert.match(gap.textContent, /Missing/);
    for (const event of fixture.updates.slice(0, 1)) update(event);
    assert.deepEqual(reads(habits), ["6/7", "4/7", "6/7", "3/7"]);
    for (const event of fixture.updates.slice(1)) update(event);
    assert.deepEqual(reads(habits), ["5/7", "4/7", "6/7", "3/7"]);
    const previewHost = document.createElement("section");
    const previews = [];
    const previewBoard = new Dashboard(previewHost, contract, (...args) => previews.push(args), () => {}, true, "en");
    previewBoard.event(structuredClone(fixture.snapshot));
    const waterButton = previewHost.querySelector('[role="switch"][aria-label="WATER"]');
    await waterButton.onclick();
    assert.equal(waterButton.getAttribute("aria-checked"), "true");
    assert.equal(waterButton.querySelector(".widget-metric-value").textContent, "5/7 · Simulated");
    assert.deepEqual(previews, []);
    await waterButton.onclick();
    assert.equal(waterButton.getAttribute("aria-checked"), "false");
    previewBoard.dispose();
  }
  if (fixture.case === "003") {
    const part = (name) => host.querySelector(`[data-appearance="sculpted${name}"]`);
    assert.deepEqual([...part("Board").children].map((el) => el.dataset.appearance ?? "header"), [
      "header", "sculptedUpper", "sculptedLower",
    ]);
    const clock = part("Board").querySelector("time[datetime]");
    const expectedClock = new Intl.DateTimeFormat("en", {
      hourCycle: "h23", hour: "2-digit", minute: "2-digit", timeZone: "Asia/Taipei",
    }).format(new Date(clock.dateTime));
    assert.equal(clock.textContent, expectedClock.replace(":", "."));
    assert.equal(clock.getAttribute("aria-label"), expectedClock);
    assert.equal(part("Board").querySelectorAll(".sculpted-dots i").length, 4);
    assert.match(part("Media").textContent, /Number one for me.*Maher Zain/);
    assert.ok(host.querySelector('[data-variant="sculpted"][aria-label="Wi-Fi"][aria-checked=true]'));
    assert.ok(host.querySelector('[data-control-icon="bluetooth"]:disabled'));
    assert.equal(host.querySelector('[data-sculpted-temperature] .reading-value').textContent, "24°");
    const outlook = part("Weather").querySelector('[data-display="outlook"]');
    assert.match(outlook.textContent, /a little rain.*Tomorrow’s thunderstorm/);
    assert.equal(part("Conditions").querySelector('[role="img"]').getAttribute("aria-label"), "a little rain");
    const [brightness, volume] = part("Levels").querySelectorAll('input[aria-orientation="vertical"]');
    assert.deepEqual([brightness.value, volume.value], ["35", "69"]);
    assert.equal(volume.parentElement.querySelector("[data-icon=speaker]").getAttribute("aria-hidden"), "true");
    assert.equal(brightness.parentElement.style.getPropertyValue("--sculpted-level"), "0.35");
    const transport = part("Transport");
    const pause = transport.querySelector('[data-control-icon="pause"]');
    const play = transport.querySelector('[data-control-icon="play"]');
    assert.equal(play.hidden, true);
    assert.equal(pause.hidden, false);
    pause.focus();
    await pause.onclick();
    const pauseAction = Object.entries(snapshot.controls).find(([id]) => id.endsWith("_pause_media"));
    assert.equal(calls.at(-1)[1], pauseAction[0]);
    update(fixture.updates[0]);
    assert.equal(pause.hidden, true);
    assert.equal(document.activeElement, play);
    update(fixture.updates[1]);
    assert.equal(brightness.value, "35");
    assert.equal(volume.value, "35");
    volume.focus();
    volume.dispatchEvent(new env.KeyboardEvent("keydown", { key: "ArrowUp", cancelable: true }));
    await wait();
    assert.equal(calls.at(-1)[2], 36);
    assert.equal(volume.value, "36");
    dashboard.resize(390);
    assert.equal(document.activeElement, volume);
    assert.equal(volume.parentElement.style.getPropertyValue("--sculpted-level"), "0.36");
    const nav = host.querySelector('nav[aria-label="Dashboard views"]');
    assert.equal(nav.querySelectorAll("button").length, 5);
    assert.equal(nav.querySelectorAll("button:disabled").length, 3);
    assert.ok(nav.querySelector('[data-dock-icon="telephone"]').title);
    nav.querySelector('[data-dock-icon="messages"]').onclick();
    await wait();
    assert.ok(part("ForecastView").querySelector(".chart-bar"));
    host.querySelector('[data-dock-icon="profile"]').onclick();
    assert.equal(document.activeElement.dataset.dockIcon, "profile");
    const preview = document.createElement("section");
    const simulated = [];
    const previewBoard = new Dashboard(preview, contract, () => assert.fail("Preview invoked HA"),
      (message) => simulated.push(message), true, "en", async () => fixture.missingTomorrow, "Asia/Taipei");
    previewBoard.event(structuredClone(fixture.snapshot));
    await wait();
    assert.match(preview.querySelector('[data-display="outlook"]').textContent, /Tomorrow’s forecast unavailable/);
    const simulatedLevel = preview.querySelector('[aria-label="Brightness"]');
    simulatedLevel.onpointerdown({ preventDefault() {} });
    simulatedLevel.value = "48";
    simulatedLevel.oninput();
    simulatedLevel.onpointerup();
    await simulatedLevel.onchange();
    assert.match(simulatedLevel.getAttribute("aria-valuetext"), /48%.*Simulated/);
    assert.ok(simulated[0].includes("Simulated · Brightness"));
    previewBoard.dispose();
    assert.match(styles, /\[data-sculpted-level\]:focus-within \{/);
    assert.match(styles, /\[data-sculpted-board\] \{[^}]*--sculpted-surface: #ebeeee;[^}]*--sculpted-card:/);
    assert.match(styles, /\.sculpted-header > div:last-child > :first-child \{\s*color: var\(--sculpted-icon\)/);
    assert.match(styles, /\[aria-checked="true"\] svg\[data-icon="wifi"\] \{\s*color: #2185a8/);
    assert.match(styles, /\.sculpted-weather-part\[data-display="icon"\] \.tile-icon-outline \{\s*stroke-width: 1\.4/);
    assert.match(styles, /\[data-sculpted-level="percent"\] \.reading-value \{[^}]*color: #fff;/);
    assert.match(styles, /\[data-sculpted-level="speaker"\] > svg \{[^}]*color: #fff;/);
  }
  if (fixture.case === "006") {
    assert.equal(snapshot.document.views.length, 1);
    assert.match(host.querySelector(".kiosk-clock").textContent, /\d{2}:\d{2}\d{2}/);
    assert.match(host.querySelector(".kiosk-header-weather").textContent, /24,8 °C.*Klare Nacht/);
    assert.equal(host.querySelectorAll('[data-presence="home"]').length, 2);
    assert.match(host.querySelector('[data-appearance="kioskRoomStats"]').textContent, /26,18 °C/);
    assert.match(host.querySelector('[data-appearance="kioskEV"]').textContent, /5,10 kW.*Fiat.*21:11.*9 min.*78,6%/);
    assert.match(styles, /kioskEV"\] > :is\(figure, svg\) \{[^}]*height: calc\(100% \+ 36px\)/);
    assert.equal(host.querySelector(".kiosk-calendar-day").textContent, "1");
    assert.equal(host.querySelector(".kiosk-calendar-month").textContent, "SEP");
    const calendar = host.querySelector('[data-kiosk-details="calendar"]');
    assert.deepEqual([...calendar.children].map((element) => element.localName), ["h3", "p", "button"]);
    assert.equal(calendar.querySelector("h3").textContent, "Kalender");
    assert.equal(calendar.querySelector("button").textContent, "Kalender anzeigen");
    assert.match(styles, /kiosk-details="calendar"\] \{\s*grid-template:\s*"title date"[^\n]+\n\s*"open open"/);
    assert.match(styles, /kiosk-details="calendar"\] > h3 \{ grid-area: title/);
    assert.match(styles, /kiosk-details="calendar"\] > p \{ grid-area: date/);
    assert.match(styles, /kiosk-details="calendar"\] > button \{\s*grid-area: open;\s*width: 100%;\s*border-radius: 999px/);
    const roomStats = host.querySelector('[data-appearance="kioskRoomStats"]');
    assert.deepEqual([...roomStats.querySelectorAll(":scope > svg")].map((icon) => icon.dataset.icon),
      ["sparkles", "kioskStatus"]);
    assert.match(styles, /kioskRoomPhoto"\] > \.layer-backdrop img \{\s*filter: grayscale\(1\)/);
    assert.doesNotMatch(styles.match(/\[data-appearance="kioskRoomStats"\] \{[^}]+/)[0], /background/);
    const shortcuts = host.querySelector('[data-appearance="kioskRoomShortcuts"]');
    const labels = [...shortcuts.children].map((pill) => pill.getAttribute("aria-label") || pill.querySelector("strong")?.textContent || pill.textContent);
    assert.deepEqual(labels, ["Lampe 1", "Ambiente", "Küchenfenster", "Balkon", "TV", "Dyson Cool", "Dyson Pure"]);
    for (const index of [2, 3]) {
      assert.equal(shortcuts.children[index].dataset.kioskPill, "plain");
      assert.notEqual(shortcuts.children[index].localName, "button");
      assert.match(shortcuts.children[index].title, /Offen|Geschlossen/);
    }
    assert.match(styles, /kioskRoomShortcuts"\],\s*\[data-appearance="kioskFoot"\] \{ grid-template-columns: repeat\(4,/);
    const access = host.querySelector('[data-appearance="kioskAccess"]');
    assert.deepEqual([...access.querySelectorAll("svg")].map((icon) => icon.dataset.icon), ["lock", "door", "moon"]);
    assert.equal(access.children[1].disabled, true);
    assert.match(access.firstElementChild.title, /Geschlossen/);
    const footer = host.querySelector('[data-appearance="kioskFoot"]');
    assert.equal(footer.children.length, 4);
    assert.equal(footer.children[2].dataset.kioskPill, "plain");
    assert.match(footer.children[2].title, /Temperatur · 26,2 °C/);
    assert.match(styles, /\[data-kiosk-pill\] \.reading-value,[\s\S]+?clip-path: inset\(50%\)/);
    const mediaButtons = [...host.querySelectorAll("button[data-kiosk-action-icon]")];
    assert.deepEqual(mediaButtons.map((button) => button.dataset.kioskActionIcon), ["headphones", "tv", "broom", "bubbles"]);
    assert.deepEqual(mediaButtons.map((button) => button.getAttribute("aria-label")),
      ["Musik pausieren", "TV abspielen", "Reinigen", "Zur Station zurückkehren"]);
    assert.ok(mediaButtons.every((button) => button.textContent === ""));
    assert.match(styles, /\[data-kiosk-details\] button \{ grid-row: 3/);
    assert.match(styles, /\.kiosk-calendar-day \{[^}]*line-height: 1\.1/);


    const lights = host.querySelector('[data-appearance="kioskLights"]');
    const equipment = host.querySelector('[data-appearance="kioskEquipment"]');
    assert.equal(lights.querySelector('[aria-selected="true"]').textContent, "Andere");
    assert.equal(equipment.querySelector('[aria-selected="true"]').textContent, "Dyson Cool");
    const [cool, pure] = equipment.querySelectorAll('[role="tab"]');
    const panel = (tab) => equipment.querySelector("#" + tab.getAttribute("aria-controls"));
    const step = (tab) => panel(tab).querySelector(".kiosk-stepper button");
    const readout = (tab) => panel(tab).querySelector(".kiosk-stepper .reading-value");
    const nodes = new Map();
    const collect = (node) => {
      nodes.set(node.id, node);
      node.children?.forEach(collect);
      node.panels?.forEach(({ root }) => collect(root));
    };
    collect(snapshot.document.views[0].root);
    const coolControl = nodes.get("kiosk_equipment_fan1_speed");
    const pureControl = nodes.get("kiosk_equipment_fan2_speed");
    const apply = (values) => dashboard.event({ kind: "update", revisionId: snapshot.revisionId, values });
    assert.equal(readout(cool).textContent, "10");
    const fanStatus = (tab) => panel(tab).querySelector('[data-appearance="kioskEquipmentReadout"] .reading-value');
    assert.equal(fanStatus(cool).textContent, "Ein · 10");
    const oscillation = panel(cool).querySelector('[aria-label="Oszillation"]');
    assert.equal(oscillation.dataset.variant, "kioskNeutral");
    assert.equal(oscillation.getAttribute("aria-checked"), "true");
    const fanActions = panel(cool).querySelector('[data-appearance="kioskEquipmentActions"]');
    assert.deepEqual([...fanActions.querySelectorAll("button")].map((button) =>
      button.querySelector("strong")?.textContent ?? button.textContent),
    ["+", "−", "Nachtmodus", "Oszillation"]);
    assert.equal(fanActions.querySelectorAll("button svg").length, 0);
    assert.match(styles, /kioskEquipmentActions"\]:has\(\.kiosk-stepper\) button \{[^}]*height: 44px;\s*border-radius: 999px/);
    await oscillation.onclick();
    assert.deepEqual(calls.at(-1), [snapshot.revisionId, nodes.get("kiosk_equipment_fan1_oscillate").actionId, false]);
    assert.match(styles, /button\[data-variant="kioskNeutral"\] \{\s*background: #fff/);
    await mediaButtons[0].onclick();
    assert.deepEqual(calls.at(-1), [snapshot.revisionId, nodes.get("kiosk_player_pause").actionId, null]);
    const replies = new Map();
    dashboard.relativeStep = (rev, action, direction) => {
      calls.push([rev, action, direction]);
      return new Promise((resolve) => replies.set(action, resolve));
    };
    step(cool).focus();
    step(cool).click();
    await wait();
    assert.equal(document.activeElement, step(cool));
    assert.deepEqual(calls.at(-1), [snapshot.revisionId, coolControl.actionId, "up"]);
    step(cool).click(); // Queue one more press, then switch away before it is sent.
    cool.focus();
    cool.onkeydown(new env.KeyboardEvent("keydown", { key: "ArrowRight" }));
    assert.equal(document.activeElement, pure);
    assert.ok(panel(cool).hidden);
    assert.equal(readout(pure).textContent, "30");
    step(pure).click();
    await wait();
    assert.deepEqual(calls.at(-1), [snapshot.revisionId, pureControl.actionId, "up"]);
    apply({ [coolControl.bindingId]: { status: "ready", value: 11, unit: "%" } });
    replies.get(coolControl.actionId)({ status: "accepted", value: 11 });
    await wait();
    assert.equal(calls.filter(([, action]) => action === coolControl.actionId).length, 1);
    assert.equal(readout(cool).textContent, "11");
    assert.equal(fanStatus(cool).textContent, "Ein · 11");
    apply({ [pureControl.bindingId]: { status: "unavailable" } });
    replies.get(pureControl.actionId)({ status: "at_limit", value: 30 });
    await wait();
    assert.equal(readout(pure).textContent, "Unavailable");
    assert.equal(step(pure).getAttribute("aria-disabled"), "true");

    const charge = nodes.get("kiosk_charge").bindingId;
    for (const update of fixture.updates) if (update.values[charge]) dashboard.event(update);
    assert.match(host.querySelector('[data-appearance="kioskEV"] > .tile').textContent, /76%/);

    const messages = [], preview = document.createElement("section");
    document.body.append(preview);
    const previewBoard = new Dashboard(
      preview, contract, () => assert.fail("Preview called a device"),
      (message) => messages.push(message), true, "de-DE", undefined, "Asia/Taipei",
    );
    previewBoard.event(structuredClone(fixture.snapshot));
    const plus = preview.querySelector(".kiosk-stepper button");
    plus.click();
    await wait();
    assert.match(plus.parentElement.querySelector(".reading-value").textContent, /11.*Simulated/);
    plus.click();
    await wait();
    assert.match(plus.parentElement.querySelector(".reading-value").textContent, /12.*Simulated/);
    assert.match(messages.at(-1), /Simulated.*12/);
    previewBoard.dispose();

    const camera = host.querySelector('[aria-label="Kamera anzeigen"]');
    assert.deepEqual([...camera.querySelectorAll(".kiosk-camera-faces > span")].map((face) => face.textContent), ["👦", "👶"]);
    assert.ok(camera.parentElement.querySelector("p").classList.contains("kiosk-visually-hidden"));
    const cameraBinding = nodes.get("kiosk_camera").bindingId;
    const native = [];
    dashboard.requestDetails = async (revision, binding) => {
      assert.equal(revision, snapshot.revisionId);
      assert.equal(binding, cameraBinding);
      return { entityId: "camera.kiosk" };
    };
    dashboard.nativeDetails = (entity) => native.push(entity);
    await camera.onclick();
    assert.deepEqual(native, ["camera.kiosk"]);
    apply({ [cameraBinding]: { status: "unavailable" } });
    assert.equal(camera.disabled, true);
    assert.equal(camera.parentElement.querySelector("p").textContent, "Nicht verfügbar");
    assert.ok(!camera.parentElement.querySelector("p").classList.contains("kiosk-visually-hidden"));
    assert.deepEqual(native, ["camera.kiosk", null]);
  }
  if (fixture.case === "004") {
    assert.equal(snapshot.document.views.length, 1);
    assert.equal(host.querySelector(".sensor-page-nav button").textContent, "Home");
    assert.equal(host.querySelector(".sensor-page-edge").getAttribute("aria-hidden"), "true");
    const hero = host.querySelector(".sensor-greeting");
    assert.equal(hero.querySelector("strong").textContent, "Jeremy");
    assert.match(hero.querySelector("time").textContent, /^(0[1-9]|1[0-2]):[0-5]\d\s?[AP]M/);
    const artwork = hero.querySelector('[role="img"]');
    assert.equal(artwork.getAttribute("aria-label").toLowerCase(), "partly cloudy");
    assert.deepEqual([...artwork.querySelectorAll("svg")].map((icon) => icon.dataset.icon), ["historySun", "cloud"]);
    const cards = [...host.querySelectorAll("[data-appearance=sensorHistoryPair] .sensor-history-card")];
    assert.deepEqual(cards.map((card) => card.querySelector("h3").textContent), ["Backyard", "Humidity"]);
    assert.deepEqual(cards.map((card) => card.querySelector(".sensor-card-current").textContent), ["72.1°F", "88%"]);
    const expectedExtrema = [
      ["63.1 °F", "4:10 AM", "82.2 °F", "12:43 PM"],
      ["58 %", "11:29 AM", "94 %", "8:23 PM"],
    ];
    for (const [index, card] of cards.entries()) {
      assert.deepEqual([...card.querySelectorAll(".sensor-card-extrema dd")].map((dd) =>
        dd.textContent.replace(/\s+/g, " ")), expectedExtrema[index]);
      assert.equal(card.querySelectorAll(".sensor-card-extrema time[datetime]").length, 2);
      assert.equal(card.querySelectorAll(".chart-area").length, 1);
      const line = card.querySelector(".chart-line");
      assert.match(line.getAttribute("d"), /^M0,[\d.]+ C.* 320,[\d.]+$/);
      assert.equal(card.querySelector("stop").getAttribute("stop-color"), ["#E98550", "#46A5D9"][index]);
      assert.match(card.querySelector(".chart-area").style.fill, /^url\(#chart-paint-/);
      assert.equal(card.querySelector(".chart-svg").getAttribute("preserveAspectRatio"), "none");
      const node = snapshot.document.views[0].root.children[1].children[index];
      const gapped = structuredClone(fixture.series[node.bindingId]);
      gapped.points[12].value = null;
      const missing = document.createElement("div");
      drawChart(missing, node, gapped, "en");
      assert.equal(missing.querySelectorAll(".chart-area").length, 2);
      assert.match(missing.querySelector("details tbody").textContent, /Missing/);
    }
    assert.notEqual(cards[0].querySelector(".chart-line").style.stroke, cards[1].querySelector(".chart-line").style.stroke);
    assert.match(styles, /\[data-appearance="sensorHistoryPair"\] \{\s*grid-template-columns: repeat\(2,/);
    assert.equal(host.querySelector("[data-appearance=sensorHistoryLights] h3").textContent, "Living Room");
    const [dimmer, sconce] = host.querySelectorAll('[role="switch"]');
    const level = host.querySelector("[data-history-level] input");
    assert.equal(dimmer.textContent, "Living room light switch10%");
    assert.equal(sconce.textContent, "Living room sconce switchOff");
    const panelStyles = document.createElement("style");
    panelStyles.textContent = styles;
    document.head.append(panelStyles);
    for (const row of [dimmer, sconce]) {
      for (const selector of [".history-light-text", ".history-light-caption"]) {
        const textStyle = env.getComputedStyle(row.querySelector(selector));
        assert.match(textStyle.color, /^(#151921|rgb\(21, 25, 33\))$/);
        assert.equal(textStyle.textAlign, "start");
      }
    }
    assert.match(env.getComputedStyle(dimmer.querySelector(".history-light-icon")).color, /^(#ec854d|rgb\(236, 133, 77\))$/);
    assert.match(env.getComputedStyle(sconce.querySelector(".history-light-icon")).color, /^(#66696b|rgb\(102, 105, 107\))$/);
    panelStyles.remove();
    assert.equal(sconce.getAttribute("aria-checked"), "false");
    assert.equal(level.value, "10");
    assert.equal(level.parentElement.style.getPropertyValue("--history-level"), "10%");
    await dimmer.onclick();
    assert.match(calls.at(-1)[1], /_power$/);
    update(fixture.updates[0]);
    assert.equal(level.value, "18");
    update(fixture.updates[1]);
    assert.equal(dimmer.getAttribute("aria-checked"), "false");
    assert.match(dimmer.textContent, /Off$/);
    assert.equal(sconce.getAttribute("aria-checked"), "false");
    level.focus();
    level.value = "21";
    level.oninput();
    await level.onchange();
    assert.match(calls.at(-1)[1], /_brightness$/);
    assert.equal(calls.at(-1)[2], 21);
    assert.equal(level.parentElement.style.getPropertyValue("--history-level"), "21%");
    update(fixture.updates.at(-2));
    assert.deepEqual(cards.map((card) => card.querySelector(".sensor-card-current").textContent), ["73.2°F", "88%"]);
    update(fixture.updates.at(-1));
    assert.equal(cards[0].querySelector(".sensor-card-current").textContent, "72.1°F");
    const preview = document.createElement("section");
    const simulated = [];
    const previewBoard = new Dashboard(preview, contract, () => assert.fail("Preview invoked HA"),
      (message) => simulated.push(message), true, "en",
      async (_revision, key) => fixture.series[key], "Asia/Taipei");
    previewBoard.event(structuredClone(fixture.snapshot));
    await wait();
    const previewLevel = preview.querySelector("[data-history-level] input");
    previewLevel.value = "28";
    previewLevel.oninput();
    await previewLevel.onchange();
    assert.match(previewLevel.getAttribute("aria-valuetext"), /28.*Simulated/);
    assert.match(simulated[0], /Simulated.*brightness/);
    previewBoard.dispose();
  }
  if (fixture.case === "005") {
    assert.equal(host.querySelector('[data-appearance="wideIntro"] h2').textContent, "Wide screen");
    assert.equal(host.querySelector('[data-appearance="wideIntro"] p:last-child').textContent,
      "On wide screens your dashboard fills\nthe whole width, with 16 columns.");
    const panelStyles = document.createElement("style");
    panelStyles.textContent = styles;
    document.head.append(panelStyles);
    const greeting = host.querySelector('[data-appearance="wideGreeting"] time');
    assert.equal(env.getComputedStyle(greeting).backgroundColor, "transparent");
    assert.equal(host.querySelector(".wide-weather-temperature").textContent, "16°");
    assert.equal(host.querySelector(".wide-weather-condition").textContent, "Partly cloudy · 18° / 9°");
    assert.ok(host.querySelector('.wide-hour-chart linearGradient[gradientUnits="userSpaceOnUse"]'));
    const start = host.querySelector(".wide-hour-start");
    assert.match(env.getComputedStyle(start).aspectRatio, /^1(?:\s*\/\s*1)?$/);
    assert.equal(env.getComputedStyle(start).borderRadius, "50%");
    assert.match(start.style.left, /%$/);
    assert.match(start.style.top, /%$/);
    assert.equal(host.querySelector('.wide-hour-chart .chart-marker[data-endpoint="start"]'), null);
    assert.ok(host.querySelector('.wide-hour-chart .chart-line[vector-effect="non-scaling-stroke"]'));
    assert.deepEqual([...host.querySelectorAll(".wide-hour-labels strong")].map((node) => node.textContent),
      ["15°", "18°", "19°", "19°", "18°", "15°", "13°", "10°", "9°"]);
    assert.deepEqual([...host.querySelectorAll(".wide-hour-times time")].slice(1).map((node) => node.textContent),
      ["12 PM", "2 PM", "4 PM", "6 PM", "8 PM", "10 PM", "12 AM", "2 AM"]);
    assert.deepEqual([...host.querySelectorAll(".wide-day-low")].map((node) => node.textContent), ["9°", "9°", "8°", "8°"]);
    assert.deepEqual([...host.querySelectorAll(".wide-rain")].map((node) => node.textContent), ["", "20%", "", "20%"]);
    const media = host.querySelector('[data-appearance="wideMedia"]');
    assert.match(media.textContent, /Chill Station.*Lo-fi Beats/);
    const disclosure = media.querySelector(".wide-volume-disclosure");
    const summary = disclosure.querySelector("summary");
    const slider = disclosure.querySelector('input[type="range"]');
    assert.equal(summary.textContent, "40%");
    assert.ok(summary.querySelector('[data-icon="speaker"]'));
    assert.equal(disclosure.open, false);
    assert.equal(env.getComputedStyle(slider.parentElement).display, "none");
    summary.click();
    assert.equal(disclosure.open, true);
    slider.focus();
    slider.value = "42";
    slider.oninput();
    await slider.onchange();
    assert.match(calls.at(-1)[1], /_volume$/);
    assert.equal(calls.at(-1)[2], 42);
    assert.equal(summary.textContent, "42%");
    slider.dispatchEvent(new env.KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    assert.equal(disclosure.open, false);
    assert.equal(document.activeElement, summary);
    const [hallway, garden] = host.querySelectorAll('button[role="switch"]');
    assert.deepEqual([hallway, garden].map((node) => node.querySelector(".wide-switch-state").textContent), ["Off", "Off"]);
    assert.ok([hallway, garden].every((node) => node.querySelector('[data-icon="bulbOutline"] .tile-icon-outline')));
    await hallway.onclick();
    assert.match(calls.at(-1)[1], /_active$/);
    update(fixture.updates[0]);
    assert.equal(hallway.getAttribute("aria-checked"), "true");
    assert.equal(garden.getAttribute("aria-checked"), "false");
    const scene = [...host.querySelectorAll("button")].find((node) => node.textContent === "Good Morning");
    await scene.onclick();
    assert.match(calls.at(-1)[1], /_activate_scene$/);
    const humidity = host.querySelector('[data-appearance="wideBathroom"] .reading-value');
    assert.equal(humidity.textContent, "51%");
    assert.equal(humidity.querySelector("small").textContent, "%");
    panelStyles.remove();
    const rooms = [...host.querySelectorAll(".wide-room-readings")];
    assert.deepEqual(rooms.map((node) => node.querySelector("h3").textContent), ["Living Room", "Kitchen", "Bedroom"]);
    assert.deepEqual(rooms.map((node) => node.querySelector("p").textContent),
      ["20.0° ·  47%", "19.8° ·  48%", "19.9° ·  45%"]);
    update(fixture.updates.at(-2));
    assert.match(rooms[1].textContent, /21.4°/);
    assert.match(rooms[0].textContent, /20.0°/);
    const preview = document.createElement("section");
    const simulated = [];
    const previewBoard = new Dashboard(preview, contract, () => assert.fail("Preview called HA"),
      (message) => simulated.push(message), true, "en",
      async (_revision, key) => fixture.series[key], "Asia/Taipei");
    previewBoard.event(structuredClone(fixture.snapshot));
    await wait();
    await preview.querySelector('[aria-label="Hallway"]').onclick();
    assert.match(preview.querySelector(".wide-switch-state").textContent, /Simulated/);
    assert.ok(simulated[0].includes("Hallway"));
    const previewSlider = preview.querySelector(".wide-volume-disclosure input");
    preview.querySelector(".wide-volume-summary").click();
    previewSlider.value = "48";
    previewSlider.oninput();
    await previewSlider.onchange();
    assert.equal(preview.querySelector(".wide-volume-value").textContent, "48%");
    assert.match(simulated.at(-1), /Simulated.*Volume/);
    previewBoard.dispose();
  }
  if (fixture.case === "007") {
    assert.equal(host.dataset.colorScheme, "dark");
    const topbar = host.querySelector(".dark-topbar");
    assert.equal(topbar.querySelectorAll('[role="tab"]').length, 10);
    assert.deepEqual(
      [...topbar.querySelectorAll('[role="img"]')].map((mark) => mark.getAttribute("aria-label")),
      ["Add", "Search", "Messages", "Edit"],
    );
    assert.equal(topbar.querySelectorAll(".dark-top-marks :is(button, [tabindex])").length, 0);
    const [hero, favorites, status, rooms] = host.querySelector('[data-appearance="darkHome"]').children;
    assert.match(hero.textContent, /Jayday.*lightning-rainy, 22° · H 23° L 15°.*7 on.*1 open/);
    assert.match(favorites.textContent, /Favorites.*All Lights.*Home Mode.*Guest Mode.*Movie Mode.*Good Night.*Night Mode/);
    assert.match(status.textContent, /Status.*Paused · Season off.*1.63 NOK\/kWh.*Kitchen window open.*Ex-Factor.*Lauryn Hill/);
    assert.match(rooms.textContent, /Rooms.*Living Room.*22.3°C · 55.0%.*5 lights on.*Kitchen.*Window open.*Guest Room/);
    const statusHeading = status.querySelector(".dark-group-heading");
    const roomsHeading = rooms.querySelector(".dark-group-heading");
    for (const [heading, title, marks] of [
      [statusHeading, "Status", ["Fan", "Gate"]],
      [roomsHeading, "Rooms", ["Living Room", "Kitchen", "Bedroom", "Hallway"]],
    ]) {
      assert.equal(heading.querySelector("h3").textContent, title);
      assert.equal(heading.querySelector("h3 > svg.dark-heading-icon").getAttribute("aria-hidden"), "true");
      assert.deepEqual([...heading.querySelectorAll('[role="img"]')].map((mark) => mark.getAttribute("aria-label")), marks);
      assert.equal(heading.querySelectorAll(".dark-group-marks :is(button, [tabindex])").length, 0);
    }
    assert.notEqual(
      statusHeading.querySelector(".dark-heading-icon path").getAttribute("d"),
      roomsHeading.querySelector(".dark-heading-icon path").getAttribute("d"),
    );
    assert.equal(host.querySelectorAll(".chart-bar").length, 24);
    assert.deepEqual([...host.querySelectorAll(".dark-hour-label")].map((tick) => tick.textContent), ["00", "06", "12", "18"]);
    const chart = snapshot.document.views[0].root.panels[0].root.children[0].children[1];
    const before = document.createElement("div"), after = document.createElement("div");
    drawChart(before, chart, fixture.beforeThreshold, "en");
    drawChart(after, chart, fixture.afterThreshold, "en");
    const original = [...before.querySelectorAll(".chart-bar")];
    const changed = [...after.querySelectorAll(".chart-bar")];
    assert.equal(original.length, 24);
    assert.equal(changed.filter((bar, index) => bar.style.fill !== original[index].style.fill).length, 1);
    assert.ok(Number(changed[9].getAttribute("height")) > Number(original[9].getAttribute("height")));

    const guest = favorites.querySelector('[aria-label="Guest Mode"]');
    await guest.onclick();
    const guestNode = snapshot.document.views[0].root.panels[0].root.children[1].children[1].children[3];
    assert.deepEqual(calls.at(-1), [snapshot.revisionId, guestNode.actionId, true]);

    const closed = fixture.updates.find((event) => event.values.dark_open?.value === 0);
    update(closed);
    assert.match(rooms.textContent, /Kitchen.*Window closed/);
    assert.match(status.textContent, /Security.*Kitchen window closed/);
    assert.match(rooms.textContent, /Guest Room.*21.6°C · 56.3%/);
    const [home, living] = host.querySelectorAll('[data-appearance="darkOverviewTabs"] [role="tab"]');
    home.focus();
    home.onkeydown(new env.KeyboardEvent("keydown", { key: "ArrowRight" }));
    assert.equal(document.activeElement, living);
    assert.equal(living.getAttribute("aria-label"), "Living Room");
    assert.equal(living.getAttribute("aria-selected"), "true");

    const preview = document.createElement("section");
    const announcements = [];
    const previewBoard = new Dashboard(preview, contract, () => assert.fail("Preview sent a device action"),
      (message) => announcements.push(message), true, "en", async () => fixture.beforeThreshold, "Asia/Taipei");
    previewBoard.event(structuredClone(fixture.snapshot));
    await preview.querySelector('[aria-label="Guest Mode"]').onclick();
    assert.match(announcements.at(-1), /Simulated · Guest Mode.*true/);
    previewBoard.dispose();
  }
  if (fixture.case === "008") {
    const heatingTab = host.querySelector('[role="tab"][aria-label="Heizung"]');
    const heating = host.querySelector('[role="tabpanel"]:not([hidden])');
    const oilFills = () => [...heating.querySelectorAll('.meter-track[data-shape="tank"],.meter-track[data-shape="bar"]')]
      .map((element) => element.style.getPropertyValue("--fraction"));
    assert.match(heating.querySelector(".meter-liquid-wave path").getAttribute("d"), /^M0,/);
    assert.deepEqual(oilFills(), ["36%", "36%"]);
    update(fixture.updates.find((event) => event.values[fixture.oilBinding]?.value === 60));
    assert.deepEqual(oilFills(), ["60%", "60%"]);
    assert.match(heating.textContent, /Vorlauf33\.2 °C.*Rücklauf30\.7 °C.*Warmwasser39\.9 °C/);
    assert.match(heating.textContent, /Heizöl-Tank.*2\.182 Liter.*547 mm.*532.*559.*550.*123\.3.*593/);
    assert.match(heating.textContent, /Luftfeuchte64 %.*Klima.*warm.*Energie.*2 W.*93\.16 kWh.*0\.81 kWh/);
    assert.match(heating.textContent, /Jahresverbrauch 202634\.008 m³.*Tagesverbrauch18 L.*25\.1 °C/);
    const residents = host.querySelector('[data-appearance="utilitiesResidents"]');
    assert.match(residents.textContent, /FrankZuhause.*NicoleUnterwegs/);
    const stylesheet = document.createElement("style");
    stylesheet.textContent = styles;
    document.head.append(stylesheet);
    const climate = heating.querySelector('[data-appearance="utilitiesClimate"]');
    assert.match(env.getComputedStyle(climate).background, /linear-gradient.*#461b22/);
    const oilHeading = heating.querySelector('[data-appearance="utilitiesOil"] > h3');
    assert.equal(env.getComputedStyle(oilHeading).whiteSpace, "nowrap");
    for (const resident of residents.children) {
      const avatar = resident.querySelector(".dark-card-icon");
      const name = resident.querySelector(".dark-card-title");
      assert.ok(Number(env.getComputedStyle(avatar).gridRow) < Number(env.getComputedStyle(name).gridRow));
      assert.equal(env.getComputedStyle(avatar.querySelector("svg")).width, "49px");
      assert.ok(avatar.querySelectorAll("path[fill]").length > 1);
    }
    stylesheet.remove();
    assert.equal(heating.querySelectorAll('[data-battery-status="normal"]').length, 6);
    const battery = heating.querySelector('[data-utility-card="battery"] .dark-card-reading');
    assert.match(battery.textContent, /NORMAL.*86 %/);
    update({ kind: "update", revisionId: snapshot.revisionId, values: {
      [fixture.batteryBinding]: { status: "ready", value: 12, unit: "%" },
    } });
    assert.equal(battery.dataset.batteryStatus, "low");
    update({ kind: "update", revisionId: snapshot.revisionId, values: {
      [fixture.batteryBinding]: { status: "unavailable" },
    } });
    assert.equal(battery.textContent, "—");
    assert.equal(battery.hasAttribute("data-battery-status"), false);
    const emergency = heating.querySelector('[aria-label="Notschalter"]');
    assert.equal(emergency.getAttribute("aria-checked"), "true");
    assert.equal(emergency.querySelector(".utility-switch-state").textContent, "AN");
    assert.equal(host.dataset.colorScheme, "dark");
    assert.equal(emergency.dataset.darkTone, "green");
    assert.deepEqual([...heating.querySelectorAll('[role="switch"]')].map((item) => item.getAttribute("aria-label")),
      ["Pumpe", "Licht", "Stromkreis", "Notschalter"]);
    for (const [checked, label] of [[false, "AUS"], [true, "AN"]]) {
      const change = fixture.updates.find(
        (event) => event.values[fixture.emergencyBinding]?.value === checked,
      );
      assert.ok(change);
      update(change);
      assert.equal(emergency.getAttribute("aria-checked"), String(checked));
      assert.equal(emergency.querySelector(".utility-switch-state").textContent, label);
    }
    const tabs = snapshot.document.views[0].root.children.find((node) => node.type === "tabs");
    const equipment = tabs.panels.find((panel) => panel.id === "heating").root.children
      .find((node) => node.appearance === "utilitiesEquipment");
    const pumpAction = equipment.children.find((node) => node.bindingId === fixture.pumpBinding).actionId;
    await heating.querySelector('[aria-label="Pumpe"]').onclick();
    assert.deepEqual(calls.at(-1), [snapshot.revisionId, pumpAction, true]);
    heatingTab.focus();
    heatingTab.onkeydown(new env.KeyboardEvent("keydown", { key: "ArrowUp" }));
    assert.equal(document.activeElement.textContent, "HWR");
    assert.ok(heating.hidden);
    const vacuumStart = host.querySelector('[role="tabpanel"]:not([hidden]) button[data-utility-card]');
    await vacuumStart.onclick();
    const vacuumStartAction = tabs.panels.find((panel) => panel.id === "utility").root.children
      .find((node) => node.label === "Reinigung starten").actionId;
    assert.deepEqual(calls.at(-1), [snapshot.revisionId, vacuumStartAction, null, "confirm"]);
    const preview = document.createElement("section");
    const announcements = [];
    const previewBoard = new Dashboard(preview, contract, () => assert.fail("Preview sent a device action"),
      (message) => announcements.push(message), true, "en", undefined, "Asia/Taipei");
    previewBoard.event(structuredClone(fixture.snapshot));
    const pump = preview.querySelector('[aria-label="Pumpe"]');
    await pump.onclick();
    assert.equal(pump.getAttribute("aria-checked"), "true");
    assert.match(pump.querySelector(".utility-switch-state").textContent, /AN · Simulated/);
    assert.match(announcements.at(-1), /Simulated · Pumpe.*true/);
    previewBoard.dispose();
  }
  dashboard.dispose();
  host.remove();
  await writeFile(
    join(dirname(input), `${fixture.case}-layout.json`),
    JSON.stringify(layoutsByWidth, null, 2),
  );
}
console.log(
  "PASS DOM composition for 001–008 at reference widths and 390 px, plus four 768 px samples",
);
await env.happyDOM.close();
