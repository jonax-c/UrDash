// Only re-order existing slots in the same group. Redacted/missing entries
// cannot create nodes. Keep the generated document intact for undo and export.
export function ordered(items, groups, key = item => item.id) {
  if (!groups) return items;
  const result = items.slice();
  for (const ids of groups) {
    const wanted = new Set(ids), indexes = [], found = new Map();
    items.forEach((item, index) => {
      const id = key(item);
      if (wanted.has(id)) {
        indexes.push(index);
        found.set(id,item);
      }
    });
    let next = 0;
    for (const id of ids) if (found.has(id)) result[indexes[next++]] = found.get(id);
  }
  return result;
}

export function displayed(parent) {
  return ordered(parent.children, parent.cardOrder).filter(node => !node.hideNote);
}

function luminance(hex) {
  return [1,3,5].reduce((sum,offset,i) => {
    const c = parseInt(hex.slice(offset,offset+2),16)/255;
    return sum + [.2126,.7152,.0722][i] * (c <= .04045 ? c/12.92 : ((c+.055)/1.055)**2.4);
  },0);
}

export function contrast(a,b) {
  const x = luminance(a), y = luminance(b);
  return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);
}
export const ink = color => luminance(color) > .179 ? "#000000" : "#ffffff";

// Keep the original name available to assistive technology and tooltips.
export function formatReadingLabel(element,mode,text) {
  element.classList.add("manual-reading-label");
  element.textContent=text;
  if (mode==="icon") {
    if (element.tagName==="SPAN") element.setAttribute("role","img");
    element.title=text;
    element.setAttribute("aria-label",text);
    const caption=document.createElement("span");
    caption.className="reading-label-sr";
    caption.textContent=text;
    element.replaceChildren(caption);
  }
}

export function tuneElement(element,node) {
  const {surfaceTone,accentTone,cardPadding,cardGap} = node;
  if (surfaceTone) {
    element.dataset.tunedSurface = "";
    element.style.setProperty("--local-surface",surfaceTone);
    element.style.setProperty("--local-ink",ink(surfaceTone));
    for (const key of ["--ed-text","--prompt-text","--prompt-card-text","--prompt-muted"])
      element.style.setProperty(key,ink(surfaceTone));
  }
  if (accentTone) {
    element.dataset.tunedAccent = "";
    element.style.setProperty("--local-accent",accentTone);
    element.style.setProperty("--local-on-accent",ink(accentTone));
    for (const key of ["--accent","--prompt-control","--status-positive","--ed-primary"])
      element.style.setProperty(key,accentTone);
    for (const key of ["--prompt-on-control","--prompt-on-accent","--status-knob"])
      element.style.setProperty(key,ink(accentTone));
  }
  if (cardPadding) {
    element.dataset.tunedPadding = "";
    element.style.setProperty("--local-padding",cardPadding+"px");
  }
  if (cardGap) {
    element.dataset.tunedGap = "";
    element.style.setProperty("--local-gap",cardGap+"px");
  }
}

export function tuneGroup(shell, gap, phone) {
  if (!gap || !shell) return;
  const value = phone ? Math.min(gap,12) : gap;
  const sheet = shell.querySelector(".edition");
  if (sheet) {
    sheet.dataset.gap = String(value);
    sheet.style.setProperty("--ed-gap",value+"px");
  }
  for (const group of shell.querySelectorAll(".composition-grid, .edition-cells, .composition-statuses, .composition-body"))
    group.style.setProperty("gap",value+"px","important");
}
