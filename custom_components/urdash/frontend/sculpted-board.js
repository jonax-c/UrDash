import { bundledTileIcon } from "./status-tiles.js";

const phrases = {
  "clear-night": ["clear night", "sunCloud"],
  sunny: ["sunny", "sunCloud"],
  partlycloudy: ["partly cloudy", "sunCloud"],
  cloudy: ["cloudy", "cloud"],
  rainy: ["a little rain", "rainCloud"],
  pouring: ["heavy rain", "rainCloud"],
  lightning: ["thunderstorm", "rainCloud"],
  "lightning-rainy": ["thunderstorm", "rainCloud"],
  snowy: ["snow", "rainCloud"],
  "snowy-rainy": ["sleet", "rainCloud"],
  hail: ["hail", "rainCloud"],
  fog: ["fog", "cloud"],
  windy: ["windy", "cloud"],
  "windy-variant": ["windy", "cloud"],
  exceptional: ["exceptional conditions", "cloud"],
};

export function sculptedHeader(locale, timeZone, dispose) {
  const head = document.createElement("header");
  head.className = "sculpted-header";
  const strip = document.createElement("div"), calendar = document.createElement("div");
  const clock = document.createElement("time"), day = document.createElement("span"), date = document.createElement("span");
  const status = document.createElement("span"), dots = document.createElement("span");
  status.className = "sculpted-status";
  status.setAttribute("aria-hidden", "true");
  status.append(bundledTileIcon("notifications"), bundledTileIcon("paperPlane"));
  dots.className = "sculpted-dots";
  dots.setAttribute("aria-hidden", "true");
  for (const color of ["blue", "red", "yellow", "green"]) {
    const dot = document.createElement("i");
    dot.dataset.color = color;
    dots.append(dot);
  }
  strip.append(clock, status, dots);
  calendar.append(day, date);
  head.append(strip, calendar);
  const timeFormat = new Intl.DateTimeFormat(locale, { timeZone, hourCycle: "h23", hour: "2-digit", minute: "2-digit" });
  const dayFormat = new Intl.DateTimeFormat(locale, { timeZone, weekday: "long" });
  const dateFormat = new Intl.DateTimeFormat(locale, { timeZone, month: "long", day: "numeric" });
  const update = () => {
    const now = new Date();
    clock.dateTime = now.toISOString();
    clock.textContent = timeFormat.formatToParts(now)
      .filter(({ type }) => type === "hour" || type === "minute")
      .map(({ value }) => value)
      .join(".");
    clock.setAttribute("aria-label", timeFormat.format(now));
    day.textContent = dayFormat.format(now);
    date.textContent = dateFormat.format(now);
  };
  update();
  const timer = setInterval(update, 15000);
  dispose(() => clearInterval(timer));
  return head;
}

function tomorrowCondition(series, timeZone) {
  if (series?.status !== "ready") return null;
  const calendar = new Intl.DateTimeFormat("en-CA", {
    timeZone, year: "numeric", month: "2-digit", day: "2-digit",
  });
  const observed = new Date(series.observedAt ?? Date.now());
  const fields = Object.fromEntries(calendar.formatToParts(observed).map(({ type, value }) => [type, Number(value)]));
  const next = new Date(Date.UTC(fields.year, fields.month - 1, fields.day + 1)).toISOString().slice(0, 10);
  return series.points.find((point) => calendar.format(new Date(point.time)) === next)?.condition;
}

export function sculptedWeather(node, watch, getValue, fetch, timeZone, dispose) {
  const item = document.createElement("div");
  item.className = "sculpted-weather-part";
  item.dataset.display = node.display;
  const label = document.createElement("strong");
  if (node.display === "icon") {
    const render = () => {
      const data = getValue();
      const [spoken, glyph] = data?.status === "ready" ? phrases[data.value] || ["Weather unavailable"] : ["Weather unavailable"];
      item.setAttribute("role", "img");
      item.setAttribute("aria-label", spoken);
      item.replaceChildren(glyph ? bundledTileIcon(glyph) : "—");
    };
    watch(render);
    render();
    return item;
  }
  const tomorrow = document.createElement("span");
  tomorrow.textContent = node.forecastId ? "Loading forecast…" : "Tomorrow’s forecast unavailable";
  item.append(label, tomorrow);
  const render = () => {
    const data = getValue();
    label.textContent = data?.status === "ready" ? phrases[data.value]?.[0] ?? "Weather unavailable" : "Weather unavailable";
  };
  watch(render);
  render();
  if (!node.forecastId) return item;
  let open = true, timer;
  const load = async () => {
    let next;
    try {
      const series = await fetch(node.forecastId);
      next = phrases[tomorrowCondition(series, series?.timeZone ?? timeZone)]?.[0];
    } catch {
      next = null;
    }
    if (!open) return;
    tomorrow.textContent = next ? "Tomorrow’s " + next.replace(/^a little /, "") : "Tomorrow’s forecast unavailable";
    timer = setTimeout(load, 60000);
  };
  void load();
  dispose(() => {
    open = false;
    clearTimeout(timer);
  });
  return item;
}
