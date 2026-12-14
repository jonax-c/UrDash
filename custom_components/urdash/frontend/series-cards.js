import { resolveWeather } from "./graphics.js";
import { renderReading } from "./dashboard-composition.js";
import { translated, weatherIcons } from "./dashboard-language.js";
import { bundledTileIcon } from "./status-tiles.js";

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

export function gaugeMaximum(node, reading, read, units) {
  if (!node.fullScale) return node.max;
  const scale = node.fullScale;
  const configured = scale.target ?? scale.capacity;
  const sample = configured ?? read(scale.bindingId);
  if (!sample || (!configured && sample.status !== "ready") || !Number.isFinite(sample.value))
    return null;
  const unit = sample.unit, target = reading?.unit;
  let max = sample.value;
  if (unit !== target) {
    const group = units.find((family) => Object.hasOwn(family, unit) && Object.hasOwn(family, target));
    if (!group) return null;
    max *= group[unit] / group[target];
  }
  return max > 0 && max > node.min && Number.isFinite(max) ? max : null;
}

function localDate(format, date) {
  const parts = Object.fromEntries(format.formatToParts(date).map(({type, value}) => [type, value]));
  return parts.year + "-" + parts.month + "-" + parts.day;
}

export function dailyItems(item, series, zone, now = new Date()) {
  const format = new Intl.DateTimeFormat("en", {
    timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit",
  });
  const samples = new Map();
  for (const point of [...(series.points ?? [])].sort((a, b) => Date.parse(a.time) - Date.parse(b.time))) {
    const date = new Date(point.time);
    if (Number.isNaN(date.valueOf())) continue;
    const key = localDate(format, date);
    if (!samples.has(key)) samples.set(key, point);
  }
  const today = localDate(format, now);
  const anchor = item.anchor === "seriesStart" ? samples.keys().next().value ?? today : today;
  const start = new Date(anchor + "T00:00:00Z");
  if (item.anchor === "previousWeek")
    start.setUTCDate(start.getUTCDate() - (start.getUTCDay() + 6) % 7 - 7);
  return Array.from({ length: item.count }, (_, i) => {
    const day = new Date(start);
    day.setUTCDate(start.getUTCDate() + item.offset + i);
    const key = day.toISOString().slice(0, 10);
    const sample = samples.get(key);
    return { key, day, sample, value: sample?.[item.field] };
  });
}

export function renderDaily(host, node, series, locale, timeZone, icons, composed = false) {
  const date = new Intl.DateTimeFormat(locale, {timeZone: "UTC", weekday: "short", month: "short", day: "numeric"});
  const format = new Intl.NumberFormat(locale, {maximumFractionDigits: 2});
  const slots = dailyItems(node.item, series, series.timeZone ?? timeZone);
  const previous = new Map(Array.from(host.children, (child) => [child.dataset.day, child]));
  const cards = slots.map(({key, day, sample, value}) => {
    const card = previous.get(key) ?? element("article");
    card.className = "series-day";
    card.dataset.day = key;
    const stamp = element("time", date.format(day));
    stamp.dateTime = key;
    const unit = node.item.field === "precipitationProbability" ? "%" : series.unit;
    const measured = Number.isFinite(value);
    const output = element("strong", measured
      ? [format.format(value), unit].filter(Boolean).join(" ")
      : translated(locale, series.status === "loading" ? "Loading…" : "Unavailable"));
    if (composed && measured && unit) renderReading(output, output.textContent, format.format(value), " " + unit);
    card.replaceChildren(stamp, output);
    if (node.item.display === "weather" && sample?.condition) {
      const weather = resolveWeather(node, {status: "ready", value: sample.condition}, locale);
      const icon = Object.hasOwn(weatherIcons, sample.condition) ? weatherIcons[sample.condition] : null;
      const mark = element("span");
      if (icon && icons && Object.hasOwn(icons, icon)) {
        mark.className = "bundled-forecast";
        mark.append(bundledTileIcon(icon, icons[icon]), element("span", weather.label));
      } else {
        mark.textContent = weather.glyph;
        mark.setAttribute("role", "img");
        mark.setAttribute("aria-label", weather.label);
      }
      card.append(mark);
    } else if (node.item.display === "meter" && measured) {
      const track = element("meter");
      track.min = node.item.min;
      track.max = node.item.max;
      track.value = Math.min(node.item.max, Math.max(node.item.min, value));
      track.setAttribute("aria-label", stamp.textContent);
      card.append(track);
    }
    return card;
  });
  host.replaceChildren(...cards);
}

export function renderUsage(output, result, locale, composed = false) {
  if (result.status !== "ready") {
    output.textContent = translated(locale, result.status === "loading" ? "Loading…" : "Usage unavailable");
    return;
  }
  const number = new Intl.NumberFormat(locale, {maximumFractionDigits: 3});
  const amount = number.format(result.value);
  const unit = " " + result.unit;
  if (composed) renderReading(output, amount + unit, amount, unit);
  else output.textContent = amount + unit;
  if (result.partial) {
    const format = new Intl.DateTimeFormat(locale, {
      timeZone: result.timeZone, dateStyle: "short", timeStyle: "short",
    });
    output.append(" · " + translated(locale, "Partial through") + " " + format.format(new Date(result.asOf)));
  }
}
