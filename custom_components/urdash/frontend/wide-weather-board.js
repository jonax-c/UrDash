import { drawChart, resolveWeather } from "./graphics.js";
import { bundledTileIcon } from "./status-tiles.js";

export const wideBlockIcons = {
  wideHeader: "home",
  wideMediaHeading: "music",
  wideBathroom: "humidity",
  wideScenes: "palette",
};

export function wideIcon(icon) {
  const host = document.createElement("span");
  host.className = "wide-icon";
  host.setAttribute("aria-hidden", "true");
  host.append(bundledTileIcon(icon));
  return host;
}

function item(tag, className, text = "") {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text;
  return element;
}

function conditionIcon(condition) {
  const { glyph, label } = resolveWeather({}, { status: "ready", value: condition });
  const figure = item("span", "wide-weather-icon");
  if (!condition) return figure;
  figure.setAttribute("role", "img");
  figure.setAttribute("aria-label", label);
  const icon = {
    sunny: "historySun", partlycloudy: "sunCloud", cloudy: "cloud",
    rainy: "rainCloud", pouring: "rainCloud", "lightning-rainy": "rainCloud",
  }[condition];
  if (icon) figure.append(bundledTileIcon(icon));
  else figure.textContent = glyph;
  return figure;
}

function numberText(value, format, suffix) {
  return Number.isFinite(value) ? format.format(value) + suffix : "—";
}

export function wideVolumeControl(card, adjustable) {
  const action = item(adjustable ? "summary" : "span", "wide-volume-summary");
  const output = item("span", "wide-volume-value");
  action.append(bundledTileIcon("speaker"), output);
  if (!adjustable) return { control: action, output, action };

  const control = item("details", "wide-volume-disclosure");
  control.append(action, card);
  control.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !control.open) return;
    event.preventDefault();
    control.open = false;
    action.focus();
  });
  return { control, output, action };
}

function currentValue(reading, format, suffix) {
  return numberText(reading?.status === "ready" ? reading.value : null, format, suffix);
}

const hourlyCurve = {
  shape: "line",
  interpolation: "smooth",
  markers: { start: { radius: 5.5, fill: "#76D37D", outline: "#183B30", width: 2 } },
  strokeGradient: [{ offset: 0, color: "#98CF6D" }, { offset: 1, color: "#31D5C2" }],
};

function renderHourly(host, series, format, locale, timeZone) {
  const points = series?.status === "ready"
    ? series.points.filter((_, index) => index % 2 === 0).slice(0, 9) : [];
  if (!points.length) {
    host.replaceChildren(item("p", "wide-forecast-status", "Hourly forecast unavailable"));
    return;
  }
  const labels = item("div", "wide-hour-labels");
  const times = item("div", "wide-hour-times");
  const chart = item("div", "wide-hour-chart");
  const hour = new Intl.DateTimeFormat(locale, { timeZone, hour: "numeric", hour12: true });
  for (const [index, point] of points.entries()) {
    const reading = item("div");
    const stamp = item("time");
    const now = Date.now();
    const isNow = index === 0 && Date.parse(point.time) <= now && now < Date.parse(point.end);
    stamp.dateTime = point.time;
    stamp.textContent = isNow ? "Now" : hour.format(new Date(point.time));
    if (index === 0 || index >= points.length - 2 || point.condition === "lightning-rainy")
      reading.append(conditionIcon(point.condition));
    reading.append(item("strong", "", numberText(point.value, format, "°")));
    labels.append(reading);
    times.append(stamp);
  }
  for (const row of [labels, times]) row.style.setProperty("--wide-hours", String(points.length));
  drawChart(chart, hourlyCurve, { ...series, points }, locale);
  const graph = chart.querySelector(".chart-svg");
  graph?.setAttribute("preserveAspectRatio", "none");
  const marker = graph?.querySelector('[data-endpoint="start"]');
  if (marker) {
    const [, , width, height] = graph.getAttribute("viewBox").split(" ").map(Number);
    const dot = item("span", "wide-hour-start");
    dot.setAttribute("aria-hidden", "true");
    dot.style.left = Number(marker.getAttribute("cx")) / width * 100 + "%";
    dot.style.top = Number(marker.getAttribute("cy")) / height * 100 + "%";
    marker.remove();
    graph.after(dot);
  }
  const details = chart.querySelector("details");
  if (details) details.querySelector("summary").textContent = "Hourly values and times";
  host.replaceChildren(labels, chart, times);
}

function applicableDay(points, key) {
  return points.find((point) => key.format(new Date(point.time)) === key.format(new Date()))
    ?? points[0];
}

function renderDaily(host, series, format, locale, timeZone) {
  const points = series?.status === "ready" ? series.points.slice(0, 4) : [];
  if (!points.length) {
    host.replaceChildren(item("p", "wide-forecast-status", "Daily forecast unavailable"));
    return;
  }
  const day = new Intl.DateTimeFormat(locale, { timeZone, weekday: "short" });
  const date = new Intl.DateTimeFormat(locale, { timeZone, dateStyle: "short" });
  const today = date.format(new Date());
  const deck = item("ul", "wide-days");
  for (const point of points) {
    const entry = item("li");
    const stamp = item("time", "", date.format(new Date(point.time)) === today
      ? "Today" : day.format(new Date(point.time)));
    stamp.dateTime = point.time;
    const rain = Number.isFinite(point.precipitationProbability) && point.precipitationProbability > 0
      ? format.format(point.precipitationProbability) + "%" : "";
    const range = item("span", "wide-day-range");
    range.setAttribute("aria-hidden", "true");
    const high = item("strong", "wide-day-high", numberText(point.high, format, "°"));
    const low = item("span", "wide-day-low", numberText(point.low, format, "°"));
    high.setAttribute("aria-label", "High " + high.textContent);
    low.setAttribute("aria-label", "Low " + low.textContent);
    const width = Number.isFinite(point.high) && Number.isFinite(point.low)
      ? Math.max(0, point.high - point.low) : 0;
    range.style.setProperty("--wide-day-spread", String(Math.min(width, 14)));
    const chance = item("span", "wide-rain", rain);
    if (rain) chance.title = "Chance of precipitation";
    entry.append(stamp, conditionIcon(point.condition), chance, high, range, low);
    deck.append(entry);
  }
  host.replaceChildren(deck);
}

export function wideWeather(node, locale, timeZone, read, bind, fetch, dispose) {
  const root = item("section", "wide-weather-readings");
  root.setAttribute("aria-label", "Weather");
  const amount = item("strong", "wide-weather-temperature");
  const status = item("p", "wide-weather-condition");
  const forecasts = item("div", "wide-forecasts");
  const hourly = item("div", "wide-hourly");
  const daily = item("div", "wide-daily");
  hourly.setAttribute("role", "group");
  hourly.setAttribute("aria-label", "Hourly forecast");
  daily.setAttribute("role", "group");
  daily.setAttribute("aria-label", "Daily forecast");
  forecasts.append(hourly, daily);
  root.append(amount, status, forecasts);
  const format = new Intl.NumberFormat(locale, { maximumFractionDigits: 0 });
  let currentDay;
  const update = () => {
    const temperature = currentValue(read(node.temperatureId), format, "");
    amount.replaceChildren(temperature);
    if (temperature !== "—") amount.append(item("sup", "", "°"));
    const parts = [resolveWeather({}, read(node.bindingId)).label];
    if (currentDay) {
      const high = numberText(currentDay.high, format, "°");
      const low = numberText(currentDay.low, format, "°");
      if (high !== "—" || low !== "—") parts.push(high + " / " + low);
    }
    status.textContent = parts.join(" · ");
  };
  for (const key of [node.bindingId, node.temperatureId]) if (key) bind(key, update);
  update();

  let open = true;
  const timers = [];
  const watch = (key, host, render) => {
    if (!key) {
      render(null);
      return;
    }
    host.append(item("p", "wide-forecast-status", "Loading forecast…"));
    let timer;
    const load = async () => {
      let series;
      try { series = await fetch(key); } catch { series = null; }
      if (!open) return;
      render(series);
      timer = setTimeout(load, 60000);
    };
    timers.push(() => clearTimeout(timer));
    void load();
  };
  watch(node.hourlyId, hourly, (series) =>
    renderHourly(hourly, series, format, locale, series?.timeZone ?? timeZone));
  watch(node.dailyId, daily, (series) => {
    const zone = series?.timeZone ?? timeZone;
    renderDaily(daily, series, format, locale, zone);
    currentDay = series?.status === "ready" && applicableDay(series.points,
      new Intl.DateTimeFormat(locale, { timeZone: zone, dateStyle: "short" }));
    update();
  });
  dispose(() => {
    open = false;
    for (const clear of timers) clear();
  });
  return root;
}

export function wideRoom(node, locale, read, bind) {
  const tile = item("section", "wide-room-readings");
  const text = item("div");
  const values = item("p");
  text.append(values, item("h3", "", node.label));
  tile.append(wideIcon(node.icon), text);
  const degrees = new Intl.NumberFormat(locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const percents = new Intl.NumberFormat(locale, { maximumFractionDigits: 0 });
  const update = () => {
    const temperature = currentValue(read(node.temperatureId), degrees, "°");
    const humidity = currentValue(read(node.humidityId), percents, "%");
    values.replaceChildren(temperature, " · ", bundledTileIcon("humidity"), " ", humidity);
    values.setAttribute("aria-label", "Temperature " + temperature + ", humidity " + humidity);
  };
  for (const key of [node.temperatureId, node.humidityId]) if (key) bind(key, update);
  update();
  return tile;
}
