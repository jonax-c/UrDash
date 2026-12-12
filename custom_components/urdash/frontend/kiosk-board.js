import { bundledTileIcon, formatTileValue } from "./status-tiles.js";

function element(tag, className, content) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (content) node.textContent = content;
  return node;
}

export function kioskHeader(node, timeZone, read, bind, dispose) {
  const header = element("header", "kiosk-header");
  const clock = element("time", "kiosk-clock");
  const minutes = element("span"), seconds = element("sup");
  const date = element("span", "kiosk-clock-date");
  const fullDate = new Intl.DateTimeFormat("de-DE", { dateStyle: "full", timeZone });
  const clockFormat = new Intl.DateTimeFormat("de-DE", {
    hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23", timeZone,
  });
  const updateClock = () => {
    const now = new Date();
    const parts = Object.fromEntries(clockFormat.formatToParts(now).map(({ type, value }) => [type, value]));
    minutes.textContent = parts.hour + ":" + parts.minute;
    seconds.textContent = parts.second;
    date.textContent = fullDate.format(now);
    clock.dateTime = now.toISOString();
  };
  clock.append(minutes, seconds, date);
  updateClock();
  const timer = setInterval(updateClock, 1000);
  dispose(() => clearInterval(timer));
  const status = element("div", "kiosk-header-status");
  for (const [index, id] of [node.residentOneId, node.residentTwoId].entries()) {
    if (!id) continue;
    const person = element("span", "kiosk-resident");
    person.append(bundledTileIcon("profile"));
    const update = () => {
      const data = read(id);
      const ready = data?.status === "ready";
      person.dataset.presence = ready ? data.value ? "home" : "away" : "unknown";
      person.setAttribute("role", "img");
      person.setAttribute("aria-label", "Person " + (index + 1) + ": " + (ready ? data.value ? "Zu Hause" : "Abwesend" : "Nicht verfügbar"));
    };
    bind(id, update);
    update();
    status.append(person);
  }
  const weather = element("div", "kiosk-header-weather");
  const temperature = element("strong"), condition = element("span");
  const conditions = {
    "clear-night": "Klare Nacht", sunny: "Sonnig", cloudy: "Bewölkt",
    partlycloudy: "Teilweise bewölkt", rainy: "Regen", fog: "Nebel", snowy: "Schnee",
  };
  const updateWeather = () => {
    const reading = read(node.temperatureId), sky = read(node.bindingId);
    temperature.textContent = reading?.status === "ready" ? formatTileValue(reading, "de-DE", { digits: 1 }) : "—";
    condition.textContent = sky?.status === "ready" ? conditions[sky.value] ?? sky.value : "Nicht verfügbar";
    if (sky?.value === "clear-night") condition.prepend(bundledTileIcon("moon"));
  };
  for (const id of [node.temperatureId, node.bindingId]) if (id) bind(id, updateWeather);
  updateWeather();
  weather.append(temperature, condition);
  status.append(weather, element("strong", "kiosk-title", "Kiosk"));
  header.append(clock, status);
  return header;
}

export function kioskDetails(tile, state, button, type, timeZone) {
  tile.dataset.kioskDetails = type;
  const title = type === "camera" ? "Kamera anzeigen" : "Kalender anzeigen";
  button.setAttribute("aria-label", title);
  if (type === "calendar") button.textContent = title;
  else {
    const faces = element("span", "kiosk-camera-faces");
    faces.setAttribute("aria-hidden", "true");
    faces.append(element("span", "", "👦"), element("span", "", "👶"));
    button.replaceChildren(faces);
  }
  const calendar = new Intl.DateTimeFormat("de-DE", { month: "long", timeZone });
  const day = new Intl.DateTimeFormat("de-DE", { day: "numeric", timeZone });
  return (reading) => {
    state.classList.toggle("kiosk-visually-hidden", type === "camera" && !!reading);
    if (!reading) {
      state.textContent = "Nicht verfügbar";
      return;
    }
    if (type === "camera") {
      state.textContent = reading.value;
      return;
    }
    const start = reading.startsAt && new Date(reading.startsAt);
    if (start && !Number.isNaN(start.getTime())) {
      state.replaceChildren(
        element("span", "kiosk-calendar-month", calendar.format(start).slice(0, 3).toUpperCase()),
        element("strong", "kiosk-calendar-day", day.format(start)),
        element("span", "kiosk-calendar-event", reading.value),
      );
    }
  };
}
