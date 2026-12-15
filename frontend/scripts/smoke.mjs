// Smoke test of the cards in a real browser, old ones included.
//
// Serves the repository, loads the demo page in a headless Chromium and reads
// the summary the page leaves in its DOM (?test=1). No dependencies: the
// browser is driven through its DevTools protocol with the WebSocket of Node.
//
// Usage: node scripts/smoke.mjs            (looks for an installed Chrome)
//        CHROME_BIN=/path/to/chrome node scripts/smoke.mjs
//        node scripts/smoke.mjs --bundle=/frontend/old.js --expect-broken
//          (checks that a bundle does NOT load: used to confirm a diagnosis)
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const PORT = Number(process.env.PORT || 8137);
const DEBUG_PORT = PORT + 1;
const DEBUG = `http://127.0.0.1:${DEBUG_PORT}`;
const args = process.argv.slice(2);
const option = (name) => {
  const found = args.find((arg) => arg.startsWith(`--${name}=`));
  return found ? found.slice(name.length + 3) : null;
};
const bundle = option("bundle");
const expectBroken = args.includes("--expect-broken");

const CANDIDATES = [
  process.env.CHROME_BIN,
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/Applications/Chromium.app/Contents/MacOS/Chromium",
  "/usr/bin/google-chrome",
  "/usr/bin/google-chrome-stable",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
].filter(Boolean);
const chrome = CANDIDATES.find((path) => existsSync(path));
if (!chrome) {
  console.error("No Chrome or Chromium found: set CHROME_BIN.");
  process.exit(2);
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function until(action, what, timeout = 30000) {
  const deadline = Date.now() + timeout;
  for (;;) {
    try {
      const result = await action();
      if (result) return result;
    } catch {
      // Not there yet.
    }
    if (Date.now() > deadline) throw new Error(`Timed out waiting for ${what}`);
    await sleep(200);
  }
}

/** One DevTools session with a new tab. */
async function openTab() {
  // Current browsers want PUT here; old ones only know GET.
  let response = await fetch(`${DEBUG}/json/new?about:blank`, { method: "PUT" });
  if (!response.ok) response = await fetch(`${DEBUG}/json/new?about:blank`);
  const target = await response.json();
  const socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.addEventListener("open", resolve, { once: true });
    socket.addEventListener("error", () => reject(new Error("DevTools socket failed")), { once: true });
  });
  const pending = new Map();
  const log = [];
  let next = 0;
  socket.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    if (message.id && pending.has(message.id)) {
      pending.get(message.id)(message);
      pending.delete(message.id);
    } else if (message.method === "Runtime.exceptionThrown") {
      const details = message.params.exceptionDetails;
      log.push(`${details.text} ${(details.exception && details.exception.description) || ""}`.trim());
    } else if (message.method === "Runtime.consoleAPICalled" && message.params.type === "error") {
      log.push(message.params.args.map((item) => item.description || item.value).join(" "));
    } else if (message.method === "Log.entryAdded" && message.params.entry.level === "error") {
      log.push(message.params.entry.text);
    }
  });
  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const id = ++next;
      const timer = setTimeout(() => reject(new Error(`${method} got no answer`)), 15000);
      pending.set(id, (message) => {
        clearTimeout(timer);
        resolve(message);
      });
      socket.send(JSON.stringify({ id, method, params }));
    });
  const close = async () => {
    socket.close();
    await fetch(`${DEBUG}/json/close/${target.id}`).catch(() => undefined);
  };
  return { send, close, log };
}

// Old browsers must be able to run this: no optional chaining here.
const READ_SUMMARY =
  "(function () { var node = document.getElementById('smoke'); return node ? node.textContent : null; })()";

// A state update while a dose is animated: the bubbles and the waves must
// keep their nodes and their animations (not restart them). Needs
// Element.getAnimations (Chromium 84 and later); older ones skip it.
const RESTART_PROBE = `(function () {
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var bubble = root.querySelector(".dosing.flow .bubble");
  var wave = root.querySelector(".wave");
  if (!bubble || !wave || typeof bubble.getAnimations !== "function") return Promise.resolve(JSON.stringify({ skipped: true }));
  var a0 = bubble.getAnimations()[0];
  var w0 = wave.getAnimations()[0];
  // Nothing is animated here (reduced motion, or a browser that lists none).
  if (!a0 || !w0) return Promise.resolve(JSON.stringify({ skipped: true }));
  var t0 = a0.currentTime;
  var u0 = w0.currentTime;
  var id = "sensor.poolwise_acid_dose";
  var states = Object.assign({}, card.hass.states);
  states[id] = Object.assign({}, states[id], { attributes: Object.assign({}, states[id].attributes, { volume_ml: 150 }) });
  card.hass = Object.assign({}, card.hass, { states: states });
  return card.updateComplete
    .then(function () { return new Promise(function (resolve) { setTimeout(resolve, 300); }); })
    .then(function () {
      var a1 = bubble.getAnimations()[0];
      var w1 = wave.getAnimations()[0];
      // The card stepped the animations down by itself (a slow machine).
      if (!a1 || !w1) return JSON.stringify({ skipped: true });
      return JSON.stringify({
        sameNodes: root.querySelector(".dosing.flow .bubble") === bubble && root.querySelector(".wave") === wave,
        sameAnimations: a1 === a0 && w1 === w0,
        advanced: a1.currentTime > t0 && w1.currentTime > u0,
        pill: root.querySelector(".pill.acid").textContent.replace(/\\s+/g, " ").trim(),
      });
    });
})()`;

async function probe(query, expression) {
  const extra = bundle ? `&bundle=${encodeURIComponent(bundle)}` : "";
  const url = `http://127.0.0.1:${PORT}/frontend/demo/?test=1&${query}${extra}`;
  const tab = await openTab();
  try {
    await tab.send("Runtime.enable");
    await tab.send("Page.navigate", { url });
    await until(
      async () => (await tab.send("Runtime.evaluate", { expression: READ_SUMMARY, returnByValue: true })).result.result.value,
      `the summary of ${query}`,
    );
    const answer = await tab.send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
    if (answer.result.exceptionDetails || typeof answer.result.result.value !== "string") {
      throw new Error(`the probe of ${query} failed: ${JSON.stringify(answer.result.exceptionDetails || answer.result.result)}`);
    }
    return JSON.parse(answer.result.result.value);
  } finally {
    await tab.close();
  }
}

async function load(query) {
  const extra = bundle ? `&bundle=${encodeURIComponent(bundle)}` : "";
  const url = `http://127.0.0.1:${PORT}/frontend/demo/?test=1&${query}${extra}`;
  const tab = await openTab();
  try {
    await tab.send("Emulation.setDeviceMetricsOverride", {
      width: 1400,
      height: 1200,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await tab.send("Runtime.enable");
    await tab.send("Log.enable");
    await tab.send("Page.navigate", { url });
    const text = await until(
      async () => (await tab.send("Runtime.evaluate", { expression: READ_SUMMARY, returnByValue: true })).result.result.value,
      `the summary of ${query}`,
    ).catch((error) => {
      throw new Error(`${error.message}\n  browser console: ${JSON.stringify(tab.log)}`);
    });
    const summary = JSON.parse(decodeURIComponent(text));
    summary.console = tab.log;
    return summary;
  } finally {
    await tab.close();
  }
}

const failures = [];
function check(name, condition, detail) {
  if (condition) console.log(`  ok    ${name}`);
  else {
    console.log(`  FAIL  ${name}${detail === undefined ? "" : `: ${JSON.stringify(detail)}`}`);
    failures.push(name);
  }
}
const card = (summary, tag) => summary.cards.find((item) => item.tag === tag) || {};
// Chromium reports this when a card resizes while it is being measured; it
// is a notice, not a failure.
const BENIGN = /ResizeObserver loop/;
const clean = (summary) =>
  !summary.failure && summary.errors.filter((error) => !BENIGN.test(error)).length === 0;

async function main() {
  const version = await fetch(`${DEBUG}/json/version`).then((response) => response.json());
  console.log(`Browser: ${version.Browser} (${chrome})`);

  if (expectBroken) {
    const summary = await load("view=both");
    console.log(`  ${summary.userAgent}`);
    console.log(`  failure: ${summary.failure}`);
    console.log(`  errors: ${JSON.stringify(summary.errors)}`);
    console.log(`  console: ${JSON.stringify(summary.console)}`);
    check("the bundle does not load in this browser", summary.defined.length === 0, summary.defined);
    return;
  }

  console.log("Both cards");
  let summary = await load("view=both");
  console.log(`  ${summary.userAgent}`);
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("the four elements are defined", summary.defined.length === 4, summary.defined);
  let status = card(summary, "poolwise-card");
  let charts = card(summary, "poolwise-chart-card");
  check("status card drawn", status.haCard === 1 && status.gauges === 2 && !status.message, status);
  check("validated readings are not greyed out", status.rawGauges === 0 && status.flags.length === 0, status.flags);
  check("chart card drawn", charts.haCard === 1 && charts.charts >= 4 && !charts.message, charts);

  console.log("Wide layout");
  summary = await load("view=status&width=720");
  status = card(summary, "poolwise-card");
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("pool and gauges side by side", status.poolColumn === "1" && status.gaugesColumn === "2", status);

  console.log("No flow, Spanish");
  summary = await load("view=status&flow=off&lang=es");
  status = card(summary, "poolwise-card");
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("raw readings greyed out", status.rawGauges === 2, status.rawGauges);
  check("labelled «sin caudal»", status.flags.join() === "sin caudal,sin caudal" && /sin caudal/.test(status.sub), [status.flags, status.sub]);

  console.log("Waiting for flow");
  summary = await load("view=status&flow=waiting");
  status = card(summary, "poolwise-card");
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("says how long is left", status.flags.join() === "valid in 6 min,valid in 6 min" && /valid in 1 min/.test(status.sub), [status.flags, status.sub]);

  console.log("Old validated reading");
  summary = await load("view=status&flow=old");
  status = card(summary, "poolwise-card");
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("says how old it is", status.rawGauges === 0 && status.flags.join() === "30 h ago,30 h ago" && /30 h ago/.test(status.sub), [status.flags, status.sub]);

  console.log("Language");
  summary = await load("view=status&lang=en&server=es&flow=off");
  status = card(summary, "poolwise-card");
  check("auto follows the profile", status.flags[0] === "no flow", status.flags);
  summary = await load("view=status&lang=en&server=es&language=es&flow=off");
  status = card(summary, "poolwise-card");
  check("the option wins over the profile", status.flags[0] === "sin caudal" && /Esperando a la bomba/.test(status.status.join()), [status.flags, status.status]);
  summary = await load("view=status&lang=fr&server=es&flow=off");
  status = card(summary, "poolwise-card");
  check("auto falls back to the server", status.flags[0] === "sin caudal", status.flags);
  summary = await load("view=status&lang=fr&server=de&flow=off");
  status = card(summary, "poolwise-card");
  check("and then to English", status.flags[0] === "no flow", status.flags);
  summary = await load("view=editor&lang=en&language=es");
  check("the editor offers the language", card(summary, "poolwise-card-editor").labels.includes("Idioma"), card(summary, "poolwise-card-editor").labels);

  console.log("Dose in progress");
  summary = await load("view=both");
  status = card(summary, "poolwise-card");
  charts = card(summary, "poolwise-chart-card");
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("pill with progress and time left", status.pills.join() === "Acid 120/300 mL · 6 min", status.pills);
  check("simple: bubbles, no doser", /anim-simple/.test(status.cardClass) && status.flowing === 1 && status.bubbleGroups === 2 && status.dosers === 0, status);
  check("weather line", status.weather === "Air 29.1 °C · UV 7" && status.weatherIcon === 1, [status.weather, status.weatherIcon]);
  check("dose marks from the dose log on the curves", charts.doseDrops > 0, charts.doseDrops);
  summary = await load("view=status&lang=es");
  check("in Spanish", card(summary, "poolwise-card").pills.join() === "Ácido 120/300 mL · 6 min", card(summary, "poolwise-card").pills);
  const restart = await probe("view=status&force=1", RESTART_PROBE);
  if (restart.skipped) console.log("  skip  state updates keep the animations (no running animations to compare here)");
  else {
    check(
      "a state update keeps the nodes and the running animations",
      restart.sameNodes && restart.sameAnimations && restart.advanced && restart.pill === "Acid 150/300 mL · 6 min",
      restart,
    );
  }

  console.log("Dose states");
  summary = await load("view=status&dose=external");
  check("external dose without target", card(summary, "poolwise-card").pills.join() === "Acid 120 mL", card(summary, "poolwise-card").pills);
  summary = await load("view=status&dose=last");
  status = card(summary, "poolwise-card");
  check("last dose, grey and still", status.pills.join() === "Last dose: acid 300 mL · 13:25" && status.flowing === 0, status.pills);
  check("no dose animation at rest", status.doseAnimations === 0 || status.doseAnimations === null, status.doseAnimations);
  summary = await load("view=status&dose=response");
  check("last dose with its response", card(summary, "poolwise-card").pills.join() === "Last dose: acid 300 mL · 13:25 · −0.06 pH", card(summary, "poolwise-card").pills);
  summary = await load("view=status&dose=last&lang=es");
  check("last dose in Spanish", card(summary, "poolwise-card").pills.join() === "Última dosis: ácido 300 mL · 13:25", card(summary, "poolwise-card").pills);
  summary = await load("view=status&dose=no_flow");
  status = card(summary, "poolwise-card");
  check("dosing without flow: alarm pill, no bubbles", status.pills.join() === "Dosing without flow · Acid" && status.alarmIcons >= 2 && status.flowing === 0, [status.pills, status.alarmIcons, status.flowing]);

  console.log("Animation levels");
  summary = await load("view=status&dose=both&anim=full&force=1");
  status = card(summary, "poolwise-card");
  check("full: a doser per product", /anim-full/.test(status.cardClass) && status.dosers === 2 && status.doserRunning === 2 && status.flowing === 2, status);
  check("two pills", status.pills.join() === "Acid 120/300 mL · 6 min,Chlorine 340 mL", status.pills);
  summary = await load("view=status&anim=off");
  status = card(summary, "poolwise-card");
  check("off: no dose drawing, the pill stays", status.dosers === 0 && status.bubbleGroups === 0 && status.pills.length === 1, status);
  summary = await load("view=status&dose=none&anim=full&force=1");
  status = card(summary, "poolwise-card");
  check("full at rest: dosers drawn, nothing animated", status.dosers === 2 && status.doserRunning === 0 && (status.doseAnimations === 0 || status.doseAnimations === null), [status.dosers, status.doseAnimations]);

  console.log("Products dosed by hand");
  summary = await load("view=status&pumps=none&dose=none");
  status = card(summary, "poolwise-card");
  check("no pumps: no bubbles, pills or bottles", status.bubbleGroups === 0 && status.pills.length === 0 && status.bottles === 0, status);
  check("suggested dose and log buttons", status.manual.length === 2 && /Add ~0\.6 L of acid half now: 310 mL/.test(status.manual[0]) && /Log dose/.test(status.manual[1]), status.manual);
  summary = await load("view=status&pumps=acid");
  status = card(summary, "poolwise-card");
  check("one pump: one bottle, chlorine by hand", status.bottles === 1 && status.manual.length === 1 && status.bubbleGroups === 1, status);
  summary = await load("view=status&pumps=none&lang=es");
  check("suggestion in Spanish", /Echa ~0,6 L de ácido/.test(card(summary, "poolwise-card").manual[0]), card(summary, "poolwise-card").manual);

  console.log("Weather");
  summary = await load("view=status&sky=legacy");
  status = card(summary, "poolwise-card");
  check("older integration: the air of its source, no icon", status.weather === "Air 29.1 °C" && status.weatherIcon === 0, [status.weather, status.weatherIcon]);
  summary = await load("view=status&show_weather=false");
  check("hidden by its option", card(summary, "poolwise-card").weather === "", card(summary, "poolwise-card").weather);
  summary = await load("view=editor");
  check("the editor offers the dose animations", card(summary, "poolwise-card-editor").labels.includes("Dose animations"), card(summary, "poolwise-card-editor").labels);

  console.log("Failure while drawing");
  summary = await load("view=status&fail=1");
  status = card(summary, "poolwise-card");
  check("an error message inside the card, not an empty space", status.haCard === 1 && /PoolWise could not draw this card/.test(status.message), status);
}

const profile = mkdtempSync(join(tmpdir(), "poolwise-smoke-"));
const server = spawn(process.execPath, [fileURLToPath(new URL("../demo/serve.mjs", import.meta.url))], {
  env: { ...process.env, PORT: String(PORT) },
  stdio: "ignore",
});
const browser = spawn(
  chrome,
  [
    "--headless",
    "--disable-gpu",
    "--no-sandbox",
    "--hide-scrollbars",
    "--no-first-run",
    "--remote-allow-origins=*",
    `--remote-debugging-port=${DEBUG_PORT}`,
    `--user-data-dir=${profile}`,
    "about:blank",
  ],
  { stdio: "ignore" },
);

// Whatever happens, the run ends.
const watchdog = setTimeout(() => {
  console.error("The smoke test took too long");
  server.kill();
  browser.kill();
  process.exit(1);
}, 480000);
watchdog.unref();

until(() => fetch(`${DEBUG}/json/version`).then((response) => response.ok), "the browser")
  .then(() => until(() => fetch(`http://127.0.0.1:${PORT}/frontend/demo/`).then((response) => response.ok), "the demo server"))
  .then(main)
  .catch((error) => {
    console.error(error.message || error);
    failures.push("run");
  })
  .finally(async () => {
    server.kill();
    browser.kill();
    await sleep(300);
    rmSync(profile, { recursive: true, force: true });
    if (failures.length) {
      console.error(`\n${failures.length} check(s) failed`);
      process.exit(1);
    }
    console.log("\nAll checks passed");
    process.exit(0);
  });
