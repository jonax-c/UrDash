// Exercise the actual dashboard lifecycle against a native-dialog test adapter.
// The parent opens HA's MJPEG endpoint only after /dashboard/details succeeds.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createInterface} from "node:readline";
import {Window} from "happy-dom";
import {Dashboard} from "../custom_components/urdash/frontend/dashboard.js";

const env = new Window();
for (const key of ["document","ResizeObserver"]) globalThis[key] = env[key];
const contract = JSON.parse(readFileSync("custom_components/urdash/frontend/contract.json"));
const host = document.createElement("main");
document.body.append(host);
let grant;
const bridge = [];
const board = new Dashboard(host, contract, assert.fail, assert.fail, false, "en",
  undefined, "Asia/Taipei", undefined, async (rev, key) => {
    assert.equal(key, grant.binding);
    assert.equal(rev, grant.revision);
    return grant.details;
  }, id => bridge.push(id));
for await (const line of createInterface({input:process.stdin})) {
  const event = JSON.parse(line);
  if (event.kind === "snapshot") {
    board.event(event);
    assert.ok(host.querySelector(".playback-control input:not([disabled])"));
    assert.ok(host.querySelector(".playback-control progress:not([hidden])"));
  } else if (event.kind === "open") {
    grant = event;
    await host.querySelector("button[aria-label*='details'],button[aria-label*='詳情']").onclick();
  } else if (event.kind === "leave") {
    board.showView(event.other);
  } else if (event.kind === "return") {
    board.showView(event.first);
  } else if (event.kind === "closed") {
    board.dispose();
  } else assert.fail("Unexpected event");
  process.stdout.write(JSON.stringify(bridge.splice(0))+"\n");
}
board.dispose();
await env.happyDOM.close();
