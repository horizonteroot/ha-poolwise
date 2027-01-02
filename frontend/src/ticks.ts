/** The value axis of the charts: its range and its round tick values. */

/** No axis ever needs more tick values than this. */
const MAX_TICKS = 12;

/**
 * A range is flat when its two ends only differ by rounding noise: the mean
 * of equal values is not always that value to the last bit.
 */
const FLAT = 1e-9;

/**
 * The range of an axis around the values it has to show: `share` of the
 * span on each side, or `flat` on each side when the values are all the
 * same (or the same but for rounding noise). Always a finite range wider
 * than nothing: 0 to 1 when an end is not a finite number.
 */
export function paddedRange(lo: number, hi: number, share: number, flat: number): [number, number] {
  if (!Number.isFinite(lo) || !Number.isFinite(hi) || lo > hi) return [0, 1];
  const scale = Math.max(Math.abs(lo), Math.abs(hi));
  const span = hi - lo;
  const margin =
    span <= FLAT * scale
      ? // Wide enough to change a value of this size.
        Math.max(Number.isFinite(flat) && flat > 0 ? flat : 0.5, scale * 1e-6)
      : span * share;
  const low = lo - margin;
  const high = hi + margin;
  if (!Number.isFinite(low) || !Number.isFinite(high) || !(high > low)) return [0, 1];
  return [low, high];
}

/**
 * Round tick values that cover a range, about `count` of them. It always
 * ends, whatever it is given: the number of values is worked out first and
 * capped, and each one comes from its index, not from a running sum that a
 * step too small for the size of the values would never move.
 */
export function niceTicks(lo: number, hi: number, count = 4): number[] {
  if (!Number.isFinite(lo) || !Number.isFinite(hi) || lo > hi || !(count > 0)) return [];
  const span = hi - lo;
  if (!Number.isFinite(span)) return [];
  const raw = (span || 1) / count;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= raw) ?? raw;
  if (!Number.isFinite(step) || step <= 0) return [];
  const first = Math.ceil(lo / step) * step;
  if (!Number.isFinite(first)) return [];
  // The step is lost in the precision of the values: one tick at most.
  if (first + step === first) return first <= hi ? [first] : [];
  const last = Math.min(Math.floor((hi + step * 1e-6 - first) / step), MAX_TICKS - 1);
  const decimals = Math.min(Math.max(Math.ceil(-Math.log10(step)) + 1, 6), 20);
  const ticks: number[] = [];
  for (let i = 0; i <= last; i++) {
    ticks.push(Number((first + i * step).toFixed(decimals)));
  }
  return ticks;
}
