import assert from "node:assert/strict";
import {test} from "node:test";
import {readFileSync} from "node:fs";
import {Window} from "happy-dom";
import {renderWeatherCard} from "../custom_components/urdash/frontend/weather-card.js";
import {renderWeatherForecast} from "../custom_components/urdash/frontend/weather-layout.js";

const {bundledIcons} = JSON.parse(readFileSync(new URL("../custom_components/urdash/frontend/contract.json", import.meta.url)));
const ready = (value, unit) => ({status: "ready", value, unit});

test("styled card holds four live slots and suppresses condition motion on preference, visibility and revocation", async (t) => {
  const env = new Window();
  Object.assign(globalThis, {document: env.document});
  let hidden = false;
  Object.defineProperty(env.document, "hidden", {get: () => hidden});
  const changes = new Set();
  const preference = {
    matches:false,
    addEventListener: (_event, listener) => changes.add(listener),
    removeEventListener: (_event, listener) => changes.delete(listener),
  };
  globalThis.matchMedia = () => preference;
  let intersection, disconnected;
  globalThis.IntersectionObserver = class {
    constructor(callback) { intersection = callback; }
    observe() {}
    disconnect() { disconnected = true; }
  };
  t.after(async () => { await env.happyDOM.close(); });
  const ids = {conditionId:"current", temperatureId:"temperature", humidityId:"humidity", forecastId:"forecast"};
  const values = {current: ready("rainy"), temperature: ready(18.2, "°C"), humidity: ready(88, "%")};
  const bindings = new Map();
  let allow = true, renders = 0;
  const render = (effect) => renderWeatherCard({
    title:"雨夜",
    weather:{look:"nocturne", effect, ...ids},
    root:{children:Object.values(ids).map((id) => ({id,bindingId:id}))},
  }, {
    read:(key) => values[key],
    bind:(key, update) => bindings.set(key, update),
    render:(node) => {
      assert.equal(node.id, "forecast");
      renders++;
      return document.createElement("section");
    },
    icons:bundledIcons,
    locale:"zh-Hant",
    allowsMotion:() => allow,
  });
  const {card, painter} = render("rain");
  assert.equal(card.dataset.weatherLook, "nocturne");
  assert.equal(card.querySelector(".weather-condition").textContent, "下雨");
  assert.equal(card.querySelector(".weather-temperature small").textContent.trim(), "°C");
  assert.equal(card.querySelector(".weather-humidity-value").textContent, "88%");
  const art = card.querySelector(".weather-art");
  assert.equal(art.dataset.weatherEffect, "rain");
  assert.equal(art.dataset.playback, "paused");
  intersection([{isIntersecting:true}]);
  assert.equal(art.dataset.playback, "playing");
  const droplet = art.querySelector("i");
  values.temperature = ready(19, "°C");
  bindings.get("temperature")();
  assert.equal(art.querySelector("i"), droplet);
  preference.matches = true;
  for (const update of changes) update();
  assert.equal(art.dataset.playback, "static");
  assert.ok(art.querySelector('svg[data-icon="rainCloud"]'));
  preference.matches = false;
  allow = false;
  painter.motionChanged();
  assert.equal(art.dataset.playback, "static");
  allow = true;
  hidden = true;
  document.dispatchEvent(new env.Event("visibilitychange"));
  assert.equal(art.dataset.playback, "paused");
  values.current = ready("snowy");
  bindings.get("current")();
  assert.equal(art.querySelector("i"), null);
  assert.equal(card.querySelector(".weather-condition").textContent, "下雪");
  values.current = {status:"unavailable"};
  bindings.get("current")();
  assert.equal(card.querySelector(".weather-condition").textContent, "無法取得天氣");
  painter.dispose();
  assert.ok(disconnected);
  assert.equal(changes.size, 0);
  assert.equal(renders, 1);

  for (const [effect, condition, count] of [["snow","snowy",12], ["sunHalo","sunny",1], ["none","cloudy",0]]) {
    values.current = ready(condition);
    const staticCard = render(effect);
    assert.equal(staticCard.card.querySelectorAll(".weather-atmosphere i").length, count);
    staticCard.painter.dispose();
  }
});

test("weather compositions deliver unique regions, forecast structures and condition art", async () => {
  const env = new Window();
  Object.assign(globalThis, {document: env.document});
  let preference = false;
  globalThis.matchMedia = () => ({get matches(){return preference;}, addEventListener(){}, removeEventListener(){}});
  const roles = {conditionId:"condition", temperatureId:"temperature", humidityId:"humidity", forecastId:"forecast"};
  const children = Object.values(roles).map((id) => ({id,bindingId:id}));
  const data = {temperature:ready(23,"°C"), humidity:ready(76,"%")};
  const now = new Date();
  const day = new Date(Date.UTC(now.getUTCFullYear(),now.getUTCMonth(),now.getUTCDate()));
  const series = {status:"ready", unit:"°C", timeZone:"UTC", points:[{time:day.toISOString(), high:24, low:19, value:24, condition:"rainy"}]};
  const forecasts = {item:{anchor:"seriesStart",offset:0,count:3,field:"value"}};
  const samples = [
    ["nocturne","cinematic","rain","rainy",".weather-instrument-rail","ol",38],
    ["storybook","collage","sunHalo","sunny",".weather-sticker-board","ol",1],
    ["editorial","ledger","none","cloudy",".weather-print-masthead","table",0],
    ["afterglow","panorama","none","clear-night",".weather-panorama-overlay","ol",0],
    ["alpine","fieldnotes","snow","snowy",".weather-field-content","ol",42],
  ];
  const hierarchy = new Set();
  try {
    for (const [look,layout,effect,condition,selector,format,particles] of samples) {
      preference = false;
      data.condition = ready(condition);
      const {card,painter}=renderWeatherCard({title:look,weather:{look,layout,effect,...roles},root:{children}}, {
        read:(key)=>data[key],bind:()=>{}, icons:bundledIcons,locale:"zh-Hant",allowsMotion:()=>true,
        render:(node,chosenLayout)=>{
          assert.equal(node.id,"forecast");
          assert.equal(chosenLayout,layout);
          const forecast=document.createElement("section");
          renderWeatherForecast(forecast,forecasts,series,{locale:"zh-Hant",timeZone:"UTC",icons:bundledIcons,layout});
          return forecast;
        },
      });
      hierarchy.add(Array.from(card.children).map((node)=>node.className).join(" "));
      assert.equal(card.dataset.weatherLayout,layout);
      assert.ok(card.querySelector(selector));
      assert.ok(card.querySelector(".weather-forecast " + format));
      assert.equal(card.querySelectorAll(".weather-forecast .series-day").length,3);
      assert.equal(card.querySelectorAll(".weather-forecast .series-day .weather-low")[0].textContent,"19 °C");
      assert.equal(card.querySelectorAll(".weather-forecast .series-day .weather-low")[1].textContent,"無法取得");
      assert.equal(card.querySelectorAll(".weather-atmosphere i").length,particles);
      const glyph=card.querySelector(".weather-silhouette svg");
      assert.ok(glyph);
      if (["storybook","editorial"].includes(look)) assert.ok(glyph.querySelectorAll("path").length > 4);
      if (["nocturne","afterglow","alpine"].includes(look)) assert.ok(card.querySelector(".weather-landscape"));
      if (layout==="ledger") assert.deepEqual(Array.from(card.querySelectorAll("th"),node=>node.textContent),["日期","天氣","最高","最低"]);
      preference = true;
      painter.motionChanged();
      assert.equal(card.querySelector(".weather-art").dataset.playback,"static");
      assert.equal(card.querySelector(".weather-silhouette svg"),glyph);
      painter.dispose();
    }
    assert.equal(hierarchy.size,5);
  } finally {
    await env.happyDOM.close();
  }
});

test("moon art has a bounded inset in print and full-bleed scenes and follows live condition", async () => {
  const env = new Window();
  globalThis.document = env.document;
  globalThis.matchMedia = () => ({matches: false, addEventListener() {}, removeEventListener() {}});
  const styles = document.createElement("style");
  styles.textContent = readFileSync(new URL("../custom_components/urdash/frontend/panel.css", import.meta.url), "utf8");
  document.head.append(styles);
  const roles = {conditionId:"condition", temperatureId:"temperature", humidityId:"humidity", forecastId:"forecast"};
  const values = {temperature:ready(21,"°C"), humidity:ready(76,"%")};
  const root = {children:Object.values(roles).map(id => ({id,bindingId:id}))};
  try {
    for (const [look,layout] of [["editorial","ledger"],["afterglow","panorama"],["nocturne","cinematic"]]) {
      values.condition = ready("clear-night");
      const binds = new Map();
      const {card,painter} = renderWeatherCard({title:"夜間天氣", weather:{look,layout,effect:"none",...roles},root},{
        read:key => values[key], bind:(key,update) => binds.set(key,update),
        render:() => document.createElement("section"), icons:bundledIcons,
        locale:"zh-Hant", allowsMotion:() => true, layered:true,
      });
      document.body.append(card);
      if (layout === "ledger") {
        assert.ok(card.querySelector(".weather-observation > .weather-ledger-current .weather-art"));
        assert.ok(card.querySelector(".weather-observation > .weather-forecast"));
      }
      const holder = card.querySelector('.weather-silhouette[data-weather-glyph="moon"]');
      const glyph = holder.querySelector('svg[data-icon="moon"]');
      assert.equal(glyph.getAttribute("viewBox"), "-4 -4 40 40");
      assert.equal(glyph.getAttribute("preserveAspectRatio"), "xMidYMid meet");
      assert.equal(env.getComputedStyle(holder).inlineSize, "clamp(3rem, 11cqi, 7rem)");
      assert.equal(env.getComputedStyle(holder).aspectRatio, "1 / 1");
      assert.equal(env.getComputedStyle(glyph).overflow, "hidden");
      values.condition = ready("cloudy");
      binds.get("condition")();
      assert.equal(holder.dataset.weatherGlyph, "cloud");
      assert.equal(holder.querySelector("svg").dataset.icon, "cloud");
      values.condition = {status:"unavailable"};
      binds.get("condition")();
      assert.equal(holder.hasAttribute("data-weather-glyph"), false);
      assert.equal(holder.textContent, "—");
      painter.dispose();
      card.remove();
    }
  } finally {
    await env.happyDOM.close();
  }
});

test("detailed weather keeps real intraday steps, missing values and localized conditions", async (t) => {
  const env = new Window();
  globalThis.document = env.document;
  t.after(() => env.happyDOM.close());
  const host = document.createElement("div");
  const series = {status:"ready",unit:"°C",precipitationUnit:"mm",windUnit:"m/s",timeZone:"Asia/Taipei",points:[
    {time:"2026-12-01T12:00:00Z",value:0,condition:"partlycloudy",precipitation:0,windSpeed:3.5},
    {time:"2026-12-01T15:00:00Z",condition:"clear-night"},
  ]};
  for (const layout of ["ledger","panorama"]) {
    renderWeatherForecast(host,{type:"chart"},series,{locale:"zh-Hant",icons:bundledIcons,layout,details:true});
    assert.deepEqual([...host.querySelectorAll("time")].map(el=>el.textContent),["20:00","23:00"]);
    assert.match(host.textContent,/局部多雲/);
    assert.match(host.textContent,/晴夜/);
    assert.match(host.textContent,/風速 3.5 m\/s/);
    assert.deepEqual([...host.querySelectorAll(".weather-low")].map(el=>el.textContent),["0 mm","—"]);
    assert.deepEqual([...host.querySelectorAll(".weather-high")].map(el=>el.textContent),["0 °C","—"]);
  }
  const ids={conditionId:"sky",temperatureId:"temp",humidityId:"rh"};
  const {card,painter}=renderWeatherCard({title:"天氣",weather:{look:"afterglow",layout:"panorama",effect:"none",details:true,...ids},root:{children:Object.values(ids).map(id=>({id,bindingId:id}))}}, {
    read:key=>({sky:{...ready("clear-night",""),windSpeed:4.5,windUnit:"m/s"},temp:ready(24,"°C")})[key],
    icons:bundledIcons,locale:"zh-Hant",bind:()=>{},allowsMotion:()=>false,render:assert.fail,
  });
  assert.equal(card.querySelector(".weather-condition").textContent,"晴夜");
  assert.equal(card.querySelector(".weather-humidity-value").textContent,"—");
  assert.equal(card.querySelector(".weather-wind").textContent,"風速 4.5 m/s");
  painter.dispose();
});

test("live weather routes current conditions without restarting on readings, and clears on loss", async (t) => {
  const env = new Window();
  Object.assign(globalThis, {document:env.document, IntersectionObserver:undefined});
  let reduced = false, allowed = true;
  globalThis.matchMedia = () => ({get matches(){return reduced;}, addEventListener(){}, removeEventListener(){}});
  t.after(async () => { await env.happyDOM.close(); });
  const ids = {conditionId:"current", temperatureId:"temperature", humidityId:"humidity"};
  const data = {current:ready("sunny"), temperature:ready(20), humidity:ready(71)};
  const bindings = new Map();
  for (const [look, layout, effect, steps] of [
    ["nocturne","cinematic","live", [["rainy","drop",42],["rainy","trail",13],["clear-night","star",30]]],
    ["alpine","fieldnotes","live", [["snowy","flake",58],["sunny","sun",1]]],
    ["storybook","collage","live", [["sunny","cloud",2],["cloudy","cloud",7]]],
    ["storm","cinematic","precipitation", [["lightning-rainy","glow",1],["rainy","glow",0],["sunny",null,0]]],
    ["coast","panorama","live", [["sunny","glint",47],["cloudy","wave",5],["rainy","ring",23]]],
  ]) {
    const {card,painter}=renderWeatherCard({
      title:"即時天氣", weather:{look,layout,effect,...ids},
      root:{children:Object.values(ids).map(id=>({id,bindingId:id}))},
    }, {read:id=>data[id],bind:(id,fn)=>bindings.set(id,fn),render:assert.fail,
      icons:bundledIcons,locale:"zh-Hant",allowsMotion:()=>allowed});
    const scene=card.querySelector(".weather-art");
    const layer=scene.querySelector(".weather-atmosphere");
    for (const [condition,kind,count] of steps) {
      data.current=ready(condition);
      bindings.get("current")();
      assert.equal(kind ? layer.querySelectorAll(".wx-"+kind).length : layer.childElementCount,count);
      const first=layer.firstChild;
      bindings.get("temperature")();
      bindings.get("current")();
      assert.equal(layer.firstChild,first);
      allowed=false;
      painter.motionChanged();
      assert.equal(scene.dataset.playback,"static");
      allowed=true;
      reduced=true;
      painter.motionChanged();
      assert.equal(scene.dataset.playback,"static");
      reduced=false;
      painter.motionChanged();
      assert.equal(scene.dataset.playback,"playing");
    }
    for (const reading of [ready("unknown"), {status:"unavailable"}, {status:"forbidden"}]) {
      data.current=reading;
      bindings.get("current")();
      assert.equal(layer.childElementCount,0);
      assert.equal(scene.hasAttribute("data-weather-effect"),false);
    }
    painter.dispose();
  }
});

test("weather editing keeps units, wind, updates and role ordering across the five designs",async t=>{
  const env=new Window();
  globalThis.document=env.document;
  globalThis.matchMedia=()=>({matches:true,addEventListener(){},removeEventListener(){}});
  t.after(()=>env.happyDOM.close());
  const ids={conditionId:"current",temperatureId:"temperature",humidityId:"humidity"};
  const values={current:{...ready("rainy"),windSpeed:5,windUnit:"m/s"},temperature:ready(25,"°C"),humidity:ready(61,"%")};
  for(const layout of ["cinematic","collage","ledger","fieldnotes","panorama"]){
    const callbacks=new Map(), nodes=new Map();
    const children=Object.values(ids).map(id=>({type:"value",id,bindingId:id}));
    Object.assign(children[0],{readingLabel:"風",readingScale:85});
    Object.assign(children[1],{readingLabel:"窗外氣溫",readingIcon:"sun"});
    Object.assign(children[2],{hideIcon:true,readingLabel:"相對濕度"});
    const root={children,cardOrder:[["humidity","temperature"]]};
    const {card,painter}=renderWeatherCard({title:"天氣",weather:{layout,details:true,look:"nocturne",effect:"none",...ids},root},{
      bind:(id,callback)=>callbacks.set(id,callback),read:id=>values[id],register:(n,e)=>nodes.set(n.id,e),
      icons:bundledIcons,locale:"zh-Hant",allowsMotion:()=>false,
    });
    const temp=card.querySelector(".weather-temperature");
    assert.match(temp.getAttribute("aria-label"),/窗外氣溫.*°C/);
    assert.equal(card.querySelector(".weather-wind-value").textContent,"5 m/s");
    assert.ok(nodes.get("temperature").querySelector(".bundled-node-icon"));
    assert.ok(!nodes.get("humidity").querySelector("svg"));
    assert.ok(card.textContent.indexOf("61%")<card.textContent.indexOf("窗外氣溫"));
    values.temperature=ready(0,"°C");
    callbacks.get("temperature")();
    assert.match(temp.textContent,/0\s*°C/);
    values.temperature={status:"unavailable"};
    callbacks.get("temperature")();
    assert.equal(temp.textContent,"—");
    values.temperature=ready(25,"°C");
    painter.dispose();
  }
});

test("opt-in daily and hourly details keep units, zero and full accessible names across refreshes", async t=>{
  const env=new Window();
  globalThis.document=env.document;
  t.after(()=>env.happyDOM.close());
  const host=document.createElement("div");
  const item={anchor:"seriesStart",count:1,offset:0,field:"value"};
  const sample={time:"2026-12-03T00:00:00Z",value:21,precipitation:0,windSpeed:2.9};
  const series={status:"ready",unit:"°C",precipitationUnit:"mm",windUnit:"m/s",points:[sample]};
  for (const layout of ["cinematic","collage","ledger","fieldnotes","panorama"]) {
    for (const type of ["chart","seriesDay"]) {
      const options={locale:"zh-Hant",timeZone:"UTC",icons:bundledIcons,layout,details:true};
      const node={type,item};
      renderWeatherForecast(host,node,series,options);
      const before=host.innerHTML;
      assert.match(host.textContent,/風速 2.9 m\/s/);
      assert.equal(host.querySelector(".forecast-metric"),null);
      for (const mode of ["text","icon","both"]) {
        const edited={...node,rainLabelMode:mode,windLabelMode:"icon"};
        renderWeatherForecast(host,edited,series,options);
        const rain=host.querySelector('[data-metric="rain"]');
        const wind=host.querySelector('[data-metric="wind"]');
        assert.equal(rain.textContent,mode==="icon" ? "0 mm" : "降水量 0 mm");
        assert.equal(rain.getAttribute("aria-label"),"降水量 0 mm");
        assert.equal(rain.querySelectorAll('svg[data-icon="water"]').length,mode==="text"?0:1);
        assert.equal(wind.textContent,"2.9 m/s");
        assert.equal(wind.getAttribute("aria-label"),"風速 2.9 m/s");
        assert.ok(wind.querySelector('svg[data-icon="wind"] path[d]'));
        renderWeatherForecast(host,edited,{...series,points:[{...sample,windSpeed:null,precipitation:0.1}]},options);
        assert.ok(host.querySelector('[aria-label="降水量 0.1 mm"]'));
        assert.ok(host.querySelector('[aria-label="風速 —"]'));
      }
      renderWeatherForecast(host,node,series,options);
      assert.equal(host.innerHTML,before);
    }
  }
});

test("forecast overrides apply to one series, preserve units and dates, and never invent unavailable days",async t=>{
  const env=new Window();
  globalThis.document=env.document;
  t.after(()=>env.happyDOM.close());
  const host=document.createElement("div");
  const current={type:"seriesDay",item:{anchor:"seriesStart",count:3,offset:0,field:"value"}};
  const points=Array.from({length:5},(_,i)=>({
    time:"2026-12-0"+(i+1)+"T04:00:00Z",condition:"rainy",value:21+i,low:15+i,
    precipitation:i,windSpeed:2.9,precipitationProbability:40+i,
  }));
  const series={status:"ready",unit:"°C",precipitationUnit:"mm",windUnit:"m/s",points};
  const edited={...current,forecastDays:5,forecastDensity:"compact",forecastFields:["condition","temperature","low","rain"]};
  for(const layout of ["cinematic","panorama","fieldnotes","collage","ledger"]){
    const options={locale:"zh-Hant",timeZone:"UTC",icons:bundledIcons,layout,details:true};
    const render=(node,data=series)=>renderWeatherForecast(host,node,data,options);
    render(current);
    assert.equal(host.querySelectorAll(".series-day").length,3);
    assert.match(host.textContent,/風速/);
    const initial=host.innerHTML;
    render(edited);
    assert.ok(host.querySelector('[data-forecast-density="compact"]'));
    const days=host.querySelectorAll(".series-day");
    assert.equal(days.length,5);
    assert.equal(days[4].querySelector(".weather-high").textContent,"25 °C");
    assert.equal(days[4].querySelector(".weather-low").textContent,"19 °C");
    assert.equal(days[0].querySelector("[data-metric=rain]").getAttribute("aria-label"),"降水量 0 mm");
    assert.doesNotMatch(host.textContent,/風速|m\/s|降雨機率/);
    render(edited,{...series,points:points.slice(0,3)});
    assert.equal(host.querySelectorAll(".series-day").length,5);
    assert.equal(host.querySelectorAll("[data-metric=rain]")[4].textContent,"降水量 —");
    render({...edited,forecastDensity:"detailed",rainLabelMode:"icon",forecastFields:["rain","probability"]});
    assert.equal(host.querySelector(".weather-high,.weather-low,.bundled-forecast"),null);
    assert.ok(host.querySelector("svg[data-icon=water]"));
    assert.equal(host.querySelector("[data-metric=probability]").textContent,"降雨機率 40%");
    render({type:"chart",forecastSlots:2,forecastFields:["temperature","wind"]});
    assert.equal(host.querySelectorAll(".series-day").length,2);
    assert.match(host.textContent,/風速 2.9 m\/s/);
    assert.doesNotMatch(host.textContent,/降水量/);
    render(current);
    assert.equal(host.innerHTML,initial);
  }
});
