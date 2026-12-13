import { calendarDays } from "./energy-board.js";

const greetings = {
  en: ["Good morning", "Good afternoon", "Good evening"],
  de: ["Guten Morgen", "Guten Tag", "Guten Abend"],
  nl: ["Goedemorgen", "Goedemiddag", "Goedenavond"],
  zh: ["早安", "午安", "晚安"],
};

export function greetingText(date, locale, timeZone) {
  const language = locale?.split("-")[0]?.toLowerCase();
  const hour = Number(new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit", hourCycle: "h23", timeZone,
  }).format(date));
  return (greetings[language] ?? greetings.en)[hour < 12 ? 0 : hour < 18 ? 1 : 2];
}

export function greetingWithName(greeting, name, locale) {
  return name ? greeting + (locale?.startsWith("zh") ? "，" : ", ") + name : greeting;
}

export function nextRelative(value, direction, limits, endpoint) {
  if (limits?.options?.length) {
    const index = limits.options.indexOf(value);
    return index < 0 ? undefined : limits.options[index + (direction === "up" ? 1 : -1)];
  }
  if (!Number.isFinite(value) || !Number.isFinite(limits?.step)) return;
  const { min, max, step } = limits;
  if (direction === "up" ? value >= max : value <= min) return;
  const offset = endpoint ? direction === "up" ? 0.5 : -0.5 : 0;
  const position = (value + offset - min) / step;
  const index = endpoint ? Math.ceil(position - 1e-7) - (direction === "down" ? 1 : 0)
    : direction === "up" ? Math.floor(position + 1e-7) + 1 : Math.ceil(position - 1e-7) - 1;
  const target = Number(Math.max(min, min + index * step).toFixed(10));
  if (target > max) return endpoint ? max : undefined;
  return endpoint ? Math.round(target) : target;
}

export function millisecondsToMidnight(now, timeZone) {
  const current = now.getTime();
  let low = current, high = current + 36 * 3600000;
  while (high - low > 1) {
    const middle = Math.floor((low + high) / 2);
    if (calendarDays(now, new Date(middle), timeZone) === 0) low = middle;
    else high = middle;
  }
  return high - current;
}


export function observeReading(ready, fetch, render, timeZone, now = () => new Date()) {
  let open = true, pending = false, refreshAgain = false, version = 0, timer;
  function schedule() {
    timer = setTimeout(refresh, Math.min(60000, millisecondsToMidnight(now(), timeZone)));
  }
  async function refresh() {
    clearTimeout(timer);
    if (!open) return;
    if (!ready()) {
      version++;
      refreshAgain = false;
      render({ status: "unavailable" });
      return;
    }
    if (pending) {
      version++;
      refreshAgain = true;
      return;
    }
    pending = true;
    const request = version;
    let result;
    try {
      result = await fetch();
    } catch {
      result = { status: "unavailable" };
    }
    pending = false;
    if (!open) return;
    if (request === version) render(result);
    if (refreshAgain) {
      refreshAgain = false;
      void refresh();
    } else if (ready()) schedule();
  }
  return {
    refresh,
    dispose() {
      open = false;
      clearTimeout(timer);
    },
  };
}

export function watchCountdown(output, ready, fetch, timeZone, now = () => new Date()) {
  const render = (result) => {
    if (result.status === "ready") {
      const days = Math.max(0, calendarDays(now(), new Date(result.startsAt), timeZone));
      const relative = days === 0 ? "Today" : days === 1 ? "In 1 day" : "In " + days + " days";
      output.textContent = result.title + " · " + relative;
    } else output.textContent = result.status === "empty" ? "No matching event" : "Unavailable";
  };
  return observeReading(ready, fetch, render, timeZone, now);
}
