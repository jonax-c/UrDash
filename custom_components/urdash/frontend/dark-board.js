import { bundledTileIcon, formatTileValue } from "./status-tiles.js";
import { greetingText, greetingWithName } from "./phase-two.js";

const element = (tag, className, text) => {
  const node = document.createElement(tag);
  node.className = className;
  if (text) node.textContent = text;
  return node;
};

function namedIcon(icon, label, tone) {
  const mark = element("span", "dark-mark");
  mark.setAttribute("role", "img");
  mark.setAttribute("aria-label", label);
  if (tone) mark.dataset.darkTone = tone;
  mark.append(bundledTileIcon(icon));
  return mark;
}

export function darkOverviewToolbar(nav) {
  const toolbar = element("div", "dark-topbar");
  const marks = element("div", "dark-top-marks");
  marks.append(
    namedIcon("add", "Add"),
    namedIcon("search", "Search"),
    namedIcon("messages", "Messages"),
    namedIcon("edit", "Edit"),
  );
  toolbar.append(nav, marks);
  return toolbar;
}

export function decorateDarkGroup(container) {
  const heading = container.firstElementChild;
  if (heading?.localName !== "h3") return;
  const appearance = container.children[1]?.dataset.appearance;
  const status = appearance === "darkStatus";
  if (!status && appearance !== "darkRooms") return;
  const row = element("div", "dark-group-heading");
  const marks = element("div", "dark-group-marks");
  const prefix = bundledTileIcon(status ? "statusGrid" : "roomGrid");
  prefix.classList.add("dark-heading-icon");
  heading.prepend(prefix);
  marks.append(...(status
    ? [namedIcon("fanBlades", "Fan"), namedIcon("gate", "Gate", "amber")]
    : [
        namedIcon("sofa", "Living Room", "amber"),
        namedIcon("faucet", "Kitchen"),
        namedIcon("bed", "Bedroom"),
        namedIcon("coatRack", "Hallway", "amber"),
      ]));
  heading.replaceWith(row);
  row.append(heading, marks);
}

export function darkCard(card, node, locale, timeZone, read, bind, dispose, readViewer, watchViewer) {
  card.className = "dark-overview-card";
  card.dataset.darkDisplay = node.display ?? "card";
  card.dataset.darkTone = node.tone ?? "neutral";
  const utility = node.utilityCard;
  if (utility) card.dataset.utilityCard = utility.style;
  if (node.icon) {
    const icon = element("span", "dark-card-icon");
    icon.append(bundledTileIcon(node.icon));
    card.append(icon);
  }
  const body = element("span", "dark-card-body");
  const heading = element(node.display === "greeting" ? "h2" : "span", "dark-card-title", node.label);
  if (utility?.eyebrow) body.append(element("span", "utilities-eyebrow", utility.eyebrow));
  body.append(heading);
  if (node.headingId) {
    const update = () => {
      const data = read(node.headingId);
      heading.textContent = data?.status === "ready" ? data.value : node.label;
    };
    bind(node.headingId, update);
    update();
  }
  if (node.display === "greeting") {
    const format = new Intl.DateTimeFormat("en", { hour: "numeric", hourCycle: "h23", timeZone });
    const update = () => {
      const now = new Date(), hours = Number(format.format(now));
      const greeting = hours < 12 ? "Good morning" : hours < 18 ? "Good afternoon" : "Good evening";
      heading.textContent = node.viewerName
        ? greetingWithName(greetingText(now, locale, timeZone), readViewer(), locale)
        : node.label === "Home" ? greeting : greeting + ", " + node.label;
    };
    update();
    watchViewer?.(update);
    const timer = setInterval(update, 60000);
    dispose(() => clearInterval(timer));
  }
  const rows = utility?.style === "equipment" && card.getAttribute("role") === "switch"
    ? node.rows.slice(0, -1) : node.rows;
  for (const row of rows) {
    const line = element("span", "dark-card-line");
    for (const part of row) {
      if ("text" in part) {
        line.append(part.text);
        continue;
      }
      const output = element("span", "dark-card-reading");
      const update = () => {
        const data = read(part.bindingId);
        if (data?.status !== "ready") {
          output.textContent = "—";
          if (utility?.style === "battery") {
            delete output.dataset.batteryStatus;
          }
          return;
        }
        if (utility?.style === "battery" && typeof data.value === "number" && data.unit === "%") {
          const low = data.value < 20;
          output.textContent = low ? "NIEDRIG" : "NORMAL";
          output.dataset.batteryStatus = low ? "low" : "normal";
          output.append(element("span", "dark-card-visually-hidden", " · " + data.value + " %"));
          return;
        }
        if (utility && typeof data.value === "number") {
          const number = formatTileValue(data, part.locale || "en-US", { digits: part.digits, unit: "" });
          const unit = part.unit ?? data.unit;
          output.textContent = (part.prefix ?? "") + number;
          if (unit)
            output.append(element("small", "utilities-unit", (part.compact ? "" : " ") + unit));
          if (part.suffix) output.append(part.suffix);
          return;
        }
        const value = typeof data.value === "number"
          ? formatTileValue(data, locale, { digits: part.digits, compactUnit: part.compact, unit: part.unit })
          : typeof data.value === "boolean"
            ? data.value ? (part.on ?? "On") : (part.off ?? "Off")
            : data.value;
        output.textContent = (part.prefix ?? "") + value + (part.suffix ?? "");
      };
      bind(part.bindingId, update);
      update();
      line.append(output);
    }
    body.append(line);
  }
  card.append(body);
  return card;
}
