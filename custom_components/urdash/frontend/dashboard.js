import { StateMotion } from "./state-motion.js";
import { mountReading } from "./reading-position.js";
import { groupContent, plotOptions, recentSeries, powerReading } from "./region-structure.js";
import { calendarDays } from "./energy-board.js";
import { displayed, formatReadingLabel, tuneElement, tuneGroup } from "./tuning.js";
import { observeIcon } from "./icon-position.js";
import { playbackControl } from "./playback.js";
import { drawing, sizePage, measurePage } from "./page-design.js";
import {
  drawChart,
  drawVector,
  flowGraphic,
  meter,
  mountIcon,
  resolveWeather,
  styleLabel,
} from "./graphics.js";
import { bannerDate, energyTopology, energyValue, overviewList } from "./energy-board.js";
import { applyLayout } from "./layout.js";
import { stateText, translated } from "./dashboard-language.js";
import { applyPresentation, sizeReferenceBands, styleGeneratedCard } from "./dashboard-theme.js";
import { sceneArtwork } from "./scene-artwork.js";
import { renderWeatherCard } from "./weather-card.js";
import { renderWeatherForecast } from "./weather-layout.js";
import { appendControl, renderComposition, renderReading, updateRange } from "./dashboard-composition.js";
import { sculptedHeader, sculptedWeather } from "./sculpted-board.js";
import { sensorCard, sensorGreeting, sensorPageChrome } from "./sensor-history-board.js";
import { darkCard, darkOverviewToolbar, decorateDarkGroup } from "./dark-board.js";
import { utilitiesChrome, utilitiesRail } from "./utilities-board.js";
import { kioskHeader, kioskDetails } from "./kiosk-board.js";
import { wideBlockIcons, wideIcon, wideRoom, wideVolumeControl, wideWeather } from "./wide-weather-board.js";
import { bundledTileIcon, formatTileValue, mediaSymbols } from "./status-tiles.js";
import { greetingText, greetingWithName, nextRelative, observeReading, watchCountdown } from "./phase-two.js";
import { gaugeMaximum, renderDaily, renderUsage } from "./series-cards.js";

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

// Scale only the title text. The original font, responsive clamp, and any
// artwork in the heading keep their own layout and remain responsive.
function scaleTitle(heading, percent) {
  if (!heading || !percent || percent===100) return;
  for (const text of [...heading.childNodes]) {
    if (text.nodeType!==3 || !text.textContent.trim()) continue;
    const span=el("span",text.textContent);
    span.dataset.titleScale=String(percent);
    span.style.fontSize=percent+"%";
    span.style.lineHeight="1.16";
    span.style.overflowWrap="anywhere";
    text.replaceWith(span);
  }
}

export class Dashboard {
  constructor(
    host,
    contract,
    invoke,
    announce,
    preview,
    locale,
    fetchHistory,
    timeZone,
    fetchImage,
    requestDetails,
    nativeDetails,
  ) {
    Object.assign(this, {
      host,
      contract,
      invoke,
      announce,
      preview,
      locale,
      fetchHistory,
      timeZone,
      fetchImage,
      requestDetails,
      nativeDetails,
    });
    this.baseLocale = locale;
    this.width = 0;
    this.layouts = [];
    this.icons = [];
    this.animations = true;
    this.charts = [];
    this.selectedTabs = new Map();
    this.panelClosers = new Map();
    this.viewerListeners = new Set();
    this.previewDimmerLevels = new Map();
    this.viewerName = "";
    this.observer = new ResizeObserver(([entry]) =>
      this.resize(entry.contentRect.width),
    );
    this.observer.observe(host);
  }
  setViewerName(name) {
    const current = typeof name === "string" ? name.trim().slice(0, 160) : "";
    if (this.viewerName === current) return;
    this.viewerName = current;
    this.viewerListeners.forEach((update) => update());
  }
  watchGreeting(node, update) {
    if (node.viewerName) this.viewerListeners.add(update);
  }
  dispose() {
    this.observer.disconnect();
    this.clear();
  }
  text(label) {
    return translated(this.locale, label);
  }
  clear() {
    this.disposeIcons();
    applyPresentation(this.host, {});
    this.locale = this.baseLocale;
    this.host.removeAttribute("lang");
    this.host.removeAttribute("data-composed-view");
    this.host.removeAttribute("data-dashboard-layout");
    this.host.removeAttribute("data-weather-view");
    this.host.removeAttribute("data-content-fit");
    this.host.removeAttribute("data-equal-height");
    this.host.removeAttribute("data-packed-content");
    this.host.removeAttribute("data-composition-prototype");
    this.host.removeAttribute("data-edition");
    this.applySceneVisual(null);
    this.host.replaceChildren();
    this.revision = null;
    this.doc = null;
    this.labelSymbols = {};
    this.values = {};
    this.bound = new Map();
    this.layouts = [];
    this.selectedTabs.clear();
  }
  event(event) {
    if (event.kind === "motion") {
      this.animations = event.animations !== false && this.doc?.theme.stateMotion !== false;
      this.motion?.sync();
      this.host.toggleAttribute("data-scene-motion", this.sceneAnimated && this.animations);
      this.icons.forEach((icon) => icon.motionChanged());
      return;
    }
    if (event.kind === "snapshot") {
      const doc = event.document;
      this.animations = event.animations !== false && doc.theme?.stateMotion !== false;
      if (doc.schemaVersion !== this.contract.version) {
        this.clear();
        this.host.textContent = "Upgrade UrDash to open this version.";
        return;
      }
      const previous = this.revision === event.revisionId ? this.view : null;
      this.revision = event.revisionId;
      this.doc = doc;
      this.locale = doc.theme.locale ?? this.baseLocale;
      if (doc.theme.locale) this.host.lang = doc.theme.locale;
      else this.host.removeAttribute("lang");
      applyPresentation(this.host, doc.theme);
      this.labelSymbols = event.labelSymbols ?? {};
      this.values = event.values;
      this.controls = event.controls;
      this.host.style.setProperty(
        "--accent",
        doc.theme.accentColor || "#195e64",
      );
      this.host.toggleAttribute("data-energy-board", doc.theme.energyBoard === true);
      this.host.toggleAttribute("data-widget-board", doc.theme.widgetBoard === true);
      this.host.toggleAttribute("data-sculpted-board", doc.theme.sculptedBoard === true);
      this.host.toggleAttribute("data-sensor-history", doc.theme.sensorHistoryBoard === true);
      this.host.toggleAttribute("data-wide-weather", doc.theme.wideWeatherBoard === true);
      this.host.toggleAttribute("data-room-ev-kiosk", doc.theme.roomEVKiosk === true);
      this.host.toggleAttribute("data-dark-home-overview", doc.theme.darkHomeOverview === true);
      this.host.toggleAttribute("data-utilities-board", doc.theme.utilitiesBoard === true);
      this.host.dataset.density = doc.theme.density || "comfortable";
      this.host.dataset.colorScheme = doc.theme.colorScheme || "light";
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
  disposeIcons() {
    this.motion?.dispose();
    this.motion = null;
    this.areaObserver?.disconnect();
    this.areaObserver = null;
    if (this.measureFrame) globalThis.cancelAnimationFrame(this.measureFrame);
    this.measureFrame = null;
    this.icons.forEach((icon) => icon.dispose());
    this.icons = [];
    this.charts.forEach((dispose) => dispose());
    this.charts = [];
    this.panelClosers.clear();
    this.viewerListeners.clear();
    this.previewDimmerLevels.clear();
  }
  showView(id) {
    this.view = id;
    this.draw();
    this.host.querySelector('nav button[aria-pressed="true"]')?.focus();
  }
  applySceneVisual(art) {
    for (const name of ["motif", "shape", "type", "surface", "intensity", "anchor"]) {
      const attribute = "data-scene-" + name;
      if (art?.[name]) this.host.setAttribute(attribute, art[name]);
      else this.host.removeAttribute(attribute);
    }
    this.sceneAnimated = art?.motion === true;
    this.host.toggleAttribute("data-scene-motion", this.sceneAnimated && this.animations);
  }
  draw() {
    this.disposeIcons();
    if (this.doc.theme.stateMotion !== undefined)
      this.motion = new StateMotion(this.host, () => this.animations, this.doc.theme.switchEffect);
    this.layouts = [];
    this.bound = new Map();
    const nav = el("nav");
    this.paintIndex = 0;
    nav.setAttribute("aria-label", this.text("Dashboard views"));
    if (this.doc.theme.sculptedBoard) this.sculptedDock(nav);
    else for (const view of this.doc.views) {
      const button = el("button", view.title);
      button.setAttribute("aria-pressed", String(view.id === this.view));
      button.onclick = () => this.showView(view.id);
      nav.append(button);
    }
    const active = this.doc.views.find((v) => v.id === this.view);
    this.composed = Boolean(active.composition);
    this.composedGap = this.composed && active.root.cardGap;
    const presentation = this.doc.theme.presentation;
    this.contentFit = this.composed && !active.weather && !presentation?.reference
      && presentation?.defaults === "content-fit";
    this.host.toggleAttribute("data-content-fit", this.contentFit);
    this.host.toggleAttribute("data-equal-height", this.contentFit && presentation.equalHeight === true);
    const packContent = this.contentFit && presentation.equalHeight !== true;
    const prototype = this.contentFit ? active.composition?.prototype : null;
    const edition = active.composition?.edition;
    this.host.toggleAttribute("data-edition", Boolean(edition));
    this.host.toggleAttribute("data-packed-content", packContent && !prototype && !edition);
    const visual = prototype ? active.composition.visual : null;
    const animated = edition ? edition.page.motion !== "still" : visual?.motion === true;
    this.applySceneVisual(edition ? {motion:animated} : visual);
    if (prototype) this.host.dataset.compositionPrototype = prototype;
    else this.host.removeAttribute("data-composition-prototype");
    this.host.toggleAttribute("data-composed-view", this.composed);
    this.host.toggleAttribute("data-weather-view", Boolean(active.weather));
    if (active.composition?.layout && !active.weather) this.host.dataset.dashboardLayout = active.composition.layout;
    else this.host.removeAttribute("data-dashboard-layout");
    const shell = el("div");
    shell.className = "dashboard-shell";
    if (active.weather) {
      if (this.doc.views.length === 1) nav.firstElementChild?.remove();
      if (nav.childElementCount) shell.append(nav);
      const {card, painter} = renderWeatherCard(active, {
        read: (id) => this.values[id],
        bind: (id, update) => this.bind(id, update),
        adjusting: this.adjustingReading,
        register: (node, element) => {
          this.editNodes?.set(node.id, element);
          tuneElement(element,node);
          mountReading(this,element,node);
        },
        render: (node, layout) => layout && ["seriesDay", "chart"].includes(node.type)
          ? this.measurementCard(node, layout, active.weather.details) : this.node(node),
        icons: this.contract.bundledIcons ?? {},
        locale: this.locale,
        allowsMotion: () => this.animations,
        motion: this.motion,
        layered: this.doc.theme.presentation?.finish === "layered",
      });
      this.icons.push(painter);
      const weatherIds = new Set(Object.values(active.weather));
      const extras = active.root.children.filter((node) => !weatherIds.has(node.id));
      shell.append(card, ...extras.map((node) => this.node(node)));
      this.shell = shell;
      if (active.titleScale) scaleTitle(shell.querySelector(".composition-title, .weather-title"),active.titleScale);
      this.host.replaceChildren(shell);
      this.resize(this.host.clientWidth);
      return;
    }
    if (this.composed) {
      const {hero, body, page} = renderComposition(active, (node) => this.node(node), (label) => this.text(label), {
        read: (id) => this.values[id],
        bind: (id, update) => this.bind(id, update),
        layered: this.doc.theme.presentation?.finish === "layered",
        icons: this.contract.bundledIcons,
        reference: this.doc.theme.presentation?.reference,
        locale: this.locale,
        rhythm: this.contentFit ? presentation.rhythm ?? "tasks" : null,
        packContent, prototype, visual,
      });
      if (visual && !active.hideIllustration && !active.headerArt) {
        const canvas = sceneArtwork(visual, this.doc.theme);
        const useFeature = visual.anchor
          ? visual.anchor === "section"
          : ["register", "open-book", "soundwave", "terraces", "blueprint"].includes(visual.motif);
        const anchor = useFeature && body.querySelector(".composition-section") || hero;
        anchor.classList.add("scene-art-surface");
        canvas.dataset.slot = anchor === hero ? "lead" : "section";
        anchor.prepend(canvas);
      }
      if (page) {
        if (this.doc.views.length === 1) nav.firstElementChild?.remove();
        if (nav.childElementCount) shell.append(nav);
        shell.append(page);
        if (globalThis.requestAnimationFrame) {
          this.areaObserver = new ResizeObserver(() => {
            if (this.measureFrame) return;
            this.measureFrame = globalThis.requestAnimationFrame(() => {
              this.measureFrame = null;
              measurePage(page);
            });
          });
          for (const part of page.querySelectorAll(".edition-cell,.edition-panel,.edition-plate"))
            this.areaObserver.observe(part);
        }
      } else {
        if (active.hideTitle) {
          const heading = hero.querySelector(".composition-title");
          const wrap = heading?.parentElement;
          heading?.remove();
          if (wrap && wrap !== hero && !wrap.childElementCount) wrap.remove();
        }
        if (active.hideIllustration || active.headerArt) {
          hero.querySelector(".dashboard-scene-frame")?.remove();
          if (!active.hideIllustration) {
            const dark = this.doc.theme.colorScheme === "dark";
            const primary = this.doc.theme.accentColor;
            const image = drawing(active.headerArt.banner, "banner", {
              primary, secondary:presentation?.secondaryColor ?? primary, highlight:"#ffd67e",
              base:dark?"#161b30":"#faf8f5", end:primary, ink:dark?"#fff":"#161b30", paper:dark?"#29304b":"#fff",
            });
            Object.assign(image.style,{display:"block", width:"100%", height:"clamp(88px,22cqi,180px)", gridColumn:"1/-1"});
            hero.append(image);
          }
        }
        if (hero.childElementCount || !(active.hideTitle || active.hideIllustration)) shell.append(hero);
        if (nav.childElementCount > 1) shell.append(nav);
        shell.append(body);
      }
      this.shell = shell;
      if (active.titleScale) scaleTitle(shell.querySelector(".composition-title, .weather-title"),active.titleScale);
      this.host.replaceChildren(shell);
      this.resize(this.host.clientWidth);
      return;
    }
    const content = this.node(active.root);
    content.classList.add("dashboard-content");
    if (this.doc.theme.navigationClock) {
      const clock = this.createNode({ type: "clock", display: "time", label: "Time" });
      clock.classList.add("dashboard-clock");
      shell.append(clock);
    }
    shell.append(nav, content);
    if (this.doc.theme.sensorHistoryBoard)
      shell.append(sensorPageChrome(nav, this.locale, this.timeZone, (dispose) => this.charts.push(dispose)));
    if (this.doc.theme.sculptedCredit) {
      const credit = el("p", this.doc.theme.sculptedCredit);
      credit.className = "sculpted-credit";
      shell.append(credit);
    }
    this.shell = shell;
    if (this.doc.hideTitle) this.host.replaceChildren(shell);
    else {
      const title=el("h2",this.doc.title);
      scaleTitle(title,this.doc.titleScale);
      this.host.replaceChildren(title,shell);
    }
    this.resize(this.host.clientWidth);
  }
  sculptedDock(nav) {
    for (const [icon, label, viewId] of [
      ["telephone", "Phone", null], ["mail", "Mail", null],
      ["profile", "Overview", "overview"], ["messages", "Forecast", "forecast"],
      ["settings", "System settings", null],
    ]) {
      const button = el("button");
      button.type = "button";
      button.dataset.dockIcon = icon;
      button.setAttribute("aria-label", label);
      button.append(bundledTileIcon(icon));
      if (this.doc.views.some(({ id }) => id === viewId)) {
        button.setAttribute("aria-pressed", String(viewId === this.view));
        button.onclick = () => this.showView(viewId);
      } else {
        button.disabled = true;
        button.title = viewId ? "No approved forecast" : "No Home Assistant operation";
      }
      nav.append(button);
    }
  }
  resize(width) {
    this.width = width;
    const device = profile(width, this.contract.breakpoints);
    this.host.dataset.profile = device;
    sizeReferenceBands(this.host, this.doc?.theme.presentation?.reference, device);
    tuneGroup(this.shell,this.composedGap,device === "phone");
    if (this.host.hasAttribute("data-edition")) sizePage(this.shell?.querySelector(".edition"),width);
    if (this.shell)
      this.shell.dataset.navigation =
        this.doc?.theme.navigation?.[device] || "bar";
    for (const [element, node] of this.layouts)
      applyLayout(element, node, device);
  }
  node(node, parentAppearance, powerUnit) {
    const element = this.createNode(node, parentAppearance, powerUnit);
    styleGeneratedCard(element, node, this.doc.theme.presentation, () => this.paintIndex++);
    tuneElement(element, node);
    mountReading(this,element,node);
    if (node.hideReading) {
      const updateVisibility=()=>{
        // Keep missing/permission messages visible and leave the binding live.
        element.toggleAttribute("data-reading-hidden",this.values[node.bindingId]?.status==="ready");
      };
      this.bind(node.bindingId,updateVisibility);
      updateVisibility();
    }
    this.editNodes?.set(node.id, element);
    const heading = node.labelMode && element.querySelector(":scope > strong,:scope > h3");
    if (heading) formatReadingLabel(heading,node.labelMode,node.readingLabel ?? node.label);
    const symbol = node.readingIcon ?? node.bundledIcon ?? (node.labelMode ? this.labelSymbols[node.bindingId] ?? "statusGrid" : null);
    const icons = Object.hasOwn(mediaSymbols, symbol) ? mediaSymbols : this.contract.bundledIcons ?? {};
    if ((node.labelMode ? node.labelMode!=="text" : !node.hideIcon) && symbol && Object.hasOwn(icons, symbol)) {
      const icon = bundledTileIcon(symbol, icons[symbol]);
      icon.classList.add("bundled-node-icon");
      const label = element.firstElementChild;
      const target = heading || (label?.matches("strong, h3") ? label : element);
      if (this.composed) {
        const base = el("span");
        base.className = "composition-icon";
        base.setAttribute("aria-hidden", "true");
        base.dataset.iconCategory = icons[symbol].category;
        base.append(icon);
        const switchInfo = element.querySelector(":scope > .composition-switch-info");
        const compactReading = !node.labelMode && node.type === "value"
          && (this.contentFit || this.doc.theme.presentation?.reference?.arrangement === "bands");
        (switchInfo ?? (compactReading ? element : target)).prepend(base);
      } else target.prepend(icon);
      if ((node.iconOffset || node.iconScale) && node.id !== this.adjustingIcon)
        this.charts.push(observeIcon(element, icon, node));
    }
    if (
      ["grid", "stack", "layer"].includes(node.type) ||
      node.placement ||
      node.surface ||
      node.responsive
    )
      this.layouts.push([element, node]);
    return element;
  }
  createNode(node, parentAppearance, powerUnit) {
    if (["grid", "stack", "layer"].includes(node.type)) {
      const container = el("div");
      container.className = node.type;
      if (node.appearance) container.dataset.appearance = node.appearance;
      if (node.appearance === "environmentReadouts")
        container.classList.add("environment-readouts");
      if (node.backdrop) {
        const background = this.image({
          ...node.backdrop,
          decorative: true,
          fit: "cover",
        });
        background.classList.add("layer-backdrop");
        container.classList.add("layer-with-backdrop");
        container.append(background);
      }
      if (node.onlyActive || node.rowLimit || node.roomSort || node.foldBrightness || node.displayPower || node.visibleReadings)
        groupContent(this,node,container,displayed(node));
      else container.append(...displayed(node).map((child) => this.node(child, node.appearance)));
      if (wideBlockIcons[node.appearance]) container.prepend(wideIcon(wideBlockIcons[node.appearance]));
      if (node.appearance === "darkGroup") decorateDarkGroup(container);
      if (node.appearance === "utilitiesBoard") {
        utilitiesChrome(container, this.timeZone, (dispose) => this.charts.push(dispose));
      }
      if (node.appearance === "sculptedTransport") {
        const play = container.querySelector('[data-control-icon="play"]');
        const pause = container.querySelector('[data-control-icon="pause"]');
        const update = () => {
          const data = this.values[node.bindingId];
          const playing = data?.status === "ready" && data.value === "playing";
          const show = playing ? pause : play, hide = playing ? play : pause;
          if (!show || !hide) return;
          const focused = document.activeElement === hide;
          show.hidden = false;
          hide.hidden = true;
          if (focused) show.focus();
        };
        if (node.bindingId) this.bind(node.bindingId, update);
        update();
      }
      return container;
    }
    if (node.type === "text") {
      const text = el(
        node.headingLevel ? "h" + node.headingLevel : "p",
        this.composed ? this.text(node.text) : node.text,
      );
      if (node.role) text.dataset.textRole = node.role;
      return styleLabel(text, node.typography);
    }
    if (node.type === "darkCard") {
      const toggle = node.bindingId && node.actionId;
      const equipment = node.utilityCard?.style === "equipment";
      const card = toggle ? this.switchTile({ ...node, switchTile: {
        icon: node.icon,
        ...(equipment ? { onText: "AN", offText: "AUS" } : {}),
      } })
        : el(node.actionId ? "button" : "article");
      if (toggle) {
        const caption = card.querySelector("span");
        caption.className = equipment ? "utility-switch-state" : "dark-card-visually-hidden";
        card.replaceChildren(caption);
      } else if (node.actionId) {
        card.type = "button";
        const enabled = this.controls?.[node.actionId]?.enabled;
        card.disabled = !enabled;
        card.onclick = async () => {
          if (card.disabled) return;
          card.disabled = true;
          try {
            await this.send(node, null);
          } finally {
            card.disabled = !enabled;
          }
        };
      }
      return darkCard(card, node, this.locale, this.timeZone, (id) => this.values[id],
        (id, update) => this.bind(id, update), (dispose) => this.charts.push(dispose),
        () => this.viewerName, (update) => this.watchGreeting(node, update));
    }
    if (node.type === "kioskHeader")
      return kioskHeader(node, this.timeZone, (id) => this.values[id], (id, update) => this.bind(id, update), (dispose) => this.charts.push(dispose));
    if (node.type === "kioskGlyph") return bundledTileIcon(node.icon);
    if (node.type === "wideWeather") {
      const revision = this.revision;
      return wideWeather(node, this.locale, this.timeZone, (id) => this.values[id], (id, update) => this.bind(id, update),
        (id) => this.fetchHistory(revision, id), (dispose) => this.charts.push(dispose));
    }
    if (node.type === "wideRoom")
      return wideRoom(node, this.locale, (id) => this.values[id], (id, update) => this.bind(id, update));
    if (node.type === "sensorGreeting")
      return sensorGreeting(node, this.locale, this.timeZone, (id) => this.values[id],
        (id, update) => this.bind(id, update), (dispose) => this.charts.push(dispose),
        () => this.viewerName, (update) => this.watchGreeting(node, update));
    if (node.type === "sculptedHeader")
      return sculptedHeader(this.locale, this.timeZone, (dispose) => this.charts.push(dispose));
    if (node.type === "sculptedWeather") {
      const revision = this.revision;
      return sculptedWeather(node, (update) => this.bind(node.bindingId, update),
        () => this.values[node.bindingId], (id) => this.fetchHistory(revision, id),
        this.timeZone, (dispose) => this.charts.push(dispose));
    }
    if (node.type === "widgetHeading") {
      const row = el("div"), aside = el("span");
      row.className = "widget-heading";
      row.append(bundledTileIcon(node.icon), el("h3", node.label), aside);
      if (node.bindingId) {
        const update = () => {
          const data = this.values[node.bindingId];
          row.dataset.online = data?.status === "ready" && data.value ? "true" : "false";
          aside.textContent = data?.status === "ready" ? (data.value ? node.aside : "OFFLINE") : "—";
        };
        this.bind(node.bindingId, update);
        update();
      } else aside.textContent = node.aside;
      return row;
    }
    if (node.type === "boardAvatar") {
      const avatar = el("span");
      avatar.className = "board-avatar";
      avatar.append(bundledTileIcon("avatar"));
      return avatar;
    }
    if (node.type === "overviewList") {
      const { list, update } = overviewList(node, (id) => this.values[id], this.timeZone, () => new Date());
      for (const item of node.items) this.bind(item.bindingId, update);
      if (node.display === "countdown") {
        const timer = setInterval(update, 15000);
        this.charts.push(() => clearInterval(timer));
      }
      update();
      return list;
    }
    if (node.type === "clock" && node.banner) {
      const wrap = el("div"), time = el("time"), date = el("span");
      wrap.className = "board-clock";
      const hourFormat = new Intl.DateTimeFormat("nl-NL", {
        hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: this.timeZone,
      });
      const update = () => {
        const now = new Date();
        time.dateTime = now.toISOString();
        time.textContent = hourFormat.format(now);
        date.textContent = bannerDate(now, this.timeZone);
      };
      update();
      const timer = setInterval(update, 15000);
      this.charts.push(() => clearInterval(timer));
      wrap.append(time, date);
      return wrap;
    }
    if (node.type === "clock") {
      const time = el("time");
      time.className = "tile";
      time.setAttribute("aria-label", node.label);
      const format = new Intl.DateTimeFormat(this.locale, {
        ...(node.display === "date"
          ? { dateStyle: "full" }
          : { timeStyle: "short" }),
        timeZone: this.timeZone,
      });
      const clockText = document.createTextNode("");
      if (node.largeClock) {
        time.dataset.largeClock = "";
        const caption = el("span", node.label);
        caption.className = "clock-label";
        time.append(caption);
      }
      time.append(clockText);
      const hours = new Intl.DateTimeFormat("en-GB", {
        hour: "2-digit",
        hourCycle: "h23",
        timeZone: this.timeZone,
      });
      const update = () => {
        const now = new Date();
        time.dateTime = now.toISOString();
        if (node.display === "greeting") {
          const hour = Number(hours.format(now));
          clockText.textContent = node.viewerName
            ? greetingWithName(greetingText(now, this.locale, this.timeZone), this.viewerName, this.locale)
            : hour < 12
              ? "Good morning"
              : hour < 18
                ? "Good afternoon"
                : "Good evening";
        } else clockText.textContent = format.format(now);
        if (node.largeClock) time.setAttribute("aria-label", [node.label, clockText.textContent].join(" "));
      };
      update();
      this.watchGreeting(node, update);
      const clock = setInterval(update, 15000);
      this.charts.push(() => clearInterval(clock));
      return time;
    }
    if (node.type === "tabs" || node.type === "floorPlan") return this.tabs(node);
    if (node.type === "image") return this.image(node);
    if (node.type === "details") return this.details(node);
    if (node.calendarCountdown) return this.calendarCountdown(node);
    if (node.type === "seriesDay" || node.type === "periodUsage") return this.measurementCard(node);
    if (node.type === "flow" && node.appearance === "energyTopology") {
      const tile = el("div");
      tile.className = "board-topology";
      tile.append(...energyTopology(node, (id, update) => this.bind(id, update), (id) => this.values[id]));
      return tile;
    }
    if (node.type === "flow") {
      const tile = el("section");
      tile.className = "tile";
      tile.append(el("h3", node.label));
      const edgeUpdates = flowGraphic(tile, node, this.locale);
      for (const vertex of node.vertices) {
        for (const slot of vertex.readings ?? []) {
          const item = el("li");
          const update = () => {
            item.textContent = vertex.label + " · " + slot.label + " · " +
              energyValue(this.values[slot.bindingId], slot, true);
          };
          if (slot.bindingId) this.bind(slot.bindingId, update);
          update();
          tile.querySelector("ul").append(item);
        }
      }
      node.connections.forEach((edge, index) => {
        const update = () => edgeUpdates[index](this.values[edge.bindingId]);
        if (edge.bindingId) this.bind(edge.bindingId, update);
        update();
      });
      return tile;
    }
    if (node.type === "chart") {
      const tile = el("section"),
        graph = el("div");
      tile.className = "tile";
      node=plotOptions(node);
      const referenceAxes = node.axisLabels && this.doc.theme.energyBoard;
      if (referenceAxes) tile.classList.add("board-history");
      if (node.darkHours) tile.classList.add("dark-hourly-chart");
      if (node.widgetChart) tile.dataset.widgetChart = node.widgetChart.display;
      const heading = styleLabel(el("h3", node.label), node.typography);
      tile.append(heading);
      let showExtrema;
      if (node.sensorCard) {
        tile.classList.add("sensor-history-card");
        graph.className = "sensor-history-chart";
        showExtrema = sensorCard(tile, heading, node.sensorCard, this.locale, this.timeZone,
          (id) => this.values[id], (id, update) => this.bind(id, update));
        showExtrema({});
      }
      // A chart without explicit point labels still needs a real data handle.
      const latest = this.adjustingReading === node.id || node.readingOffset || node.readingScale
        ? el("span", "—") : null;
      if (latest) {
        latest.className="chart-live";
        tile.append(latest);
      }
      tile.append(graph);
      const revision = this.revision;
      let open = true;
      let series, width;
      const reference = this.doc.theme.presentation?.reference;
      const featured = this.doc.views.find(view => view.id === this.view)?.composition?.featureId === node.id;
      const compactBars = reference?.arrangement === "bands" && featured;
      const timeOnly = compactBars && node.shape === "bars" && reference.barAxes === "time";
      if (timeOnly) graph.classList.add("reference-plot-time");
      const render = (resizeOnly = false) => {
        if (latest && !resizeOnly) {
          const point=series?.status==="ready" ? series.points?.findLast(p=>Number.isFinite(p.value)) : null;
          latest.textContent=point ? new Intl.NumberFormat(this.locale).format(point.value)+(series.unit?" "+series.unit:"") : "—";
          latest.setAttribute("aria-label",(this.locale==="zh-Hant"?"最新讀值":"Latest")+" · "+latest.textContent);
        }
        if (showExtrema && !resizeOnly) showExtrema(series);
        drawChart(graph, node, series, referenceAxes ? "nl-NL" : this.locale, this.doc.assets, {
          width, resizeOnly, composed: this.composed, compactBars, timeOnly, barColors: reference?.barColors,
          contentFit: this.contentFit || node.plotAxes==="hidden", featured,
        });
      };
      const annotationObserver = node.annotations?.length || node.darkHours || this.composed
        ? new ResizeObserver(([entry]) => {
            const next = Math.round(entry.contentRect.width);
            if (!open || next <= 0 || width === next) return;
            width = next;
            if (series) render(true);
          })
        : null;
      annotationObserver?.observe(graph);
      const data = observeReading(
        // Invalidate in-flight history before a revoked binding can repaint a
        // previously authorized chart or its manually positioned latest value.
        () => this.values[node.bindingId]?.status !== "unavailable",
        () => this.fetchHistory(revision, node.bindingId),
        (result) => { series = recentSeries(result,node.plotHours); render(); },
        this.timeZone,
      );
      this.bind(node.bindingId, data.refresh);
      this.charts.push(() => {
        open = false;
        annotationObserver?.disconnect();
        data.dispose();
      });
      drawChart(graph, node, { status: "loading" }, this.locale);
      void data.refresh();
      return tile;
    }
    if (node.type === "icon") {
      if (this.contentFit && node.bindingId && !node.variants?.length && !node.assetId) {
        if (node.readingKind === "camera_state") {
          const tile = this.details(node);
          tile.dataset.generatedCard = "details";
          return tile;
        }
        if (node.readingKind === "condition") {
          const tile = el("section"), heading = el("strong", node.label), condition = el("span");
          tile.className = "tile condition-summary";
          tile.dataset.generatedCard = "value";
          const host = el("span");
          host.className = "composition-icon";
          host.dataset.iconCategory = "weather";
          host.setAttribute("aria-hidden", "true");
          const icon = mountIcon(host, {...node, decorative: true}, this.doc.assets ?? {},
            () => this.animations, {locale: this.locale, icons: this.contract.bundledIcons});
          this.icons.push(icon);
          const update = () => {
            const reading = this.values[node.bindingId];
            icon.update(reading);
            condition.textContent = reading?.status === "ready"
              ? stateText(this.locale, "condition", reading.value) : this.text("Unavailable");
          };
          this.bind(node.bindingId, update);
          update();
          tile.append(host, heading, condition);
          return tile;
        }
      }
      const host = el("span");
      host.className = "dashboard-icon";
      const icon = mountIcon(
        host,
        node,
        this.doc.assets || {},
        () => this.animations,
        {locale: this.locale, icons: this.doc.theme.presentation && this.contract.bundledIcons},
      );
      this.icons.push(icon);
      let selected;
      const update = () => {
        if (!selected) icon.update(this.values[node.bindingId]);
      };
      if (node.bindingId) this.bind(node.bindingId, update);
      update();
      if (!this.preview || !node.variants?.length) return host;
      const preview = el("div");
      const input = el("select");
      input.setAttribute(
        "aria-label",
        `${node.label || "Weather"} artwork preview`,
      );
      const live = el("option", this.text("Live weather"));
      live.value = "";
      input.append(live);
      node.variants.forEach((variant, index) => {
        const weather = resolveWeather(node, {
          status: "ready",
          value: variant.condition,
          phase: variant.phase,
        }, this.locale);
        const option = el(
          "option",
          [weather.label, variant.phase].filter(Boolean).join(" · "),
        );
        option.value = String(index);
        input.append(option);
      });
      input.onchange = () => {
        const variant =
          input.value === "" ? null : node.variants[Number(input.value)];
        selected = variant;
        if (variant) icon.showVariant(variant);
        else update();
      };
      preview.append(host, input);
      return preview;
    }
    if (node.playback) return playbackControl(this, node);
    if (node.type === "button") {
      const button = el("button", node.controlIcon || node.kioskActionIcon ? undefined : node.label);
      if (node.controlIcon) {
        button.dataset.controlIcon = node.controlIcon;
        button.setAttribute("aria-label", node.label);
        button.append(bundledTileIcon(node.controlIcon));
      }
      if (node.kioskActionIcon) {
        button.dataset.kioskActionIcon = node.kioskActionIcon;
        button.setAttribute("aria-label", node.label);
        button.append(bundledTileIcon(node.kioskActionIcon));
      }
      if (node.kioskPill) {
        button.dataset.kioskPill = node.kioskPill;
        if (node.kioskPill !== "plain") button.prepend(bundledTileIcon(node.kioskPill));
      }
      if (node.shape) button.dataset.shape = node.shape;
      if (node.disabledReason) {
        const disabled = el("div");
        button.disabled = true;
        if (node.controlIcon || parentAppearance?.startsWith("kiosk")) {
          button.title = node.disabledReason;
          return button;
        }
        disabled.append(button, el("p", node.disabledReason));
        return disabled;
      }
      if (node.viewId) {
        button.onclick = () => this.showView(node.viewId);
      } else {
        button.disabled = !this.controls?.[node.actionId]?.enabled;
        button.onclick = async () => {
          button.disabled = true;
          button.setAttribute("aria-busy", "true");
          try {
            await this.send(node, null);
          } finally {
            button.disabled = false;
            button.removeAttribute("aria-busy");
          }
        };
      }
      return button;
    }
    if (node.widgetMetric) return this.widgetMetric(node);
    if (node.energyReading || node.door) {
      const card = el("div"), value = el("span"), label = el("span", node.label);
      card.className = node.door ? "board-door" : "board-metric";
      value.className = node.door ? "board-a11y" : "board-metric-value";
      card.append(bundledTileIcon(node.door ? "door" : node.energyReading.icon), label, value);
      const update = () => {
        const data = this.values[node.bindingId];
        if (node.door) {
          card.dataset.state = data?.status !== "ready" ? "unavailable" : data.value ? "open" : "closed";
          value.textContent = { open: "Open", closed: "Gesloten", unavailable: "Niet beschikbaar" }[card.dataset.state];
        } else value.textContent = energyValue(data, node.energyReading);
      };
      this.bind(node.bindingId, update);
      update();
      return card;
    }
    if (node.readout) return this.readout(node);
    if (node.switchTile) return this.switchTile(node, parentAppearance);
    if (node.stepButtons || node.kioskSteps) return this.relativeControl(node);
    const dimmer = Boolean(node.dimmerPowerId);
    const card = el(
      node.type === "value" || node.type === "meter" || dimmer ? "div" : "label",
    );
    card.className = "tile";
    const out = el("span");
    out.className = "reading-value";
    const heading = styleLabel(el("strong", node.label), node.typography);
    card.append(heading, out);
    let pillIcon;
    if (node.kioskPill) {
      card.dataset.kioskPill = node.kioskPill;
      if (node.kioskPill !== "plain") {
        pillIcon = bundledTileIcon(node.kioskPill);
        card.prepend(pillIcon);
      }
    }
    if (node.kioskSpeedId) card.dataset.kioskSpeedReadout = "";
    if (node.kioskNumber?.icon) card.prepend(bundledTileIcon(node.kioskNumber.icon));
    if (node.sculptedTemperature) card.dataset.sculptedTemperature = "";
    if (node.historyLevel) card.dataset.historyLevel = "";
    if (node.sculptedLevel) {
      card.dataset.sculptedLevel = node.sculptedLevel;
      if (node.sculptedLevel === "speaker") card.append(bundledTileIcon("speaker"));
    }
    const showFraction = node.type === "meter" ? meter(card, node) : null;
    if (showFraction && parentAppearance === "utilitiesWaterGauge") {
      const drop = bundledTileIcon("water");
      drop.classList.add("utilities-water-drop");
      card.append(drop);
    }
    const stateArt = node.stateStyle && el("span");
    let currentAsset;
    if (stateArt) {
      stateArt.className = "state-art";
      stateArt.setAttribute("aria-hidden", "true");
      card.append(stateArt);
    }
    const limits = this.controls?.[node.actionId];
    const slider = node.type === "slider";
    const volume = parentAppearance === "wideMediaControls" && wideVolumeControl(card, slider);
    const compactHumidity = parentAppearance === "wideBathroom";
    const powerButton = node.dimmerToggleId ? el("button", "Power") : null;
    const transition = this.motion?.watch(node.stateEffect, card, out, node.type === "switch");
    const powerTransition = powerButton
      ? this.motion?.watch("light", powerButton, powerButton, true) : null;
    let dimmerTimeout, toggleBusy = false;
    if (dimmer && !node.historyLevel) card.classList.add("dimmer-row");
    if (powerButton) {
      powerButton.type = "button";
      powerButton.setAttribute("role", "switch");
      powerButton.setAttribute("aria-label", node.label.replace(/ brightness$/, "") + " power");
      card.append(powerButton);
    }
    if (dimmer) this.charts.push(() => clearTimeout(dimmerTimeout));
    let input,
      dragging = false,
      pending = false,
      sliderValue = null,
      simulatedSwitch = null;
    const update = () => {
      const data = powerReading(this.values[node.bindingId],powerUnit);
      const power = this.values[node.dimmerPowerId];
      const knownPower = power?.status === "ready" && typeof power.value === "boolean";
      const pairedLevel = this.previewDimmerLevels.get(node.dimmerPowerId);
      const chosenLevel = sliderValue ?? pairedLevel;
      const shownPower = this.preview && chosenLevel !== undefined ? chosenLevel > 0 : power?.value;
      const liveOff = dimmer && knownPower && shownPower === false
        && (chosenLevel === undefined || this.preview && chosenLevel === 0);
      const ready = dimmer
        ? knownPower && (shownPower === false || data?.status === "ready" || this.preview && chosenLevel !== undefined)
        : data?.status === "ready";
      const displayed = liveOff ? 0 : chosenLevel ?? simulatedSwitch ?? data?.value;
      card.toggleAttribute("data-reading-unavailable", this.composed && !ready);
      if (this.composed) card.toggleAttribute("data-reading-active", ready && displayed === true);
      let value = this.text("Unavailable");
      if (ready) {
        value =
          typeof displayed === "number"
              ? `${new Intl.NumberFormat(this.locale).format(displayed)} ${data.unit}`.trim()
              : stateText(this.locale, node.stateFormat, displayed);
      }
      if (["door", "window", "lock", "moisture"].includes(node.stateFormat)) {
        const alert = ready && displayed === true;
        card.toggleAttribute("data-alert", alert);
        if (alert) card.dataset.alertLevel = node.stateFormat === "moisture" ? "critical" : "caution";
        else delete card.dataset.alertLevel;
      }
      if (ready && showFraction && data.parts) {
        const format = new Intl.NumberFormat(this.locale);
        value = data.parts.map((number) => format.format(number)).join("/");
      }
      if (stateArt) {
        const state = ready
          ? (node.stateStyle.rules.findLast((rule) =>
              typeof data.value === "number"
                ? data.value >= rule.atLeast
                : data.value === rule.equals,
            ) ?? node.stateStyle.default)
          : null;
        if (state?.text)
          value =
            typeof data.value === "number"
              ? `${value} · ${state.text}`
              : state.text;
        card.style.setProperty("--state-fill", state?.fill ?? "");
        if (currentAsset !== state?.assetId) {
          currentAsset = state?.assetId;
          stateArt.replaceChildren();
          if (currentAsset)
            stateArt.append(drawVector(this.doc.assets[currentAsset]).drawing);
        }
      }
      if (showFraction) {
        const max = gaugeMaximum(node, data, (id) => this.values[id], this.contract.measurementUnits ?? []);
        const fraction = ready && max !== null ? (data.value - node.min) / (max - node.min) : 0;
        card.toggleAttribute("data-scale-unavailable", node.fullScale !== undefined && max === null);
        if (node.fullScale && ready && max === null) value += " · " + this.text("Scale unavailable");
        else if (node.fullScale && ready && data.value > max) value += " · " + this.text("Above scale");
        showFraction(Math.max(0, Math.min(1, fraction)));
      }
      if (node.kioskNumber) value = ready && Number.isFinite(displayed)
        ? formatTileValue(data, "de-DE", { digits: node.kioskNumber.digits ?? 0, compactUnit: node.kioskNumber.compact }) : "—";
      if (parentAppearance === "kioskEquipmentReadout" && ready && typeof displayed === "boolean") {
        const speed = this.values[node.kioskSpeedId];
        value = displayed ? "Ein" : "Aus";
        if (displayed && speed?.status === "ready") value += " · " + speed.value;
      }
      if (node.kioskPill && typeof data?.value === "boolean") {
        const locked = node.kioskPill === "lock" && !data.value;
        value = ready ? data.value ? "Offen" : "Geschlossen" : "Nicht verfügbar";
        if (node.kioskPill === "lock") {
          const name = ready && !locked ? "lockOpen" : "lock";
          if (pillIcon.dataset.icon !== name) {
            const icon = bundledTileIcon(name);
            pillIcon.replaceWith(icon);
            pillIcon = icon;
          }
        }
      }
      if (node.kioskPill) card.title = node.label + " · " + value;
      if (dimmer) {
        value = !ready ? this.text("Unavailable") : liveOff ? this.text("Off") : Number.isFinite(displayed) ? displayed + "%" : this.text("Unavailable");
        card.style.setProperty("--dimmer-level", ready && Number.isFinite(displayed) ? displayed + "%" : "0%");
        if (powerButton) {
          powerButton.setAttribute("aria-checked", String(knownPower && shownPower === true));
          powerTransition?.(knownPower ? shownPower : null);
          const canToggle = knownPower && this.controls?.[node.dimmerToggleId]?.enabled === true;
          if (powerTransition) powerButton.setAttribute("aria-busy", String(canToggle && (toggleBusy || pending)));
          powerButton.disabled = !canToggle || toggleBusy || pending;
        }
      }
      if (ready && Number.isSafeInteger(data?.matches)) {
        value = data.matches === 0 ? this.text("No matches") : data.value
          + (data.area ? " · " + data.area : "")
          + (data.matches > 1 ? " · +" + (data.matches - 1) + " more" : "");
      }
      if (node.sculptedTemperature && ready)
        value = formatTileValue(data, this.locale, { digits: 0, unit: "°", compactUnit: true });
      if (node.sculptedLevel) {
        const min = Number(input?.min ?? 0), max = Number(input?.max ?? 100);
        const fill = ready ? Math.max(0, Math.min(1, (displayed - min) / (max - min))) : 0;
        card.style.setProperty("--sculpted-level", String(fill));
        if (ready) value = `${displayed}%`;
        card.toggleAttribute("data-level-available", ready);
      }
      if (node.historyLevel) {
        const normalized = ready ? Math.max(0, Math.min(100, displayed)) : 0;
        card.style.setProperty("--history-level", normalized + "%");
        card.toggleAttribute("data-level-edit", sliderValue !== null);
        card.toggleAttribute("data-level-available", ready);
      }
      if (ready && chosenLevel !== undefined && !dragging) {
        const status = this.preview
          ? "Simulated"
          : pending
            ? "Sending…"
            : "Waiting for live state…";
        value += " · " + this.text(status);
      }
      if (simulatedSwitch !== null && ready) value += " · " + this.text("Simulated");
      const text = node.sculptedLevel && ready ? displayed + "%"
        : pending && !slider && !card.hasAttribute("data-switch-state") ? this.text("Sending…") : value;
      if (this.composed && ready && Number.isFinite(displayed)) {
        const number = new Intl.NumberFormat(this.locale).format(displayed);
        const unit = dimmer ? "%" : data.unit ? " " + data.unit : "";
        renderReading(out, text, number, unit);
      } else out.textContent = text;
      if (compactHumidity && ready && data.unit === "%" && Number.isFinite(displayed)) {
        out.replaceChildren(new Intl.NumberFormat(this.locale).format(displayed), el("small", "%"));
      }
      if (volume) {
        const text = ready && Number.isFinite(displayed)
          ? new Intl.NumberFormat(this.locale).format(displayed) + "%" : "—";
        volume.output.textContent = text;
        volume.action.setAttribute("aria-label", text === "—" ? "Volume unavailable" : "Volume " + text);
      }
      if (!input) {
        transition?.(ready ? displayed : null);
        return;
      }
      if (node.sculptedLevel || node.historyLevel || dimmer) input.setAttribute("aria-valuetext", value);
      input.disabled =
        !ready || (pending && !slider) || limits?.enabled === false
        || (dimmer && (limits?.enabled !== true || toggleBusy));
      if (ready && !dragging) {
        if (node.type === "switch") input.checked = displayed;
        else input.value = displayed;
      }
      if (this.composed && !ready) {
        if (node.type === "switch") input.checked = false;
        if (slider) input.value = input.min;
      }
      // Keep the last confirmed presentation until HA reports the new state.
      if (node.type === "switch" && this.motion)
        input.setAttribute("aria-busy", String(pending && ready));
      if (slider && (this.composed || powerTransition) && !this.motion?.levels.has(input))
        updateRange(input);
      transition?.(ready ? displayed : null, dragging);
    };
    if (["switch", "slider", "select"].includes(node.type)) {
      input = el(node.type === "select" ? "select" : "input");
      input.setAttribute("aria-label", node.label);
      if (node.type === "switch") {
        input.type = "checkbox";
        input.setAttribute("role", "switch");
      } else if (node.type === "select") {
        for (const choice of limits?.options || []) {
          const option = el("option", stateText(this.locale, node.stateFormat, choice));
          option.value = choice;
          input.append(option);
        }
      } else {
        input.type = "range";
        input.min = limits?.min ?? 0;
        input.max = limits?.max ?? 100;
        input.step = limits?.step ?? 1;
        if (node.orientation === "vertical") {
          input.className = "slider-vertical";
          input.setAttribute("aria-orientation", "vertical");
          input.onkeydown = (event) => {
            if (!["ArrowUp", "ArrowDown", "Home", "End"].includes(event.key))
              return;
            event.preventDefault();
            if (input.disabled || pending) return;
            const previous = input.value;
            if (event.key === "Home") input.value = input.min;
            if (event.key === "End") input.value = input.max;
            if (event.key === "ArrowUp" || event.key === "ArrowDown") {
              const direction = event.key === "ArrowUp" ? 1 : -1;
              const next = Number(previous) + direction * Number(input.step);
              input.value = Math.max(
                Number(input.min),
                Math.min(Number(input.max), Number(next.toPrecision(12))),
              );
            }
            if (input.value !== previous) void input.onchange();
          };
        }
        input.oninput = () => {
          if (!pending && !input.disabled) sliderValue = Number(input.value);
          update();
        };
        input.onpointerdown = (event) => {
          if (pending) {
            event.preventDefault();
            return;
          }
          dragging = true;
        };
        input.onpointercancel = () => {
          if (!dragging) return;
          dragging = false;
          sliderValue = null;
          update();
        };
        input.onpointerup = () => {
          dragging = false;
          if (sliderValue === null) update();
        };
      }
      input.onchange = async () => {
        dragging = false;
        if (pending || input.disabled) {
          update();
          return;
        }
        const value =
          node.type === "switch"
            ? input.checked
            : node.type === "select"
              ? input.value
              : Number(input.value);
        if (slider) sliderValue = value;
        if ((this.composed || this.editNodes || this.motion) && this.preview && node.type === "switch") simulatedSwitch = value;
        if (this.preview && node.historyLevel && dimmer)
          this.setPreviewDimmerLevel(node.dimmerPowerId, value);
        pending = !this.preview;
        update();
        try {
          const accepted = await this.send(node, value);
          if (
            slider &&
            (!accepted ||
              (!this.preview && value === this.values[node.bindingId]?.value))
          ) {
            sliderValue = null;
          }
        } finally {
          pending = false;
          update();
          if (dimmer && card.isConnected && !this.preview && sliderValue !== null) {
            clearTimeout(dimmerTimeout);
            dimmerTimeout = setTimeout(() => {
              sliderValue = null;
              update();
            }, 3000);
          }
        }
      };
      if (this.composed) appendControl(card, input, heading, out);
      else card.append(input);
    }
    if (powerButton) powerButton.onclick = async () => {
      if (powerButton.disabled) return;
      const next = powerButton.getAttribute("aria-checked") !== "true";
      const control = { actionId: node.dimmerToggleId, label: powerButton.getAttribute("aria-label") };
      if (this.preview) {
        const last = this.values[node.bindingId]?.value;
        sliderValue = next ? (last > 0 ? last : 100) : 0;
      }
      toggleBusy = true;
      update();
      try {
        await this.send(control, next);
      } finally {
        toggleBusy = false;
        update();
      }
    };
    if (node.kioskSpeedId) this.bind(node.kioskSpeedId, update);
    const readLive = () => {
      simulatedSwitch = null;
      clearTimeout(dimmerTimeout);
      if (this.preview && node.historyLevel && dimmer)
        this.setPreviewDimmerLevel(node.dimmerPowerId, undefined);
      if (!dragging || this.values[node.bindingId]?.status !== "ready")
        sliderValue = null;
      update();
    };
    if (node.bindingId) this.bind(node.bindingId, readLive);
    if (node.dimmerPowerId) this.bind(node.dimmerPowerId, readLive);
    if (node.fullScale?.bindingId) this.bind(node.fullScale.bindingId, update);
    if (this.preview && node.historyLevel && dimmer) {
      this.bind("preview:" + node.dimmerPowerId, () => {
        sliderValue = null;
        update();
      });
    }
    update();
    return volume ? volume.control : card;
  }
  relativeControl(node) {
    const revision = this.revision;
    const card = el("div"), output = el("span");
    card.className = node.kioskSteps ? "tile kiosk-stepper" : "tile relative-stepper";
    output.className = "reading-value";
    const input = el(node.type === "select" ? "select" : "input");
    input.hidden = true;
    input.disabled = true;
    input.setAttribute("aria-label", node.label);
    if (node.type === "slider") input.type = "range";
    const directions = ["up", "down"];
    const buttons = ["+", "−"].map((symbol, i) => {
      const button = el("button", symbol);
      button.type = "button";
      const verb = node.kioskSteps ? (i ? "verringern" : "erhöhen") : (i ? "decrease" : "increase");
      button.setAttribute("aria-label", node.label + " " + verb);
      return button;
    });
    card.append(el("strong", node.label), output, input, ...buttons);
    const limits = this.controls?.[node.actionId];
    const endpoint = Boolean(node.kioskSteps || limits?.partialEndpoint);
    const waiting = [];
    let alive = true, busy = false, local, settled;
    const reading = () => this.values[node.bindingId];
    const ready = () => reading()?.status === "ready" && limits?.enabled === true;
    const displayed = () => local ?? settled ?? reading()?.value;
    const target = (direction) => nextRelative(displayed(), direction, limits, endpoint);
    const update = () => {
      const available = reading()?.status === "ready";
      output.textContent = !available ? "Unavailable" : String(displayed())
        + (local !== undefined ? " · Simulated" : busy ? " · Sending…" : "");
      output.dataset.live = String(available && local === undefined && !busy);
      buttons.forEach((button, i) => {
        button.setAttribute("aria-disabled", String(!ready() || (!busy && target(directions[i]) === undefined)));
      });
    };
    const drain = async () => {
      if (busy) return;
      busy = true;
      update();
      try {
        while (alive && waiting.length && ready() && !card.closest("[hidden]")) {
          const direction = waiting.shift();
          const result = await this.relativeStep(revision, node.actionId, direction);
          if (!alive) return;
          settled = result.value;
          this.announce(result.status === "at_limit" ? "At limit." : "Command accepted.");
          update();
        }
      } catch (error) {
        if (alive) this.announce(error.message || "Relative control unavailable.");
      } finally {
        waiting.length = 0;
        busy = false;
        if (alive) update();
      }
    };
    buttons.forEach((button, i) => {
      button.onclick = () => {
        if (!ready() || card.closest("[hidden]") || button.getAttribute("aria-disabled") === "true") return;
        const direction = directions[i];
        if (this.preview) {
          local = target(direction);
          void this.send(node, local);
          update();
        } else if (waiting.length < 12) {
          waiting.push(direction);
          void drain();
        }
      };
    });
    const cancelQueued = () => { waiting.length = 0; };
    this.panelClosers.set(card, cancelQueued);
    this.charts.push(() => { alive = false; cancelQueued(); });
    this.bind(node.bindingId, () => {
      if (!ready()) cancelQueued();
      local = undefined;
      settled = undefined;
      update();
    });
    update();
    return card;
  }
  measurementCard(node, forecastLayout, details = false) {
    const tile = el("section"), output = el(forecastLayout || node.type === "seriesDay" ? "div" : "span");
    tile.className = "tile";
    tile.append(el("h3", node.readingLabel ?? node.label), output);
    const daily = node.type === "seriesDay";
    if (forecastLayout) {
      tile.classList.add("weather-forecast-data");
      output.className = "weather-forecast-output";
    } else output.className = daily ? "series-days" : "reading-value";
    if (!daily && !forecastLayout) output.setAttribute("role", "status");
    const render = (result) => {
      if (forecastLayout) renderWeatherForecast(output, node, result, {
        locale: this.locale, timeZone: this.timeZone, icons: this.contract.bundledIcons ?? {}, layout: forecastLayout, details,
      });
      else if (daily) renderDaily(output, node, result, this.locale, this.timeZone, this.doc.theme.presentation && this.contract.bundledIcons, this.composed);
      else renderUsage(output, result, this.locale, this.composed);
    };
    render({status: "loading"});
    const revision = this.revision;
    const watcher = observeReading(
      () => this.values[node.bindingId]?.status === "loading",
      () => this.fetchHistory(revision, node.bindingId),
      render,
      this.timeZone,
    );
    this.bind(node.bindingId, watcher.refresh);
    this.charts.push(watcher.dispose);
    void watcher.refresh();
    return tile;
  }
  calendarCountdown(node) {
    const tile = el("section"), output = el("span", "Loading…");
    tile.className = "tile";
    output.setAttribute("role", "status");
    tile.append(el("h3", node.readingLabel ?? node.label), output);
    const revision = this.revision;
    const observer = watchCountdown(
      output,
      () => this.values[node.bindingId]?.status === "ready",
      () => this.fetchCountdown(revision, node.bindingId),
      this.timeZone,
    );
    this.bind(node.bindingId, observer.refresh);
    this.charts.push(observer.dispose);
    void observer.refresh();
    return tile;
  }
  details(node) {
    const tile = el("section");
    tile.className = "tile";
    const state = el("p");
    const button = el("button", this.text("Open details"));
    button.setAttribute("aria-label", this.locale === "zh-Hant" ? "開啟" + node.label + "詳情" : "Open " + node.label + " details");
    tile.append(el("h3", node.label), state, button);
    const renderKioskDetails = node.kioskDetails && kioskDetails(tile, state, button, node.kioskDetails, this.timeZone);
    let upcoming = { status: "loading" }, expires;
    if (node.nextEvent) state.setAttribute("role", "status");
    let open = false;
    let disposed = false;
    let pending = false;
    const close = () => {
      if (open) this.nativeDetails(null);
      open = false;
    };
    const ready = () => this.values[node.bindingId]?.status === "ready";
    const update = () => {
      const reading = node.nextEvent ? upcoming : this.values[node.bindingId];
      button.disabled = !ready() || pending;
      if (node.nextEvent) {
        if (!ready()) {
          state.textContent = this.text("Unavailable");
          close();
        } else if (reading.status === "ready" && Date.parse(reading.startsAt) > Date.now()) {
          const format = new Intl.DateTimeFormat(this.locale, {
            dateStyle: "medium", timeZone: this.timeZone, ...(reading.allDay ? {} : {timeStyle: "short"}),
          });
          const start=new Date(reading.startsAt);
          const days=calendarDays(new Date(),start,this.timeZone);
          state.textContent = reading.title + " · " + (node.eventDisplay==="days"
            ? (this.locale.startsWith("zh") ? (days ? "剩餘 "+days+" 天" : "今天") : (days?"In "+days+" days":"Today"))
            : format.format(start));
        } else state.textContent = this.text(reading.status === "loading" ? "Loading…"
          : reading.status === "unavailable" ? "Unavailable" : "No upcoming event");
        return;
      }
      state.textContent = ready() ? stateText(this.locale, node.stateFormat, reading.value) : this.text("Unavailable");
      if (!ready()) close();
      if (renderKioskDetails) renderKioskDetails(ready() ? reading : null);
      else if (ready() && reading.startsAt) {
        const date = new Date(reading.startsAt);
        if (!Number.isNaN(date.valueOf())) {
          const time = new Intl.DateTimeFormat(this.locale, {
            dateStyle: "medium",
            ...(reading.allDay ? {} : { timeStyle: "short" }),
            timeZone: this.timeZone,
          });
          state.append(" · " + time.format(date));
        }
      }
    };
    button.onclick = async () => {
      pending = true;
      update();
      try {
        const details = await this.requestDetails(
          this.revision,
          node.bindingId,
        );
        if (!disposed && ready() && !tile.closest("[hidden]")) {
          this.nativeDetails(details.entityId);
          open = true;
        }
      } catch {
        if (!disposed) this.announce("Details unavailable");
      } finally {
        pending = false;
        if (!disposed) update();
      }
    };
    if (node.nextEvent) {
      const revision = this.revision;
      const observer = observeReading(ready, () => this.fetchCountdown(revision, node.bindingId), result => {
        upcoming = result;
        clearTimeout(expires);
        const wait = Date.parse(result.startsAt) - Date.now();
        if (wait > 0 && wait <= 60000) expires = setTimeout(() => {
          update();
          void observer.refresh();
        }, wait);
        update();
      }, this.timeZone);
      this.bind(node.bindingId, () => { update(); void observer.refresh(); });
      this.charts.push(() => { clearTimeout(expires); observer.dispose(); });
      void observer.refresh();
    } else if (node.bindingId) this.bind(node.bindingId, update);
    this.panelClosers.set(tile, close);
    this.charts.push(() => {
      disposed = true;
      close();
    });
    update();
    return tile;
  }
  image(node, onUnavailable) {
    const asset = this.doc.assets[node.assetId];
    const frame = el("figure");
    frame.className = "project-image";
    frame.style.setProperty("--asset-aspect-ratio", `${asset.width} / ${asset.height}`);
    const fallback = el("figcaption", "Image unavailable");
    const image = el("img");
    image.alt = node.decorative ? "" : node.alt;
    image.style.objectFit = node.fit;
    image.style.objectPosition = (node.focalPoint ?? [50, 50])
      .map((point) => `${point}%`)
      .join(" ");
    if (node.decorative) frame.setAttribute("aria-hidden", "true");
    const fetch = new AbortController();
    frame.setAttribute("aria-busy", "true");
    let url;
    const unavailable = () => {
      if (onUnavailable) {
        frame.replaceChildren();
        onUnavailable(frame);
      } else {
        frame.replaceChildren(fallback);
      }
      frame.removeAttribute("aria-busy");
    };
    image.onload = () => frame.removeAttribute("aria-busy");
    image.onerror = unavailable;
    const load = async () => {
      try {
        const blob = await this.fetchImage(
          this.revision,
          node.assetId,
          fetch.signal,
        );
        if (fetch.signal.aborted) return;
        url = URL.createObjectURL(blob);
        frame.append(image);
        image.src = url;
      } catch {
        if (!fetch.signal.aborted) unavailable();
      }
    };
    this.charts.push(() => {
      fetch.abort();
      image.onload = image.onerror = null;
      if (url) URL.revokeObjectURL(url);
      frame.replaceChildren();
    });
    void load();
    return frame;
  }
  tabs(node) {
    const container = el("section"),
      nav = el("div");
    const spatial = node.type === "floorPlan";
    const utilities = node.appearance === "utilitiesTabs";
    container.className = spatial ? "floor-plan" : "tile";
    if (node.appearance) container.dataset.appearance = node.appearance;
    nav.setAttribute("role", "tablist");
    nav.setAttribute("aria-label", node.label);
    container.append(node.appearance === "darkOverviewTabs" ? darkOverviewToolbar(nav)
      : utilities ? utilitiesRail(nav) : nav);
    if (spatial) {
      nav.className = "floor-map";
      const asset = this.doc.assets?.[node.backdrop?.assetId];
      const ratio = asset ? asset.width / asset.height : 16 / 9;
      nav.style.setProperty("--floor-ratio", String(ratio));
      // Very narrow artwork or small regions use the same controls in a list.
      const mapWidth = Math.min(this.contract.breakpoints.tablet / 16, 24 * ratio);
      if (node.panels.some(({ region }) =>
        Math.min(mapWidth * region.width, (mapWidth / ratio) * region.height) / 100 < 2.75,
      )) nav.dataset.roomLayout = "list";
      if (node.backdrop) {
        const note = el("p");
        note.className = "floor-image-status";
        note.setAttribute("role", "status");
        note.hidden = true;
        container.append(note);
        const showUnavailable = () => {
          note.textContent = "Floor plan image unavailable. Room controls are available.";
          note.hidden = false;
        };
        if (asset) {
          const image = this.image(
            { ...node.backdrop, fit: "contain", decorative: true },
            (frame) => {
              frame.hidden = true;
              showUnavailable();
            },
          );
          image.classList.add("floor-image");
          nav.append(image);
        } else {
          showUnavailable();
        }
      }
    }
    const buttons = [],
      panels = [];
    const activate = (index, focus = false) => {
      this.selectedTabs.set(node.id, index);
      buttons.forEach((button, i) => {
        button.setAttribute("aria-selected", String(i === index));
        button.tabIndex = i === index ? 0 : -1;
        panels[i].hidden = i !== index;
        if (panels[i].hidden) {
          for (const [tile, close] of this.panelClosers) {
            if (panels[i].contains(tile)) close();
          }
        }
      });
      if (focus) buttons[index].focus();
    };
    node.panels.forEach((panel, index) => {
      const button = el("button", panel.icon && !utilities ? undefined : panel.label),
        body = el("div");
      if (panel.icon) {
        button.setAttribute("aria-label", panel.label);
        button.title = panel.label;
        button.append(bundledTileIcon(panel.icon));
      }
      const prefix = "urdash-" + node.id + "-" + panel.id;
      button.setAttribute("role", "tab");
      body.setAttribute("role", "tabpanel");
      if (spatial) {
        const { x, y, width, height } = panel.region;
        for (const [key, value] of Object.entries({ x, y, width, height }))
          button.style.setProperty("--room-" + key, `${value}%`);
        body.tabIndex = 0;
      }
      button.id = prefix + "-tab";
      body.id = prefix + "-panel";
      button.setAttribute("aria-controls", body.id);
      body.setAttribute("aria-labelledby", button.id);
      body.append(this.node(panel.root));
      button.onclick = () => activate(index);
      button.onkeydown = (event) => {
        const count = node.panels.length;
        const next = {
          ArrowLeft: (index + count - 1) % count,
          ArrowRight: (index + 1) % count,
          ...(spatial || utilities ? {
            ArrowUp: (index + count - 1) % count,
            ArrowDown: (index + 1) % count,
          } : {}),
          Home: 0,
          End: count - 1,
        }[event.key];
        if (next === undefined) return;
        event.preventDefault();
        activate(next, true);
      };
      buttons.push(button);
      panels.push(body);
      nav.append(button);
      container.append(body);
    });
    const initial = Math.max(0, node.panels.findIndex((panel) => panel.id === node.initialPanel));
    activate(Math.min(this.selectedTabs.get(node.id) ?? initial, panels.length - 1));
    return container;
  }
  readout(node) {
    const style = node.readout;
    const card = el("div");
    card.className = "environment-reading";
    const out = el("span");
    out.className = "environment-value";
    const update = () => {
      const data = this.values[node.bindingId];
      out.textContent = data?.status === "ready" && Number.isFinite(data.value)
        ? formatTileValue(data, style.locale || this.locale, style)
        : "Unavailable";
    };
    card.append(bundledTileIcon(style.icon), out, el("span", node.label));
    this.bind(node.bindingId, update);
    update();
    return card;
  }
  habitArt(host, icon) {
    const art = el("span");
    art.className = "widget-ring-art";
    host.append(art);
    const refresh = meter(art, { shape: "ring", fill: "#58756F", track: "#CDD7D6" });
    art.append(bundledTileIcon(icon));
    return refresh;
  }
  widgetMetric(node) {
    const card = el("div"), amount = el("span"), label = el("span", node.label);
    const style = node.widgetMetric;
    card.dataset.widgetMetric = style.display;
    amount.className = "widget-metric-value";
    label.className = "widget-metric-label";
    const ring = style.display === "habit";
    if (!ring && style.icon) card.append(bundledTileIcon(style.icon));
    const fraction = ring
      ? this.habitArt(card, style.icon)
      : node.type === "meter"
        ? meter(card, { ...node, fill: "#506C66", track: "#CBD4D2" })
        : null;
    if (ring) card.append(label, amount);
    else card.append(amount, label);
    const update = () => {
      const data = this.values[node.bindingId];
      const ready = data?.status === "ready";
      if (fraction)
        fraction(ready ? Math.max(0, Math.min(data.value / 100, 1)) : 0);
      if (style.display === "focus")
        label.textContent = ready && data.value >= 70 ? node.label : ready ? "KEEP GOING" : "—";
      if (!ready) amount.textContent = "—";
      else if (data.parts)
        amount.textContent = data.parts.join(ring ? "/" : " / ");
      else if (typeof data.value === "boolean")
        amount.textContent = data.value ? (style.positiveText ?? "ON") : (style.negativeText ?? "OFF");
      else {
        const formatted = new Intl.NumberFormat(this.locale).format(data.value);
        amount.replaceChildren(document.createTextNode(formatted));
        if (data.unit)
          amount.append(el("small", data.unit === "%" ? "%" : " " + data.unit));
      }
    };
    this.bind(node.bindingId, update);
    update();
    return card;
  }
  switchTile(node, parentAppearance) {
    const style = node.switchTile;
    const button = el("button");
    button.type = "button";
    button.className = "dashboard-switch-tile";
    if (style.variant) button.dataset.variant = style.variant;
    button.setAttribute("role", "switch");
    button.setAttribute("aria-label", node.label);
    const caption = el("span");
    caption.id = "tile-caption-" + node.id;
    button.setAttribute("aria-describedby", caption.id);
    const habit = style.variant === "habit";
    const refreshRing = habit ? this.habitArt(button, style.icon) : null;
    if (habit) {
      const label = el("span", node.label);
      label.className = "widget-metric-label";
      caption.className = "widget-metric-value";
      button.append(label, caption);
    } else if (style.variant === "wide") {
      const label = el("strong", node.label), kicker = el("span"), art = el("span");
      kicker.className = "wide-switch-kicker";
      label.className = "wide-switch-label";
      caption.className = "wide-switch-state";
      art.className = "wide-lamp-visual";
      art.setAttribute("aria-hidden", "true");
      button.append(wideIcon(style.icon === "bulb" ? "bulbOutline" : style.icon), kicker, label, caption, art);
    } else if (style.variant?.startsWith("kiosk")) {
      if (parentAppearance !== "kioskEquipmentActions") button.append(bundledTileIcon(style.icon));
      button.append(el("strong", node.label), caption);
    } else if (style.variant === "history") {
      const icon = el("span"), text = el("span");
      icon.className = "history-light-icon";
      text.className = "history-light-text";
      caption.className = "history-light-caption";
      icon.setAttribute("aria-hidden", "true");
      icon.append(bundledTileIcon(style.icon));
      text.append(el("strong", node.label), caption);
      button.append(icon, text);
    } else {
      button.append(bundledTileIcon(style.icon), caption);
      if (style.variant === "lamp") button.append(el("span", node.label));
    }
    let pending = false;
    let simulated = null;
    const transition = this.motion?.watch(node.stateEffect, button, caption, true);
    const update = () => {
      const data = this.values[node.bindingId];
      const ready = data?.status === "ready" && typeof data.value === "boolean";
      const pairedLevel = style.variant === "history" ? this.previewDimmerLevels.get(node.bindingId) : undefined;
      const checked = ready && (pairedLevel === undefined ? simulated ?? data.value : pairedLevel > 0);
      button.setAttribute("aria-checked", String(checked));
      transition?.(ready ? checked : null);
      button.disabled = !ready || !node.actionId || this.controls?.[node.actionId]?.enabled === false;
      button.setAttribute("aria-disabled", String(button.disabled || pending));
      button.setAttribute("aria-busy", String(pending));
      const liveCaption = this.values[style.captionBindingId];
      const state = checked ? (style.onText ?? "On") : (style.offText ?? "Off");
      const label = pairedLevel !== undefined ? checked ? pairedLevel + "%" : state
        : liveCaption?.status === "ready" && Number.isFinite(liveCaption.value)
        && (style.variant !== "history" || checked && simulated === null)
        ? formatTileValue(liveCaption, this.locale, { unit: style.captionUnit, compactUnit: style.variant === "history" })
        : state;
      if (refreshRing) {
        const shown = liveCaption?.status === "ready" && liveCaption.parts;
        refreshRing(shown ? Math.max(0, Math.min(liveCaption.value / 100, 1)) : 0);
        const amount = shown ? liveCaption.parts.join("/") : "—";
        caption.textContent = simulated === null ? amount : `${amount} · Simulated`;
      } else caption.textContent = !ready ? "Unavailable"
        : simulated !== null || pairedLevel !== undefined ? label + " · Simulated" : label;
      if (style.variant === "wide")
        button.querySelector(".wide-switch-kicker").textContent = node.label === "Garden" && !checked ? "All off" : "Light";
      button.toggleAttribute("data-simulated", simulated !== null || pairedLevel !== undefined);
    };
    this.bind(node.bindingId, () => {
      simulated = null;
      update();
    });
    if (style.captionBindingId) this.bind(style.captionBindingId, update);
    if (this.preview && style.variant === "history") this.bind("preview:" + node.bindingId, update);
    button.onclick = async () => {
      if (button.disabled || pending) return;
      const next = button.getAttribute("aria-checked") !== "true";
      if (this.preview && style.variant === "history" && style.captionBindingId) {
        const brightness = this.values[style.captionBindingId]?.value;
        this.setPreviewDimmerLevel(node.bindingId, next ? (brightness > 0 ? brightness : 100) : 0);
      } else if (this.preview) simulated = next;
      else pending = true;
      update();
      try {
        await this.send(node, next);
      } finally {
        pending = false;
        update();
      }
    };
    update();
    return button;
  }
  setPreviewDimmerLevel(id, value) {
    if (this.previewDimmerLevels.get(id) === value) return;
    if (value === undefined) this.previewDimmerLevels.delete(id);
    else this.previewDimmerLevels.set(id, value);
    for (const update of this.bound.get("preview:" + id) ?? []) update();
  }
  bind(id, update) {
    if (!this.bound.has(id)) this.bound.set(id, []);
    this.bound.get(id).push(update);
  }
  async send(node, value, track) {
    const risk = this.controls?.[node.actionId]?.risk;
    if (this.preview) {
      const simulated = this.text("Simulated");
      const outcome = this.locale === "zh-Hant" ? stateText(this.locale, node.stateFormat, value) : value;
      const suffix =
        risk === "confirm" ? " · Live use requires confirmation" : "";
      this.announce(
        value === null
          ? `${simulated} · ${node.label}${suffix}`
          : `${simulated} · ${node.label} → ${outcome}${suffix}`,
      );
      return true;
    }
    try {
      const result =
        risk === "confirm"
          ? await this.invoke(this.revision, node.actionId, value, risk)
          : track ? await this.invoke(this.revision, node.actionId, value, risk, track)
            : await this.invoke(this.revision, node.actionId, value);
      this.announce(
        this.text(result?.status === "canceled" ? "Command canceled." : "Command accepted."),
      );
      return result?.status !== "canceled";
    } catch (err) {
      this.announce(
        err.message || "Delivery unknown. Check live state before retrying.",
      );
      return false;
    }
  }
}
