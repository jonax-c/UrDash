import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { Window } from "happy-dom";
import { Dashboard } from "../custom_components/urdash/frontend/dashboard.js";
import { bundledTileIcon } from "../custom_components/urdash/frontend/status-tiles.js";

const contract = JSON.parse(await readFile(
  new URL("../custom_components/urdash/frontend/contract.json", import.meta.url),
));
const window = new Window({
  settings: { disableCSSFileLoading: true, disableJavaScriptFileLoading: true },
});
for (const name of ["document", "ResizeObserver"]) globalThis[name] = window[name];

test("the offline gallery shows every registered icon and both variants where available", async () => {
  const page = await readFile(new URL("../docs/icon-gallery.html", import.meta.url), "utf8");
  const gallery = new window.DOMParser().parseFromString(page, "text/html");
  assert.equal(gallery.querySelectorAll("main section").length, 10);
  assert.equal(gallery.querySelectorAll(".icon-card").length, Object.keys(contract.bundledIcons).length + 2);
  assert.equal(gallery.querySelectorAll("[src], link, script").length, 0);
  for (const [name, definition] of Object.entries(contract.bundledIcons)) {
    const icon = bundledTileIcon(name, definition);
    const paths = [...icon.querySelectorAll("path")].map((path) => path.getAttribute("d"));
    assert.ok(paths.length > 0, name);
    for (const path of paths) assert.match(path, /^[Mm]/, name);
    const card = gallery.getElementById("icon-" + name);
    assert.equal(card.closest("section").id, definition.category);
    assert.equal(card.querySelector("h3").textContent, name);
    assert.equal(card.querySelector(".use").textContent, definition.usage);
    for (const tone of ["light", "dark"]) {
      const galleryPaths = [...card.querySelectorAll("." + tone + " path")].map((path) => path.getAttribute("d"));
      assert.deepEqual(galleryPaths, paths, name);
    }
  }
});

test("a registered icon is decorative while bindings and simulated and published controls still work", async () => {
  for (const preview of [true, false]) {
    const host = document.createElement("section");
    const calls = [], notices = [];
    const dashboard = new Dashboard(host, contract, (...args) => {
      calls.push(args);
      return { status: "accepted" };
    }, (message) => notices.push(message), preview, "en");
    document.body.append(host);
    dashboard.event({
      kind: "snapshot",
      revisionId: "rev",
      document: {
        schemaVersion: 1,
        title: "Home",
        defaultViewId: "main",
        theme: {},
        views: [{ id: "main", title: "Home", root: { id: "root", type: "grid", columns: 2, children: [
          { id: "air", type: "value", label: "Air", bindingId: "co2", bundledIcon: "co2" },
          { id: "coffee", type: "switch", label: "Coffee", bindingId: "coffee", actionId: "power", bundledIcon: "coffeeMaker" },
        ] } }],
      },
      values: { co2: { status: "ready", value: 400, unit: "ppm" }, coffee: { status: "ready", value: false } },
      controls: { power: { enabled: true } },
    });
    const air = host.querySelector("svg[data-icon=co2]");
    const coffee = host.querySelector("svg[data-icon=coffeeMaker]");
    assert.equal(air.getAttribute("aria-hidden"), "true");
    assert.equal(coffee.getAttribute("focusable"), "false");
    assert.equal(air.parentElement.textContent, "Air");
    assert.equal(host.querySelector(".reading-value").textContent, "400 ppm");
    dashboard.event({ kind: "update", revisionId: "rev", values: { co2: { status: "ready", value: 450, unit: "ppm" } } });
    assert.equal(host.querySelector(".reading-value").textContent, "450 ppm");
    assert.equal(host.querySelector("svg[data-icon=co2]"), air);
    const control = host.querySelector('input[type="checkbox"]');
    assert.equal(control.closest("label").querySelector("strong").textContent, "Coffee");
    control.checked = true;
    await control.onchange();
    assert.deepEqual(calls, preview ? [] : [["rev", "power", true]]);
    assert.match(notices.at(-1), preview ? /Simulated/ : /Command accepted/);
    dashboard.dispose();
    host.remove();
  }
});
