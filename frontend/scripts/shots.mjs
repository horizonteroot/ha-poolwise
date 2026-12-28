// Screenshots of the demo for the documentation, into docs/images/.
//
// Usage: npm run build && node scripts/shots.mjs [name ...]
//        CHROME_BIN=/path/to/chrome node scripts/shots.mjs
import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { sleep, start } from "./cdp.mjs";
import { flowProbe } from "./kit.mjs";

const PORT = Number(process.env.PORT || 8141);
const OUT = fileURLToPath(new URL("../../docs/images/", import.meta.url));

// clip: "card" (the whole card), "top" (header and pool), "both" (the stage)
// or a selector inside the card (that part alone).
// run: something to do on the page first, such as reading a photo of the kit.
// tap: a pill to tap first, to show the detail of its dose or the dialog of
// the pump. The background effects are full unless the shot says otherwise:
// what the card would pick by itself depends on the machine taking the shot.
const SHOTS = [
  { name: "card-status", query: "view=status" },
  { name: "card-status-light", query: "view=status&theme=auto&mode=light" },
  { name: "card-status-es", query: "view=status&lang=es" },
  { name: "card-care", query: "view=status&dose=none&care=issues" },
  { name: "card-manual", query: "view=status&dose=none&hours=manual" },
  { name: "card-by-hand", query: "view=status&dose=none&care=byhand" },
  { name: "card-alkalinity", query: "view=status&dose=none&care=alkalinity&width=420", clip: ".care" },
  { name: "card-alkalinity-estimated", query: "view=status&dose=none&care=alkalinity_estimated&width=420", clip: ".care" },
  { name: "card-charts", query: "view=charts", tag: "poolwise-chart-card", hover: 0.925 },
  { name: "card-dose-progress", query: "view=status&dose=progress", clip: "top", tap: ".pill.acid" },
  { name: "card-dose-external", query: "view=status&dose=external", clip: "top", tap: ".pill.acid" },
  { name: "card-dose-unknown", query: "view=status&dose=unknown", clip: "top", tap: ".pill.acid" },
  { name: "card-dose-mixing", query: "view=status&dose=mixing", clip: "top" },
  { name: "card-dose-mixing-paused", query: "view=status&dose=mixing_paused", clip: "top" },
  { name: "card-dose-last", query: "view=status&dose=response", clip: "top" },
  { name: "card-dose-last-es", query: "view=status&dose=last&lang=es", clip: "top" },
  { name: "card-dose-no-flow", query: "view=status&dose=no_flow", clip: "top" },
  { name: "card-priming", query: "view=status&dose=priming", clip: "top" },
  { name: "card-prime-ask", query: "view=status&dose=none&width=420", clip: ".prime-dialog", tap: ".bottle.chlorine .prime-button" },
  { name: "card-safety-stop", query: "view=status&dose=none&care=stop&width=420", clip: ".safety-alert" },
  { name: "card-reading-settling", query: "view=status&flow=settling&dose=none&width=420", clip: ".gauges" },
  { name: "card-flow-offset", query: "view=status&offset=running&dose=none&width=420", clip: ".gauges" },
  { name: "card-flow-offset-estimated", query: "view=status&offset=started&dose=none&width=420", clip: ".gauges" },
  { name: "card-dose-full", query: "view=status&dose=both&anim=full&force=1", clip: "top" },
  { name: "card-no-pumps", query: "view=status&pumps=none&dose=none" },
  { name: "card-single-pump", query: "view=status&pumps=chlorine&dose=both&anim=full&force=1" },
  { name: "card-colours-dark", query: "view=status&theme=auto&mode=dark" },
  { name: "card-colours-light", query: "view=status&theme=auto&mode=light&dose=both" },
  { name: "card-effects-full", query: "view=status&dose=none&effects=full", clip: "top" },
  { name: "card-effects-light", query: "view=status&dose=none&effects=light", clip: "top" },
  { name: "card-effects-off", query: "view=status&dose=none&effects=off", clip: "top" },
  { name: "card-pump-button", query: "view=status&flow=off&dose=none", clip: "top", tap: ".pump-chip" },
  { name: "card-suction", query: "view=status&dose=none&suction=cleaner", clip: "top" },
  { name: "card-suction-menu", query: "view=status&dose=none&suction=cleaner", clip: "top", tap: ".suction-chip" },
  { name: "card-kit-photo-marks", query: "view=status&kit=task&width=420", clip: "poolwise-kit-photo", run: flowProbe([]) },
  { name: "card-kit-photo", query: "view=status&kit=ai&width=420", clip: "poolwise-kit-photo", run: flowProbe(["analyse"]) },
  { name: "card-kit-photo-range", query: "view=status&kit=range&width=420", clip: "poolwise-kit-photo", run: flowProbe(["analyse"]) },
  { name: "card-kit-photo-above", query: "view=status&kit=above&width=420", clip: "poolwise-kit-photo", run: flowProbe(["analyse"]) },
  { name: "card-kit-photo-doubtful", query: "view=status&kit=retake&width=420", clip: "poolwise-kit-photo", run: flowProbe(["analyse", "log", "stop"]) },
  { name: "card-filter-question", query: "view=status&kit=none&filter=question&width=420", clip: ".tasks" },
  {
    name: "card-css-variables",
    query: "view=status&dose=both&ph_color=%23fb923c&chlorine_color=%2384cc16",
  },
];

const RECT = (tag, part) => `(function () {
  var card = document.querySelector("${tag}");
  var root = card.shadowRoot;
  var box = card.getBoundingClientRect();
  var top = box.top, bottom = box.bottom;
  if (!/^(card|top|both)$/.test("${part}")) {
    var inner = root.querySelector("${part}").getBoundingClientRect();
    return { x: inner.left - 12, y: inner.top - 12, width: inner.width + 24, height: inner.height + 24 };
  }
  if ("${part}" === "top") bottom = root.querySelector(".pool").getBoundingClientRect().bottom + 16;
  return { x: box.left - 24, y: top - 24, width: box.width + 48, height: bottom - top + (("${part}" === "top") ? 24 : 48) };
})()`;

async function shoot(tab, shot) {
  const tag = shot.tag || "poolwise-card";
  await tab.send("Emulation.setDeviceMetricsOverride", {
    width: 1400,
    height: 2400,
    deviceScaleFactor: 2,
    mobile: false,
  });
  await tab.open(/(^|&)effects=/.test(shot.query) ? shot.query : `${shot.query}&effects=full`);
  if (shot.run) await tab.evaluate(shot.run);
  if (shot.tap) {
    await tab.evaluate(
      `document.querySelector("${tag}").shadowRoot.querySelector("${shot.tap}").click()`,
    );
  }
  if (shot.hover !== undefined) {
    // Hover the first chart, to show its tooltip with the dose marks.
    const point = await tab.evaluate(`(function () {
      var svg = document.querySelector("${tag}").shadowRoot.querySelector(".chart svg");
      var box = svg.getBoundingClientRect();
      return { x: box.left + box.width * ${shot.hover}, y: box.top + box.height / 2 };
    })()`);
    await tab.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: point.x, y: point.y });
  }
  // Let the bubbles and drops get going.
  await sleep(1400);
  const clip = await tab.evaluate(RECT(tag, shot.clip || "card"));
  const { data } = await tab.send("Page.captureScreenshot", {
    format: "png",
    clip: { ...clip, scale: 1 },
  });
  writeFileSync(`${OUT}${shot.name}.png`, Buffer.from(data, "base64"));
  console.log(`  ${shot.name}.png  ${Math.round(clip.width * 2)} × ${Math.round(clip.height * 2)}`);
}

const wanted = process.argv.slice(2);
const chrome = await start(PORT);
console.log(`Browser: ${chrome.browser}`);
try {
  for (const shot of SHOTS.filter((item) => !wanted.length || wanted.includes(item.name))) {
    const tab = await chrome.openTab();
    try {
      await shoot(tab, shot);
    } finally {
      await tab.close();
    }
  }
} finally {
  await chrome.stop();
}
