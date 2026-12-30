import { formatReadingLabel, ordered } from "./tuning.js";
import { translated, stateText, weatherIcons } from "./dashboard-language.js";
import { bundledTileIcon, mediaSymbols } from "./status-tiles.js";
import { renderReading } from "./dashboard-composition.js";
import { weatherGlyph, weatherScenery } from "./weather-artwork.js";
import { liveScene, paintMotion } from "./weather-motion.js";
import { arrangeWeather } from "./weather-layout.js";

const CONDITIONS = {
  rain: ["rainy", "pouring", "lightning-rainy"],
  sunHalo: ["sunny"],
  snow: ["snowy", "snowy-rainy"],
};

function el(tag, name, text) {
  const node = document.createElement(tag);
  if (name) node.className = name;
  if (text !== undefined) node.textContent = text;
  return node;
}

function mountArt(host, {effect, look, layout}, icons, allowsMotion) {
  const silhouette = el("span", "weather-silhouette");
  const atmosphere = el("span", "weather-atmosphere");
  host.setAttribute("aria-hidden", "true");
  const landscape = layout ? weatherScenery(look) : null;
  if (landscape) host.append(landscape);
  host.append(atmosphere, silhouette);
  const preference = globalThis.matchMedia?.("(prefers-reduced-motion: reduce)");
  let visible = typeof IntersectionObserver !== "function";
  const responsive = effect === "live" || effect === "precipitation";
  if (responsive) host.dataset.weatherMotion = effect;
  let current;
  let active;
  function playback() {
    host.dataset.playback = preference?.matches || !allowsMotion()
      ? "static"
      : visible && !document.hidden ? "playing" : "paused";
  }
  const observer = typeof IntersectionObserver === "function" ? new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    playback();
  }) : null;
  observer?.observe(host);
  preference?.addEventListener("change", playback);
  document.addEventListener("visibilitychange", playback);
  playback();

  function update(reading) {
    const condition = reading?.status === "ready" ? reading.value : null;
    if (condition === current) return;
    current = condition;
    const name = Object.hasOwn(weatherIcons, condition) ? weatherIcons[condition] : null;
    if (name) {
      silhouette.dataset.weatherGlyph = name;
      silhouette.replaceChildren(weatherGlyph(name, layout ? look : undefined, icons));
    } else {
      delete silhouette.dataset.weatherGlyph;
      silhouette.textContent = "—";
    }
    const next = responsive ? liveScene(condition, effect, look)
      : CONDITIONS[effect]?.includes(condition) ? effect : undefined;
    if (next === active) return;
    active = next;
    if (active) host.dataset.weatherEffect = active;
    else delete host.dataset.weatherEffect;
    if (responsive) {
      paintMotion(atmosphere, active);
      return;
    }
    const count = active === "sunHalo" ? 1 : active === "snow" ? (layout ? 42 : 12)
      : active === "rain" ? (layout ? 38 : 10) : 0;
    const particles = Array.from({length: count}, (_, i) => {
      const dot = el("i");
      dot.style.setProperty("--weather-x", String((11 + i * 37) % 101) + "%");
      dot.style.setProperty("--weather-offset", String(-((i * 19) % 47) * .17) + "s");
      dot.style.setProperty("--weather-size", (1.7 + ((i * 5) % 13) / 3.6) + "px");
      dot.style.setProperty("--weather-speed", (active === "snow" ? 4.9 + i % 7 * .44 : 1.45 + i % 7 * .13) + "s");
      dot.style.setProperty("--weather-light", String(.42 + (i % 5) * .12));
      return dot;
    });
    atmosphere.replaceChildren(...particles);
  }
  return {
    update,
    motionChanged: playback,
    dispose() {
      observer?.disconnect();
      preference?.removeEventListener("change", playback);
      document.removeEventListener("visibilitychange", playback);
    },
  };
}

export function renderWeatherCard(view, {read, bind, render, icons, locale, allowsMotion, motion, layered, adjusting, register}) {
  const configuration = view.weather;
  const nodes = new Map(view.root.children.map((node) => [node.id, node]));
  const role = (name) => nodes.get(configuration[name]);
  const card = el("article", "weather-card");
  card.dataset.weatherLook = configuration.look;
  if (configuration.compactLedger) card.dataset.editionLedger = "";
  const layout = configuration.layout;
  if (layout) card.dataset.weatherLayout = layout;
  const title = el("h2", "weather-title", view.title);
  const description = el("p", "weather-condition");
  const temperature = el("span", "weather-temperature");
  const humidity = el("span", "weather-humidity");
  const humidityLabel = el("span", "weather-humidity-label", translated(locale, "Humidity"));
  const humidityValue = el("span", "weather-humidity-value");
  const art = el("div", "weather-art");
  humidity.append(bundledTileIcon("water", icons.water), humidityLabel, humidityValue);
  const forecast = el("div", "weather-forecast");
  const wind = el("span", "weather-wind");
  const windName=locale==="zh-Hant" ? "風速" : "Wind";
  const windValue=el("span","weather-wind-value");
  if (configuration.details) {
    temperature.style.display = "flex";
    temperature.style.alignItems = "baseline";
    humidityValue.style.display = "inline-flex";
    humidityValue.style.alignItems = "baseline";
    wind.style.display = "block";
    wind.style.fontSize = ".84rem";
    wind.style.marginBlockEnd = ".8rem";
    forecast.append(wind);
    // Wind is HA metadata of the condition binding, not a second sensor.
    if (custom(role("conditionId"))) {
      wind.append(el("span","weather-label",windName),windValue);
    }
  }
  const forecasts = ordered([role("forecastId"),role("hourlyId")].filter(Boolean),view.root.cardOrder);
  function addIcon(node, parent) {
    const def=icons[node.readingIcon] ?? mediaSymbols[node.readingIcon];
    if (!node.hideIcon && node.readingIcon && def) {
      const glyph=bundledTileIcon(node.readingIcon,def);
      glyph.classList.add("bundled-node-icon");
      parent.prepend(glyph);
    }
  }
  for (const [i,node] of forecasts.entries()) {
    const panel=render(node,layout);
    if (layout) {
      const heading=panel.querySelector("h3");
      if (heading) addIcon(node,heading);
      register?.(node,panel);
    }
    if (i) panel.style.marginBlockStart = "1rem";
    forecast.append(panel);
  }
  if (layout) {
    arrangeWeather(card, layout, {title, description, temperature, humidity, art, forecast}, locale, layered);
  } else {
    const top = el("header", "weather-top");
    const info = el("div", "weather-info");
    info.append(title, description, temperature, humidity);
    top.append(info, art);
    card.append(top, forecast);
  }
  if (view.hideTitle) {
    const wrapper = title.parentElement;
    title.remove();
    if (wrapper && wrapper !== card && !wrapper.childElementCount) wrapper.remove();
  }
  // Weather layouts own their slots. Keep each live output and its label
  // together, even when moving a ledger's dt/dd or two forecast sections.
  function custom(node) {
    return node.labelMode || node.readingLabel || node.readingIcon || node.cardPadding || node.surfaceTone ||
      node.accentTone || node.readingOffset || node.readingScale || node.id===adjusting || node.hideIcon;
  }
  const weatherLabels={
    humidityId:[translated(locale,"Humidity"),"water"],
    temperatureId:[translated(locale,"Current temperature"),"thermometer"],
    conditionId:[windName,"wind"],
  };
  function wire(name, output, group) {
    const node=role(name);
    let box=group ?? output;
    const ledger=layout==="ledger" ? box.closest("dd") : null;
    if (custom(node)) {
      if (box===output) {
        box=el("div","weather-reading");
        output.replaceWith(box);
        box.append(output);
      }
      box.dataset.readingBlock="";
      const label=ledger?.previousElementSibling ?? box.querySelector(".weather-label,.weather-humidity-label");
      if (node.labelMode) {
        const [caption,symbol]=weatherLabels[name];
        const heading=label ?? el("span","weather-label");
        if (!label) box.prepend(heading);
        box.querySelector("svg")?.remove();
        formatReadingLabel(heading,node.labelMode,node.readingLabel ?? caption);
        if (node.labelMode!=="text") {
          const icon=node.readingIcon ?? symbol;
          const glyph=bundledTileIcon(icon,icons[icon] ?? mediaSymbols[icon]);
          glyph.classList.add("bundled-node-icon");
          heading.prepend(glyph);
        }
      } else if (node.readingLabel) {
        if (label) label.textContent=node.readingLabel;
        else box.prepend(el("span","weather-label",node.readingLabel));
      }
      if (!node.labelMode) {
        if (node.readingIcon || node.hideIcon) box.querySelector("svg")?.remove();
        addIcon(node,box);
      }
    }
    register?.(node,box);
    return ledger ?? box;
  }
  if (configuration.details) wire("conditionId",windValue,wind);
  else wire("conditionId",description);
  const tempBox=wire("temperatureId",temperature,temperature.closest(".weather-metric-temperature"));
  const wetBox=wire("humidityId",humidityValue,humidity);
  const wetSlot=wetBox.closest(".weather-sticker-humidity") ?? wetBox;
  const rail=tempBox.parentElement;
  if (view.root.cardOrder?.[0]?.[0]===configuration.humidityId && rail===wetSlot.parentElement) {
    if (layout==="ledger") tempBox.previousElementSibling.before(wetBox.previousElementSibling,wetBox);
    else {
      const marker=document.createComment("slot");
      tempBox.replaceWith(marker);
      wetSlot.replaceWith(tempBox);
      marker.replaceWith(wetSlot);
    }
  }
  if (view.root.cardGap) {
    register?.(view.root,rail);
    register?.(view.root,forecast);
  }
  // Allow full-bleed scene headers to stretch into the complete track.
  const scene = card.querySelector(".weather-full-scene");
  if (configuration.details && scene) {
    scene.style.justifyContent = "stretch";
    scene.style.marginBottom = "0";
    scene.style.borderBottom = "0";
  }
  const painter = mountArt(art, configuration, icons, allowsMotion);

  function follow(node, update) {
    if (node.bindingId) bind(node.bindingId, () => update(read(node.bindingId)));
    update(node.bindingId ? read(node.bindingId) : undefined);
  }
  const format = new Intl.NumberFormat(locale, {maximumFractionDigits: 1});
  follow(role("conditionId"), (reading) => {
    if (configuration.details) {
      const speed = reading?.status === "ready" && Number.isFinite(reading.windSpeed)
        ? format.format(reading.windSpeed) + " " + reading.windUnit : "—";
      if (role("conditionId").labelMode) windValue.setAttribute("aria-label",(role("conditionId").readingLabel ?? windName)+" "+speed);
      if (windValue.parentElement) windValue.textContent=speed;
      else wind.textContent=windName+" "+speed;
      if (role("conditionId").hideReading) wind.style.display=speed==="—" ? "block" : "none";
    }
    description.textContent = reading?.status === "ready"
      ? stateText(locale, "condition", reading.value)
      : configuration.details ? "—" : translated(locale, "Weather unavailable");
    painter.update(reading);
  });
  function numeric(node, output, label) {
    label=node.readingLabel ?? label;
    const transition = motion?.watch(node.stateEffect, output, output);
    follow(node, (reading) => {
      transition?.(reading?.status === "ready" ? reading.value : null);
      if (reading?.status !== "ready" || !Number.isFinite(reading.value)) {
        output.textContent = configuration.details ? "—" : translated(locale, "Unavailable");
        output.setAttribute("aria-label", label + " · " + output.textContent);
        output.toggleAttribute("data-missing", true);
        return;
      }
      const value = format.format(reading.value);
      const unit = reading.unit === "%" ? "%" : reading.unit ? " " + reading.unit : "";
      output.removeAttribute("data-missing");
      renderReading(output, value + unit, value, unit);
      output.setAttribute("aria-label", label + " · " + value + unit);
    });
  }
  numeric(role("temperatureId"), temperature, translated(locale, "Current temperature"));
  numeric(role("humidityId"), humidityValue, translated(locale, "Humidity"));
  return {card, painter};
}
