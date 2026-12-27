// Reading geometry is presentation only. Keep HA's output element, live text,
// accessible name and units together, including after a series refresh.
import { fitIcon, safeArea } from "./icon-position.js";
export const readingDefaults = {readingOffset:{x:0,y:0}, readingScale:100};
export const readingKeys = {readingLabel:"讀值標籤",readingIcon:"讀值圖示",readingOffset:"讀值位置與字級",readingScale:"讀值字級"};
export const outputSelector = ".reading-value,.weather-temperature,.weather-humidity-value,.weather-condition,.weather-wind-value,.series-day strong,.weather-low,.chart-live";
export const isReading = node => node?.bindingId && ["value","meter","slider","seriesDay","periodUsage","chart"].includes(node.type);

export function positionReadings(card, anchor, geometry) {
  let result = null;
  for (const output of card.querySelectorAll(outputSelector)) {
    const region=output.closest(".series-day") ?? card;
    const narrow=card.closest('[data-profile="phone"]');
    const cap=narrow ? 115 : 130;
    const {iconOffset:offset,iconScale:requested}=geometry;
    output.dataset.readingSlot="";
    output.style.removeProperty("transform");
    output.style.removeProperty("font-size");
    const base=parseFloat(output.ownerDocument.defaultView.getComputedStyle(output).fontSize);
    let size=Math.min(requested,cap);
    if (base) {
      const resize=()=>output.style.setProperty("font-size",base*size/100+"px","important");
      resize();
      // Let the layout reserve real line height before positioning. Clamp wide
      // numbers locally instead of truncating them or hiding their units.
      while (size>85 && output.clientWidth && output.scrollWidth>output.clientWidth+1) {
        size=Math.max(85,size-5);
        resize();
      }
    }
    const rect=output.getBoundingClientRect();
    if (!rect.width || !rect.height) continue;
    const fit=fitIcon(rect,safeArea(region,output,rect),offset,100);
    if (!fit) continue;
    output.style.transform="translate("+fit.x+"px,"+fit.y+"px)";
    fit.percent=size;
    fit.limited ||= size!==requested;
    if (output===anchor || !result) result=fit;
  }
  return result;
}

export function observeReadings(card, anchor, geometry, update) {
  const place=()=>{
    if (!card.isConnected) return;
    const result=positionReadings(card,anchor,geometry);
    update?.(result);
  };
  const resize=new ResizeObserver(place);
  resize.observe(card);
  const changes=new card.ownerDocument.defaultView.MutationObserver(place);
  changes.observe(card,{childList:true,subtree:true,characterData:true});
  document.fonts?.addEventListener("loadingdone",place);
  return ()=>{resize.disconnect();changes.disconnect();document.fonts?.removeEventListener("loadingdone",place);};
}

export function mountReading(board,card,node) {
  if (!isReading(node) || board.adjustingReading===node.id || !(node.readingScale || node.readingOffset)) return;
  board.charts.push(observeReadings(card,null,{
    iconOffset:node.readingOffset ?? readingDefaults.readingOffset,
    iconScale:node.readingScale ?? 100,
  }));
}
