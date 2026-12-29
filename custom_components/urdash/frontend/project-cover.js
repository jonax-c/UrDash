import { foreground } from "./dashboard-theme.js";
import { drawing } from "./page-design.js";
import { background } from "./layout.js";
import { sceneArtwork } from "./scene-artwork.js";
import { weatherGlyph, weatherScenery } from "./weather-artwork.js";
import { drawVector } from "./graphics.js";
import { bundledTileIcon } from "./status-tiles.js";

const cacheByConnection = new WeakMap();
const palette = ["#3655c9", "#12675b", "#8c4732", "#653696", "#22516b"];
const initials = typeof Intl.Segmenter === "function"
  ? new Intl.Segmenter("zh-Hant", {granularity:"grapheme"}) : null;

export function coverSlot(project) {
  const slot = document.createElement("div");
  slot.className = "project-cover";
  slot.setAttribute("aria-hidden", "true");
  slot.dataset.project = project.id;
  slot.dataset.revision = (project.owner && project.draft) || project.published || "";
  const title = project.title.trim();
  const letter = initials?.segment(title).containing(0)?.segment ?? [...title][0] ?? "U";
  slot.dataset.initial = letter;
  const seed = [...title].reduce((hash, c) => (hash * 31 + c.codePointAt(0)) >>> 0, 0);
  slot.style.setProperty("--cover-tone", palette[seed % palette.length]);
  slot.dataset.cover = "monogram";
  return slot;
}

export function paintCover(slot, design, icons) {
  const {accent, secondary, canvas, banner, colors, weather, motif, vector, icon} = design;
  if (accent) slot.style.setProperty("--cover-tone", accent);
  slot.style.setProperty("--cover-symbol", foreground(slot.style.getPropertyValue("--cover-tone")));
  if (secondary) slot.style.setProperty("--cover-second", secondary);
  if (canvas || design.dark) slot.style.setProperty("--cover-canvas", background(canvas) || "#141b30");
  slot.style.setProperty("--cover-ink", design.dark ? "#fff" : "#191d3b");
  let art, kind;
  if (banner?.length) {
    kind = "illustration";
    art = drawing(banner, "banner", colors);
    slot.style.background = background(canvas) || colors.base;
  } else if (weather) {
    kind = weather;
    art = weatherScenery(weather) ??
      weatherGlyph(weather === "storybook" ? "sun" : "cloud", weather, icons);
  } else if (motif) {
    kind = "scene";
    art = sceneArtwork({motif, intensity:"expressive"}, {
      accentColor: accent, presentation:{secondaryColor:secondary},
    });
  } else if (vector) {
    kind = "vector";
    art = drawVector(vector).drawing;
  } else {
    kind = "monogram";
    const name = icon || "roomGrid";
    art = bundledTileIcon(name, icons[name]);
  }
  slot.dataset.cover = kind;
  slot.replaceChildren(art);
}

// Keep only bounded, immutable drawing instructions. SVG gradient IDs must be
// fresh on each mount. No screenshots, DOM nodes or entity snapshots in cache.
export function mountCovers(panel, library, contract) {
  const connection = panel.ha.connection ?? panel;
  let cache = cacheByConnection.get(connection);
  if (!cache) cacheByConnection.set(connection, cache = new Map());
  const queue = new Set();
  let stopped = false, busy = false;
  const key = slot => slot.dataset.project + ":" + slot.dataset.revision;
  async function drain() {
    if (busy) return;
    busy = true;
    try {
      const icons = (await contract).bundledIcons;
      while (!stopped && queue.size) {
        const batch = Array.from(queue).slice(0, 8);
        for (const slot of batch) queue.delete(slot);
        const projectIds = batch.filter(s => s.dataset.revision && !cache.has(key(s))).map(s => s.dataset.project);
        const results = projectIds.length
          ? await panel.ws("projects/covers", {projectIds}).catch(() => ({})) : {};
        if (stopped) break;
        for (const slot of batch) {
          const result = results[slot.dataset.project];
          if (result?.revision === slot.dataset.revision) {
            cache.set(key(slot), result.design);
            if (cache.size > 64) cache.delete(cache.keys().next().value);
          }
          const design = cache.get(key(slot));
          paintCover(slot, design ?? {}, icons);
          if (design) slot.dataset.ready = "true";
        }
        if (queue.size) await new Promise(resolve => setTimeout(resolve, 0));
      }
    } finally {
      busy = false;
    }
  }
  const observer = globalThis.IntersectionObserver && new IntersectionObserver(entries => {
    for (const {target, isIntersecting} of entries) {
      if (isIntersecting) {
        observer.unobserve(target);
        queue.add(target);
      }
    }
    void drain();
  }, {rootMargin:"160px 0px"});
  for (const slot of library.querySelectorAll(".project-cover:not([data-ready])")) {
    if (observer) observer.observe(slot);
    else queue.add(slot);
  }
  if (queue.size) void drain();
  return () => {
    stopped = true;
    queue.clear();
    observer?.disconnect();
  };
}
