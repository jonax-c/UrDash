import { bundledTileIcon, formatTileValue } from "./status-tiles.js";

const element = (tag, className, text) => {
  const node = document.createElement(tag);
  node.className = className;
  if (text) node.textContent = text;
  return node;
};

export function darkCard(card, node, locale, timeZone, read, bind, dispose) {
  card.className = "dark-overview-card";
  card.dataset.darkDisplay = node.display ?? "card";
  card.dataset.darkTone = node.tone ?? "neutral";
  if (node.icon) {
    const icon = element("span", "dark-card-icon");
    icon.append(bundledTileIcon(node.icon));
    card.append(icon);
  }
  const body = element("span", "dark-card-body");
  const heading = element(node.display === "greeting" ? "h2" : "span", "dark-card-title", node.label);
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
      const hours = Number(format.format(new Date()));
      const greeting = hours < 12 ? "Good morning" : hours < 18 ? "Good afternoon" : "Good evening";
      heading.textContent = node.label === "Home" ? greeting : greeting + ", " + node.label;
    };
    update();
    const timer = setInterval(update, 60000);
    dispose(() => clearInterval(timer));
  }
  for (const row of node.rows) {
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
