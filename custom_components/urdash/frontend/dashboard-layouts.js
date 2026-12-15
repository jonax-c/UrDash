const LAYOUTS = {
  console: {
    head: ["title", "focus"],
    bands: [["console-rail", "statuses"], ["console-deck", "controls", "details", "readings"], ["console-signal", "feature", "openings"]],
  },
  counter: {
    head: ["title"],
    bands: [["counter-shelf", "focus", "statuses", "readings"], ["counter-worktop", "controls", "feature"], ["counter-details", "details", "openings"]],
  },
  trends: {
    head: ["title"],
    bands: [["trends-lead", "feature", "focus", "details"], ["trends-kpis", "statuses", "readings"], ["trends-controls", "controls", "openings"]],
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
    bands: [["mosaic-stickers", "focus", "readings", "statuses"], ["mosaic-play", "details", "controls", "feature", "openings"]],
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

export function arrangeDashboard(layout, regions) {
  const blueprint = LAYOUTS[layout];
  const hero = document.createElement("header");
  hero.className = "composition-hero dashboard-masthead";
  hero.append(...blueprint.head.map((name) => regions[name]).filter(Boolean));
  const body = document.createElement("div");
  body.className = "dashboard-content composition-body dashboard-arrangement";
  for (const [name, ...roles] of blueprint.bands) {
    const contents = roles.map((role) => regions[role]).filter(Boolean);
    if (!contents.length) continue;
    const band = document.createElement("div");
    band.className = "dashboard-band";
    band.dataset.band = name;
    band.append(...contents);
    body.append(band);
  }
  return {hero, body};
}
