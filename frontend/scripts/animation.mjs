// How the dose animation steps down on a slow device, in a real browser.
//
// The card measures its frames while a dose is animated: these checks load
// the demo with work added to every frame (?busy=), with work only while the
// page loads (?busy_load=) and with the CPU slowed down, and read what the
// card decided from the data-animation-* attributes of its element. They
// run in real time, about three minutes in all.
//
// Usage: npm run build && node scripts/animation.mjs
//        CHROME_BIN=/path/to/chrome node scripts/animation.mjs
import { sleep, start, until } from "./cdp.mjs";

const PORT = Number(process.env.PORT || 8145);
let failed = 0;

function check(name, ok, detail) {
  if (!ok) failed += 1;
  console.log(`  ${ok ? "ok  " : "FAIL"}  ${name}${ok ? "" : `  ${JSON.stringify(detail)}`}`);
}

const STATE = `(function () {
  var card = document.querySelector("poolwise-card");
  if (!card || !card.shadowRoot || !card.shadowRoot.querySelector("ha-card")) return null;
  var moving = Array.prototype.filter.call(
    card.shadowRoot.querySelectorAll(".dosing.flow .bubble"),
    function (bubble) { return getComputedStyle(bubble).animationName !== "none"; }
  ).length;
  return {
    requested: card.getAttribute("data-animation-requested"),
    applied: card.getAttribute("data-animation-applied"),
    reason: card.getAttribute("data-animation-reason"),
    fps: card.hasAttribute("data-animation-fps") ? Number(card.getAttribute("data-animation-fps")) : null,
    moving: moving,
  };
})()`;

// End the dose and start it again: the next dose of the same pool.
const NEW_DOSE = `(function () {
  var card = document.querySelector("poolwise-card");
  var dosing = card.hass;
  var states = Object.assign({}, dosing.states);
  Object.keys(states).forEach(function (id) {
    if (/_dose$/.test(id) && states[id].state === "dosing") states[id] = Object.assign({}, states[id], { state: "idle" });
    if (/^binary_sensor\.(acid|chlorine)_pump$/.test(id) && states[id].state === "on") states[id] = Object.assign({}, states[id], { state: "off" });
  });
  card.hass = Object.assign({}, dosing, { states: states });
  return card.updateComplete.then(function () {
    var between = card.getAttribute("data-animation-applied");
    card.hass = dosing;
    return card.updateComplete.then(function () {
      return new Promise(function (resolve) { setTimeout(resolve, 200); });
    }).then(function () { return between; });
  });
})()`;

const chrome = await start(PORT);
try {
  const tab = await chrome.openTab();
  const state = () => tab.evaluate(STATE);
  const load = async (query, throttle = 1) => {
    await tab.send("Emulation.setCPUThrottlingRate", { rate: 1 });
    await tab.open(`view=status&effects=off&${query}`);
    await until(state, "the card");
    if (throttle > 1) await tab.send("Emulation.setCPUThrottlingRate", { rate: throttle });
  };
  /** Wait until the card says `applied`, or for `seconds`; returns what it says then. */
  const settle = async (seconds, done) => {
    const deadline = Date.now() + seconds * 1000;
    let now = await state();
    while (Date.now() < deadline && !done(now)) {
      await sleep(500);
      now = await state();
    }
    return now;
  };
  const measured = (now) => now.fps !== null && (now.reason === "measured" || now.applied === "still");

  console.log("No load");
  await load("dose=external");
  let now = await state();
  check("nothing is judged while the dose gets going", now.applied === "simple" && now.reason === "not-measured" && now.fps === null && now.moving === 7, now);
  now = await settle(40, measured);
  const capable = now.reason === "measured";
  console.log(`  ....  ${now.fps} frames a second here, level ${now.applied}`);
  if (!capable) console.log("  skip  this machine cannot draw 27 frames a second: the checks that need a capable one are skipped");

  if (capable) {
    console.log("Slow frames only while the page loads");
    await load("dose=external&busy_load=120");
    now = await settle(40, measured);
    check("the animation keeps its level", now.applied === "simple" && now.reason === "measured" && now.moving === 7, now);

    for (const rate of [4, 6]) {
      console.log(`CPU slowed down ${rate} times`);
      await load("dose=external", rate);
      now = await settle(45, measured);
      console.log(`  ....  ${now.fps} frames a second, level ${now.applied}`);
      check("the bubbles are not stilled", now.applied !== "still" && now.moving >= 4, now);
    }
  }

  console.log("A device that is really slow (70 ms of work in every frame)");
  await load("dose=external&busy=70");
  await sleep(4000);
  now = await state();
  check("at its level for the first seconds", now.applied === "simple" && now.moving === 7, now);
  now = await settle(25, (s) => s.applied === "simple-reduced");
  check("first step: fewer and slower bubbles", now.applied === "simple-reduced" && now.reason === "slow-frames" && now.moving === 4 && now.fps < 27, now);
  now = await settle(25, (s) => s.applied === "still");
  check("second step: still bubbles", now.applied === "still" && now.moving === 0, now);
  const between = await tab.evaluate(NEW_DOSE);
  now = await state();
  check("the next dose starts at its level again", now.applied === "simple" && now.moving === 7 && now.fps === null, [between, now]);

  console.log("Full level on a device that is really slow");
  await load("dose=both&anim=full&busy=70");
  now = await settle(25, (s) => s.applied === "simple");
  check("first step: simple", now.requested === "full" && now.applied === "simple" && now.reason === "slow-frames", now);
  now = await settle(25, (s) => s.applied === "simple-reduced");
  check("second step: fewer and slower bubbles", now.applied === "simple-reduced", now);
  now = await settle(25, (s) => s.applied === "still");
  check("third step: still bubbles", now.applied === "still", now);

  console.log("Level forced");
  await load("dose=external&busy=70&force=1");
  await sleep(14000);
  now = await state();
  check("no detection: the level is kept and nothing is measured", now.applied === "simple" && now.reason === "forced" && now.fps === null && now.moving === 7, now);
  await load("dose=both&anim=full&busy=70&force=1");
  await sleep(14000);
  now = await state();
  check("full is kept too", now.applied === "full" && now.reason === "forced" && now.fps === null, now);

  await tab.close();
} finally {
  await chrome.stop();
}
if (failed) {
  console.error(`\n${failed} check(s) failed`);
  process.exit(1);
}
console.log("\nAll checks passed");
