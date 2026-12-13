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
  };
  settings: {
    ph: ProbeSettings;
    orp: ProbeSettings;
    day_start: string;
    deadline: string;
    /** Minutes of pump before a reading counts as valid. */
    min_flow_minutes?: number;
    temperature_min_run?: number;
  };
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
  show_explanation?: boolean;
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
