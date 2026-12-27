// Optical adjustments live in the original SVG slot. Layout and hit testing
// continue to use the untransformed element, even in a narrower Lovelace card.
export const defaults = {iconOffset: {x: 0, y: 0}, iconScale: 100};
export const scales = [85, 100, 115];
export const same = (a, b) => a === b ||
  (a?.x !== undefined && a.x === b?.x && a.y === b?.y);
const clamp = (value, min, max) => Math.max(min, Math.min(max, value));

export function fitIcon(rect, area, offset = defaults.iconOffset, scale = 100) {
  const cx = rect.left + rect.width / 2, cy = rect.top + rect.height / 2;
  const spaceX = Math.min(cx - area.left, area.right - cx);
  const spaceY = Math.min(cy - area.top, area.bottom - cy);
  // Never let a smaller slot increase the requested size. The original icon
  // is always a valid fallback when the host has no optical margin.
  const percent = Math.min(scale, Math.floor(200 * Math.min(
    spaceX / rect.width, spaceY / rect.height,
  ) + 0.001));
  const halfX = rect.width * percent / 200, halfY = rect.height * percent / 200;
  const limits = {
    left: Math.max(-8, Math.ceil(area.left - cx + halfX - 0.001)),
    right: Math.min(8, Math.floor(area.right - cx - halfX + 0.001)),
    top: Math.max(-8, Math.ceil(area.top - cy + halfY - 0.001)),
    bottom: Math.min(8, Math.floor(area.bottom - cy - halfY + 0.001)),
  };
  if (!rect.width || !rect.height || percent < 85 ||
      limits.left > 0 || limits.right < 0 || limits.top > 0 || limits.bottom < 0)
    return null;
  const x = clamp(offset.x, limits.left, limits.right);
  const y = clamp(offset.y, limits.top, limits.bottom);
  return {x, y, percent, limits, cx, cy, limited: x !== offset.x || y !== offset.y || percent !== scale};
}

export function safeArea(card, svg, rect) {
  const base = svg.closest(".composition-icon");
  const bounds = (base ?? card).getBoundingClientRect();
  // Keep the original footprint if the label has no padding at one edge.
  const area = {
    left: Math.min(rect.left, bounds.left + 2),
    top: Math.min(rect.top, bounds.top + 2),
    right: Math.max(rect.right, bounds.right - 2),
    bottom: Math.max(rect.bottom, bounds.bottom - 2),
  };
  if (base) return area;
  // Inline icons can share a <strong> with text. Measure actual line boxes,
  // not the full label, which would include the icon itself.
  function avoid(r) {
    if (!r.width || !r.height) return;
    if (r.left >= rect.right) area.right = Math.min(area.right, Math.max(rect.right, r.left - 4));
    else if (r.right <= rect.left) area.left = Math.max(area.left, Math.min(rect.left, r.right + 4));
    else if (r.top >= rect.bottom) area.bottom = Math.min(area.bottom, Math.max(rect.bottom, r.top - 4));
    else if (r.bottom <= rect.top) area.top = Math.max(area.top, Math.min(rect.top, r.bottom + 4));
  }
  const walker = document.createTreeWalker(card, NodeFilter.SHOW_TEXT);
  const range = document.createRange();
  while (walker.nextNode()) {
    if (!walker.currentNode.textContent.trim() || svg.contains(walker.currentNode)) continue;
    range.selectNodeContents(walker.currentNode);
    for (const line of range.getClientRects()) avoid(line);
  }
  for (const control of card.querySelectorAll("input,button,select,[role=switch]"))
    avoid(control.getBoundingClientRect());
  return area;
}

export function positionIcon(card, svg, props) {
  svg.style.removeProperty("transform");
  const rect = svg.getBoundingClientRect();
  if (!rect.width || !rect.height) return null;
  const fit = fitIcon(rect, safeArea(card, svg, rect), props.iconOffset, props.iconScale);
  if (fit) {
    svg.style.transformOrigin = "center";
    svg.style.transform = "translate(" + fit.x + "px," + fit.y + "px) scale(" + fit.percent / 100 + ")";
  }
  return fit;
}

export function observeIcon(card, svg, props, onFit) {
  const update = () => {
    if (!svg.isConnected) return;
    const fit = positionIcon(card, svg, props);
    onFit?.(fit);
  };
  const resize = new ResizeObserver(update);
  for (const el of new Set([card, svg, svg.parentElement])) resize.observe(el);
  const changes = new MutationObserver(update);
  changes.observe(card, {characterData: true, childList: true, subtree: true});
  document.fonts?.addEventListener("loadingdone", update);
  return () => {
    resize.disconnect();
    changes.disconnect();
    document.fonts?.removeEventListener("loadingdone", update);
  };
}
