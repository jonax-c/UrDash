// Derive the display from a live snapshot. Never mutate shared readings or bindings.
export function plotOptions(node) {
  if (!node.plotStyle && !node.plotAxes) return node;
  const result={...node,shape:node.plotStyle??node.shape};
  if (node.plotAxes) result.axisLabels=node.plotAxes==="visible";
  if (node.plotAxes==="hidden") delete result.gridlines;
  if (result.shape!=="bars") delete result.barTrack;
  if (result.shape!=="area") delete result.areaFill;
  return result;
}

export function recentSeries(series,hours) {
  if (!hours || !series?.points?.length) return series;
  const last=series.points.at(-1);
  const stop=Date.parse(last.end??last.time);
  const points=series.points.filter(p=>Date.parse(p.time)>=stop-hours*3600000);
  const extrema={};
  for(const [key,sign] of [["min",-1],["max",1]]) {
    for(const point of points){
      const value=(sign<0?point.low:point.high)??point.value;
      if(Number.isFinite(value) && (!extrema[key] || value*sign>extrema[key].value*sign))
        extrema[key]={value,time:point.time};
    }
  }
  return {...series,points,extrema};
}

export function powerReading(raw,unit){
  if (!unit || raw?.status!=="ready" || !Number.isFinite(raw.value) ||
      !["W","kW"].includes(raw.unit) || unit===raw.unit) return raw;
  return {...raw,unit,value:raw.value*(unit==="kW" ? 0.001 : 1000)};
}

export function groupContent(board,parent,container,children){
  const order=parent.roomSort==="area" && parent.roomRank;
  const rows=children.filter(n=>n.type!=="text");
  if(order){
    const rank=new Map(order.map((id,i)=>[id,i]));
    rows.sort((a,b)=>(rank.get(a.id)??Infinity)-(rank.get(b.id)??Infinity));
  }
  let index=0;
  const slots=[];
  for (const item of children){
    const node=item.type==="text"?item:rows[index++];
    if (node.type==="value" && parent.visibleReadings && !parent.visibleReadings.includes(node.id)) continue;
    const element=board.node(node,parent.appearance,parent.displayPower);
    if (parent.foldBrightness==="collapsed" && node.type==="slider" && parent.brightnessIds?.includes(node.id)){
      const disclosure=document.createElement("details"),caption=document.createElement("summary");
      disclosure.className="region-level";
      caption.textContent=node.label;
      disclosure.append(caption,element);
      container.append(disclosure);
    } else container.append(element);
    if (node.type!=="text") slots.push({node,element});
  }
  if(!parent.onlyActive && !parent.rowLimit) return;
  container.dataset.regionFilter="";
  const empty=document.createElement("p");
  empty.setAttribute("role","status");
  container.append(empty);
  const update=()=>{
    let count=0, missing=false;
    for(const {node,element} of slots) {
      const status=board.values[node.bindingId];
      const unknown=status?.status!=="ready";
      missing ||= unknown;
      const visible=unknown || parent.onlyActive!=="on" || status.value===true;
      element.hidden=!visible || count>=(parent.rowLimit??Infinity);
      if(!element.hidden) count++;
    }
    empty.hidden=!!count;
    empty.textContent=missing?"部分裝置無法讀取":"目前沒有開啟中的裝置";
  };
  for(const {node} of slots) if(node.bindingId)board.bind(node.bindingId,update);
  update();
}
