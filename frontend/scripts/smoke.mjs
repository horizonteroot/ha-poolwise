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

import { flowProbe, kitProbe, photoProbe } from "./kit.mjs";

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
// Home Assistant 2027.1: a container may hand over a new \`hass\` whose
// \`states\` is a live view, so the \`hass\` before it reads the same states.
// The card must still redraw on a change of an entity it watches, and only
// then. Each step counts the drawings it caused.
const liveProbe = (tag) => `(function () {
  var card = document.querySelector("${tag}");
  var draws = 0;
  var render = card.render;
  card.render = function () { draws += 1; return render.call(card); };
  var base = card.hass;
  var store = Object.assign({}, base.states);
  var extra = {};
  function live(more) {
    extra = Object.assign({}, extra, more || {});
    var hass = Object.assign({}, base, extra);
    Object.defineProperty(hass, "states", { get: function () { return store; }, enumerable: true, configurable: true });
    return hass;
  }
  var id = "sensor.poolwise_acid_dose";
  function change(volume) {
    store[id] = Object.assign({}, store[id], { attributes: Object.assign({}, store[id].attributes, { volume_ml: volume }) });
  }
  function step(action) {
    var before = draws;
    action();
    return card.updateComplete.then(function () { return draws - before; });
  }
  var result = { watched: !!store[id] };
  var dark = card.hasAttribute("dark");
  return step(function () { card.hass = live(); })
    .then(function (count) {
      result.unchanged = count;
      return step(function () { change(150); card.hass = live(); });
    })
    .then(function (count) {
      result.first = count;
      return step(function () { change(180); card.hass = live(); });
    })
    .then(function (count) {
      result.second = count;
      var pill = card.shadowRoot.querySelector(".pill.acid");
      result.pill = pill ? pill.textContent.replace(/\\s+/g, " ").trim() : null;
      return step(function () {
        store["sensor.not_of_poolwise"] = { entity_id: "sensor.not_of_poolwise", state: String(Date.now()), attributes: {} };
        card.hass = live();
      });
    })
    .then(function (count) {
      result.foreign = count;
      return step(function () { card.hass = live({ themes: { darkMode: !dark } }); });
    })
    .then(function (count) {
      result.theme = count;
      result.themeFollowed = card.hasAttribute("dark") === !dark;
      return step(function () { card.hass = live({ language: "es", locale: { language: "es" } }); });
    })
    .then(function (count) {
      result.language = count;
      return JSON.stringify(result);
    });
})()`;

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


// Reads the weather line, the cleaning mode and the buttons of the tasks,
// and presses the first button of the first task.
const WEATHER_PROBE = `(function () {
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var text = function (node) { return node ? node.textContent.replace(/\\s+/g, " ").trim() : null; };
  var labels = function (nodes) { return Array.prototype.map.call(nodes, text); };
  var out = {};
  out.plan = text(root.querySelector(".wx-head"));
  out.cleaning = text(root.querySelector(".cleaning .chip")) === null ? null
    : text(root.querySelector(".cleaning .chip")) + " " + text(root.querySelector(".cleaning .probe-text"));
  out.cleaningButtons = labels(root.querySelectorAll(".cleaning .task-button"));
  var buttons = root.querySelectorAll(".care-row:not(.cleaning) .task-button");
  out.buttons = labels(buttons);
  window.poolwiseServiceCalls.length = 0;
  if (buttons.length) buttons[0].click();
  out.calls = window.poolwiseServiceCalls.map(function (call) { return call.domain + "." + call.service + " " + call.data.entity_id; });
  return JSON.stringify(out);
})()`;

// Reads the tasks and every row of the status card next to them: how far
// each one reaches against the card, and what a task says.
const TASKS_PROBE = `(function () {
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var text = function (node) { return node ? node.textContent.replace(/\\s+/g, " ").trim() : null; };
  var frame = root.querySelector("ha-card").getBoundingClientRect();
  var out = { card: Math.round(frame.width), over: [], scroll: 0 };
  // The page itself must not scroll sideways either, in a window wide enough.
  if (window.innerWidth >= frame.width + 60) out.scroll = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  var nodes = root.querySelectorAll(".wx, .wx *, .tasks .probe, .tasks .probe *, .probes .probe, .probes .probe *, .byhand, .byhand *, .explanation, .explanation *");
  Array.prototype.forEach.call(nodes, function (node) {
    var box = node.getBoundingClientRect();
    if (!box.width) return;
    if (box.right > frame.right + 0.5 || box.left < frame.left - 0.5) {
      out.over.push((node.className && node.className.baseVal === undefined ? node.className : node.tagName) + " " + Math.round(box.left - frame.left) + ".." + Math.round(box.right - frame.left));
    }
  });
  out.tasks = Array.prototype.map.call(root.querySelectorAll(".tasks .task"), function (row) {
    var title = row.querySelector(".task-title");
    var box = title.getBoundingClientRect();
    return {
      title: text(title),
      inChip: Boolean(title.closest(".chip")) || Boolean(row.querySelector(".chip")),
      mark: Boolean(row.querySelector(".task-mark .dot")),
      lines: Math.round(box.height / parseFloat(getComputedStyle(title).lineHeight)),
      width: Math.round(row.getBoundingClientRect().width),
      description: text(row.querySelector(".task-description")),
      buttons: Array.prototype.map.call(row.querySelectorAll(".task-button"), text),
    };
  });
  out.plan = text(root.querySelector(".wx-line"));
  window.poolwiseServiceCalls.length = 0;
  var done = root.querySelector(".tasks .task .task-button");
  if (done) done.click();
  out.calls = window.poolwiseServiceCalls.map(function (call) { return call.domain + "." + call.service + " " + call.data.item; });
  return JSON.stringify(out);
})()`;

const COST_PROBE = `(function () {
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var text = function (node) { return node ? node.textContent.replace(/\\s+/g, " ").trim() : null; };
  var frame = root.querySelector("ha-card").getBoundingClientRect();
  var out = { card: Math.round(frame.width), over: [], scroll: 0 };
  if (window.innerWidth >= frame.width + 60) out.scroll = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  var nodes = root.querySelectorAll(".cost, .cost *, .byhand, .byhand *, .care-row, .care-row *");
  Array.prototype.forEach.call(nodes, function (node) {
    var box = node.getBoundingClientRect();
    if (!box.width) return;
    if (box.right > frame.right + 0.5 || box.left < frame.left - 0.5) {
      out.over.push((node.className && node.className.baseVal === undefined ? node.className : node.tagName) + " " + Math.round(box.left - frame.left) + ".." + Math.round(box.right - frame.left));
    }
  });
  out.blocks = root.querySelectorAll(".cost").length;
  out.rows = Array.prototype.map.call(root.querySelectorAll(".cost-row"), text);
  out.cheapest = Array.prototype.map.call(root.querySelectorAll(".byhand-cheapest"), text);
  out.steps = Array.prototype.map.call(root.querySelectorAll(".byhand-steps li"), text);
  out.care = Array.prototype.map.call(root.querySelectorAll(".care-row"), text);
  return JSON.stringify(out);
})()`;

// The row of the total alkalinity: what it says, whether it stays inside the
// card, and the increaser logged from it with the suggested amount.
const ALKALINITY_PROBE = `(async function () {
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var text = function (node) { return node ? node.textContent.replace(/\\s+/g, " ").trim() : null; };
  var wait = function (ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); };
  var frame = root.querySelector("ha-card").getBoundingClientRect();
  var out = { over: [] };
  var row = root.querySelector(".care-row.alkalinity");
  out.row = text(row);
  out.rows = root.querySelectorAll(".care-row.alkalinity").length;
  out.byHand = Array.prototype.map.call(root.querySelectorAll(".care-row"), text).filter(function (line) { return /^By hand|^A mano/.test(line); });
  if (!row) return JSON.stringify(out);
  row.querySelector(".alk-log").click();
  await card.updateComplete;
  var input = row.querySelector("form.log input");
  out.prefilled = input.value;
  Array.prototype.forEach.call(row.querySelectorAll("*"), function (node) {
    var box = node.getBoundingClientRect();
    if (box.width && (box.right > frame.right + 0.5 || box.left < frame.left - 0.5)) out.over.push(node.tagName);
  });
  if (!input.value) {
    input.value = "1300";
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }
  row.querySelector("form.log button[type=submit]").click();
  await wait(50);
  await card.updateComplete;
  out.calls = window.poolwiseServiceCalls.filter(function (call) { return call.service === "log_manual_dose"; }).map(function (call) { return { product: call.data.product, amount: call.data.amount, volume: call.data.volume }; });
  out.closed = !root.querySelector(".care-row.alkalinity form.log");
  return JSON.stringify(out);
})()`;

// Reads the weather section: its line, its colour, whether it is cut short,
// and its detail once opened.
// What is done by hand: the buttons of the first task, a test logged by
// hand from it, and a task marked as done. ${press}: "manual" (log by hand
// the values given), "done" (press Done) or the index of a button to press.
const handProbe = (press, values = {}) => `(async function () {
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var text = function (node) { return node ? node.textContent.replace(/\\s+/g, " ").trim() : null; };
  var wait = function (ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); };
  var frame = root.querySelector("ha-card").getBoundingClientRect();
  var out = { card: Math.round(frame.width), over: [], scroll: 0 };
  if (window.innerWidth >= frame.width + 60) out.scroll = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  var measure = function (scope, selector) {
    Array.prototype.forEach.call(scope.querySelectorAll(selector), function (node) {
      var box = node.getBoundingClientRect();
      if (!box.width) return;
      if (box.right > frame.right + 0.5 || box.left < frame.left - 0.5) out.over.push(node.tagName + "." + node.className);
    });
  };
  var task = root.querySelector(".tasks .task");
  out.title = text(task && task.querySelector(".task-title"));
  var buttons = task ? task.querySelectorAll(".task-actions .task-button") : [];
  out.buttons = Array.prototype.map.call(buttons, text);
  out.inProbes = Boolean(root.querySelector(".kit-row .manual-button"));
  measure(root, ".tasks, .tasks *");
  var PRESS = ${JSON.stringify(press)};
  var VALUES = ${JSON.stringify(values)};
  if (PRESS === "manual") {
    task.querySelector(".manual-button").click();
    await card.updateComplete;
    var kit = root.querySelector("poolwise-kit-photo");
    await kit.updateComplete;
    var inside = kit.shadowRoot;
    out.manualTitle = text(inside.querySelector(".head b"));
    out.fields = Array.prototype.map.call(inside.querySelectorAll(".field span"), text);
    out.picker = Boolean(inside.querySelector(".picker"));
    inside.querySelector(".log").click();
    await kit.updateComplete;
    out.emptyError = text(inside.querySelector(".error"));
    Object.keys(VALUES).forEach(function (key) {
      var input = inside.querySelector(".field." + key + " input");
      input.value = VALUES[key];
      input.dispatchEvent(new Event("input", { bubbles: true }));
    });
    measure(inside, "*");
    inside.querySelector(".log").click();
    await wait(100);
    await kit.updateComplete;
    out.logged = text(inside.querySelector(".logged"));
    out.note = text(inside.querySelector(".log-note"));
  } else if (PRESS === "done") {
    buttons[buttons.length - 1].click();
    await wait(100);
    await card.updateComplete;
    out.notice = text(root.querySelector(".notice-text"));
    out.alert = root.querySelector(".notice") ? root.querySelector(".notice").getAttribute("role") : null;
    measure(root, ".notice, .notice *");
  } else if (typeof PRESS === "number" && buttons[PRESS]) {
    buttons[PRESS].click();
    await wait(50);
  }
  out.calls = (window.poolwiseServiceCalls || []).map(function (call) { return { name: call.domain + "." + call.service, data: call.data }; });
  return JSON.stringify(out);
})()`;

const SUCTION_PROBE = `(async function () {
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var text = function (node) { return node ? node.textContent.replace(/\\s+/g, " ").trim() : null; };
  var frame = root.querySelector("ha-card").getBoundingClientRect();
  var out = { card: Math.round(frame.width), over: [], scroll: 0, chip: null };
  if (window.innerWidth >= frame.width + 60) out.scroll = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  var measure = function (selector) {
    Array.prototype.forEach.call(root.querySelectorAll(selector), function (node) {
      var box = node.getBoundingClientRect();
      if (!box.width) return;
      if (box.right > frame.right + 0.5 || box.left < frame.left - 0.5) {
        out.over.push((node.className && node.className.baseVal === undefined ? node.className : node.tagName) + " " + Math.round(box.left - frame.left) + ".." + Math.round(box.right - frame.left));
      }
    });
  };
  var chip = root.querySelector(".suction-chip");
  if (!chip) return JSON.stringify(out);
  out.chip = text(chip);
  var pump = root.querySelector(".pump-chip");
  out.afterPump = !!pump && pump.nextElementSibling === chip;
  out.expandedBefore = chip.getAttribute("aria-expanded");
  measure(".pool-actions, .pool-actions *");
  chip.click();
  await card.updateComplete;
  var dialog = root.querySelector(".pump-dialog.suction");
  out.role = dialog ? dialog.getAttribute("role") : null;
  out.dialog = text(dialog);
  var options = dialog ? dialog.querySelectorAll(".suction-options .dialog-button") : [];
  out.options = Array.prototype.map.call(options, text);
  out.marked = Array.prototype.filter.call(options, function (node) { return node.getAttribute("aria-pressed") === "true"; }).map(text);
  measure(".pump-dialog, .pump-dialog *");
  var box = dialog ? dialog.getBoundingClientRect() : null;
  var last = dialog ? dialog.querySelector(".dialog-actions").getBoundingClientRect() : null;
  if (box && last && last.bottom > box.bottom + 0.5) out.over.push("actions below the dialog " + Math.round(last.bottom - box.bottom));
  if (options.length) options[0].click();
  await card.updateComplete;
  out.calls = (window.poolwiseServiceCalls || []).map(function (call) {
    return call.domain + "." + call.service + " " + call.data.entity_id + " " + call.data.option;
  });
  out.closed = !root.querySelector(".pump-dialog.suction");
  return JSON.stringify(out);
})()`;

const WX_PROBE = `(async function () {
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var text = function (node) { return node ? node.textContent.replace(/\\s+/g, " ").trim() : null; };
  var labels = function (nodes) { return Array.prototype.map.call(nodes, text); };
  var frame = root.querySelector("ha-card").getBoundingClientRect();
  var out = { card: Math.round(frame.width), over: [], scroll: 0, sections: root.querySelectorAll(".wx").length };
  if (window.innerWidth >= frame.width + 60) out.scroll = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  var measure = function () {
    Array.prototype.forEach.call(root.querySelectorAll(".wx, .wx *"), function (node) {
      var box = node.getBoundingClientRect();
      if (!box.width) return;
      if (box.right > frame.right + 0.5 || box.left < frame.left - 0.5) {
        out.over.push((node.className && node.className.baseVal === undefined ? node.className : node.tagName) + " " + Math.round(box.left - frame.left) + ".." + Math.round(box.right - frame.left));
      }
    });
  };
  var head = root.querySelector(".wx-head");
  if (!head) return JSON.stringify(out);
  var line = root.querySelector(".wx-line");
  out.line = text(line);
  out.chip = root.querySelector(".wx-head .chip").className.replace(/\\s+/g, " ").trim();
  out.icon = root.querySelectorAll(".wx-head .chip svg").length;
  out.cut = line.scrollWidth > line.clientWidth + 1;
  out.oneLine = line.getBoundingClientRect().height < 30;
  out.notes = labels(root.querySelectorAll(".wx > .wx-note"));
  out.detailBefore = root.querySelectorAll(".wx-detail").length;
  measure();
  head.click();
  await card.updateComplete;
  out.expanded = head.getAttribute("aria-expanded");
  out.full = text(root.querySelector(".wx-full"));
  out.titles = labels(root.querySelectorAll(".wx-title"));
  out.items = labels(root.querySelectorAll(".wx-detail li"));
  out.doing = text(root.querySelector(".wx-detail > p:not(.wx-full):not(.wx-note)"));
  measure();
  head.click();
  await card.updateComplete;
  out.detailAfter = root.querySelectorAll(".wx-detail").length;
  return JSON.stringify(out);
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

  console.log("Reading settling after the pump start");
  summary = await load("view=status&flow=settling&dose=none");
  status = card(summary, "poolwise-card");
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("the pH says why it does not count, the ORP counts", status.rawGauges === 1 && status.flags.join() === "still settling", [status.rawGauges, status.flags]);

  console.log("Readings corrected for the pump");
  summary = await load("view=status&offset=running&dose=none");
  status = card(summary, "poolwise-card");
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check("the corrected value is the large one", status.readings.join() === "7.36,690" && status.rawGauges === 0, status.readings);
  check(
    "the probe and the correction in small",
    status.corrections.join("|") === "probe 7.88 · correction −0.52|probe 688 · correction +2" && status.estimates === 0,
    status.corrections,
  );
  check(
    "the model in the detail of the probe",
    /pump offset \+0\.52 \(automatic, 5 samples, spread 0\.02, last \d+ \w+\)/.test(status.offsets[0] || "") &&
      /pump offset −2 mV/.test(status.offsets[1] || ""),
    status.offsets,
  );
  summary = await load("view=status&offset=started&dose=none&lang=es");
  status = card(summary, "poolwise-card");
  check("no errors", clean(summary), [summary.failure, summary.errors]);
  check(
    "held after a start: «estimado»",
    status.readings[0] === "7,34" && status.estimates === 2 && status.corrections[0] === "estimado bomba recién arrancada · sonda 8,11",
    [status.readings, status.corrections],
  );
  summary = await load("view=status&offset=stopped&dose=none");
  status = card(summary, "poolwise-card");
  check(
    "held after a stop: estimated",
    status.readings[0] === "7.36" && status.corrections[0] === "estimated pump just stopped · probe 6.43",
    [status.readings, status.corrections],
  );
  summary = await load("view=status&offset=rest&dose=none");
  status = card(summary, "poolwise-card");
  check(
    "at rest and settled: the probe itself, not greyed out",
    status.readings[0] === "7.34" && status.corrections[0] === "probe 7.34 · at rest" && status.invalidGauges === 0 && status.estimates === 0,
    [status.readings, status.corrections, status.invalidGauges],
  );
  summary = await load("view=status&offset=problem&dose=none");
  status = card(summary, "poolwise-card");
  check(
    "an offset that cannot be trusted is said",
    status.corrections[0] === "probe 7.88 · correction not applied" && /correction not applied/.test(status.offsets[0] || ""),
    [status.corrections, status.offsets],
  );
  summary = await load("view=status&dose=none");
  status = card(summary, "poolwise-card");
  check("nothing with an integration that does not correct", status.corrections.length === 0 && status.offsets.length === 0, status.corrections);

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

  console.log("Live states (Home Assistant 2027.1)");
  let live = await probe("view=status&force=1", liveProbe("poolwise-card"));
  check("a new hass with nothing changed does not redraw", live.watched && live.unchanged === 0, live);
  check("a watched entity changed behind live states redraws", live.first === 1 && live.pill === "Acid 180/300 mL · 6 min", live);
  check("two changes in a row redraw both times", live.first === 1 && live.second === 1, live);
  check("an entity the card does not watch does not redraw", live.foreign === 0, live);
  check("light and dark follow without a redraw", live.theme === 0 && live.themeFollowed, live);
  check("a change of language redraws", live.language === 1, live);
  live = await probe("view=charts", liveProbe("poolwise-chart-card"));
  check("chart card: states do not redraw, the language does", live.first === 0 && live.second === 0 && live.foreign === 0 && live.language === 1, live);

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

  console.log("Total alkalinity");
  summary = await load("view=status&dose=none");
  check("no row while there is no alkalinity entity", !card(summary, "poolwise-card").care.some((text) => /^Alkalinity/.test(text)), card(summary, "poolwise-card").care);
  let alkalinity = await probe("view=status&dose=none&care=alkalinity", ALKALINITY_PROBE);
  check("measured, with the date of the test and the batch to add", alkalinity.rows === 1 && /^Alkalinity 70 ppm, measured \d+ \w+\.? · low · add 1310 g of increaser \(about €2\.62\)/.test(alkalinity.row), alkalinity.row);
  check("its suggestion is not shown twice", alkalinity.byHand.length === 0, alkalinity.byHand);
  check("logged with the suggested amount already in", alkalinity.prefilled === "1310" && alkalinity.calls.length === 1 && alkalinity.calls[0].product === "alkalinity_increaser" && alkalinity.calls[0].amount === 1310 && alkalinity.calls[0].volume === undefined && alkalinity.closed, alkalinity);
  alkalinity = await probe("view=status&dose=none&care=alkalinity_estimated", ALKALINITY_PROBE);
  check("estimated, from the test and what was added", /^Alkalinity about 85 ppm, estimated: test of \d+ \w+\.? \(70 ppm\) \+ 15 ppm added · measure again 24 h after the increaser/.test(alkalinity.row), alkalinity.row);
  check("logged with no suggestion: the amount is typed", alkalinity.prefilled === "" && alkalinity.calls.length === 1 && alkalinity.calls[0].amount === 1300, alkalinity);
  alkalinity = await probe("view=status&dose=none&care=alkalinity_estimated&lang=es", ALKALINITY_PROBE);
  check("in Spanish", /^Alcalinidad unos 85 ppm, estimada: análisis del \d+ \w+\.? \(70 ppm\) \+ 15 ppm añadidos · vuelve a medir a las 24 h del elevador/.test(alkalinity.row), alkalinity.row);
  for (const width of [320, 600, 768]) {
    alkalinity = await probe(`view=status&dose=none&care=alkalinity&width=${width}`, ALKALINITY_PROBE);
    check(`the row and its form stay inside the card (${width} px)`, alkalinity.over.length === 0 && alkalinity.prefilled === "1310", alkalinity.over);
  }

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

  // The statistics of a value that never changed differ by rounding noise:
  // the axis has to take them as a flat line. A page that hangs on them
  // never leaves its summary, and the load times out.
  console.log("Flat lines with rounding noise");
  const axis = (found, title) => (found.axes || []).find((item) => item.title === title) || { ticks: [], lines: 0, broken: -1 };
  const sane = (found) => found.ticks.length >= 2 && found.ticks.length <= 12 && new Set(found.ticks).size === found.ticks.length && found.broken === 0;
  summary = await load("view=charts&range=7d&ratio=noise").catch((error) => ({ failure: error.message, errors: [], cards: [] }));
  charts = card(summary, "poolwise-chart-card");
  check("the page answers with the first day of a response", clean(summary), [summary.failure, summary.errors]);
  let found = axis(charts, "Learned dose response");
  check("one response chart with one curve", (charts.ratio || {}).panels === 1 && (charts.ratio || {}).lines === 1, charts.ratio);
  check("a few tick values around the value", sane(found) && found.ticks.some((tick) => Number(tick) < 385.9) && found.ticks.some((tick) => Number(tick) > 385.9), found);
  summary = await load("view=charts&range=7d&temps=noise").catch((error) => ({ failure: error.message, errors: [], cards: [] }));
  charts = card(summary, "poolwise-chart-card");
  check("the page answers with water and air at one temperature", clean(summary), [summary.failure, summary.errors]);
  found = axis(charts, "Temperature");
  check("both curves and a few tick values", found.lines === 2 && sane(found) && found.ticks.some((tick) => Number(tick) < 21.4) && found.ticks.some((tick) => Number(tick) > 21.4), found);
  summary = await load("view=editor&card=charts");
  check("the editor of the chart card offers it", card(summary, "poolwise-chart-card-editor").sections.includes("Learned dose response") && card(summary, "poolwise-chart-card-editor").labels.includes("Background effects (waves and blur)"), card(summary, "poolwise-chart-card-editor"));

  console.log("Test kit photo");
  let kit = await probe("view=status&kit=task", kitProbe(true));
  check("a button next to the task and another with the probes", kit.buttons === 2 && kit.inTask && kit.inProbes && kit.label === "Analyse kit photo", kit);
  check("what was read fills two fields that can be corrected", kit.fields.length === 2 && /^2\.[345]\d?$/.test(kit.fields[0]) && /^7(\.0\d?)?$/.test(kit.fields[1]) && kit.confirm === undefined, kit.fields);
  check("five tips for the photo", kit.tips.length === 5 && /Daylight/.test(kit.tips[0]) && /white background/.test(kit.tips[1]), kit.tips);
  check("the button opens the camera of the phone", kit.capture === "environment" && kit.accept === "image/*", [kit.capture, kit.accept]);
  check("the first photo asks for each mark", kit.marksBefore === 0 && kit.analyseDisabled === true && kit.hint === "Touch the centre of: Chlorine tube", [kit.marksBefore, kit.hint]);
  check("six touches place the twelve marks", kit.marks === 12 && kit.analyseReady === true && /Check the marks/.test(kit.hintAfter), [kit.marks, kit.hintAfter]);
  check("the reading of both tubes with its doubt", kit.readings.length === 2 && /Chlorine By colour 2\.[345] ± 0\.\d+ ppm between 1\.5 and 3\.0/.test(kit.readings[0]) && /pH By colour 7\.0\d ± 0\.10 between 6\.8 and 7\.2/.test(kit.readings[1]), kit.readings);
  check("a good photo offers to log", /The photo is good/.test(kit.verdict) && kit.logButton === "Log" && kit.callsBefore === 0, [kit.verdict, kit.logButton]);
  let logged = (kit.calls || []).filter((call) => call.name === "poolwise.log_water_test");
  check("Log calls log_water_test as a photo", logged.length === 1 && logged[0].data.source === "photo" && Math.abs(logged[0].data.ph - 7.0) < 0.06 && Math.abs(logged[0].data.free_chlorine - 2.4) < 0.15 && logged[0].data.config_entry_id === "demo", kit.calls);
  check("the reading is confirmed, the task is said to be closed and the panel closes", /^Logged: free chlorine 2\.\d ppm, pH 7\.0\d\. Task closed\.$/.test(kit.logged) && kit.closed === true, [kit.logged, kit.closed]);
  check("the photo is deleted once logged", kit.kitCalls.slice(0, 3).join() === "upload,analyze,discard", kit.kitCalls);
  check("the second photo proposes the marks of the first", kit.proposed === 12 && /Check the marks/.test(kit.proposedHint) && /not found/.test(kit.proposedFound) && /marks of the last photo/.test(kit.proposedFound), [kit.proposed, kit.proposedHint, kit.proposedFound]);
  check("and they are not analysed until they are checked on this photo", kit.proposedReady === false && kit.reviewedReady === true, [kit.proposedReady, kit.reviewedReady]);

  kit = await probe("view=status&kit=ai", kitProbe(false));
  check("with an AI task both readings are shown", kit.readings.length === 2 && /AI 7\.1\d/.test(kit.readings[1]) && /agree/.test(kit.verdict) && kit.logButton === "Log" && /Even light/.test(kit.notes), kit);
  check("nothing is logged without the user", kit.calls.length === 0, kit.calls);

  kit = await probe("view=status&kit=disagree", kitProbe(true));
  check("readings that do not agree can still be logged", /do not agree: take another photo, or correct the values/.test(kit.verdict) && kit.logButton === "Log" && /AI 7\.6\d/.test(kit.readings[1]), kit);
  check("but Log asks once more first, and logs nothing yet", kit.confirm === "Doubtful: pH. Log the values all the same? Only what is doubtful is kept as such." && kit.callsAtConfirm === 0, [kit.confirm, kit.callsAtConfirm]);
  logged = (kit.calls || []).filter((call) => call.name === "poolwise.log_water_test");
  check("confirmed: only the value they are apart on is logged as doubtful", logged.length === 1 && logged[0].data.source === "photo" && JSON.stringify(logged[0].data.doubtful) === '["ph"]' && /^Logged: free chlorine/.test(kit.logged), [kit.calls, kit.logged]);

  kit = await probe("view=status&kit=retake&lang=es", kitProbe(true, { ph: "7,4" }));
  check("a poor photo says what failed and how to fix it, in Spanish", /La foto es dudosa/.test(kit.verdict) && /sombra sobre parte del kit\. Ponlo entero a la misma luz/.test(kit.issues.join()) && /Reflejo en el tubo de pH.*Inclina/.test(kit.issues.join()) && /agítalo/.test(kit.warnings.join()) && kit.label === "Analizar foto del kit", kit);
  check("Log is there all the same, with what could be read", kit.logButton === "Anotar" && kit.fields.length === 2 && /^2,[345]\d?$/.test(kit.fields[0]) && kit.fields[1] === "", [kit.logButton, kit.fields]);
  logged = (kit.calls || []).filter((call) => call.name === "poolwise.log_water_test");
  check("the corrected values are logged after the extra confirmation", kit.confirm === "La foto es dudosa: ¿anotar estos valores de todas formas?" && kit.callsAtConfirm === 0 && logged.length === 1 && logged[0].data.ph === 7.4 && logged[0].data.doubtful === true && /^Anotado: cloro libre 2,\d ppm, pH 7,4\d?\. Tarea cerrada\.$/.test(kit.logged), [kit.confirm, kit.calls, kit.logged]);
  for (const lang of ["en", "es"]) {
    kit = await probe(`view=status&kit=retake&width=320&lang=${lang}`, kitProbe(true, { ph: "7.4" }));
    check(`the doubtful reading stays inside the card on a phone (320 px, ${lang})`, kit.kitOver === 0 && kit.kitWidth <= 320 && typeof kit.confirm === "string", [kit.kitOver, kit.kitWidth]);
  }
  kit = await probe("view=status&kit=retake", kitProbe("close"));
  check("closing with a reading that was not logged says so", kit.notice === "The test has not been saved" && kit.calls.length === 0 && kit.closed === true, [kit.notice, kit.calls]);
  kit = await probe("view=status&kit=task&lang=es", kitProbe("close"));
  check("and so does a good one, in Spanish", kit.notice === "El análisis no se ha guardado", kit.notice);

  check("two ways to give a photo: the camera, and one already taken", kit.pickers.length === 2 && kit.pickers[0].label === "Hacer foto" && kit.pickers[1].label === "Elegir foto" && kit.pickers[0].capture === "environment" && kit.pickers[1].capture === null && kit.pickers[1].accept === "image/*", kit.pickers);
  let photo = await probe("view=status&kit=task", photoProbe());
  check("a photo is drawn as its EXIF data says to hold it", photo.turned[1] === "400 200 red blue" && photo.turned[3] === "400 200 blue red" && photo.turned[6] === "200 400 red blue" && photo.turned[8] === "200 400 blue red", photo.turned);
  check("a large photo is made smaller before it is sent", photo.big === "1600 1200" && photo.bigLength <= 3000000, [photo.big, photo.bigBytes, photo.bigLength]);
  check("a file that is no photo is refused", photo.notImage === "not an image", photo.notImage);
  check("a photo chosen from the library is sent upright", photo.libraryCapture === null && photo.uploads === 1 && photo.sent === "200 400 red", photo);

  console.log("Done by hand");
  let hand = await probe("view=status&kit=task", handProbe("manual", { free_chlorine: "1.5", ph: "7.3" }));
  check("the task to measure has a button to log by hand", hand.buttons.join() === "Analyse kit photo,Log by hand,Done" && hand.inProbes, hand.buttons);
  check("it asks for the two values and for no photo", hand.manualTitle === "Log a test by hand" && hand.fields.join() === "Free chlorine (ppm),pH" && hand.picker === false && /Write the free chlorine/.test(hand.emptyError), hand);
  logged = hand.calls.filter((call) => call.name === "poolwise.log_water_test");
  check("and logs them as read on the kit", logged.length === 1 && logged[0].data.source === "kit" && logged[0].data.ph === 7.3 && logged[0].data.free_chlorine === 1.5 && logged[0].data.doubtful === undefined && hand.logged === "Logged: free chlorine 1.5 ppm, pH 7.30. Task closed.", [hand.calls, hand.logged]);
  hand = await probe("view=status&kit=task", handProbe("manual", { free_chlorine: "1.5" }));
  check("free chlorine alone: logged, and told that it does not check the ORP", /^Logged: free chlorine 1\.5 ppm\./.test(hand.logged) && /only compared with the ORP probe if you also log the pH/.test(hand.note), [hand.logged, hand.note]);
  hand = await probe("view=status&kit=task", handProbe("done"));
  check("the task marked as done with no test logged says so", hand.notice === "No test has been logged: the task will come back in 12 h. Log it with the photo or by hand." && hand.alert === "alert", hand);
  hand = await probe("view=status&kit=none&filter=question", handProbe(1));
  check("the power came back up: three answers and no plain Done", hand.title === "Have you cleaned the filter or the basket?" && hand.buttons.join() === "Filter washed,Only the basket,No", hand);
  check("an answer goes to PoolWise", hand.calls.length === 1 && hand.calls[0].name === "poolwise.answer_filter_question" && hand.calls[0].data.answer === "basket_only" && hand.calls[0].data.config_entry_id === "demo", hand.calls);
  for (const lang of ["en", "es"]) {
    hand = await probe(`view=status&kit=task&filter=question&width=320&lang=${lang}`, handProbe("none"));
    check(`the question and its answers stay inside the card on a phone (320 px, ${lang})`, hand.buttons.length === 3 && hand.over.length === 0 && hand.scroll <= 0 && hand.card <= 320, [hand.card, hand.over.slice(0, 6)]);
    hand = await probe(`view=status&kit=task&width=320&lang=${lang}`, handProbe("manual", { ph: lang === "es" ? "7,3" : "7.3" }));
    check(`logging by hand stays inside the card on a phone (320 px, ${lang})`, hand.over.length === 0 && /pH 7[.,]30?\.? /.test(hand.logged + " ") && hand.card <= 320, [hand.card, hand.over.slice(0, 6), hand.logged]);
    hand = await probe(`view=status&kit=task&width=320&lang=${lang}`, handProbe("done"));
    check(`the notice stays inside the card on a phone (320 px, ${lang})`, typeof hand.notice === "string" && hand.over.length === 0 && hand.card <= 320, [hand.card, hand.over.slice(0, 6)]);
  }

  console.log("Test kit photo: the kit found in the photo");
  let flow = await probe("view=status&kit=task&width=420", flowProbe(["view", "analyse", "pick", "log", "again"]));
  const near = (value, wanted, slack) => Math.abs(value - wanted) <= slack;
  check("a small kit is cut out from the original file, in the place of the photo", flow.uploads.length === 2 && flow.uploads[0].frame === null && flow.uploads[1].frame.length === 4 && flow.uploads[1].replaces === "demo-1" && flow.photo[0] < 1000 && flow.stripPx > 40, [flow.uploads, flow.photo, flow.stripPx]);
  check("the marks come with the photo, where the kit is", flow.marks === 12 && flow.zones === 12 && flow.truthOff < 0.001 && flow.analyseReady === true && /^Kit found\. Check that each mark/.test(flow.found) && /cut out from the original file/.test(flow.found) && flow.foundClass === "found good", [flow.marks, flow.zones, flow.truthOff, flow.found]);
  check("the view stands the kit upright and fills with it", near(flow.up[0], 0, 2) && flow.up[1] < -100 && flow.chlorineLeft === true && flow.inSight === true && flow.fills > 0.5 && flow.whole === true, [flow.up, flow.chlorineLeft, flow.inSight, flow.fills]);
  check("each mark is drawn where the browser draws its place", flow.markOff < 1, flow.markOff);
  for (const state of ["framed", "zoomed", "quarter", "fine", "wheel", "whole"]) {
    check(`a touch gives the right place of the photo (${state})`, flow.touch[state] < 0.002 && flow.markAt[state] < 1.5, [flow.touch[state], flow.markAt[state]]);
  }
  check("the marks keep their size and the zones grow with the zoom", flow.markSize[0] === flow.markSize[1] && near(flow.zoneGrowth, 1.5, 0.01) && near(flow.zoomGrowth, 1.5, 0.01), [flow.markSize, flow.zoneGrowth, flow.zoomGrowth]);
  check("the wheel zooms about the pointer and two fingers about their middle", flow.wheel[0] === true && flow.wheel[1] < 0.002 && near(flow.pinch, flow.pinchWanted, 0.02), [flow.wheel, flow.pinch, flow.pinchWanted]);
  check("a double tap zooms and places nothing", flow.doubleTap[0] === 2.5 && flow.doubleTap[1] === 0, flow.doubleTap);
  check("a dragged mark follows the finger, alone, under a magnifier beside it", flow.drag < 0.002 && flow.loupe === true && flow.loupeSize === 112 && flow.loupeGone === true && flow.othersMoved === 0, [flow.drag, flow.loupe, flow.loupeSize, flow.othersMoved]);
  check("the arrow keys move a mark by a pixel of the screen", near(flow.key[0], 1, 0.3) && near(flow.key[1], 0, 0.3), flow.key);
  check("a finger scrolls the page unless the photo is zoomed or it is on a mark", flow.touchActionWhole === "pan-y" && flow.touchActionZoomed === "none" && flow.touchAction.mark === "none", [flow.touchActionWhole, flow.touchActionZoomed, flow.touchAction]);
  check("the view has a button for everything, with a name", ["Zoom out", "Zoom in", "Rotate 90°", "Fit", "View whole photo", "Move left", "Move up", "Move down", "Move right"].every((label) => flow.labels.includes(label)) && flow.panButtons === 4 && flow.fine === "17°", [flow.labels, flow.fine]);
  check("View whole photo undoes the framing, and Frame the kit brings it back", flow.wholeView[0] === 1 && flow.wholeView[1] === 0 && flow.wholeView[2] < 1 && flow.wholeView[3] < 1 && flow.frameButton === true, flow.wholeView);
  check("the corrected marks are sent as fractions of the photo, as seen by the user", flow.corrected > 0.005 && flow.sent === 0 && flow.confirmed === true, [flow.corrected, flow.sent, flow.confirmed]);
  check("the result keeps the framing and reads both tubes", flow.sameFraming === true && flow.readings.length === 2 && /By colour 2\.[345] ± 0\.\d+ ppm/.test(flow.readings[0]) && /By colour 7\.0\d ± 0\.10/.test(flow.readings[1]) && /The photo is good/.test(flow.verdict), [flow.sameFraming, flow.readings, flow.verdict]);
  check("the liquid is shown next to each strip of its scale", flow.compare.length === 2 && flow.compare[0].name === "Compare by eye: Chlorine" && flow.compare[0].strips.join() === "0.3,0.5,1.0,1.5,3.0" && flow.compare[0].gaps === 4 && flow.compare[0].nearest === "3.0" && flow.compare[0].same === true && flow.compare[1].nearest === "6.8" && /Touch a strip/.test(flow.compareHint), flow.compare);
  check("touching a strip, or between two, puts that value in the field", flow.pickedGap === "2.25" && flow.picked === "3" && flow.pickedCell === "3.0", [flow.pickedGap, flow.picked, flow.pickedCell]);
  logged = (flow.calls || []).filter((call) => call.name === "poolwise.log_water_test");
  check("and it is logged as a good photo", logged.length === 1 && logged[0].data.free_chlorine === 3 && logged[0].data.ph === 7 && logged[0].data.source === "photo" && logged[0].data.doubtful === undefined && flow.confirm === undefined, [flow.calls, flow.confirm]);
  check("no kit in the next photo: the marks of the whole photo, to be checked", flow.again.foundClass === "found poor" && /not found/.test(flow.again.found) && /No test kit could be seen/.test(flow.again.found) && flow.again.marks === 12 && flow.again.guesses === 12 && flow.again.ready === false && flow.again.reviewed === true && flow.again.whole === true && flow.again.off < 0.02, flow.again);
  check("Locate again puts the marks, says why it is not sure and points at the doubtful one", /not for sure/.test(flow.again.located) && /cover part of the scales/.test(flow.again.located) && flow.again.doubts.join() === "ph:0" && flow.again.framed === true && flow.again.calls.join() === "upload,upload,analyze,discard,upload,locate", flow.again);

  flow = await probe("view=status&kit=range&width=420&lang=es", flowProbe(["analyse", "pick", "log"], 310));
  check("a chlorine deeper than its last strip is that strip or more, never a capped range, and an empty field, in Spanish", /^Por color 1,5 ppm o más$/.test(flow.readings[0]) && flow.fields[0] === "" && flow.fields[1] === "7" && /más intenso que sus franjas impresas/.test(flow.issues.join()) && /puede estar por encima de la escala/.test(flow.issues.join()) && flow.faults.join() === "free_chlorine:-1", [flow.readings, flow.fields, flow.issues, flow.faults]);
  check("and a very high chlorine is warned of, for the pH", flow.warnings.length === 1 && /si es muy alto, el tubo de pH puede dar lecturas falsas/.test(flow.warnings[0]), flow.warnings);
  logged = (flow.calls || []).filter((call) => call.name === "poolwise.log_water_test");
  check("the value picked by eye is logged as doubtful, the pH as a good one", flow.picked === "3" && flow.confirm === "Dudoso: cloro. ¿Anotar los valores de todas formas? Solo lo dudoso se guarda como tal." && flow.callsAtConfirm === 0 && logged.length === 1 && logged[0].data.free_chlorine === 3 && logged[0].data.ph === 7 && JSON.stringify(logged[0].data.doubtful) === '["free_chlorine"]', [flow.picked, flow.confirm, flow.calls]);
  check("the kit is framed upright however it was turned", near(flow.up[0], 0, 2) && flow.up[1] < -100 && flow.chlorineLeft === true && flow.inSight === true, [flow.up, flow.chlorineLeft, flow.inSight]);
  for (const lang of ["en", "es"]) {
    flow = await probe(`view=status&kit=range&width=320&lang=${lang}`, flowProbe(["analyse", "pick", "log", "stop"], 37));
    check(`the view and the comparison stay inside the card on a phone (320 px, ${lang})`, flow.over === 0 && flow.kitWidth <= 320 && typeof flow.confirm === "string", [flow.over, flow.kitWidth, flow.confirm]);
  }

  flow = await probe("view=status&kit=above&width=420", flowProbe(["analyse"]));
  check("a chlorine turned orange is more than the last strip, with no value proposed", /^By colour more than 3\.0 ppm$/.test(flow.readings[0]) && flow.fields[0] === "" && flow.fields[1] === "7" && flow.faults.join() === "free_chlorine:-1,ph:-1", [flow.readings, flow.fields, flow.faults]);
  check("its pH is doubtful, with the reason", flow.issues.length === 2 && /off its scale/.test(flow.issues[0]) && /the pH tube reads false with that much chlorine, so this pH is doubtful/.test(flow.issues[1]), flow.issues);
  check("no more chlorine, and a diluted sample to know how much there is", flow.warnings.length === 3 && /above the last strip/.test(flow.warnings[0]) && /^Much chlorine/.test(flow.warnings[1]) && /^Do not add chlorine\. Repeat the measurement with the sample diluted by half with chlorine-free water, and multiply the chlorine you read by two\.$/.test(flow.warnings[2]), flow.warnings);
  for (const lang of ["en", "es"]) {
    flow = await probe(`view=status&kit=above&width=320&lang=${lang}`, flowProbe(["analyse", "log", "stop"], 37));
    check(`above the scale stays inside the card on a phone and asks twice for both values (320 px, ${lang})`, flow.over === 0 && flow.kitWidth <= 320 && typeof flow.confirm === "string" && (lang === "en" || (/^Por color más de 3,0 ppm$/.test(flow.readings[0]) && /No añadas cloro/.test(flow.warnings.join()))), [flow.over, flow.kitWidth, flow.confirm, flow.readings, flow.warnings]);
  }

  kit = await probe("view=status&kit=none", kitProbe(true));
  check("an older integration has no photo button", kit.buttons === 0, kit);

  console.log("Weather episodes and the cleaning mode");
  let weather = await probe("view=status&weather=mud", WEATHER_PROBE);
  check("the next episode, when, and the change of plan", /^Weather Mud rain: tomorrow 14:00–20:00 · plan adjusted \(\+1 h of filtration\)$/.test(weather.plan), weather.plan);
  check("the vacuum task starts the cleaning mode", weather.buttons.join() === "Start cleaning mode,Vacuum to waste,Floor is clean" && weather.cleaning === null, weather.buttons);
  check("its button presses the button of the integration", weather.calls.join() === "button.press button.poolwise_cleaning_start", weather.calls);
  weather = await probe("view=status&weather=cleaning&lang=es", WEATHER_PROBE);
  check("the step of the cleaning with its buttons, in Spanish", /Modo limpieza\s*Pasa el limpiafondos.*paso 2 de 3/s.test(weather.cleaning) && weather.cleaningButtons.join() === "Más tiempo,Parar,El fondo está limpio", [weather.cleaning, weather.cleaningButtons]);
  check("no second cleaning can be started meanwhile", weather.buttons.join() === "El fondo está limpio", weather.buttons);

  console.log("Long tasks");
  for (const [name, width] of [["a phone", 320], ["a tablet", 600], ["a desktop", 1000]]) {
    for (const lang of ["en", "es"]) {
      const long = await probe(`view=status&tasks=long&care=issues&width=${width}&lang=${lang}`, TASKS_PROBE);
      const where = `${name} (${width} px, ${lang})`;
      const [dose, tablets] = long.tasks;
      check(`nothing runs past the card on ${where}`, long.over.length === 0 && long.scroll <= 0 && long.card <= width, [long.card, long.scroll, long.over.slice(0, 6)]);
      check(`the long title of a task wraps on ${where}`, long.tasks.length === 2 && /560 mL/.test(dose.title) && !dose.inChip && dose.mark && dose.width <= long.card && (width > 600 || dose.lines >= 2), dose);
      check(`what the title says is not said twice on ${where}`, !/^1\./.test(dose.description) && /^2\./.test(dose.description) && tablets.description === null, [dose.description, tablets.description]);
      check(`its button still marks it as done on ${where}`, dose.buttons.length === 1 && long.calls.join() === "todo.update_item chlorine" && long.plan.length > 100, [dose.buttons, long.calls]);
    }
  }

  console.log("Cost");
  let money = await probe("view=status&dose=none&care=byhand", COST_PROBE);
  check("today and this month, with the split and the solar share", money.blocks === 1 && money.rows.length === 2 && /^Today €0\.42 electricity €0\.30 · product €0\.12 · 64 % solar$/.test(money.rows[0]) && /^This month €9\.80 electricity €6\.90 · product €2\.90 · 58 % solar$/.test(money.rows[1]), money.rows);
  check("the cheapest way by hand stands apart from the steps", money.cheapest.length === 1 && /^The cheapest: 160 g of dichlor granules, about 0\.48 EUR/.test(money.cheapest[0]) && money.steps.length === 8 && !money.steps.some((step) => /The cheapest/.test(step)), [money.cheapest, money.steps.length]);
  money = await probe("view=status&dose=none&care=byhand&lang=es", COST_PROBE);
  check("in Spanish", /^Hoy 0,42\s€ electricidad 0,30\s€ · producto 0,12\s€ · 64 % solar$/.test(money.rows[0]) && /^Este mes 9,80\s€/.test(money.rows[1]) && /^Lo más barato: 160 g/.test(money.cheapest[0]), [money.rows, money.cheapest]);
  money = await probe("view=status&dose=none&care=issues", COST_PROBE);
  check("a single suggestion says what it costs", money.care.some((row) => /Add 120 g of granular dichlor.*\(about €0\.36, the cheapest\)$/.test(row)), money.care);
  money = await probe("view=status&dose=none&care=byhand&cost=none", COST_PROBE);
  check("no prices: no cost line and nothing marked", money.blocks === 0 && money.cheapest.length === 0 && money.steps.length === 8, [money.blocks, money.cheapest]);
  money = await probe("view=status&dose=none&show_cost=false", COST_PROBE);
  check("hidden by its option", money.blocks === 0, money.blocks);
  for (const [name, width] of [["a phone", 320], ["a tablet", 600], ["a desktop", 1000]]) {
    for (const lang of ["en", "es"]) {
      money = await probe(`view=status&dose=none&care=byhand&cost=long&width=${width}&lang=${lang}`, COST_PROBE);
      check(`large amounts stay inside the card on ${name} (${width} px, ${lang})`, money.rows.length === 2 && money.over.length === 0 && money.scroll <= 0 && money.card <= width, [money.card, money.scroll, money.over.slice(0, 6)]);
    }
  }
  summary = await load("view=editor");
  check("the editor offers it", card(summary, "poolwise-card-editor").sections.includes("Cost (today and this month)"), card(summary, "poolwise-card-editor").sections);

  console.log("Weather at a glance");
  let wx = await probe("view=status", WX_PROBE);
  check("nothing to tell and no sensor: no section", wx.sections === 0, wx.sections);
  wx = await probe("view=status&weather=quiet", WX_PROBE);
  check("auto with nothing to tell: no section", wx.sections === 0, wx.sections);
  wx = await probe("view=status&weather=quiet&show_weather=always", WX_PROBE);
  check("always: an empty line", wx.sections === 1 && wx.line === "No warnings or episodes in 48 h" && wx.chip === "chip" && wx.notes.length === 0, [wx.line, wx.chip]);
  wx = await probe("view=status&weather=quiet&show_weather=off", WX_PROBE);
  check("off: nothing", wx.sections === 0, wx.sections);
  wx = await probe("view=status&weather=mud&show_weather=false", WX_PROBE);
  check("false, of an older card, hides it too", wx.sections === 0, wx.sections);
  wx = await probe("view=status&weather=mud", WX_PROBE);
  check("mud rain: its chip, when, and the plan", wx.sections === 1 && wx.chip === "chip warn" && wx.icon === 1 && wx.line === "Mud rain: tomorrow 14:00–20:00 · plan adjusted (+1 h of filtration)", [wx.chip, wx.line]);
  check("closed until it is touched, then the whole story", wx.detailBefore === 0 && wx.expanded === "true" && wx.detailAfter === 0 && wx.full === wx.line && wx.titles.join("|") === "Episodes|What PoolWise is doing|Sources", [wx.detailBefore, wx.expanded, wx.titles]);
  check("what PoolWise does in the episode and the sources", /Mud rain tomorrow: 4 mm in an hour.*Nothing is dosed while it rains\. Afterwards, 1 h more of filtration/.test(wx.items[0]) && wx.items.slice(1).join("|") === "Forecast: working|AEMET: working|Dust (Open-Meteo): working" && wx.doing === "Nothing for now.", [wx.items, wx.doing]);
  wx = await probe("view=status&weather=mud&lang=es", WX_PROBE);
  check("in Spanish", wx.line === "Lluvia de barro: mañana 14:00–20:00 · plan ajustado (+1 h de filtrado)" && wx.titles.join("|") === "Episodios|Qué hace PoolWise|Fuentes", [wx.line, wx.titles]);
  wx = await probe("view=status&weather=alert", WX_PROBE);
  check("an orange warning in force comes first, in its colour", wx.chip === "chip alert-orange" && wx.line === "Orange warning for rain: today until 23:59", [wx.chip, wx.line]);
  check("its detail: the warning with its zone, the episode, the dosing paused", wx.titles[0] === "Official warnings" && /^Orange warning for rain: today until 23:59 · Example zone$/.test(wx.items[0]) && /Heavy rain now: orange warning/.test(wx.items[1]) && wx.doing === "dosing paused", [wx.items, wx.doing]);
  wx = await probe("view=status&weather=alert&lang=es", WX_PROBE);
  check("the warning in Spanish", wx.line === "Aviso naranja por lluvia: hoy hasta las 23:59" && wx.doing === "dosificación en pausa", [wx.line, wx.doing]);
  wx = await probe("view=status&weather=failing", WX_PROBE);
  check("a source that fails: a discreet line", wx.sections === 1 && wx.chip === "chip" && wx.line === "AEMET has no data: key expired" && wx.notes.length === 0 && wx.items.includes("AEMET: key expired"), [wx.line, wx.notes, wx.items]);
  wx = await probe("view=status&weather=failing&lang=es", WX_PROBE);
  check("the failing source in Spanish", wx.line === "AEMET sin datos: clave caducada", wx.line);
  wx = await probe("view=status&weather=expiring", WX_PROBE);
  check("a key about to expire under the episode", /^Mud rain: tomorrow/.test(wx.line) && wx.notes.join() === "AEMET: the key expires in 9 days", [wx.line, wx.notes]);
  wx = await probe("view=status&weather=expiring&lang=es", WX_PROBE);
  check("the key about to expire in Spanish", wx.notes.join() === "AEMET: la clave caduca en 9 días", wx.notes);
  for (const [name, width] of [["a phone", 320], ["a tablet", 600]]) {
    for (const lang of ["en", "es"]) {
      for (const mode of ["mud", "alert", "expiring", "failing"]) {
        wx = await probe(`view=status&weather=${mode}&width=${width}&lang=${lang}`, WX_PROBE);
        check(`${mode} stays inside the card on ${name} (${width} px, ${lang})`, wx.sections === 1 && wx.oneLine && wx.over.length === 0 && wx.scroll <= 0 && wx.card <= width, [wx.card, wx.scroll, wx.over.slice(0, 6)]);
      }
    }
  }
  wx = await probe("view=status&weather=mud&width=320", WX_PROBE);
  check("a long line is cut short on a phone and whole in the detail", wx.cut === true && wx.oneLine === true && /plan adjusted \(\+1 h of filtration\)$/.test(wx.full), [wx.cut, wx.full]);
  wx = await probe("view=status&tasks=long&width=320", WX_PROBE);
  check("an older integration: its sentence, cut short too", wx.sections === 1 && wx.cut === true && /^Plan adjusted: orange warning of rain and storm/.test(wx.line) && wx.over.length === 0, [wx.line, wx.over]);
  summary = await load("view=editor");
  check("the editor offers the three ways", card(summary, "poolwise-card-editor").labels.includes("Weather (warnings, episodes and the air line)"), card(summary, "poolwise-card-editor").labels);

  console.log("Suction");
  let suction = await probe("view=status&dose=none", SUCTION_PROBE);
  check("an integration without the select: no chip", suction.chip === null, suction.chip);
  suction = await probe("view=status&dose=none&suction=cleaner", SUCTION_PROBE);
  check("a small chip next to the pump says where the valves are", suction.chip === "Pool cleaner" && suction.afterPump && suction.expandedBefore === "false", suction);
  check("touched: the four positions, the one of now marked", suction.role === "dialog" && /Where does the pump take its water from\?/.test(suction.dialog) && suction.options.join() === "Skimmers,Main drain,Pool cleaner,Mixed" && suction.marked.join() === "Pool cleaner", suction);
  check("another position: the select of PoolWise is changed, and it closes", suction.calls.join() === "select.select_option select.poolwise_suction skimmers" && suction.closed, suction);
  suction = await probe("view=status&dose=none&suction=main_drain&lang=es", SUCTION_PROBE);
  check("in Spanish", suction.chip === "Sumidero de fondo" && /¿De dónde aspira la bomba\?/.test(suction.dialog) && suction.options.join() === "Skimmers,Sumidero de fondo,Limpiafondos,Mezcla", suction);
  for (const [name, width] of [["a phone", 320], ["a tablet", 600]]) {
    for (const lang of ["en", "es"]) {
      for (const query of ["dose=none&suction=main_drain", "suction=mixed", "flow=off&suction=cleaner&boost=1"]) {
        suction = await probe(`view=status&${query}&width=${width}&lang=${lang}`, SUCTION_PROBE);
        check(`${query} stays inside the card on ${name} (${width} px, ${lang})`, suction.chip !== null && suction.over.length === 0 && suction.scroll <= 0 && suction.card <= width, [suction.card, suction.scroll, suction.over.slice(0, 6)]);
      }
    }
  }

  console.log("Wind with leaves");
  wx = await probe("view=status&weather=leaves&suction=cleaner", WX_PROBE);
  check("nothing else coming: its line, at a low level", wx.sections === 1 && wx.chip === "chip accent" && wx.line === "Wind with leaves tomorrow: check the pool cleaner afterwards" && wx.notes.length === 0, [wx.chip, wx.line, wx.notes]);
  wx = await probe("view=status&weather=leaves&suction=cleaner&lang=es", WX_PROBE);
  check("in Spanish", wx.line === "Viento con hojas mañana: revisa el limpiafondos después", wx.line);
  wx = await probe("view=status&weather=leaves&suction=skimmers", WX_PROBE);
  check("with the suction elsewhere: the baskets", wx.line === "Wind with leaves tomorrow: check the baskets afterwards", wx.line);
  wx = await probe("view=status&weather=leaves_mud&suction=cleaner", WX_PROBE);
  check("under an episode: a note, and the episode keeps its line", /^Mud rain: tomorrow/.test(wx.line) && wx.chip === "chip warn" && wx.notes.join() === "Wind with leaves tomorrow: check the pool cleaner afterwards", [wx.line, wx.notes]);
  for (const [name, width] of [["a phone", 320], ["a tablet", 600]]) {
    for (const lang of ["en", "es"]) {
      for (const mode of ["leaves", "leaves_mud"]) {
        wx = await probe(`view=status&weather=${mode}&suction=cleaner&width=${width}&lang=${lang}`, WX_PROBE);
        check(`${mode} stays inside the card on ${name} (${width} px, ${lang})`, wx.sections === 1 && wx.oneLine && wx.over.length === 0 && wx.scroll <= 0 && wx.card <= width, [wx.card, wx.scroll, wx.over.slice(0, 6)]);
      }
    }
  }

  // The lines under the temperature lie on the water, which is dark on
  // every theme: light text on a dark backing where the theme is light.
  console.log("Text over the water");
  const WHITE = "rgb(255, 255, 255)";
  const CLEAR = "rgba(0, 0, 0, 0)";
  summary = await load("view=status&theme=auto&mode=light&flow=old");
  let [backing, line, air, warning, large] = card(summary, "poolwise-card").onWater;
  check("a light theme: white lines on a dark backing", clean(summary) && line.color === WHITE && air.color === WHITE && line.opacity === "1" && air.opacity === "1" && backing.background === "rgba(4, 20, 36, 0.8)", [backing, line, air]);
  check("a light theme: the warning in a bright tone", warning.color === "rgb(251, 191, 36)", warning);
  check("a light theme: the large temperature keeps the text colour of the theme", large.color === "rgb(28, 39, 51)", large);
  for (const [name, query] of [["a dark theme", "theme=auto&mode=dark"], ["glass", "theme=glass"]]) {
    summary = await load(`view=status&${query}`);
    [backing, line, air] = card(summary, "poolwise-card").onWater;
    check(`${name}: no backing`, clean(summary) && backing.background === CLEAR && line.color === air.color && line.opacity === "0.92", [backing, line, air]);
  }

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
