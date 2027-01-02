/** poolwise-card: the state of the pool at a glance. */

import { css, html, nothing, svg, type PropertyValues, type TemplateResult } from "lit";

import { PoolWiseBase } from "./base";
import {
  dayStart,
  downsample,
  fetchHistory,
  hoursOf,
  isOn,
  numeric,
  toPoints,
  toSpans,
  usable,
  valueAt,
} from "./data";
import { AnimationMeter } from "./animation";
import { reducedMotion, sampleFrames } from "./device";
import { careLabel, num, t, type TextKey } from "./i18n";
import { gapFallback, sized, themeStyles, unblurred } from "./styles";
import type {
  DosingAnimation,
  HassEntity,
  Point,
  ProbeSettings,
  Product,
  Span,
  StatusCardConfig,
} from "./types";

const HOUR = 3600000;
const MINUTE = 60000;
/** A validated reading older than this says how old it is. */
const OLD_READING = 24 * HOUR;
const HISTORY_EVERY = 5 * 60 * 1000;
/** States of the chemistry sensors that mean a dose, for an integration without dose sensors. */
const DOSING_STATES = new Set(["dosing", "dose_requested"]);
/** States of a product in which a dose that ended may still be mixing. */
const MIXING_STATES = new Set(["mixing", "pump_off", "waiting_flow", "reading_settling"]);
/** How long the pill of the last dose stays after it ends. */
const LAST_DOSE_SHOWN = 30 * MINUTE;
/** A dashboard that is still loading drops frames: the water is not judged before this. */
const SETTLE_MS = 3000;
/** The buttons that start the guided cleaning each kind of task asks for. */
const TASK_STARTS: Record<string, TextKey[]> = {
  vacuum: ["cleaning_start", "cleaning_start_waste"],
  backwash: ["backwash_start"],
  clean_filter: ["backwash_start"],
  prepare_filter: ["backwash_start"],
};
/** What "done" means for the tasks where it says more than done. */
const TASK_DONE_LABELS: Record<string, TextKey> = {
  vacuum: "cleaning_floor_clean",
  confirm_mud: "mud_yes",
};
/** The three answers to "have you cleaned the filter or the basket?". */
const FILTER_ANSWER_LABELS: Record<string, TextKey> = {
  filter_washed: "filter_washed",
  basket_only: "filter_basket",
  no: "filter_no",
};
/** How long a notice about what was just done stays in sight. */
const NOTICE_SHOWN = 20000;
const PRODUCTS: Product[] = ["acid", "chlorine"];
/** Fixed pools of particles: never created or destroyed while dosing. */
const BUBBLES = [0, 1, 2, 3, 4, 5, 6];
const DROPS = [0, 1, 2, 3, 4];
/**
 * Where each product goes into the water, in the units of the water drawing
 * (400 × 170, anchored on the right): the bubbles rise from `bubbles`; in
 * the full animation the doser stands at `x`, above the surface, and its
 * tube runs down and into the return at height `y`.
 */
const INJECT = {
  acid: { bubbles: 374, x: 346, y: 93 },
  chlorine: { bubbles: 352, x: 370, y: 97 },
};
const RETURN_X = 388;
const ALARM_PATH = "M12 2 1 21h22L12 2zm-1 7h2v6h-2V9zm0 8h2v2h-2v-2z";

/** Icons of the weather conditions of Home Assistant, as 24 px line art. */
const SUN = "M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zM12 1v3M12 20v3M1 12h3M20 12h3M4.200 4.200l2.100 2.100M17.700 17.700l2.100 2.100M4.200 19.800l2.100-2.100M17.700 6.300l2.100-2.100";
const CLOUD = "M7 19a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 9.500a4.750 4.750 0 0 1-.500 9.500H7z";
const WEATHER_ICONS: Record<string, string> = {
  sunny: SUN,
  "clear-night": "M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500z",
  cloudy: CLOUD,
  partlycloudy: "M8 5a4 4 0 0 1 7.500 1.500M8 5 6.500 3.500M12 2v1.500M3.500 8H5M8 20a4 4 0 0 1-.500-7.970A5.500 5.500 0 0 1 18 11.500a4.250 4.250 0 0 1-.500 8.500H8z",
  rainy: "M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM8 18l-1 3M12 18l-1 3M16 18l-1 3",
  snowy: "M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM8 19h.010M12 19h.010M16 19h.010M10 22h.010M14 22h.010",
  lightning: "M7 15a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 5.500a4.750 4.750 0 0 1-.500 9.500H7zM13 12l-3 5h4l-3 5",
  fog: "M7 13a4.500 4.500 0 0 1-.600-8.960A6 6 0 0 1 18 3.500a4.750 4.750 0 0 1-.500 9.500H7zM4 17h16M6 21h12",
  windy: "M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h8a2.500 2.500 0 1 1-2.500 2.500",
};
/** The icon of each kind of episode and of official warning. */
const KIND_ICONS: Record<string, string> = {
  heavy_rain: "rainy",
  mud_rain: "rainy",
  rain: "rainy",
  storm: "lightning",
  wind: "windy",
  coastal: "windy",
  heat: "sunny",
  frost: "snowy",
  cold: "snowy",
  dust: "fog",
  other: "cloudy",
};
const EPISODE_KINDS = ["heavy_rain", "storm", "mud_rain", "wind", "heat", "frost"];
/** Where the pump can take its water from, as the select of PoolWise names them. */
const SUCTIONS = ["skimmers", "main_drain", "cleaner", "mixed"];
/** A valve on a pipe. */
const SUCTION_ICON = "M3 8v10l9-5-9-5zm18 0-9 5 9 5V8zM11 4h2v7h-2V4zM8 2h8v2.500H8V2z";
const ALERT_KINDS = ["rain", "storm", "wind", "heat", "cold", "coastal", "dust", "other"];
const ALERT_LEVELS = ["yellow", "orange", "red"];
const WEATHER_SOURCES = ["forecast", "alert_entities", "aemet", "dust"];
const SOURCE_REASONS = ["key_expired", "key_rejected", "unavailable", "no_answer"];
const DAY = 24 * 60 * 60 * 1000;
const WEATHER_ALIASES: Record<string, string> = {
  pouring: "rainy",
  hail: "rainy",
  "snowy-rainy": "snowy",
  "lightning-rainy": "lightning",
  "windy-variant": "windy",
  exceptional: "cloudy",
};

/** What a product is doing, for its pill. */
interface DoseView {
  kind: "idle" | "dosing" | "no_flow" | "last" | "priming";
  sensor?: HassEntity;
  last?: Record<string, any>;
}

/** What the pump pill offers when pressed. */
type PumpAction = "start" | "cancel" | "reason";

function clock(time: number): string {
  const date = new Date(time);
  return `${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`;
}

interface PlanSlot {
  start: number;
  end: number;
  grid: boolean;
}

/** Water colour for a temperature: deep blue when cold, turquoise when warm. */
function waterColours(temperature: number | null): [string, string, string] {
  const value = temperature ?? 24;
  const ratio = Math.min(Math.max((value - 12) / 20, 0), 1);
  const hue = 214 - ratio * 44;
  return [
    `hsl(${hue} 92% ${62 + ratio * 6}%)`,
    `hsl(${hue + 4} 88% ${42 + ratio * 6}%)`,
    `hsl(${hue + 10} 85% ${20 + ratio * 6}%)`,
  ];
}

/** A wavy surface as an SVG path, two tiles wide so it can scroll. */
function wavePath(y: number, amplitude: number, period: number): string {
  let path = `M0 ${y}`;
  for (let x = 0; x < 800; x += period) {
    path += ` q ${period / 4} ${-amplitude} ${period / 2} 0 t ${period / 2} 0`;
  }
  return `${path} V 170 H 0 Z`;
}

const WAVES = [
  wavePath(44, 7, 200),
  wavePath(50, 5, 160),
  wavePath(56, 4, 100),
];

function polar(cx: number, cy: number, r: number, degrees: number): [number, number] {
  const radians = (degrees * Math.PI) / 180;
  return [cx + r * Math.cos(radians), cy + r * Math.sin(radians)];
}

function arc(cx: number, cy: number, r: number, from: number, to: number): string {
  const [x0, y0] = polar(cx, cy, r, from);
  const [x1, y1] = polar(cx, cy, r, to);
  const large = to - from > 180 ? 1 : 0;
  return `M ${x0.toFixed(2)} ${y0.toFixed(2)} A ${r} ${r} 0 ${large} 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
}

export class PoolWiseCard extends PoolWiseBase<StatusCardConfig> {
  static properties = {
    ...PoolWiseBase.properties,
    _history: { state: true },
    _visible: { state: true },
    _detail: { state: true },
    _weatherOpen: { state: true },
    _logging: { state: true },
    _logValue: { state: true },
    _logError: { state: true },
    _pump: { state: true },
    _pumpError: { state: true },
    _prime: { state: true },
    _primeError: { state: true },
    _suction: { state: true },
    _kit: { state: true },
    _notice: { state: true },
  };

  private _history: {
    at: number;
    ph: Point[];
    orp: Point[];
    pump: Span[];
  } = { at: 0, ph: [], orp: [], pump: [] };
  private _visible = true;
  private _onScreen = true;
  /** Product whose dose detail is open. */
  private _detail: Product | null = null;
  private _weatherOpen = false;
  /** Whether the menu of the suction is open. */
  private _suction = false;
  /** Product whose manual dose is being logged. */
  private _logging: Product | "alkalinity_increaser" | null = null;
  private _logValue = "";
  private _logError = false;
  /** What the open dialog of the pump pill is about. */
  private _pump: PumpAction | null = null;
  private _pumpError = false;
  /** The product whose priming is being asked about. */
  private _prime: Product | null = null;
  private _primeError: string | null = null;
  /** The test being logged: from a photo of the kit, by hand, or none. */
  private _kit: "" | "photo" | "manual" = "";
  /** Something the user has to know about what was just done, or not done. */
  private _notice: { key: TextKey; values?: Record<string, string | number> } | null = null;
  private _noticeTimer = 0;
  /** Whether a dose is being animated: set while drawing, read after it. */
  private _animating = false;
  /** Whether the bubbles of a dose are drawn, moving or not. */
  private _dosing = false;
  private _wasDosing = false;
  /** What the frames say this device can take of the dose animation. */
  private _meter = new AnimationMeter(() => this.requestUpdate());
  private _reported = "";
  private _onVisibility = (): void => this._syncVisible();
  private _fetching = false;
  private _timer?: number;
  private _settle?: number;
  private _settled = false;
  private _observer?: IntersectionObserver;

  protected breakpoints = { wide: 620, narrow: 380 };

  static getConfigElement(): HTMLElement {
    return document.createElement("poolwise-card-editor");
  }

  static getStubConfig(): Partial<StatusCardConfig> {
    return { theme: "glass" };
  }

  setConfig(config: StatusCardConfig): void {
    if (!config) throw new Error("Invalid configuration");
    this._config = { ...config };
  }

  getCardSize(): number {
    return 9;
  }

  getGridOptions(): Record<string, number | string> {
    return { columns: 12, min_columns: 4, rows: "auto", min_rows: 4 };
  }

  connectedCallback(): void {
    super.connectedCallback();
    // The boost countdown and the "now" marker move without state changes.
    this._timer = window.setInterval(() => {
      this._maybeFetchHistory();
      if (this._visible) this.requestUpdate();
    }, 60000);
    if ("IntersectionObserver" in window) {
      this._observer = new IntersectionObserver((entries) => {
        this._onScreen = entries.some((entry) => entry.isIntersecting);
        this._syncVisible();
      });
      this._observer.observe(this);
    }
    document.addEventListener("visibilitychange", this._onVisibility);
    this._syncVisible();
    this._settled = false;
    this._settle = window.setTimeout(() => {
      this._settled = true;
      this.requestUpdate();
    }, SETTLE_MS);
  }

  protected willUpdate(changed: PropertyValues): void {
    super.willUpdate(changed);
    // The dialog of the pump pill does not outlive what it was asking.
    if (this._pump && this._pumpAction() !== this._pump) this._pump = null;
  }

  protected updated(changed: PropertyValues): void {
    // Is this device fast enough for the moving water? Asked once the card
    // has settled (never while the page is still loading) and with the
    // effects left to the card.
    const water =
      this._settled &&
      this._show("show_pool") &&
      this.effects() === "full" &&
      this._config?.background_effects !== "full";
    if (this._visible && this._pool && water) sampleFrames(false);
    // And for the dose animation? Asked for every dose, once it has been
    // moving for a while with the card on screen; a card told to keep its
    // level does not ask.
    if (this._dosing && !this._wasDosing) {
      const stepped = this._meter.step > 0;
      this._meter.reset();
      // This dose was drawn with the level the last one ended at.
      if (stepped) this.requestUpdate();
    }
    this._wasDosing = this._dosing;
    const steps = this._steps();
    if (this._settled && this._visible && this._animating && steps > 0) this._meter.run(steps);
    else this._meter.stop();
    this._report();
    // The dialog takes the focus, on the button that changes nothing, and
    // gives it back to the pill.
    if (changed.has("_pump")) {
      const target = this._pump ? ".pump-dialog .back" : changed.get("_pump") ? "button.pump-chip" : null;
      const node = target ? this.renderRoot.querySelector<HTMLElement>(target) : null;
      if (node) node.focus();
    }
  }

  /** Nothing is animated off screen or with the tab in the background. */
  private _syncVisible(): void {
    const visible = this._onScreen && !document.hidden;
    if (visible !== this._visible) this._visible = visible;
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    window.clearInterval(this._timer);
    window.clearTimeout(this._settle);
    window.clearTimeout(this._noticeTimer);
    this._meter.stop();
    this._observer?.disconnect();
    document.removeEventListener("visibilitychange", this._onVisibility);
  }

  protected poolReady(): void {
    this._history = { at: 0, ph: [], orp: [], pump: [] };
    this._maybeFetchHistory();
  }

  private _show(section: keyof StatusCardConfig): boolean {
    return this._config?.[section] !== false && this._config?.[section] !== "off";
  }

  /** How much of the weather is shown: auto, always or off. */
  private _weatherMode(): "auto" | "always" | "off" {
    const value = this._config?.show_weather;
    if (value === false || value === "off") return "off";
    return value === "always" ? "always" : "auto";
  }

  /** History of pH, ORP and the pump: at most one request every 5 minutes. */
  private _maybeFetchHistory(): void {
    if (!this.hass || !this._pool || this._fetching) return;
    const now = Date.now();
    if (now - this._history.at < HISTORY_EVERY) return;
    const pool = this._pool;
    const ph = pool.entities.ph;
    const orp = pool.entities.orp;
    const pump = pool.entities.pump_running;
    const start = new Date(now - 24 * HOUR);
    this._fetching = true;
    fetchHistory(this.hass, [ph, orp, pump], start, new Date(now))
      .then((result) => {
        const span = { start: start.getTime(), end: now };
        this._history = {
          at: now,
          ph: downsample(toPoints(result[ph]), span, 144),
          orp: downsample(toPoints(result[orp]), span, 144),
          pump: toSpans(result[pump], now),
        };
      })
      .catch(() => {
        this._history = { ...this._history, at: now };
      })
      .finally(() => {
        this._fetching = false;
      });
  }

  // --- rendering -----------------------------------------------------------
  protected renderCard(): TemplateResult {
    if (!this._config || !this.hass) return html``;
    if (!this._pool) {
      return html`<ha-card>
        <div class="message">
          ${this._failed
            ? html`<b>${t(this._lang, "error")}</b>${t(this._lang, "error_hint")}`
            : t(this._lang, "loading")}
        </div>
      </ha-card>`;
    }
    const showGauges = this._show("show_gauges");
    const level = this._animation();
    return html`<ha-card
      class="anim-${level.level} ${level.still ? "anim-still" : ""} ${level.reduced ? "anim-reduced" : ""} ${this._visible ? "" : "paused"}"
    >
      ${this._renderHeader()}
      <div class="layout">
        ${this._show("show_pool") ? this._renderPool() : nothing}
        ${showGauges
          ? html`<div class="gauges">
              ${this._renderGauge("ph", "acid")}${this._renderGauge("orp", "chlorine")}
            </div>`
          : nothing}
        ${this._show("show_timeline") ? this._renderTimeline() : nothing}
        ${this._show("show_bottles") ? this._renderBottles() : nothing}
        ${this._renderWeatherSection()}
        ${this._show("show_tasks") ? this._renderTasks() : nothing}
        ${this._renderNotice()}
        ${this._renderKitPhoto()}
        ${this._show("show_probes") ? this._renderProbes() : nothing}
        ${this._show("show_care") ? this._renderCare() : nothing}
        ${this._show("show_cost") ? this._renderCost() : nothing}
        ${this._show("show_explanation") ? this._renderExplanation() : nothing}
      </div>
    </ha-card>`;
  }

  private _renderHeader(): TemplateResult {
    const lang = this._lang;
    const status = this.entity("filtration_status");
    const statusClass =
      status?.state === "boost"
        ? "warn"
        : status?.state === "running"
          ? "accent"
          : status?.state === "pending"
            ? ""
            : "ok";
    return html`<div class="header">
      <svg class="logo" viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M2 16c1.7 0 1.7 1.5 3.3 1.5S7 16 8.700 16s1.700 1.500 3.300 1.500S13.700 16 15.300 16s1.700 1.500 3.400 1.500S20.300 16 22 16M2 20c1.700 0 1.700 1.500 3.300 1.500S7 20 8.700 20s1.700 1.500 3.300 1.500 1.700-1.500 3.300-1.500 1.700 1.500 3.400 1.500S20.300 20 22 20"
        />
        <path d="M12 3c2.600 3 4 5 4 7a4 4 0 0 1-8 0c0-2 1.400-4 4-7z" />
      </svg>
      <div class="title">${this._config?.title || this._pool?.title || "PoolWise"}</div>
      ${this.on("interlock_alarm")
        ? html`<span class="chip bad">${this._alarmIcon()}${t(lang, "interlock")}</span>`
        : nothing}
      ${this.on("urgency")
        ? html`<span class="chip warn"><span class="dot"></span>${t(lang, "urgency")}</span>`
        : nothing}
      ${status
        ? html`<span class="chip ${statusClass}"
            ><span class="dot"></span>${this.stateText("filtration_status")}</span
          >`
        : nothing}
    </div>`;
  }

  private _alarmIcon(): TemplateResult {
    return html`<svg class="alarm-icon" viewBox="0 0 24 24" role="img" aria-label=${t(this._lang, "alarm")}>
      <path d=${ALARM_PATH} />
    </svg>`;
  }

  /** Whether a product has a peristaltic pump (yes on an older integration). */
  private _hasPump(product: Product): boolean {
    return this._pool?.settings.dosing?.[product]?.pump !== false;
  }

  private _hasBottle(product: Product): boolean {
    return this._pool?.settings.dosing?.[product]?.bottle !== false;
  }

  /** Level of the dose animations asked for by the configuration. */
  private _requested(): DosingAnimation {
    const option = this._config?.dosing_animation;
    return option === "off" || option === "full" ? option : "simple";
  }

  /**
   * Steps the animation may be taken down when the frames are slow: full to
   * simple, simple to fewer and slower bubbles, and those to still ones.
   * None when the card is told to keep its level, or nothing moves anyway.
   */
  private _steps(): number {
    const level = this._requested();
    if (level === "off" || reducedMotion() || this._config?.force_animation === true) return 0;
    return level === "full" ? 3 : 2;
  }

  /**
   * Level of the dose animations in use. Reduced motion stills everything;
   * slow frames measured during the dose take it down step by step, unless
   * the card is told to keep its level.
   */
  private _animation(): { level: DosingAnimation; still: boolean; reduced: boolean } {
    let level = this._requested();
    if (level === "off") return { level, still: false, reduced: false };
    if (reducedMotion()) return { level: "simple", still: true, reduced: false };
    const steps = this._steps();
    let step = Math.min(this._meter.step, steps);
    if (level === "full" && step > 0) {
      level = "simple";
      step -= 1;
    }
    return { level, still: step >= 2, reduced: step === 1 };
  }

  /** Name of the level in use, for whoever looks at the element. */
  private _applied(): string {
    const animation = this._animation();
    if (animation.level === "off") return "off";
    if (animation.still) return "still";
    return animation.reduced ? `${animation.level}-reduced` : animation.level;
  }

  /**
   * What the card decided, on the element and once in the console: the
   * level asked for, the one in use, why, and the frames a second measured.
   */
  private _report(): void {
    if (!this._config || !this._pool) return;
    const requested = this._requested();
    const applied = this._applied();
    const fps = this._meter.fps;
    let reason = "not-measured";
    if (requested === "off") reason = "off";
    else if (reducedMotion()) reason = "reduced-motion";
    else if (this._config.force_animation === true) reason = "forced";
    else if (this._meter.step > 0) reason = "slow-frames";
    else if (this._meter.settled) reason = "measured";
    this.setAttribute("data-animation-requested", requested);
    this.setAttribute("data-animation-applied", applied);
    this.setAttribute("data-animation-reason", reason);
    if (fps === undefined) this.removeAttribute("data-animation-fps");
    else this.setAttribute("data-animation-fps", String(fps));
    const line = `requested=${requested} applied=${applied} reason=${reason} fps=${fps ?? "-"}`;
    // Said when a dose was measured or a level other than the one asked for
    // is in use, and only when it changes.
    const worth = fps !== undefined || applied !== requested;
    if (worth && line !== this._reported) {
      this._reported = line;
      console.info(`PoolWise card: dose animation ${line}`);
    }
  }

  /**
   * What a product is doing. The real state of its peristaltic pump counts,
   * not only what PoolWise asked for: a dose started from the controller or
   * by hand is shown too. The dose sensor adds the progress and the last
   * dose; an older integration without it falls back to the chemistry state.
   */
  private _dose(product: Product): DoseView {
    if (!this._hasPump(product)) return { kind: "idle" };
    const sensor = this.entity(`${product}_dose`);
    const source =
      product === "acid"
        ? this._pool?.sources.acid_pump_state
        : this._pool?.sources.chlorine_pump_state;
    const pumping = isOn(this.hass, source) === true;
    // Priming: the pump turns with its outlet in a container, and that is
    // no dose without flow.
    if (sensor?.state === "priming") return { kind: "priming", sensor };
    if (sensor?.state === "no_flow" || (pumping && this.on("pump_running") === false)) {
      return { kind: "no_flow", sensor };
    }
    if (sensor?.state === "dosing" || pumping) return { kind: "dosing", sensor };
    if (!sensor) {
      const status = this.entity(`${product}_status`)?.state;
      return { kind: status && DOSING_STATES.has(status) ? "dosing" : "idle" };
    }
    const last = sensor.attributes.last_dose;
    if (last && typeof last === "object") {
      const age = this._age(last.ended_at);
      if (age !== null && age < LAST_DOSE_SHOWN) return { kind: "last", sensor, last };
    }
    return { kind: "idle", sensor };
  }

  /** "120 mL", "1.2 L" or "450 g"; litres (kilograms) from `bigFrom` on. */
  private _amount(value: number, unit = "mL", bigFrom = 1000): string {
    const lang = this._lang;
    const big = value >= bigFrom;
    if (unit === "g") return big ? `${num(lang, value / 1000, 1)} kg` : `${num(lang, value, 0)} g`;
    return big ? `${num(lang, value / 1000, 1)} L` : `${num(lang, value, 0)} mL`;
  }

  private _response(product: Product, response: unknown): string | null {
    if (typeof response !== "number" || !Number.isFinite(response)) return null;
    const sign = response > 0 ? "+" : response < 0 ? "−" : "±";
    const size = Math.abs(response);
    return product === "acid"
      ? `${sign}${num(this._lang, size, 2)} pH`
      : `${sign}${num(this._lang, size, 0)} mV`;
  }

  private _toggleDetail(product: Product): void {
    this._detail = this._detail === product ? null : product;
    if (this._detail) this._pump = null;
  }

  /**
   * What pressing the pump pill offers: a boost when the pump is stopped,
   * cancelling the boost under way, or why the pump runs. The pump is never
   * switched off from here: by hand, that would block the filtration of the
   * day.
   */
  private _pumpAction(): PumpAction | null {
    if (!this._show("show_pump_button")) return null;
    if (this.on("boost_active") === true && this.eid("cancel_boost")) return "cancel";
    const running = this.on("pump_running");
    if (running === true) return "reason";
    if (running === false && this.eid("boost")) return "start";
    return null;
  }

  private _togglePump(): void {
    this._pumpError = false;
    this._pump = this._pump ? null : this._pumpAction();
    if (this._pump) {
      this._detail = null;
      this._suction = false;
    }
  }

  /** Where the pump takes its water from, as the select of PoolWise says. */
  private _suctionNow(): string | null {
    const state = this.entity("suction")?.state;
    return state && SUCTIONS.includes(state) ? state : null;
  }

  private _toggleSuction(): void {
    this._suction = !this._suction;
    if (this._suction) {
      this._pump = null;
      this._detail = null;
    }
  }

  /** The valves were moved: tell PoolWise, which keeps a baseline for each. */
  private _setSuction(option: string): void {
    const entityId = this.eid("suction");
    this._suction = false;
    if (!this.hass || !entityId || option === this._suctionNow()) return;
    Promise.resolve(
      this.hass.callService("select", "select_option", { entity_id: entityId, option }),
    ).catch(() => undefined);
  }

  /** A small chip next to the pump: the suction, and a touch to change it. */
  private _renderSuctionChip(): TemplateResult | typeof nothing {
    const now = this._suctionNow();
    if (!now) return nothing;
    const lang = this._lang;
    const label = t(lang, `suction_${now}` as TextKey);
    return html`<button
      type="button"
      class="chip pill suction-chip"
      aria-haspopup="dialog"
      aria-expanded=${this._suction ? "true" : "false"}
      title=${`${t(lang, "suction_title")}: ${label}`}
      @click=${this._toggleSuction}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d=${SUCTION_ICON} /></svg>${label}
    </button>`;
  }

  /** The four positions of the suction, over the pool like the pump dialog. */
  private _renderSuctionDialog(): TemplateResult | typeof nothing {
    const now = this._suctionNow();
    if (!this._suction || !now) return nothing;
    const lang = this._lang;
    return html`<div
      class="pump-dialog suction"
      role="dialog"
      aria-label=${t(lang, "suction_title")}
      @keydown=${(event: KeyboardEvent) => {
        if (event.key === "Escape" || event.key === "Esc") {
          event.stopPropagation();
          this._suction = false;
        }
      }}
    >
      <div class="dialog-body">
        <b>${t(lang, "suction_question")}</b>
        <div class="suction-options">
          ${SUCTIONS.map(
            (option) =>
              html`<button
                type="button"
                class="dialog-button ${option === now ? "confirm" : ""}"
                aria-pressed=${option === now ? "true" : "false"}
                @click=${() => this._setSuction(option)}
              >
                ${t(lang, `suction_${option}` as TextKey)}
              </button>`,
          )}
        </div>
        <p class="note">${t(lang, "suction_note")}</p>
      </div>
      <div class="dialog-actions">
        <button type="button" class="dialog-button back" @click=${() => (this._suction = false)}>
          ${t(lang, "pump_close")}
        </button>
      </div>
    </div>`;
  }

  private _pumpKey(event: KeyboardEvent): void {
    if (event.key === "Escape" || event.key === "Esc") {
      event.stopPropagation();
      this._pump = null;
    }
  }

  /** The confirmed action of the pump dialog: the boost buttons of PoolWise. */
  private _confirmPump(): void {
    const action = this._pump;
    if (!this.hass || !action || action === "reason" || action !== this._pumpAction()) return;
    const entityId = this.eid(action === "cancel" ? "cancel_boost" : "boost");
    if (!entityId) return;
    this._pumpError = false;
    Promise.resolve(this.hass.callService("button", "press", { entity_id: entityId }))
      .then(() => {
        if (this._pump === action) this._pump = null;
      })
      .catch(() => {
        this._pumpError = true;
      });
  }

  /** "2 h" for the boost duration, null when it is not known. */
  private _boostHours(): string | null {
    const duration = this.value("boost_duration");
    return duration === null ? null : num(this._lang, duration, duration % 1 ? 1 : 0);
  }

  /** Time left of the boost under way: "1 h 20 min", or "" when not known. */
  private _boostLeft(): string {
    const end = this.entity("boost_end")?.state;
    if (this.on("boost_active") !== true || !end) return "";
    const minutes = Math.max(0, Math.round((Date.parse(end) - Date.now()) / 60000));
    if (!Number.isFinite(minutes)) return "";
    return minutes >= 60
      ? `${Math.floor(minutes / 60)} h ${String(minutes % 60).padStart(2, "0")} min`
      : `${minutes} min`;
  }

  /** The confirmation of the pump pill, or why the pump is running. */
  private _renderPumpDialog(pumpText: string): TemplateResult | typeof nothing {
    const action = this._pump;
    if (!action) return nothing;
    const lang = this._lang;
    let title: string;
    let body: TemplateResult;
    let confirm: string | null = null;
    if (action === "start") {
      const hours = this._boostHours();
      title = hours !== null ? t(lang, "pump_start_question", { hours }) : t(lang, "pump_start_question_plain");
      body = html`<p class="note">${t(lang, "pump_start_note")}</p>`;
      confirm = t(lang, "pump_start");
    } else if (action === "cancel") {
      const left = this._boostLeft();
      title = t(lang, "pump_cancel_question");
      body = html`<p class="note">
        ${left ? html`${t(lang, "boost_left", { time: left })}. ` : nothing}${t(lang, "pump_cancel_note")}
      </p>`;
      confirm = t(lang, "boost_cancel");
    } else {
      const status = this.stateText("filtration_status");
      const explanation = this.entity("explanation");
      const reason = explanation ? String(explanation.attributes.text || explanation.state) : "";
      title = status ? `${pumpText} · ${status}` : pumpText;
      body = html`${reason ? html`<p class="reason">${reason}</p>` : nothing}
        <p class="note">${t(lang, "pump_reason_note")}</p>`;
    }
    return html`<div
      class="pump-dialog ${action}"
      role="dialog"
      aria-label=${title}
      @keydown=${this._pumpKey}
    >
      <div class="dialog-body">
        <b>${title}</b>
        ${body}
        ${this._pumpError ? html`<p class="failed">${this._alarmIcon()}${t(lang, "pump_failed")}</p>` : nothing}
      </div>
      <div class="dialog-actions">
        <button type="button" class="dialog-button back" @click=${() => (this._pump = null)}>
          ${t(lang, confirm ? "pump_back" : "pump_close")}
        </button>
        ${confirm
          ? html`<button type="button" class="dialog-button confirm" @click=${this._confirmPump}>
              ${confirm}
            </button>`
          : nothing}
      </div>
    </div>`;
  }

  /**
   * The dose whose mixing a product is waiting for: when it ended, the
   * minutes of flow left and whether they run (they do not with the pump
   * stopped). Null when nothing is mixing, or on an older integration.
   */
  private _mixing(product: Product): { time: string; minutes: number; paused: boolean } | null {
    const status = this.entity(`${product}_status`);
    const dose = status?.attributes.mixing_dose;
    if (!status || !dose || typeof dose !== "object") return null;
    if (!MIXING_STATES.has(status.state)) return null;
    const ended = Date.parse(dose.ended_at);
    const minutes = Number(status.attributes.mixing_minutes_left);
    if (!Number.isFinite(ended) || !Number.isFinite(minutes)) return null;
    return {
      time: clock(ended),
      minutes: Math.max(Math.ceil(minutes), 0),
      paused: status.attributes.mixing_paused === true,
    };
  }

  /** The pill of a product: progress, the last dose, or the no-flow alarm. */
  private _renderPill(product: Product, view: DoseView): TemplateResult | typeof nothing {
    const lang = this._lang;
    const name = t(lang, product);
    const open = this._detail === product;
    const click = (): void => this._toggleDetail(product);
    // With no dose under way, a dose that is still mixing says so: which
    // one, and how long is left, so that "mixing" is not read as "dosing".
    const mixing = view.kind === "idle" || view.kind === "last" ? this._mixing(product) : null;
    if (mixing) {
      const key = mixing.paused ? "pill_paused" : mixing.minutes > 0 ? "pill_mixing" : "pill_settle";
      return html`<button class="chip pill mixing ${product}" aria-expanded=${open} @click=${click}>
        <span class="swatch ${product}"></span>${t(lang, key, { product: name, time: mixing.time, minutes: mixing.minutes })}
      </button>`;
    }
    if (view.kind === "idle") return nothing;
    const attributes = view.sensor?.attributes ?? {};
    if (view.kind === "no_flow") {
      return html`<button class="chip pill bad ${product}" aria-expanded=${open} @click=${click}>
        ${this._alarmIcon()}${t(lang, "dose_no_flow")} · ${name}
      </button>`;
    }
    if (view.kind === "priming") {
      const priming = attributes.priming ?? {};
      return html`<button class="chip pill dose priming ${product}" aria-expanded=${open} @click=${click}>
        <span class="dot"></span>${t(lang, "prime_progress", {
          product: name.toLowerCase(),
          done: num(lang, Number(priming.volume_ml) || 0, 0),
          target: num(lang, Number(priming.target_ml) || 0, 0),
        })}
      </button>`;
    }
    if (view.kind === "last") {
      const last = view.last!;
      const response = this._response(product, last.response);
      return html`<button class="chip pill last ${product}" aria-expanded=${open} @click=${click}>
        ${t(lang, "dose_last", {
          product: name.toLowerCase(),
          volume: this._amount(Number(last.volume_ml) || 0),
          time: clock(Date.parse(last.ended_at)),
        })}${response ? html` · <b>${response}</b>` : nothing}
      </button>`;
    }
    const done = Number(attributes.volume_ml);
    const target = Number(attributes.target_ml);
    const minutes = Number(attributes.remaining_minutes);
    let text = name;
    // A volume that is not known yet (no counter, no flow rate) is not 0 mL.
    if (view.sensor && attributes.volume_ml != null && Number.isFinite(done)) {
      text =
        attributes.target_ml != null && Number.isFinite(target) && target > 0
          ? t(lang, "dose_progress", { product: name, done: num(lang, done, 0), target: num(lang, target, 0) })
          : t(lang, "dose_volume", { product: name, done: num(lang, done, 0) });
      if (attributes.remaining_minutes != null && Number.isFinite(minutes)) {
        text += ` · ${t(lang, "dose_minutes", { minutes: Math.max(Math.ceil(minutes), 0) })}`;
      }
    }
    return html`<button class="chip pill dose ${product}" aria-expanded=${open} @click=${click}>
      <span class="dot"></span>${text}
    </button>`;
  }

  /** Where the dose comes from, when it started and in which mode. */
  private _renderDetail(product: Product, view: DoseView): TemplateResult | typeof nothing {
    if (this._detail !== product || view.kind === "idle") return nothing;
    const lang = this._lang;
    if (view.kind === "priming") {
      const started = Date.parse(view.sensor?.attributes.priming?.started_at);
      return html`<div class="dose-detail ${product}">
        <b>${t(lang, product)}</b>
        <span>${t(lang, "prime_note")}</span>
        ${Number.isFinite(started)
          ? html`<span><i>${t(lang, "dose_started")}</i> ${clock(started)}</span>`
          : nothing}
      </div>`;
    }
    const data: Record<string, any> = view.kind === "last" ? view.last! : (view.sensor?.attributes ?? {});
    const text = (prefix: string, value: unknown): string | null => {
      if (typeof value !== "string" || !value) return null;
      const key = `${prefix}_${value}` as TextKey;
      const known = t(lang, key);
      return known === key ? value : known;
    };
    const origin = text("origin", data.origin);
    const mode = text("mode", view.sensor?.attributes.mode);
    const started = Date.parse(data.started_at);
    const ended = Date.parse(data.ended_at);
    const rows: Array<[string, string]> = [];
    if (origin) rows.push([t(lang, "dose_origin"), origin]);
    if (Number.isFinite(started)) rows.push([t(lang, "dose_started"), clock(started)]);
    if (view.kind === "last" && Number.isFinite(ended)) rows.push([t(lang, "dose_ended"), clock(ended)]);
    if (mode && view.kind !== "last") rows.push([t(lang, "dose_mode"), mode]);
    if (!rows.length) return nothing;
    return html`<div class="dose-detail ${product}">
      <b>${t(lang, product)}</b>
      ${rows.map(([label, value]) => html`<span><i>${label}</i> ${value}</span>`)}
    </div>`;
  }

  /** A day in words (today, tomorrow, the weekday) for a moment to come. */
  private _dayOf(date: Date): string {
    const lang = this._lang;
    const midnight = (value: Date) =>
      new Date(value.getFullYear(), value.getMonth(), value.getDate()).getTime();
    const days = Math.round((midnight(date) - midnight(new Date())) / DAY);
    if (days <= 0) return t(lang, "weather_today");
    if (days === 1) return t(lang, "weather_tomorrow");
    return date.toLocaleDateString(lang === "es" ? "es-ES" : "en-GB", { weekday: "long" });
  }

  /** When something of the weather is: now until its end, or its hours. */
  private _weatherWhen(startAt: unknown, endAt: unknown): string {
    const lang = this._lang;
    const start = new Date(String(startAt));
    const end = new Date(String(endAt));
    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) return "";
    const sameDay = (a: Date, b: Date) => a.toDateString() === b.toDateString();
    const now = new Date();
    if (start.getTime() <= now.getTime()) {
      return sameDay(end, now)
        ? t(lang, "weather_until", { day: t(lang, "weather_today"), time: this._clock(end) })
        : t(lang, "weather_until_day", { day: this._dayOf(end), time: this._clock(end) });
    }
    if (sameDay(start, end)) {
      return `${this._dayOf(start)} ${this._clock(start)}–${this._clock(end)}`;
    }
    return `${this._dayOf(start)} ${this._clock(start)} – ${this._dayOf(end)} ${this._clock(end)}`;
  }

  /** An official warning in one line: its level, what for and when. */
  private _alertLine(alert: Record<string, any>): string {
    const lang = this._lang;
    const kind = ALERT_KINDS.includes(alert.kind) ? alert.kind : "other";
    const level = ALERT_LEVELS.includes(alert.level) ? alert.level : "yellow";
    return t(lang, "weather_alert_line", {
      level: t(lang, `alert_level_${level}` as TextKey),
      kind: t(lang, `alert_kind_${kind}` as TextKey),
      when: this._weatherWhen(alert.start, alert.end),
    });
  }

  /** An episode in one line: what, when, and whether the plan changes. */
  private _episodeLine(episode: Record<string, any>): string {
    const lang = this._lang;
    const name = EPISODE_KINDS.includes(episode.kind)
      ? t(lang, `episode_kind_${episode.kind}` as TextKey)
      : String(episode.kind ?? "");
    let line = `${name}: ${this._weatherWhen(episode.start, episode.end)}`;
    if (episode.adjusts) {
      const hours = Number(episode.extra_hours);
      line += ` · ${t(lang, "weather_plan_adjusted")}`;
      if (Number.isFinite(hours) && hours > 0) {
        line += ` (${t(lang, "weather_plan_hours", { hours: num(lang, hours, hours % 1 ? 1 : 0) })})`;
      }
    }
    return line;
  }

  /** Wind with leaves in the forecast: when, and what to look at after it. */
  private _leafWindLine(attributes: Record<string, any>): string {
    const leaves = attributes.leaf_wind;
    if (!leaves || typeof leaves !== "object") return "";
    const start = new Date(String(leaves.start));
    if (Number.isNaN(start.getTime())) return "";
    return t(this._lang, leaves.cleaner === true ? "weather_leaf_wind_cleaner" : "weather_leaf_wind", {
      day: this._dayOf(start),
    });
  }

  /** What is wrong with the sources, or with the key of AEMET, in a line. */
  private _weatherNotes(attributes: Record<string, any>): string[] {
    const lang = this._lang;
    const notes: string[] = [];
    const failing = Array.isArray(attributes.sources_failing) ? attributes.sources_failing : [];
    for (const item of failing) {
      const source = WEATHER_SOURCES.includes(item?.source) ? item.source : null;
      if (!source) continue;
      const reason = SOURCE_REASONS.includes(item.reason) ? item.reason : "no_answer";
      notes.push(
        t(lang, "weather_source_failing", {
          source: t(lang, `weather_source_${source}` as TextKey),
          reason: t(lang, `weather_reason_${reason}` as TextKey),
        }),
      );
    }
    const expires = new Date(String(attributes.aemet_key_expires));
    const left = Math.ceil((expires.getTime() - Date.now()) / DAY);
    if (attributes.aemet_key_notice === true && Number.isFinite(left) && left > 0) {
      notes.push(t(lang, left === 1 ? "weather_key_expires_one" : "weather_key_expires", { days: left }));
    }
    return notes;
  }

  /**
   * The weather at a glance: an official warning in force or the next
   * episode within 48 hours, in one line that opens the whole story, and a
   * discreet note when a source fails. With nothing to tell it takes no
   * room, unless the card is set to show it always.
   */
  private _renderWeatherSection(): TemplateResult | typeof nothing {
    const mode = this._weatherMode();
    // Its state "none" is a level, not a missing value.
    const id = this.eid("weather_risk");
    const risk = id ? this.hass?.states[id] : undefined;
    if (mode === "off" || !risk || risk.state === "unavailable") return nothing;
    const lang = this._lang;
    const attributes = risk.attributes as Record<string, any>;
    const active: Array<Record<string, any>> = Array.isArray(attributes.active_alerts)
      ? attributes.active_alerts
      : [];
    const next: Record<string, any> | null =
      attributes.next_episode && typeof attributes.next_episode === "object"
        ? attributes.next_episode
        : null;
    const notes = this._weatherNotes(attributes);
    // Leaves on the way: the line when nothing else is coming, a note under
    // an episode or a warning otherwise. Never more than a low level.
    const leaves = this._leafWindLine(attributes);
    // An older integration only gives the sentence of the change of plan.
    const legacy =
      attributes.next_episode === undefined && typeof attributes.summary === "string"
        ? attributes.summary
        : "";
    let line = "";
    let tone = "accent";
    let icon = WEATHER_ICONS.cloudy;
    if (active.length) {
      const alert = active[0];
      line = this._alertLine(alert);
      tone = `alert-${ALERT_LEVELS.includes(alert.level) ? alert.level : "yellow"}`;
      icon = WEATHER_ICONS[KIND_ICONS[alert.kind] ?? "cloudy"];
    } else if (next) {
      line = this._episodeLine(next);
      tone = next.level === "high" ? "bad" : next.level === "medium" ? "warn" : "accent";
      icon = WEATHER_ICONS[KIND_ICONS[next.kind] ?? "cloudy"];
    } else if (legacy) {
      line = legacy;
      tone = risk.state === "high" ? "warn" : "accent";
    } else if (leaves) {
      line = leaves;
      icon = WEATHER_ICONS.windy;
    }
    if (leaves && line !== leaves) notes.unshift(leaves);
    const quiet = !line;
    if (quiet && !notes.length && mode !== "always") return nothing;
    if (quiet) line = notes.length ? notes[0] : t(lang, "weather_none");
    // The note that already is the line is not said twice.
    const below = quiet && notes.length ? notes.slice(1) : notes;
    const open = this._weatherOpen;
    return html`<div class="panel wx ${open ? "open" : ""}">
      <button
        class="wx-head"
        aria-expanded=${open ? "true" : "false"}
        title=${line}
        @click=${() => {
          this._weatherOpen = !this._weatherOpen;
        }}
      >
        <span class="chip ${quiet ? "" : tone}">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d=${icon} /></svg>${t(lang, "weather_title")}
        </span>
        <span class="wx-line">${line}</span>
        <svg class="wx-more" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg>
      </button>
      ${below.map((note) => html`<div class="wx-note">${note}</div>`)}
      ${open ? this._renderWeatherDetail(attributes, line) : nothing}
    </div>`;
  }

  /** Every episode and warning, what PoolWise does, and the sources. */
  private _renderWeatherDetail(attributes: Record<string, any>, line: string): TemplateResult {
    const lang = this._lang;
    const alerts: Array<Record<string, any>> = Array.isArray(attributes.alerts) ? attributes.alerts : [];
    const episodes: Array<Record<string, any>> = Array.isArray(attributes.episodes)
      ? attributes.episodes
      : [];
    const adjustments = (attributes.adjustments ?? {}) as Record<string, any>;
    const doing: string[] = [];
    const hours = Number(adjustments.extra_hours);
    if (Number.isFinite(hours) && hours > 0) {
      doing.push(t(lang, "weather_do_hours", { hours: num(lang, hours, hours % 1 ? 1 : 0) }));
    }
    const setpoint = Number(adjustments.chlorine_setpoint);
    if (adjustments.chlorine_setpoint != null && Number.isFinite(setpoint)) {
      doing.push(t(lang, "weather_do_chlorine", { value: num(lang, setpoint, 0) }));
    }
    if (adjustments.dosing_paused === true) doing.push(t(lang, "weather_do_dosing"));
    if (adjustments.storm_stop === true) doing.push(t(lang, "weather_do_storm"));
    if (adjustments.frost_ahead === true) doing.push(t(lang, "weather_do_frost"));
    const sources = (attributes.sources ?? {}) as Record<string, any>;
    const failing: Array<Record<string, any>> = Array.isArray(attributes.sources_failing)
      ? attributes.sources_failing
      : [];
    const states = WEATHER_SOURCES.filter((source) => sources[source]?.configured).map((source) => {
      const failed = failing.find((item) => item?.source === source);
      const reason = failed && SOURCE_REASONS.includes(failed.reason) ? failed.reason : "no_answer";
      return {
        name: t(lang, `weather_source_${source}` as TextKey),
        ok: !failed,
        text: failed ? t(lang, `weather_reason_${reason}` as TextKey) : t(lang, "weather_source_ok"),
      };
    });
    const notes = this._weatherNotes(attributes);
    const leaves = this._leafWindLine(attributes);
    if (leaves && leaves !== line) notes.unshift(leaves);
    return html`<div class="wx-detail">
      <p class="wx-full">${line}</p>
      ${alerts.length
        ? html`<div class="wx-title">${t(lang, "weather_detail_alerts")}</div>
            <ul>
              ${alerts.map(
                (alert) =>
                  html`<li>
                    <span class="wx-dot alert-${ALERT_LEVELS.includes(alert.level) ? alert.level : "yellow"}"></span>
                    ${this._alertLine(alert)}${alert.area ? html` <span class="muted">· ${alert.area}</span>` : nothing}
                  </li>`,
              )}
            </ul>`
        : nothing}
      ${episodes.length
        ? html`<div class="wx-title">${t(lang, "weather_detail_episodes")}</div>
            <ul>
              ${episodes.map(
                (episode) =>
                  html`<li>
                    <span class="wx-dot level-${episode.level}"></span>
                    <b>${episode.reason || this._episodeLine(episode)}</b>
                    ${Array.isArray(episode.plan) && episode.plan.length
                      ? html`<span class="wx-plan">${episode.plan.join(" ")}</span>`
                      : nothing}
                  </li>`,
              )}
            </ul>`
        : nothing}
      <div class="wx-title">${t(lang, "weather_detail_doing")}</div>
      <p>${doing.length ? doing.join(" · ") : t(lang, "weather_do_nothing")}</p>
      ${states.length
        ? html`<div class="wx-title">${t(lang, "weather_detail_sources")}</div>
            <ul class="wx-sources">
              ${states.map(
                (source) =>
                  html`<li class=${source.ok ? "" : "failing"}>
                    <span class="wx-dot ${source.ok ? "ok" : "level-high"}"></span>${source.name}: ${source.text}
                  </li>`,
              )}
            </ul>`
        : nothing}
      ${notes.map((note) => html`<p class="wx-note">${note}</p>`)}
    </div>`;
  }

  /** One discreet line: weather icon, air temperature and UV index. */
  private _renderWeather(): TemplateResult | typeof nothing {
    if (!this._show("show_weather")) return nothing;
    const lang = this._lang;
    const pool = this._pool!;
    const air = this.eid("air_temperature")
      ? this.value("air_temperature")
      : numeric(this.hass, pool.sources.air_temperature);
    const uv = this.value("uv_index");
    const condition = usable(this.hass, pool.sources.weather)?.state;
    const icon = condition ? WEATHER_ICONS[WEATHER_ALIASES[condition] ?? condition] : undefined;
    if (air === null && uv === null && !icon) return nothing;
    const parts: TemplateResult[] = [];
    if (air !== null) parts.push(html`<span>${t(lang, "air")} ${num(lang, air, 1)} °C</span>`);
    if (uv !== null) parts.push(html`<span>${t(lang, "uv")} ${num(lang, uv, uv % 1 ? 1 : 0)}</span>`);
    return html`<div class="weather">
      ${icon
        ? html`<svg viewBox="0 0 24 24" aria-hidden="true"><path d=${icon} /></svg>`
        : nothing}
      ${parts.map((part, index) => (index ? html` <span class="sep">·</span> ${part}` : part))}
    </div>`;
  }

  private _renderPool(): TemplateResult {
    const hass = this.hass;
    const lang = this._lang;
    const pool = this._pool!;
    const waterState = this.entity("water_temperature");
    let water = this.value("water_temperature");
    const stale = waterState?.attributes.stale === true;
    const running = this.on("pump_running");
    // Until the pump has run long enough there may be no validated
    // temperature: the raw probe is shown instead, greyed out.
    let waterRaw = false;
    let waterNote: string | null = null;
    let waterWarn = false;
    const waterWait = this._validIn(pool.settings.temperature_min_run);
    if (water === null) {
      const raw = numeric(hass, pool.sources.water_temperature);
      if (raw !== null) {
        water = raw;
        waterRaw = true;
        waterNote = waterWait ?? t(lang, running === true ? "not_validated" : "no_flow");
      } else {
        waterNote = waterWait;
      }
    } else {
      const age = this._age(waterState?.attributes.measured_at);
      if (waterWait !== null && (stale || (age !== null && age > OLD_READING))) {
        waterNote = waterWait;
      } else if (age !== null && age > OLD_READING) {
        waterNote = this._ago(age);
        waterWarn = stale;
      } else if (stale) {
        waterNote = t(lang, "stale");
        waterWarn = true;
      }
    }
    const doses = { acid: this._dose("acid"), chlorine: this._dose("chlorine") };
    const animation = this._animation();
    this._dosing =
      animation.level !== "off" &&
      PRODUCTS.some((product) => doses[product].kind === "dosing" || doses[product].kind === "no_flow");
    this._animating = this._dosing && !animation.still;
    const [light, mid, deep] = waterColours(water);
    const boostActive = this.on("boost_active") === true;
    const hours = this._boostHours();
    const left = this._boostLeft();
    const pumpText =
      running === true
        ? t(lang, "pump_on")
        : running === false
          ? t(lang, "pump_off")
          : t(lang, "pump_unknown");
    const fan = html`<svg class="fan ${running ? "spin" : ""}" viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm.500-9c4.500 0 4.600 3.600 2.200 4.800-1 .500-1.400 1.600-1.600 2.500.400.200.800.500 1.100.900 3.700-2 7.700-1.200 7.700 2.300 0 4.500-3.600 4.600-4.800 2.200-.500-1-1.600-1.400-2.500-1.600-.200.400-.500.800-.900 1.100 2 3.700 1.200 7.700-2.300 7.700-4.500 0-4.600-3.600-2.200-4.800 1-.500 1.400-1.600 1.600-2.500-.400-.200-.800-.500-1.100-.900-3.700 2-7.700 1.200-7.700-2.300 0-4.500 3.600-4.600 4.800-2.200.500 1 1.600 1.400 2.500 1.600.200-.400.500-.800.900-1.100-2-3.700-1.200-7.700 2.300-7.700z"
      />
    </svg>`;
    return html`<div
      class="pool ${running ? "running" : ""}"
      style="--pw-water-light:${light};--pw-water-mid:${mid};--pw-water-deep:${deep}"
    >
      <svg class="water" viewBox="0 0 400 170" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">
        <defs>
          <linearGradient id="pw-depth" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="var(--pw-water-mid)" />
            <stop offset="1" stop-color="var(--pw-water-deep)" />
          </linearGradient>
          <linearGradient id="pw-sky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="var(--pw-water-light)" stop-opacity="0.05" />
            <stop offset="1" stop-color="var(--pw-water-light)" stop-opacity="0.22" />
          </linearGradient>
          <radialGradient id="pw-glint" cx="0.5" cy="0.5" r="0.5">
            <stop offset="0" stop-color="#fff" stop-opacity="0.55" />
            <stop offset="1" stop-color="#fff" stop-opacity="0" />
          </radialGradient>
        </defs>
        <rect width="400" height="170" fill="url(#pw-sky)" />
        <g class="wave w1"><path d=${WAVES[0]} fill="var(--pw-water-light)" opacity="0.35" /></g>
        <g class="wave w2"><path d=${WAVES[1]} fill="var(--pw-water-mid)" opacity="0.7" /></g>
        <g class="wave w3"><path d=${WAVES[2]} fill="url(#pw-depth)" /></g>
        <g class="caustics">
          <ellipse cx="90" cy="118" rx="60" ry="7" fill="url(#pw-glint)" opacity="0.5" />
          <ellipse cx="250" cy="140" rx="80" ry="8" fill="url(#pw-glint)" opacity="0.35" />
          <ellipse cx="340" cy="104" rx="46" ry="5" fill="url(#pw-glint)" opacity="0.4" />
        </g>
        <g class="jet">
          <rect x="390" y="88" width="14" height="14" rx="4" fill="rgba(255,255,255,0.75)" />
          <rect x="386" y="91" width="6" height="8" rx="2" fill="rgba(255,255,255,0.9)" />
          ${[0, 1, 2].map(
            (i) =>
              svg`<rect class="streak s${i}" x="344" y=${90 + i * 4.5} width="38" height="1.600" rx="0.800" fill="#fff" />`,
          )}
        </g>
        ${PRODUCTS.map((product) => this._renderDoser(product, doses[product], animation.level))}
      </svg>
      <div class="pool-overlay">
        <div class="temps">
          <div class="water-temp ${waterRaw ? "raw" : ""}">
            <span class="big">${num(lang, water, 1)}</span><span class="unit">°C</span>
          </div>
          <div class="on-water">
            <div class="sub">
              ${t(lang, "water")}${waterNote
                ? html` · <span class=${waterWarn ? "warn-text" : "note-text"}>${waterNote}</span>`
                : nothing}
            </div>
            ${this._renderWeather()}
          </div>
        </div>
        <div class="pool-bottom">
          ${PRODUCTS.map((product) => this._renderDetail(product, doses[product]))}
          <div class="pool-actions">
            ${this._pumpAction()
              ? html`<button
                  type="button"
                  class="chip ${running ? "accent" : ""} pump-chip"
                  aria-haspopup="dialog"
                  aria-expanded=${this._pump !== null}
                  @click=${this._togglePump}
                >
                  ${fan}${pumpText}
                </button>`
              : html`<span class="chip ${running ? "accent" : ""} pump-chip">${fan}${pumpText}</span>`}
            ${this._renderSuctionChip()}
            ${PRODUCTS.map((product) => this._renderPill(product, doses[product]))}
            <button
              class="boost ${boostActive ? "active" : ""}"
              @click=${this._toggleBoost}
              ?disabled=${!this.eid(boostActive ? "cancel_boost" : "boost")}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M13 2 4.500 13.500H11L10 22l8.500-11.500H12L13 2z" />
              </svg>
              <span>
                ${boostActive
                  ? t(lang, "boost_cancel")
                  : hours !== null
                    ? t(lang, "boost_start", { hours })
                    : t(lang, "boost")}
                ${boostActive && left
                  ? html`<small>${t(lang, "boost_left", { time: left })}</small>`
                  : nothing}
              </span>
            </button>
          </div>
        </div>
        ${this._renderPumpDialog(pumpText)} ${this._renderSuctionDialog()}
      </div>
    </div>`;
  }

  /** Milliseconds since an ISO time, null when it is not one. */
  private _age(time: unknown): number | null {
    const at = typeof time === "string" ? Date.parse(time) : NaN;
    return Number.isFinite(at) ? Math.max(Date.now() - at, 0) : null;
  }

  /** "26 h ago", or in days from three days on. */
  private _ago(age: number): string {
    const hours = Math.floor(age / HOUR);
    return hours >= 72
      ? t(this._lang, "ago_days", { days: Math.floor(hours / 24) })
      : t(this._lang, "ago_hours", { hours });
  }

  /**
   * "valid in 6 min" while the pump is running but has not yet run the
   * minutes a reading needs; null otherwise.
   */
  private _validIn(needed: number | undefined): string | null {
    if (!needed || this.on("pump_running") !== true) return null;
    const elapsed = this._age(this.entity("pump_running")?.attributes.since);
    if (elapsed === null) return null;
    const left = Math.ceil(needed - elapsed / MINUTE);
    return left > 0 ? t(this._lang, "valid_in", { minutes: left }) : null;
  }

  /**
   * What a product draws in the water. Its nodes stay in the page for as
   * long as the product has a pump: a dose only switches a class, so a state
   * update never rebuilds them or restarts their animation, and with no dose
   * they have no animation at all.
   */
  private _renderDoser(
    product: Product,
    view: DoseView,
    level: DosingAnimation,
  ): TemplateResult | typeof nothing {
    if (level === "off" || !this._hasPump(product)) return nothing;
    const pumping = view.kind === "dosing" || view.kind === "no_flow";
    // Without flow the product stays in the pipe: no trail, no bubbles.
    const inWater = view.kind === "dosing";
    const at = INJECT[product];
    const head = 26;
    return svg`<g class="dosing ${product} ${pumping ? "on" : ""} ${inWater ? "flow" : ""}">
      ${level === "full"
        ? svg`<g class="doser">
            <path class="tube" d="M${at.x} ${head + 8} V${at.y - 9} Q${at.x} ${at.y} ${at.x + 9} ${at.y} H${RETURN_X}" />
            <rect class="trail" x=${RETURN_X - 70} y=${at.y - 1.3} width="70" height="2.600" rx="1.300" />
            ${DROPS.map((i) => svg`<circle class="drop d${i}" cx=${at.x} cy=${head + 10} r="1.600" />`)}
            <circle class="halo" cx=${at.x} cy=${head} r="11" />
            <circle class="head" cx=${at.x} cy=${head} r="8" />
            <g class="rotor" style="transform-origin:${at.x}px ${head}px">
              ${[0, 120, 240].map((angle) => {
                const [rx, ry] = polar(at.x, head, 4.6, angle);
                return svg`<circle class="roller" cx=${rx.toFixed(2)} cy=${ry.toFixed(2)} r="1.900" />`;
              })}
            </g>
          </g>`
        : nothing}
      <g class="bubbles">
        ${BUBBLES.map(
          (i) =>
            svg`<circle class="bubble b${i}" cx=${at.bubbles + ((i * 7) % 16) - 8} cy="104" r=${1.6 + (i % 3) * 0.9} />`,
        )}
      </g>
    </g>`;
  }

  private _toggleBoost(): void {
    if (!this.hass) return;
    const active = this.on("boost_active") === true;
    const entityId = this.eid(active ? "cancel_boost" : "boost");
    if (entityId) {
      this.hass.callService("button", "press", { entity_id: entityId });
    }
  }

  private _renderGauge(probe: "ph" | "orp", product: "acid" | "chlorine"): TemplateResult {
    const lang = this._lang;
    const settings: ProbeSettings | undefined = this._pool?.settings[probe];
    const state = this.entity(probe);
    let value = this.value(probe);
    const decimals = probe === "ph" ? 2 : 0;
    const valid = state?.attributes.valid_now !== false;
    // Without a validated reading the raw probe is shown, greyed out and
    // without judging it against the band; a label says why.
    let raw = false;
    let flag: string | null = null;
    if (value === null || !valid) {
      // With flow for long enough, the reading may still be coming back
      // from the jump some probes give when the pump starts.
      // (The sensor has no value then, but it still says why.)
      const probeId = this.eid(probe);
      const reason = probeId ? this.hass?.states[probeId]?.attributes?.waiting_reason : undefined;
      const wait =
        this._validIn(this._pool?.settings.min_flow_minutes) ??
        (reason === "reading_settling" ? t(lang, "reading_settling") : null);
      if (value === null) {
        const reading = numeric(this.hass, this._pool?.sources[probe]);
        if (reading !== null) {
          value = reading;
          raw = true;
          flag = wait ?? t(lang, this.on("pump_running") === true ? "not_validated" : "no_flow");
        } else {
          flag = wait;
        }
      } else {
        const age = this._age(state?.attributes.measured_at);
        flag = wait ?? (age !== null && age > OLD_READING ? this._ago(age) : null);
      }
    }
    const points = probe === "ph" ? this._history.ph : this._history.orp;
    const cx = 60;
    const cy = 58;
    const r = 46;
    const from = 150;
    const sweep = 240;
    let band: TemplateResult | typeof nothing = nothing;
    let marker: TemplateResult | typeof nothing = nothing;
    let setpointTick: TemplateResult | typeof nothing = nothing;
    let level = "none";
    if (settings) {
      const pad = (settings.alarm_high - settings.alarm_low) * 0.08;
      const lo = settings.alarm_low - pad;
      const hi = settings.alarm_high + pad;
      const angle = (v: number): number =>
        from + (Math.min(Math.max((v - lo) / (hi - lo), 0), 1) * sweep);
      band = svg`<path class="band" d=${arc(cx, cy, r, angle(settings.band_low), angle(settings.band_high))} />`;
      const [sx0, sy0] = polar(cx, cy, r - 8, angle(settings.setpoint));
      const [sx1, sy1] = polar(cx, cy, r + 8, angle(settings.setpoint));
      setpointTick = svg`<line class="setpoint" x1=${sx0} y1=${sy0} x2=${sx1} y2=${sy1} />`;
      if (value !== null) {
        if (!raw) {
          level =
            value < settings.alarm_low || value > settings.alarm_high
              ? "bad"
              : value < settings.band_low || value > settings.band_high
                ? "warn"
                : "ok";
        }
        const [mx, my] = polar(cx, cy, r, angle(value));
        marker = svg`<circle class="marker-glow" cx=${mx} cy=${my} r="9" /><circle class="marker" cx=${mx} cy=${my} r="5" />`;
      }
    }
    // Trend over the last hour.
    let trend: TemplateResult | typeof nothing = nothing;
    if (value !== null && !raw && points.length > 1) {
      const before = valueAt(points, Date.now() - HOUR);
      if (before) {
        const delta = value - before.v;
        const threshold = probe === "ph" ? 0.03 : 5;
        const rotation = delta > threshold ? -40 : delta < -threshold ? 40 : 0;
        const sign = delta > 0 ? "+" : delta < 0 ? "−" : "±";
        trend = html`<span class="trend" title="1 h">
          <svg viewBox="0 0 24 24" style="transform:rotate(${rotation}deg)" aria-hidden="true">
            <path d="M4 12h14m-5-6 6 6-6 6" />
          </svg>
          ${sign}${num(lang, Math.abs(delta), decimals)}
        </span>`;
      }
    }
    let status = this.stateText(`${product}_status`);
    const mixing = this._mixing(product);
    if (mixing) {
      const key = mixing.paused ? "mixing_paused" : mixing.minutes > 0 ? "mixing_wait" : "mixing_settle";
      status = t(lang, key, { time: mixing.time, minutes: mixing.minutes });
    }
    const blocked = this.on(`${product}_blocked`) === true;
    const alarm = this.on(`${probe}_alarm`) === true;
    // The pH is drawn in red: a reading out of its alarm limits says so with
    // an icon too, never with the colour alone.
    const alarmed = alarm || level === "bad";
    // The reading at rest, once settled, is a measurement too (the one the
    // readings with flow are corrected to): it is not greyed out.
    const rested = state?.attributes.phase === "resting_settled" && state?.attributes.estimated === false;
    return html`<div class="panel gauge ${product} ${level} ${valid || rested ? "" : "invalid"} ${raw ? "raw" : ""}">
      <div class="gauge-top">
        <span class="gauge-name">
          <span class="label">${t(lang, probe)}</span>${alarmed ? this._alarmIcon() : nothing}
        </span>
        ${flag ? html`<span class="flag">${flag}</span>` : trend}
      </div>
      <svg class="dial" viewBox="0 0 120 92" aria-hidden="true">
        <path class="track" d=${arc(cx, cy, r, from, from + sweep)} />
        ${band}${setpointTick}${marker}
        <text class="reading" x=${cx} y=${cy + 6} text-anchor="middle">${num(lang, value, decimals)}</text>
        <text class="reading-unit" x=${cx} y=${cy + 22} text-anchor="middle">
          ${probe === "orp" ? "mV" : settings ? `${t(lang, "setpoint")} ${num(lang, settings.setpoint, 1)}` : ""}
        </text>
      </svg>
      ${raw ? nothing : this._renderCorrection(probe)}
      ${this._show("show_sparklines") ? this._renderSparkline(points, settings) : nothing}
      <div class="gauge-status ${blocked || alarm ? "bad-text" : ""}">
        ${blocked || alarm ? this._alarmIcon() : html`<span class="swatch ${product}"></span>`}
        <span class=${mixing && !blocked ? "wrap" : "ellipsis"}
          >${t(lang, product)}: ${blocked ? t(lang, "blocked") : (status ?? "—")}</span
        >
      </div>
      ${this._renderManual(product)}
    </div>`;
  }

  /** A number with its sign: what is added to or taken off a reading. */
  private _signed(value: number, decimals: number): string {
    const sign = value > 0 ? "+" : value < 0 ? "−" : "±";
    return `${sign}${num(this._lang, Math.abs(value), decimals)}`;
  }

  /**
   * Under the dial, in small: what the probe reads and what is taken off it
   * because the pump runs ("probe 7.38 · correction −0.52"), or that the
   * value is an estimate held from before a start or a stop of the pump.
   * Nothing when the integration does not correct that probe.
   */
  private _renderCorrection(probe: "ph" | "orp"): TemplateResult | typeof nothing {
    const attrs = this.entity(probe)?.attributes;
    if (!attrs || !attrs.offset_mode || attrs.offset_mode === "off") return nothing;
    const lang = this._lang;
    const decimals = probe === "ph" ? 2 : 0;
    const reading = typeof attrs.raw === "number" ? attrs.raw : null;
    const offset = Number(attrs.flow_offset) || 0;
    const estimated = attrs.estimated === true;
    const parts: string[] = [];
    if (estimated) {
      const reason = attrs.estimated_reason;
      if (reason === "pump_started" || reason === "pump_stopped") {
        parts.push(t(lang, reason === "pump_started" ? "pump_just_started" : "pump_just_stopped"));
      }
    }
    if (reading !== null) {
      parts.push(t(lang, "probe_reads", { value: num(lang, reading, decimals) }));
    }
    if (!estimated) {
      if (attrs.offset_problem) {
        parts.push(t(lang, "correction_not_applied"));
      } else if (attrs.phase === "running_settled" && offset !== 0) {
        parts.push(t(lang, "correction", { value: this._signed(-offset, decimals) }));
      } else if (attrs.phase === "resting_settled") {
        parts.push(t(lang, "at_rest"));
      }
    }
    if (!estimated && !parts.length) return nothing;
    return html`<div class="correction ${estimated ? "estimated" : ""}" data-probe=${probe}>
      ${estimated ? html`<b class="estimate">${t(lang, "estimated")}</b>` : nothing}
      <span>${parts.join(" · ")}</span>
    </div>`;
  }

  /** "· pump offset +0.52 (automatic, 5 samples, spread 0.01, last 25 Dec)". */
  private _offsetText(probe: "ph" | "orp"): TemplateResult | typeof nothing {
    const attrs = this.entity(probe)?.attributes;
    const mode = attrs?.offset_mode;
    if (!attrs || !mode || mode === "off") return nothing;
    const lang = this._lang;
    const decimals = probe === "ph" ? 2 : 0;
    const details: string[] = [t(lang, mode === "manual" ? "offset_manual" : "offset_auto")];
    const samples = Number(attrs.offset_samples) || 0;
    const byKit = typeof attrs.offset_kit === "number" ? attrs.offset_kit : null;
    if (attrs.offset_source === "kit") {
      details.push(t(lang, "offset_from_kit", { count: Number(attrs.offset_kit_days) || 0 }));
    } else if (byKit !== null) {
      // A fixed offset is never changed by the tests: what they would give.
      details.push(t(lang, "offset_kit_would", { value: this._signed(byKit, decimals) }));
    }
    if (mode === "auto" && attrs.offset_source !== "kit") {
      details.push(t(lang, samples === 1 ? "offset_sample" : "offset_samples", { count: samples }));
      if (typeof attrs.offset_spread === "number" && samples > 1) {
        details.push(t(lang, "offset_spread", { value: num(lang, attrs.offset_spread, decimals) }));
      }
      const last = typeof attrs.offset_learned_at === "string" ? new Date(attrs.offset_learned_at) : null;
      if (last && !Number.isNaN(last.getTime())) {
        details.push(
          t(lang, "offset_last", {
            date: last.toLocaleDateString(lang === "es" ? "es-ES" : "en-GB", { day: "numeric", month: "short" }),
          }),
        );
      }
    }
    const value = this._signed(Number(attrs.flow_offset) || 0, decimals);
    const unit = probe === "orp" ? " mV" : "";
    const text = `${t(lang, "pump_offset", { value: `${value}${unit}` })} (${details.join(", ")})`;
    return attrs.offset_problem
      ? html`<span class="warn-text" data-offset=${probe}> · ${text} · ${t(lang, "correction_not_applied")}</span>`
      : html`<span class="muted" data-offset=${probe}> · ${text}</span>`;
  }

  /**
   * A product dosed by hand (no peristaltic pump): what to pour, from the
   * suggestion of the integration (an older one has none for chlorine, and
   * nothing is said while it is unknown), and a small form to log what was
   * poured.
   */
  private _renderManual(product: Product): TemplateResult | typeof nothing {
    if (this._hasPump(product)) return nothing;
    const lang = this._lang;
    const name = t(lang, product).toLowerCase();
    const suggestion = this.entity(`${product}_suggested_dose`);
    const unit =
      (suggestion?.attributes.unit ?? suggestion?.attributes.unit_of_measurement) === "g" ? "g" : "mL";
    const amount = this.value(`${product}_suggested_dose`);
    const half = Number(suggestion?.attributes.add_now);
    let advice: TemplateResult | typeof nothing = nothing;
    if (amount !== null && amount > 0) {
      advice = html`<div class="suggest" title=${suggestion?.attributes.safety_note || ""}>
        <b>${t(lang, "suggest_add", { amount: this._amount(amount, unit, 500), product: name })}</b>
        ${Number.isFinite(half) && half > 0
          ? html`<small>${t(lang, "suggest_half", { amount: this._amount(half, unit, 500) })}</small>`
          : nothing}
      </div>`;
    } else if (amount !== null) {
      advice = html`<div class="suggest"><small>${t(lang, "suggest_none", { product: name })}</small></div>`;
    }
    const open = this._logging === product;
    return html`<div class="manual ${product}">
      ${advice}
      ${open
        ? html`<form class="log" @submit=${(event: Event) => this._submitLog(event, product)}>
            <label>
              <span class="muted">${t(lang, "log_volume")}</span>
              <input
                type="number"
                inputmode="decimal"
                min="0"
                step="any"
                required
                .value=${this._logValue}
                @input=${(event: Event) => (this._logValue = (event.target as HTMLInputElement).value)}
              />
              <span class="muted">${unit}</span>
            </label>
            <button type="submit" class="small-button primary">${t(lang, "log_confirm")}</button>
            <button type="button" class="small-button" @click=${() => (this._logging = null)}>
              ${t(lang, "log_cancel")}
            </button>
            ${this._logError ? html`<span class="bad-text small">${t(lang, "log_failed")}</span>` : nothing}
          </form>`
        : html`<button
            class="small-button"
            @click=${() => this._openLog(product, amount !== null && amount > 0 ? amount : null)}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z" /></svg>
            ${t(lang, "log_dose")}
          </button>`}
    </div>`;
  }

  private _openLog(product: Product, suggested: number | null): void {
    this._logging = product;
    this._logError = false;
    this._logValue = suggested !== null ? String(Math.round(suggested)) : "";
  }

  private _submitLog(event: Event, product: Product): void {
    event.preventDefault();
    const volume = Number(this._logValue.replace(",", "."));
    if (!this.hass || !this._pool || !Number.isFinite(volume) || volume <= 0) return;
    this._logError = false;
    this.hass
      .callService("poolwise", "log_manual_dose", {
        config_entry_id: this._pool.entry_id,
        product,
        volume,
      })
      .then(() => {
        if (this._logging === product) this._logging = null;
      })
      .catch(() => {
        this._logError = true;
      });
  }

  private _renderSparkline(points: Point[], settings?: ProbeSettings): TemplateResult {
    const width = 200;
    const height = 34;
    if (points.length < 2) {
      return html`<svg class="spark" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none"></svg>`;
    }
    const end = Date.now();
    const start = end - 24 * HOUR;
    let lo = Math.min(...points.map((p) => p.v));
    let hi = Math.max(...points.map((p) => p.v));
    if (settings) {
      lo = Math.min(lo, settings.band_low);
      hi = Math.max(hi, settings.band_high);
    }
    const margin = (hi - lo) * 0.12 || 1;
    lo -= margin;
    hi += margin;
    const x = (time: number): number => ((time - start) / (end - start)) * width;
    const y = (v: number): number => height - ((v - lo) / (hi - lo)) * height;
    const line = points
      .map((p, i) => `${i ? "L" : "M"}${x(p.t).toFixed(1)} ${y(p.v).toFixed(1)}`)
      .join(" ");
    const area = `${line} L${x(points[points.length - 1].t).toFixed(1)} ${height} L${x(points[0].t).toFixed(1)} ${height} Z`;
    return html`<svg class="spark" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true">
      ${settings
        ? svg`<rect class="spark-band" x="0" width=${width} y=${y(settings.band_high)} height=${Math.max(y(settings.band_low) - y(settings.band_high), 0)} />`
        : nothing}
      <path class="spark-area" d=${area} />
      <path class="spark-line" d=${line} />
    </svg>`;
  }

  private _planSlots(): PlanSlot[] {
    const plan = usable(this.hass, this._pool?.sources.plan)?.attributes.plan;
    if (!Array.isArray(plan)) return [];
    const slots: PlanSlot[] = [];
    for (const slot of plan) {
      const start = Date.parse(slot?.start);
      const hours = Number(slot?.hours);
      if (!Number.isFinite(start) || !Number.isFinite(hours) || hours <= 0) continue;
      slots.push({ start, end: start + hours * HOUR, grid: slot.grid === true });
    }
    return slots;
  }

  private _renderTimeline(): TemplateResult {
    const lang = this._lang;
    const pool = this._pool!;
    const now = Date.now();
    const startHours = hoursOf(pool.settings.day_start, 0);
    const start = dayStart(now, startHours);
    const end = start + 24 * HOUR;
    const pct = (time: number): number =>
      Math.min(Math.max(((time - start) / (end - start)) * 100, 0), 100);
    const filtered = this.value("filtered_hours_today");
    const guaranteed = this.value("guaranteed_hours");
    const maximum = this.value("maximum_hours");
    const deadlineState = this.entity("filtration_deadline")?.state;
    let deadline = deadlineState ? Date.parse(deadlineState) : NaN;
    if (!Number.isFinite(deadline)) {
      deadline = start + ((hoursOf(pool.settings.deadline, 17) - startHours + 24) % 24) * HOUR;
    }
    const running = this.on("pump_running") === true;
    const done: Span[] = this._history.pump
      .map((span) => ({
        start: Math.max(span.start, start),
        // The span still open when the history was read goes on until now.
        end: Math.min(span.end >= this._history.at && running ? now : span.end, now),
      }))
      .filter((span) => span.end > span.start);
    const slots = this._planSlots().filter((slot) => slot.end > now && slot.start < end);
    const pending = Math.max((guaranteed ?? 0) - (filtered ?? 0), 0);
    // Without a plan, the pending hours are drawn right before the deadline.
    let pendingSpan: Span | null = null;
    if (!slots.length && pending > 0.05) {
      const from = Math.max(now, Math.min(deadline, end) - pending * HOUR);
      pendingSpan = { start: from, end: Math.min(from + pending * HOUR, end) };
    }
    const bar = (span: Span, cls: string): TemplateResult =>
      svg`<rect class=${cls} x=${pct(span.start) * 10} y="0" width=${Math.max((pct(span.end) - pct(span.start)) * 10, 1.500)} height="30" rx="2" />`;
    const ticks = [0, 6, 12, 18, 24];
    const hasSolar = slots.some((slot) => !slot.grid);
    const hasGrid = slots.some((slot) => slot.grid);
    return html`<div class="panel timeline">
      <div class="row-head">
        <span class="label">${t(lang, "filtration")}</span>
        <span class="hours">
          <b>${t(lang, "hours_of", { done: num(lang, filtered, 1), target: num(lang, guaranteed, 1) })}</b>
          ${maximum !== null
            ? html`<span class="muted"> · ${t(lang, "hours_max", { max: num(lang, maximum, 1) })}</span>`
            : nothing}
        </span>
      </div>
      <div class="bar-wrap">
        <svg class="bar" viewBox="0 0 1000 30" preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <pattern id="pw-hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="4" height="8" fill="currentColor" />
            </pattern>
          </defs>
          <rect class="bar-track" x="0" y="0" width="1000" height="30" rx="6" />
          ${slots.map((slot) => bar(slot, slot.grid ? "slot grid" : "slot solar"))}
          ${pendingSpan ? bar(pendingSpan, "slot pending") : nothing}
          ${done.map((span) => bar(span, "slot done"))}
        </svg>
        ${deadline >= start && deadline <= end
          ? html`<div class="mark deadline" style="left:${pct(deadline)}%" title=${t(lang, "deadline")}>
              <span></span>
            </div>`
          : nothing}
        <div class="mark now" style="left:${pct(now)}%"><span></span></div>
      </div>
      <div class="ticks">
        ${ticks.map((tick) => {
          const hour = (Math.round(startHours) + tick) % 24;
          return html`<span style="left:${(tick / 24) * 100}%">${String(hour).padStart(2, "0")}</span>`;
        })}
      </div>
      <div class="legend">
        <span><i class="key done"></i>${t(lang, "done")}</span>
        ${hasSolar ? html`<span><i class="key solar"></i>${t(lang, "solar")}</span>` : nothing}
        ${hasGrid ? html`<span><i class="key grid"></i>${t(lang, "grid")}</span>` : nothing}
        ${pendingSpan ? html`<span><i class="key pending"></i>${t(lang, "pending")}</span>` : nothing}
        <span><i class="key deadline"></i>${t(lang, "deadline")}
          ${new Date(deadline).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</span>
      </div>
      ${this._renderWhy()}
    </div>`;
  }

  /**
   * Why today has the hours it has, in one line; in the manual mode, the
   * hours forced and until when. An older integration says neither.
   */
  private _renderWhy(): TemplateResult | typeof nothing {
    const lang = this._lang;
    const attributes = this.entity("guaranteed_hours")?.attributes ?? {};
    if (attributes.mode === "manual") {
      const forced = Number(attributes.forced_hours);
      const value = Number.isFinite(forced) ? forced : (this.value("guaranteed_hours") ?? 0);
      const hours = num(lang, value, Number.isInteger(value) ? 0 : 1);
      const until = typeof attributes.forced_until === "string" ? Date.parse(attributes.forced_until) : NaN;
      const text = Number.isFinite(until)
        ? t(lang, "manual_until", {
            hours,
            date: new Date(until).toLocaleString(lang, {
              day: "numeric",
              month: "short",
              hour: "2-digit",
              minute: "2-digit",
            }),
          })
        : t(lang, "manual_until_changed", { hours });
      return html`<div class="why forced">
        <span class="manual-chip">${t(lang, "manual_mode")}</span><span>${text}</span>
      </div>`;
    }
    const summary = typeof attributes.summary === "string" ? attributes.summary : "";
    return summary ? html`<div class="why"><span>${summary}</span></div>` : nothing;
  }

  private _renderBottles(): TemplateResult | typeof nothing {
    const shown = PRODUCTS.filter((product) => this._hasBottle(product));
    if (!shown.length) return nothing;
    return html`<div class="bottles ${shown.length === 1 ? "single" : ""}">
        ${shown.map((product) => this._renderBottle(product))}
      </div>
      ${this._renderPrimeDialog()}`;
  }

  /** Whether the integration can prime the pump of a product (0.8.14 on). */
  private _canPrime(product: Product): boolean {
    const dose = this.entity(`${product}_dose`);
    return this._hasPump(product) && dose !== undefined && "priming" in dose.attributes;
  }

  private _openPrime(product: Product): void {
    this._primeError = null;
    this._prime = this._prime === product ? null : product;
  }

  /** The outlet is in a container, says the user: the pump may turn. */
  private _confirmPrime(): void {
    const product = this._prime;
    if (!this.hass || !product) return;
    this._primeError = null;
    Promise.resolve(this.hass.callService("poolwise", "prime", { product, confirm: true }))
      .then(() => {
        if (this._prime === product) this._prime = null;
      })
      .catch((error: { message?: string } | null) => {
        this._primeError = error?.message || t(this._lang, "pump_failed");
      });
  }

  private _stopPrime(): void {
    if (!this.hass) return;
    Promise.resolve(this.hass.callService("poolwise", "cancel_prime", {})).catch(() => undefined);
  }

  /** Asks where the outlet is before a pump is primed. */
  private _renderPrimeDialog(): TemplateResult | typeof nothing {
    const product = this._prime;
    if (!product || !this._canPrime(product)) return nothing;
    const lang = this._lang;
    const prime = this._pool?.settings.prime;
    const name = t(lang, product).toLowerCase();
    return html`<div class="panel prime-dialog ${product}" role="dialog" aria-label=${t(lang, "prime_question", { product: name })}>
      <b>${t(lang, "prime_question", { product: name })}</b>
      <p>${t(lang, "prime_outlet")}</p>
      <p class="muted">
        ${prime
          ? t(lang, "prime_limits", {
              volume: num(lang, prime.volume_ml, 0),
              minutes: num(lang, prime.max_minutes, 0),
            })
          : nothing}
        ${t(lang, "prime_not_a_dose")}
      </p>
      ${this._primeError
        ? html`<p class="bad-text prime-failed">${this._alarmIcon()}${this._primeError}</p>`
        : nothing}
      <span class="task-actions">
        <button type="button" class="task-button" @click=${() => (this._prime = null)}>
          ${t(lang, "pump_back")}
        </button>
        <button type="button" class="task-button prime-confirm" @click=${this._confirmPrime}>
          ${t(lang, "prime_confirm")}
        </button>
      </span>
    </div>`;
  }

  private _renderBottle(product: "acid" | "chlorine"): TemplateResult {
    const lang = this._lang;
    const percent = this.value(`${product}_remaining_percent`);
    const remaining = this.value(`${product}_remaining`);
    const days = this.value(`${product}_days_remaining`);
    const low = this.on(`${product}_bottle_low`) === true;
    const empty = percent !== null && percent <= 0;
    const level = Math.min(Math.max(percent ?? 0, 0), 100);
    // The liquid is a fixed shape scaled from the bottom: a new level is a
    // transform, which the browser animates without laying anything out.
    const fill = (level / 100) * 40 + 4;
    const today = this.value(`${product}_dosed_today`);
    // An older integration has neither the weight nor the unconfirmed doses.
    const attributes = this.entity(`${product}_remaining`)?.attributes ?? {};
    const weight =
      typeof attributes.remaining_kg === "number" && Number.isFinite(attributes.remaining_kg)
        ? attributes.remaining_kg
        : null;
    const unconfirmed = Number(attributes.unconfirmed_ml);
    const dose = this.entity(`${product}_dose`);
    const priming = dose?.state === "priming" ? (dose.attributes.priming ?? {}) : null;
    return html`<div class="panel bottle ${product} ${low ? "low" : ""}">
      <svg viewBox="0 0 34 56" aria-hidden="true">
        <defs>
          <clipPath id="pw-bottle-${product}">
            <path d="M11 2h12v6l5 6v34a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V14l5-6z" />
          </clipPath>
        </defs>
        <g clip-path="url(#pw-bottle-${product})">
          <rect class="bottle-bg" x="0" y="0" width="34" height="56" />
          <rect class="bottle-fill" x="0" y="12" width="34" height="44" style="transform:scaleY(${(fill / 44).toFixed(4)})" />
        </g>
        <path class="bottle-outline" d="M11 2h12v6l5 6v34a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V14l5-6z" />
      </svg>
      <div class="bottle-text">
        <span class="label">${t(lang, product)}</span>
        <span class="bottle-level">
          ${num(lang, percent, 0)}<small> %</small>
          ${low
            ? html`<span class="chip ${empty ? "bad" : "warn"} tiny">${t(lang, empty ? "empty" : "low")}</span>`
            : nothing}
        </span>
        <span class="muted small">
          ${remaining !== null ? html`${num(lang, remaining / 1000, 1)} L` : "—"}
          ${weight !== null ? html` · ${num(lang, weight, 1)} kg` : nothing}
          ${days !== null
            ? html` · <span class="nowrap">${t(lang, "days_left", { days: num(lang, days, 0) })}</span>`
            : nothing}
        </span>
        ${today !== null && today > 0
          ? html`<span class="muted small">+${num(lang, today, 0)} mL</span>`
          : nothing}
        ${Number.isFinite(unconfirmed) && unconfirmed > 0
          ? html`<span class="unconfirmed bad-text small">
              ${this._alarmIcon()}${t(lang, "bottle_unconfirmed", { amount: this._amount(unconfirmed) })}
            </span>`
          : nothing}
        ${priming
          ? html`<span class="prime-row small">
              <span class="priming-text">
                ${t(lang, "prime_running", {
                  done: num(lang, Number(priming.volume_ml) || 0, 0),
                  target: num(lang, Number(priming.target_ml) || 0, 0),
                })}
              </span>
              <button type="button" class="task-button prime-button" @click=${this._stopPrime}>
                ${t(lang, "prime_stop")}
              </button>
            </span>`
          : this._canPrime(product)
            ? html`<span class="prime-row small">
                <button
                  type="button"
                  class="task-button prime-button"
                  aria-expanded=${this._prime === product ? "true" : "false"}
                  @click=${() => this._openPrime(product)}
                >
                  ${t(lang, "prime")}
                </button>
              </span>`
            : nothing}
      </div>
    </div>`;
  }

  private _renderProbes(): TemplateResult | typeof nothing {
    const lang = this._lang;
    const probes = (["ph", "orp"] as const).filter(
      (probe) => this.eid(`${probe}_confidence`) || this.eid(`${probe}_calibration_due`),
    );
    const model = this.entity("model_confidence")?.state ?? null;
    const modelKey =
      model === "high"
        ? "confidence_high"
        : model === "medium"
          ? "confidence_medium"
          : model === "low"
            ? "confidence_low"
            : model === "learning"
              ? "model_learning"
              : null;
    if (!probes.length && modelKey === null) return nothing;
    const kit = probes.length > 0 && Boolean(this._pool?.kit_photo);
    return html`<div class="panel probes">
      ${probes.map((probe) => {
        const confidence = this.entity(`${probe}_confidence`)?.state;
        const due = this.value(`${probe}_calibration_due`);
        const life = this.value(`${probe}_probe_life`);
        const cls = confidence === "high" ? "ok" : confidence === "medium" ? "warn" : confidence === "low" ? "bad" : "";
        const key =
          confidence === "high"
            ? "confidence_high"
            : confidence === "medium"
              ? "confidence_medium"
              : confidence === "low"
                ? "confidence_low"
                : null;
        return html`<div class="probe">
          <span class="chip ${cls}"><span class="dot"></span>${t(lang, probe === "ph" ? "probe_ph" : "probe_orp")}</span>
          <span class="probe-text">
            ${key ? t(lang, key) : "—"}
            ${due !== null
              ? html`<span class="muted">
                  ·
                  ${due >= 0
                    ? t(lang, "recalibrate_in", { days: num(lang, due, 0) })
                    : html`<span class="warn-text">${t(lang, "recalibrate_overdue", { days: num(lang, -due, 0) })}</span>`}
                </span>`
              : nothing}
            ${life !== null
              ? html`<span class="muted"> · ${t(lang, "life_left", { percent: num(lang, life, 0) })}</span>`
              : nothing}
            ${this._healthText(probe)}${this._offsetText(probe)}
          </span>
        </div>`;
      })}
      ${modelKey !== null
        ? html`<div class="probe">
            <span class="chip accent"><span class="dot"></span>${t(lang, "model")}</span>
            <span class="probe-text">${t(lang, modelKey)}</span>
          </div>`
        : nothing}
      ${probes.length > 0
        ? html`<div class="probe kit-row">
            ${kit ? this._renderKitButton() : nothing}${this._renderManualButton()}
          </div>`
        : nothing}
    </div>`;
  }

  /** "· in good shape", "· worn" or "· new, being validated". */
  private _healthText(probe: "ph" | "orp"): TemplateResult | typeof nothing {
    const health = this.entity(`${probe}_health`);
    if (!health) return nothing;
    const lang = this._lang;
    if (health.attributes.validating) {
      return html`<span class="muted"> · ${t(lang, "validating")}</span>`;
    }
    const state = health.state;
    if (state === "good" || state === "fair") {
      return html`<span class="muted"> · ${t(lang, state === "good" ? "health_good" : "health_fair")}</span>`;
    }
    if (state === "worn") {
      // Acknowledged: the probe is kept, and nothing asks to replace it
      // unless a later check says so again.
      return health.attributes.replace === false
        ? html`<span class="muted"> · ${t(lang, "health_worn_kept")}</span>`
        : html`<span class="warn-text"> · ${t(lang, "health_worn")}</span>`;
    }
    return nothing;
  }

  /**
   * What PoolWise needs the user to do, with a button to say it is done, and
   * the step of the calibration assistant while it runs.
   */
  private _renderTasks(): TemplateResult | typeof nothing {
    const lang = this._lang;
    const assistant = this.entity("calibration_assistant");
    const running =
      assistant && ["prepare", "settling", "slow", "rinse"].includes(assistant.state);
    const tasks: Array<Record<string, any>> = Array.isArray(
      this.entity("open_tasks")?.attributes.tasks,
    )
      ? this.entity("open_tasks")!.attributes.tasks
      : [];
    const cleaning = this._cleaning();
    if (!running && !tasks.length && !cleaning) return nothing;
    const list = this.eid("tasks");
    const reading = assistant?.attributes.reading;
    return html`<div class="panel probes tasks">
      ${cleaning ? this._renderCleaning(cleaning) : nothing}
      ${running
        ? html`<div class="probe care-row">
            <span class="chip accent"><span class="dot"></span>${t(lang, "calib_title")}</span>
            <span class="probe-text">
              ${assistant!.attributes.instructions ?? ""}
              ${typeof reading === "number"
                ? html`<span class="muted"> · ${t(lang, "calib_reading", { value: num(lang, reading, assistant!.attributes.probe === "ph" ? 2 : 0) })}</span>`
                : nothing}
              <span class="task-actions">
                ${assistant!.state === "slow" && this.eid("calibration_wait")
                  ? html`<button class="task-button" @click=${() => this._press("calibration_wait")}>
                      ${t(lang, "calib_wait")}
                    </button>`
                  : nothing}
                ${assistant!.state !== "settling"
                  ? html`<button class="task-button" @click=${() => this._press("calibration_next")}>
                      ${t(lang, assistant!.state === "slow" ? "calib_anyway" : "calib_next")}
                    </button>`
                  : nothing}
                <button class="task-button" @click=${() => this._press("calibration_cancel")}>
                  ${t(lang, "calib_cancel")}
                </button>
              </span>
            </span>
          </div>`
        : nothing}
      ${tasks.length
        ? html`<div class="tasks-title">${t(lang, "tasks_title")}</div>
            ${tasks.map(
              (task) => html`<div class="probe care-row task">
                <span class="task-mark"><span class="dot"></span></span>
                <span class="probe-text task-body">
                  <span class="task-title">${task.title}</span>
                  ${this._taskDescription(task)
                    ? html`<span class="task-description">${this._taskDescription(task)}</span>`
                    : nothing}
                  ${task.kind === "filter_question"
                    ? html`<span class="task-actions">
                        ${(["filter_washed", "basket_only", "no"] as const).map(
                          (answer) => html`<button
                            class="task-button filter-answer"
                            @click=${() => this._answerFilter(answer)}
                          >
                            ${t(lang, FILTER_ANSWER_LABELS[answer])}
                          </button>`,
                        )}
                      </span>`
                    : list || this._measureTask(task) || this._taskStarts(task, cleaning).length
                    ? html`<span class="task-actions">
                        ${this._kitTask(task) ? this._renderKitButton() : nothing}
                        ${this._measureTask(task) ? this._renderManualButton() : nothing}
                        ${this._taskStarts(task, cleaning).map(
                          (key) => html`<button class="task-button" @click=${() => this._press(key)}>
                            ${t(lang, key)}
                          </button>`,
                        )}
                        ${list
                          ? html`<button class="task-button" @click=${() => this._taskDone(list, task.uid)}>
                              ${t(lang, TASK_DONE_LABELS[task.kind] ?? "task_done")}
                            </button>`
                          : nothing}
                        ${task.kind === "confirm_mud"
                          ? html`<button class="task-button" @click=${() => this._mudRain(false)}>
                              ${t(lang, "mud_no")}
                            </button>`
                          : nothing}
                      </span>`
                    : nothing}
                </span>
              </div>`,
            )}`
        : nothing}
    </div>`;
  }

  /**
   * The description of a task without what its title already says: a first
   * line that repeats the title is left out.
   */
  private _taskDescription(task: Record<string, any>): string {
    const plain = (text: string) =>
      text
        .replace(/^\d+\.\s*/, "")
        .replace(/[\s.]+$/, "")
        .replace(/\s+/g, " ")
        .trim()
        .toLowerCase();
    const title = plain(String(task.title ?? ""));
    const lines = String(task.description ?? "").split("\n");
    while (lines.length && (!lines[0].trim() || plain(lines[0]) === title)) lines.shift();
    return lines.join("\n");
  }

  /** The cleaning mode while a cleaning is under way. */
  private _cleaning(): HassEntity | undefined {
    const assistant = this.entity("cleaning_assistant");
    return assistant && !["idle", "done", "cancelled"].includes(assistant.state) ? assistant : undefined;
  }

  /** The step of the cleaning mode, with what to do and its buttons. */
  private _renderCleaning(assistant: HassEntity): TemplateResult {
    const lang = this._lang;
    const attributes = assistant.attributes;
    const vacuuming = assistant.state === "vacuuming";
    const vacuum = attributes.mode === "vacuum" || attributes.mode === "vacuum_to_waste";
    return html`<div class="probe care-row cleaning">
      <span class="chip accent"><span class="dot"></span>${t(lang, "cleaning_title")}</span>
      <span class="probe-text">
        <span class="task-description">${attributes.instructions ?? ""}</span>
        ${attributes.step && attributes.steps
          ? html`<span class="muted">
              ${t(lang, "cleaning_step", { step: attributes.step, steps: attributes.steps })}
            </span>`
          : nothing}
        <span class="task-actions">
          ${attributes.waiting || vacuuming
            ? html`<button class="task-button" @click=${() => this._press("cleaning_next")}>
                ${t(lang, vacuuming ? "cleaning_more_time" : "cleaning_next")}
              </button>`
            : nothing}
          <button class="task-button" @click=${() => this._press("cleaning_stop")}>
            ${t(lang, "cleaning_stop")}
          </button>
          ${vacuum
            ? html`<button class="task-button" @click=${() => this._press("cleaning_floor_clean")}>
                ${t(lang, "cleaning_floor_clean")}
              </button>`
            : nothing}
        </span>
      </span>
    </div>`;
  }

  /** The buttons that start the guided cleaning a task asks for. */
  private _taskStarts(task: Record<string, any>, cleaning: HassEntity | undefined): TextKey[] {
    if (cleaning) return [];
    const keys = TASK_STARTS[task.kind] ?? [];
    return keys.filter((key) => this.eid(key));
  }

  /** Tell PoolWise whether it rained mud. */
  private _mudRain(happened: boolean): void {
    if (!this.hass || !this._pool) return;
    Promise.resolve(
      this.hass.callService("poolwise", "report_mud_rain", {
        config_entry_id: this._pool.entry_id,
        happened,
      }),
    ).catch(() => undefined);
  }

  /** Whether a task is done by measuring with the kit and logging what it says. */
  private _measureTask(task: Record<string, any>): boolean {
    return task.kind === "measure_kit" || task.kind === "check_standard";
  }

  /** Whether a task is done by measuring with the kit: its photo will do. */
  private _kitTask(task: Record<string, any>): boolean {
    return Boolean(this._pool?.kit_photo) && this._measureTask(task);
  }

  /**
   * Open the logging of a test (from a photo or by hand), or close it. A
   * photo that was read and not logged is told about: nothing was saved.
   */
  private _toggleKit(mode: "photo" | "manual"): void {
    const open = this.renderRoot.querySelector("poolwise-kit-photo") as { unsaved?: boolean } | null;
    if (this._kit && open?.unsaved) this._tell("kit_unsaved");
    else if (!this._kit) this._tell(null);
    this._kit = this._kit === mode ? "" : mode;
  }

  /** Show a notice for a while, or clear it. */
  private _tell(key: TextKey | null, values?: Record<string, string | number>): void {
    window.clearTimeout(this._noticeTimer);
    this._notice = key ? { key, values } : null;
    if (key) this._noticeTimer = window.setTimeout(() => (this._notice = null), NOTICE_SHOWN);
  }

  private _renderNotice(): TemplateResult | typeof nothing {
    const notice = this._notice;
    if (!notice) return nothing;
    return html`<div class="panel notice" role="alert">
      <span class="notice-text">${t(this._lang, notice.key, notice.values ?? {})}</span>
      <button class="task-button notice-close" aria-label=${t(this._lang, "notice_dismiss")} @click=${() => this._tell(null)}>
        ×
      </button>
    </div>`;
  }

  /** The button that opens the logging of the values read on the kit. */
  private _renderManualButton(): TemplateResult {
    return html`<button
      class="task-button manual-button"
      aria-expanded=${this._kit === "manual" ? "true" : "false"}
      @click=${() => this._toggleKit("manual")}
    >
      ${t(this._lang, "task_log_manual")}
    </button>`;
  }

  /** Say what made the power of the pump come back up after a stop. */
  private _answerFilter(answer: string): void {
    if (!this.hass || !this._pool) return;
    Promise.resolve(
      this.hass.callService("poolwise", "answer_filter_question", {
        config_entry_id: this._pool.entry_id,
        answer,
      }),
    ).catch(() => undefined);
  }

  /** The button that opens the reading of the kit from a photo. */
  private _renderKitButton(): TemplateResult {
    return html`<button
      class="task-button kit-button"
      aria-expanded=${this._kit === "photo" ? "true" : "false"}
      @click=${() => this._toggleKit("photo")}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M9 3 7.2 5H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3.2L15 3H9zm3 5a5 5 0 1 1 0 10 5 5 0 0 1 0-10zm0 2a3 3 0 1 0 0 6 3 3 0 0 0 0-6z"
        />
      </svg>
      ${t(this._lang, "kit_button")}
    </button>`;
  }

  /** The photo of the test kit being read, once its button is pressed. */
  private _renderKitPhoto(): TemplateResult | typeof nothing {
    if (!this._kit || !this._pool) return nothing;
    if (this._kit === "photo" && !this._pool.kit_photo) return nothing;
    const tasks: Array<Record<string, any>> = this.entity("open_tasks")?.attributes.tasks ?? [];
    return html`<poolwise-kit-photo
      .hass=${this.hass}
      .entryId=${this._pool.entry_id}
      .language=${this._lang}
      .mode=${this._kit}
      .task=${Array.isArray(tasks) && tasks.some((task) => this._measureTask(task))}
      @kit-closed=${(event: CustomEvent) => {
        this._kit = "";
        this._tell(event.detail?.unsaved ? "kit_unsaved" : null);
      }}
    ></poolwise-kit-photo>`;
  }

  /** Press one of the buttons of PoolWise by its key. */
  private _press(key: string): void {
    const entityId = this.eid(key);
    if (!this.hass || !entityId) return;
    Promise.resolve(this.hass.callService("button", "press", { entity_id: entityId })).catch(
      () => undefined,
    );
  }

  /** Tell PoolWise a task is done, through its to-do list. */
  private _taskDone(list: string, uid: string): void {
    if (!this.hass) return;
    Promise.resolve(
      this.hass.callService("todo", "update_item", {
        entity_id: list,
        item: uid,
        status: "completed",
      }),
    ).catch((error: { translation_key?: string; translation_placeholders?: Record<string, string> } | null) => {
      // A task to measure marked as done with no test logged: it is put
      // off, and the user is told that nothing was logged.
      if (error?.translation_key === "task_measure_not_logged") {
        this._tell("task_not_logged", { hours: error.translation_placeholders?.hours ?? "12" });
      }
    });
  }

  /** Local time of an ISO date, as HH:MM. */
  private _clock(time: unknown): string {
    const date = time instanceof Date ? time : new Date(String(time));
    if (Number.isNaN(date.getTime())) return "—";
    const pad = (value: number) => String(value).padStart(2, "0");
    return `${pad(date.getHours())}:${pad(date.getMinutes())}`;
  }

  /**
   * Pool care: whether it can be used, what SolarSplit granted or refused,
   * what stops a product, the water balance, the filter and what to add by
   * hand. Each row only when there is something to say.
   */
  private _renderCare(): TemplateResult | typeof nothing {
    const lang = this._lang;
    const rows: TemplateResult[] = [];
    const row = (cls: string, name: string, text: unknown, extra: unknown = nothing) =>
      rows.push(html`<div class="probe care-row">
        <span class="chip ${cls}"><span class="dot"></span>${name}</span>
        <span class="probe-text">${text}${extra}</span>
      </div>`);
    const list = (group: string, keys: unknown) =>
      (Array.isArray(keys) ? keys : []).map((key) => careLabel(lang, group, key)).join(", ");

    const swim = this.entity("safe_to_swim");
    if (swim && (swim.state === "on" || swim.state === "off")) {
      const safe = swim.state === "on";
      row(
        safe ? "ok" : "bad",
        t(lang, safe ? "swim_ok" : "swim_no"),
        safe ? "" : list("swim", swim.attributes.reasons),
      );
    }

    const stop = this.entity("safety_stop");
    if (stop?.state === "on") {
      const reason = stop.attributes.reason;
      const noPower = reason === "no_flow" && stop.attributes.detail === "no_power";
      // Only a stop of PoolWise's own is acknowledged here.
      const own = reason === "no_flow" && this.eid("acknowledge_safety_stop");
      rows.push(html`<div class="probe care-row safety-alert" role="alert">
        <span class="chip bad">${this._alarmIcon()}${t(lang, "safety_stop")}</span>
        <span class="probe-text">
          ${noPower
            ? t(lang, "safety_no_power")
            : reason === "no_flow"
              ? t(lang, "safety_no_flow")
              : careLabel(lang, "filter", reason)}
          ${own
            ? html`<span class="task-actions">
                <button class="task-button" @click=${() => this._press("acknowledge_safety_stop")}>
                  ${t(lang, "safety_acknowledge")}
                </button>
              </span>`
            : nothing}
        </span>
      </div>`);
    } else if (stop?.attributes.watching === true) {
      row("warn", t(lang, "safety_acknowledged"), t(lang, "safety_watching"));
    }

    const link = this.entity("coordination");
    if (link && link.state !== "independent" && link.state !== "unavailable") {
      const attributes = link.attributes;
      const parts: string[] = [careLabel(lang, "coordination", link.state)];
      const active = attributes.active_request;
      if (active) {
        parts.push(
          t(lang, active.kind === "hold" ? "coord_hold" : "coord_run", {
            time: this._clock(active.until),
            what: careLabel(lang, "request", active.reason),
          }),
        );
      }
      if (link.state === "cooperative" && attributes.unmanaged_reason) {
        parts.push(
          t(lang, "coord_unmanaged", {
            reason: careLabel(lang, "refusal", attributes.unmanaged_reason),
          }),
        );
      }
      const refused = attributes.last_result;
      if (refused) {
        parts.push(
          t(lang, "coord_refused", {
            what: careLabel(lang, "request", refused.what),
            reason: careLabel(lang, "refusal", refused.reason || "rejected"),
          }),
        );
      }
      const cls =
        link.state === "degraded" || refused
          ? "warn"
          : link.state === "cooperative"
            ? "ok"
            : "accent";
      row(cls, t(lang, "solarsplit"), parts.join(" · "));
    }

    for (const product of PRODUCTS) {
      const status = this.entity(`${product}_status`)?.state;
      if (status === "scale_unconfirmed") {
        row("bad", t(lang, product), t(lang, "scale_unconfirmed"));
        continue;
      }
      const refusal = this.entity(`${product}_dose`)?.attributes?.refusal;
      if (refusal && (status === "hold_rejected" || status === "stop_soon")) {
        row(
          "warn",
          t(lang, product),
          `${this.stateText(`${product}_status`) ?? status}: ${careLabel(lang, "refusal", refusal.reason || "rejected")}`,
        );
      }
    }

    for (const probe of ["ph", "orp"] as const) {
      const state = this.entity(`${probe}_probe_decalibrated`);
      if (state?.state !== "on") continue;
      const acknowledged = state.attributes.acknowledged === true;
      row(
        acknowledged ? "warn" : "bad",
        t(lang, probe === "ph" ? "probe_ph" : "probe_orp"),
        t(lang, acknowledged ? "probe_acknowledged" : "probe_decalibrated"),
      );
    }

    if (this.entity("frost_protection")?.state === "on") {
      row("accent", t(lang, "frost"), t(lang, "frost_on"));
    }

    const shock = this.entity("shock");
    if (shock && ["pending", "dosing", "active"].includes(shock.state)) {
      row("accent", t(lang, "shock"), careLabel(lang, "shock", shock.state));
    }

    const index = this.entity("langelier_index");
    const lsi = this.value("langelier_index");
    if (index && lsi !== null) {
      const state = String(index.attributes.state || "unknown");
      const cls = state === "balanced" ? "ok" : state.startsWith("slightly") ? "warn" : "bad";
      const sign = lsi > 0 ? "+" : lsi < 0 ? "−" : "";
      row(
        cls,
        t(lang, "balance"),
        `${t(lang, "lsi", { value: sign + num(lang, Math.abs(lsi), 2) })} · ${careLabel(lang, "balance", state)}`,
        index.attributes.advice
          ? html`<span class="muted"> · ${index.attributes.advice}</span>`
          : nothing,
      );
    }
    const alkalinity = this._renderAlkalinity();
    if (alkalinity !== nothing) rows.push(alkalinity as TemplateResult);

    const chlorine = this.entity("min_free_chlorine");
    if (chlorine?.attributes.high === true) {
      row(
        "warn",
        "CYA",
        t(lang, "cya_high", {
          cya: num(lang, Number(chlorine.attributes.cyanuric_acid), 0),
          min: num(lang, this.value("min_free_chlorine"), 1),
        }),
      );
    }

    const filter = this.entity("filter_state");
    if (filter && filter.state !== "unavailable" && filter.state !== "unknown") {
      const cls =
        filter.state === "ok"
          ? "ok"
          : filter.state === "learning"
            ? "accent"
            : filter.state === "getting_dirty"
              ? "warn"
              : "bad";
      const parts: string[] = [careLabel(lang, "filter", filter.state)];
      const hours = this.value("filter_hours");
      if (hours !== null) parts.push(t(lang, "filter_since", { hours: num(lang, hours, 0) }));
      const deviation = this.value("pump_power_deviation");
      if (deviation !== null) {
        parts.push(
          t(lang, "filter_deviation", {
            percent: (deviation > 0 ? "+" : deviation < 0 ? "−" : "") + num(lang, Math.abs(deviation), 0),
          }),
        );
      }
      row(cls, t(lang, "filter"), parts.join(" · "));
    }

    const tablets = this.entity("tablets");
    const count = this.value("tablets");
    if (tablets && count !== null && count > 0) {
      row(
        "accent",
        t(lang, "tablets"),
        t(lang, "tablets_left", {
          count: num(lang, count, count % 1 ? 1 : 0),
          days: num(lang, Number(tablets.attributes.days_left), 1),
        }),
      );
    }

    // Something to add by hand: the amount first, then the steps in order.
    // An older integration only gives one sentence for each suggestion.
    const advice = this.entity("manual_suggestion");
    // The cheapest way to add the same chlorine stands apart from the steps.
    const cheapest = advice?.attributes?.cheapest?.text
      ? String(advice.attributes.cheapest.text)
      : null;
    const steps = Array.isArray(advice?.attributes?.steps)
      ? advice!.attributes.steps.filter((step: unknown) => String(step) !== cheapest)
      : advice?.attributes?.steps;
    const amount = Number(advice?.attributes?.amount);
    let byHand: TemplateResult | typeof nothing = nothing;
    if (advice && Array.isArray(steps) && steps.length && Number.isFinite(amount) && amount > 0) {
      const kind = ["liquid", "granular", "acid", "acid_then_chlorine"].includes(advice.state)
        ? advice.state
        : "liquid";
      byHand = html`<div class="byhand">
        <div class="byhand-head">
          <span class="chip warn"><span class="dot"></span>${t(lang, "by_hand")}</span>
          <b class="byhand-amount">${num(lang, amount, 0)} ${advice.attributes.unit === "g" ? "g" : "mL"}</b>
          <span class="byhand-what">${t(lang, `byhand_${kind}` as TextKey)}</span>
        </div>
        <ol class="byhand-steps">
          ${steps.map((step: unknown) => html`<li>${String(step)}</li>`)}
        </ol>
        ${cheapest ? html`<p class="byhand-cheapest">${cheapest}</p>` : nothing}
      </div>`;
    } else if (advice?.state === "measure" && Array.isArray(steps) && steps.length) {
      // A probe that is not trusted: no amount, only what to measure.
      byHand = html`<div class="byhand">
        <div class="byhand-head">
          <span class="chip warn"><span class="dot"></span>${t(lang, "by_hand")}</span>
          <b class="byhand-amount">${t(lang, "byhand_measure")}</b>
        </div>
        <ol class="byhand-steps">
          ${steps.map((step: unknown) => html`<li>${String(step)}</li>`)}
        </ol>
      </div>`;
    } else {
      const suggestions = advice?.attributes?.suggestions;
      for (const suggestion of Array.isArray(suggestions) ? suggestions : []) {
        if (!suggestion?.text) continue;
        // The alkalinity has a row of its own, with the amount to log.
        if (suggestion.kind === "alkalinity_up" && this.entity("total_alkalinity")) continue;
        const price = Number(suggestion.cost_eur);
        const cost =
          suggestion.cost_eur !== null && suggestion.cost_eur !== undefined && Number.isFinite(price)
            ? ` (${t(lang, suggestion.cheapest ? "byhand_cost_cheapest" : "byhand_cost", {
                cost: this._money(price, advice?.attributes?.currency),
              })})`
            : "";
        row("warn", t(lang, "by_hand"), `${String(suggestion.text)}${cost}`);
      }
    }

    if (!rows.length && byHand === nothing) return nothing;
    return html`<div class="panel probes care">${rows}${byHand}</div>`;
  }

  /**
   * The total alkalinity: measured, or estimated from the last test and the
   * increaser added after it, with the date of the test; and a small form to
   * log the increaser, with the suggested amount already in it. Nothing is
   * shown while no alkalinity and no increaser was ever logged.
   */
  private _renderAlkalinity(): TemplateResult | typeof nothing {
    const lang = this._lang;
    const entity = this.entity("total_alkalinity");
    if (!entity) return nothing;
    const attrs = entity.attributes;
    const value = this.value("total_alkalinity");
    if (value === null && !attrs.last_added_at) return nothing;
    const state = String(attrs.state || "ok");
    const cls = state === "ok" ? "ok" : state === "low" || state === "high" ? "warn" : "accent";
    const parts: string[] = [];
    const measuredAt = Date.parse(String(attrs.measured_at));
    const date = Number.isFinite(measuredAt)
      ? new Date(measuredAt).toLocaleDateString(lang === "es" ? "es-ES" : "en-GB", {
          day: "numeric",
          month: "short",
        })
      : null;
    if (value !== null) {
      const ppm = `${num(lang, value, 0)} ppm`;
      if (attrs.estimated === true) {
        parts.push(
          t(lang, "alk_estimated", {
            value: ppm,
            measured: num(lang, Number(attrs.measured), 0),
            added: num(lang, Number(attrs.added_ppm), 0),
            date: date ?? "",
          }),
        );
      } else {
        parts.push(t(lang, "alk_measured", { value: ppm, date: date ?? "" }));
      }
    }
    if (state !== "ok") parts.push(t(lang, `alk_${state}` as TextKey));
    if (attrs.held_by) parts.push(t(lang, `alk_held_${attrs.held_by}` as TextKey));
    const suggested = Number(attrs.suggested_grams);
    const hasSuggestion = Number.isFinite(suggested) && suggested > 0;
    if (hasSuggestion) {
      const advice = this.entity("manual_suggestion");
      const all = advice?.attributes?.suggestions;
      const entry = (Array.isArray(all) ? all : []).find(
        (item: { kind?: string }) => item?.kind === "alkalinity_up",
      );
      const price = Number(entry?.cost_eur);
      const cost =
        entry?.cost_eur !== null && entry?.cost_eur !== undefined && Number.isFinite(price)
          ? ` (${t(lang, "byhand_cost", { cost: this._money(price, advice?.attributes?.currency) })})`
          : "";
      parts.push(`${t(lang, "alk_suggested", { grams: num(lang, suggested, 0) })}${cost}`);
      // Never as if it could be poured in with the pump stopped.
      if (entry?.pump_running === false) parts.push(t(lang, "alk_wait_pump"));
    }
    const open = this._logging === "alkalinity_increaser";
    return html`<div class="probe care-row alkalinity">
      <span class="chip ${cls}"><span class="dot"></span>${t(lang, "alkalinity")}</span>
      <span class="probe-text">
        ${parts.join(" · ")}
        ${open
          ? html`<form class="log" @submit=${(event: Event) => this._submitIncreaser(event)}>
              <label>
                <span class="muted">${t(lang, "alk_log_amount")}</span>
                <input
                  type="number"
                  inputmode="decimal"
                  min="0"
                  step="any"
                  required
                  .value=${this._logValue}
                  @input=${(event: Event) => (this._logValue = (event.target as HTMLInputElement).value)}
                />
                <span class="muted">g</span>
              </label>
              <button type="submit" class="small-button primary">${t(lang, "log_confirm")}</button>
              <button type="button" class="small-button" @click=${() => (this._logging = null)}>
                ${t(lang, "log_cancel")}
              </button>
              ${this._logError ? html`<span class="bad-text small">${t(lang, "log_failed")}</span>` : nothing}
            </form>`
          : html`<button
              class="small-button alk-log"
              @click=${() => {
                this._logging = "alkalinity_increaser";
                this._logError = false;
                this._logValue = hasSuggestion ? String(Math.round(suggested)) : "";
              }}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z" /></svg>
              ${t(lang, "alk_log")}
            </button>`}
      </span>
    </div>`;
  }

  private _submitIncreaser(event: Event): void {
    event.preventDefault();
    const amount = Number(this._logValue.replace(",", "."));
    if (!this.hass || !this._pool || !Number.isFinite(amount) || amount <= 0) return;
    this._logError = false;
    this.hass
      .callService("poolwise", "log_manual_dose", {
        config_entry_id: this._pool.entry_id,
        product: "alkalinity_increaser",
        amount,
      })
      .then(() => {
        if (this._logging === "alkalinity_increaser") this._logging = null;
      })
      .catch(() => {
        this._logError = true;
      });
  }

  /** An amount of money in the currency of Home Assistant. */
  private _money(value: number, currency: unknown): string {
    const code = typeof currency === "string" && currency ? currency : "EUR";
    try {
      return new Intl.NumberFormat(this._lang === "es" ? "es-ES" : "en-GB", {
        style: "currency",
        currency: code,
      }).format(value);
    } catch {
      return `${num(this._lang, value, 2)} ${code}`;
    }
  }

  /**
   * What the pool costs today and this month: the total, its electricity and
   * its product, and how much of the energy of the pump came from the sun.
   * Nothing without prices, or with an integration that has no cost sensors.
   */
  private _renderCost(): TemplateResult | typeof nothing {
    const lang = this._lang;
    const line = (key: string, label: TextKey): TemplateResult | typeof nothing => {
      const state = this.entity(key);
      const total = this.value(key);
      if (!state || total === null) return nothing;
      const attributes = state.attributes;
      const currency = attributes.currency ?? attributes.unit_of_measurement;
      const parts: string[] = [];
      const part = (value: unknown, text: TextKey): void => {
        const amount = Number(value);
        if (value === null || value === undefined || !Number.isFinite(amount)) return;
        parts.push(t(lang, text, { cost: this._money(amount, currency) }));
      };
      part(attributes.electricity, "cost_electricity");
      part(attributes.product, "cost_product");
      const share = Number(attributes.solar_share);
      if (attributes.solar_share !== null && attributes.solar_share !== undefined && Number.isFinite(share)) {
        parts.push(t(lang, "cost_solar", { share: num(lang, share, 0) }));
      }
      return html`<div class="cost-row">
        <span class="cost-label">${t(lang, label)}</span>
        <b class="cost-total">${this._money(total, currency)}</b>
        ${parts.length ? html`<span class="cost-parts">${parts.join(" · ")}</span>` : nothing}
      </div>`;
    };
    const today = line("cost_today", "cost_today");
    const month = line("cost_month", "cost_month");
    if (today === nothing && month === nothing) return nothing;
    return html`<div class="panel cost">
      <span class="chip"><span class="dot"></span>${t(lang, "cost")}</span>
      <div class="cost-rows">${today}${month}</div>
    </div>`;
  }

  private _renderExplanation(): TemplateResult | typeof nothing {
    const state = this.entity("explanation");
    if (!state) return nothing;
    const text = String(state.attributes.text || state.state);
    return html`<div class="explanation">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3a9 9 0 0 0-7.800 13.500L3 21l4.700-1.200A9 9 0 1 0 12 3zm-1 5h2v2h-2zm0 4h2v5h-2z" />
      </svg>
      <p>${text}</p>
    </div>`;
  }

  static styles = [
    themeStyles,
    css`
      .logo {
        width: 26px;
        height: 26px;
        flex: none;
        fill: none;
        stroke: var(--pw-accent);
        stroke-width: 1.600;
        stroke-linecap: round;
        stroke-linejoin: round;
        filter: drop-shadow(0 0 6px var(--pw-accent-60));
      }
      .layout {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }
      .layout > * {
        grid-column: 1 / -1;
      }
      .gauges,
      .bottles {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }

      /* Pool */
      .pool {
        position: relative;
        height: 190px;
        border-radius: 18px;
        overflow: hidden;
        border: 1px solid var(--pw-panel-border);
        background: linear-gradient(180deg, rgba(255, 255, 255, 0.03), rgba(0, 0, 0, 0.12));
        --pw-wave: 15s;
      }
      .pool.running {
        --pw-wave: 5.500s;
      }
      .water {
        position: absolute;
        top: 0;
        right: 0;
        bottom: 0;
        left: 0;
        width: 100%;
        height: 100%;
        display: block;
      }
      .wave {
        animation: pw-drift var(--pw-wave) linear infinite;
        will-change: transform;
      }
      .wave.w2 {
        animation-duration: calc(var(--pw-wave) * 1.500);
        animation-direction: reverse;
      }
      .wave.w3 {
        animation-duration: calc(var(--pw-wave) * 0.800);
      }
      @keyframes pw-drift {
        from {
          transform: translateX(0);
        }
        to {
          transform: translateX(-400px);
        }
      }
      .caustics {
        animation: pw-shimmer 7s ease-in-out infinite alternate;
        mix-blend-mode: screen;
      }
      /* Light effects: one wave layer moves, slowly and a few steps a second,
         so that most frames have nothing new to paint; the rest stands still. */
      :host([effects="light"]) .wave,
      :host([effects="light"]) .caustics,
      :host([effects="off"]) .wave,
      :host([effects="off"]) .caustics,
      :host([effects="off"]) .running .streak,
      :host([effects="off"]) .fan.spin {
        animation-name: none;
        will-change: auto;
      }
      :host([effects="light"]) .wave.w2 {
        animation-name: pw-drift;
        animation-duration: calc(var(--pw-wave) * 6);
        animation-timing-function: steps(120);
      }
      :host([effects="light"]) .running .streak {
        animation-timing-function: steps(5);
      }
      :host([effects="light"]) .fan.spin {
        animation-timing-function: steps(8);
      }
      @keyframes pw-shimmer {
        from {
          transform: translateX(-14px);
          opacity: 0.55;
        }
        to {
          transform: translateX(14px);
          opacity: 1;
        }
      }
      .jet {
        opacity: 0.5;
      }
      .streak {
        opacity: 0;
      }
      .running .streak {
        animation: pw-streak 1.400s linear infinite;
      }
      .streak.s1 {
        animation-delay: 0.450s;
      }
      .streak.s2 {
        animation-delay: 0.900s;
      }
      @keyframes pw-streak {
        0% {
          transform: translateX(8px);
          opacity: 0;
        }
        30% {
          opacity: 0.7;
        }
        100% {
          transform: translateX(-70px);
          opacity: 0;
        }
      }
      /* Doses. Only transform and opacity are animated, and only while a
         dose is under way: at rest every dose element has no animation. */
      .dosing.acid {
        --pw-dose: var(--pw-acid-bright);
        --pw-dose-bubble: var(--pw-acid-bubble);
      }
      .dosing.chlorine {
        --pw-dose: var(--pw-chlorine-bright);
        --pw-dose-bubble: var(--pw-chlorine-bubble);
      }
      .bubble {
        fill: var(--pw-dose-bubble);
        stroke: var(--pw-dose);
        stroke-width: 0.800;
        transform-box: fill-box;
        transform-origin: center;
        opacity: 0;
      }
      /* Longhands on purpose, here and for the drops: the shorthand would
         reset the delay of each bubble, set by a less specific rule below,
         and they would all rise together in one clump. */
      .dosing.flow .bubble {
        animation-name: pw-rise;
        animation-duration: 2.600s;
        animation-timing-function: ease-in;
        animation-iteration-count: infinite;
      }
      .b1 {
        animation-delay: 0.350s;
      }
      .b2 {
        animation-delay: 0.750s;
      }
      .b3 {
        animation-delay: 1.100s;
      }
      .b4 {
        animation-delay: 1.500s;
      }
      .b5 {
        animation-delay: 1.900s;
      }
      .b6 {
        animation-delay: 2.250s;
      }
      @keyframes pw-rise {
        0% {
          transform: translate(0, 0) scale(0.6);
          opacity: 0;
        }
        15% {
          opacity: 0.95;
        }
        100% {
          transform: translate(-22px, -50px) scale(1.300);
          opacity: 0;
        }
      }
      /* Slow frames, first step: four bubbles instead of seven, rising at
         two thirds of the speed. */
      .anim-reduced .dosing.flow .bubble {
        animation-duration: 3.900s;
      }
      .anim-reduced .dosing.flow .b1 {
        animation-delay: 0.975s;
      }
      .anim-reduced .dosing.flow .b2 {
        animation-delay: 1.950s;
      }
      .anim-reduced .dosing.flow .b3 {
        animation-delay: 2.925s;
      }
      .anim-reduced .dosing.flow .b4,
      .anim-reduced .dosing.flow .b5,
      .anim-reduced .dosing.flow .b6 {
        animation-name: none;
      }
      /* Still bubbles (reduced motion, frames that stay slow): drawn, not
         animated. */
      .anim-still .dosing.flow .bubble {
        animation: none;
        opacity: 0.8;
        transform: translate(-10px, -40px);
      }
      .anim-still .dosing.flow .b1,
      .anim-still .dosing.flow .b4 {
        transform: translate(-16px, -62px);
      }
      .anim-still .dosing.flow .b2,
      .anim-still .dosing.flow .b5 {
        transform: translate(-4px, -22px);
      }
      /* The doser of the full animation: a peristaltic head whose rollers
         turn, drops down its tube and a short trail where it enters. */
      .doser {
        opacity: 0.5;
        transition: opacity 0.4s ease;
      }
      .dosing.on .doser {
        opacity: 1;
      }
      .tube {
        fill: none;
        stroke: rgba(255, 255, 255, 0.3);
        stroke-width: 2.200;
        stroke-linecap: round;
        stroke-linejoin: round;
      }
      .halo {
        fill: var(--pw-dose);
        opacity: 0.1;
      }
      .head {
        fill: rgba(4, 20, 36, 0.6);
        stroke: var(--pw-dose);
        stroke-width: 1.300;
      }
      .roller {
        fill: var(--pw-dose);
      }
      .dosing.on .rotor {
        animation: pw-spin 1.800s linear infinite;
      }
      .drop {
        fill: var(--pw-dose);
        opacity: 0;
      }
      .dosing.on .drop {
        animation-name: pw-drop;
        animation-duration: 1.500s;
        animation-timing-function: linear;
        animation-iteration-count: infinite;
      }
      .drop.d1 {
        animation-delay: 0.300s;
      }
      .drop.d2 {
        animation-delay: 0.600s;
      }
      .drop.d3 {
        animation-delay: 0.900s;
      }
      .drop.d4 {
        animation-delay: 1.200s;
      }
      @keyframes pw-drop {
        0% {
          transform: translateY(0);
          opacity: 0;
        }
        12% {
          opacity: 1;
        }
        88% {
          opacity: 1;
        }
        100% {
          transform: translateY(46px);
          opacity: 0;
        }
      }
      .trail {
        fill: var(--pw-dose);
        opacity: 0;
        transform-box: fill-box;
        transform-origin: right center;
      }
      .dosing.flow .trail {
        animation: pw-trail 1.800s ease-out infinite;
      }
      @keyframes pw-trail {
        0% {
          transform: scaleX(0.1);
          opacity: 0;
        }
        25% {
          opacity: 0.8;
        }
        100% {
          transform: scaleX(1);
          opacity: 0;
        }
      }
      /* Off screen or in a background tab nothing moves. As specific as
         the rules that start the dose animations, and after them. */
      .paused .wave,
      .paused .caustics,
      .paused .streak,
      .paused .alarm-icon,
      .paused .spin,
      .paused .dosing .bubble,
      .paused .dosing .rotor,
      .paused .dosing .drop,
      .paused .dosing .trail {
        animation-play-state: paused;
      }
      .pool-overlay {
        position: absolute;
        top: 0;
        right: 0;
        bottom: 0;
        left: 0;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        padding: 12px 14px;
        color: #fff;
      }
      .temps {
        text-shadow: 0 2px 14px rgba(0, 20, 40, 0.55);
      }
      :host([theme="auto"]) .temps {
        color: var(--pw-text);
        text-shadow: none;
      }
      /* The lines under the temperature lie on the water, which is dark
         whatever the theme: on a light theme its dark text cannot be read
         there, so they get light text on a backing of their own. The
         backing takes the room of the margins, so the text stays where it
         was; what is under it moves down 4px when there is no room left. */
      :host([theme="auto"]:not([dark])) .on-water {
        width: fit-content;
        max-width: 100%;
        box-sizing: border-box;
        margin: 3px 0 4px;
        padding: 1px 8px;
        border-radius: 10px;
        color: #fff;
        background: rgba(4, 20, 36, 0.8);
      }
      :host([theme="auto"]:not([dark])) .on-water .sub {
        margin-top: 0;
        opacity: 1;
      }
      :host([theme="auto"]:not([dark])) .on-water .weather {
        margin-top: 2px;
        opacity: 1;
      }
      /* The warning colour of a light theme is made for a light background. */
      :host([theme="auto"]:not([dark])) .on-water .warn-text {
        color: #fbbf24;
      }
      :host([theme="auto"]:not([dark])) .on-water .note-text {
        opacity: 0.85;
      }
      .water-temp {
        display: flex;
        align-items: baseline;
        gap: 4px;
        line-height: 1;
      }
      .big {
        font-size: 46px;
        font-weight: 700;
        letter-spacing: -0.02em;
        font-variant-numeric: tabular-nums;
      }
      .unit {
        font-size: 20px;
        font-weight: 500;
        opacity: 0.85;
      }
      .sub {
        margin-top: 4px;
        font-size: 13px;
        font-weight: 500;
        opacity: 0.92;
      }
      .sep {
        margin: 0 6px;
        opacity: 0.6;
      }
      .warn-text {
        color: var(--pw-warn);
      }
      .note-text {
        opacity: 0.75;
      }
      .water-temp.raw {
        opacity: 0.55;
      }
      .bad-text {
        color: var(--pw-bad);
      }
      .pool-actions {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }
      .pool-actions .chip {
        background: rgba(4, 20, 36, 0.5);
        border-color: rgba(255, 255, 255, 0.16);
        color: #fff;
        -webkit-backdrop-filter: blur(6px);
        backdrop-filter: blur(6px);
      }
      .pool-actions .chip.accent {
        color: #b9f6ff;
      }
      .chip.pill {
        font: inherit;
        font-size: 12px;
        font-weight: 600;
        cursor: pointer;
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .suction-chip {
        display: inline-flex;
        align-items: center;
        min-width: 0;
        color: rgba(234, 247, 255, 0.86);
        white-space: nowrap;
      }
      .suction-chip svg {
        width: 15px;
        height: 15px;
        flex: none;
        fill: currentColor;
      }
      .suction-options {
        display: flex;
        flex-wrap: wrap;
        margin: 6px -3px 0;
      }
      .suction-options .dialog-button {
        margin: 3px;
        padding: 5px 11px;
      }
      button.pump-chip {
        font: inherit;
        font-size: 12px;
        font-weight: 600;
        cursor: pointer;
      }
      button.pump-chip:focus-visible,
      .dialog-button:focus-visible {
        outline: 2px solid #fff;
        outline-offset: 2px;
      }
      /* The dialog of the pump pill, over the whole pool. */
      .pump-dialog {
        position: absolute;
        top: 8px;
        right: 8px;
        bottom: 8px;
        left: 8px;
        z-index: 1;
        display: flex;
        flex-direction: column;
        gap: 8px;
        box-sizing: border-box;
        padding: 10px 12px;
        border-radius: 12px;
        font-size: 12.500px;
        line-height: 1.350;
        color: #fff;
        background: rgba(4, 20, 36, 0.96);
        border: 1px solid rgba(255, 255, 255, 0.18);
      }
      .dialog-body {
        flex: 1 1 auto;
        min-height: 0;
        overflow-y: auto;
      }
      .dialog-body b {
        display: block;
        font-size: 14px;
        font-weight: 650;
      }
      .dialog-body p {
        margin: 4px 0 0;
      }
      .dialog-body .note {
        opacity: 0.75;
        font-size: 11.500px;
      }
      .dialog-body .failed {
        display: flex;
        align-items: center;
        gap: 5px;
        color: #fecdd3;
      }
      .dialog-actions {
        display: flex;
        justify-content: flex-end;
        gap: 8px;
        flex: none;
      }
      .dialog-button {
        font: inherit;
        font-size: 12.500px;
        font-weight: 650;
        padding: 6px 14px;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.28);
        background: rgba(255, 255, 255, 0.08);
        color: #fff;
        cursor: pointer;
      }
      .dialog-button.confirm {
        background: linear-gradient(135deg, rgba(40, 150, 190, 0.85), rgba(40, 96, 200, 0.85));
      }
      .pump-dialog.cancel .dialog-button.confirm {
        background: linear-gradient(135deg, rgba(214, 150, 20, 0.9), rgba(214, 96, 20, 0.9));
      }
      .chip.dose.acid {
        color: var(--pw-acid-bright);
      }
      .chip.dose.chlorine {
        color: var(--pw-chlorine-bright);
      }
      .pool-actions .chip.last,
      .pool-actions .chip.mixing {
        color: rgba(234, 247, 255, 0.78);
      }
      .chip.mixing .swatch {
        display: inline-block;
        margin-right: 6px;
      }
      .chip.last b {
        font-weight: 650;
        color: #fff;
      }
      .pool-actions .chip.bad {
        color: #fecdd3;
        background: rgba(110, 14, 32, 0.62);
        border-color: rgba(251, 113, 133, 0.7);
      }
      .dose-detail {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 10px;
        width: fit-content;
        max-width: 100%;
        box-sizing: border-box;
        margin-bottom: 6px;
        padding: 5px 10px;
        border-radius: 12px;
        font-size: 11.500px;
        color: #fff;
        background: rgba(4, 20, 36, 0.66);
        border: 1px solid rgba(255, 255, 255, 0.16);
      }
      /* A light theme has no dark glass behind the water to help. */
      :host([theme="auto"]:not([dark])) .dose-detail {
        background: rgba(4, 20, 36, 0.8);
      }
      .dose-detail.acid b {
        color: var(--pw-acid-bright);
      }
      .dose-detail.chlorine b {
        color: var(--pw-chlorine-bright);
      }
      .dose-detail i {
        font-style: normal;
        opacity: 0.7;
      }
      .weather {
        display: flex;
        align-items: center;
        margin-top: 3px;
        font-size: 12px;
        font-weight: 500;
        opacity: 0.85;
      }
      .weather svg {
        width: 16px;
        height: 16px;
        margin-right: 6px;
        flex: none;
        fill: none;
        stroke: currentColor;
        stroke-width: 1.600;
        stroke-linecap: round;
        stroke-linejoin: round;
      }
      .weather .sep {
        margin: 0 2px;
      }

      /* The weather at a glance */
      .wx {
        padding: 8px 12px;
      }
      .wx-head {
        display: flex;
        align-items: center;
        gap: 10px;
        width: 100%;
        min-width: 0;
        margin: 0;
        padding: 0;
        border: 0;
        background: none;
        color: inherit;
        font: inherit;
        text-align: left;
        cursor: pointer;
      }
      .wx-head:focus-visible {
        outline: 2px solid var(--pw-accent);
        outline-offset: 4px;
        border-radius: 8px;
      }
      .wx-head .chip {
        flex: none;
      }
      .wx-head .chip svg,
      .wx-more {
        width: 15px;
        height: 15px;
        flex: none;
        fill: none;
        stroke: currentColor;
        stroke-width: 1.800;
        stroke-linecap: round;
        stroke-linejoin: round;
      }
      /* A long line is cut short here and read whole in the detail. */
      .wx-line {
        flex: 1 1 auto;
        min-width: 0;
        font-size: 12.500px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .wx-more {
        color: var(--pw-muted);
        transition: transform 0.2s ease;
      }
      .wx.open .wx-more {
        transform: rotate(180deg);
      }
      .chip.alert-yellow {
        color: var(--pw-alert-yellow, #e6b800);
        border-color: var(--pw-alert-yellow, #e6b800);
      }
      .chip.alert-orange {
        color: var(--pw-alert-orange, #ff8c1a);
        border-color: var(--pw-alert-orange, #ff8c1a);
      }
      .chip.alert-red {
        color: var(--pw-alert-red, #ff4d4f);
        border-color: var(--pw-alert-red, #ff4d4f);
        background: var(--pw-bad-12);
      }
      .wx-note {
        margin: 6px 0 0;
        font-size: 11.500px;
        line-height: 1.35;
        color: var(--pw-muted);
        overflow-wrap: anywhere;
      }
      .wx-detail {
        margin-top: 8px;
        padding-top: 8px;
        border-top: 1px solid var(--divider-color, rgba(127, 127, 127, 0.25));
        font-size: 12.500px;
        line-height: 1.4;
        overflow-wrap: anywhere;
      }
      .wx-detail p {
        margin: 0;
      }
      .wx-full {
        color: var(--primary-text-color);
      }
      .wx-title {
        margin: 8px 0 2px;
        font-size: 11px;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: var(--pw-muted);
      }
      .wx-detail ul {
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .wx-detail li {
        position: relative;
        padding-left: 14px;
      }
      .wx-detail li + li {
        margin-top: 4px;
      }
      .wx-detail li b {
        font-weight: 600;
      }
      .wx-plan {
        display: block;
        color: var(--pw-muted);
      }
      .wx-dot {
        position: absolute;
        left: 0;
        top: 0.5em;
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: var(--pw-accent);
      }
      .wx-dot.ok {
        background: var(--pw-ok);
      }
      .wx-dot.level-medium {
        background: var(--pw-warn);
      }
      .wx-dot.level-high {
        background: var(--pw-bad);
      }
      .wx-dot.alert-yellow {
        background: var(--pw-alert-yellow, #e6b800);
      }
      .wx-dot.alert-orange {
        background: var(--pw-alert-orange, #ff8c1a);
      }
      .wx-dot.alert-red {
        background: var(--pw-alert-red, #ff4d4f);
      }
      .fan {
        width: 15px;
        height: 15px;
        fill: currentColor;
      }
      .fan.spin {
        animation: pw-spin 1.600s linear infinite;
      }
      @keyframes pw-spin {
        to {
          transform: rotate(360deg);
        }
      }
      .boost {
        margin-left: auto;
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 8px 14px;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.28);
        background: linear-gradient(135deg, rgba(94, 234, 255, 0.3), rgba(59, 130, 246, 0.34));
        color: #fff;
        font: inherit;
        font-size: 13px;
        font-weight: 650;
        cursor: pointer;
        -webkit-backdrop-filter: blur(6px);
        backdrop-filter: blur(6px);
        box-shadow: 0 4px 18px rgba(0, 180, 255, 0.25);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
        text-align: left;
      }
      .boost:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 22px rgba(0, 200, 255, 0.4);
      }
      .boost:disabled {
        opacity: 0.5;
        cursor: default;
      }
      .boost.active {
        background: linear-gradient(135deg, rgba(251, 191, 36, 0.5), rgba(249, 115, 22, 0.5));
        box-shadow: 0 4px 18px rgba(251, 146, 60, 0.35);
      }
      .boost svg {
        width: 16px;
        height: 16px;
        fill: currentColor;
        flex: none;
      }
      .boost small {
        display: block;
        font-size: 11px;
        font-weight: 500;
        opacity: 0.85;
      }

      /* Gauges */
      .gauge {
        display: flex;
        flex-direction: column;
        gap: 4px;
        --pw-level: var(--pw-muted);
      }
      .gauge.acid {
        --pw-product: var(--pw-acid);
        --pw-product-text: var(--pw-acid-text);
      }
      .gauge.chlorine {
        --pw-product: var(--pw-chlorine);
        --pw-product-text: var(--pw-chlorine-text);
      }
      .gauge .gauge-top .label {
        color: var(--pw-product-text);
      }
      .gauge-name {
        display: inline-flex;
        align-items: center;
        gap: 5px;
      }
      .gauge-name .alarm-icon,
      .gauge-status .alarm-icon {
        color: var(--pw-bad);
        width: 13px;
        height: 13px;
      }
      .gauge.ok {
        --pw-level: var(--pw-ok);
      }
      .gauge.warn {
        --pw-level: var(--pw-warn);
      }
      .gauge.bad {
        --pw-level: var(--pw-bad);
      }
      .gauge-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        min-height: 18px;
      }
      .trend {
        display: inline-flex;
        align-items: center;
        gap: 3px;
        font-size: 12px;
        font-weight: 600;
        color: var(--pw-muted);
        font-variant-numeric: tabular-nums;
      }
      .trend svg {
        width: 14px;
        height: 14px;
        fill: none;
        stroke: var(--pw-product-text);
        stroke-width: 2.400;
        stroke-linecap: round;
        stroke-linejoin: round;
      }
      .dial {
        width: 100%;
        max-width: 190px;
        align-self: center;
        display: block;
        overflow: visible;
      }
      .track {
        fill: none;
        stroke: var(--pw-faint);
        stroke-width: 7;
        stroke-linecap: round;
      }
      .band {
        fill: none;
        stroke: var(--pw-ok);
        stroke-width: 7;
        stroke-linecap: round;
        opacity: 0.85;
        filter: drop-shadow(0 0 4px var(--pw-ok-70));
      }
      .setpoint {
        stroke: var(--pw-text);
        stroke-width: 1.800;
        stroke-linecap: round;
        opacity: 0.9;
      }
      .marker {
        fill: #fff;
        stroke: var(--pw-level);
        stroke-width: 2.500;
      }
      .marker-glow {
        fill: var(--pw-level);
        opacity: 0.3;
      }
      .reading {
        fill: var(--pw-text);
        font-size: 25px;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
        letter-spacing: -0.02em;
      }
      .invalid .reading {
        opacity: 0.6;
      }
      /* A raw reading, not validated: grey, and the band is not coloured. */
      .flag {
        font-size: 11px;
        font-weight: 600;
        color: var(--pw-muted);
        white-space: nowrap;
        padding: 1px 7px;
        border-radius: 999px;
        border: 1px solid var(--pw-panel-border);
        background: var(--pw-panel);
      }
      .raw .band {
        stroke: var(--pw-muted);
        opacity: 0.35;
        filter: none;
      }
      .raw .marker {
        fill: var(--pw-muted);
        stroke: var(--pw-muted);
        opacity: 0.55;
      }
      .raw .marker-glow {
        opacity: 0;
      }
      .raw .reading {
        fill: var(--pw-muted);
        opacity: 1;
      }
      .reading-unit {
        fill: var(--pw-muted);
        font-size: 8.500px;
        font-weight: 600;
        letter-spacing: 0.04em;
      }
      .spark {
        width: 100%;
        height: 34px;
        display: block;
      }
      .spark-band {
        fill: var(--pw-ok);
        opacity: 0.12;
      }
      .spark-area {
        fill: var(--pw-product);
        opacity: 0.12;
      }
      .spark-line {
        fill: none;
        stroke: var(--pw-product-text);
        stroke-width: 1.600;
        vector-effect: non-scaling-stroke;
        stroke-linejoin: round;
      }
      .correction {
        font-size: 11px;
        line-height: 1.300;
        color: var(--pw-muted);
        text-align: center;
        font-variant-numeric: tabular-nums;
      }
      .correction .estimate {
        font-weight: 600;
        color: var(--pw-text);
        margin-right: 4px;
        padding: 0 6px;
        border-radius: 999px;
        border: 1px solid var(--pw-panel-border);
      }
      .gauge-status {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 12px;
        color: var(--pw-muted);
        min-width: 0;
      }
      .ellipsis {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      /* The sentence about the dose that is mixing is read whole. */
      .gauge-status .wrap {
        min-width: 0;
        line-height: 1.300;
      }
      .gauge-status .swatch {
        flex: none;
      }
      .swatch {
        width: 8px;
        height: 8px;
        border-radius: 3px;
        flex: none;
      }
      .swatch.acid {
        background: var(--pw-acid);
      }
      .swatch.chlorine {
        background: var(--pw-chlorine);
      }

      /* A product dosed by hand */
      .manual {
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        gap: 6px;
        margin-top: 2px;
        padding-top: 8px;
        border-top: 1px solid var(--pw-panel-border);
        font-size: 12px;
        min-width: 0;
      }
      .suggest b {
        display: block;
        font-weight: 650;
        font-size: 12.500px;
      }
      .suggest small {
        display: block;
        color: var(--pw-muted);
        font-size: 11px;
      }
      .small-button {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        font: inherit;
        font-size: 12px;
        font-weight: 600;
        padding: 4px 11px;
        border-radius: 999px;
        border: 1px solid var(--pw-panel-border);
        background: var(--pw-panel);
        color: var(--pw-text);
        cursor: pointer;
      }
      .small-button svg {
        width: 14px;
        height: 14px;
        fill: var(--pw-product-text);
      }
      .small-button.primary {
        border-color: var(--pw-accent-40);
        color: var(--pw-accent);
      }
      .alkalinity .alk-log,
      .alkalinity .log {
        margin-top: 4px;
      }
      .alkalinity .probe-text {
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        min-width: 0;
      }
      .log {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
        margin: 0;
      }
      .log label {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
        width: 100%;
      }
      .log input {
        width: 6em;
        font: inherit;
        font-size: 13px;
        padding: 4px 8px;
        border-radius: 8px;
        border: 1px solid var(--pw-panel-border);
        background: var(--pw-panel);
        color: var(--pw-text);
      }

      /* Timeline */
      .row-head {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 8px;
        margin-bottom: 10px;
        flex-wrap: wrap;
      }
      .hours {
        font-size: 13px;
        font-variant-numeric: tabular-nums;
      }
      .bar-wrap {
        position: relative;
        height: 30px;
      }
      .bar {
        width: 100%;
        height: 100%;
        display: block;
        border-radius: 8px;
      }
      .bar-track {
        fill: var(--pw-faint);
        opacity: 0.6;
      }
      .slot.done {
        fill: var(--pw-accent);
        filter: drop-shadow(0 0 3px var(--pw-accent-60));
      }
      .slot.solar {
        fill: var(--pw-solar);
        opacity: 0.75;
      }
      .slot.grid {
        fill: var(--pw-grid);
        opacity: 0.8;
      }
      .slot.pending {
        color: var(--pw-muted);
        fill: url(#pw-hatch);
        opacity: 0.6;
      }
      .mark {
        position: absolute;
        top: -4px;
        bottom: -4px;
        width: 0;
      }
      .mark span {
        position: absolute;
        top: 0;
        bottom: 0;
        left: -1px;
        width: 2px;
        border-radius: 2px;
      }
      .mark.now span {
        background: var(--pw-text);
        box-shadow: 0 0 8px var(--pw-text);
      }
      .mark.now::before {
        content: "";
        position: absolute;
        top: -3px;
        left: -4px;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: var(--pw-text);
      }
      .mark.deadline span {
        background: repeating-linear-gradient(
          to bottom,
          var(--pw-bad) 0 4px,
          transparent 4px 7px
        );
      }
      .ticks {
        position: relative;
        height: 16px;
        margin-top: 4px;
        font-size: 10px;
        color: var(--pw-muted);
        font-variant-numeric: tabular-nums;
      }
      .ticks span {
        position: absolute;
        transform: translateX(-50%);
      }
      .ticks span:first-child {
        transform: none;
      }
      .ticks span:last-child {
        transform: translateX(-100%);
      }
      .legend {
        display: flex;
        flex-wrap: wrap;
        gap: 4px 14px;
        margin-top: 6px;
        font-size: 11.500px;
        color: var(--pw-muted);
      }
      .why {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 4px 8px;
        margin-top: 8px;
        font-size: 12.500px;
        line-height: 1.35;
        color: var(--pw-muted);
      }
      .why.forced {
        color: var(--primary-text-color);
      }
      .byhand {
        margin-top: 8px;
        padding-top: 8px;
        border-top: 1px solid var(--divider-color, rgba(127, 127, 127, 0.25));
      }
      .byhand:first-child {
        margin-top: 0;
        padding-top: 0;
        border-top: 0;
      }
      .byhand-head {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 4px 10px;
      }
      .byhand-amount {
        font-size: 22px;
        font-weight: 700;
        line-height: 1.1;
        color: var(--primary-text-color);
        min-width: 0;
        overflow-wrap: anywhere;
      }
      .byhand-steps {
        overflow-wrap: anywhere;
      }
      .byhand-what {
        font-size: 13px;
        color: var(--primary-text-color);
      }
      .byhand-steps {
        margin: 6px 0 0;
        padding-left: 20px;
        font-size: 12.500px;
        line-height: 1.4;
        color: var(--pw-muted);
      }
      .byhand-steps li + li {
        margin-top: 3px;
      }
      .byhand-cheapest {
        margin: 6px 0 0;
        padding: 6px 10px;
        border-radius: 10px;
        font-size: 12.500px;
        line-height: 1.4;
        color: var(--primary-text-color);
        background: var(--pw-accent-12, rgba(127, 127, 127, 0.12));
        overflow-wrap: anywhere;
      }

      /* Cost */
      .cost {
        display: flex;
        flex-wrap: wrap;
        align-items: flex-start;
        gap: 6px 12px;
      }
      .cost > .chip {
        flex: none;
        max-width: 100%;
        box-sizing: border-box;
      }
      .cost-rows {
        flex: 1 1 200px;
        min-width: 0;
        display: grid;
        gap: 4px;
      }
      .cost-row {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 8px;
        min-width: 0;
        font-size: 12.500px;
        line-height: 1.4;
      }
      .cost-label {
        color: var(--pw-muted);
      }
      .cost-total {
        font-size: 14px;
        color: var(--primary-text-color);
        font-variant-numeric: tabular-nums;
      }
      .cost-parts {
        flex: 1 1 auto;
        min-width: 0;
        color: var(--pw-muted);
        overflow-wrap: anywhere;
      }
      .manual-chip {
        padding: 1px 8px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: var(--pw-warn);
        border: 1px solid currentColor;
      }
      .legend span {
        display: inline-flex;
        align-items: center;
        gap: 5px;
      }
      .key {
        width: 10px;
        height: 10px;
        border-radius: 3px;
        display: inline-block;
      }
      .key.done {
        background: var(--pw-accent);
      }
      .key.solar {
        background: var(--pw-solar);
      }
      .key.grid {
        background: var(--pw-grid);
      }
      .key.pending {
        background: repeating-linear-gradient(
          45deg,
          var(--pw-muted) 0 2px,
          transparent 2px 4px
        );
      }
      .key.deadline {
        width: 2px;
        background: var(--pw-bad);
      }

      /* Bottles */
      .bottle {
        display: flex;
        align-items: center;
        gap: 12px;
        --pw-product: var(--pw-acid);
        --pw-product-line: var(--pw-product);
      }
      .bottle.chlorine {
        --pw-product: var(--pw-chlorine);
      }
      @supports (color: color-mix(in srgb, red 50%, blue)) {
        .bottle {
          --pw-product-line: color-mix(in srgb, var(--pw-product) 70%, var(--pw-text));
        }
      }
      .bottle svg {
        width: 34px;
        height: 56px;
        flex: none;
      }
      .bottle-bg {
        fill: var(--pw-faint);
        opacity: 0.5;
      }
      .bottles.single {
        grid-template-columns: 1fr;
      }
      .bottle-fill {
        fill: var(--pw-product);
        opacity: 0.85;
        transform-box: fill-box;
        transform-origin: center bottom;
        transition: transform 0.6s ease;
      }
      .bottle.low .bottle-fill {
        fill: var(--pw-warn);
      }
      .bottle-outline {
        fill: none;
        stroke: var(--pw-product-line);
        stroke-width: 1.500;
        stroke-linejoin: round;
      }
      .bottle-text {
        display: flex;
        flex-direction: column;
        gap: 1px;
        min-width: 0;
      }
      .bottle-level {
        font-size: 22px;
        font-weight: 700;
        line-height: 1.150;
        font-variant-numeric: tabular-nums;
        display: flex;
        align-items: center;
        gap: 6px;
        flex-wrap: wrap;
      }
      .bottle-level small {
        font-size: 12px;
        font-weight: 500;
        color: var(--pw-muted);
        margin-left: -3px;
      }
      .small {
        font-size: 12px;
      }
      .nowrap {
        white-space: nowrap;
      }
      /* Doses counted that had no effect on the water: said quietly. */
      .unconfirmed {
        display: flex;
        align-items: center;
        gap: 4px;
      }
      .prime-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 4px;
      }
      .priming-text {
        color: var(--pw-product-line);
        font-weight: 600;
      }
      .task-button.prime-button {
        font-size: 11px;
        padding: 2px 10px;
      }
      .prime-dialog {
        font-size: 12.500px;
        line-height: 1.350;
        border-color: var(--pw-acid);
      }
      .prime-dialog.chlorine {
        border-color: var(--pw-chlorine);
      }
      .prime-dialog b {
        display: block;
        font-size: 14px;
        font-weight: 650;
      }
      .prime-dialog p {
        margin: 4px 0 0;
      }
      .prime-dialog .task-actions {
        margin-top: 8px;
      }
      .prime-failed {
        display: flex;
        align-items: center;
        gap: 5px;
      }
      .prime-failed .alarm-icon,
      .safety-alert .chip .alarm-icon {
        width: 12px;
        height: 12px;
        flex: none;
        animation: none;
      }
      .safety-alert {
        padding: 6px 8px;
        border-radius: 10px;
        border: 1px solid var(--pw-bad);
      }
      .safety-alert .chip .alarm-icon {
        margin-right: 5px;
      }
      .unconfirmed .alarm-icon {
        width: 12px;
        height: 12px;
        animation: none;
      }
      .chip.tiny {
        padding: 1px 7px;
        font-size: 10.500px;
      }

      /* Probes */
      .probes {
        display: flex;
        flex-direction: column;
        gap: 8px;
      }
      .probe {
        display: flex;
        align-items: center;
        gap: 10px;
        min-width: 0;
        flex-wrap: wrap;
      }
      .probe-text {
        font-size: 12.500px;
        min-width: 0;
        overflow-wrap: anywhere;
      }
      /* A name too long for its chip is cut short, never past the card. */
      .probe > .chip,
      .byhand-head > .chip {
        max-width: 100%;
        box-sizing: border-box;
        white-space: normal;
        overflow-wrap: anywhere;
      }

      /* Tasks for the user */
      .tasks-title {
        font-size: 12px;
        font-weight: 600;
        color: var(--pw-muted);
      }
      /* A task: a mark, then its title and what to do, on as many lines
         as they need. */
      .probe.task {
        flex-wrap: nowrap;
        align-items: flex-start;
      }
      .task-mark {
        display: flex;
        align-items: center;
        flex: none;
        height: 18px;
        color: var(--pw-warn);
      }
      .task-body {
        flex: 1 1 0;
      }
      .task-title {
        display: block;
        font-size: 13px;
        font-weight: 600;
        line-height: 18px;
        color: var(--pw-text);
      }
      .task-description {
        display: block;
        white-space: pre-line;
      }
      .task-title + .task-description {
        margin-top: 2px;
        color: var(--pw-muted);
      }
      .task-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 6px;
      }
      .kit-button {
        display: inline-flex;
        align-items: center;
      }
      /* Something just done, or not done: nothing was saved, nothing logged. */
      .panel.notice {
        display: flex;
        align-items: flex-start;
        gap: 8px;
        border-color: var(--pw-warn);
        font-size: 13px;
        font-weight: 600;
      }
      .notice-text {
        flex: 1 1 0;
        min-width: 0;
        overflow-wrap: anywhere;
      }
      .notice-close {
        flex: none;
        padding: 0 9px;
        line-height: 22px;
      }
      .kit-button svg {
        width: 14px;
        height: 14px;
        margin-right: 5px;
        fill: currentColor;
      }
      .task-button {
        font: inherit;
        font-size: 12px;
        padding: 4px 12px;
        border-radius: 999px;
        border: 1px solid var(--pw-accent-25);
        background: var(--pw-accent-12);
        color: var(--pw-text);
        cursor: pointer;
      }

      /* Explanation */
      .explanation {
        display: flex;
        gap: 10px;
        align-items: flex-start;
        padding: 12px 14px;
        border-radius: 16px;
        background: linear-gradient(
          135deg,
          var(--pw-accent-12),
          var(--pw-accent-4)
        );
        border: 1px solid var(--pw-accent-25);
      }
      .explanation svg {
        width: 18px;
        height: 18px;
        flex: none;
        margin-top: 1px;
        fill: var(--pw-accent);
      }
      .explanation p {
        margin: 0;
        font-size: 13.500px;
        line-height: 1.450;
      }

      /* Wide: the pool on the left, the rest beside and below it. */
      ${sized("(min-width: 620px)", "pw-wide", [
        [".pool", "grid-column:1;height:auto;min-height:230px"],
        [".gauges", "grid-column:2"],
        [".bottles", "grid-column:1"],
        [".probes", "grid-column:2"],
        [".big", "font-size:54px"],
      ])}
      ${sized("(max-width: 380px)", "pw-narrow", [
        ["ha-card", "padding:12px"],
        [".bottles", "grid-template-columns:1fr"],
        [".big", "font-size:38px"],
        [".pool", "height:170px"],
        [".reading", "font-size:23px"],
        [".boost span small", "display:none"],
      ])}
      /* Without the blur behind them, the chips over the water need more body. */
      ${unblurred([
        [".pool-actions .chip", "background:rgba(4,20,36,0.78)"],
        [".pool-actions .chip.bad", "background:rgba(110,14,32,0.82)"],
        [".boost", "background:linear-gradient(135deg,rgba(40,150,190,0.85),rgba(40,96,200,0.85))"],
        [".boost.active", "background:linear-gradient(135deg,rgba(214,150,20,0.9),rgba(214,96,20,0.9))"],
      ])}
      ${gapFallback([
        [".water-temp > * + *", "left", 4],
        [".pool-actions > * + *:not(.boost)", "left", 8],
        [".boost > * + *", "left", 8],
        [".gauge > * + *", "top", 4],
        [".trend svg", "right", 3],
        [".gauge-status > * + *", "left", 6],
        [".legend > span", "right", 14],
        [".legend span > i", "right", 5],
        [".bottle > * + *", "left", 12],
        [".bottle-level > .chip", "left", 6],
        [".probes > * + *", "top", 8],
        [".probe > * + *", "left", 10],
        [".explanation > * + *", "left", 10],
        [".gauge-name > * + *", "left", 5],
        [".manual > * + *", "top", 6],
        [".log > * + *", "left", 6],
        [".log label > * + *", "left", 6],
        [".small-button > svg", "right", 4],
        [".dose-detail > * + *", "left", 10],
        [".pump-dialog > * + *", "top", 8],
        [".dialog-actions > * + *", "left", 8],
        [".dialog-body .failed > * + *", "left", 5],
        [".unconfirmed > * + *", "left", 4],
      ])}
      @media (prefers-reduced-motion: reduce) {
        .wave,
        .caustics,
        .streak,
        .bubble,
        .spin {
          animation: none !important;
        }
        .rotor,
        .drop,
        .trail {
          animation: none !important;
        }
        .dosing.flow .bubble {
          opacity: 0.8;
          transform: translate(-10px, -40px);
        }
        .dosing.flow .b1,
        .dosing.flow .b4 {
          transform: translate(-16px, -62px);
        }
        .dosing.flow .b2,
        .dosing.flow .b5 {
          transform: translate(-4px, -22px);
        }
        .boost,
        .doser,
        .bottle-fill {
          transition: none;
        }
      }
    `,
  ];
}
