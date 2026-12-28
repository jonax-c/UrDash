// Effects follow committed readings (or local preview state), not commands.
// Interpolate paint only: focus, values, ARIA and service timing stay live.
export class StateMotion {
  constructor(host, allowed) {
    this.host = host;
    this.running = new Map();
    this.preference = globalThis.matchMedia?.("(prefers-reduced-motion: reduce)");
    this.sync = () => {
      const play = allowed() && !this.preference?.matches && !document.hidden;
      host.toggleAttribute("data-motion-muted", !play);
      this.play = play;
      if (!play) this.stop();
    };
    this.preference?.addEventListener("change", this.sync);
    document.addEventListener("visibilitychange", this.sync);
    this.sync();
  }
  stop() {
    for (const cancel of this.running.values()) cancel();
    this.running.clear();
  }
  dispose() {
    this.stop();
    this.preference?.removeEventListener("change", this.sync);
    document.removeEventListener("visibilitychange", this.sync);
    this.host.removeAttribute("data-motion-muted");
  }
  animate(target, id, frames, duration) {
    if (!target?.animate) return;
    this.running.get(target)?.();
    const effect = target.animate(frames, {duration, easing:"cubic-bezier(.2,.65,.3,1)"});
    effect.id = "urdash-" + id;
    const cancel = () => effect.cancel();
    this.running.set(target, cancel);
    // Rapid updates, revocation and preference changes all cancel normally.
    const release = () => {
      if (this.running.get(target) === cancel) this.running.delete(target);
    };
    effect.finished.then(release, release);
  }
  // The native range thumb always tracks input. Ease the filled track on
  // remote/keyboard steps without delaying dragging or changing its value.
  level(input, from, to) {
    if (!input || !globalThis.requestAnimationFrame) return;
    const min = Number(input.min), max = Number(input.max);
    if (!(max > min)) return;
    const fill = (value) => input.style.setProperty("--composition-range",
      Math.max(0, Math.min(1, (value - min) / (max - min))) * 100 + "%");
    const start = performance.now();
    let frame;
    const step = (now) => {
      const t = Math.max(0, Math.min(1, (now - start) / 320));
      fill(to + (from - to) * (1 - t) ** 3);
      if (t < 1) frame = requestAnimationFrame(step);
      else this.running.delete(input);
    };
    step(start);
    this.running.set(input, () => {
      cancelAnimationFrame(frame);
      fill(Number(input.value));
    });
  }
  watch(kind, card, output) {
    if (!kind) return;
    card.dataset.stateEffect = kind;
    let previous;
    return (next, dragging = false) => {
      const old = previous;
      previous = next;
      if (old === next && next != null && !dragging) return;
      const track = card.querySelector('input[type="range"]');
      const icon = card.querySelector(".composition-icon, .bundled-node-icon, .composition-switch-track");
      const mark = icon ?? output;
      for (const element of [card, output, icon, track]) {
        this.running.get(element)?.();
        this.running.delete(element);
      }
      if (!this.play || next == null || old == null || dragging || !card.isConnected) return;
      if (kind === "light" || kind === "toggle") {
        const fade = next ? [.46, 1] : [1, .56, 1];
        this.animate(mark, next ? "fade-in" : "fade-out", {opacity:fade}, 380);
        // A pool of light builds or falls away without fading the control.
        const lit = "inset 0 0 36px 4px color-mix(in srgb, var(--accent) 24%, transparent)";
        const clear = "inset 0 0 36px 4px transparent";
        if (card !== mark)
          this.animate(card, "light", {boxShadow:next ? [clear,lit,clear] : [lit,clear]}, 520);
      } else if (kind === "alert") {
        if (next) this.animate(card, "alert", {boxShadow:[
          "inset 0 0 0 3px #e58136", "inset 0 0 0 1px transparent",
        ]}, 850);
      } else if (kind === "curtain") {
        const open = typeof next === "number" ? next > old : ["opening","open"].includes(next);
        const edge = "inset 16px 0 12px -8px #7298ba66, inset -16px 0 12px -8px #7298ba66";
        const clear = "inset 0 0 0 transparent, inset 0 0 0 transparent";
        this.animate(card, open ? "open" : "close", {boxShadow:open ? [edge,clear] : [clear,edge,clear]}, 650);
      } else if (kind === "media") {
        this.animate(mark, next === "playing" ? "play" : "rest", {
          opacity:[.68,1], translate:[next === "playing" ? "-3px 0" : "3px 0","0 0"],
        }, 340);
      } else if (kind === "brightness") {
        const intensity = value => "brightness(" + (.85 + value * .004) + ")";
        this.animate(mark, "brightness", {filter:[intensity(old), intensity(next),"brightness(1)"]}, 400);
      } else {
        this.animate(output, "reading", {
          translate:[typeof next === "number" && next < old ? "0 -3px" : "0 3px", "0 0"],
          opacity:[.7, 1],
        }, 290);
      }
      if (Number.isFinite(old) && Number.isFinite(next)) this.level(track, old, next);
    };
  }
}
