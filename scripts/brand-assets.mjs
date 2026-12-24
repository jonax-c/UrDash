// Offline exporter. The shipped PNGs require neither fonts nor librsvg in HA.
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const component = new URL("../custom_components/urdash/", import.meta.url);
const mark = readFileSync(new URL("frontend/mark.svg", component), "utf8");
const output = new URL("brand/", component);
mkdirSync(output, { recursive: true });

// Outlined UrDash lettering on the mark's 32-unit grid, with an 8-unit gap.
// Keep the counters open when a header scales down to the size of a list row.
const wordmark = `
  <g fill-rule="evenodd">
    <path d="M40 7h4.6v10.7c0 2.5 1.2 3.8 3.6 3.8s3.6-1.3 3.6-3.8V7h4.6v10.8c0 4.9-3.1 7.7-8.2 7.7S40 22.7 40 17.8Z"/>
    <path d="M59 11.4h4.2v2.7c.7-2.3 2.6-3.4 5.1-2.9v4.1c-2.8-.6-4.9.5-4.9 3.4V25H59Z"/>
    <path d="M70.2 7h7c5.9 0 9.3 3.2 9.3 9s-3.4 9-9.3 9h-7Zm4.6 3.8v10.4h2.1c3.4 0 4.9-1.7 4.9-5.2s-1.5-5.2-4.9-5.2Z"/>
    <path d="M88.3 15.6c.3-3 2.8-4.6 6.5-4.6 4.3 0 6.4 1.8 6.4 5.3V25H97v-1.7c-.9 1.4-2.3 2.1-4.4 2.1-2.8 0-4.8-1.5-4.8-4.2 0-3 2.3-4 5.6-4.4l3.5-.4v-.5c0-1.2-.7-1.8-2.2-1.8-1.3 0-2 .5-2.2 1.5Zm8.6 3.3-2.5.4c-1.6.2-2.3.7-2.3 1.6 0 1 .8 1.5 2 1.5 1.6 0 2.8-1.1 2.8-2.6Z"/>
    <path d="M115.7 15.5h-4.1c-.2-1-1-1.5-2.2-1.5-1.1 0-1.8.4-1.8 1.1 0 .8.7 1.1 3 1.5 3.8.7 5.4 1.7 5.4 4.2 0 2.9-2.6 4.6-6.5 4.6s-6.2-1.5-6.6-4.6h4.3c.2 1 1.1 1.6 2.4 1.6s2.1-.4 2.1-1.2c0-.7-.6-1-3-1.5-3.7-.7-5.4-1.7-5.4-4.2 0-2.8 2.4-4.5 6.2-4.5 3.7 0 5.9 1.6 6.2 4.5Z"/>
    <path transform="translate(.3 0)" d="M118 6.5h4.4v7c.8-1.6 2.2-2.5 4.3-2.5 3.2 0 5 2.1 5 5.6V25h-4.4v-7.7c0-1.8-.8-2.7-2.3-2.7s-2.6 1.1-2.6 2.9V25H118Z"/>
  </g>`;

for (const dark of [false, true]) {
  const icon = dark ? mark.replace("#303fc5", "#4b5be3") : mark;
  const ink = dark ? "#f6f6f1" : "#191d3b";
  const logo = icon.replace("0 0 32 32", "0 0 132 32")
    .replace("</svg>", `<g fill="${ink}">${wordmark}</g></svg>`);
  for (const [kind, svg] of Object.entries({ icon, logo })) {
    for (const height of [256, 512]) {
      const name = (dark ? "dark_" : "") + kind + (height === 512 ? "@2x" : "") + ".png";
      const png = execFileSync("rsvg-convert", ["--height", String(height)], { input: svg });
      writeFileSync(new URL(name, output), png);
    }
  }
}
