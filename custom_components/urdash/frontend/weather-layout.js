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

// The accessible name includes the live value even in icon-only mode.
function metric(kind, mode, label, value, icons) {
  const part=el("span","forecast-metric");
  part.dataset.metric=kind;
  part.setAttribute("role","img");
  part.title=label+" "+value;
  part.setAttribute("aria-label",part.title);
  if (mode && mode!=="text") {
    const icon=kind==="wind" ? "wind" : "water";
    part.append(bundledTileIcon(icon,icons[icon]));
  }
  part.append(el("span",null,mode==="icon" ? value : part.title));
  return part;
}

export function renderWeatherForecast(host, node, series, {locale, timeZone, icons, layout, details = false}) {
  const hourly = node.type === "chart";
  const zh = locale === "zh-Hant";
  const table = layout === "ledger";
  const edited = !!(node.forecastDays || node.forecastSlots || node.forecastFields || node.forecastDensity);
  const compact = node.forecastDensity==="compact";
  const fields = node.forecastFields ?? [
    "condition","temperature",...(hourly ? [] : ["low"]),
    ...(details || hourly ? ["rain"] : []),...(details ? ["wind"] : []),
  ];
  const has = field=>fields.includes(field);
  const range = has("temperature") || has("low");
  const measures = has("rain") || has("probability") || has("wind");
  const customized = details && (node.rainLabelMode || node.windLabelMode);
  const collection = el(table ? "table" : "ol", table ? "weather-forecast-table" : "weather-forecast-list");
  const body = table ? el("tbody") : collection;
  if (table) {
    const head = el("thead"), row = el("tr");
    const columns = hourly ? [zh ? "時間" : "Time", "Conditions", zh ? "氣溫" : "Temperature", zh ? "降水量" : "Rain"]
      : ["Date", "Conditions", "High", "Low"];
    if (customized && hourly) columns[3]=zh ? "明細" : "Details";
    if (edited) {
      columns.splice(1);
      if (has("condition")) columns.push("Conditions");
      if (range) columns.push(zh ? (hourly ? "氣溫" : has("low") && has("temperature") ? "高／低溫" : has("low") ? "低溫" : "高溫") : "Temperature");
      if (measures) columns.push(zh ? "明細" : "Details");
    }
    for (const text of columns) {
      const title = el("th", undefined, translated(locale, text));
      title.scope = "col";
      row.append(title);
    }
    head.append(row);
    collection.append(head, body);
  }

  const date = new Intl.DateTimeFormat(locale, {timeZone:"UTC", weekday:"short", month:"numeric", day:"numeric"});
  const shortDate = compact && !hourly
    ? new Intl.DateTimeFormat(locale, {timeZone:"UTC",month:"numeric",day:"numeric"}) : null;
  const numbers = new Intl.NumberFormat(locale, {maximumFractionDigits:1});
  const unavailable = series.status === "loading" ? translated(locale, "Loading…")
    : details || edited ? "—" : translated(locale, "Unavailable");
  function amount(value) {
    if (!Number.isFinite(value)) return unavailable;
    return numbers.format(value) + (series.unit ? " " + series.unit : "");
  }
  const zone = series.timeZone ?? timeZone;
  const clock = new Intl.DateTimeFormat(locale, {timeZone:zone, hourCycle:"h23", hour:"2-digit", minute:"2-digit"});
  const slots = hourly ? (series.points ?? []).slice(0, node.forecastSlots ?? 6).map(sample => ({
    key:sample.time, day:new Date(sample.time), sample, value:sample.value,
  })) : dailyItems({...node.item,count:node.forecastDays ?? node.item.count}, series, zone);
  if (edited) {
    collection.dataset.forecastDensity = compact ? "compact" : "detailed";
    if (!table && layout!=="fieldnotes") collection.classList.add("forecast-flow");
  }
  if (!slots.length) {
    host.replaceChildren(el("span", "weather-missing", unavailable));
    return;
  }
  for (const {key, day, sample, value} of slots) {
    const row = el(table ? "tr" : "li", "series-day");
    row.dataset.day = key;
    const stamp = el("time", undefined, (hourly ? clock : date).format(day));
    if (shortDate) {
      stamp.title=stamp.textContent;
      stamp.setAttribute("aria-label",stamp.textContent);
      stamp.textContent=shortDate.format(day);
    }
    stamp.dateTime = key;
    const condition = sample?.condition;
    const icon = Object.hasOwn(weatherIcons, condition) ? weatherIcons[condition] : null;
    const state = el("span", "bundled-forecast");
    if (icon) state.append(bundledTileIcon(icon, icons[icon]));
    state.append(el("span", undefined, condition ? stateText(locale, "condition", condition) : unavailable));
    const high = el("strong", "weather-high", amount(sample?.high ?? value));
    const rain = Number.isFinite(sample?.precipitation)
      ? numbers.format(sample.precipitation) + (series.precipitationUnit ? " " + series.precipitationUnit : "") : unavailable;
    const low = el("span", "weather-low", hourly ? rain : amount(sample?.low));
    high.setAttribute("aria-label", (hourly ? (zh ? "氣溫" : "Temperature") : translated(locale, "High")) + " " + high.textContent);
    const rainLabel = zh ? "降水量" : "Rain";
    low.setAttribute("aria-label", (hourly ? rainLabel : translated(locale, "Low")) + " " + low.textContent);
    const windLabel = zh ? "風速" : "Wind";
    const hasWind = Number.isFinite(sample?.windSpeed);
    const speed = hasWind
      ? numbers.format(sample.windSpeed) + (series.windUnit ? " " + series.windUnit : "") : unavailable;
    const note = el("small", "weather-note");
    if (edited) {
      const parts = [stamp];
      if (has("condition")) parts.push(state);
      if (range) {
        const temps=el("span","weather-forecast-range");
        if (has("temperature")) temps.append(high);
        if (has("low")) temps.append(low);
        parts.push(temps);
      }
      if (measures) {
        note.classList.add("forecast-metrics");
        if (has("rain")) note.append(metric("rain",node.rainLabelMode,rainLabel,rain,icons));
        if (has("probability")) {
          const chance=sample?.precipitationProbability;
          note.append(metric("probability","text",zh?"降雨機率":"Rain chance",
            Number.isFinite(chance) ? numbers.format(chance)+"%" : unavailable,icons));
        }
        if (has("wind")) note.append(metric("wind",node.windLabelMode,windLabel,speed,icons));
        parts.push(note);
      }
      row.append(...(table ? parts.map(part=>region("td","",part)) : parts));
      body.append(row);
      continue;
    }
    if (customized) {
      const precipitation=metric("rain",node.rainLabelMode,rainLabel,rain,icons);
      if (hourly) precipitation.classList.add("weather-low");
      note.classList.add("forecast-metrics");
      note.replaceChildren(precipitation,metric("wind",node.windLabelMode,windLabel,speed,icons));
    }
    const last=customized && hourly ? note : low;
    if (table) row.append(...[stamp,state,high,last].map((item) => region("td", "", item)));
    else if (hourly) row.append(stamp, state, high, last);
    else row.append(stamp, state, region("span", "weather-forecast-range", high, low));
    if (customized) {
      if (!hourly) (table ? state.parentElement : row).append(note);
    } else if (details && (!hourly || hasWind)) {
      const metrics = [];
      if (!hourly) metrics.push(rainLabel + " " + rain);
      if (hasWind) metrics.push(windLabel + " " + speed);
      note.textContent = metrics.join(" · ");
      note.style.display = "block";
      note.style.whiteSpace = "normal";
      note.style.overflowWrap = "anywhere";
      if (table) state.parentElement.append(note);
      else row.append(note);
    }
    body.append(row);
  }
  host.replaceChildren(collection);
}
