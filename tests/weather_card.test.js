import assert from "node:assert/strict";
import {test} from "node:test";
import {readFileSync} from "node:fs";
import {Window} from "happy-dom";
import {renderWeatherCard} from "../custom_components/urdash/frontend/weather-card.js";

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
