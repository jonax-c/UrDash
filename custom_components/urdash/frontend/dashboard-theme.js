import { background } from "./layout.js";

const TOKENS = {
  canvas: "--prompt-canvas",
  text: "--prompt-text",
  muted: "--prompt-muted",
  card: "--prompt-card",
  secondary: "--prompt-secondary",
  cardText: "--prompt-card-text",
  glassAlpha: "--prompt-glass-alpha",
  glassBlur: "--prompt-glass-blur",
  glassColor: "--prompt-glass-color",
  onAccent: "--prompt-on-accent",
  control: "--prompt-control",
  onControl: "--prompt-on-control",
  glowOne: "--reference-glow-one",
  glowTwo: "--reference-glow-two",
  iconCool: "--reference-icon-cool-color",
  iconWarm: "--reference-icon-warm-color",
  controls: "--reference-controls",
  status: "--reference-status",
  rooms: "--reference-rooms",
};

export function foreground(hex) {
  const channels = [1, 3, 5].map((offset) => parseInt(hex.slice(offset, offset + 2), 16) / 255);
  const linear = channels.map((x) => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4);
  const luminance = linear[0] * .2126 + linear[1] * .7152 + linear[2] * .0722;
  return luminance > .179 ? "#000000" : "#FFFFFF";
}

export function applyPresentation(host, theme) {
  const style = theme.presentation;
  host.toggleAttribute("data-prompt-theme", Boolean(style));
  host.toggleAttribute("data-layered-surfaces", style?.finish === "layered");
  for (const [name, dataKey] of [
    ["typography", "referenceTypography"], ["icons", "referenceIcons"], ["corners", "referenceCorners"],
    ["arrangement", "referenceArrangement"], ["cardShape", "referenceCardShape"],
    ["iconColoring", "referenceIconColoring"], ["controlTone", "referenceControlTone"],
    ["leadContent", "referenceLeadContent"], ["barAxes", "referenceBarAxes"],
    ["favorites", "referenceFavorites"], ["iconIntensity", "referenceIconIntensity"],
  ]) {
    if (style?.reference?.[name]) host.dataset[dataKey] = style.reference[name];
    else delete host.dataset[dataKey];
  }
  host.toggleAttribute("data-reference-glows", Boolean(style?.reference?.glowColors));
  for (const token of Object.values(TOKENS)) host.style.removeProperty(token);
  if (!style) {
    delete host.dataset.cardStyle;
    return;
  }
  host.dataset.cardStyle = style.cardStyle;
  const alpha = style.opacity ?? .68;
  const values = {
    canvas: background(style.canvas), text: style.textColor, muted: style.mutedColor,
    card: style.cardColor, secondary: style.secondaryColor,
    cardText: style.cardTextColor ?? style.textColor,
    glassAlpha: String(alpha), glassBlur: (style.blur ?? 14) + "px",
    glassColor: background({type: "translucent", color: style.cardColor, alpha}),
    onAccent: foreground(theme.accentColor ?? "#195e64"),
  };
  if (style.defaults === "content-fit") {
    values.control = style.controlColor ?? theme.accentColor ?? "#195e64";
    values.onControl = foreground(values.control);
  }
  if (style.reference?.glowColors) [values.glowOne, values.glowTwo] = style.reference.glowColors;
  if (style.reference?.iconColors) [values.iconCool, values.iconWarm] = style.reference.iconColors;
  for (const [key, value] of Object.entries(values)) host.style.setProperty(TOKENS[key], value);
}

export function sizeReferenceBands(host, style, profile) {
  if (style?.arrangement !== "bands") return;
  for (const [role, field, fallback] of [
    ["controls", "controlColumns", 3], ["status", "statusColumns", 4], ["rooms", "roomColumns", 4],
  ]) {
    const limit = profile === "desktop" ? 6 : profile === "tablet" ? 3 : role === "controls" ? 1 : 2;
    host.style.setProperty(TOKENS[role], Math.min(style[field] ?? fallback, limit));
  }
}

export function styleGeneratedCard(element, node, paint, setIndex) {
  if (!paint || ["grid", "stack", "layer", "text", "tabs", "floorPlan", "icon"].includes(node.type)) return;
  element.dataset.generatedCard = node.type;
  if (paint.cardStyle === "pastel") {
    element.style.setProperty("--prompt-card-tint", paint.cardPalette[setIndex() % paint.cardPalette.length]);
  }
}
