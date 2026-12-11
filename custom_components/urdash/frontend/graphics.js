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

export function resolveWeather(node, value) {
  const condition = value?.status === "ready" ? value.value : null;
  const bundled = Object.hasOwn(BUNDLED_WEATHER, condition)
    ? BUNDLED_WEATHER[condition]
    : null;
  if (!bundled) return { glyph: "—", label: "Weather unavailable" };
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
  return { assetId: chosen?.assetId, glyph: bundled[0], label: bundled[1] };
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

export function mountIcon(host, node, assets, motionEnabled) {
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
    const { assetId, label, glyph } = selected;
    if (node.decorative) host.setAttribute("aria-hidden", "true");
    else {
      host.setAttribute("role", "img");
      host.setAttribute("aria-label", label);
    }
    const asset = assets[assetId];
    if (!asset) {
      host.textContent = glyph;
      return;
    }
    const vector = drawVector(asset);
    drawing = vector.drawing;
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
  return {
    showVariant(variant) {
      const weather = resolveWeather(node, {
        status: "ready",
        value: variant.condition,
        phase: variant.phase,
      });
      setVariant({ ...weather, assetId: variant.assetId });
    },
    update(data) {
      const resolved = node.assetId
        ? { assetId: node.assetId, label: node.label, glyph: "—" }
        : resolveWeather(node, data);
      setVariant(resolved);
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
    for (let index = 0; index < node.segments; index++)
      track.append(document.createElement("i"));
    return (fraction) => {
      const count = Math.floor(fraction * node.segments);
      Array.from(track.children).forEach((segment, index) => {
        segment.dataset.filled = String(index < count);
      });
    };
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

export function drawChart(host, node, series, locale, assets = {}) {
  const points = series.points || [];
  const measured = points.filter((point) => Number.isFinite(point.value));
  host.replaceChildren();
  if (!measured.length) {
    const status = document.createElement("p");
    status.textContent =
      series.reason ||
      (series.status === "loading"
        ? "Loading history…"
        : "History unavailable");
    host.append(status);
    return;
  }
  const width = 320,
    height = 112,
    left = 10,
    bottom = 95;
  const graph = svg("svg", {
    viewBox: `0 0 ${width} ${height}`,
    "aria-hidden": true,
    class: "chart-svg",
  });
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
  if (node.shape === "bars" || node.shape === "area") {
    low = Math.min(0, low);
    high = Math.max(0, high);
  }
  const x = (time) =>
    left + ((width - 20) * (Date.parse(time) - start)) / (end - start);
  const y = (value) => bottom - (84 * (value - low)) / (high - low || 1);
  const baseline = y(Math.max(low, Math.min(high, 0)));
  const format = new Intl.NumberFormat(locale);
  const text = (value, unit) => `${format.format(value)} ${unit}`.trim();
  let run = [];
  const completeRun = () => {
    if (!run.length) return;
    const [first] = run,
      last = run.at(-1);
    const path = "M" + run.map((point) => point.join(",")).join(" L");
    if (node.shape === "area") {
      graph.append(
        svg("path", {
          d: `${path} L${last[0]},${baseline} L${first[0]},${baseline} Z`,
          class: "chart-area",
        }),
      );
    }
    graph.append(svg("path", { d: path, class: "chart-line" }));
    if (run.length === 1)
      graph.append(
        svg("circle", {
          cx: first[0],
          cy: first[1],
          r: 2,
          class: "chart-point",
        }),
      );
    run = [];
  };
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = "Values and times";
  details.append(summary);
  const table = document.createElement("table"),
    head = document.createElement("thead");
  const heading = document.createElement("tr");
  for (const title of ["Time interval", "Value"]) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = title;
    heading.append(cell);
  }
  head.append(heading);
  const body = document.createElement("tbody");
  for (const point of points) {
    const from = x(point.time),
      to = x(point.end),
      middle = (from + to) / 2;
    const valid = Number.isFinite(point.value);
    const threshold = valid
      ? node.thresholds?.findLast((band) => point.value >= band.atLeast)
      : null;
    if (!valid) completeRun();
    else if (node.shape === "bars" || node.shape === "range") {
      const top = y(
        node.shape === "range" ? (point.high ?? point.value) : point.value,
      );
      const base =
        node.shape === "range" ? y(point.low ?? point.value) : baseline;
      const bar = svg("rect", {
        x: from + 1,
        y: Math.min(top, base),
        width: Math.max(1, to - from - 2),
        height: Math.max(1, Math.abs(base - top)),
        rx: 2,
        class: "chart-bar",
      });
      if (threshold) bar.style.fill = threshold.color;
      graph.append(bar);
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
    const row = document.createElement("tr");
    const stamp = document.createElement("td"),
      amount = document.createElement("td");
    stamp.textContent =
      formatTimestamp(point.time, locale, series.timeZone) +
      " – " +
      formatTimestamp(point.end, locale, series.timeZone);
    amount.textContent = valid
      ? node.shape === "range" &&
        Number.isFinite(point.low) &&
        Number.isFinite(point.high)
        ? text(point.low, series.unit) + " – " + text(point.high, series.unit)
        : text(point.value, series.unit)
      : "Missing";
    if (threshold) amount.append(" · " + threshold.label);
    if (point.condition) {
      const { glyph, label, assetId } = resolveWeather(node, {
        status: "ready",
        value: point.condition,
        phase: point.phase,
      });
      amount.append(" · " + label);
      if (Number.isFinite(point.precipitationProbability)) {
        amount.append(
          ` · ${format.format(point.precipitationProbability)}% precipitation`,
        );
      }
      if (valid && assets[assetId]) {
        const weather = drawVector(assets[assetId]).drawing;
        weather.setAttribute("class", "forecast-art");
        weather.setAttribute("x", middle - 8);
        weather.setAttribute("y", Math.max(0, y(point.value) - 18));
        weather.setAttribute("width", 16);
        weather.setAttribute("height", 16);
        graph.append(weather);
      } else if (valid) {
        const badge = svg("text", {
          x: middle,
          y: Math.max(8, y(point.value) - 5),
          "text-anchor": "middle",
          class: "forecast-condition",
        });
        badge.textContent = glyph;
        graph.append(badge);
      }
    }
    row.append(stamp, amount);
    body.append(row);
  }
  completeRun();
  table.append(head, body);
  details.append(table);
  const axis = document.createElement("p");
  axis.textContent = text(low, series.unit) + " – " + text(high, series.unit);
  host.append(graph, axis);
  if (node.showExtrema && series.extrema) {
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
