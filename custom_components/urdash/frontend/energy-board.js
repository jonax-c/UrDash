import { bundledTileIcon } from "./status-tiles.js";

const SVG = "http://www.w3.org/2000/svg";
const locale = "nl-NL";
const el = (tag, text) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
};
function svg(tag, attrs) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
  return node;
}

export function energyValue(reading, style, compact = false) {
  if (reading?.status !== "ready" || !Number.isFinite(reading.value)) return "—";
  let { value, unit } = reading;
  if (style.unit && unit !== style.unit) {
    if (!["kW", "W"].includes(unit)) return "—";
    value *= style.unit === "kW" ? 0.001 : 1000;
    unit = style.unit;
  }
  const digits = style.digits ?? 1;
  const text = new Intl.NumberFormat(locale, {
    minimumFractionDigits: compact ? 0 : digits,
    maximumFractionDigits: digits,
    signDisplay: style.signed ? "exceptZero" : "auto",
  }).format(value);
  return [text, unit].filter(Boolean).join(" ");
}

function localDay(date, timeZone) {
  const fields = new Intl.DateTimeFormat("en", {
    year: "numeric", month: "numeric", day: "numeric", timeZone,
  }).formatToParts(date);
  const { year, month, day } = Object.fromEntries(fields.map(({ type, value }) => [type, value]));
  return Date.UTC(+year, +month - 1, +day);
}

export function calendarDays(from, to, timeZone) {
  return (localDay(to, timeZone) - localDay(from, timeZone)) / 86400000;
}

export function overviewList(node, get, timeZone, now) {
  const list = el("ul");
  const lang = node.locale ?? "en";
  const fmtDate = new Intl.DateTimeFormat(lang, { day: "numeric", month: "short", timeZone });
  const fmtTime = new Intl.DateTimeFormat(lang, { timeStyle: "short", hourCycle: "h23", timeZone });
  list.className = "board-list board-" + node.display;
  list.setAttribute("aria-label", node.label);
  const update = () => {
    const entries = node.items.map((item) => ({ ...item, state: get(item.bindingId) }));
    const start = (item) => Date.parse(item.state?.startsAt);
    if (node.display === "calendar")
      entries.sort((a, b) => (Number.isFinite(start(a)) ? start(a) : Infinity)
        - (Number.isFinite(start(b)) ? start(b) : Infinity));
    list.replaceChildren();
    for (const item of entries) {
      const row = el("li");
      const date = start(item);
      const ready = item.state?.status === "ready" && Number.isFinite(date);
      if (node.display === "calendar" && !ready) continue;
      if (node.display === "presence") {
        const status = item.state?.status !== "ready" ? "—" : item.state.value ? "Thuis" : "Afwezig";
        row.append(el("span", status), bundledTileIcon("home"));
      } else if (node.display === "countdown") {
        const days = ready ? calendarDays(now(), new Date(date), timeZone) : -1;
        const count = days < 0 ? "—" : days === 0 ? "Vandaag" : `over ${days} ${days === 1 ? "dag" : "dagen"}`;
        const lines = el("span");
        lines.append(el("strong", item.label), el("small", count));
        row.append(bundledTileIcon("solar"), lines);
      } else {
        const title = el("span", item.state.value);
        const stamp = el("time", fmtDate.format(date));
        stamp.dateTime = item.state.startsAt;
        if (!item.state.allDay) title.prepend(el("strong", fmtTime.format(date) + " "));
        row.append(stamp, title);
      }
      list.append(row);
    }
    if (!list.children.length) list.append(el("li", "—"));
  };
  return { list, update };
}

export function energyTopology(node, bind, get) {
  const drawing = svg("svg", {
    viewBox: `0 0 ${node.width} ${node.height}`, class: "flow-svg energy-topology",
    "aria-hidden": "true",
  });
  const captions = el("ul");
  captions.className = "board-a11y";
  const points = new Map(node.vertices.map((vertex) => [vertex.id, vertex]));
  for (const edge of node.connections) {
    const source = points.get(edge.from), target = points.get(edge.to);
    const { x, y } = edge.curve ?? target;
    const curve = svg("path", { d: `M${source.x} ${source.y} Q${x} ${y} ${target.x} ${target.y}`,
      class: "topology-connection", stroke: source.color ?? "#ad82c7" });
    const dot = svg("circle", { r: 3, fill: source.color ?? "#ad82c7", class: "topology-direction" });
    const caption = el("li");
    drawing.append(curve, dot);
    captions.append(caption);
    const refresh = () => {
      const reading = get(edge.bindingId);
      const value = reading?.status === "ready" && Number.isFinite(reading.value) ? reading.value : null;
      const reversed = value !== null && (value < 0) === (edge.positiveDirection === "forward");
      const progress = reversed ? 0.25 : 0.75;
      const rest = 1 - progress;
      dot.setAttribute("cx", rest * rest * source.x + 2 * rest * progress * x + progress * progress * target.x);
      dot.setAttribute("cy", rest * rest * source.y + 2 * rest * progress * y + progress * progress * target.y);
      dot.style.display = value ? "" : "none";
      curve.dataset.state = value === null ? "unknown" : value === 0 ? "idle" : "flowing";
      const [from, to] = reversed ? [target, source] : [source, target];
      caption.textContent = `${from.label} → ${to.label} · ${energyValue(reading, {}, true)}`;
    };
    if (edge.bindingId) bind(edge.bindingId, refresh);
    refresh();
  }
  for (const vertex of node.vertices) {
    const group = svg("g", { class: "topology-node", "data-vertex": vertex.id });
    group.append(svg("circle", { cx: vertex.x, cy: vertex.y, r: 29, stroke: vertex.color ?? "#ad82c7" }));
    if (vertex.icon) {
      const icon = bundledTileIcon(vertex.icon);
      for (const [name, value] of Object.entries({ x: vertex.x - 9, y: vertex.y - 14, width: 18, height: 18 }))
        icon.setAttribute(name, value);
      group.append(icon);
    }
    const readings = vertex.readings?.length ? vertex.readings : [{ label: vertex.label }];
    readings.forEach((style, index) => {
      const line = svg("text", { x: vertex.x, y: vertex.y + 14 + index * 10,
        "text-anchor": "middle", class: "topology-reading" });
      const caption = el("li");
      const refresh = () => {
        line.textContent = energyValue(get(style.bindingId), style, true);
        caption.textContent = `${style.label} · ${line.textContent}`;
      };
      if (style.bindingId) bind(style.bindingId, refresh);
      refresh();
      group.append(line);
      captions.append(caption);
    });
    drawing.append(group);
  }
  return [drawing, captions];
}
