const SVG = "http://www.w3.org/2000/svg";

// Static copies of the two vector media symbols. No state rules are imported.
export const mediaSymbols = {
  media_playing: {category: "media", usage: "播放符號（靜態）", outline: "M8 5L27 16 8 27Z"},
  media_paused: {category: "media", usage: "暫停符號（靜態）", outline: "M8 5h5v22H8ZM19 5h5v22h-5Z"},
};
const outlines = {
  add: "M16 6v20M6 16h20",
  search: "M22 13a9 9 0 1 1-18 0 9 9 0 0 1 18 0Zm-3 7 9 9",
  edit: "m6 22-2 6 6-2L28 8l-4-4ZM21 7l4 4",
  statusGrid: "M5 8h6v6H5Zm0 10h6v6H5Zm10-10h12v6H15Zm0 10h12v6H15Z",
  roomGrid: "M5 5h22v22H5Zm0 11h22m-11 0V5m5 11v11",
  fanBlades: "M14 14C5 15 3 11 6 7s7-2 9 6m3 1c-1-9 3-11 7-8s2 7-6 9m-1 3c9-1 11 3 8 7s-7 2-9-6m-3-1c1 9-3 11-7 8s-2-7 6-9m-1-1a3 3 0 1 0 6 0 3 3 0 0 0-6 0Z",
  gate: "M4 6v21m24-21v21M4 10h24M8 10v16m16-16v16m-8-16v16M4 26h24",
  wrench: "m18 20-8 8a3 3 0 0 1-4-4l8-8a8 8 0 0 1 10-10l-5 5 3 3 5-5a8 8 0 0 1-9 11Z",
  flame: "M16 3c3 9-3 10 1 15 2-1 4-4 4-7 4 3 6 7 5 11a10 10 0 0 1-20-1c0-5 3-9 7-12-1 4 0 5 1 6 2-3 3-7 2-12Z",
  outlet: "M16 4a12 12 0 1 0 0 24 12 12 0 0 0 0-24Zm-5 10v3m10-3v3m-6 6h2",
  waterCheck: "M21 13 16 5l-7 11a7 7 0 0 0 7 11m3-6 3 3 7-8",
  faucet: "M4 27h24M9 27V11a5 5 0 0 1 10 0v4h6m-2 1v3m-9-1h-4",
  shower: "M7 17h18L22 9h-3V6a3 3 0 0 0-3-3M8 21l-1 3m6-3-1 3m7-3 1 3m5-3 1 3M8 28l-1 1m18-1 1 1",
  guestBed: "M4 22v-4l4-4h16l4 4v4ZM8 14l2-5h12l2 5M5 22v3m22-3v3M9 19h3m8 0h3",
  coatRack: "M16 4v25M9 29h14M8 8a4 4 0 0 0 8 0m8 0a4 4 0 0 1-8 0",
  movieClapper: "M4 15h24v13H4Zm0-1L2 8l24-6 2 6Z M8 7l4 4m5-7 4 4m1 12H10",
  heater: "M4 13h24v13H4Zm5 0v13m5-13v13m5-13v13m5-13v13M8 3l2 3-2 3m8-6 2 3-2 3m8-6 2 3-2 3",
  personWalk: "M17 4a2 2 0 1 0 4 0 2 2 0 1 0-4 0ZM11 15l5-6h3l4 6 4 1m-10-5-3 9-5 8m7-9 5 4 2 6",

  headphones: "M4 20v-4a12 12 0 0 1 24 0v4M4 19h4v9H4Zm20 0h4v9h-4Z",
  bubbles: "M4 11a7 7 0 1 1 14 0 7 7 0 1 1-14 0Zm14 10a6 6 0 1 1 12 0 6 6 0 1 1-12 0ZM8 25a3 3 0 1 1 6 0 3 3 0 1 1-6 0Z",
  lock: "M7 14h18v14H7zm4 0V9a5 5 0 0 1 10 0v5m-5 5v4",
  lockOpen: "M7 14h18v14H7zm4 0V9a5 5 0 0 1 10-1m-5 11v4",
  sparkles: "M8 5v12m-6-6h12m8 4v12m-6-6h12M21 4l3 3m-13 19 3 3",
  kioskStatus: "M4 11c7-7 17-7 24 0M8 16c5-5 11-5 16 0m-11 4c2-2 4-2 6 0",

  tv: "M4 8h24v18H4ZM12 30h8m-4-4v4M11 2l5 6 5-6",
  robot: "M2 18a14 10 0 1 1 28 0 14 10 0 1 1-28 0Zm10 0a4 3 0 1 1 8 0 4 3 0 1 1-8 0Z",
  fan: "M7 13a9 9 0 0 1 18 0v4a9 9 0 0 1-18 0Zm4 0a5 5 0 0 1 10 0v4a5 5 0 0 1-10 0Zm1 12v5h8v-5",
  camera: "M3 8h19l7 5-10 6H3Zm6 11v6m0 0 8 3",
  calendar: "M4 7h24v22H4ZM4 13h24M9 3v8m14-8v8",
  broom: "m25 3-9 13m-4-2 7 5-5 9-11-8Zm-7 8 9 7",
  moon: "M27 20A12 12 0 0 1 12 5a12 12 0 1 0 15 15Z",
  power: "M16 3v11m-7-7a11 11 0 1 0 14 0",

  dumbbell: "M2 12v8m4-10v12m20-12v12m4-10v8M6 16h20",
  laptop: "M5 23V8a2 2 0 0 1 2-2h18a2 2 0 0 1 2 2v15M3 24h26M8 22h16",
  refresh: "M28 11A13 13 0 0 0 3 15m1 6a13 13 0 0 0 25-4m-7-7h6V4M4 28v-7h7",
  wifi: "M2 11a22 22 0 0 1 28 0M6 16a16 16 0 0 1 20 0m-16 5a9 9 0 0 1 12 0m-6 5h.1",
  bluetooth: "M9 8 23 23l-7 6V3l7 6L9 24",
  alarm: "M26 17a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM16 11v6l4 2M6 4 2 9m24-5 4 5M8 25l-3 4m19-4 3 4",
  notifications: "M16 4c-5 0-8 4-8 9v6l-4 4h24l-4-4v-6c0-5-3-9-8-9Zm-3 23a3 3 0 0 0 6 0M5 7 2 12m25-5 3 5",
  telephone: "M10 3 5 6c-4 4 2 13 7 18 5 5 11 6 14 3l3-5-7-5-3 4c-4-1-7-5-8-8l3-3-4-7ZM19 4q7 2 9 9m-9-4q4 1 5 5",
  mail: "M3 7h26v18H3Zm0 0 13 10L29 7M3 25l10-10m6 0 10 10",
  messages: "M6 3h20a3 3 0 0 1 3 3v15a3 3 0 0 1-3 3H13l-7 5v-5a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3Zm3 7h14M9 15h14M9 19h9",
  settings: "m14 3 4 0 1 4 3 1 4-2 2 3-2 4 1 3 4 1v4l-4 1-2 3 1 3-3 2-3-3h-4l-2 3-4-1v-4l-3-2-4 1-2-3 3-3v-4L2 12l1-4 4 1 3-2 1-4Zm7 13a5 5 0 1 1-10 0 5 5 0 0 1 10 0Z",
  rainCloud: "M9 9a5 5 0 0 1 8-4M5 8H3m5-5V1m-2 9L3 13m7 10h14a5 5 0 0 0 1-10 7 7 0 0 0-13-4 6 6 0 0 0-2 14Zm3 2-2 4m8-4-2 4m7-4-2 4",
  historySun: "M13 2v3m0 16v3M2 13h3m16 0h3M5 5l2.2 2.2m11.6 11.6L21 21M5 21l2.2-2.2M18.8 7.2 21 5",
  sunCloud: "M9 10a5 5 0 0 1 8-5M5 8H3m5-5V1m-2 9L3 13m7 11h14a5 5 0 0 0 1-10 7 7 0 0 0-13-4 6 6 0 0 0-2 14Z",
  bulbOutline: "M9 13a7 7 0 1 1 14 0c0 4-4 5-4 9h-6c0-4-4-5-4-9Zm4 12h6m-5 3h4",
  sofa: "M4 14V9a3 3 0 0 1 3-3h18a3 3 0 0 1 3 3v5M4 13a3 3 0 0 0 0 6v6h24v-6a3 3 0 0 0-2-6 3 3 0 0 0-2 4v3H8v-3a3 3 0 0 0-4-4Zm3 12v3m18-3v3",
  oven: "M5 4h22v24H5Zm0 8h22m-17 5h12v7H10Zm0-9h1m4 0h1m4 0h1",
  bed: "M4 8v18m24-7v7M4 21h24v-5a2 2 0 0 0-2-2H13v7M8 15h5v-2a2.5 2.5 0 0 0-5 0Z",
  palette: "M18 4a12 12 0 1 0-2 24c3 0 3-2 2-4-1-2 0-4 3-4h4c7-1 4-14-7-16ZM10 10h.1m-3 6h.1m7-9h.1m6 4h.1",
  storage: "M3 19 9 7h14l6 12v6H3zm0 0h26",
  cpu: "M8 7h16v18H8zm-5 4h5m-5 5h5m-5 5h5M24 11h5m-5 5h5m-5 5h5M11 3v4m5-4v4m5-4v4m-10 18v4m5-4v4m5-4v4",

  male: "M19.5 12.5 28 4m-9 0h9v9M22 19a9 9 0 1 1-18 0 9 9 0 1 1 18 0Z",
  female: "M16 19v12m-6-5h12m3-16a9 9 0 1 1-18 0 9 9 0 1 1 18 0Z",

  door: "M6 28h21M10 28V4h14v24m-5-10h1",
  import: "M3 16 16 5l13 11M7 15v12h17V15m-11 5 4-4-4-4m4 4H9",
  export: "M3 16 16 5l13 11M7 15v12h17V15m-7 1-4 4 4 4m-4-4h9",
  grid: "M16 3 8 28m8-25 8 25M6 13h20M8 20h16m-9-7 5 7m-4-7-5 7",
  battery: "M6 9h19v14H6zm19 4h3v6h-3m-10-8-4 6h5l-3 5",

  cloud: "M8 26h16a5 5 0 0 0 .5-10 8 8 0 0 0-15.1-2.1A6.1 6.1 0 0 0 8 26Z",
  cake: "M4.5 26h23v3h-23zM6 26v-9a3 3 0 0 1 3-3h14a3 3 0 0 1 3 3v9M6 20q2.5 4 5 0 2.5 4 5 0 2.5 4 5 0 2.5 4 5 0M16 14v-3m0-8c-6 5 3 9 2 3l-2-3Z",
  dog: "M5 27v-9l-3-4m3 4 5 3h9v6m-9-6v6m9-6 2-8-3-3 4-6 5 6 3 2-1 4-7-2m-15-4-4-4",
  graduation: "m2 13 14-8 14 8-14 8zm6 4v7l8 4 8-4v-7m6-4v10",
  shield: "M16 3 28 7v8c0 7-5 12-12 15C9 27 4 22 4 15V7Z",
  washer: "M4 3h24v26H4zm0 7h24M8 6.5h2m4 0h1m8 0h1M9 19a7 7 0 1 0 14 0 7 7 0 1 0-14 0Zm1 2c4 2 7-4 12-2",
  ev: "M5 22V11l3-6h16l3 6v11zm0-11h22M5 22v3m22-3v3M9 16h2m10 0h2m-7 6-4 6h6l-3 3",
};

const solids = {
  sparkles: "M5 22a2 2 0 1 0 4 0 2 2 0 1 0-4 0Zm20-11a2 2 0 1 0 4 0 2 2 0 1 0-4 0Z",
  kioskStatus: "M18 24a5 5 0 1 1 10 0 5 5 0 1 1-10 0Z",

  historySun: "M19 13a6 6 0 1 1-12 0 6 6 0 0 1 12 0Z",
  music: "M11 8v14c-1.2-1-4.3-.3-5.6.8-1.3 1.2-1.5 3.1-.2 4.3 2.2 1.8 7.8.3 8.1-3.2V12l10-2v9c-1.3-1-4.4-.3-5.6.9-1.4 1.3-1.4 3.4.1 4.4 2.5 1.5 7.5-.3 7.5-3.6V4Z",
  paperPlane: "m2 15 27-12-7 26-7-9-5 5v-8Zm8 2 12-9-7 12-5 5Z",
  profile: "M16 2a7 7 0 1 0 0 14 7 7 0 0 0 0-14ZM2 30a14 12 0 0 1 28 0Z",
  previous: "M26 4 4 16l22 12Z",
  next: "M6 4l22 12L6 28Z",
  play: "M6 4l22 12L6 28Z",
  pause: "M7 4h6v24H7zm12 0h6v24h-6Z",
  speaker: "M4 12h7l7-6v20l-7-6H4Zm17 0 1-2a7 7 0 0 1 0 12l-1-2a5 5 0 0 0 0-8Zm3-4 1-2a11 11 0 0 1 0 20l-1-2a9 9 0 0 0 0-16Z",
  water: "M16 2C12 8 6 14 6 21a10 10 0 1 0 20 0c0-7-6-13-10-19Z",
  book: "M2 6q8-2 13 3v18q-5-5-13-3Zm28 0q-8-2-13 3v18q5-5 13-3Z",
  leaf: "M29 2C24 9 17 6 10 11 5 14 5 21 9 24l-5 5 2 2c5-6 11-11 17-13-4 4-7 7-11 9 10 2 21-7 17-25Z",

  avatar: "M8 9 5 3c-.7 5 0 10 3 13l2 8 6 5 6-5 2-8c3-3 3.7-8 3-13l-3 6-8 4Zm3 9 3 1-2 2Zm10 0-3 1 2 2Zm-7 5h4l-2 3Z",
  bulb: "M16 2a9 9 0 0 0-6 16c1.8 1.6 2 3 2 5h8c0-2 .2-3.4 2-5A9 9 0 0 0 16 2Zm-4 23h8v3h-8Zm2 4h4l-1 2h-2Z",
  home: "M2 15 16 3l14 12h-4v13h-7v-8h-6v8H6V15Z",
  peak: "M2 15 16 3l14 12h-4v13H6V15Zm14-4-5 9h5l-2 6 7-10h-5Z",
  average: "M2 15 16 3l14 12h-4v13H6V15Zm12 0v8h2v-8Zm4 3v5h2v-5Zm-8 1v4h2v-4Z",
  solar: "M28 5C15 5 6 11 6 23c9 2 20-6 22-18ZM7 27c4-7 9-12 17-17l1 1C16 18 12 23 9 29Z",
  bolt: "M16 2 7 18h8l-2 12 12-17h-9l3-11Z",

  humidity: "M16 2C13 6 5 14 5 21a11 11 0 1 0 22 0C27 14 19 6 16 2ZM11 14a2.3 2.3 0 1 1 0 4.6 2.3 2.3 0 1 1 0-4.6Zm10 8a2.3 2.3 0 1 1 0 4.6 2.3 2.3 0 1 1 0-4.6Zm-1-8 1.5 1.5-10 10-1.5-1.5Z",
  thermometer: "M11 18V7a5 5 0 1 1 10 0v11a7.5 7.5 0 1 1-10 0Zm4-9v8h2V9a1 1 0 1 0-2 0Z",
  cake: "M5 26v-4c2.2 2.2 4 2.2 6 0 2 2.2 3.2 2.2 5 0 1.8 2.2 3 2.2 5 0 2 2.2 3.8 2.2 6 0v6H5Zm0-7v-3a3 3 0 0 1 3-3h7v-3h2v3h7a3 3 0 0 1 3 3v3c-2.2 2.2-4 2.2-6 0-2 2.2-3.2 2.2-5 0-1.8 2.2-3 2.2-5 0-2 2.2-3.8 2.2-6 0Zm11-16c-1 1.5-2 2.5-2 4a2 2 0 1 0 4 0c0-1.5-1-2.5-2-4Z",
  shield: outlines.shield,
};

const portraits = {
  residentShort: [
    ["#435e68", "M5 31c1-5 5-7 11-7s10 2 11 7Z"],
    ["#9c9f9a", "M6 17C3 11 6 3 13 2c8-2 14 2 14 9l-2 10H7Z"],
    ["#efbe9c", "M8 13c5 0 10-3 12-6 1 3 2 5 5 6v6c-1 6-5 10-9 10s-8-4-8-10Z"],
    ["#deddd2", "M6 14C5 6 8 3 13 2c6-1 11 1 13 6-3-2-6-2-8-1-3 4-7 6-12 7Z"],
    ["#4b3533", "M11 16a1.2 1.3 0 1 0 2.4 0 1.2 1.3 0 1 0-2.4 0Zm8 0a1.2 1.3 0 1 0 2.4 0 1.2 1.3 0 1 0-2.4 0Zm-6 6q3 2 6 0-3 5-6 0Z"],
  ],
  residentLong: [
    ["#795078", "M5 31c1-5 5-7 11-7s10 2 11 7Z"],
    ["#a96936", "M4 26c3-4 0-11 3-18 2-5 6-7 10-7 7 0 10 6 10 13 0 5-1 8 2 12-6 3-10 2-13 0-4 2-8 3-12 0Z"],
    ["#f1c09d", "M8 14c5-1 9-4 11-8 1 4 3 6 5 8v5c-1 6-4 9-8 9s-8-3-8-9Z"],
    ["#dcab66", "M5 17C4 7 9 2 16 1c6 0 10 3 11 9-3-4-5-5-8-5-3 5-7 8-14 12Z"],
    ["#4b3533", "M11 16a1.2 1.3 0 1 0 2.4 0 1.2 1.3 0 1 0-2.4 0Zm8 0a1.2 1.3 0 1 0 2.4 0 1.2 1.3 0 1 0-2.4 0Zm-6 6q3 2 6 0-3 5-6 0Z"],
  ],
};

export function bundledTileIcon(name, definition) {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 32 32");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  svg.dataset.icon = name;
  const path = document.createElementNS(SVG, "path");
  const outline = Object.hasOwn(outlines, name) ? outlines[name] : definition?.outline;
  if (outline) {
    path.setAttribute("d", outline);
    path.setAttribute("class", "tile-icon-outline");
    svg.append(path);
  }
  if (Object.hasOwn(solids, name)) {
    const fill = document.createElementNS(SVG, "path");
    fill.setAttribute("d", solids[name]);
    fill.setAttribute("class", "tile-icon-solid");
    fill.setAttribute("fill-rule", "evenodd");
    svg.append(fill);
  }
  if (Object.hasOwn(portraits, name)) {
    for (const [color, shape] of portraits[name]) {
      const layer = document.createElementNS(SVG, "path");
      layer.setAttribute("d", shape);
      layer.setAttribute("fill", color);
      svg.append(layer);
    }
  }
  return svg;
}

export function formatTileValue(data, locale, { digits, compactUnit, unit } = {}) {
  const format = new Intl.NumberFormat(locale, digits === undefined ? {} : {
    minimumFractionDigits: digits, maximumFractionDigits: digits,
  });
  return [format.format(data.value), unit ?? data.unit].filter(Boolean).join(compactUnit ? "" : " ");
}
