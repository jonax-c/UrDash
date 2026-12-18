import { arrangeDashboard } from "./dashboard-layouts.js";
import { bundledTileIcon } from "./status-tiles.js";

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
  if (roles.media_position && roles.media_duration) {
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

export function renderComposition(view, render, translate, {read, bind, layered, icons, reference} = {}) {
  const {heroId, featureId, statusIds, layout, openingIds = [], roomIds = [], mediaGroups = [], controlGroups = []} = view.composition;
  const hero = el("header", "composition-hero");
  const title = el("h2", "composition-title");
  title.textContent = view.title;
  hero.append(title);

  const chips = el("div", "composition-statuses");
  const compact = reference?.arrangement === "bands";
  const primary = [], readings = [], controls = [], details = [], contacts = [], rooms = [];
  const nodes = new Map(view.root.children.map(node => [node.id, node]));
  const playerIds = new Set(mediaGroups.flatMap(group => Object.values(group)));
  const players = mediaGroups.map(group => playerCard(group, nodes, render, translate, {read, bind, icons}));
  const devices = new Map(controlGroups.flatMap(group => group.map(id => [id, group])));
  let focus;
  for (const node of view.root.children) {
    if (playerIds.has(node.id)) continue;
    if (devices.has(node.id)) {
      const members = devices.get(node.id);
      if (members[0] === node.id) {
        const device = deviceCard("controls");
        device.append(...members.map(id => memberItem(nodes.get(id), render, "device-control")));
        controls.push(device);
      }
      continue;
    }
    const status = !compact && !(layered && layout === "trends") && statusIds.includes(node.id);
    const item = el("div", "composition-item");
    item.dataset.cardId = node.id;
    item.dataset.part = node.id === heroId ? "hero"
      : node.id === featureId ? "feature"
        : openingIds.includes(node.id) ? "opening"
          : status ? "status"
          : WIDE_CARDS.has(node.type) ? "wide" : "compact";
    item.append(render(node));
    if (node.id === heroId) focus = item;
    else if (node.id === featureId) primary.push(item);
    else if (openingIds.includes(node.id)) contacts.push({node, item});
    else if (compact && roomIds.includes(node.id)) rooms.push(item);
    else if (status) chips.append(item);
    else if (layout && node.type === "details") details.push(item);
    else (CONTROLS.has(node.type) ? controls : readings).push(item);
  }
  if (compact) {
    hero.classList.add("reference-lead");
    const heading = el("div", "reference-lead-copy");
    heading.append(title);
    if (focus) heading.append(focus);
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
  if (layout) {
    const group = (kind, label, items) => items.length ? region(view, kind, translate(label), items) : null;
    const feature = primary[0];
    if (feature) feature.classList.add("dashboard-feature");
    const sideBySide = layered && layout === "trends" && feature;
    const dedicatedMedia = layout === "console" || layout === "mosaic";
    return arrangeDashboard(layout, {
      title, focus: sideBySide ? null : focus, feature,
      metrics: sideBySide ? group("metrics", "Live readings", [focus, ...readings].filter(Boolean)) : null,
      statuses: chips.childElementCount ? chips : null,
      openings: openingRegion(view, contacts, read, bind, translate),
      readings: sideBySide ? null : group("readings", "Live readings", readings),
      controls: group("controls", "Device controls", dedicatedMedia ? controls : [...controls, ...players]),
      media: dedicatedMedia ? group("media", "Media", players) : null,
      details: group("details", "Details", details),
    }, {layered, icons, controlHeavy: !players.length && controls.length > Math.max(2, readings.length * 2)});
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
