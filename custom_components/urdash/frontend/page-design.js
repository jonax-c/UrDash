import { ordered } from "./tuning.js";
/** Draw a validated numeric display list. Only local geometry and paint enter the DOM. */
const faces = {
  sans: '"Helvetica Neue", "PingFang TC", system-ui, sans-serif',
  serif: '"Baskerville", "Songti TC", "Noto Serif TC", serif',
  round: 'ui-rounded, "Hiragino Maru Gothic ProN", "PingFang TC", sans-serif',
  condensed: '"Avenir Next Condensed", "Arial Narrow", "PingFang TC", sans-serif',
  mono: 'ui-monospace, "SFMono-Regular", Consolas, monospace',
  manuscript: '"Kaiti TC", "BiauKai", "DFKai-SB", "STKaiti", "KaiTi", "Bradley Hand", cursive',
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

export function drawing(marks, role, colors) {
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

// Allocate relative tracks only after reserving the intrinsic width of each
// panel. A narrow container wraps in source order. Never stretch row heights.
export function trackPlan(panels, width, gap) {
  const tracks = [];
  let row = [], used = 0;
  for (const panel of panels) {
    const floor = Math.min(width, panel.minimum);
    if (row.length && used + floor > width) {
      tracks.push(row);
      row = [];
      used = 0;
    }
    row.push({floor, weight:panel.span});
    used += floor + gap;
  }
  if (row.length) tracks.push(row);
  return tracks.flatMap((items, line) => {
    let free = width - gap * (items.length - 1);
    let weight = items.reduce((sum,t)=>sum+t.weight,0);
    for (const item of [...items].sort((a,b)=>b.floor/b.weight-a.floor/a.weight)) {
      item.width = Math.max(item.floor, Math.floor(free * item.weight / weight));
      free -= item.width;
      weight -= item.weight;
    }
    let left = 0;
    return items.map(item=>{
      const result = {line,left,width:item.width};
      left += item.width + gap;
      return result;
    });
  });
}

// Recheck the actual line boxes after layout. A fallback changes only the
// offending band, preserves DOM/focus order, and retries tracks at a new width.
export function checkBand(band) {
  const bounds = band.getBoundingClientRect();
  if (!bounds.width) return;
  const boxes = [];
  let violation = false;
  for (const panel of band.children) {
    const rect = panel.getBoundingClientRect();
    if (!rect.width) continue;
    if (rect.left < bounds.left-1 || rect.right > bounds.right+1 ||
        boxes.some(p=>p.right>rect.left+1 && rect.right>p.left+1 && p.bottom>rect.top+1 && rect.bottom>p.top+1)) {
      violation = true;
    }
    boxes.push(rect);
    const cells = panel.querySelector(".edition-cells");
    if (cells && cells.scrollWidth > cells.clientWidth+2) {
      panel.dataset.reflow = "";
      violation = true;
    }
  }
  if (violation) band.dataset.reflow = "";
}

export function sizePage(sheet, width) {
  if (!sheet || width <= 0) return;
  for (const band of sheet.querySelectorAll(".edition-band")) {
    const panels = [...band.children];
    const available = band.clientWidth || Math.max(1,Math.floor(width-48));
    if (band.dataset.measuredWidth !== String(available)) {
      band.dataset.measuredWidth = available;
      delete band.dataset.reflow;
      delete band.dataset.balance;
      for (const p of panels) {
        delete p.dataset.tight;
        delete p.dataset.distribute;
      }
      for (const panel of panels) delete panel.dataset.reflow;
    }
    const tracks = trackPlan(panels.map(p => ({
      minimum:Number(p.dataset.minimum),span:Number(p.dataset.span),
    })), available, Number(sheet.dataset.gap));
    for (const [i,panel] of panels.entries()) {
      const track = tracks[i];
      panel.dataset.line = track.line;
      panel.style.setProperty("--ed-fit",track.width+"px");
    }
  }
  for (const band of sheet.querySelectorAll(".edition-band")) checkBand(band);
  measurePage(sheet);
}

// Union of occupied pixels projected on an axis, without double-counting
// adjacent columns. The browser supplies actual line boxes after fonts/layout.
function extent(intervals) {
  let edge = -Infinity, total = 0;
  for (const [start,end] of intervals.sort((a,b)=>a[0]-b[0])) {
    total += Math.max(0,end-Math.max(start,edge));
    edge = Math.max(edge,end);
  }
  return total;
}

function contentRect(node) {
  // A label may be a full-width block containing two glyphs. Measure the
  // actual text rather than crediting the entire line to the label.
  if (node.matches("strong,h3,h4,.reading-value,time,summary,[role=status]") && node.textContent) {
    const range = node.ownerDocument.createRange();
    if (range.getBoundingClientRect) {
      range.selectNodeContents(node);
      const ink = range.getBoundingClientRect();
      if (ink.width && ink.height) return ink;
    }
  }
  return node.getBoundingClientRect();
}

export function measurePage(sheet) {
  const equal = sheet.closest("[data-equal-height]");
  for (const band of sheet.querySelectorAll(".edition-band")) {
    const area = band.getBoundingClientRect();
    if (!area.width || !area.height) continue;
    let filled = 0;
    for (const panel of band.children) {
      const box = panel.getBoundingClientRect();
      if (!box.width || !box.height) continue;
      filled += box.width*box.height;
      const marks = [...panel.querySelectorAll(
        "strong,h3,h4,.reading-value,time,.composition-icon,.composition-switch,button,select,input[type=range],progress,.chart-svg,summary,.series-day,[role=status]"
      )].map(contentRect).filter(b=>b.width && b.height);
      if (!marks.length) continue;
      const rows = marks.map(m=>[m.top,m.bottom]);
      const occupied = extent(rows)/box.height;
      const across = extent(marks.map(m=>[m.left,m.right]))/box.width;
      panel.dataset.across = String(Math.round(across*100));
      if (!equal && box.width > 308 && across < .63) panel.dataset.distribute = "";
      const tail = box.bottom - Math.max(...marks.map(m=>m.bottom));
      panel.dataset.occupied = String(Math.round(occupied*100));
      panel.dataset.tail = String(Math.round(tail));
      if (!equal && (tail>42 || (occupied<.53 && box.height>132))) panel.dataset.tight = "";
    }
    const ratio = Math.min(1,filled/(area.width*area.height));
    band.dataset.coverage = String(Math.round(ratio*100));
    if (!equal && ratio < .84 && area.height>148 && band.children.length>1) {
      band.dataset.balance = "";
    }
  }
  const title = sheet.querySelector(".composition-title");
  const banner = sheet.querySelector("[data-illustration=banner]");
  if (title && banner && title.clientWidth && title.scrollWidth>title.clientWidth+1) {
    sheet.dataset.titleStack = "";
  }
}

// Retain the selected hue as far as text contrast allows.
function legibleInk(surface, requested, fallback) {
  if (foreground(surface,requested) === requested) return requested;
  for (let i=1;i<10;i++) {
    const ink = "#" + [1,3,5].map(offset => {
      const from = parseInt(requested.slice(offset,offset+2),16);
      const to = parseInt(fallback.slice(offset,offset+2),16);
      return Math.round(from+(to-from)*i/10).toString(16).padStart(2,"0");
    }).join("");
    if (foreground(surface,ink) === ink) return ink;
  }
  return fallback;
}

function panelFrame(panel, page, cards, minimum) {
  const frame = element("div","edition-panel");
  const {shape, align, emphasis, paint} = panel;
  Object.assign(frame.dataset, {shape, align, emphasis, paint, frame:panel.frame});
  const color = page.colors[paint];
  const text = foreground(color, page.colors.ink);
  const interior = element("div","edition-cells");
  const hasComplex = cards.some(card => card.matches(".composition-device-card, .composition-section")
    || card.querySelector('input, select, button, .chart-svg, [data-generated-card="seriesDay"], [data-generated-card="chart"]'));
  if (hasComplex) frame.dataset.interactive = "";
  frame.dataset.span = panel.span;
  frame.dataset.minimum = minimum ?? (hasComplex ? 250 : 166);
  const columns = Math.min(panel.columns, cards.length);
  const roles = page.roles;
  const numeric = page.colors[roles?.readingInk] ?? page.colors.ink;
  const lead = page.colors[roles?.leadInk] ?? numeric;
  if (cards.length === 1) frame.dataset.single = "";
  if (cards.some(c=>c.dataset.generatedCard==="media")) frame.dataset.player = "";
  // A panel can use the accent itself as its background. Resolve chart ink
  // against the local surface; explicit per-sample fills still take precedence.
  const plot = foreground(color, page.colors.primary, 3);
  setTokens(frame, {
    span:panel.span, columns, surface:color, text, plot, trim:page.colors[page.edge],
    metric:legibleInk(color,numeric,text),lead:legibleInk(color,lead,text),
    "on-highlight":foreground(page.colors.highlight, page.colors.ink),
  });
  for (const card of cards) {
    card.classList.add("edition-cell");
    interior.append(card);
  }
  const margin = element("div","edition-margin");
  margin.setAttribute("aria-hidden","true");
  // Only the serial belongs here. Small copies of the emblem compete with
  // control icons, especially on low-contrast paper.
  if (cards.some(c=>c.querySelector("time[data-generated-card=clock]"))) frame.dataset.clock = "";
  for (const player of cards.filter(c=>c.dataset.generatedCard==="media")) {
    for (const icon of player.querySelectorAll(":is(.media-track,.media-state) .composition-icon")) icon.remove();
  }
  frame.append(margin,interior);
  return frame;
}

export function renderPage(view, cards) {
  const {page, art: original, minimums} = view.composition.edition;
  const art = view.headerArt ?? original;
  const sheet = element("div","edition");
  Object.assign(sheet.dataset, {
    titlePosition:page.titlePosition, finish:page.finish, shadow:page.shadow,
    arrangement:page.arrangement, ornament:page.ornamentPlacement,
    heading:page.heading, figures:page.figures, motion:page.motion,
    note:page.roles?.note ?? page.heading,gap:page.gap,
  });
  setTokens(sheet, {
    note:faces[page.roles?.note ?? page.heading], heading:faces[page.heading], digits:faces[page.figures], weight:page.weight,
    tracking:page.tracking / 100 + "em", gap:page.gap + "px", radius:page.radius + "px",
    border:page.border + "px", edge:page.colors[page.edge], ...page.colors,
  });
  const mast = element("header","edition-mast");
  const title = element("h2","composition-title");
  title.textContent = view.title;
  const plate = element("div","edition-plate");
  const banner = drawing(art.banner,"banner",page.colors);
  banner.setAttribute("viewBox","-5 -5 410 130");
  if (view.artScale) {
    banner.dataset.artScale=String(view.artScale);
    banner.style.scale=String(view.artScale/100);
  }
  if (view.titleAnchor) plate.dataset.titleAnchor=view.titleAnchor;
  if (!view.hideTitle) plate.append(title);
  if (!view.hideIllustration) plate.append(banner);
  if (view.hideTitle || view.hideIllustration) {
    // Collapse the unused track, including the spread's dedicated mast column.
    plate.style.gridTemplateColumns = "minmax(0,1fr)";
    plate.style.minHeight = "0";
    plate.style.paddingBlock = "0";
    if (view.hideIllustration) {
      sheet.dataset.arrangement = "panorama";
      title.style.writingMode = "horizontal-tb";
      title.style.maxInlineSize = "100%";
    }
  }
  if (!view.hideIllustration && page.motion !== "still" && !art.banner.some(m=>m.animated) && art.ornament.some(m=>m.animated)) {
    // Retain an authored animation even if it lives only in the seal.
    title.append(drawing(art.ornament,"ornament",page.colors));
  }
  if (plate.childElementCount) mast.append(plate);
  sheet.append(mast);
  let serial = 0;
  for (const [index, row] of page.rows.entries()) {
    const band = element("div","edition-band");
    for (const [ordinal,panel] of row.panels.entries()) {
      const units = ordered(panel.members, view.root?.cardOrder, key => key).map(key => cards.get(key)).filter(Boolean);
      if (!units.length) continue;
      const frame = panelFrame(panel,page,units,minimums?.[index]?.[ordinal]);
      if (page.numbering) {
        const number = element("span","edition-index");
        number.setAttribute("aria-hidden","true");
        number.textContent = String(++serial).padStart(2,"0");
        frame.querySelector(".edition-margin").prepend(number);
      }
      band.append(frame);
    }
    if (!band.childElementCount) continue;
    if (index === 0 && sheet.dataset.arrangement === "surround") mast.append(band);
    else sheet.append(band);
  }
  if (!mast.childElementCount) mast.remove();
  // A frieze leaves room for a companion rail. Keep authored order and
  // let narrow containers fall back to reading consecutive bands.
  const bands = sheet.querySelectorAll(".edition-band");
  if (sheet.dataset.arrangement === "spread" && bands[0]?.firstElementChild?.hasAttribute("data-player")) {
    sheet.dataset.listening = "";
  }
  if (sheet.dataset.arrangement === "frieze" && bands.length === 2
    && bands[0].childElementCount === 2 && bands[1].childElementCount === 1
    && bands[1].firstElementChild.matches("[data-player][data-single]")) {
    sheet.dataset.playerRail = "";
  }
  return sheet;
}
