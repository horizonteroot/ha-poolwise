// The value axis of the charts (src/ticks.ts) against the inputs that can
// break it: equal values, rounding noise, negatives, zero, huge ranges and
// values that are not numbers. Every call must end and give a sane axis.
//
// Usage: node scripts/ticks.mjs
import { readFileSync } from "node:fs";

import ts from "typescript";

const source = readFileSync(new URL("../src/ticks.ts", import.meta.url), "utf8");
const compiled = ts.transpileModule(source, {
  compilerOptions: { target: ts.ScriptTarget.ES2019, module: ts.ModuleKind.ESNext },
}).outputText;
const { niceTicks, paddedRange } = await import(
  `data:text/javascript;base64,${Buffer.from(compiled).toString("base64")}`
);

const failures = [];
function check(name, condition, detail) {
  if (condition) console.log(`  ok    ${name}`);
  else {
    console.log(`  FAIL  ${name}${detail === undefined ? "" : `: ${JSON.stringify(detail)}`}`);
    failures.push(name);
  }
}

/** Finite, rising, inside the range and no more than a dozen. */
const sane = (ticks, lo, hi) =>
  ticks.length <= 12 &&
  ticks.every((tick) => Number.isFinite(tick)) &&
  ticks.every((tick, index) => index === 0 || tick > ticks[index - 1]) &&
  ticks.every((tick) => tick >= lo - (hi - lo) * 1e-3 && tick <= hi + (hi - lo) * 1e-3);

/** An axis as a chart builds it: the padded range and its ticks. */
function axis(lo, hi, share, flat, count) {
  const began = Date.now();
  const range = paddedRange(lo, hi, share, flat);
  const ticks = niceTicks(range[0], range[1], count);
  return { range, ticks, ms: Date.now() - began };
}

console.log("niceTicks");
check("an ordinary range", niceTicks(6.9, 7.7, 4).join() === "7,7.2,7.4,7.6", niceTicks(6.9, 7.7, 4));
check("from zero", niceTicks(0, 1120, 3).join() === "0,500,1000", niceTicks(0, 1120, 3));
check("negative values", niceTicks(-12.5, -2.5, 4).join() === "-12.5,-10,-7.5,-5,-2.5", niceTicks(-12.5, -2.5, 4));
check("across zero", niceTicks(-1, 1, 4).join() === "-1,-0.5,0,0.5,1", niceTicks(-1, 1, 4));
check("equal ends: one step of 0.25 around them", sane(niceTicks(5, 5, 4), 4, 6) && niceTicks(5, 5, 4).includes(5), niceTicks(5, 5, 4));
check("both ends zero", niceTicks(0, 0, 4).join() === "0", niceTicks(0, 0, 4));
let ticks = niceTicks(385.8999999999999, 385.9, 3);
check("ends that differ by rounding noise: it ends, one tick at most", ticks.length <= 1, ticks);
ticks = niceTicks(385.89999999999986, 385.90000000000003, 3);
check("the range the 0.9.1 card built from that noise", ticks.length <= 12 && ticks.every(Number.isFinite), ticks);
ticks = niceTicks(1e15, 1e15 + 1, 4);
check("a step close to the precision of the values", ticks.length <= 12 && ticks.every(Number.isFinite), ticks);
ticks = niceTicks(-1e300, 1e300, 4);
check("a huge range", sane(ticks, -1e300, 1e300) && ticks.length >= 2, ticks);
check("a range that overflows", niceTicks(-Number.MAX_VALUE, Number.MAX_VALUE, 4).length === 0);
ticks = niceTicks(0, 1e-300, 4);
check("a tiny range", ticks.length <= 12 && ticks.every(Number.isFinite), ticks);
check("the smallest number there is", niceTicks(0, Number.MIN_VALUE, 4).length <= 12);
for (const [name, lo, hi] of [
  ["NaN below", NaN, 1],
  ["NaN above", 0, NaN],
  ["NaN at both ends", NaN, NaN],
  ["infinity above", 0, Infinity],
  ["infinity below", -Infinity, 0],
  ["infinity at both ends", -Infinity, Infinity],
  ["the ends the wrong way round", 2, 1],
]) {
  check(`${name}: no ticks`, niceTicks(lo, hi, 4).length === 0, niceTicks(lo, hi, 4));
}
check("a count that is not a number: no ticks", niceTicks(0, 1, NaN).length === 0 && niceTicks(0, 1, 0).length === 0);

console.log("paddedRange");
const same = (range, lo, hi) => Math.abs(range[0] - lo) < 1e-9 && Math.abs(range[1] - hi) < 1e-9;
check("a share of the span on each side", same(paddedRange(10, 20, 0.2, 0.5), 8, 22), paddedRange(10, 20, 0.2, 0.5));
check("equal values: the flat margin", same(paddedRange(7, 7, 0.08, 0.5), 6.5, 7.5), paddedRange(7, 7, 0.08, 0.5));
check("rounding noise: the flat margin too", same(paddedRange(385.8999999999999, 385.9, 0.2, 38.59), 347.31, 424.49), paddedRange(385.8999999999999, 385.9, 0.2, 38.59));
check("a real change, however small, is not flat", same(paddedRange(385.9, 385.91, 0.2, 38.59), 385.898, 385.912), paddedRange(385.9, 385.91, 0.2, 38.59));
check("zero", same(paddedRange(0, 0, 0.2, 0.5), -0.5, 0.5), paddedRange(0, 0, 0.2, 0.5));
check("negative and equal", same(paddedRange(-3, -3, 0.2, 0.3), -3.3, -2.7), paddedRange(-3, -3, 0.2, 0.3));
let range = paddedRange(1e20, 1e20, 0.08, 0.5);
check("a flat margin lost in a huge value still opens the range", range[1] > range[0] && range.every(Number.isFinite), range);
check("a flat margin that is not a number", same(paddedRange(2, 2, 0.1, NaN), 1.5, 2.5), paddedRange(2, 2, 0.1, NaN));
for (const [name, lo, hi] of [
  ["NaN below", NaN, 1],
  ["NaN above", 0, NaN],
  ["infinity above", 0, Infinity],
  ["infinity below", -Infinity, 0],
  ["no values at all", Infinity, -Infinity],
  ["the ends the wrong way round", 2, 1],
  ["a range that overflows", -Number.MAX_VALUE, Number.MAX_VALUE],
]) {
  range = paddedRange(lo, hi, 0.2, 0.5);
  check(`${name}: 0 to 1`, range[0] === 0 && range[1] === 1, range);
}

console.log("An axis, as the charts build it");
for (const [name, lo, hi, share, flat, count] of [
  ["the first day of the chlorine response", 385.8999999999999, 385.9, 0.2, 38.59, 3],
  ["water and air at one temperature", 21.399999999999995, 21.4, 0.08, 0.5, 4],
  ["equal values", 0.0145, 0.0145, 0.2, 0.00145, 3],
  ["negative", -40, -39.99999999999999, 0.08, 0.5, 4],
  ["zero", 0, 0, 0.2, 0.5, 3],
  ["huge", 1e300, 1e300, 0.2, 1e299, 3],
  ["NaN", NaN, NaN, 0.2, NaN, 3],
  ["infinity", -Infinity, Infinity, 0.08, 0.5, 4],
]) {
  const made = axis(lo, hi, share, flat, count);
  check(
    `${name}: two to a dozen ticks inside a finite range`,
    made.ms < 100 && made.ticks.length >= 2 && sane(made.ticks, made.range[0], made.range[1]),
    made,
  );
}

if (failures.length) {
  console.error(`\n${failures.length} check(s) failed`);
  process.exit(1);
}
console.log("\nAll checks passed");
