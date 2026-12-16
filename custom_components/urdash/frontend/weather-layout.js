import { dailyItems } from "./series-cards.js";
import { stateText, translated, weatherIcons } from "./dashboard-language.js";
import { bundledTileIcon } from "./status-tiles.js";

function el(tag, name, text) {
  const node = document.createElement(tag);
  if (name) node.className = name;
  if (text !== undefined) node.textContent = text;
  return node;
}

function region(tag, name, ...items) {
  const node = el(tag, name);
  node.append(...items);
  return node;
}

export function arrangeWeather(card, layout, parts, locale, layered) {
  const {title, description, temperature, humidity, art, forecast} = parts;
  const label = (text) => el("span", "weather-label", translated(locale, text));
  const temperatureMetric = () => region("div", "weather-metric weather-metric-temperature", label("Current temperature"), temperature);
  const masthead = () => region("header", "weather-masthead", title, description);

  if (layout === "cinematic") {
    const instrumentRail = region("div", "weather-instrument-rail", temperatureMetric(), humidity);
    card.append(region("header", "weather-stage weather-full-scene", art,
      region("div", "weather-stage-heading", title, description), instrumentRail), forecast);
  } else if (layout === "collage") {
    card.append(masthead(), region("div", "weather-sticker-board",
      temperatureMetric(), art, region("div", "weather-sticker-humidity", humidity)), forecast);
  } else if (layout === "ledger") {
    const facts = el("dl", "weather-facts");
    for (const [term, reading] of [["Current conditions", description], ["Current temperature", temperature], ["Humidity", humidity]]) {
      facts.append(el("dt", undefined, translated(locale, term)), region("dd", "", reading));
    }
    const heading = region("header", "weather-print-masthead", title);
    if (layered) {
      card.append(heading, region("div", "weather-observation",
        region("div", "weather-ledger-current", facts, art), forecast));
    } else card.append(heading, region("div", "weather-observation", facts, art), forecast);
  } else if (layout === "panorama") {
    const overlay = region("div", "weather-panorama-overlay", title, description, temperature, humidity);
    card.append(region("header", "weather-panorama weather-full-scene", art, overlay), forecast);
  } else if (layout === "fieldnotes") {
    const notes = region("section", "weather-journal-reading", temperatureMetric(), humidity);
    card.append(masthead(), region("figure", "weather-field-plate", art),
      region("div", "weather-field-content", notes, forecast));
  }
}

export function renderWeatherForecast(host, node, series, {locale, timeZone, icons, layout}) {
  const table = layout === "ledger";
  const collection = el(table ? "table" : "ol", table ? "weather-forecast-table" : "weather-forecast-list");
  const body = table ? el("tbody") : collection;
  if (table) {
    const head = el("thead"), row = el("tr");
    for (const text of ["Date", "Current conditions", "High", "Low"]) {
      const title = el("th", undefined, translated(locale, text === "Current conditions" ? "Conditions" : text));
      title.scope = "col";
      row.append(title);
    }
    head.append(row);
    collection.append(head, body);
  }

  const date = new Intl.DateTimeFormat(locale, {timeZone:"UTC", weekday:"short", month:"numeric", day:"numeric"});
  const numbers = new Intl.NumberFormat(locale, {maximumFractionDigits:1});
  const unavailable = translated(locale, series.status === "loading" ? "Loading…" : "Unavailable");
  function amount(value) {
    if (!Number.isFinite(value)) return unavailable;
    return numbers.format(value) + (series.unit ? " " + series.unit : "");
  }
  for (const {key, day, sample, value} of dailyItems(node.item, series, series.timeZone ?? timeZone)) {
    const row = el(table ? "tr" : "li", "series-day");
    row.dataset.day = key;
    const stamp = el("time", undefined, date.format(day));
    stamp.dateTime = key;
    const condition = sample?.condition;
    const icon = Object.hasOwn(weatherIcons, condition) ? weatherIcons[condition] : null;
    const state = el("span", "bundled-forecast");
    if (icon) state.append(bundledTileIcon(icon, icons[icon]));
    state.append(el("span", undefined, condition ? stateText(locale, "condition", condition) : unavailable));
    const high = el("strong", "weather-high", amount(sample?.high ?? value));
    const low = el("span", "weather-low", amount(sample?.low));
    high.setAttribute("aria-label", translated(locale, "High") + " " + high.textContent);
    low.setAttribute("aria-label", translated(locale, "Low") + " " + low.textContent);
    if (table) row.append(...[stamp,state,high,low].map((item) => region("td", "", item)));
    else row.append(stamp, state, region("span", "weather-forecast-range", high, low));
    body.append(row);
  }
  host.replaceChildren(collection);
}
