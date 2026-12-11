const SVG = "http://www.w3.org/2000/svg";

const outlines = {
  cloud: "M8 26h16a5 5 0 0 0 .5-10 8 8 0 0 0-15.1-2.1A6.1 6.1 0 0 0 8 26Z",
  cake: "M4.5 26h23v3h-23zM6 26v-9a3 3 0 0 1 3-3h14a3 3 0 0 1 3 3v9M6 20q2.5 4 5 0 2.5 4 5 0 2.5 4 5 0 2.5 4 5 0M16 14v-3m0-8c-6 5 3 9 2 3l-2-3Z",
  dog: "M5 27v-9l-3-4m3 4 5 3h9v6m-9-6v6m9-6 2-8-3-3 4-6 5 6 3 2-1 4-7-2m-15-4-4-4",
  graduation: "m2 13 14-8 14 8-14 8zm6 4v7l8 4 8-4v-7m6-4v10",
  shield: "M16 3 28 7v8c0 7-5 12-12 15C9 27 4 22 4 15V7Z",
  washer: "M4 3h24v26H4zm0 7h24M8 6.5h2m4 0h1m8 0h1M9 19a7 7 0 1 0 14 0 7 7 0 1 0-14 0Zm1 2c4 2 7-4 12-2",
  ev: "M5 22V11l3-6h16l3 6v11zm0-11h22M5 22v3m22-3v3M9 16h2m10 0h2m-7 6-4 6h6l-3 3",
};

const solids = {
  humidity: "M16 2C13 6 5 14 5 21a11 11 0 1 0 22 0C27 14 19 6 16 2ZM11 14a2.3 2.3 0 1 1 0 4.6 2.3 2.3 0 1 1 0-4.6Zm10 8a2.3 2.3 0 1 1 0 4.6 2.3 2.3 0 1 1 0-4.6Zm-1-8 1.5 1.5-10 10-1.5-1.5Z",
  thermometer: "M11 18V7a5 5 0 1 1 10 0v11a7.5 7.5 0 1 1-10 0Zm4-9v8h2V9a1 1 0 1 0-2 0Z",
  cake: "M5 26v-4c2.2 2.2 4 2.2 6 0 2 2.2 3.2 2.2 5 0 1.8 2.2 3 2.2 5 0 2 2.2 3.8 2.2 6 0v6H5Zm0-7v-3a3 3 0 0 1 3-3h7v-3h2v3h7a3 3 0 0 1 3 3v3c-2.2 2.2-4 2.2-6 0-2 2.2-3.2 2.2-5 0-1.8 2.2-3 2.2-5 0-2 2.2-3.8 2.2-6 0Zm11-16c-1 1.5-2 2.5-2 4a2 2 0 1 0 4 0c0-1.5-1-2.5-2-4Z",
  shield: outlines.shield,
};

export function bundledTileIcon(name) {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 32 32");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  svg.dataset.icon = name;
  const path = document.createElementNS(SVG, "path");
  if (outlines[name]) {
    path.setAttribute("d", outlines[name]);
    path.setAttribute("class", "tile-icon-outline");
    svg.append(path);
  }
  if (solids[name]) {
    const fill = document.createElementNS(SVG, "path");
    fill.setAttribute("d", solids[name]);
    fill.setAttribute("class", "tile-icon-solid");
    fill.setAttribute("fill-rule", "evenodd");
    svg.append(fill);
  }
  return svg;
}

export function formatTileValue(data, locale, { digits, compactUnit, unit } = {}) {
  const format = new Intl.NumberFormat(locale, digits === undefined ? {} : {
    minimumFractionDigits: digits, maximumFractionDigits: digits,
  });
  return [format.format(data.value), unit ?? data.unit].filter(Boolean).join(compactUnit ? "" : " ");
}
