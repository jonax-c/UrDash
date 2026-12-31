import assert from "node:assert/strict";
import { test } from "node:test";
import { Window } from "happy-dom";
import { groupContent, plotOptions, powerReading, recentSeries } from "../custom_components/urdash/frontend/region-structure.js";

globalThis.document=new Window().document;

test("the selected chart trims history and recomputes extrema without changing a shared series",()=>{
  const start=Date.UTC(2026,11,28);
  const points=Array.from({length:48},(_,i)=>({value:i===0?99:i,time:new Date(start+i*3600000).toISOString(),end:new Date(start+(i+1)*3600000).toISOString()}));
  const raw={status:"ready",points,extrema:{max:{value:99}}};
  const series=recentSeries(raw,24);
  assert.equal(series.points.length,24);
  assert.deepEqual([series.extrema.min.value,series.extrema.max.value],[24,47]);
  assert.equal(raw.extrema.max.value,99);
  const original={axisLabels:true,shape:"bars",gridlines:{horizontal:{ticks:3}}};
  assert.equal(plotOptions(original),original);
  const plot=plotOptions({...original,plotStyle:"line",plotAxes:"hidden"});
  assert.equal(plot.shape,"line");
  assert.equal(plot.gridlines,undefined);
  assert.equal(plot.axisLabels,false);
});

test("list applies room order, live membership and limit; stale slots do not conceal unavailability",()=>{
  const container=document.createElement("div");
  const callbacks={}, values={};
  const children=["l1","l2","l3"].map(id=>({id,bindingId:id,type:"switch"}));
  for (const n of children)values[n.id]={status:"ready",value:n.id!=="l3"};
  const board={values,bind:(id,f)=>callbacks[id]=f,node:n=>{
    const el=document.createElement("button");
    el.textContent=n.id;
    return el;
  }};
  groupContent(board,{onlyActive:"on",rowLimit:1,roomSort:"area",roomRank:["l3","l2","l1"]},container,children);
  const visible=()=>Array.from(container.children).filter(e=>!e.hidden).map(e=>e.textContent);
  assert.deepEqual(visible(),["l2"]);
  values.l3.value=true;
  callbacks.l3();
  assert.deepEqual(visible(),["l3"]);
  for(const key in values)values[key].value=false;
  callbacks.l1();
  assert.deepEqual(visible(),["目前沒有開啟中的裝置"]);
  values.l3.status="unavailable";
  callbacks.l3();
  assert.deepEqual(visible(),["l3"]);
});

test("power display converts only compatible units and leaves the live value alone",()=>{
  const raw={unit:"W",value:875,status:"ready"};
  assert.equal(powerReading(raw,"kW").value,.875);
  assert.equal(raw.value,875);
  for(const unit of ["kWh","%","°C"]){
    const reading={...raw,unit};
    assert.equal(powerReading(reading,"kW"),reading);
  }
});
