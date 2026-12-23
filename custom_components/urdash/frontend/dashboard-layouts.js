import { bundledTileIcon } from "./status-tiles.js";

const SCENE_ICONS = { console: "sofa", trends: "bolt", counter: "kitchen", mosaic: "book" };

const LAYOUTS = {
  console: {
    head: ["title", "focus"],
    bands: [["console-rail", "statuses"], ["console-deck", "controls", "media", "details", "readings"], ["console-signal", "feature", "openings"]],
  },
  counter: {
    head: ["title"],
    bands: [["counter-shelf", "focus", "statuses", "readings"], ["counter-worktop", "controls", "feature"], ["counter-details", "details", "openings"]],
  },
  trends: {
    head: ["title"],
    bands: [["trends-lead", "feature", "metrics", "focus", "details"], ["trends-kpis", "statuses", "readings"], ["trends-controls", "controls", "openings"]],
  },
  rest: {
    head: ["title", "statuses", "focus"],
    bands: [["rest-routine", "controls"], ["rest-environment", "readings", "feature", "details", "openings"]],
  },
  waterline: {
    head: ["title", "focus"],
    bands: [["waterline-conditions", "statuses", "openings"], ["waterline-stations", "readings", "controls", "details"], ["waterline-history", "feature"]],
  },
  watch: {
    head: ["title", "statuses"],
    bands: [["watch-perimeter", "openings", "details", "focus"], ["watch-response", "controls", "readings"], ["watch-history", "feature"]],
  },
  mosaic: {
    head: ["title"],
    bands: [["mosaic-stickers", "focus", "readings", "statuses"], ["mosaic-play", "media", "details", "controls", "feature", "openings"]],
  },
  desk: {
    head: ["title"],
    bands: [["desk-workspace", "details", "focus", "readings", "statuses", "controls", "feature", "openings"]],
  },
  garden: {
    head: ["title"],
    bands: [["garden-irrigation", "focus", "controls"], ["garden-outlook", "feature"], ["garden-sensors", "statuses", "readings", "details", "openings"]],
  },
  rooms: {
    head: ["title", "focus", "statuses"],
    bands: [["rooms-overview", "readings", "controls"], ["rooms-details", "feature", "details", "openings"]],
  },
};

function arrangeContent(layout, regions, rhythm) {
  const hero = document.createElement("header");
  hero.className = "composition-hero dashboard-masthead";
  hero.dataset.rhythm = rhythm;
  const lead = document.createElement("div");
  lead.className = "dashboard-lead-copy";
  lead.append(regions.title);
  const summary = rhythm === "summary";
  if (summary && regions.statuses) lead.append(regions.statuses);
  const companion = summary ? (regions.feature ?? regions.focus)
    : (regions.focus ?? regions.statuses);
  if (companion) {
    hero.dataset.leadCompanion = Object.keys(regions).find(key => regions[key] === companion);
  }
  hero.append(lead, ...[companion].filter(Boolean));
  const body = document.createElement("div");
  body.className = "dashboard-content composition-body dashboard-arrangement";
  const used = new Set([regions.title, companion, ...(summary ? [regions.statuses] : [])]);
  const taskOrder = LAYOUTS[layout]?.bands ?? [];
  const sequence = summary
    ? [["summary-signals", "focus", "readings", "openings"], ["summary-controls", "controls", "media", "details"]]
    : [...taskOrder, ["live-signals", "statuses", "readings"]];
  sequence.push(["additional", "focus", "feature", "statuses", "controls", "media", "details", "openings", "readings"]);
  for (const [name, ...keys] of sequence) {
    const band = document.createElement("div");
    band.className = "dashboard-band";
    band.dataset.band = name;
    for (const key of keys) {
      const item = regions[key];
      if (!item || used.has(item)) continue;
      used.add(item);
      band.append(item);
    }
    if (band.childElementCount) body.append(band);
  }
  return {hero, body};
}

// Each prototype orders existing live surfaces. The patterns describe geometry, not theme colors.
const PROTOTYPE_LAYOUTS = {
  "instrument-deck": {
    lead: "split", primary: ["focus"], support: ["statuses"], leadLimit: 3,
    zones: [
      ["command-deck", "Device controls", "rack", ["controls", "readings"], 6],
      ["media", "Media", "console", ["media"]],
      ["telemetry", "Live readings", "signals", ["readings", "details"]],
    ],
  },
  "paper-worktop": {
    lead: "folio", primary: ["focus"], support: ["statuses"], leadLimit: 2,
    zones: [
      ["worktop", "Counter readings", "ledger", ["readings"]],
      ["checklist", "Checklist", "checklist", ["controls"]],
      ["history", "History", "sheet", ["feature"]],
    ],
  },
  "energy-report": {
    lead: "report",
    zones: [
      ["history", "History", "sheet", ["feature"]],
      ["energy-data", "Key readings", "ledger", ["focus", "statuses", "readings"]],
      ["adjustments", "Device controls", "rack", ["controls"]],
    ],
  },
  "night-retreat": {
    lead: "center", primary: ["focus"], support: ["statuses"], leadLimit: 3,
    zones: [
      ["night-routine", "Night routine", "islands", ["controls"]],
      ["room-conditions", "Room conditions", "signals", ["readings", "details"]],
    ],
  },
  "water-stations": {
    lead: "inline", primary: ["focus"],
    zones: [
      ["water-readings", "Water and air", "water", ["statuses", "readings"]],
      ["water-controls", "Device controls", "islands", ["controls", "details"]],
    ],
  },
  "security-wall": {
    lead: "ribbon", support: ["statuses"], leadLimit: 2,
    zones: [
      ["perimeter", "Perimeter", "wall", ["openings", "details"]],
      ["response", "Response controls", "rack", ["controls", "focus", "readings", "statuses"]],
    ],
  },
  "sticker-collage": {
    lead: "folio",
    zones: [
      ["stickers", "Playroom", "stickers", ["focus", "controls", "statuses", "readings"]],
      ["story-player", "Media", "sticker-media", ["media"]],
    ],
  },
  "agenda-desk": {
    lead: "report",
    zones: [
      ["agenda", "Agenda", "agenda", ["details"]],
      ["desk-shortcuts", "Device controls", "checklist", ["controls"]],
      ["desk-readings", "Room conditions", "ledger", ["focus", "statuses", "readings"]],
    ],
  },
  "garden-journal": {
    lead: "folio", support: ["statuses"], leadLimit: 2,
    zones: [
      ["garden-notes", "Garden notes", "journal", ["focus", "controls", "readings", "statuses"]],
      ["outlook", "Forecast", "forecast", ["feature"]],
    ],
  },
  "room-atlas": {
    lead: "inline", primary: ["focus"], support: ["statuses"], leadLimit: 2,
    zones: [
      ["room-map", "Rooms", "map", ["rooms"]],
      ["whole-house", "Device controls", "rack", ["controls", "details", "openings"]],
      ["house-readings", "Live readings", "signals", ["readings", "statuses"]],
    ],
  },
  "living-ribbon": {
    lead: "ribbon", primary: ["focus"], support: ["statuses"], leadLimit: 3,
    zones: [
      ["listening", "Media", "console", ["media"]],
      ["comfort", "Device controls", "islands", ["controls", "readings"]],
    ],
  },
  "pantry-index": {
    lead: "report",
    zones: [
      ["shopping", "Checklist", "index", ["controls"]],
      ["pantry-readings", "Counter readings", "signals", ["focus", "statuses", "readings"]],
      ["water-history", "History", "sheet", ["feature"]],
    ],
  },
  "meter-wall": {
    lead: "ribbon", support: ["focus"], leadLimit: 1,
    zones: [
      ["meters", "Key readings", "meters", ["statuses", "readings"]],
      ["energy-trace", "History", "sheet", ["feature"]],
      ["energy-controls", "Device controls", "rack", ["controls"]],
    ],
  },
  "storybook": {
    lead: "center",
    zones: [
      ["story-player", "Media", "sticker-media", ["media"]],
      ["story-controls", "Room conditions", "islands", ["controls", "focus", "statuses", "readings"]],
    ],
  },
};

function gridItems(section) {
  return [...(section?.querySelector(".composition-grid")?.children ?? [])];
}

function arrangePrototype(prototype, regions, rhythm, makeField, visual) {
  const recipe = PROTOTYPE_LAYOUTS[prototype];
  const groups = {
    focus: [regions.focus].filter(Boolean),
    feature: [regions.feature].filter(Boolean),
    openings: [regions.openings].filter(Boolean),
    statuses: [...(regions.statuses?.children ?? [])],
    ...Object.fromEntries(["readings", "controls", "media", "details", "rooms"].map(role => [role, gridItems(regions[role])])),
  };
  const locations = new Map();
  for (const [role, items] of Object.entries(groups)) {
    for (const item of items) locations.set(item, role);
  }
  const take = (roles = [], limit = Infinity) => {
    const selected = [];
    for (const role of roles) {
      selected.push(...groups[role].splice(0, limit - selected.length));
    }
    return selected;
  };
  const tag = (items, density = "natural") => {
    for (const item of items) {
      item.dataset.sceneRole = locations.get(item);
      if (density === "compact" && item.dataset.part === "hero") item.dataset.part = "primary";
    }
    return items;
  };
  const hero = document.createElement("header");
  hero.className = "composition-hero dashboard-masthead scene-masthead";
  hero.dataset.leadForm = recipe.lead;
  hero.dataset.rhythm = rhythm ?? "tasks";
  const lead = document.createElement("div");
  lead.className = "dashboard-lead-copy scene-lead-copy";
  const primary = take(recipe.primary);
  const support = take(recipe.support, recipe.leadLimit);
  lead.append(regions.title, ...tag(primary));
  hero.append(lead);
  if (support.length) {
    const rail = document.createElement("div");
    rail.className = "scene-lead-rail";
    rail.append(...tag(support, "compact"));
    hero.append(rail);
    hero.dataset.hasSupport = "";
  }

  const body = document.createElement("div");
  body.className = "dashboard-content composition-body dashboard-arrangement scene-body";
  // These families keep short related sections together when their art direction is present.
  const zoneOrder = visual && prototype === "night-retreat"
    ? [["night-routine", "Night routine", "islands", ["controls", "readings", "details"]]]
    : visual && prototype === "living-ribbon"
      ? [recipe.zones[0], ["comfort", "Room conditions", "signals", ["controls", "readings", "details"]]]
      : recipe.zones;
  const zones = [...zoneOrder,
    ["signals", "Live readings", "signals", ["focus", "statuses", "readings", "rooms"]],
    ["remaining-controls", "Device controls", "rack", ["controls", "details"]],
    ["remaining-features", "Details", "sheet", ["feature", "media", "openings"]],
  ];
  for (const [id, label, pattern, roles, limit] of zones) {
    const items = take(roles, limit);
    if (!items.length) continue;
    const section = makeField(id, label, tag(items, "compact"));
    section.dataset.scenePattern = pattern;
    body.append(section);
  }
  return {hero, body};
}

function arrangePacked(layout, regions, rhythm, makeField) {
  const summary = rhythm === "summary";
  const hero = document.createElement("header");
  hero.className = "composition-hero dashboard-masthead";
  hero.dataset.rhythm = rhythm;
  const lead = document.createElement("div");
  lead.className = "dashboard-lead-copy";
  lead.append(regions.title);
  if (regions.focus) lead.append(regions.focus);
  hero.append(lead);

  const status = [...(regions.statuses?.children ?? [])];
  const readings = [...(regions.readings?.querySelector(".composition-grid").children ?? [])];
  const controls = [...(regions.controls?.querySelector(".composition-grid").children ?? [])];
  const details = [...(regions.details?.querySelector(".composition-grid").children ?? [])];
  const quick = [...status, ...readings].filter(card => card.dataset.tileFootprint === "compact");
  // Keep a shared row of controls, short details and supporting readings under the lead.
  const reserve = Math.max(0, 3 - controls.length - details.length);
  const leadCount = Math.min(3, Math.max(regions.focus ? 0 : 1, quick.length - reserve));
  const heroPlot = summary && regions.feature?.dataset.tileFootprint === "plot" ? regions.feature : null;
  // A sparse summary can keep one adjustable device with its live readings.
  const leadDevice = summary && !heroPlot && quick.length > 0 && quick.length < 3
    && controls.length === 1 && controls[0].classList.contains("composition-device-card") ? controls[0] : null;
  const heroTiles = heroPlot ? [] : leadDevice ? [...quick, leadDevice] : quick.slice(0, leadCount);
  if (heroPlot) {
    hero.dataset.leadCompanion = "feature";
    hero.append(heroPlot);
  } else if (heroTiles.length) {
    const companion = document.createElement("div");
    companion.className = "dashboard-lead-tiles";
    companion.append(...heroTiles);
    hero.dataset.leadCompanion = leadDevice ? "readings-controls" : "readings";
    hero.append(companion);
  }

  const body = document.createElement("div");
  body.className = "dashboard-content composition-body dashboard-arrangement";
  const used = new Set([heroPlot, ...heroTiles]);
  const groups = {statuses: status, readings, controls, details};
  const preferred = summary ? ["statuses", "readings", "controls", "details"]
    : [...(LAYOUTS[layout]?.bands.flatMap(([, ...roles]) => roles) ?? []), "controls", "details", "statuses", "readings"];
  const ordered = [...new Set(preferred)].flatMap(role => groups[role] ?? []).filter(card => !used.has(card));
  const tiles = ordered.filter(card => ["compact", "adjustment"].includes(card.dataset.tileFootprint));
  const rest = ordered.filter(card => !tiles.includes(card));
  if (tiles.length) {
    body.append(makeField("quick-access", "Readings and controls", tiles));
  }
  for (const surface of [regions.feature, regions.media, regions.openings, ...rest]) {
    if (surface && !used.has(surface)) body.append(surface);
  }
  return {hero, body};
}

export function arrangeDashboard(layout, regions, { layered, icons, controlHeavy, rhythm, packContent, prototype, visual, makeField } = {}) {
  if (Object.hasOwn(PROTOTYPE_LAYOUTS, prototype)) return arrangePrototype(prototype, regions, rhythm, makeField, visual);
  if (packContent) return arrangePacked(layout, regions, rhythm, makeField);
  if (rhythm) return arrangeContent(layout, regions, rhythm);
  const blueprint = LAYOUTS[layout];
  const hero = document.createElement("header");
  hero.className = "composition-hero dashboard-masthead";
  const head = layered && layout === "console" ? [...blueprint.head, "statuses"]
    : layered && layout === "mosaic" ? [...blueprint.head, "focus"] : blueprint.head;
  hero.append(...head.map((name) => regions[name]).filter(Boolean));
  const icon = layered && SCENE_ICONS[layout];
  if (icon && icons && Object.hasOwn(icons, icon)) {
    const art = bundledTileIcon(icon, icons[icon]);
    art.classList.add("dashboard-scene-art");
    art.setAttribute("aria-hidden", "true");
    art.setAttribute("focusable", "false");
    const frame = document.createElement("span");
    frame.className = "dashboard-scene-frame";
    frame.setAttribute("aria-hidden", "true");
    frame.append(art);
    hero.prepend(frame);
  }
  const body = document.createElement("div");
  body.className = "dashboard-content composition-body dashboard-arrangement";
  for (const [name, ...roles] of blueprint.bands) {
    const contents = roles.filter((role) => !head.includes(role)).map((role) => regions[role]).filter(Boolean);
    if (!contents.length) continue;
    const band = document.createElement("div");
    band.className = "dashboard-band";
    band.dataset.band = name;
    if (layered && controlHeavy && name === "console-deck") band.dataset.flow = "stacked";
    band.append(...contents);
    body.append(band);
  }
  return {hero, body};
}
