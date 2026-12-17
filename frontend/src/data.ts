/** Data access: the PoolWise config, history and long-term statistics. */

import type {
  DoseRecord,
  EntryInfo,
  HassEntity,
  HomeAssistant,
  Point,
  PoolWiseConfig,
  Span,
} from "./types";

const UNUSABLE = new Set(["unknown", "unavailable", "", "none"]);

export function fetchEntries(hass: HomeAssistant): Promise<EntryInfo[]> {
  return hass.callWS<EntryInfo[]>({ type: "poolwise/entries" });
}

export function fetchConfig(
  hass: HomeAssistant,
  entryId?: string,
): Promise<PoolWiseConfig> {
  const message: Record<string, unknown> = { type: "poolwise/config" };
  if (entryId) message.entry_id = entryId;
  return hass.callWS<PoolWiseConfig>(message);
}

/** Doses of the log of the integration; rejects on an older integration. */
export function fetchDoses(
  hass: HomeAssistant,
  entryId: string | undefined,
  start: Date,
  end: Date,
): Promise<DoseRecord[]> {
  const message: Record<string, unknown> = {
    type: "poolwise/doses",
    start: start.toISOString(),
    end: end.toISOString(),
  };
  if (entryId) message.entry_id = entryId;
  // Doses marked as not dosed (poolwise.discard_doses) are not drawn.
  return hass
    .callWS<DoseRecord[]>(message)
    .then((doses) =>
      Array.isArray(doses)
        ? doses.filter((dose) => !(dose as { discarded?: boolean }).discarded)
        : [],
    );
}

/** State object of an entity, undefined when it does not exist or is not usable. */
export function usable(
  hass: HomeAssistant | undefined,
  entityId: string | null | undefined,
): HassEntity | undefined {
  if (!hass || !entityId) return undefined;
  const state = hass.states[entityId];
  if (!state || UNUSABLE.has(state.state)) return undefined;
  return state;
}

export function numeric(
  hass: HomeAssistant | undefined,
  entityId: string | null | undefined,
): number | null {
  const state = usable(hass, entityId);
  if (!state) return null;
  const value = Number(state.state);
  return Number.isFinite(value) ? value : null;
}

export function isOn(
  hass: HomeAssistant | undefined,
  entityId: string | null | undefined,
): boolean | null {
  const state = usable(hass, entityId);
  if (!state) return null;
  if (state.state === "on") return true;
  if (state.state === "off") return false;
  return null;
}

interface HistoryState {
  s: string;
  lu: number;
  lc?: number;
}

/** Raw history of some entities between two instants. */
export async function fetchHistory(
  hass: HomeAssistant,
  entityIds: string[],
  start: Date,
  end: Date,
): Promise<Record<string, HistoryState[]>> {
  const ids = entityIds.filter(Boolean);
  if (!ids.length) return {};
  const result = await hass.callWS<Record<string, HistoryState[]>>({
    type: "history/history_during_period",
    start_time: start.toISOString(),
    end_time: end.toISOString(),
    entity_ids: ids,
    minimal_response: true,
    no_attributes: true,
    significant_changes_only: false,
  });
  return result || {};
}

/** Numeric points of a history, without unknown states. */
export function toPoints(states: HistoryState[] | undefined): Point[] {
  const points: Point[] = [];
  for (const item of states || []) {
    if (UNUSABLE.has(item.s)) continue;
    const value = Number(item.s);
    if (Number.isFinite(value)) points.push({ t: item.lu * 1000, v: value });
  }
  return points;
}

/** Spans in which an on/off (or thresholded) history was on. */
export function toSpans(
  states: HistoryState[] | undefined,
  end: number,
  isOnState: (state: string) => boolean = (state) => state === "on",
): Span[] {
  const spans: Span[] = [];
  let since: number | null = null;
  for (const item of states || []) {
    const time = item.lu * 1000;
    const on = isOnState(item.s);
    if (on && since === null) since = time;
    if (!on && since !== null) {
      spans.push({ start: since, end: time });
      since = null;
    }
  }
  if (since !== null) spans.push({ start: since, end });
  return spans;
}

/** Increments of a counter that resets (volume dosed today): one per dose. */
export function toIncrements(points: Point[], minimum = 1): Point[] {
  const marks: Point[] = [];
  for (let i = 1; i < points.length; i++) {
    const delta = points[i].v - points[i - 1].v;
    if (delta >= minimum) {
      const last = marks[marks.length - 1];
      // Readings a few minutes apart belong to the same dose.
      if (last && points[i].t - last.t < 10 * 60 * 1000) last.v += delta;
      else marks.push({ t: points[i].t, v: delta });
    }
  }
  return marks;
}

/** Average the points into at most `buckets` points. */
export function downsample(points: Point[], span: Span, buckets = 240): Point[] {
  if (points.length <= buckets) return points;
  const width = (span.end - span.start) / buckets;
  const result: Point[] = [];
  let index = 0;
  for (let b = 0; b < buckets; b++) {
    const limit = span.start + (b + 1) * width;
    let sum = 0;
    let count = 0;
    let lo = Infinity;
    let hi = -Infinity;
    while (index < points.length && points[index].t < limit) {
      const value = points[index].v;
      sum += value;
      count++;
      if (value < lo) lo = value;
      if (value > hi) hi = value;
      index++;
    }
    if (count) {
      result.push({ t: limit - width / 2, v: sum / count, lo, hi });
    }
  }
  return result;
}

export type StatisticPeriod = "5minute" | "hour" | "day" | "week" | "month";

interface StatisticValue {
  start: number;
  end: number;
  mean?: number | null;
  min?: number | null;
  max?: number | null;
  change?: number | null;
}

/** Long-term statistics of some entities. */
export async function fetchStatistics(
  hass: HomeAssistant,
  entityIds: string[],
  start: Date,
  end: Date,
  period: StatisticPeriod,
  types: Array<"mean" | "min" | "max" | "change">,
): Promise<Record<string, StatisticValue[]>> {
  const ids = entityIds.filter(Boolean);
  if (!ids.length) return {};
  const result = await hass.callWS<Record<string, StatisticValue[]>>({
    type: "recorder/statistics_during_period",
    start_time: start.toISOString(),
    end_time: end.toISOString(),
    statistic_ids: ids,
    period,
    types,
  });
  return result || {};
}

export function meanPoints(values: StatisticValue[] | undefined): Point[] {
  const points: Point[] = [];
  for (const item of values || []) {
    if (item.mean === null || item.mean === undefined) continue;
    points.push({
      t: (item.start + item.end) / 2,
      v: item.mean,
      lo: item.min ?? undefined,
      hi: item.max ?? undefined,
    });
  }
  return points;
}

export function changePoints(values: StatisticValue[] | undefined): Point[] {
  const points: Point[] = [];
  for (const item of values || []) {
    if (item.change === null || item.change === undefined) continue;
    points.push({ t: item.start, v: Math.max(item.change, 0) });
  }
  return points;
}

/** Value of a series at a time: the last point at or before it. */
export function valueAt(points: Point[], time: number): Point | null {
  let found: Point | null = null;
  for (const point of points) {
    if (point.t > time) break;
    found = point;
  }
  return found;
}

/** Nearest point of a series to a time. */
export function nearest(points: Point[], time: number): Point | null {
  let best: Point | null = null;
  let distance = Infinity;
  for (const point of points) {
    const d = Math.abs(point.t - time);
    if (d < distance) {
      distance = d;
      best = point;
    }
  }
  return best;
}

/** Parse "HH:MM:SS" into hours. */
export function hoursOf(time: string | undefined, fallback: number): number {
  if (!time) return fallback;
  const [h, m, s] = time.split(":").map(Number);
  if (!Number.isFinite(h)) return fallback;
  return h + (m || 0) / 60 + (s || 0) / 3600;
}

/** Start of the filtration day that contains `now`, in ms. */
export function dayStart(now: number, dayStartHours: number): number {
  const date = new Date(now - dayStartHours * 3600000);
  date.setHours(0, 0, 0, 0);
  return date.getTime() + dayStartHours * 3600000;
}
