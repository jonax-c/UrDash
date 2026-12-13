import { resolveWeather } from "./graphics.js";
import { bundledTileIcon } from "./status-tiles.js";
import { greetingText } from "./phase-two.js";

function clockFormat(locale, timeZone, padded) {
  return new Intl.DateTimeFormat(locale, {
    timeZone, hour: padded ? "2-digit" : "numeric", minute: "2-digit", hour12: true,
  });
}

export function sensorPageChrome(nav, locale, timeZone, dispose) {
  nav.classList.add("sensor-page-nav");
  const clock = document.createElement("time");
  const menu = document.createElement("span");
  const overflow = document.createElement("span");
  const edge = document.createElement("div");
  menu.className = "sensor-page-menu";
  overflow.className = "sensor-page-options";
  edge.className = "sensor-page-edge";
  const format = clockFormat(locale, timeZone, false);
  const update = () => {
    const now = new Date();
    clock.dateTime = now.toISOString();
    clock.textContent = format.formatToParts(now)
      .filter(({ type }) => type === "hour" || type === "minute")
      .map(({ value }) => value).join(":");
  };
  update();
  const timer = setInterval(update, 15000);
  dispose(() => clearInterval(timer));
  for (const element of [menu, overflow, edge]) element.setAttribute("aria-hidden", "true");
  nav.prepend(clock, menu);
  nav.append(overflow);
  return edge;
}

export function sensorGreeting(node, locale, timeZone, read, bind, dispose, readViewer, watchViewer) {
  const tile = document.createElement("section");
  tile.className = "sensor-greeting";
  const greeting = document.createElement("p");
  const clock = document.createElement("time");
  const date = document.createElement("span");
  const conditions = document.createElement("div");
  const icon = document.createElement("span");
  const degrees = document.createElement("span");
  icon.className = "sensor-greeting-icon";
  conditions.className = "sensor-greeting-weather";
  degrees.className = "sensor-greeting-degrees";
  const label = document.createElement("span");
  greeting.append(label);
  const name = document.createElement("strong");
  if (node.name || node.viewerName) greeting.append(name);
  conditions.append(icon, degrees);
  tile.append(greeting, clock, date, conditions);
  const format = clockFormat(locale, timeZone, true);
  const weekday = new Intl.DateTimeFormat(locale, { timeZone, weekday: "long", month: "long", day: "numeric" });
  const hours = new Intl.DateTimeFormat("en-GB", { timeZone, hour: "2-digit", hourCycle: "h23" });
  const updateTime = () => {
    const now = new Date();
    const hour = Number(hours.format(now));
    const displayName = node.viewerName ? readViewer() : node.name;
    const welcome = node.viewerName ? greetingText(now, locale, timeZone)
      : hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
    label.textContent = welcome + (displayName ? locale?.startsWith("zh") && node.viewerName ? "，" : "," : "");
    name.textContent = displayName || "";
    name.hidden = !displayName;
    clock.dateTime = now.toISOString();
    clock.textContent = format.format(now);
    date.textContent = weekday.format(now);
  };
  const amount = new Intl.NumberFormat(locale, { maximumFractionDigits: 0 });
  const updateWeather = () => {
    const condition = read(node.bindingId);
    const weather = resolveWeather({}, condition);
    icon.replaceChildren();
    if (condition?.status === "ready") {
      icon.setAttribute("role", "img");
      icon.setAttribute("aria-label", weather.label);
      if (condition.value === "partlycloudy") {
        icon.append(bundledTileIcon("historySun"), bundledTileIcon("cloud"));
      } else if (condition.value === "clear-night") {
        icon.textContent = weather.glyph;
      } else {
        const variant = condition.value === "sunny" ? "historySun"
          : ["rainy", "pouring", "lightning-rainy"].includes(condition.value) ? "rainCloud" : "cloud";
        icon.append(bundledTileIcon(variant));
      }
    } else {
      icon.removeAttribute("role");
      icon.removeAttribute("aria-label");
    }
    const reading = read(node.temperatureId);
    const available = reading?.status === "ready" && Number.isFinite(reading.value);
    degrees.textContent = available ? amount.format(reading.value) + "°" : "°";
    degrees.setAttribute("aria-label", available ? amount.format(reading.value) + " " + reading.unit : "Weather temperature unavailable");
  };
  updateTime();
  updateWeather();
  for (const key of [node.bindingId, node.temperatureId]) if (key) bind(key, updateWeather);
  watchViewer?.(updateTime);
  const timer = setInterval(updateTime, 15000);
  dispose(() => clearInterval(timer));
  return tile;
}

export function sensorCard(tile, heading, config, locale, timeZone, read, bind) {
  const current = document.createElement("p");
  const values = document.createElement("dl");
  const digits = config.digits ?? 0;
  const format = new Intl.NumberFormat(locale, { minimumFractionDigits: digits, maximumFractionDigits: digits });
  current.className = "sensor-card-current";
  values.className = "sensor-card-extrema";
  const extrema = Object.fromEntries(["min", "max"].map((key) => {
    const group = document.createElement("div");
    const term = document.createElement("dt");
    term.textContent = key === "min" ? "Min" : "Max";
    const reading = document.createElement("dd");
    const stamp = document.createElement("dd");
    group.append(term, reading, stamp);
    values.append(group);
    return [key, { reading, stamp }];
  }));
  heading.append(bundledTileIcon(config.icon));
  const update = () => {
    const value = read(config.readingId);
    const ready = value?.status === "ready" && Number.isFinite(value.value);
    current.textContent = ready ? format.format(value.value) : "—";
    if (ready && value.unit) {
      const unit = document.createElement("small");
      unit.textContent = value.unit;
      current.append(unit);
    }
  };
  bind(config.readingId, update);
  update();
  tile.append(current, values);
  const showTime = clockFormat(locale, timeZone, false);
  return (series) => {
    for (const [key, { reading, stamp }] of Object.entries(extrema)) {
      const sample = series.extrema?.[key];
      reading.textContent = Number.isFinite(sample?.value)
        ? (format.format(sample.value) + " " + (series.unit ?? "")).trim() : "—";
      stamp.replaceChildren();
      const occurred = new Date(sample?.time);
      if (sample?.time && Number.isFinite(occurred.valueOf())) {
        const time = document.createElement("time");
        time.dateTime = occurred.toISOString();
        time.textContent = showTime.format(occurred);
        stamp.append(time);
      } else stamp.textContent = "—";
    }
  };
}
