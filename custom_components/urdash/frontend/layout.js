export function background(paint) {
  if (!paint) return "";
  if (paint.type === "solid") return paint.color;
  if (paint.type === "translucent") {
    const alpha = Math.round(255 * (paint.alpha ?? 1))
      .toString(16)
      .padStart(2, "0");
    return paint.color + alpha;
  }
  const stops = paint.stops
    .map(({ color, position }) => `${color} ${position}%`)
    .join(", ");
  return paint.type === "linear"
    ? `linear-gradient(${paint.angle ?? 180}deg, ${stops})`
    : `radial-gradient(circle, ${stops})`;
}

export function applyLayout(element, node, device) {
  const props = { ...node, ...node.responsive?.[device] };
  const { placement = {}, surface = {} } = props;
  const { column, columns, rows, align, aspectRatio } = placement;
  Object.assign(element.style, {
    gridColumn:
      column || columns ? `${column ?? "auto"} / span ${columns ?? 1}` : "",
    gridRowEnd: rows ? `span ${rows}` : "",
    alignSelf: align ?? "",
    aspectRatio: aspectRatio ?? "",
    background: background(surface.paint),
    border: surface.border
      ? `${surface.border.width}px solid ${surface.border.color}`
      : "",
    borderRadius: surface.radius !== undefined ? `${surface.radius}px` : "",
    boxShadow:
      surface.shadows
        ?.map(
          (shadow) =>
            `${shadow.inset ? "inset " : ""}${shadow.x}px ${shadow.y}px ${shadow.blur}px ${shadow.spread}px ${shadow.color}`,
        )
        .join(", ") ?? "",
  });
  if (node.type === "grid") {
    element.style.gridTemplateColumns = (/^(energy|widget|sculpted|sensorHistory|wide|kiosk|dark|utilities)/.test(props.appearance ?? "")) ? "" : `repeat(${props.columns},minmax(0,1fr))`;
  } else if (node.type === "stack") {
    element.style.flexDirection =
      props.direction === "horizontal" ? "row" : "column";
  } else if (node.type === "layer") {
    element.dataset.anchor = props.anchor ?? "bottom";
  } else if (node.type === "image") {
    element.style.maxHeight = aspectRatio ? "none" : "";
  }
  element.dataset.gap = props.gap || "medium";
}
