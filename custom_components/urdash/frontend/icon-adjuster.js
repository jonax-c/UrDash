import { observeReadings, outputSelector, positionReadings } from "./reading-position.js";
import { el } from "./dashboard.js";
import { defaults, observeIcon, positionIcon, same, scales } from "./icon-position.js";

const arrows = {ArrowLeft: [-1,0], ArrowRight: [1,0], ArrowUp: [0,-1], ArrowDown: [0,1]};
const snap = n => Math.abs(n) <= 2 ? 0 : Math.round(n);
export function pointerOffset(origin, dx, dy) {
  return { x: dx ? snap(origin.x + dx) : origin.x, y: dy ? snap(origin.y + dy) : origin.y };
}

export function adjustmentText(prop, value) {
  if (prop === "iconScale" || prop === "readingScale") return (value ?? 100) + "%";
  if (prop === "iconOffset" || prop === "readingOffset") return "水平 " + (value?.x ?? 0) + "、垂直 " + (value?.y ?? 0) + " px";
  return value;
}

export function iconAdjuster(root, session, prefix, refresh, reading = false) {
  const source = reading ? "讀值" : "圖示";
  const key = prop => prefix + (reading ? prop.replace("icon","reading") : prop);
  const sizesAvailable = reading ? [...scales,130] : scales;
  const read = prop => session.get(key(prop));
  const geometry = () => ({iconScale:read("iconScale").value, iconOffset:read("iconOffset").value});
  const row = (parent, name) => {
    const group = el("div");
    group.className = "adjust-" + name;
    parent.append(group);
    return group;
  };
  const button = (parent, label, fn) => {
    const b = el("button", label);
    b.type = "button";
    b.onclick = fn;
    parent.append(b);
    return b;
  };
  const controls = row(root,"controls");
  const coordinates = el("output");
  coordinates.setAttribute("aria-live","polite");
  const hint = el("small");
  controls.append(coordinates);
  const directions = row(controls,"directions");
  const steps = Object.entries(arrows).map(([key,[dx,dy]],i) => {
    const choice = button(directions, ["←","→","↑","↓"][i], () => step(dx,dy));
    choice.setAttribute("aria-label", ["向左","向右","向上","向下"][i] + "移動 1 像素");
    choice.setAttribute("aria-keyshortcuts", key);
    return choice;
  });
  const sizes = row(controls,"sizes");
  const presets = sizesAvailable.map(size => button(sizes, size + "%", () => change("iconScale", size)));
  controls.append(hint);
  const locks = row(root,"locks");
  const checkboxes = new Map();
  for (const [prop, caption] of [["iconOffset","位置"],["iconScale",reading?"字級":"大小"]]) {
    const label = el("label", "保護" + caption);
    label.className = "toggle-line";
    const check = el("input");
    check.type = "checkbox";
    check.onchange = () => change(prop,read(prop).value,check.checked);
    checkboxes.set(prop,check);
    label.prepend(check);
    locks.append(label);
  }
  button(root,"置中並恢復原尺寸", () => {
    let merge = false;
    for (const [prop,value] of Object.entries(defaults)) {
      if (same(read(prop).value,value) && !read(prop).protect) continue;
      session.set(key(prop),value,false,merge);
      merge = true;
    }
    if (merge) refresh();
  });

  let fit, detach, drag, handle;
  function change(prop, value, protect = !same(defaults[prop],value)) {
    if (same(read(prop).value,value) && read(prop).protect === protect) return;
    session.set(key(prop),value,protect);
    refresh();
  }
  function commitPosition(origin, x, y) {
    // An unedited axis may be visually clamped at this width. Keep its
    // original setting for other sizes, even when nudging the other axis.
    const stored = read("iconOffset").value;
    change("iconOffset", {
      x: x === origin.x ? stored.x : x,
      y: y === origin.y ? stored.y : y,
    });
  }
  function step(dx,dy) {
    if (!fit || drag) return;
    const {x,y,limits} = fit;
    if (x+dx < limits.left || x+dx > limits.right || y+dy < limits.top || y+dy > limits.bottom) return;
    commitPosition(fit, x+dx, y+dy);
  }
  function attach(card, host) {
    fit = null;
    const svg = card?.querySelector(reading ? outputSelector : ".bundled-node-icon");
    const viewport = host.parentElement;
    const ready = !!card && (reading || !!svg) && viewport?.classList.contains("viewport");
    handle = button(viewport, "", null);
    handle.className = "manual-grip";
    handle.hidden = true;
    handle.setAttribute("aria-label","拖曳"+source+"或按方向鍵微調");
    handle.setAttribute("aria-keyshortcuts",Object.keys(arrows).join(" "));
    const update = result => {
      fit = result;
      const {iconOffset,iconScale} = geometry();
      const {x,y,percent,limits} = fit ?? {};
      const locked = !fit || limits.left === limits.right && limits.top === limits.bottom;
      handle.hidden = locked;
      if (reading && fit) {
        const anchor=card.querySelector(outputSelector);
        if (anchor) handle.style.width=Math.max(44,anchor.getBoundingClientRect().width+4)+"px";
      }
      if (fit) {
        const box = viewport.getBoundingClientRect();
        handle.style.left = (fit.cx - box.left + viewport.scrollLeft - viewport.clientLeft) + "px";
        handle.style.top = (fit.cy - box.top + viewport.scrollTop - viewport.clientTop) + "px";
        handle.toggleAttribute("data-center-x",x === 0);
        handle.toggleAttribute("data-center-y",y === 0);
      }
      steps.forEach((b,i) => { b.disabled = locked || [limits.left === x,limits.right === x,limits.top === y,limits.bottom === y][i]; });
      presets.forEach((b,i) => {
        b.disabled = !fit;
        b.setAttribute("aria-pressed",String(sizesAvailable[i] === iconScale));
      });
      for (const [prop,check] of checkboxes) {
        check.checked = read(prop).protect;
        check.disabled = !check.checked && same(read(prop).value,defaults[prop]);
      }
      coordinates.textContent = fit ? "水平 " + x + "　垂直 " + y + " px　·　" + percent + "%" : "無可調整空間";
      hint.textContent = locked ? "這個位置沒有移動空間。" :
        fit.limited && !drag ? "目前寬度已收斂。原設定為 " + adjustmentText("iconOffset",iconOffset) + "、" + iconScale + "%" :
        drag && fit.limited ? "已到安全邊界，放開即可套用。" :
        drag ? "靠近中心線時自動吸附，放開即可套用。" : "拖曳預覽中的"+source+"，或用方向鍵逐像素調整。";
    };
    if (!ready) {
      update(null);
      detach = () => handle.remove();
      return;
    }
    function place() {
      const desired = geometry();
      if (drag) desired.iconOffset = drag.preview;
      update((reading ? positionReadings : positionIcon)(card,svg,desired));
    }
    const resize = new ResizeObserver(place);
    resize.observe(host);
    resize.observe(viewport);
    const stop = (reading ? observeReadings : observeIcon)(card, svg, geometry(), result => drag ? place() : update(result));
    place();
    handle.onpointerdown = event => {
      if (drag || !fit || handle.hidden || event.button !== 0 || !event.isPrimary) return;
      event.preventDefault();
      handle.focus({preventScroll:true});
      handle.setPointerCapture(event.pointerId);
      const origin = {x:fit.x,y:fit.y};
      drag = {id:event.pointerId,x:event.clientX,y:event.clientY,origin,preview:origin};
      handle.dataset.dragging = "";
    };
    handle.onpointermove = event => {
      if (event.pointerId !== drag?.id) return;
      drag.preview = pointerOffset(drag.origin, event.clientX - drag.x, event.clientY - drag.y);
      place();
    };
    function finish(cancel) {
      if (!drag) return;
      const {id,origin} = drag;
      drag = null;
      delete handle.dataset.dragging;
      if (handle.hasPointerCapture(id)) handle.releasePointerCapture(id);
      if (cancel || !fit || same(origin,fit)) { place(); return; }
      commitPosition(origin,fit.x,fit.y);
    }
    handle.onpointerup = e => { if (drag?.id === e.pointerId) finish(false); };
    handle.onpointercancel = handle.onlostpointercapture = e => {
      if (drag?.id === e.pointerId) finish(true);
    };
    handle.onkeydown = event => {
      if (Object.hasOwn(arrows,event.key)) step(...arrows[event.key]);
      else if (event.key === "Escape" && drag) finish(true);
      else return;
      event.preventDefault();
      event.stopPropagation();
    };
    detach = () => {
      stop();
      resize.disconnect();
      drag = null;
      handle.remove();
    };
  }
  return {
    attach,
    detach: () => detach?.(),
    focused: () => !!handle?.matches(":focus"),
    focus: () => handle?.focus({preventScroll:true}),
  };
}
