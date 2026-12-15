// What the dose animations cost, on a slow phone.
//
// Loads the status card of the demo in a headless Chrome with a phone
// viewport and the CPU slowed down four times (Emulation.setCPUThrottlingRate),
// and measures, for each case:
//   - CPU: share of the main thread busy with tasks (Performance.getMetrics,
//     TaskDuration over wall time) for MEASURE_MS;
//   - fps: frames the page produced in FPS_MS, counted with
//     requestAnimationFrame in a separate window (the counter itself makes
//     frames, so it is not running while the CPU is measured);
//   - the CSS animations running on the dose elements (bubbles, rotor, drops,
//     trail), which must be zero when no dose is under way and when the card
//     is off screen.
// The cases with a dose force the level (force_animation), so that the
// detection of slow devices does not step it down while it is measured;
// the last case shows what that detection decides on its own.
//
// Usage: npm run build && npm run perf
//        CHROME_BIN=/path/to/chrome npm run perf
import { sleep, start } from "./cdp.mjs";

const PORT = Number(process.env.PORT || 8145);
const THROTTLE = Number(process.env.THROTTLE || 4);
const MEASURE_MS = Number(process.env.MEASURE_MS || 10000);
const FPS_MS = 5000;

const BASE = "view=status&width=380&now=13:40";
const CASES = [
  { name: "full, dosing", query: `${BASE}&dose=both&anim=full&force=1` },
  { name: "simple, dosing", query: `${BASE}&dose=both&anim=simple&force=1` },
  { name: "off, dosing", query: `${BASE}&dose=both&anim=off` },
  { name: "full, at rest", query: `${BASE}&dose=none&anim=full&force=1` },
  { name: "off, at rest", query: `${BASE}&dose=none&anim=off` },
];

const DOSE_ANIMATIONS = `(function () {
  var root = document.querySelector("poolwise-card").shadowRoot;
  var running = 0, paused = 0;
  root.querySelectorAll(".bubble, .rotor, .drop, .trail").forEach(function (node) {
    node.getAnimations().forEach(function (animation) {
      if (animation.playState === "running") running++;
      else if (animation.playState === "paused") paused++;
    });
  });
  return { running: running, paused: paused, cardClass: root.querySelector("ha-card").className.trim() };
})()`;

const COUNT_FRAMES = `new Promise(function (resolve) {
  var frames = 0, first = 0;
  function step(time) {
    if (!first) first = time;
    frames++;
    if (time - first < ${FPS_MS}) requestAnimationFrame(step);
    else resolve((frames - 1) / ((time - first) / 1000));
  }
  requestAnimationFrame(step);
})`;

async function metrics(tab) {
  const { metrics: list } = await tab.send("Performance.getMetrics");
  return Object.fromEntries(list.map((item) => [item.name, item.value]));
}

async function measure(chrome, item) {
  const tab = await chrome.openTab();
  try {
    await tab.send("Page.bringToFront");
    await tab.send("Emulation.setDeviceMetricsOverride", {
      width: 412,
      height: 915,
      deviceScaleFactor: 2,
      mobile: true,
    });
    await tab.send("Emulation.setCPUThrottlingRate", { rate: THROTTLE });
    await tab.send("Performance.enable", { timeDomain: "timeTicks" });
    await tab.open(item.query);
    await sleep(2500);
    const animations = await tab.evaluate(DOSE_ANIMATIONS);
    const cpuBefore = await chrome.processCpu();
    const before = await metrics(tab);
    await sleep(MEASURE_MS);
    const after = await metrics(tab);
    const cpuAfter = await chrome.processCpu();
    const wall = after.Timestamp - before.Timestamp;
    const busy = (name) => after[name] - before[name];
    const processes = (type) => ((cpuAfter[type] || 0) - (cpuBefore[type] || 0)) / wall * 100;
    const total = Object.keys(cpuAfter).reduce((sum, type) => sum + processes(type), 0);
    const fps = await tab.evaluate(COUNT_FRAMES);
    // Off screen: the card is pushed out of the viewport.
    await tab.evaluate('document.getElementById("stage").style.marginTop = "4000px"');
    await sleep(600);
    const offScreen = await tab.evaluate(DOSE_ANIMATIONS);
    return {
      name: item.name,
      main: (busy("TaskDuration") / wall) * 100,
      style: (busy("RecalcStyleDuration") / wall) * 100,
      renderer: processes("renderer"),
      gpu: processes("GPU"),
      total,
      fps,
      running: animations.running,
      offScreen: offScreen.running,
      offScreenPaused: offScreen.paused,
      cardClass: offScreen.cardClass,
    };
  } finally {
    await tab.close();
  }
}

const pad = (text, width) => String(text).padEnd(width);

async function pass(title, flags) {
  const chrome = await start(PORT, flags);
  let failed = false;
  try {
    console.log(`\n${title}`);
    console.log(`Browser: ${chrome.browser}${flags.length ? ` ${flags.join(" ")}` : ""}`);
    console.log(`CPU throttled ${THROTTLE}×, 412 × 915 mobile viewport, ${MEASURE_MS / 1000} s per case\n`);
    const rows = [];
    for (const item of CASES) rows.push(await measure(chrome, item));
    console.log(
      `${pad("case", 16)}${pad("main %", 8)}${pad("style %", 9)}${pad("renderer %", 12)}${pad("GPU %", 8)}${pad("all %", 8)}${pad("fps", 6)}${pad("dose anim.", 12)}off screen`,
    );
    for (const row of rows) {
      console.log(
        `${pad(row.name, 16)}${pad(row.main.toFixed(1), 8)}${pad(row.style.toFixed(1), 9)}${pad(row.renderer.toFixed(1), 12)}${pad(row.gpu.toFixed(1), 8)}${pad(row.total.toFixed(1), 8)}${pad(row.fps.toFixed(0), 6)}${pad(row.running, 12)}${row.offScreen} running, ${row.offScreenPaused} paused`,
      );
    }
    console.log("");
    for (const row of rows.filter((item) => item.name.includes("rest"))) {
      const ok = row.running === 0;
      failed = failed || !ok;
      console.log(`${ok ? "ok  " : "FAIL"} ${row.name}: ${row.running} dose animations running`);
    }
    for (const row of rows) {
      const ok = row.offScreen === 0;
      failed = failed || !ok;
      console.log(`${ok ? "ok  " : "FAIL"} ${row.name}: ${row.offScreen} dose animations running off screen`);
    }
    // What the detection of slow devices decides on its own.
    const detected = await measure(chrome, { name: "full, detected", query: `${BASE}&dose=both&anim=full` });
    console.log(`full without force_animation, after its frame sample: "${detected.cardClass.replace(/\s+/g, " ")}"`);
  } finally {
    await chrome.stop();
  }
  return failed;
}

// Current Chrome runs these transform and opacity animations on the
// compositor; old WebViews may not. The second pass forces them onto the
// main thread, which is the worst case for a wall tablet.
const failed = [
  await pass("Animations on the compositor (current Chrome)", []),
  await pass("Animations on the main thread (as an old WebView may run them)", ["--disable-threaded-animation"]),
].some(Boolean);
process.exit(failed ? 1 : 0);
