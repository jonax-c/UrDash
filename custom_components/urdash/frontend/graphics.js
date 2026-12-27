import { translated, weatherIcons } from "./dashboard-language.js";
import { bundledTileIcon } from "./status-tiles.js";

const SVG = "http://www.w3.org/2000/svg";
let gradientSequence = 0;
const BUNDLED_WEATHER = {
  sunny: ["☀", "Sunny"],
  "clear-night": ["☾", "Clear night"],
  cloudy: ["☁", "Cloudy"],
  partlycloudy: ["⛅", "Partly cloudy"],
  rainy: ["☂", "Rainy"],
  pouring: ["☔", "Pouring"],
  snowy: ["❄", "Snowy"],
  "snowy-rainy": ["❄", "Snow and rain"],
  hail: ["☄", "Hail"],
  fog: ["≋", "Fog"],
  windy: ["≈", "Windy"],
  "windy-variant": ["≈", "Windy"],
  lightning: ["ϟ", "Lightning"],
  "lightning-rainy": ["ϟ", "Thunderstorms"],
  exceptional: ["!", "Exceptional"],
};

function svg(tag, attributes = {}) {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attributes))
    node.setAttribute(key, String(value));
  return node;
}

function color(value) {
  return value === "accentColor" ? "var(--accent)" : value;
}

function paint(definitions, value) {
  if (typeof value !== "object") return color(value ?? "none");
  const id = "urdash-gradient-" + ++gradientSequence;
  const { type, stops, ...geometry } = value;
  const gradient = svg(
    type === "linear" ? "linearGradient" : "radialGradient",
    {
      ...geometry,
      id,
      gradientUnits: "userSpaceOnUse",
    },
  );
  for (const stop of stops)
    gradient.append(
      svg("stop", {
        offset: stop.at,
        "stop-color": color(stop.color),
        "stop-opacity": stop.opacity ?? 1,
      }),
    );
  definitions.append(gradient);
  return `url(#${id})`;
}

export function resolveWeather(node, value, locale) {
  const condition = value?.status === "ready" ? value.value : null;
  const bundled = Object.hasOwn(BUNDLED_WEATHER, condition)
    ? BUNDLED_WEATHER[condition]
    : null;
  if (!bundled) return { glyph: "—", label: translated(locale, "Weather unavailable") };
  const phase =
    condition === "sunny"
      ? "day"
      : condition === "clear-night"
        ? "night"
        : value.phase;
  const variants = node.variants || [];
  const chosen =
    variants.find(
      (v) => v.condition === condition && phase && v.phase === phase,
    ) || variants.find((v) => v.condition === condition && !v.phase);
  return { assetId: chosen?.assetId, glyph: bundled[0], label: translated(locale, bundled[1]) };
}

function playTrack(layer, track, fallback) {
  const common = {
    dur: track.durationMs + "ms",
    begin: "indefinite",
    calcMode: "linear",
    fill: "freeze",
    repeatCount: track.repeat === "loop" ? "indefinite" : 1,
  };
  if (track.property === "opacity") {
    const animation = svg("animate", {
      ...common,
      attributeName: "opacity",
      from: track.from,
      to: track.to,
    });
    layer.append(animation);
    animation.beginElement?.();
    return;
  }
  let target = layer;
  let { from, to } = track;
  let center = fallback;
  if (layer.getBBox) {
    const bounds = layer.getBBox();
    center = [bounds.x + bounds.width / 2, bounds.y + bounds.height / 2];
  }
  if (track.property === "rotate") {
    from = [from, ...center].join(" ");
    to = [to, ...center].join(" ");
  } else if (track.property === "scale") {
    const outer = svg("g", { transform: `translate(${center.join(" ")})` });
    const inner = svg("g", {
      transform: `translate(${center.map((number) => -number).join(" ")})`,
    });
    target = svg("g");
    inner.append(
      ...Array.from(layer.children).filter(
        (child) => child.localName !== "animate",
      ),
    );
    target.append(inner);
    outer.append(target);
    layer.append(outer);
  } else {
    from = from.join(" ");
    to = to.join(" ");
  }
  const animation = svg("animateTransform", {
    ...common,
    attributeName: "transform",
    type: track.property,
    from,
    to,
  });
  target.append(animation);
  animation.beginElement?.();
}

export function drawVector(asset) {
  const drawing = svg("svg", {
    viewBox: `0 0 ${asset.width} ${asset.height}`,
    "aria-hidden": true,
  });
  const definitions = svg("defs");
  const layers = new Map();
  drawing.append(definitions);
  for (const source of asset.layers) {
    const layer = svg("g", { opacity: source.opacity ?? 1 });
    layers.set(source.id, layer);
    for (const {
      kind,
      commands,
      fill,
      stroke,
      strokeWidth,
      opacity,
      ...geometry
    } of source.shapes) {
      if (commands)
        geometry.d = commands
          .map(({ op, points }) => [op, ...points].join(" "))
          .join(" ");
      layer.append(
        svg(kind, {
          ...geometry,
          fill: paint(definitions, fill),
          stroke: paint(definitions, stroke),
          "stroke-width": strokeWidth ?? 1,
          opacity: opacity ?? 1,
        }),
      );
    }
    drawing.append(layer);
  }
  return { drawing, layers };
}

export function mountIcon(host, node, assets, motionEnabled, {locale, icons} = {}) {
  const preference = globalThis.matchMedia?.(
    "(prefers-reduced-motion: reduce)",
  );
  let selected, identity, drawing, frame, start;
  const observesVisibility = typeof IntersectionObserver === "function";
  let visible = !observesVisibility;
  const hidden = () => document.hidden || !visible;
  function visibility() {
    if (!drawing) return;
    if (hidden()) {
      drawing.pauseAnimations?.();
      return;
    }
    drawing.unpauseAnimations?.();
    if (start && frame === undefined) {
      frame = requestAnimationFrame(() => {
        frame = undefined;
        if (hidden()) return;
        const play = start;
        start = undefined;
        play();
      });
    }
  }
  function stopScheduledStart() {
    if (frame !== undefined) cancelAnimationFrame(frame);
    frame = undefined;
    start = undefined;
  }
  function render() {
    if (!selected) return;
    stopScheduledStart();
    drawing = null;
    const { assetId, label, glyph, icon } = selected;
    if (node.decorative) host.setAttribute("aria-hidden", "true");
    else {
      host.setAttribute("role", "img");
      host.setAttribute("aria-label", label);
    }
    const asset = assetId && Object.hasOwn(assets, assetId) ? assets[assetId] : null;
    let vector;
    if (asset?.type === "vector" && Number.isFinite(asset.width) && Number.isFinite(asset.height)
        && asset.width > 0 && asset.height > 0
        && Array.isArray(asset.layers) && asset.layers.some((layer) => layer?.shapes?.length)) {
      try {
        vector = drawVector(asset);
      } catch {
        // A damaged local vector must not prevent the condition from rendering.
      }
    }
    if (!vector) {
      const bundled = icons && icon && Object.hasOwn(icons, icon)
        ? bundledTileIcon(icon, icons[icon]) : null;
      host.dataset.iconSource = bundled?.childElementCount ? "bundled" : "glyph";
      if (bundled?.childElementCount) host.replaceChildren(bundled);
      else host.textContent = glyph;
      return;
    }
    drawing = vector.drawing;
    host.dataset.iconSource = "vector";
    host.replaceChildren(drawing);
    if (motionEnabled() && !preference?.matches && asset.animations?.length) {
      start = () => {
        for (const track of asset.animations) {
          playTrack(vector.layers.get(track.layerId), track, [
            asset.width / 2,
            asset.height / 2,
          ]);
        }
      };
      visibility();
    }
  }
  const intersection = observesVisibility
    ? new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting;
        visibility();
      })
    : null;
  intersection?.observe(host);
  preference?.addEventListener("change", render);
  document.addEventListener("visibilitychange", visibility);
  function setVariant(resolved) {
    const next = JSON.stringify(resolved);
    if (identity === next) return;
    identity = next;
    selected = resolved;
    render();
  }
  function localWeather(data) {
    const resolved = resolveWeather(node, data, locale);
    const condition = data?.status === "ready" ? data.value : null;
    if (Object.hasOwn(weatherIcons, condition)) resolved.icon = weatherIcons[condition];
    return resolved;
  }
  return {
    showVariant(variant) {
      const weather = localWeather({
        status: "ready",
        value: variant.condition,
        phase: variant.phase,
      });
      setVariant({ ...weather, assetId: variant.assetId });
    },
    update(data) {
      setVariant(node.assetId
        ? { assetId: node.assetId, label: node.label, glyph: "—" }
        : localWeather(data));
    },
    motionChanged: render,
    dispose() {
      stopScheduledStart();
      intersection?.disconnect();
      preference?.removeEventListener("change", render);
      document.removeEventListener("visibilitychange", visibility);
      host.replaceChildren();
      drawing = null;
    },
  };
}

export function styleLabel(label, typography) {
  if (!typography) return label;
  label.classList.add("detail-heading");
  if (typography.letterSpacing != null)
    label.style.letterSpacing = `${typography.letterSpacing}em`;
  if (typography.casing)
    label.style.textTransform = typography.casing === "natural" ? "none" : typography.casing;
  return label;
}

function waveSurface(fraction, surface) {
  const level = 100 * (1 - fraction);
  if (fraction <= 0) return "";
  const amplitude = Math.min(surface.amplitude ?? 2, level, 100 - level);
  if (!amplitude) return `M0,${level} H100 V100 H0 Z`;
  const wavelength = surface.wavelength ?? 65;
  const points = Array.from({ length: 51 }, (_, i) => {
    const x = i * 2;
    const y = level + amplitude * Math.sin(2 * Math.PI * x / wavelength);
    return `${x},${y.toFixed(3)}`;
  });
  return `M${points.join(" L")} V100 H0 Z`;
}

export function meter(host, node) {
  const track = document.createElement("div");
  track.className = "meter-track";
  track.dataset.shape = node.shape;
  track.dataset.orientation = node.orientation || "horizontal";
  track.dataset.rounded = String(node.rounded ?? true);
  track.setAttribute("aria-hidden", "true");
  if (node.track) track.style.setProperty("--meter-track", node.track);
  if (node.fill) track.style.setProperty("--meter-fill", node.fill);
  host.append(track);
  if (node.shape === "ring") {
    const art = svg("svg", { viewBox: "0 0 40 40" });
    const base = { cx: 20, cy: 20, r: 16, fill: "none", "stroke-width": 5 };
    const arc = svg("circle", {
      ...base,
      pathLength: 1,
      transform: "rotate(-90 20 20)",
    });
    arc.setAttribute("class", "meter-ring-fill");
    art.append(svg("circle", { ...base, class: "meter-ring-track" }), arc);
    track.append(art);
    return (fraction) => {
      arc.setAttribute("stroke-dasharray", `${fraction},1`);
    };
  }
  if (node.shape === "segments") {
    const style = node.segmentStyle;
    if (style) {
      track.dataset.stepped = "true";
      track.style.gap = `${style.gap ?? 5}px`;
      if (style.active) track.style.setProperty("--meter-fill", style.active);
      if (style.inactive) track.style.setProperty("--meter-track", style.inactive);
    }
    for (let index = 0; index < node.segments; index++) {
      const segment = document.createElement("i");
      if (style) segment.style.setProperty("--segment-size", `${100 * (style.heights?.[index] ?? 1)}%`);
      track.append(segment);
    }
    return (fraction) => {
      const count = style?.thresholds
        ? style.thresholds.filter((threshold) => threshold <= fraction).length
        : Math.floor(fraction * node.segments);
      Array.from(track.children).forEach((segment, index) => {
        segment.dataset.filled = String(index < count);
      });
    };
  }
  if (node.shape === "liquidCircle" && node.liquidSurface?.shape === "wave") {
    const disk = svg("svg", { viewBox: "0 0 100 100", class: "meter-liquid-wave" });
    const liquid = svg("path");
    disk.append(liquid);
    track.append(disk);
    return (fraction) => liquid.setAttribute("d", waveSurface(fraction, node.liquidSurface));
  }
  const fill = document.createElement("i");
  track.append(fill);
  return (fraction) => {
    track.style.setProperty("--fraction", `${fraction * 100}%`);
  };
}

function formatTimestamp(value, locale, timeZone) {
  return new Intl.DateTimeFormat(locale, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    timeZone,
  }).format(new Date(value));
}

const plot = { left: 10, right: 310, top: 11, bottom: 95 };

function gridlines(graph, bounds, options = {}) {
  const { left, right, top, bottom } = bounds;
  for (const [axis, style] of Object.entries(options)) {
    const count = style.ticks ?? 4;
    for (let tick = 0; tick < count; tick++) {
      const fraction = tick / (count - 1);
      const x = left + fraction * (right - left);
      const y = bottom - fraction * (bottom - top);
      const coordinates = axis === "horizontal"
        ? { x1: left, x2: right, y1: y, y2: y }
        : { x1: x, x2: x, y1: top, y2: bottom };
      const width = style.width ?? 1;
      const line = svg("line", {
        ...coordinates, class: "chart-gridline", "data-axis": axis,
        stroke: style.color ?? "currentColor", "stroke-width": width,
      });
      if (style.pattern === "dotted") {
        line.setAttribute("stroke-linecap", "round");
        line.setAttribute("stroke-dasharray", `0 ${width * 4}`);
      } else if (style.pattern === "dashed") {
        line.setAttribute("stroke-dasharray", `${width * 4} ${width * 3}`);
      }
      graph.append(line);
    }
  }
}

function chartGradient(defs, stops, direction, bounds) {
  const { left, right, top, bottom } = bounds;
  const [x1, y1, x2, y2] = {
    time: [left, top, right, top],
    down: [left, top, left, bottom],
    up: [left, bottom, left, top],
  }[direction];
  const id = `chart-paint-${++gradientSequence}`;
  const gradient = svg("linearGradient", { id, x1, y1, x2, y2, gradientUnits: "userSpaceOnUse" });
  for (const stop of stops)
    gradient.append(svg("stop", { offset: stop.offset, "stop-color": stop.color, "stop-opacity": stop.opacity ?? 1 }));
  defs.append(gradient);
  return `url(#${id})`;
}

function boundedSlopes(run) {
  const slopes = run.slice(1).map(([x, y], i) => {
    const [from, previous] = run[i];
    return x === from ? 0 : (y - previous) / (x - from);
  });
  return run.map((_, i) => {
    const before = slopes[i - 1] ?? slopes[i] ?? 0;
    const after = slopes[i] ?? before;
    // Use the gentler adjacent slope and flatten extrema. Both Bézier
    // handles then stay between the measured values of their segment.
    return before * after > 0
      ? Math.sign(before) * Math.min(Math.abs(before), Math.abs(after))
      : 0;
  });
}

function chartPath(run, smooth, blendSlopes) {
  const slopes = blendSlopes && smooth ? boundedSlopes(run) : null;
  let path = `M${run[0].join(",")}`;
  for (let i = 1; i < run.length; i++) {
    const [x, y] = run[i], [from, previous] = run[i - 1];
    const third = (x - from) / 3;
    const firstHandle = previous + third * (slopes?.[i - 1] ?? 0);
    const lastHandle = y - third * (slopes?.[i] ?? 0);
    path += smooth ? ` C${from + third},${firstHandle} ${x - third},${lastHandle} ${x},${y}` : ` L${x},${y}`;
  }
  return path;
}

function chartMarker(graph, point, style, side) {
  if (!style) return;
  graph.append(svg("circle", {
    class: "chart-marker", "data-endpoint": side, cx: point[0], cy: point[1], r: style.radius ?? 3,
    fill: style.fill ?? "var(--accent)", stroke: style.outline ?? "var(--accent)",
    "stroke-width": style.width ?? 1,
  }));
}

export function selectSamples(samples, rule) {
  if (!samples.length) return [];
  if (rule.select === "all") return samples;
  if (rule.select === "index") return samples.filter((sample) => sample.index === rule.index);
  const ordered = [...samples].sort((a, b) => Date.parse(a.point.time) - Date.parse(b.point.time));
  if (rule.select === "timestamp") {
    const target = Date.parse(rule.timestamp);
    const sample = ordered.find(({ point }) => Date.parse(point.time) <= target && target < Date.parse(point.end));
    return sample ? [sample] : [];
  }
  if (rule.select === "interval") {
    const from = Date.parse(rule.interval.from), to = Date.parse(rule.interval.to);
    return ordered.filter(({ point }) => from <= Date.parse(point.time) && Date.parse(point.time) < to);
  }
  if (rule.select === "first" || rule.select === "last")
    return [rule.select === "first" ? ordered[0] : ordered.at(-1)];
  const better = rule.select === "max" ? (a, b) => a > b : (a, b) => a < b;
  return [ordered.reduce((best, sample) =>
    better(sample.point.value, best.point.value) ? sample : best)];
}

function annotation(graph, sample, rule, occupied, text, assets, width, height) {
  const { point, x, y, weather } = sample;
  const content = rule.content ?? "value";
  const icon = content !== "value" && weather;
  const label = content !== "icon" && (rule.squareTag ?? text(point.value, rule.unit));
  if (!icon && !label) return;
  const { size, padding, gap, offset } = rule;
  const labelWidth = label ? Array.from(label).length * size * 0.62 : 0;
  const sideBySide = icon && label && rule.stack === "horizontal";
  const h = 2 * padding + size + (icon && label && !sideBySide ? size + gap : 0);
  const w = rule.squareTag ? h : 2 * padding + (sideBySide ? labelWidth + size + gap : Math.max(labelWidth, icon ? size : 0));
  const position = rule.position ?? "above";
  const clamp = (n, max) => Math.min(max, Math.max(0, n));
  const left = clamp(
    (position === "left" ? x - w - offset : position === "right" ? x + offset : x - w / 2) + (rule.shift?.x ?? 0),
    width - w,
  );
  const top = clamp(
    (position === "above" ? y - h - offset : position === "below" ? y + offset : y - h / 2) + (rule.shift?.y ?? 0),
    height - h,
  );
  if (w > width || h > height || occupied.some(([ox, oy, ow, oh]) =>
    left < ox + ow + gap && left + w + gap > ox && top < oy + oh + gap && top + h + gap > oy
  )) return;
  occupied.push([left, top, w, h]);
  const badge = svg("g", {
    class: "chart-annotation", "data-index": sample.index, "data-time": point.time,
    transform: `translate(${left} ${top})`,
  });
  if (rule.fill) badge.append(svg("rect", { width: w, height: h, rx: rule.squareTag ? 0 : 3, fill: rule.fill }));
  const foreground = rule.color ?? "currentColor";
  if (icon) {
    if (assets[weather.assetId]) {
      const drawing = drawVector(assets[weather.assetId]).drawing;
      drawing.setAttribute("x", sideBySide ? padding : (w - size) / 2);
      drawing.setAttribute("y", padding);
      drawing.setAttribute("width", size);
      drawing.setAttribute("height", size);
      badge.append(drawing);
    } else {
      const glyph = svg("text", {
        x: sideBySide ? padding + size / 2 : w / 2, y: padding + size * 0.8,
        "text-anchor": "middle", "font-size": size, fill: foreground,
      });
      glyph.textContent = weather.glyph;
      badge.append(glyph);
    }
  }
  if (label) {
    const value = svg("text", {
      x: sideBySide ? w - padding - labelWidth / 2 : w / 2,
      y: padding + size * 0.8 + (icon && !sideBySide ? size + gap : 0),
      "text-anchor": "middle", "font-size": size, fill: foreground,
    });
    value.textContent = label;
    badge.append(value);
  }
  graph.append(badge);
}

function annotationLayout(rules, width, chartWidth) {
  const scale = Math.max(1, width / Math.max(80, chartWidth || width));
  return rules.map((rule) => ({
    ...rule,
    size: (rule.size ?? 10) * scale,
    padding: 2 * scale,
    gap: 2 * scale,
    offset: (rule.offset ?? 4) * Math.min(scale, 1.5),
  }));
}

function roundedScale(low, high) {
  const span = high - low || Math.abs(low) * .15 || 1;
  const power = 10 ** Math.floor(Math.log10(span / 4));
  const step = power * ([1, 2, 2.5, 5, 10].find(value => value * power >= span / 4) ?? 10);
  const first = Math.floor(low / step);
  const last = Math.max(first + 1, Math.ceil(high / step));
  return Array.from({length: last - first + 1}, (_, index) => Number(((first + index) * step).toPrecision(12)));
}

// Retain elapsed time inside each measured run, reserving a small, visible
// discontinuity between runs. Missing rows stay in the accessible table.
function measuredTracks(points, left, right, bars) {
  const runs = [];
  let run;
  for (const p of points) {
    if (!Number.isFinite(p.value)) { run = null; continue; }
    const start = Date.parse(p.time), end = Date.parse(p.end);
    if (!run || start > run.end) {
      run = {start,points:[]};
      runs.push(run);
    }
    run.points.push(p);
    run.end = end;
  }
  const span = right - left;
  const separator = Math.min(16, span / Math.max(1,runs.length*3));
  const duration = runs.reduce((n,r)=>n+Math.max(1,r.end-r.start),0);
  const unit = (span-separator*(runs.length-1))/duration;
  const tracks = new Map();
  let origin = left;
  for (const [index,r] of runs.entries()) {
    const w = unit*Math.max(1,r.end-r.start);
    const mid = p => (Date.parse(p.time)+Date.parse(p.end))/2;
    const first = mid(r.points[0]), last = mid(r.points.at(-1));
    for (const p of r.points) {
      const from = origin + unit*(Date.parse(p.time)-r.start);
      const to = origin + unit*(Date.parse(p.end)-r.start);
      const center = bars || last === first ? (from+to)/2
        : origin+w*(mid(p)-first)/(last-first);
      tracks.set(p,{from,to,center,breakAt:index && p===r.points[0] ? origin-separator/2 : null});
    }
    origin += w+separator;
  }
  return tracks;
}

export function drawChart(host, node, series, locale, assets = {}, options = {}) {
  const points = series.points || [];
  const measured = points.filter((point) => Number.isFinite(point.value));
  const previousGraph = options.resizeOnly && host.querySelector(".chart-svg");
  if (options.resizeOnly && !previousGraph) return;
  if (!previousGraph) host.replaceChildren();
  const activity = node.widgetChart?.display === "activity";
  const emptyTracks = node.barTrack && (series.status === "ready" || activity) && points.length;
  if (!measured.length && series.published && points.length && !previousGraph) {
    const status = document.createElement("p");
    status.textContent = translated(locale, series.reason || "No published tariff today");
    host.append(status);
  }
  if (!measured.length && !emptyTracks && !(series.published && points.length)) {
    const status = document.createElement("p");
    status.textContent =
      translated(locale, series.reason ||
      (series.status === "loading"
        ? "Loading history…"
        : "History unavailable"));
    if (options.contentFit) {
      // A calendar/wait glyph conveys the pending state without inventing samples.
      const icon = svg("svg", {viewBox:"0 0 32 32",width:32,height:32,fill:"none",
        stroke:"currentColor","stroke-width":1.7,"stroke-linecap":"round","aria-hidden":true});
      icon.append(svg("path",{d:"M15 25H5V6H25V13 M5 11H25 M10 3V8 M20 3V8 M23 18V22L26 24"}),
        svg("circle",{cx:23,cy:22,r:8}));
      status.prepend(icon);
      status.className = "edition-history-status";
      status.setAttribute("role","status");
    }
    host.append(status);
    return;
  }
  const expanded = node.darkHours || options.composed;
  const width = expanded ? Math.max(230, options.width || host.clientWidth || 640) : 320;
  const compactBars = options.compactBars && node.shape === "bars";
  const timeOnly = compactBars && options.timeOnly;
  const quiet = options.contentFit;
  const defaultQuiet = quiet && node.axisLabels === undefined;
  const showY = !timeOnly && node.axisLabels === true;
  const showTime = showY || timeOnly;
  const autoFrame = quiet && !showTime && !node.gridlines && !node.barTrack && !node.widgetChart
    && !node.darkHours && !node.sensorCard && !node.annotations?.length && !node.markers
    && !series.published && !points.some(p=>p.condition);
  const singleBucket = autoFrame && node.shape === "bars"
    && measured.length === 1;
  const lowPlot = singleBucket || timeOnly || (defaultQuiet && options.featured);
  const barColors = node.shape === "bars" && !node.thresholds?.length && !series.published
    ? options.barColors : null;
  const ranked = barColors && [...new Set(measured.map(point => point.value))].sort((a, b) => a - b);
  const tones = ranked && new Map(ranked.map((value, index) => [
    value, barColors[ranked.length < 3 ? 1 : Math.floor(index * 3 / ranked.length)],
  ]));
  const defaultHeight = lowPlot ? 76 : compactBars ? 105 : activity ? 148 : node.sensorCard ? 68 : node.darkHours ? 94 : options.composed ? 156 : 112;
  const scale = Math.min(node.readingScale ?? 100, (options.width || host.clientWidth) < 390 ? 115 : 130)/100;
  const rules = annotationLayout(node.annotations ?? [], width, options.width || host.clientWidth);
  if (node.readingScale || node.readingOffset) {
    for (const rule of rules) {
      rule.size*=scale;
      rule.shift=node.readingOffset;
    }
  }
  const bounds = activity ? { left: 0, right: 320, top: 5, bottom: 119 }
    : node.sensorCard ? { left: 0, right: width, top: 6, bottom: defaultHeight }
      : node.darkHours ? { left: 2, right: width - 2, top: 3, bottom: 75 }
        : timeOnly ? { left: 5, right: width - 5, top: 2, bottom: 55 }
          : lowPlot ? { left: 6, right: width - 6, top: 4, bottom: 70 }
          : options.composed ? { ...plot, right: width - 9, bottom: compactBars ? 83 : 136 } : { ...plot };
  if (showY) bounds.left = 42;
  let roomBelow = 0;
  for (const rule of rules) {
    const stacked = rule.content === "both" && rule.stack !== "horizontal";
    const badgeHeight = rule.size + 2 * rule.padding + (stacked ? rule.size + rule.gap : 0);
    const clearance = badgeHeight + rule.offset + 2;
    const side = rule.position ?? "above";
    if (side === "above") bounds.top = Math.max(bounds.top, clearance);
    if (side === "below") roomBelow = Math.max(roomBelow, clearance);
  }
  bounds.bottom = Math.max(bounds.top + 52, Math.min(bounds.bottom, defaultHeight - roomBelow));
  const height = Math.max(defaultHeight, bounds.bottom + roomBelow);
  const { left, right, top: plotTop, bottom } = bounds;
  const graph = svg("svg", {
    viewBox: `0 0 ${width} ${height}`,
    "aria-hidden": true,
    class: "chart-svg",
  });
  if (node.sensorCard || node.darkHours) graph.setAttribute("preserveAspectRatio", "none");
  const tracks = autoFrame ? measuredTracks(points,left,right,["bars","range"].includes(node.shape)) : null;
  if (tracks) {
    graph.setAttribute("preserveAspectRatio","none");
    graph.classList.add("chart-measured");
  }
  const start = Date.parse(points[0].time),
    end = Date.parse(points.at(-1).end);
  let low = Math.min(
    ...measured.map((point) =>
      node.shape === "range" ? (point.low ?? point.value) : point.value,
    ),
  );
  let high = Math.max(
    ...measured.map((point) =>
      node.shape === "range" ? (point.high ?? point.value) : point.value,
    ),
  );
  if (!measured.length) [low, high] = [0, 1];
  if (node.shape === "bars" || (node.shape === "area" && node.areaFill?.baseline !== "plotMin")) {
    low = Math.min(0, low);
    high = Math.max(0, high);
  }
  if (activity) high = Math.max(high, node.widgetChart.ceiling ?? 100);
  const nice = options.contentFit && showY && !node.gridlines?.horizontal
    ? roundedScale(low, high) : null;
  if (nice) [low, high] = [nice[0], nice.at(-1)];
  const x = (time) =>
    left + ((right - left) * (Date.parse(time) - start)) / ((end - start) || 1);
  const y = (value) => bottom - ((bottom - plotTop) * (value - low)) / (high - low || 1);
  const baseline = y(node.areaFill?.baseline === "plotMin" ? low : Math.max(low, Math.min(high, 0)));
  const defs = svg("defs");
  const stroke = node.strokeGradient ? chartGradient(defs, node.strokeGradient, "time", bounds) : node.lineColor;
  const area = node.areaFill && chartGradient(defs, node.areaFill.stops, node.areaFill.direction ?? "down", bounds);
  if (defs.children.length) graph.append(defs);
  const labeledComposition = showY && options.composed;
  if (!timeOnly) gridlines(graph, bounds, node.gridlines ?? (labeledComposition
    ? { horizontal: { ticks: nice?.length ?? 4, width: .7 } } : undefined));
  if (labeledComposition && !timeOnly) {
    graph.append(svg("path", {
      d: `M ${left} ${plotTop} V ${bottom} H ${right}`,
      class: "chart-axis", stroke: "currentColor", fill: "none",
    }));
  }
  const format = new Intl.NumberFormat(locale);
  const text = (value, unit) => `${format.format(value)} ${unit}`.trim();
  if (showTime) {
    const ticks = nice?.length ?? node.gridlines?.horizontal?.ticks ?? 4;
    const dateFormat = new Intl.DateTimeFormat(locale, { hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: series.timeZone });
    for (let i = 0; showY && i < ticks; i++) {
      const level = nice?.[i] ?? low + ((high - low) * i) / (ticks - 1);
      const label = svg("text", { x: left - 7, y: y(level) + 4, "text-anchor": "end", class: "chart-axis-label" });
      label.textContent = new Intl.NumberFormat(locale, { maximumFractionDigits: nice ? 8 : 2 }).format(level);
      graph.append(label);
    }
    const intervals = labeledComposition && right - left < 250 ? 2 : 4;
    for (let i = 0; i <= intervals; i++) {
      const stamp = start + Math.round(((end - start) * i) / intervals);
      const label = svg("text", { x: left + ((right - left) * i) / intervals, y: bottom + 13,
        "text-anchor": i === 0 ? "start" : i === intervals ? "end" : "middle", class: "chart-axis-label chart-time-label" });
      label.textContent = dateFormat.format(stamp);
      graph.append(label);
    }
  }
  if (node.darkHours) {
    const local = new Intl.DateTimeFormat("en", {
      hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: series.timeZone,
    });
    const shown = new Set();
    for (const point of points) {
      const hour = local.format(new Date(point.time));
      if (!/^(00|06|12|18):00$/.test(hour) || shown.has(hour)) continue;
      shown.add(hour);
      const label = svg("text", { x: x(point.time), y: bottom + 15, class: "chart-axis-label dark-hour-label" });
      label.textContent = hour.slice(0, 2);
      graph.append(label);
    }
  }
  const labelText = (value, unitMode) => {
    const unit = series.unit || "";
    if (unitMode === "degrees" && /^[°][CF]$/u.test(unit))
      return format.format(value) + "°";
    return unitMode === "series" || unitMode === "degrees"
      ? text(value, unit)
      : format.format(value);
  };
  let run = [];
  const completeRun = () => {
    if (!run.length) return;
    const [first] = run,
      last = run.at(-1);
    const path = chartPath(run, node.interpolation === "smooth", node.widgetChart?.display === "focus" || Boolean(node.sensorCard));
    if (node.shape === "area") {
      const fill = svg("path", {
        d: `${path} L${last[0]},${baseline} L${first[0]},${baseline} Z`,
        class: "chart-area",
      });
      if (area) {
        fill.style.fill = area;
        fill.style.opacity = String(node.areaFill.opacity ?? 0.18);
      }
      graph.append(fill);
    }
    const line = svg("path", { d: path, class: "chart-line" });
    if (stroke) line.style.stroke = stroke;
    if (node.strokeGradient || (node.areaFill && node.lineColor))
      line.setAttribute("vector-effect", "non-scaling-stroke");
    if (node.strokeGradient) line.style.strokeWidth = "3px";
    graph.append(line);
    if (run.length === 1) {
      const dot = svg("circle", { cx: first[0], cy: first[1], r: 2, class: "chart-point" });
      if (stroke) dot.style.fill = stroke;
      graph.append(dot);
    }
    run = [];
  };
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = translated(locale, "Values and times");
  details.append(summary);
  const table = document.createElement("table"),
    head = document.createElement("thead");
  const heading = document.createElement("tr");
  for (const title of ["Time interval", "Value"]) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = translated(locale, title);
    heading.append(cell);
  }
  head.append(heading);
  const body = document.createElement("tbody");
  const tariffTime = series.published && new Intl.DateTimeFormat(locale, {
    timeZone: series.timeZone, month: "short", day: "numeric", hour: "numeric",
    minute: "2-digit", timeZoneName: "shortOffset",
  });
  const stampText = (value) => tariffTime
    ? tariffTime.format(new Date(value)) : formatTimestamp(value, locale, series.timeZone);
  const samples = [];
  const weatherByPoint = new Map();
  const dayFormat = activity && new Intl.DateTimeFormat("en", { weekday: "short", timeZone: series.timeZone });
  for (const [index, point] of points.entries()) {
    const widthPerDay = (right - left) / points.length;
    const segment = tracks?.get(point);
    if (segment?.breakAt != null) {
      completeRun();
      const cx = segment.breakAt;
      graph.append(svg("path",{class:"chart-break",d:"M"+(cx-5)+" "+bottom+"l6 -10m-2 10l6 -10",
        stroke:"currentColor",fill:"none","stroke-width":1.6}));
    }
    const from = segment?.from ?? (activity ? left + index * widthPerDay : x(point.time));
    const to = segment?.to ?? (activity ? from + widthPerDay : x(point.end));
    const middle = segment?.center ?? (node.sensorCard && index === 0 ? from
      : node.sensorCard && index === points.length - 1 ? to : (from + to) / 2);
    const valid = Number.isFinite(point.value);
    const threshold = valid
      ? node.thresholds?.findLast((band) => point.value >= band.atLeast)
      : null;
    const track = node.barTrack;
    const bucket = to - from;
    const share = (ratio) => bucket * Math.min(ratio, 1 - (track.gap ?? 0.1));
    if (track) {
      const w = share(track.trackWidth ?? 0.78);
      graph.append(svg("rect", {
        x: middle - w / 2, y: plotTop, width: w, height: bottom - plotTop,
        rx: track.trackRadius ?? 4, class: "chart-bar-track",
        fill: track.color ?? "var(--muted-track, #d3dfdb)",
      }));
    }
    if (valid) samples.push({ point, index, x: middle, y: y(point.value) });
    if (!valid) completeRun();
    else if (node.shape === "bars" || node.shape === "range") {
      const top = y(
        node.shape === "range" ? (point.high ?? point.value) : point.value,
      );
      const base =
        node.shape === "range" ? y(point.low ?? point.value) : baseline;
      // Early in a time window one bar must not read as a solid background.
      const natural = Math.max(1, bucket * (node.darkHours ? .74 : 1) - 2);
      const barWidth = track ? share(track.fillWidth ?? 0.56)
        : singleBucket ? Math.min(36,natural) : natural;
      const bar = svg("rect", {
        x: singleBucket ? left : track ? middle - barWidth / 2 : from + 1,
        y: Math.min(top, base),
        width: barWidth,
        height: Math.max(1, Math.abs(base - top)),
        rx: track ? track.fillRadius ?? 3 : 2,
        class: "chart-bar",
      });
      const color = threshold?.color ?? tones?.get(point.value);
      if (color) bar.style.fill = color;
      if (point.tariffPhase) bar.dataset.tariffPhase = point.tariffPhase;
      graph.append(bar);
      if (singleBucket) {
        const label = svg("text", {x:left + barWidth + 12,y:42,fill:"currentColor",
          class:"chart-single-value","font-size":19*scale,"font-weight":650});
        label.textContent = text(point.value,series.unit);
        graph.append(label);
      }
    } else {
      run.push([middle, y(point.value)]);
      if (threshold)
        graph.append(
          svg("circle", {
            cx: middle,
            cy: y(point.value),
            r: 2.5,
            fill: threshold.color,
          }),
        );
    }
    if (dayFormat) {
      const day = svg("text", { x: middle, y: bottom + 21, "text-anchor": "middle", class: "widget-day" });
      day.textContent = dayFormat.format(new Date(point.time))[0];
      graph.append(day);
    }
    const row = document.createElement("tr");
    const stamp = document.createElement("td"),
      amount = document.createElement("td");
    stamp.textContent =
      stampText(point.time) + " – " + stampText(point.end);
    amount.textContent = valid
      ? node.shape === "range" &&
        Number.isFinite(point.low) &&
        Number.isFinite(point.high)
        ? text(point.low, series.unit) + " – " + text(point.high, series.unit)
        : text(point.value, series.unit)
      : translated(locale, "Missing");
    if (threshold) amount.append(" · " + threshold.label);
    if (point.tariffPhase) amount.append(" · " + translated(locale, "Published " + point.tariffPhase + " tariff"));
    if (point.condition) {
      const { glyph, label, assetId } = resolveWeather(node, {
        status: "ready",
        value: point.condition,
        phase: point.phase,
      }, locale);
      amount.append(" · " + label);
      if (Number.isFinite(point.precipitationProbability)) {
        amount.append(
          ` · ${format.format(point.precipitationProbability)}% precipitation`,
        );
      }
      if (valid) weatherByPoint.set(index, { glyph, assetId });
    }
    row.append(stamp, amount);
    body.append(row);
  }
  completeRun();
  if (samples.length) {
    chartMarker(graph, [samples[0].x, samples[0].y], node.markers?.start, "start");
    chartMarker(graph, [samples.at(-1).x, samples.at(-1).y], node.markers?.end, "end");
  }
  const occupied = [], attachedIcons = new Set();
  for (const rule of samples.length ? rules : []) {
    for (const sample of selectSamples(samples, rule)) {
      sample.weather = weatherByPoint.get(sample.index);
      if (rule.content === "both" || rule.content === "icon") attachedIcons.add(sample.index);
      annotation(graph, sample, rule, occupied, labelText, assets, width, height);
    }
  }
  for (const sample of samples) {
    const weather = weatherByPoint.get(sample.index);
    if (!weather || attachedIcons.has(sample.index)) continue;
    const { glyph, assetId } = weather;
    const middle = sample.x;
      if (assets[assetId]) {
        const weather = drawVector(assets[assetId]).drawing;
        weather.setAttribute("class", "forecast-art");
        weather.setAttribute("x", middle - 8);
        weather.setAttribute("y", Math.max(0, sample.y - 18));
        weather.setAttribute("width", 16);
        weather.setAttribute("height", 16);
        graph.append(weather);
      } else {
        const badge = svg("text", {
          x: middle,
          y: Math.max(8, sample.y - 5),
          "text-anchor": "middle",
          class: "forecast-condition",
        });
        badge.textContent = glyph;
        graph.append(badge);
      }
  }
  if (previousGraph) {
    previousGraph.replaceWith(graph);
    return;
  }
  table.append(head, body);
  details.append(table);
  const axis = document.createElement("p");
  axis.textContent = series.published && !measured.length ? "" : text(low, series.unit) + " – " + text(high, series.unit);
  host.append(graph);
  if (!node.sensorCard && !timeOnly && (!quiet || showY)) host.append(axis);
  if (tracks && measured.length < points.length) {
    const missing = document.createElement("small");
    missing.className = "chart-coverage";
    missing.textContent = translated(locale,"Missing") + " · " + (points.length-measured.length) + "/" + points.length;
    host.append(missing);
  }
  if (node.showExtrema && series.extrema && !node.sensorCard) {
    const extrema = document.createElement("p");
    extrema.textContent = ["min", "max"]
      .map((key) => {
        const sample = series.extrema[key];
        return `${key === "min" ? "Minimum" : "Maximum"} ${text(sample.value, series.unit)} · ${sample.time ? formatTimestamp(sample.time, locale, series.timeZone) : "Occurrence time unavailable"}`;
      })
      .join(" · ");
    host.append(extrema);
  }
  host.append(details);
}

export function flowGraphic(host, node, locale) {
  const drawing = svg("svg", {
    viewBox: `0 0 ${node.width} ${node.height}`,
    "aria-hidden": true,
    class: "flow-svg",
  });
  const markerId = "urdash-arrow-" + ++gradientSequence;
  const definitions = svg("defs");
  const marker = svg("marker", {
    id: markerId,
    viewBox: "0 0 10 10",
    refX: 8,
    refY: 5,
    markerWidth: 7,
    markerHeight: 7,
    orient: "auto",
    markerUnits: "userSpaceOnUse",
  });
  marker.append(svg("path", { d: "M0 0L10 5L0 10Z", class: "flow-arrow" }));
  definitions.append(marker);
  drawing.append(definitions);
  const list = document.createElement("ul");
  const vertices = new Map(node.vertices.map((vertex) => [vertex.id, vertex]));
  const format = new Intl.NumberFormat(locale);
  const updates = node.connections.map((edge) => {
    const line = svg("path", { class: "flow-connection" });
    drawing.append(line);
    const caption = document.createElement("li");
    list.append(caption);
    return (reading) => {
      const value =
        reading?.status === "ready" && Number.isFinite(reading.value)
          ? reading.value
          : null;
      const reverse =
        value !== null &&
        value !== 0 &&
        value < 0 === (edge.positiveDirection === "forward");
      const source = vertices.get(reverse ? edge.to : edge.from);
      const target = vertices.get(reverse ? edge.from : edge.to);
      const out = edge.curve
        ? `Q${edge.curve.x} ${edge.curve.y} ${target.x} ${target.y}`
        : `L${target.x} ${target.y}`;
      line.setAttribute("d", `M${source.x} ${source.y} ${out}`);
      const status =
        value === null
          ? "Unknown"
          : value === 0
            ? "Idle"
            : `${format.format(Math.abs(value))} ${reading.unit}`.trim();
      line.dataset.state =
        value === null ? "unknown" : value === 0 ? "idle" : "flowing";
      if (value) line.setAttribute("marker-end", `url(#${markerId})`);
      else line.removeAttribute("marker-end");
      caption.textContent = value
        ? `${source.label} → ${target.label} · ${status}`
        : `${source.label} / ${target.label} · ${status}`;
    };
  });
  for (const vertex of node.vertices) {
    const name = svg("text", {
      x: vertex.x,
      y: vertex.y - 7,
      "text-anchor": "middle",
      class: "flow-vertex-label",
    });
    name.textContent = vertex.label;
    drawing.append(
      svg("circle", { cx: vertex.x, cy: vertex.y, r: 3, class: "flow-arrow" }),
      name,
    );
  }
  host.append(drawing, list);
  return updates;
}
