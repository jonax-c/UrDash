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

export function arrangeDashboard(layout, regions, { layered, icons, controlHeavy, rhythm } = {}) {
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
