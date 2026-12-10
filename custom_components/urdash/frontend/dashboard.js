export function el(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

export function profile(width, breaks) {
  return width >= breaks.desktop
    ? "desktop"
    : width >= breaks.tablet
      ? "tablet"
      : "phone";
}

export class Dashboard {
  constructor(host, contract, invoke, announce, preview, locale) {
    Object.assign(this, { host, contract, invoke, announce, preview, locale });
    this.width = 0;
    this.observer = new ResizeObserver(([entry]) =>
      this.resize(entry.contentRect.width),
    );
    this.observer.observe(host);
  }
  dispose() {
    this.observer.disconnect();
    this.clear();
  }
  clear() {
    this.host.replaceChildren();
    this.revision = null;
    this.doc = null;
    this.values = {};
    this.bound = new Map();
    this.layouts = [];
  }
  event(event) {
    if (event.kind === "snapshot") {
      const doc = event.document;
      if (doc.schemaVersion !== this.contract.version) {
        this.clear();
        this.host.textContent = "Upgrade UrDash to open this version.";
        return;
      }
      const previous = this.revision === event.revisionId ? this.view : null;
      this.revision = event.revisionId;
      this.doc = doc;
      this.values = event.values;
      this.host.style.setProperty(
        "--accent",
        doc.theme.accentColor || "#195e64",
      );
      this.host.dataset.density = doc.theme.density || "comfortable";
      this.view = doc.views.some((v) => v.id === previous)
        ? previous
        : doc.defaultViewId;
      this.draw();
    } else if (event.kind === "update" && event.revisionId === this.revision) {
      Object.assign(this.values, event.values);
      for (const key of Object.keys(event.values)) {
        for (const update of this.bound.get(key) || []) update();
      }
    }
  }
  draw() {
    this.layouts = [];
    this.bound = new Map();
    const nav = el("nav");
    nav.setAttribute("aria-label", "Dashboard views");
    for (const view of this.doc.views) {
      const button = el("button", view.title);
      button.setAttribute("aria-pressed", String(view.id === this.view));
      button.onclick = () => {
        this.view = view.id;
        this.draw();
        this.host.querySelector('button[aria-pressed="true"]').focus();
      };
      nav.append(button);
    }
    const active = this.doc.views.find((v) => v.id === this.view);
    this.host.replaceChildren(
      el("h2", this.doc.title),
      nav,
      this.node(active.root),
    );
    this.resize(this.host.clientWidth);
  }
  resize(width) {
    this.width = width;
    const device = profile(width, this.contract.breakpoints);
    this.host.dataset.profile = device;
    for (const [element, node] of this.layouts || []) {
      const props = { ...node, ...node.responsive?.[device] };
      if (node.type === "grid")
        element.style.gridTemplateColumns = `repeat(${props.columns},minmax(0,1fr))`;
      else
        element.style.flexDirection =
          props.direction === "horizontal" ? "row" : "column";
      element.dataset.gap = props.gap || "medium";
    }
  }
  node(node) {
    if (node.type === "grid" || node.type === "stack") {
      const container = el("div");
      container.className = node.type;
      this.layouts.push([container, node]);
      container.append(...node.children.map((child) => this.node(child)));
      return container;
    }
    if (node.type === "text") return el("p", node.text);
    const card = el("label");
    card.className = "tile";
    const out = el("span");
    card.append(el("strong", node.label), out);
    let input,
      dragging = false,
      pending = false;
    const update = () => {
      const data = this.values[node.bindingId];
      const ready = data?.status === "ready";
      let value = "Unavailable";
      if (ready) {
        value =
          typeof data.value === "boolean"
            ? data.value
              ? "On"
              : "Off"
            : `${new Intl.NumberFormat(this.locale).format(data.value)} ${data.unit}`.trim();
      }
      out.textContent = pending ? "Sending…" : value;
      if (!input) return;
      input.disabled = !ready || pending;
      if (ready && !dragging) {
        if (node.type === "switch") input.checked = data.value;
        else input.value = data.value;
      }
    };
    if (node.type !== "value") {
      input = el("input");
      input.setAttribute("aria-label", node.label);
      if (node.type === "switch") {
        input.type = "checkbox";
        input.setAttribute("role", "switch");
      } else {
        input.type = "range";
        input.min = 0;
        input.max = 100;
        input.step = 1;
        input.onpointerdown = () => {
          dragging = true;
        };
        input.onpointercancel = () => {
          dragging = false;
          update();
        };
        input.onpointerup = () => {
          dragging = false;
        };
      }
      input.onchange = async () => {
        dragging = false;
        const value =
          node.type === "switch" ? input.checked : Number(input.value);
        if (this.preview) {
          this.announce(`Simulated · ${node.label} → ${value}`);
          update();
          return;
        }
        pending = true;
        update();
        try {
          await this.invoke(this.revision, node.actionId, value);
          this.announce("Command accepted.");
        } catch (err) {
          this.announce(
            err.message ||
              "Delivery unknown. Check live state before retrying.",
          );
        } finally {
          pending = false;
          update();
        }
      };
      card.append(input);
    }
    if (!this.bound.has(node.bindingId)) this.bound.set(node.bindingId, []);
    this.bound.get(node.bindingId).push(update);
    update();
    return card;
  }
}
