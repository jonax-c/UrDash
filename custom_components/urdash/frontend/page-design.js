/** Draw a validated numeric display list. Only local geometry and paint enter the DOM. */
const faces = {
  sans: '"Helvetica Neue", "PingFang TC", system-ui, sans-serif',
  serif: '"Baskerville", "Songti TC", "Noto Serif TC", serif',
  round: 'ui-rounded, "Hiragino Maru Gothic ProN", "PingFang TC", sans-serif',
  condensed: '"Avenir Next Condensed", "Arial Narrow", "PingFang TC", sans-serif',
  mono: 'ui-monospace, "SFMono-Regular", Consolas, monospace',
  manuscript: '"Kaiti TC", "DFKai-SB", KaiTi, cursive',
  pixel: '"Courier New", ui-monospace, monospace',
};

function element(tag, name) {
  const node = document.createElement(tag);
  node.className = name;
  return node;
}

function vector(tag, attributes) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  return node;
}

function geometry({shape, points}) {
  const [x,y,a,b] = points;
  if (shape === "ellipse") return vector("ellipse", {cx:x, cy:y, rx:a, ry:b});
  if (shape === "box") return vector("rect", {x, y, width:a, height:b});
  if (shape === "polygon" || shape === "line")
    return vector(shape === "line" ? "polyline" : "polygon", {points:points.join(" ")});
  let path = "M " + x + " " + y;
  for (let i = 2; i < points.length - 2; i += 2) {
    const midX = (points[i] + points[i + 2]) / 2;
    const midY = (points[i + 1] + points[i + 3]) / 2;
    path += " Q " + points[i] + " " + points[i + 1] + " " + midX + " " + midY;
  }
  path += " L " + points.slice(-2).join(" ");
  return vector("path", {d:path + (shape === "silhouette" ? " Z" : "")});
}

function drawing(marks, role, colors) {
  const wide = role === "banner";
  const art = vector("svg", {
    viewBox:wide ? "0 0 400 120" : "0 0 100 100",
    preserveAspectRatio:wide ? "none" : "xMidYMid meet",
    "aria-hidden":"true", focusable:"false", "data-illustration":role,
    "stroke-linejoin":"round", "stroke-linecap":"round",
  });
  for (const mark of marks) {
    const layer = vector("g", {
      fill:colors[mark.fill] ?? "none", stroke:colors[mark.stroke] ?? "none",
      "stroke-width":mark.width, opacity:mark.opacity / 100,
    });
    if (mark.animated) layer.setAttribute("data-moving", "");
    for (let i = 0; i < mark.copies; i++) {
      const shape = geometry(mark);
      const center = wide ? "200 60" : "50 50";
      if (i) shape.setAttribute("transform", "translate(" + i * mark.dx + " " + i * mark.dy +
        ") rotate(" + i * mark.turn + " " + center + ")");
      layer.append(shape);
    }
    art.append(layer);
  }
  return art;
}

function foreground(color, preferred, minimum = 4.5) {
  function luminance(hex) {
    return [.2126, .7152, .0722].reduce((sum, weight, i) => {
      const channel = parseInt(hex.slice(1 + i*2, 3 + i*2), 16) / 255;
      return sum + weight * (channel <= .04045 ? channel / 12.92 : ((channel + .055) / 1.055) ** 2.4);
    }, 0);
  }
  const a = luminance(color), b = luminance(preferred);
  if ((Math.max(a,b) + .05) / (Math.min(a,b) + .05) >= minimum) return preferred;
  return a > .179 ? "#000000" : "#ffffff";
}

function setTokens(node, tokens) {
  for (const [key,value] of Object.entries(tokens)) node.style.setProperty("--ed-" + key, value);
}

function panelFrame(panel, page, cards, art) {
  const frame = element("div","edition-panel");
  const {shape, align, emphasis, paint} = panel;
  Object.assign(frame.dataset, {shape, align, emphasis, paint, frame:panel.frame});
  const color = page.colors[paint];
  const text = foreground(color, page.colors.ink);
  const interior = element("div","edition-cells");
  const hasComplex = cards.some(card => card.matches(".composition-device-card, .composition-section")
    || card.querySelector('input, select, button, .chart-svg, [data-generated-card="seriesDay"], [data-generated-card="chart"]'));
  if (hasComplex) frame.dataset.interactive = "";
  const columns = Math.min(panel.columns, cards.length);
  // A panel can use the accent itself as its background. Resolve chart ink
  // against the local surface; explicit per-sample fills still take precedence.
  const plot = foreground(color, page.colors.primary, 3);
  setTokens(frame, {
    span:panel.span, columns, surface:color, text, plot, trim:page.colors[page.edge],
    "on-highlight":foreground(page.colors.highlight, page.colors.ink),
  });
  for (const card of cards) {
    card.classList.add("edition-cell");
    interior.append(card);
  }
  frame.append(drawing(art.ornament, "ornament", page.colors), interior);
  return frame;
}

export function renderPage(view, cards) {
  const {page, art} = view.composition.edition;
  const sheet = element("div","edition");
  Object.assign(sheet.dataset, {
    titlePosition:page.titlePosition, finish:page.finish, shadow:page.shadow,
    arrangement:page.arrangement, ornament:page.ornamentPlacement,
    heading:page.heading, figures:page.figures, motion:page.motion,
  });
  setTokens(sheet, {
    heading:faces[page.heading], digits:faces[page.figures], weight:page.weight,
    tracking:page.tracking / 100 + "em", gap:page.gap + "px", radius:page.radius + "px",
    border:page.border + "px", edge:page.colors[page.edge], ...page.colors,
  });
  const mast = element("header","edition-mast");
  const title = element("h2","composition-title");
  title.textContent = view.title;
  mast.append(drawing(art.banner,"banner",page.colors),title);
  sheet.append(mast);
  let serial = 0;
  for (const [index, row] of page.rows.entries()) {
    const band = element("div","edition-band");
    for (const panel of row.panels) {
      const units = panel.members.map(key => cards.get(key)).filter(Boolean);
      if (!units.length) continue;
      const frame = panelFrame(panel,page,units,art);
      if (page.numbering) {
        const number = element("span","edition-index");
        number.setAttribute("aria-hidden","true");
        number.textContent = String(++serial).padStart(2,"0");
        frame.prepend(number);
      }
      band.append(frame);
    }
    if (!band.childElementCount) continue;
    if (index === 0 && page.arrangement === "surround") mast.append(band);
    else sheet.append(band);
  }
  return sheet;
}
