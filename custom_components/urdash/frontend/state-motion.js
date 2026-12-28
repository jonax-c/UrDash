// Effects follow committed readings (or local preview state), not commands.
// Interpolate paint only: focus, values, ARIA and service timing stay live.
export class StateMotion {
  constructor(host, allowed, switchEffect = "transition") {
    this.switchEffect = switchEffect;
    this.host = host;
    this.running = new Map();
    this.levels = new WeakMap();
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
    const fill = (value) => {
      this.levels.set(input, value);
      input.style.setProperty("--composition-range",
        Math.max(0, Math.min(1, (value - min) / (max - min))) * 100 + "%");
    };
    const start = performance.now();
    let frame;
    const step = (now) => {
      const t = Math.max(0, Math.min(1, (now - start) / 320));
      fill(to + (from - to) * (1 - t) ** 3);
      if (t < 1) frame = requestAnimationFrame(step);
      else {
        this.running.delete(input);
        this.levels.delete(input);
      }
    };
    step(start);
    this.running.set(input, () => {
      cancelAnimationFrame(frame);
      fill(Number(input.value));
      this.levels.delete(input);
    });
  }
  watch(kind, card, output, isSwitch = false) {
    if (!kind && !isSwitch) return;
    if (kind) card.dataset.stateEffect = kind;
    let previous;
    return (next, dragging = false) => {
      const old = previous;
      previous = next;
      if (old === next && next != null && !dragging) return;
      // Persist both endpoints. CSS can reverse an in-flight transition
      // from the painted colour without restarting a flash on every event.
      if (isSwitch) {
        card.toggleAttribute("data-switch-easing", this.play && old != null && next != null);
        if (next == null) {
          delete card.dataset.switchState;
        } else {
          card.dataset.switchState = next ? "on" : "off";
          card.dataset.switchEffect = this.switchEffect;
        }
        if (kind !== "alert") return;
      }
      const track = card.querySelector('input[type="range"]');
      const from = this.levels.get(track) ?? old;
      const icon = card.querySelector(".composition-icon, .bundled-node-icon, .composition-switch-track");
      const mark = icon ?? output;
      for (const element of [card, output, icon, track]) {
        this.running.get(element)?.();
        this.running.delete(element);
      }
      if (!this.play || next == null || old == null || dragging || !card.isConnected) return;
      if (kind === "alert") {
        if (next) this.animate(card, "alert", {boxShadow:[
          "inset 0 0 0 1px transparent", "inset 0 0 0 3px #e58136aa",
          "inset 0 0 0 1px transparent",
        ]}, 850);
      } else if (kind === "curtain" || kind === "media") {
        const forward = typeof next === "number" ? next > old : ["opening","open","playing"].includes(next);
        const id = kind === "media" ? (forward ? "play" : "rest") : (forward ? "open" : "close");
        this.animate(mark, id, {translate:[forward ? "-2px 0" : "2px 0", "0 0"]}, 300);
      } else if (kind !== "brightness") {
        this.animate(output, "reading", {
          translate:[typeof next === "number" && next < old ? "0 -2px" : "0 2px", "0 0"],
        }, 290);
      }
      if (Number.isFinite(old) && Number.isFinite(next)) this.level(track, from, next);
    };
  }
}
