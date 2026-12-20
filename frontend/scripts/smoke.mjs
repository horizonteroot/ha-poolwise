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

// Press the pump pill and then a button of its dialog (or Escape when the
// dialog has no such button); says what was drawn and which services were
// called, before and after.
const pumpProbe = (press) => `(function () {
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var calls = window.poolwiseServiceCalls;
  var text = function (node) { return node ? node.textContent.replace(/\\s+/g, " ").trim() : null; };
  var pill = root.querySelector(".pump-chip");
  var out = { tag: pill ? pill.localName : null };
  if (!pill || pill.localName !== "button") return Promise.resolve(JSON.stringify(out));
  out.expandedBefore = pill.getAttribute("aria-expanded");
  pill.click();
  return card.updateComplete
    .then(function () {
      var dialog = root.querySelector(".pump-dialog");
      out.dialog = text(dialog);
      out.role = dialog ? dialog.getAttribute("role") : null;
      out.expanded = pill.getAttribute("aria-expanded");
      out.buttons = Array.prototype.map.call(root.querySelectorAll(".dialog-button"), text);
      out.focus = root.activeElement ? root.activeElement.className : null;
      out.callsBefore = calls.length;
      var button = root.querySelector("${press}");
      out.pressed = Boolean(button);
      if (button) button.click();
      else if (dialog) dialog.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
      return new Promise(function (resolve) { setTimeout(resolve, 150); });
    })
    .then(function () { return card.updateComplete; })
    .then(function () {
      out.calls = calls.map(function (call) { return call.domain + "." + call.service + " " + call.data.entity_id; });
      out.closed = !root.querySelector(".pump-dialog");
      out.focusAfter = root.activeElement ? root.activeElement.className : null;
      return JSON.stringify(out);
    });
})()`;

// The separate boost button, pressed: it acts at once, as it always did.
const BOOST_PROBE = `(function () {
  var card = document.querySelector("poolwise-card");
  var button = card.shadowRoot.querySelector(".boost");
  var calls = window.poolwiseServiceCalls;
  button.click();
  return new Promise(function (resolve) { setTimeout(resolve, 100); }).then(function () {
    return JSON.stringify({
      label: button.textContent.replace(/\\s+/g, " ").trim(),
      calls: calls.map(function (call) { return call.domain + "." + call.service + " " + call.data.entity_id; }),
      dialog: Boolean(card.shadowRoot.querySelector(".pump-dialog")),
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

async function load(query, media) {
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
    // A media feature to emulate; a browser too old for it leaves it alone.
    if (media) await tab.send("Emulation.setEmulatedMedia", { features: [media] });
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
  const restart = await probe("view=status&force=1&effects=full", RESTART_PROBE);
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

  console.log("Dose mixing");
  for (const [query, pill, gauge] of [
    ["dose=mixing", "Acid: 12:19 dose mixing · ~50 min", "Acid: waiting for the 12:19 dose to mix · ~50 min left"],
    ["dose=mixing_settle", "Acid: 12:19 dose mixed, measuring", "Acid: the 12:19 dose has mixed, waiting for a steady reading"],
    ["dose=mixing_paused", "Acid: mixing paused, pump stopped", "Acid: 12:19 dose: the mixing goes on when the pump starts"],
    ["dose=mixing&lang=es", "Ácido: mezcla de la dosis de las 12:19 · ~50 min", "Ácido: esperando la mezcla de la dosis de las 12:19 · faltan ~50 min"],
    ["dose=mixing_paused&lang=es", "Ácido: mezcla en pausa, bomba parada", "Ácido: dosis de las 12:19: la mezcla sigue cuando arranque la depuradora"],
  ]) {
    summary = await load(`view=status&${query}`);
    status = card(summary, "poolwise-card");
    check(`${query}: the pill and the gauge name the dose and the wait`, clean(summary) && status.pills.join() === pill && status.gaugeStatus[0] === gauge && status.flowing === 0, [summary.errors, status.pills, status.gaugeStatus]);
  }

  console.log("Animation levels");
  summary = await load("view=status&dose=both&anim=full&force=1");
  status = card(summary, "poolwise-card");
  check("full: a doser per product", /anim-full/.test(status.cardClass) && status.dosers === 2 && status.doserRunning === 2 && status.flowing === 2, status);
  check("two pills", status.pills.join() === "Acid 120/300 mL · 6 min,Chlorine 340 mL", status.pills);
  // Each bubble and each drop starts at its own time: with one shared delay
  // they would all move together in a clump next to the injector.
  if (status.bubbleDelays === null) console.log("  skip  staggered bubbles and drops (nothing is animated here)");
  else check("full: bubbles and drops are staggered", status.bubbleDelays === 7 && status.dropDelays === 5, [status.bubbleDelays, status.dropDelays]);
  // The number of cores never stills the bubbles: an iPhone reports few
  // whatever it is, and a device with two is measured while it animates
  // (scripts/animation.mjs checks how it steps down).
  summary = await load("view=status&dose=external&device=iphone");
  status = card(summary, "poolwise-card");
  check("iPhone: not taken for a slow device by its core count", summary.reducedMotion || !/anim-still/.test(status.cardClass), status.cardClass);
  summary = await load("view=status&dose=external&device=slow");
  status = card(summary, "poolwise-card");
  check("two cores: not stilled before its frames are measured", summary.reducedMotion || !/anim-still|anim-reduced/.test(status.cardClass), status.cardClass);
  for (const [kind, pill] of [["progress", "Acid 120/300 mL · 6 min"], ["external", "Acid 120 mL"], ["unknown", "Acid"]]) {
    summary = await load(`view=status&dose=${kind}&force=1`);
    status = card(summary, "poolwise-card");
    check(
      `simple, ${kind} dose: pill and staggered bubbles`,
      clean(summary) && status.pills.join() === pill && status.flowing === 1 && (status.bubbleDelays === null || status.bubbleDelays === 7),
      [summary.errors, status.pills, status.flowing, status.bubbleDelays],
    );
  }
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

  console.log("Pump button");
  let pump = await probe("view=status&flow=off", pumpProbe(".dialog-button.confirm"));
  check("pump stopped: a button that asks before starting a boost", pump.tag === "button" && pump.expandedBefore === "false" && pump.expanded === "true" && pump.role === "dialog" && /Start a 2 h boost\?/.test(pump.dialog) && pump.buttons.join() === "Back,Start boost", pump);
  check("nothing is called before confirming", pump.callsBefore === 0, pump.callsBefore);
  check("the focus goes to the button that changes nothing", /back/.test(pump.focus || ""), pump.focus);
  check("confirmed: the boost button of PoolWise is pressed", pump.pressed && pump.calls.join() === "button.press button.poolwise_boost" && pump.closed, pump);
  pump = await probe("view=status&flow=off", pumpProbe(".dialog-button.back"));
  check("not confirmed: nothing is called", pump.pressed && pump.calls.length === 0 && pump.closed && /pump-chip/.test(pump.focusAfter || ""), pump);
  pump = await probe("view=status&flow=off&lang=es", pumpProbe(".dialog-button.back"));
  check("the question in Spanish", /¿Iniciar un Boost de 2 h\?/.test(pump.dialog) && pump.buttons.join() === "Volver,Iniciar Boost", pump);
  pump = await probe("view=status&boost=1&dose=none", pumpProbe(".dialog-button.confirm"));
  check("boost under way: asks before cancelling it", /Cancel the boost\?/.test(pump.dialog) && /1 h (19|20) min left/.test(pump.dialog) && pump.callsBefore === 0, pump);
  check("confirmed: the cancel button of PoolWise is pressed", pump.pressed && pump.calls.join() === "button.press button.poolwise_cancel_boost" && pump.closed, pump);
  pump = await probe("view=status&dose=none", pumpProbe(".dialog-button.confirm"));
  check("running on the plan: the reason, and no way to switch it off", /Pump running · Filtering/.test(pump.dialog) && /Filtering on solar surplus/.test(pump.dialog) && /would block today's filtration/.test(pump.dialog) && pump.buttons.join() === "Close" && !pump.pressed, pump);
  check("Escape closes it and nothing is called", pump.closed && pump.calls.length === 0, pump);
  summary = await load("view=status&flow=off");
  check("a button by default", card(summary, "poolwise-card").pumpChip === "button", card(summary, "poolwise-card").pumpChip);
  summary = await load("view=status&flow=off&pump_button=false");
  status = card(summary, "poolwise-card");
  check("show_pump_button false: a plain pill", clean(summary) && status.pumpChip === "span" && status.chips.includes("Pump stopped"), [status.pumpChip, status.chips]);
  let boosted = await probe("view=status&flow=off", BOOST_PROBE);
  check("the boost button still starts a boost at once", boosted.label === "Boost 2 h" && boosted.calls.join() === "button.press button.poolwise_boost" && !boosted.dialog, boosted);
  boosted = await probe("view=status&boost=1&dose=none", BOOST_PROBE);
  check("and still cancels it", /^Cancel boost/.test(boosted.label) && boosted.calls.join() === "button.press button.poolwise_cancel_boost", boosted);
  summary = await load("view=editor");
  check("the editor offers the pump button", card(summary, "poolwise-card-editor").sections.includes("Pump button (boost, with confirmation)"), card(summary, "poolwise-card-editor").sections);

  console.log("Background effects");
  // The computed styles say what moves and what is blurred; a browser
  // without backdrop-filter blurs nothing at any level, and reduced motion
  // stops the waves whatever the option says.
  const moving = (count) => (summary.reducedMotion ? 0 : count);
  summary = await load("view=status&dose=none&effects=full&device=slow");
  let effects = card(summary, "poolwise-card").effects;
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("full: three wave layers and the shimmer move", effects.level === "full" && effects.waves === moving(3) && effects.caustics === moving(1), effects);
  check("full: card, pills and boost button blurred", effects.blurred.length === (summary.blurSupported ? 3 : 0), effects.blurred);
  summary = await load("view=status&dose=none&effects=light&device=fast");
  effects = card(summary, "poolwise-card").effects;
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("light: one wave layer, in steps", effects.level === "light" && effects.waves === moving(1) && effects.caustics === 0 && (summary.reducedMotion || /^steps\(/.test(effects.waveTiming[0] || "")), effects);
  check("light: no blur", effects.blurred.length === 0, effects.blurred);
  summary = await load("view=status&dose=none&effects=off&device=fast");
  effects = card(summary, "poolwise-card").effects;
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("off: still water, no blur", effects.level === "off" && effects.waves === 0 && effects.caustics === 0 && effects.blurred.length === 0, effects);
  summary = await load("view=status&dose=none&device=slow");
  effects = card(summary, "poolwise-card").effects;
  check("auto on a slow device: light", (effects.level === "light" || (summary.reducedMotion && effects.level === "off")) && effects.blurred.length === 0, effects);
  summary = await load("view=status&dose=none&device=webview");
  effects = card(summary, "poolwise-card").effects;
  check("auto on an old Android WebView: light", /Android 9.*; wv\).*Chrome\/80\./.test(summary.userAgent) && (effects.level === "light" || (summary.reducedMotion && effects.level === "off")), [summary.userAgent, effects]);
  summary = await load("view=status&dose=none&device=fast");
  effects = card(summary, "poolwise-card").effects;
  check("auto on a fast device: full, or light if its frames are slow", ["full", "light"].includes(effects.level) || summary.reducedMotion, effects);
  summary = await load("view=status&dose=none&device=fast", { name: "prefers-reduced-motion", value: "reduce" });
  effects = card(summary, "poolwise-card").effects;
  if (!summary.reducedMotion) console.log("  skip  auto with reduced motion (this browser cannot emulate the preference)");
  else check("auto with reduced motion: off", effects.level === "off" && effects.waves === 0 && effects.blurred.length === 0, effects);
  summary = await load("view=charts&effects=light&device=fast");
  effects = card(summary, "poolwise-chart-card").effects;
  check("chart card: light has no blur either", clean(summary) && effects.level === "light" && effects.blurred.length === 0, effects);
  summary = await load("view=editor");
  check("the editor offers the background effects", card(summary, "poolwise-card-editor").labels.includes("Background effects (waves and blur)"), card(summary, "poolwise-card-editor").labels);

  console.log("Bottles");
  summary = await load("view=status&dose=none");
  status = card(summary, "poolwise-card");
  check("litres and kilograms", /16\.4 L · 18\.9 kg/.test(status.bottleTexts[0]) && /5\.2 L · 6\.2 kg/.test(status.bottleTexts[1]) && status.unconfirmed.length === 0, status.bottleTexts);
  summary = await load("view=status&dose=none&bottles=unconfirmed");
  status = card(summary, "poolwise-card");
  check("doses counted without effect: a warning on that bottle", clean(summary) && status.unconfirmed.join() === "1.3 L counted without effect" && /counted without effect/.test(status.bottleTexts[1]), [status.unconfirmed, status.bottleTexts]);
  summary = await load("view=status&dose=none&bottles=unconfirmed&lang=es");
  check("in Spanish", card(summary, "poolwise-card").unconfirmed.join() === "1,3 L contados sin efecto", card(summary, "poolwise-card").unconfirmed);
  summary = await load("view=status&dose=none&bottles=legacy");
  status = card(summary, "poolwise-card");
  check("older integration: litres only", clean(summary) && status.bottles === 2 && /16\.4 L/.test(status.bottleTexts[0]) && !/kg/.test(status.bottleTexts.join()) && status.unconfirmed.length === 0, status.bottleTexts);

  console.log("Suggested chlorine dose");
  summary = await load("view=status&pumps=none&dose=none");
  status = card(summary, "poolwise-card");
  check("chlorine by hand: what to add", /Add ~0\.8 L of chlorine half now: 400 mL/.test(status.manual[1]), status.manual);
  summary = await load("view=status&pumps=none&dose=none&suggest=unknown");
  status = card(summary, "poolwise-card");
  check("unknown: nothing, the log button stays", clean(summary) && status.manual.length === 2 && status.manual[1] === "Log dose", status.manual);
  summary = await load("view=status&pumps=none&dose=none&suggest=absent");
  status = card(summary, "poolwise-card");
  check("older integration: nothing either", clean(summary) && status.manual.length === 2 && status.manual[1] === "Log dose", status.manual);

  console.log("Why today has its hours");
  summary = await load("view=status&dose=none");
  status = card(summary, "poolwise-card");
  check("the automatic mode tells why", clean(summary) && status.why.length === 1 && /^6\.5 h: water at 26\.4 °C, UV 9 and 31 °C max$/.test(status.why[0]), status.why);
  summary = await load("view=status&dose=none&lang=es");
  check("in Spanish", /^6,5 h: agua a 26,4 °C, UV 9 y 31 °C de máxima$/.test(card(summary, "poolwise-card").why[0]), card(summary, "poolwise-card").why);
  summary = await load("view=status&dose=none&hours=manual");
  status = card(summary, "poolwise-card");
  check("manual mode, and until when", clean(summary) && /^Manual\s*5 h a day until .*\d\d:\d\d/.test(status.why[0]), status.why);
  summary = await load("view=status&dose=none&hours=forced&lang=es");
  check("manual until changed, in Spanish", /^Manual\s*5 h al día hasta que lo cambies$/.test(card(summary, "poolwise-card").why[0]), card(summary, "poolwise-card").why);
  summary = await load("view=status&dose=none&hours=none");
  check("older integration: no line", clean(summary) && card(summary, "poolwise-card").why.length === 0, card(summary, "poolwise-card").why);

  console.log("Pool care");
  summary = await load("view=status&dose=none");
  status = card(summary, "poolwise-card");
  check("all well: swimming, SolarSplit, balance and filter", clean(summary) && status.care.length === 4 && /^Safe to swim/.test(status.care[0]) && /SolarSplit.*Cooperative.*will not stop the pump until \d\d:\d\d \(the acid dose\)/.test(status.care[1]) && /LSI −0\.12 · balanced/.test(status.care[2]) && /Filter.*clean.*12 h/.test(status.care[3]), status.care);
  summary = await load("view=status&dose=none&care=issues");
  status = card(summary, "poolwise-card");
  check("a request refused, with its reason", clean(summary) && status.care.some((text) => /request refused \(boost\): hot water comes first right now/.test(text)), status.care);
  check("a dose the scale did not confirm", status.care.some((text) => /Chlorine.*did not leave the bottle/.test(text)), status.care);
  check("a probe that is not trusted", status.care.some((text) => /ORP probe.*not trusted/.test(text)), status.care);
  check("not safe to swim, and why", /Better not swim.*a product was just dosed, pH out of range/.test(status.care[0]), status.care);
  check("water balance, stabiliser, filter, tablets and granules", ["LSI −0\\.62 · corrosive", "stabiliser 80 ppm", "needs cleaning", "2 in the floater, 3\\.5 d left", "Add 120 g of granular dichlor"].every((pattern) => status.care.some((text) => new RegExp(pattern).test(text))), status.care);
  summary = await load("view=status&dose=none&care=issues&lang=es");
  status = card(summary, "poolwise-card");
  check("in Spanish", clean(summary) && status.care.some((text) => /petición rechazada \(boost\): el agua caliente va primero ahora mismo/.test(text)) && /Mejor no bañarse/.test(status.care[0]), status.care);
  summary = await load("view=status&dose=none&care=byhand");
  status = card(summary, "poolwise-card");
  check("by hand: the amount stands out", clean(summary) && status.byHand.length === 1 && /By hand\s*560 mL\s*of liquid chlorine, after lowering the pH/.test(status.byHand[0]), status.byHand);
  check("by hand: the steps in order, the pH first", status.byHandSteps.length === 8 && /^First lower the pH/.test(status.byHandSteps[0]) && /560 mL of liquid chlorine/.test(status.byHandSteps[1]) && status.byHandSteps.some((text) => /Never mix chlorine and acid/.test(text)), status.byHandSteps);
  summary = await load("view=status&dose=none&care=byhand&lang=es");
  status = card(summary, "poolwise-card");
  check("by hand, in Spanish", clean(summary) && /A mano\s*560 mL\s*de cloro líquido, después de bajar el pH/.test(status.byHand[0]) && /^Primero baja el pH/.test(status.byHandSteps[0]), status.byHand);
  summary = await load("view=status&dose=none&care=measure");
  status = card(summary, "poolwise-card");
  check("a probe that is not trusted: measure, with no amount", clean(summary) && status.byHand.length === 1 && /By hand\s*Measure with the test kit/.test(status.byHand[0]) && !/\d+ (mL|g)\b/.test(status.byHand[0]) && status.byHandSteps.length === 2 && /^Measure the pH with the test kit/.test(status.byHandSteps[0]) && /^Recalibrate the pH probe/.test(status.byHandSteps[1]), status.byHand);
  summary = await load("view=status&dose=none&care=none");
  status = card(summary, "poolwise-card");
  check("older integration: no block", clean(summary) && status.care.length === 0, status.care);
  summary = await load("view=status&dose=none&show_care=false");
  check("hidden by its option", card(summary, "poolwise-card").care.length === 0, card(summary, "poolwise-card").care);

  console.log("Learned dose response");
  summary = await load("view=charts");
  charts = card(summary, "poolwise-chart-card");
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("one chart, a curve per product", charts.ratio.panels === 1 && charts.ratio.lines === 2, charts.ratio);
  check("learned, configured and confidence in the legend", charts.ratio.legend.join("|") === "Acid 690 mL per 0.1 pH · configured 700 · high confidence|Chlorine 85 mL per 10 mV · configured 80 · medium confidence", charts.ratio.legend);
  const panels = charts.charts;
  summary = await load("view=charts&range=30d");
  charts = card(summary, "poolwise-chart-card");
  check("from the statistics on the long ranges", clean(summary) && charts.ratio.panels === 1 && charts.ratio.lines === 2, charts.ratio);
  summary = await load("view=charts&ratio=none");
  charts = card(summary, "poolwise-chart-card");
  check("no response sensors: no chart and no empty box", clean(summary) && charts.ratio.panels === 0 && charts.charts === panels - 1, [charts.ratio, charts.charts]);
  summary = await load("view=charts&show_ratio=false");
  charts = card(summary, "poolwise-chart-card");
  check("hidden by its option", charts.ratio.panels === 0 && charts.charts === panels - 1, [charts.ratio, charts.charts]);
  summary = await load("view=editor&card=charts");
  check("the editor of the chart card offers it", card(summary, "poolwise-chart-card-editor").sections.includes("Learned dose response") && card(summary, "poolwise-chart-card-editor").labels.includes("Background effects (waves and blur)"), card(summary, "poolwise-chart-card-editor"));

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
}, 900000);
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
