/** poolwise-chart-card: the history of the pool, drawn in plain SVG. */

import { css, html, nothing, svg, type TemplateResult } from "lit";

import { PoolWiseBase } from "./base";
import {
  changePoints,
  downsample,
  fetchDoses,
  fetchHistory,
  fetchStatistics,
  meanPoints,
  nearest,
  toIncrements,
  valueAt,
  toPoints,
  toSpans,
  type StatisticPeriod,
} from "./data";
import { num, t, type TextKey } from "./i18n";
import { gapFallback, sized, themeStyles } from "./styles";
import type {
  ChartCardConfig,
  ChartRange,
  DoseRecord,
  HomeAssistant,
  Point,
  ProbeSettings,
  Product,
  Span,
} from "./types";

const HOUR = 3600000;
const DAY = 24 * HOUR;
const REFRESH_EVERY = 5 * 60 * 1000;
const RANGES: ChartRange[] = ["24h", "7d", "30d", "1y"];

interface RangeSpec {
  length: number;
  /** Statistics period of the lines; null: raw history. */
  lines: StatisticPeriod | null;
  /** Whether pump stripes and dose counters come from the raw history. */
  history: boolean;
  doses: StatisticPeriod;
  bars: StatisticPeriod;
  barMs: number;
  filtration: StatisticPeriod;
  filtrationLength: number;
}

const SPECS: Record<ChartRange, RangeSpec> = {
  "24h": {
    length: DAY,
    lines: null,
    history: true,
    doses: "hour",
    bars: "hour",
    barMs: HOUR,
    filtration: "day",
    filtrationLength: 7 * DAY,
  },
  "7d": {
    length: 7 * DAY,
    lines: "5minute",
    history: true,
    doses: "hour",
    bars: "day",
    barMs: DAY,
    filtration: "day",
    filtrationLength: 7 * DAY,
  },
  "30d": {
    length: 30 * DAY,
    lines: "hour",
    history: false,
    doses: "hour",
    bars: "day",
    barMs: DAY,
    filtration: "day",
    filtrationLength: 30 * DAY,
  },
  "1y": {
    length: 365 * DAY,
    lines: "day",
    history: false,
    doses: "day",
    bars: "week",
    barMs: 7 * DAY,
    filtration: "week",
    filtrationLength: 365 * DAY,
  },
};

/**
 * A dose on a chart. From the dose log of the integration it sits on the
 * curve and knows where it came from; from the daily counters of an older
 * integration it sits on the time axis.
 */
interface DoseMark extends Point {
  logged: boolean;
  origin?: string | null;
  response?: number | null;
  target?: number | null;
}

interface ChartData {
  range: ChartRange;
  span: Span;
  ph: Point[];
  orp: Point[];
  water: Point[];
  air: Point[];
  pump: Span[];
  acidDoses: DoseMark[];
  chlorineDoses: DoseMark[];
  acidUse: Point[];
  chlorineUse: Point[];
  filtration: Point[];
  /** Learned response to the doses, as its sensors report it. */
  acidRatio: Point[];
  chlorineRatio: Point[];
  filtrationSpan: Span;
  barSpan: Span;
}

interface Series {
  points: Point[];
  colour: string;
  label: string;
  decimals: number;
  unit: string;
}

interface Geometry {
  width: number;
  height: number;
  left: number;
  right: number;
  top: number;
  bottom: number;
}

/** Round tick values that cover a range. */
function niceTicks(lo: number, hi: number, count = 4): number[] {
  const span = hi - lo || 1;
  const raw = span / count;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const step =
    [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= raw) ?? raw;
  const ticks: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-6; v += step) {
    ticks.push(Number(v.toFixed(6)));
  }
  return ticks;
}

/** Doses of one product from the log, inside a span and in time order. */
function logMarks(log: DoseRecord[], product: Product, span: Span): DoseMark[] {
  const marks: DoseMark[] = [];
  for (const dose of log) {
    const time = Date.parse(dose?.started_at);
    const volume = Number(dose?.volume_ml);
    if (dose?.product !== product || !Number.isFinite(time) || !Number.isFinite(volume)) continue;
    if (time < span.start || time > span.end || volume <= 0) continue;
    marks.push({
      t: time,
      v: volume,
      logged: true,
      origin: dose.origin,
      response: dose.response,
      target: dose.target_ml,
    });
  }
  return marks.sort((a, b) => a.t - b.t);
}

function decimalsFor(ticks: number[]): number {
  const step = ticks.length > 1 ? Math.abs(ticks[1] - ticks[0]) : 1;
  return step >= 1 ? 0 : step >= 0.1 ? 1 : 2;
}

export class PoolWiseChartCard extends PoolWiseBase<ChartCardConfig> {
  static properties = {
    ...PoolWiseBase.properties,
    _range: { state: true },
    _data: { state: true },
    _hover: { state: true },
    _width: { state: true },
    _busy: { state: true },
  };

  private _range: ChartRange = "24h";
  private _data?: ChartData;
  private _hover: number | null = null;
  private _width = 0;
  private _busy = false;
  private _loadedAt = 0;
  private _request = 0;
  private _timer?: number;
  private _resize?: ResizeObserver;

  protected breakpoints = { wide: 560, narrow: 559 };

  static getConfigElement(): HTMLElement {
    return document.createElement("poolwise-chart-card-editor");
  }

  static getStubConfig(): Partial<ChartCardConfig> {
    return { theme: "glass", range: "24h" };
  }

  setConfig(config: ChartCardConfig): void {
    if (!config) throw new Error("Invalid configuration");
    const previous = this._config?.range;
    // The response curves are only asked for when they are shown.
    if (this._config && (this._config.show_ratio !== false) !== (config.show_ratio !== false)) {
      this._loadedAt = 0;
    }
    this._config = { ...config };
    if (config.range && config.range !== previous && RANGES.includes(config.range)) {
      this._range = config.range;
      this._loadedAt = 0;
    }
  }

  getCardSize(): number {
    return 12;
  }

  getGridOptions(): Record<string, number | string> {
    return { columns: 12, min_columns: 6, rows: "auto", min_rows: 4 };
  }

  connectedCallback(): void {
    super.connectedCallback();
    this._timer = window.setInterval(() => this._load(), 60000);
    this._resize = new ResizeObserver((entries) => {
      const width = Math.floor(entries[0].contentRect.width);
      if (width && Math.abs(width - this._width) > 4) this._width = width;
    });
    this._resize.observe(this);
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    window.clearInterval(this._timer);
    this._resize?.disconnect();
  }

  protected poolReady(): void {
    this._loadedAt = 0;
    this._load();
  }

  /** The charts only change with their data, not with every state. */
  protected extraEntities(): string[] {
    return [];
  }

  protected shouldUpdate(changed: Map<PropertyKey, unknown>): boolean {
    this.syncDark();
    if (changed.size === 1 && changed.has("hass") && this._pool) {
      return this.languageChanged(changed.get("hass") as HomeAssistant | undefined);
    }
    return true;
  }

  private _show(section: keyof ChartCardConfig): boolean {
    return this._config?.[section] !== false;
  }

  private _setRange(range: ChartRange): void {
    if (range === this._range) return;
    this._range = range;
    this._hover = null;
    this._loadedAt = 0;
    this._load();
  }

  private async _load(): Promise<void> {
    const hass = this.hass;
    const pool = this._pool;
    if (!hass || !pool) return;
    const now = Date.now();
    if (now - this._loadedAt < REFRESH_EVERY) return;
    this._loadedAt = now;
    const request = ++this._request;
    const range = this._range;
    const spec = SPECS[range];
    const span: Span = { start: now - spec.length, end: now };
    const start = new Date(span.start);
    const end = new Date(now);
    const e = pool.entities;
    const air = pool.sources.air_temperature || "";
    const lineIds = [
      e.ph,
      e.orp,
      e.water_temperature,
      air,
      ...(this._show("show_ratio") ? [e.acid_response, e.chlorine_response] : []),
    ].filter(Boolean);
    this._busy = true;
    try {
      const historyIds = spec.history
        ? [e.pump_running, e.acid_dosed_today, e.chlorine_dosed_today, ...(spec.lines ? [] : lineIds)]
        : [];
      // Bars cover whole buckets: their spans end with the bucket under way.
      const tomorrow = new Date(now);
      tomorrow.setHours(24, 0, 0, 0);
      const barEnd =
        spec.bars === "hour" ? Math.ceil(now / HOUR) * HOUR : tomorrow.getTime();
      const barSpan: Span = { start: barEnd - spec.length, end: barEnd };
      const filtrationSpan: Span = {
        start: tomorrow.getTime() - spec.filtrationLength,
        end: tomorrow.getTime(),
      };
      const [history, lines, doses, bars, filtration, log] = await Promise.all([
        historyIds.length ? fetchHistory(hass, historyIds, start, end) : Promise.resolve({}),
        spec.lines
          ? fetchStatistics(hass, lineIds, start, end, spec.lines, ["mean", "min", "max"])
          : Promise.resolve({}),
        spec.history
          ? Promise.resolve({})
          : fetchStatistics(hass, [e.acid_consumed, e.chlorine_consumed], start, end, spec.doses, ["change"]),
        fetchStatistics(
          hass,
          [e.acid_consumed, e.chlorine_consumed],
          new Date(barSpan.start),
          end,
          spec.bars,
          ["change"],
        ),
        fetchStatistics(
          hass,
          [e.filtered_hours_today],
          new Date(filtrationSpan.start),
          end,
          spec.filtration,
          ["change", "max"],
        ),
        // The dose log; an older integration does not have it.
        fetchDoses(hass, pool.entry_id, start, end).catch(() => null),
      ]);
      if (request !== this._request) return;
      const h = history as Record<string, any[]>;
      const line = (id: string | undefined): Point[] => {
        if (!id) return [];
        return spec.lines
          ? meanPoints((lines as Record<string, any[]>)[id])
          : downsample(toPoints(h[id]), span, 288);
      };
      const doseMarks = (product: Product, counter: string, consumed: string): DoseMark[] => {
        if (log) return logMarks(log, product, span);
        const points = spec.history
          ? toIncrements(toPoints(h[counter]))
          : changePoints((doses as Record<string, any[]>)[consumed]).filter((p) => p.v >= 1);
        return points.map((point) => ({ ...point, logged: false }));
      };
      const perDay = spec.filtration === "week" ? 7 : 1;
      this._data = {
        range,
        span,
        ph: line(e.ph),
        orp: line(e.orp),
        water: line(e.water_temperature),
        air: line(air),
        pump: spec.history ? toSpans(h[e.pump_running], now) : [],
        acidDoses: doseMarks("acid", e.acid_dosed_today, e.acid_consumed),
        chlorineDoses: doseMarks("chlorine", e.chlorine_dosed_today, e.chlorine_consumed),
        acidUse: changePoints((bars as Record<string, any[]>)[e.acid_consumed]),
        chlorineUse: changePoints((bars as Record<string, any[]>)[e.chlorine_consumed]),
        filtration: ((filtration as Record<string, any[]>)[e.filtered_hours_today] || [])
          .map((item) => {
            // A counter that resets every day: its maximum is the day's total.
            const day = perDay === 1 ? (item.max ?? item.change) : (item.change ?? item.max * 7);
            return { t: item.start as number, v: Math.max(Number(day) || 0, 0) / perDay };
          }),
        acidRatio: this._show("show_ratio") ? line(e.acid_response) : [],
        chlorineRatio: this._show("show_ratio") ? line(e.chlorine_response) : [],
        filtrationSpan,
        barSpan,
      };
    } catch {
      if (request === this._request) this._loadedAt = now - REFRESH_EVERY + 30000;
    } finally {
      if (request === this._request) this._busy = false;
    }
  }

  // --- rendering -----------------------------------------------------------
  protected renderCard(): TemplateResult {
    if (!this._config || !this.hass) return html``;
    const lang = this._lang;
    if (!this._pool) {
      return html`<ha-card>
        <div class="message">
          ${this._failed
            ? html`<b>${t(lang, "error")}</b>${t(lang, "error_hint")}`
            : t(lang, "loading")}
        </div>
      </ha-card>`;
    }
    const data = this._data && this._data.range === this._range ? this._data : undefined;
    const settings = this._pool.settings;
    return html`<ha-card>
      <div class="header">
        <div class="title">${this._config.title || t(lang, "charts_title")}</div>
        <div class="ranges ${this._busy ? "busy" : ""}" role="tablist">
          ${RANGES.map(
            (range) =>
              html`<button
                role="tab"
                class=${range === this._range ? "selected" : ""}
                aria-selected=${range === this._range}
                @click=${() => this._setRange(range)}
              >
                ${t(lang, `range_${range}` as TextKey)}
              </button>`,
          )}
        </div>
      </div>
      ${!data || !this._width
        ? html`<div class="message">${t(lang, "loading")}</div>`
        : html`
            ${this._show("show_ph")
              ? this._linePanel(
                  data,
                  t(lang, "ph"),
                  [{ points: data.ph, colour: "var(--pw-acid-text)", label: t(lang, "ph"), decimals: 2, unit: "" }],
                  settings.ph,
                  data.acidDoses,
                  "acid",
                )
              : nothing}
            ${this._show("show_orp")
              ? this._linePanel(
                  data,
                  t(lang, "orp"),
                  [{ points: data.orp, colour: "var(--pw-chlorine-text)", label: t(lang, "orp"), decimals: 0, unit: " mV" }],
                  settings.orp,
                  data.chlorineDoses,
                  "chlorine",
                )
              : nothing}
            ${this._show("show_temperature")
              ? this._linePanel(data, t(lang, "temperature"), [
                  { points: data.water, colour: "var(--pw-accent)", label: t(lang, "water"), decimals: 1, unit: " °C" },
                  { points: data.air, colour: "var(--pw-air)", label: t(lang, "air"), decimals: 1, unit: " °C" },
                ])
              : nothing}
            ${this._show("show_ratio") ? this._ratioPanel(data) : nothing}
            <div class="bars-row">
              ${this._show("show_consumption") ? this._consumptionPanel(data) : nothing}
              ${this._show("show_filtration") ? this._filtrationPanel(data) : nothing}
            </div>
          `}
    </ha-card>`;
  }

  private _timeTicks(span: Span, range: ChartRange, width: number): Array<{ t: number; label: string }> {
    const language = this._lang;
    const ticks: Array<{ t: number; label: string }> = [];
    const date = new Date(span.start);
    const room = Math.max(Math.floor(width / 64), 2);
    if (range === "24h") {
      const every = room >= 8 ? 3 : room >= 4 ? 6 : 12;
      date.setMinutes(0, 0, 0);
      date.setHours(Math.ceil((date.getHours() + 0.01) / every) * every);
      for (let time = date.getTime(); time <= span.end; time += every * HOUR) {
        ticks.push({ t: time, label: `${String(new Date(time).getHours()).padStart(2, "0")}:00` });
      }
    } else if (range === "7d" || range === "30d") {
      const days = range === "7d" ? 7 : 30;
      const every = Math.max(Math.ceil(days / room), 1);
      date.setHours(0, 0, 0, 0);
      if (date.getTime() < span.start) date.setDate(date.getDate() + 1);
      for (let i = 0; date.getTime() < span.end; i++) {
        if (i % every === 0) {
          ticks.push({
            t: date.getTime(),
            label:
              range === "7d"
                ? date.toLocaleDateString(language, { weekday: "short", day: "numeric" })
                : date.toLocaleDateString(language, { day: "numeric", month: "short" }),
          });
        }
        date.setDate(date.getDate() + 1);
      }
    } else {
      const every = room >= 12 ? 1 : room >= 6 ? 2 : 3;
      date.setDate(1);
      date.setHours(0, 0, 0, 0);
      date.setMonth(date.getMonth() + 1);
      for (let i = 0; date.getTime() <= span.end; i++) {
        if (i % every === 0) {
          ticks.push({ t: date.getTime(), label: date.toLocaleDateString(language, { month: "short" }) });
        }
        date.setMonth(date.getMonth() + 1);
      }
    }
    return ticks;
  }

  private _formatTime(time: number, range: ChartRange): string {
    const language = this._lang;
    const date = new Date(time);
    if (range === "1y") {
      return date.toLocaleDateString(language, { day: "numeric", month: "short", year: "numeric" });
    }
    return date.toLocaleString(language, {
      weekday: range === "24h" ? undefined : "short",
      day: range === "24h" ? undefined : "numeric",
      month: range === "30d" ? "short" : undefined,
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  private _pointer(event: PointerEvent, geometry: Geometry, span: Span): void {
    const rect = (event.currentTarget as SVGElement).getBoundingClientRect();
    const x = event.clientX - rect.left;
    const inner = geometry.width - geometry.left - geometry.right;
    const ratio = Math.min(Math.max((x - geometry.left) / inner, 0), 1);
    this._hover = span.start + ratio * (span.end - span.start);
  }

  private _linePanel(
    data: ChartData,
    title: string,
    series: Series[],
    settings?: ProbeSettings,
    doses: DoseMark[] = [],
    product?: Product,
  ): TemplateResult {
    const lang = this._lang;
    const span = data.span;
    const geometry: Geometry = {
      width: Math.max(this._width - 34, 200),
      height: 150,
      left: 38,
      right: 8,
      top: 8,
      bottom: 20,
    };
    const { width, height, left, right, top, bottom } = geometry;
    const innerW = width - left - right;
    const innerH = height - top - bottom;
    const all = series.flatMap((s) => s.points);
    const empty = all.length < 2;
    let lo = empty ? 0 : Math.min(...all.map((p) => p.lo ?? p.v));
    let hi = empty ? 1 : Math.max(...all.map((p) => p.hi ?? p.v));
    if (settings) {
      const pad = (settings.band_high - settings.band_low) * 0.5;
      lo = Math.min(lo, settings.band_low - pad);
      hi = Math.max(hi, settings.band_high + pad);
    }
    const margin = (hi - lo) * 0.08 || 0.5;
    lo -= margin;
    hi += margin;
    const x = (time: number): number => left + ((time - span.start) / (span.end - span.start)) * innerW;
    const y = (v: number): number => top + innerH - ((v - lo) / (hi - lo)) * innerH;
    const yTicks = niceTicks(lo, hi, 4);
    const yDecimals = decimalsFor(yTicks);
    const xTicks = this._timeTicks(span, data.range, innerW);
    const maxDose = Math.max(...doses.map((d) => d.v), 1);
    // Many doses: smaller marks without guide lines; too many to tell apart
    // (a year of them): none, the consumption bars already show them.
    const dense = doses.length > 40;
    const marks = doses.length > 240 ? [] : doses;
    const path = (points: Point[]): string => {
      let d = "";
      let previous = 0;
      // A gap in the data (pump stopped, sensor away) breaks the line.
      const gap = Math.max((span.end - span.start) / 40, 2 * HOUR);
      for (const p of points) {
        d += `${d && p.t - previous < gap ? "L" : "M"}${x(p.t).toFixed(1)} ${y(p.v).toFixed(1)} `;
        previous = p.t;
      }
      return d;
    };
    const envelope = (points: Point[]): string => {
      const usable = points.filter((p) => p.lo !== undefined && p.hi !== undefined);
      if (usable.length < 2 || data.range === "24h") return "";
      const upper = usable.map((p, i) => `${i ? "L" : "M"}${x(p.t).toFixed(1)} ${y(p.hi!).toFixed(1)}`);
      const lower = usable
        .slice()
        .reverse()
        .map((p) => `L${x(p.t).toFixed(1)} ${y(p.lo!).toFixed(1)}`);
      return `${upper.join(" ")} ${lower.join(" ")} Z`;
    };
    const hover = this._hover;
    const hoverPoints =
      hover === null
        ? []
        : series
            .map((s) => ({ series: s, point: nearest(s.points, hover) }))
            .filter((item) => item.point !== null);
    const hoverDose = hover === null ? null : nearest(doses, hover);
    const doseNear =
      hoverDose && hover !== null && Math.abs(hoverDose.t - hover) < (span.end - span.start) / 60
        ? hoverDose
        : null;
    return html`<div class="panel chart">
      <div class="chart-head">
        <span class="label">${title}</span>
        <span class="chart-legend">
          ${series.length > 1
            ? series.map(
                (s) => html`<span><i class="key" style="background:${s.colour}"></i>${s.label}</span>`,
              )
            : nothing}
          ${settings ? html`<span><i class="key band-key"></i>${t(lang, "ideal_band")}</span>` : nothing}
          ${product && marks.length
            ? html`<span><i class="key dose-key ${product} ${marks[0].logged ? "drop" : ""}"></i>${t(lang, "dose")} ${t(lang, product).toLowerCase()}</span>`
            : nothing}
          ${data.pump.length
            ? html`<span><i class="key pump-key"></i>${t(lang, "pump_running_band")}</span>`
            : nothing}
        </span>
      </div>
      <div class="chart-body">
        <svg
          width=${width}
          height=${height}
          viewBox="0 0 ${width} ${height}"
          @pointermove=${(event: PointerEvent) => this._pointer(event, geometry, span)}
          @pointerdown=${(event: PointerEvent) => this._pointer(event, geometry, span)}
          @pointerleave=${() => (this._hover = null)}
        >
          ${data.pump.map(
            (run) =>
              svg`<rect class="pump-stripe" x=${x(Math.max(run.start, span.start))} y=${top} width=${Math.max(x(run.end) - x(Math.max(run.start, span.start)), 0.5)} height=${innerH} />`,
          )}
          ${settings
            ? svg`<rect class="ideal" x=${left} y=${y(settings.band_high)} width=${innerW} height=${Math.max(y(settings.band_low) - y(settings.band_high), 0)} rx="3" />
                <line class="target" x1=${left} x2=${left + innerW} y1=${y(settings.setpoint)} y2=${y(settings.setpoint)} />`
            : nothing}
          ${yTicks.map(
            (tick) =>
              svg`<line class="grid-line" x1=${left} x2=${left + innerW} y1=${y(tick)} y2=${y(tick)} />
                <text class="axis" x=${left - 6} y=${y(tick) + 3.5} text-anchor="end">${num(lang, tick, yDecimals)}</text>`,
          )}
          ${xTicks.map(
            (tick) =>
              svg`<line class="grid-line x" x1=${x(tick.t)} x2=${x(tick.t)} y1=${top} y2=${top + innerH} />
                <text class="axis" x=${x(tick.t)} y=${height - 5} text-anchor="middle">${tick.label}</text>`,
          )}
          ${marks.map((dose) => {
            if (dose.logged) return nothing;
            const size = (dense ? 3 : 4) + (dense ? 3 : 6) * Math.sqrt(dose.v / maxDose);
            const cx = x(dose.t);
            const base = top + innerH;
            return svg`<path class="dose-mark ${product ?? ""}" d="M${cx - size / 2} ${base} L${cx} ${base - size} L${cx + size / 2} ${base} Z" />
              ${dense ? nothing : svg`<line class="dose-line ${product ?? ""}" x1=${cx} x2=${cx} y1=${top} y2=${base - size} />`}`;
          })}
          ${series.map((s) => {
            const area = envelope(s.points);
            return svg`${area ? svg`<path class="envelope" d=${area} fill=${s.colour} />` : nothing}
              <path class="line" d=${path(s.points)} stroke=${s.colour} />`;
          })}
          ${marks.map((dose) => {
            // A dose of the log: a drop on the curve, at the moment it began.
            if (!dose.logged) return nothing;
            const on = valueAt(series[0]?.points ?? [], dose.t) ?? nearest(series[0]?.points ?? [], dose.t);
            if (!on) return nothing;
            const size = (dense ? 3 : 4) + (dense ? 2 : 4) * Math.sqrt(dose.v / maxDose);
            const cx = x(dose.t);
            const cy = Math.min(Math.max(y(on.v), top + size * 2), top + innerH);
            return svg`<path class="dose-drop ${product ?? ""} ${dose.origin === "external" || dose.origin === "manual_log" ? "outside" : ""}"
              d="M${cx.toFixed(1)} ${(cy - size * 2.2).toFixed(1)} C${(cx + size).toFixed(1)} ${(cy - size).toFixed(1)} ${(cx + size).toFixed(1)} ${(cy - size * 0.2).toFixed(1)} ${cx.toFixed(1)} ${(cy - size * 0.2).toFixed(1)} C${(cx - size).toFixed(1)} ${(cy - size * 0.2).toFixed(1)} ${(cx - size).toFixed(1)} ${(cy - size).toFixed(1)} ${cx.toFixed(1)} ${(cy - size * 2.2).toFixed(1)} Z" />`;
          })}
          ${empty
            ? svg`<text class="axis" x=${left + innerW / 2} y=${top + innerH / 2} text-anchor="middle">${t(lang, "no_data")}</text>`
            : nothing}
          ${hover !== null
            ? svg`<line class="cross" x1=${x(hover)} x2=${x(hover)} y1=${top} y2=${top + innerH} />
                ${hoverPoints.map(
                  (item) =>
                    svg`<circle class="cross-dot" cx=${x(item.point!.t)} cy=${y(item.point!.v)} r="4" stroke=${item.series.colour} />`,
                )}`
            : nothing}
        </svg>
        ${hover !== null && hoverPoints.length
          ? html`<div class="tip ${x(hover) > width / 2 ? "left" : ""}" style="left:${x(hover)}px">
              <b>${this._formatTime(hover, data.range)}</b>
              ${hoverPoints.map(
                (item) =>
                  html`<span><i class="key" style="background:${item.series.colour}"></i>${item.series.label}
                    ${num(lang, item.point!.v, item.series.decimals)}${item.series.unit}</span>`,
              )}
              ${doseNear && product ? this._doseTip(doseNear as DoseMark, product) : nothing}
            </div>`
          : nothing}
      </div>
    </div>`;
  }

  /** "Acid 690 mL per 0.1 pH · configured 700 · high confidence". */
  private _ratioLegend(product: Product): string {
    const lang = this._lang;
    const attributes = this.entity(`${product}_response`)?.attributes ?? {};
    const field = product === "acid" ? "ml_per_tenth" : "ml_per_10mv";
    const amount = (value: unknown): string | null =>
      typeof value === "number" && Number.isFinite(value) ? num(lang, value, value < 10 ? 1 : 0) : null;
    const learned = amount(attributes[field]);
    const configured = amount(attributes[`configured_${field}`]);
    const confidence = attributes.confidence;
    const parts = [
      learned !== null
        ? `${t(lang, product)} ${t(lang, product === "acid" ? "ratio_acid" : "ratio_chlorine", { amount: learned })}`
        : t(lang, product),
    ];
    if (configured !== null) parts.push(t(lang, "ratio_configured", { amount: configured }));
    if (confidence === "low" || confidence === "medium" || confidence === "high") {
      parts.push(t(lang, `confidence_${confidence}` as TextKey).toLowerCase());
    }
    return parts.join(" · ");
  }

  /**
   * How the learned response to the doses has moved: one curve per product,
   * each on its own axis (they do not share a unit), with what is learned
   * and what is configured in the legend. Nothing at all without data.
   */
  private _ratioPanel(data: ChartData): TemplateResult | typeof nothing {
    const lang = this._lang;
    const span = data.span;
    // The raw history only has the changes: the value holds until the next.
    const stepped = SPECS[data.range].lines === null;
    const sides = (
      [
        { product: "acid", points: data.acidRatio, colour: "var(--pw-acid-text)", unit: "pH/100 mL" },
        { product: "chlorine", points: data.chlorineRatio, colour: "var(--pw-chlorine-text)", unit: "mV/100 mL" },
      ] as Array<{ product: Product; points: Point[]; colour: string; unit: string }>
    )
      .filter((side) => side.points.length > 0)
      .map((side) => {
        let lo = Math.min(...side.points.map((p) => p.v));
        let hi = Math.max(...side.points.map((p) => p.v));
        const margin = (hi - lo) * 0.2 || Math.abs(hi) * 0.1 || 0.5;
        lo -= margin;
        hi += margin;
        const ticks = niceTicks(lo, hi, 3);
        const step = ticks.length > 1 ? Math.abs(ticks[1] - ticks[0]) : Math.abs(hi) || 1;
        const decimals = Math.min(Math.max(Math.ceil(-Math.log10(step) - 1e-9), 0), 5);
        const unit = this.entity(`${side.product}_response`)?.attributes.unit_of_measurement;
        return { ...side, lo, hi, ticks, decimals, unit: typeof unit === "string" && unit ? unit : side.unit };
      });
    if (!sides.length) return nothing;
    const geometry: Geometry = {
      width: Math.max(this._width - 34, 200),
      height: 130,
      left: 44,
      right: sides.length > 1 ? 40 : 8,
      top: 8,
      bottom: 20,
    };
    const { width, height, left, right, top, bottom } = geometry;
    const innerW = width - left - right;
    const innerH = height - top - bottom;
    const x = (time: number): number =>
      left + (Math.min(Math.max((time - span.start) / (span.end - span.start), 0), 1)) * innerW;
    const xTicks = this._timeTicks(span, data.range, innerW);
    const hover = this._hover;
    const drawn = sides.map((side, index) => {
      const y = (v: number): number => top + innerH - ((v - side.lo) / (side.hi - side.lo)) * innerH;
      let d = "";
      side.points.forEach((p, i) => {
        const px = x(p.t).toFixed(1);
        const py = y(p.v).toFixed(1);
        d += i ? (stepped ? `H${px} V${py} ` : `L${px} ${py} `) : `M${px} ${py} `;
      });
      const last = side.points[side.points.length - 1];
      const endX = stepped ? x(span.end) : x(last.t);
      if (stepped) d += `H${endX.toFixed(1)}`;
      const at =
        hover === null
          ? null
          : stepped
            ? (valueAt(side.points, hover) ?? side.points[0])
            : nearest(side.points, hover);
      return { ...side, y, d, endX, endY: y(last.v), at, right: index > 0 };
    });
    return html`<div class="panel chart ratio">
      <div class="chart-head">
        <span class="label">${t(lang, "ratio")}</span>
        <span class="chart-legend">
          ${drawn.map(
            (side) =>
              html`<span class="ratio-legend ${side.product}"
                ><i class="key" style="background:${side.colour}"></i>${this._ratioLegend(side.product)}</span
              >`,
          )}
        </span>
      </div>
      <div class="chart-body">
        <svg
          width=${width}
          height=${height}
          viewBox="0 0 ${width} ${height}"
          @pointermove=${(event: PointerEvent) => this._pointer(event, geometry, span)}
          @pointerdown=${(event: PointerEvent) => this._pointer(event, geometry, span)}
          @pointerleave=${() => (this._hover = null)}
        >
          ${drawn.map((side) =>
            side.ticks.map(
              (tick) =>
                svg`${side.right
                  ? nothing
                  : svg`<line class="grid-line" x1=${left} x2=${left + innerW} y1=${side.y(tick)} y2=${side.y(tick)} />`}
                  <text class="axis" style="fill:${side.colour}" x=${side.right ? left + innerW + 6 : left - 6} y=${side.y(tick) + 3.5} text-anchor=${side.right ? "start" : "end"}>${num(lang, tick, side.decimals)}</text>`,
            ),
          )}
          ${xTicks.map(
            (tick) =>
              svg`<line class="grid-line x" x1=${x(tick.t)} x2=${x(tick.t)} y1=${top} y2=${top + innerH} />
                <text class="axis" x=${x(tick.t)} y=${height - 5} text-anchor="middle">${tick.label}</text>`,
          )}
          ${drawn.map(
            (side) =>
              svg`<path class="line ratio-line ${side.product}" d=${side.d} stroke=${side.colour} />
                <circle class="ratio-end" cx=${side.endX} cy=${side.endY} r="3" fill=${side.colour} />`,
          )}
          ${hover !== null
            ? svg`<line class="cross" x1=${x(hover)} x2=${x(hover)} y1=${top} y2=${top + innerH} />
                ${drawn.map((side) =>
                  side.at
                    ? svg`<circle class="cross-dot" cx=${stepped ? x(hover) : x(side.at.t)} cy=${side.y(side.at.v)} r="4" stroke=${side.colour} />`
                    : nothing,
                )}`
            : nothing}
        </svg>
        ${hover !== null
          ? html`<div class="tip ${x(hover) > width / 2 ? "left" : ""}" style="left:${x(hover)}px">
              <b>${this._formatTime(hover, data.range)}</b>
              ${drawn.map((side) =>
                side.at
                  ? html`<span><i class="key" style="background:${side.colour}"></i>${t(lang, side.product)}
                      ${num(lang, side.at.v, side.decimals)} ${side.unit}</span>`
                  : nothing,
              )}
            </div>`
          : nothing}
      </div>
    </div>`;
  }

  /** "Acid dose 300 mL · PoolWise automatic · −0.06 pH". */
  private _doseTip(dose: DoseMark, product: Product): TemplateResult {
    const lang = this._lang;
    const parts = [`${t(lang, "dose")} ${num(lang, dose.v, 0)} mL`];
    if (dose.origin) {
      const key = `origin_${dose.origin}` as TextKey;
      const text = t(lang, key);
      parts.push(text === key ? dose.origin : text);
    }
    if (typeof dose.response === "number" && Number.isFinite(dose.response)) {
      const sign = dose.response > 0 ? "+" : dose.response < 0 ? "−" : "±";
      parts.push(
        product === "acid"
          ? `${sign}${num(lang, Math.abs(dose.response), 2)} pH`
          : `${sign}${num(lang, Math.abs(dose.response), 0)} mV`,
      );
    }
    return html`<span><i class="key dose-key ${product} ${dose.logged ? "drop" : ""}"></i>${parts.join(" · ")}</span>`;
  }

  private _barsPanel(
    title: string,
    span: Span,
    barMs: number,
    range: ChartRange,
    groups: Array<{ points: Point[]; colour: string; label: string }>,
    unit: string,
    decimals: number,
    half: boolean,
    average = false,
  ): TemplateResult {
    const lang = this._lang;
    const full = Math.max(this._width - 34, 200);
    const wide = this._width >= 560;
    const width = half && wide ? Math.floor((full - 12) / 2) - 26 : full;
    const height = 130;
    const left = 38;
    const right = 8;
    const top = 8;
    const bottom = 20;
    const innerW = width - left - right;
    const innerH = height - top - bottom;
    const all = groups.flatMap((g) => g.points);
    const hi = Math.max(...all.map((p) => p.v), 0) * 1.12 || 1;
    const x = (time: number): number => left + ((time - span.start) / (span.end - span.start)) * innerW;
    const y = (v: number): number => top + innerH - (v / hi) * innerH;
    const yTicks = niceTicks(0, hi, 3);
    const yDecimals = decimalsFor(yTicks);
    const slot = Math.max((barMs / (span.end - span.start)) * innerW, 2);
    const barW = Math.max((slot * 0.72) / groups.length, 1);
    const xTicks = this._timeTicks(span, range, innerW);
    const total = (points: Point[]): number => {
      const sum = points.reduce((acc, p) => acc + p.v, 0);
      return average ? (points.length ? sum / points.length : 0) : sum;
    };
    return html`<div class="panel chart">
      <div class="chart-head">
        <span class="label">${title}</span>
        <span class="chart-legend">
          ${groups.map(
            (g) =>
              html`<span><i class="key" style="background:${g.colour}"></i>${g.label}
                <b>${this._amount(total(g.points), decimals, unit)}</b></span>`,
          )}
        </span>
      </div>
      <div class="chart-body">
        <svg width=${width} height=${height} viewBox="0 0 ${width} ${height}">
          ${yTicks.map(
            (tick) =>
              svg`<line class="grid-line" x1=${left} x2=${left + innerW} y1=${y(tick)} y2=${y(tick)} />
                <text class="axis" x=${left - 6} y=${y(tick) + 3.5} text-anchor="end">${num(lang, tick, yDecimals)}</text>`,
          )}
          ${xTicks.map(
            (tick) =>
              svg`<text class="axis" x=${x(tick.t) + (barMs === DAY ? slot / 2 : 0)} y=${height - 5} text-anchor="middle">${tick.label}</text>`,
          )}
          ${groups.map((group, index) =>
            group.points
              .filter((p) => p.v > 0 && p.t + barMs > span.start)
              .map((p) => {
                const bx = x(p.t) + slot * 0.14 + index * barW;
                if (bx < left - 1 || bx > left + innerW - 1) return nothing;
                return svg`<rect class="bar" x=${bx} y=${y(p.v)} width=${Math.max(barW - 1, 1)} height=${Math.max(top + innerH - y(p.v), 1)} rx=${Math.min(barW / 3, 3)} fill=${group.colour}>
                  <title>${this._formatTime(p.t, range === "24h" ? "24h" : "1y")}: ${num(lang, p.v, decimals)}${unit}</title>
                </rect>`;
              }),
          )}
          ${all.every((p) => p.v <= 0)
            ? svg`<text class="axis" x=${left + innerW / 2} y=${top + innerH / 2} text-anchor="middle">${t(lang, "no_data")}</text>`
            : nothing}
        </svg>
      </div>
    </div>`;
  }

  /** Large volumes read better in litres. */
  private _amount(value: number, decimals: number, unit: string): string {
    if (unit === " mL" && value >= 10000) return `${num(this._lang, value / 1000, 1)} L`;
    return `${num(this._lang, value, decimals)}${unit}`;
  }

  private _consumptionPanel(data: ChartData): TemplateResult {
    const lang = this._lang;
    const spec = SPECS[data.range];
    return this._barsPanel(
      t(lang, "consumption"),
      data.barSpan,
      spec.barMs,
      data.range,
      [
        { points: data.acidUse, colour: "var(--pw-acid)", label: t(lang, "acid") },
        { points: data.chlorineUse, colour: "var(--pw-chlorine)", label: t(lang, "chlorine") },
      ],
      " mL",
      0,
      this._show("show_filtration"),
    );
  }

  private _filtrationPanel(data: ChartData): TemplateResult {
    const lang = this._lang;
    const spec = SPECS[data.range];
    return this._barsPanel(
      t(lang, "filtration_hours"),
      data.filtrationSpan,
      spec.filtration === "week" ? 7 * DAY : DAY,
      data.range === "24h" ? "7d" : data.range,
      [{ points: data.filtration, colour: "var(--pw-accent)", label: t(lang, "average") }],
      " h",
      1,
      this._show("show_consumption"),
      true,
    );
  }

  static styles = [
    themeStyles,
    css`
      .ranges {
        display: inline-flex;
        padding: 3px;
        border-radius: 999px;
        background: var(--pw-panel);
        border: 1px solid var(--pw-panel-border);
        flex: none;
      }
      .ranges.busy {
        opacity: 0.7;
      }
      .ranges button {
        border: 0;
        background: none;
        color: var(--pw-muted);
        font: inherit;
        font-size: 12px;
        font-weight: 650;
        padding: 5px 12px;
        border-radius: 999px;
        cursor: pointer;
        white-space: nowrap;
      }
      .ranges button.selected {
        color: #04121f;
        background: var(--pw-accent);
        box-shadow: 0 0 14px var(--pw-accent-50);
      }
      :host([theme="auto"]) .ranges button.selected {
        color: var(--text-primary-color, #fff);
        box-shadow: none;
      }
      .chart {
        margin-bottom: 12px;
        padding: 10px 12px 8px;
      }
      .bars-row {
        display: grid;
        grid-template-columns: 1fr;
        gap: 0 12px;
      }
      ${sized("(min-width: 560px)", "pw-wide", [
        [".bars-row", "grid-template-columns:repeat(auto-fit, minmax(0, 1fr))"],
      ])}
      .bars-row .chart:last-child,
      .bars-row .chart {
        margin-bottom: 0;
      }
      ${sized("(max-width: 559px)", "pw-narrow", [
        [".bars-row .chart:first-child:not(:last-child)", "margin-bottom:12px"],
      ])}
      .chart-head {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 4px 12px;
        flex-wrap: wrap;
        margin-bottom: 4px;
      }
      .chart-legend {
        display: inline-flex;
        flex-wrap: wrap;
        gap: 2px 12px;
        font-size: 11.5px;
        color: var(--pw-muted);
      }
      .chart-legend span,
      .tip span {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        white-space: nowrap;
      }
      .chart-legend b {
        color: var(--pw-text);
        font-weight: 650;
      }
      .key {
        width: 10px;
        height: 3px;
        border-radius: 2px;
        display: inline-block;
        flex: none;
      }
      .band-key {
        height: 8px;
        background: var(--pw-ok);
        opacity: 0.35;
      }
      .pump-key {
        height: 8px;
        background: var(--pw-accent);
        opacity: 0.22;
      }
      .dose-key {
        width: 0;
        height: 0;
        border-radius: 0;
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-bottom: 8px solid var(--pw-acid);
        background: none !important;
      }
      .dose-key.chlorine {
        border-bottom-color: var(--pw-chlorine);
      }
      /* A drop: the doses of the log, drawn on the curves. */
      .dose-key.drop {
        width: 8px;
        height: 8px;
        border: 0;
        border-radius: 50% 0 50% 50%;
        transform: rotate(-45deg);
        background: var(--pw-acid-text) !important;
      }
      .dose-key.drop.chlorine {
        background: var(--pw-chlorine-text) !important;
      }
      .chart-legend .dose-key.acid {
        border-bottom-color: var(--pw-acid-text);
      }
      .chart-legend .dose-key.chlorine {
        border-bottom-color: var(--pw-chlorine-text);
      }
      .chart-body {
        position: relative;
        touch-action: pan-y;
      }
      svg {
        display: block;
        max-width: 100%;
      }
      .axis {
        fill: var(--pw-muted);
        font-size: 10px;
        font-variant-numeric: tabular-nums;
      }
      .grid-line {
        stroke: var(--pw-faint);
        stroke-width: 1;
        opacity: 0.7;
      }
      .grid-line.x {
        stroke-dasharray: 2 4;
        opacity: 0.5;
      }
      .ideal {
        fill: var(--pw-ok);
        opacity: 0.13;
      }
      .target {
        stroke: var(--pw-ok);
        stroke-width: 1;
        stroke-dasharray: 5 4;
        opacity: 0.7;
      }
      .pump-stripe {
        fill: var(--pw-accent);
        opacity: 0.09;
      }
      .line {
        fill: none;
        stroke-width: 1.8;
        stroke-linejoin: round;
        stroke-linecap: round;
      }
      .envelope {
        opacity: 0.14;
      }
      .dose-mark {
        fill: var(--pw-acid);
      }
      .dose-mark.chlorine {
        fill: var(--pw-chlorine);
      }
      .dose-line {
        stroke: var(--pw-acid);
        stroke-width: 1;
        stroke-dasharray: 1 4;
        opacity: 0.55;
      }
      .dose-line.chlorine {
        stroke: var(--pw-chlorine);
      }
      .dose-drop {
        fill: var(--pw-acid);
        stroke: var(--pw-bg-solid, rgba(6, 18, 32, 0.9));
        stroke-width: 1;
      }
      .dose-drop.chlorine {
        fill: var(--pw-chlorine);
      }
      /* Doses PoolWise did not start: hollow. */
      .dose-drop.outside {
        fill: var(--pw-bg-solid, rgba(6, 18, 32, 0.9));
        stroke: var(--pw-acid-text);
        stroke-width: 1.400;
      }
      .dose-drop.chlorine.outside {
        stroke: var(--pw-chlorine-text);
      }
      :host([theme="auto"]) .dose-drop {
        --pw-bg-solid: var(--card-background-color, #fff);
      }
      .ratio-end {
        stroke: none;
      }
      .bar {
        opacity: 0.9;
      }
      .cross {
        stroke: var(--pw-text);
        stroke-width: 1;
        opacity: 0.5;
        pointer-events: none;
      }
      .cross-dot {
        fill: var(--pw-text);
        stroke-width: 2;
        pointer-events: none;
      }
      .tip {
        position: absolute;
        top: 4px;
        transform: translateX(10px);
        display: flex;
        flex-direction: column;
        gap: 2px;
        padding: 6px 9px;
        border-radius: 10px;
        font-size: 11.5px;
        pointer-events: none;
        white-space: nowrap;
        color: var(--pw-text);
        background: rgba(6, 18, 32, 0.88);
        border: 1px solid var(--pw-panel-border);
        z-index: 1;
      }
      :host([theme="auto"]) .tip {
        background: var(--card-background-color, #fff);
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.18);
      }
      .tip.left {
        transform: translateX(calc(-100% - 10px));
      }
      .tip b {
        font-weight: 650;
      }
      ${gapFallback([
        [".chart-legend > span", "right", 12],
        [".chart-legend span > *:first-child", "right", 5],
        [".tip span > *:first-child", "right", 5],
        [".tip > * + *", "top", 2],
      ])}
    `,
  ];
}
