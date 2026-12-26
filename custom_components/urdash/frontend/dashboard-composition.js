import { displayed } from "./tuning.js";
import { renderPage } from "./page-design.js";
import { arrangeDashboard } from "./dashboard-layouts.js";
import { bundledTileIcon } from "./status-tiles.js";
import { stateText, weatherIcons } from "./dashboard-language.js";

const CONTROLS = new Set(["switch", "slider", "select", "button"]);
const WIDE_CARDS = new Set(["chart", "seriesDay", "slider", "select", "tabs", "floorPlan", "stack", "grid", "layer", "image", "flow", "details"]);

function el(tag, className) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  return node;
}

function region(view, kind, title, cards) {
  const section = el("section", "composition-section");
  section.dataset.section = kind;
  const heading = el("h3", "composition-heading");
  heading.id = "urdash-section-" + view.id + "-" + kind;
  heading.textContent = title;
  section.setAttribute("aria-labelledby", heading.id);
  const grid = el("div", "composition-grid");
  grid.append(...cards);
  section.append(heading, grid);
  return section;
}

function openingRegion(view, cards, read, bind, translate) {
  if (!cards.length) return;
  const section = region(view, "openings", translate("Open doors and windows"), cards.map(({item}) => item));
  const status = el("p", "composition-opening-status");
  status.setAttribute("role", "status");
  section.insertBefore(status, section.lastElementChild);
  function update() {
    let available = 0, opened = 0;
    for (const {node, item} of cards) {
      const reading = node.bindingId ? read(node.bindingId) : null;
      const ready = reading?.status === "ready" && typeof reading.value === "boolean";
      if (ready) available++;
      const active = ready && reading.value;
      if (active) opened++;
      item.hidden = !active;
    }
    status.textContent = available < cards.length
      ? translate("Some contact readings are unavailable")
      : opened ? "" : translate("All monitored contacts are closed");
    status.hidden = !status.textContent;
  }
  for (const {node} of cards) {
    if (node.bindingId) bind(node.bindingId, update);
  }
  update();
  return section;
}

function deviceCard(kind) {
  const card = el("div", "composition-item composition-device-card");
  card.dataset.part = "compound";
  card.dataset.generatedCard = kind;
  return card;
}

function memberItem(node, render, name) {
  const item = el("div", name);
  item.dataset.cardId = node.id;
  item.append(render(node));
  return item;
}

function playerProgress(position, duration, read, bind, translate) {
  const line = el("div", "media-progress");
  const meter = el("progress");
  const time = el("span", "media-time");
  meter.setAttribute("aria-label", translate("Playback progress"));
  line.append(meter, time);
  const clock = seconds => {
    const whole = Math.floor(seconds);
    return Math.floor(whole / 60) + ":" + String(whole % 60).padStart(2, "0");
  };
  const update = () => {
    const elapsed = read(position.bindingId);
    const total = read(duration.bindingId);
    const ready = elapsed?.status === "ready" && total?.status === "ready"
      && Number.isFinite(elapsed.value) && elapsed.value >= 0
      && Number.isFinite(total.value) && total.value > 0;
    line.hidden = !ready;
    if (!ready) {
      meter.removeAttribute("value");
      meter.removeAttribute("aria-valuetext");
      time.textContent = "";
      return;
    }
    meter.max = total.value;
    meter.value = Math.min(elapsed.value, total.value);
    time.textContent = clock(meter.value) + " / " + clock(total.value);
    meter.setAttribute("aria-valuetext", time.textContent);
  };
  bind(position.bindingId, update);
  bind(duration.bindingId, update);
  update();
  return line;
}

function playerCard(roles, nodes, render, translate, {read, bind, icons}) {
  const card = deviceCard("media");
  const heading = el("h4", "media-heading");
  if (icons?.music) heading.append(bundledTileIcon("music", icons.music));
  heading.append(translate("Media player"));
  card.append(heading);
  for (const role of ["media_title", "state"]) {
    if (roles[role]) {
      card.append(memberItem(nodes.get(roles[role]), render, role === "media_title" ? "media-track" : "media-state"));
    }
  }
  if (nodes.get(roles.media_position)?.playback) {
    const progress = render(nodes.get(roles.media_position));
    progress.classList.add("media-progress");
    card.append(progress);
  } else if (roles.media_position && roles.media_duration) {
    card.append(playerProgress(nodes.get(roles.media_position), nodes.get(roles.media_duration), read, bind, translate));
  } else {
    const timing = roles.media_position || roles.media_duration;
    if (timing) card.append(memberItem(nodes.get(timing), render, "media-timing"));
  }
  const transport = el("div", "media-transport");
  for (const role of ["previous_track", "play_media", "pause_media", "next_track"]) {
    if (roles[role]) transport.append(memberItem(nodes.get(roles[role]), render, "media-command"));
  }
  if (transport.childElementCount) card.append(transport);
  const volume = roles.set_volume || roles.volume;
  if (volume) card.append(memberItem(nodes.get(volume), render, "media-volume"));
  return card;
}

function appendLiveSummary(heading, weatherIds, statusIds, nodes, {read, bind, icons, locale}) {
  const format = new Intl.NumberFormat(locale);
  const value = node => read(node?.bindingId);
  const text = (node, reading, formatType = node.stateFormat) => typeof reading.value === "number"
    ? (format.format(reading.value) + " " + (reading.unit ?? "")).trim()
    : stateText(locale, formatType, reading.value);
  const weather = el("div", "reference-lead-weather");
  const fields = weatherIds.map(id => nodes.get(id));
  const updateWeather = () => {
    const ready = fields.filter(node => value(node)?.status === "ready");
    weather.replaceChildren();
    weather.hidden = !ready.length;
    const condition = ready.find(node => typeof value(node).value === "string");
    const glyph = weatherIcons[value(condition)?.value];
    if (glyph && icons?.[glyph]) weather.append(bundledTileIcon(glyph, icons[glyph]));
    if (ready.length) {
      const label = el("span");
      label.textContent = ready.map(node => text(node, value(node), node === condition ? "condition" : undefined)).join(" · ");
      weather.append(label);
    }
  };
  if (fields.length) {
    heading.append(weather);
    for (const node of fields) if (node?.bindingId) bind(node.bindingId, updateWeather);
    updateWeather();
  }
  const chips = el("div", "reference-lead-chips");
  for (const id of statusIds) {
    const node = nodes.get(id);
    if (!node?.bindingId) continue;
    const chip = el("span", "reference-lead-chip");
    const glyph = node.bundledIcon;
    if (glyph && icons?.[glyph]) chip.append(bundledTileIcon(glyph, icons[glyph]));
    const label = el("span");
    chip.append(label);
    const update = () => {
      const reading = value(node);
      chip.hidden = reading?.status !== "ready";
      label.textContent = chip.hidden ? "" : node.label + " · " + text(node, reading);
    };
    bind(node.bindingId, update);
    update();
    chips.append(chip);
  }
  if (chips.childElementCount) heading.append(chips);
}

export function renderComposition(view, render, translate, {read, bind, layered, icons, reference, locale, rhythm, packContent, prototype, visual} = {}) {
  const {heroId, featureId, statusIds, layout, openingIds = [], roomIds = [], leadWeatherIds = [], mediaGroups = [], controlGroups = []} = view.composition;
  const hero = el("header", "composition-hero");
  const title = el("h2", "composition-title");
  title.textContent = view.title;
  hero.append(title);

  const chips = el("div", "composition-statuses");
  const compact = reference?.arrangement === "bands";
  const primary = [], readings = [], controls = [], details = [], contacts = [], rooms = [];
  const nodes = new Map(view.root.children.map(node => [node.id, node]));
  const valueBindings = new Set(view.root.children.filter(node => node.type === "value").map(node => node.bindingId));
  const playerIds = new Set(mediaGroups.flatMap(group => Object.values(group)));
  const players = mediaGroups.map(group => playerCard(group, nodes, render, translate, {read, bind, icons}));
  const editionCards = new Map(mediaGroups.map((group, index) => [Object.values(group)[0], players[index]]));
  const devices = new Map(controlGroups.flatMap(group => group.map(id => [id, group])));
  let focus;
  const liveLead = compact && reference.leadContent === "live";
  for (const node of displayed(view.root)) {
    if (playerIds.has(node.id) || (liveLead && leadWeatherIds.includes(node.id))) continue;
    if (rhythm && node.type === "icon" && !node.assetId && !node.variants?.length
      && valueBindings.has(node.bindingId)) continue;
    if (devices.has(node.id)) {
      const members = devices.get(node.id);
      if (members[0] === node.id) {
        const device = deviceCard("controls");
        if (packContent || prototype) device.dataset.tileFootprint = "adjustment";
        device.append(...members.map(id => memberItem(nodes.get(id), render, "device-control")));
        controls.push(device);
        editionCards.set(node.id,device);
      }
      continue;
    }
    const status = !compact && (rhythm || !(layered && layout === "trends"))
      && statusIds.includes(node.id);
    const item = el("div", "composition-item");
    item.dataset.cardId = node.id;
    item.dataset.part = node.id === heroId ? "hero"
      : node.id === featureId ? "feature"
        : openingIds.includes(node.id) ? "opening"
          : status ? "status"
          : WIDE_CARDS.has(node.type) ? "wide" : "compact";
    const card = render(node);
    item.append(card);
    if (packContent || prototype) {
      const type = card.dataset.generatedCard ?? node.type;
      if (["value", "switch", "details", "button"].includes(type) || (type === "meter" && node.shape === "bar")) {
        item.dataset.tileFootprint = "compact";
      } else if (type === "select" || type === "slider") {
        item.dataset.tileFootprint = node.orientation === "vertical" ? "feature" : "adjustment";
      } else if (type === "chart") item.dataset.tileFootprint = "plot";
    }
    if (!openingIds.includes(node.id)) editionCards.set(node.id,item);
    if (node.id === heroId) focus = item;
    else if (node.id === featureId) primary.push(item);
    else if (openingIds.includes(node.id)) contacts.push({node, item});
    else if ((compact || prototype) && roomIds.includes(node.id)) rooms.push(item);
    else if (status) chips.append(item);
    else if ((layout || prototype) && (node.type === "details" || prototype && card.dataset.generatedCard === "details")) details.push(item);
    else (CONTROLS.has(node.type) ? controls : readings).push(item);
  }
  if (view.composition.edition) {
    const openings = openingRegion(view, contacts, read, bind, translate);
    if (openings) editionCards.set(contacts[0].node.id,openings);
    return {page:renderPage(view,editionCards)};
  }
  if (compact) {
    hero.classList.add("reference-lead");
    const heading = el("div", "reference-lead-copy");
    heading.append(title);
    if (focus) heading.append(focus);
    if (liveLead) appendLiveSummary(heading, leadWeatherIds, statusIds, nodes, {read, bind, icons, locale});
    hero.append(heading, ...primary);
    const body = el("div", "dashboard-content reference-bands");
    for (const [kind, label, cards] of [
      ["controls", "Favorites", [...controls, ...players]],
      ["status", "Status", [...readings, ...details]],
      ["rooms", "Rooms", rooms],
    ]) {
      if (cards.length) body.append(region(view, kind, translate(label), cards));
    }
    const openings = openingRegion(view, contacts, read, bind, translate);
    if (openings) body.append(openings);
    return {hero, body};
  }
  if (layout || rhythm || prototype) {
    const group = (kind, label, items) => items.length ? region(view, kind, translate(label), items) : null;
    const feature = primary[0];
    if (feature) feature.classList.add("dashboard-feature");
    const sideBySide = !rhythm && layered && layout === "trends" && feature;
    const dedicatedMedia = prototype || layout === "console" || layout === "mosaic";
    return arrangeDashboard(layout, {
      title, focus: sideBySide ? null : focus, feature,
      metrics: sideBySide ? group("metrics", "Live readings", [focus, ...readings].filter(Boolean)) : null,
      statuses: chips.childElementCount ? chips : null,
      openings: openingRegion(view, contacts, read, bind, translate),
      readings: sideBySide ? null : group("readings", "Live readings", readings),
      controls: group("controls", "Device controls", dedicatedMedia ? controls : [...controls, ...players]),
      media: dedicatedMedia ? group("media", "Media", players) : null,
      details: group("details", "Details", details),
      rooms: group("rooms", "Rooms", rooms),
    }, {
      layered, icons, rhythm, packContent, prototype, visual,
      makeField: (kind, label, cards) => region(view, kind, translate(label), cards),
      controlHeavy: !players.length && controls.length > Math.max(2, readings.length * 2)});
  }
  if (focus) hero.append(focus);
  if (chips.childElementCount) hero.append(chips);

  const body = el("div", "dashboard-content composition-body");
  const live = primary.concat(readings);
  if (live.length) body.append(region(view, "readings", translate("Live readings"), live));
  if (controls.length || players.length) body.append(region(view, "controls", translate("Device controls"), [...controls, ...players]));
  return {hero, body};
}

export function appendControl(card, input, heading, value) {
  if (input.type !== "checkbox") {
    card.append(input);
    return;
  }
  const info = el("span", "composition-switch-info");
  const copy = el("span", "composition-switch-copy");
  copy.append(heading, value);
  info.append(copy);
  const space = el("span", "composition-switch");
  const track = el("span", "composition-switch-track");
  track.setAttribute("aria-hidden", "true");
  space.append(input, track);
  card.append(info, space);
}

export function updateRange(input) {
  const min = Number(input.min), max = Number(input.max), value = Number(input.value);
  const ratio = max > min && Number.isFinite(value) ? (value - min) / (max - min) : 0;
  input.style.setProperty("--composition-range", Math.max(0, Math.min(1, ratio)) * 100 + "%");
}

export function renderReading(output, text, number, unit) {
  if (unit && text.startsWith(number + unit)) {
    const small = el("small", "composition-unit");
    small.textContent = unit;
    const suffix = text.slice((number + unit).length);
    output.replaceChildren(document.createTextNode(number), small, document.createTextNode(suffix));
  } else output.textContent = text;
}
