import { bundledTileIcon } from "./status-tiles.js";

function element(tag, className) {
  const node = document.createElement(tag);
  node.className = className;
  return node;
}

export function utilitiesRail(nav) {
  const rail = element("div", "utilities-rail");
  rail.append(nav);
  return rail;
}

export function utilitiesChrome(root, timeZone, dispose) {
  const [status, tabs, residents] = root.children;
  const rail = tabs?.querySelector(":scope > .utilities-rail");
  if (!status || !rail || !residents) return;
  const statusClock = element("time", "utilities-status-clock");
  const hours = element("span", "utilities-status-hours");
  const words = element("span", "utilities-status-date");
  const clock = element("time", "utilities-clock");
  const large = element("span", "utilities-clock-hours");
  const date = element("span", "utilities-clock-date");
  const greeting = element("div", "utilities-greeting");
  const message = element("span", "utilities-greeting-text");
  statusClock.append(hours, words);
  clock.append(large, date);
  greeting.append(bundledTileIcon("sunCloud"), message);
  status.prepend(statusClock);
  rail.prepend(clock);
  if (residents.childElementCount) rail.append(residents);
  else residents.remove();
  rail.append(greeting);

  const timeFormat = new Intl.DateTimeFormat("de-DE", {
    hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone,
  });
  const longDate = new Intl.DateTimeFormat("de-DE", {
    weekday: "long", day: "numeric", month: "long", timeZone,
  });
  const shortDate = new Intl.DateTimeFormat("de-DE", {
    weekday: "long", day: "2-digit", month: "2-digit", year: "numeric", timeZone,
  });
  const update = () => {
    const now = new Date();
    const time = timeFormat.format(now);
    statusClock.dateTime = clock.dateTime = now.toISOString();
    hours.textContent = large.textContent = time;
    words.textContent = longDate.format(now);
    date.textContent = shortDate.format(now);
    const hour = Number(time.slice(0, 2));
    message.textContent = hour < 12 ? "Guten Morgen" : hour < 18 ? "Guten Tag" : "Guten Abend";
  };
  update();
  const timer = setInterval(update, 15000);
  dispose(() => clearInterval(timer));
}
