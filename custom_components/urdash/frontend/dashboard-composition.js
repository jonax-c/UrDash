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

export function renderComposition(view, render, translate) {
  const {heroId, featureId, statusIds} = view.composition;
  const hero = el("header", "composition-hero");
  const title = el("h2", "composition-title");
  title.textContent = view.title;
  hero.append(title);

  const chips = el("div", "composition-statuses");
  const primary = [], readings = [], controls = [];
  for (const node of view.root.children) {
    const item = el("div", "composition-item");
    item.dataset.cardId = node.id;
    item.dataset.part = node.id === heroId ? "hero"
      : node.id === featureId ? "feature"
        : statusIds.includes(node.id) ? "status"
          : WIDE_CARDS.has(node.type) ? "wide" : "compact";
    item.append(render(node));
    if (node.id === heroId) hero.append(item);
    else if (node.id === featureId) primary.push(item);
    else if (statusIds.includes(node.id)) chips.append(item);
    else (CONTROLS.has(node.type) ? controls : readings).push(item);
  }
  if (chips.childElementCount) hero.append(chips);

  const body = el("div", "dashboard-content composition-body");
  const live = primary.concat(readings);
  if (live.length) body.append(region(view, "readings", translate("Live readings"), live));
  if (controls.length) body.append(region(view, "controls", translate("Device controls"), controls));
  return {hero, body};
}

export function appendControl(card, input) {
  if (input.type !== "checkbox") {
    card.append(input);
    return;
  }
  const space = el("span", "composition-switch");
  const track = el("span", "composition-switch-track");
  track.setAttribute("aria-hidden", "true");
  space.append(input, track);
  card.append(space);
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
