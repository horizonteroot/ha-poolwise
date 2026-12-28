/** Minimal types of what the cards use from Home Assistant. */

export interface HassEntity {
  entity_id: string;
  state: string;
  attributes: Record<string, any>;
  last_changed?: string;
  last_updated?: string;
}

export interface HomeAssistant {
  states: Record<string, HassEntity>;
  language?: string;
  locale?: { language: string };
  config?: { language?: string };
  themes?: { darkMode?: boolean };
  callWS<T>(message: Record<string, unknown>): Promise<T>;
  callService(
    domain: string,
    service: string,
    data?: Record<string, unknown>,
    target?: Record<string, unknown>,
    notifyOnError?: boolean,
    returnResponse?: boolean,
  ): Promise<unknown>;
  formatEntityState?(stateObj: HassEntity, state?: string): string;
}

export interface ProbeSettings {
  setpoint: number;
  band_low: number;
  band_high: number;
  alarm_low: number;
  alarm_high: number;
  valid_min: number;
  valid_max: number;
}

export interface PoolWiseConfig {
  entry_id: string;
  title: string;
  version?: string;
  entities: Record<string, string>;
  sources: {
    pump: string | null;
    pump_running: string | null;
    air_temperature: string | null;
    plan: string | null;
    acid_pump_state: string | null;
    chlorine_pump_state: string | null;
    /** The raw probes, before PoolWise validates them. */
    ph?: string | null;
    orp?: string | null;
    water_temperature?: string | null;
    /** Weather entity: its state is the condition. */
    weather?: string | null;
  };
  settings: {
    ph: ProbeSettings;
    orp: ProbeSettings;
    day_start: string;
    deadline: string;
    /** Minutes of pump before a reading counts as valid. */
    min_flow_minutes?: number;
    temperature_min_run?: number;
    /** What each product has: a peristaltic pump, a bottle to draw. */
    dosing?: Partial<Record<Product, { pump?: boolean; bottle?: boolean }>>;
    /** Priming a peristaltic pump: millilitres of a run, and its longest time. */
    prime?: { volume_ml: number; max_minutes: number };
  };
  /** The integration can read the test kit from a photo. */
  kit_photo?: { ai?: boolean };
}

/** A point of a photo, as fractions of its width and its height. */
export type KitPoint = [number, number];
/** Where the tubes of the kit and the strips of their scales are. */
export type KitPositions = Record<string, { tube: KitPoint; strips: KitPoint[] }>;

/** A photo taken in by the integration (`poolwise/kit_photo/upload`). */
export interface KitPhoto {
  photo_id: string;
  width: number;
  height: number;
  profile: { key: string; tubes: Array<{ key: string; scale: number[] }> };
  /** The marks to put: where the kit was found, else those of the last photo. */
  positions: KitPositions | null;
  /** Where `positions` come from. */
  source?: "located" | "template" | null;
  /** What looking for the kit in the photo gave; null when its geometry is not known. */
  located?: KitLocated | null;
  /** Where the geometry of the kit comes from; null: marked by hand until learned. */
  geometry?: "factory" | "learned" | null;
  ai: boolean;
  tolerances: Record<string, number>;
}

/** The kit as it was found in a photo. */
export interface KitLocated {
  confidence: "high" | "medium" | "low";
  /** Angle of the pH scale on the photo, in degrees. */
  angle: number | null;
  /** Width of a strip, in pixels of the photo that was sent. */
  strip_px: number | null;
  mirrored: boolean;
  /** Keys of the marks that are not sure ("ph:0", "ph:-1" for the tube). */
  doubtful: string[];
  reason: "no_kit" | "mirrored" | "covered" | "cut" | null;
}

export interface KitTubeReading {
  value: number | null;
  uncertainty: number | null;
  between?: [number, number];
  nearest?: number;
  /**
   * No value, but the strip it is at least at: deeper than the last strip,
   * with no upper end (the last strip is not a cap).
   */
  range?: [number, number | null] | null;
  /** No value: above the scale, whose last strip this is. */
  above?: number | null;
  quality?: "good" | "poor";
  /** The colour of the liquid and of each strip, as measured (#rrggbb). */
  colour?: string;
  strips?: string[];
  issues: string[];
  warnings: string[];
}

/** The reading of a photo (`poolwise/kit_photo/analyze`). */
export interface KitResult {
  photo_id: string;
  verdict: "local" | "agree" | "disagree" | "ai_failed" | "retake";
  /** A good reading: logged without asking twice. */
  can_log: boolean;
  /** Not a good one: it can still be logged, and is kept as doubtful. */
  doubtful?: boolean;
  logged: boolean;
  /** What was read, to correct and log; null where nothing was read. */
  values: Record<string, number | null> | null;
  /** Each tube by itself: one may be good when the other is not. */
  tubes?: Record<string, { doubtful: boolean; range: [number, number | null] | null; above?: number | null }>;
  local: {
    quality: "good" | "poor";
    issues: string[];
    warnings: string[];
    /** The marks each issue is about. */
    marks?: Record<string, string[]>;
    tubes: Record<string, KitTubeReading>;
  };
  ai: {
    ph?: number | null;
    free_chlorine?: number | null;
    confidence?: number | null;
    notes?: string | null;
    error?: string | null;
  } | null;
}

export type Product = "acid" | "chlorine";
export type DosingAnimation = "off" | "simple" | "full";
/** Waves and blur: all of them, a cheap version, none, or what the device can take. */
export type BackgroundEffects = "auto" | "full" | "light" | "off";
export type DoseOrigin = "poolwise_auto" | "poolwise_manual" | "external" | "manual_log";

/** One dose of the log of the integration (`poolwise/doses`). */
export interface DoseRecord {
  product: Product;
  started_at: string;
  ended_at?: string | null;
  volume_ml: number;
  target_ml?: number | null;
  origin?: DoseOrigin | string | null;
  response?: number | null;
}

export interface EntryInfo {
  entry_id: string;
  title: string;
}

export type Theme = "glass" | "auto";
export type LanguageOption = "auto" | "es" | "en";
export type ChartRange = "24h" | "7d" | "30d" | "1y";

export interface StatusCardConfig {
  type: string;
  entry_id?: string;
  title?: string;
  theme?: Theme;
  language?: LanguageOption;
  show_pool?: boolean;
  show_gauges?: boolean;
  show_sparklines?: boolean;
  show_timeline?: boolean;
  show_bottles?: boolean;
  show_probes?: boolean;
  /** What PoolWise needs you to do, and the calibration assistant. */
  show_tasks?: boolean;
  show_explanation?: boolean;
  /** Swimming, SolarSplit, water balance, filter, chlorine by hand. */
  show_care?: boolean;
  /**
   * The weather: auto (the section only when there is something to tell),
   * always or off. true and false, of older cards, mean auto and off.
   */
  show_weather?: boolean | "auto" | "always" | "off";
  /** What the pool costs: today and this month, electricity and product. */
  show_cost?: boolean;
  /** The pump pill as a button: boost, cancel the boost, or why it runs. */
  show_pump_button?: boolean;
  background_effects?: BackgroundEffects;
  /** Dose animations: off, simple (bubbles) or full (dosers too). */
  dosing_animation?: DosingAnimation;
  /** Keep the level asked for even on a device that looks slow. */
  force_animation?: boolean;
}

export interface ChartCardConfig {
  type: string;
  entry_id?: string;
  title?: string;
  theme?: Theme;
  language?: LanguageOption;
  range?: ChartRange;
  show_ph?: boolean;
  show_orp?: boolean;
  show_temperature?: boolean;
  show_consumption?: boolean;
  show_filtration?: boolean;
  /** Evolution of the learned response to the doses. */
  show_ratio?: boolean;
  background_effects?: BackgroundEffects;
}

/** One point of a series: time in ms and value. */
export interface Point {
  t: number;
  v: number;
  lo?: number;
  hi?: number;
}

/** A time span in ms. */
export interface Span {
  start: number;
  end: number;
}
