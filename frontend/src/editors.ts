/** Visual editors of both cards. */

import { LitElement, css, html, nothing, type TemplateResult } from "lit";

import { fetchEntries } from "./data";
import { resolveLanguage, t, type TextKey } from "./i18n";
import type { EntryInfo, HomeAssistant } from "./types";

type AnyConfig = Record<string, any>;

const STATUS_SECTIONS = [
  "show_pool",
  "show_gauges",
  "show_sparklines",
  "show_timeline",
  "show_bottles",
  "show_probes",
  "show_tasks",
  "show_care",
  "show_cost",
  "show_explanation",
  "show_pump_button",
];
const ANIMATIONS = ["off", "simple", "full"];
const WEATHER_MODES = ["auto", "always", "off"];
const EFFECTS = ["auto", "full", "light", "off"];
const CHART_SECTIONS = [
  "show_ph",
  "show_orp",
  "show_temperature",
  "show_consumption",
  "show_filtration",
  "show_ratio",
];
const RANGES = ["24h", "7d", "30d", "1y"];
const LANGUAGES = ["auto", "es", "en"];

abstract class PoolWiseEditorBase extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
    _entries: { state: true },
  };

  hass?: HomeAssistant;
  protected _config: AnyConfig = {};
  protected _entries?: EntryInfo[];
  private _asked = false;

  protected abstract sections: string[];
  protected abstract withRange: boolean;
  /** Whether the card has dose animations (the status card). */
  protected withDosing = false;

  setConfig(config: AnyConfig): void {
    this._config = { ...config };
  }

  protected willUpdate(): void {
    if (this.hass && !this._asked) {
      this._asked = true;
      fetchEntries(this.hass)
        .then((entries) => (this._entries = entries))
        .catch(() => (this._entries = []));
    }
  }

  private _set(key: string, value: unknown): void {
    const config: AnyConfig = { ...this._config };
    if (value === "" || value === undefined || value === null) delete config[key];
    else config[key] = value;
    // The defaults are left out too.
    if (key === "language" && value === "auto") delete config[key];
    // Sections are shown unless told otherwise: keep the YAML short.
    if (key.startsWith("show_") && value === true) delete config[key];
    if (key === "dosing_animation" && value === "simple") delete config[key];
    if (key === "force_animation" && value === false) delete config[key];
    if (key === "background_effects" && value === "auto") delete config[key];
    this._config = config;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config },
        bubbles: true,
        composed: true,
      }),
    );
  }

  /** The editor speaks the language of the card it edits. */
  private get _lang(): string {
    return resolveLanguage(this.hass, this._config.language);
  }

  private _entrySelector(): TemplateResult {
    const hass = this.hass;
    const lang = this._lang;
    const label = t(lang, "ed_entry");
    if (customElements.get("ha-selector")) {
      return html`<ha-selector
        .hass=${hass}
        .selector=${{ config_entry: { integration: "poolwise" } }}
        .value=${this._config.entry_id}
        .label=${label}
        .required=${false}
        @value-changed=${(event: CustomEvent) => {
          event.stopPropagation();
          this._set("entry_id", event.detail.value);
        }}
      ></ha-selector>`;
    }
    const entries = this._entries || [];
    return html`<label class="field">
      <span>${label}</span>
      <select
        @change=${(event: Event) => this._set("entry_id", (event.target as HTMLSelectElement).value)}
      >
        <option value="" ?selected=${!this._config.entry_id}>
          ${entries.length === 1 ? `${entries[0].title} ${t(lang, "ed_only_entry")}` : "—"}
        </option>
        ${entries.map(
          (entry) =>
            html`<option value=${entry.entry_id} ?selected=${entry.entry_id === this._config.entry_id}>
              ${entry.title}
            </option>`,
        )}
      </select>
    </label>`;
  }

  protected render(): TemplateResult {
    const hass = this.hass;
    if (!hass) return html``;
    const lang = this._lang;
    const config = this._config;
    return html`<div class="form">
      ${this._entrySelector()}
      <label class="field">
        <span>${t(lang, "ed_title")}</span>
        <input
          type="text"
          .value=${config.title || ""}
          @change=${(event: Event) => this._set("title", (event.target as HTMLInputElement).value.trim())}
        />
      </label>
      <label class="field">
        <span>${t(lang, "ed_theme")}</span>
        <select @change=${(event: Event) => this._set("theme", (event.target as HTMLSelectElement).value)}>
          <option value="glass" ?selected=${config.theme !== "auto"}>${t(lang, "ed_theme_glass")}</option>
          <option value="auto" ?selected=${config.theme === "auto"}>${t(lang, "ed_theme_auto")}</option>
        </select>
      </label>
      <label class="field">
        <span>${t(lang, "ed_language")}</span>
        <select @change=${(event: Event) => this._set("language", (event.target as HTMLSelectElement).value)}>
          ${LANGUAGES.map(
            (language) =>
              html`<option
                value=${language}
                ?selected=${(LANGUAGES.includes(config.language) ? config.language : "auto") === language}
              >
                ${t(lang, `ed_language_${language}` as TextKey)}
              </option>`,
          )}
        </select>
      </label>
      ${this.withRange
        ? html`<label class="field">
            <span>${t(lang, "ed_range")}</span>
            <select @change=${(event: Event) => this._set("range", (event.target as HTMLSelectElement).value)}>
              ${RANGES.map(
                (range) =>
                  html`<option value=${range} ?selected=${(config.range || "24h") === range}>
                    ${t(lang, `range_${range}` as TextKey)}
                  </option>`,
              )}
            </select>
          </label>`
        : nothing}
      ${this.withDosing
        ? html`<label class="field">
              <span>${t(lang, "ed_show_weather")}</span>
              <select
                @change=${(event: Event) => this._set("show_weather", (event.target as HTMLSelectElement).value)}
              >
                ${WEATHER_MODES.map(
                  (mode) =>
                    html`<option
                      value=${mode}
                      ?selected=${(config.show_weather === false || config.show_weather === "off"
                        ? "off"
                        : config.show_weather === "always"
                          ? "always"
                          : "auto") === mode}
                    >
                      ${t(lang, `ed_weather_${mode}` as TextKey)}
                    </option>`,
                )}
              </select>
            </label>
            <label class="field">
              <span>${t(lang, "ed_dosing_animation")}</span>
              <select
                @change=${(event: Event) => this._set("dosing_animation", (event.target as HTMLSelectElement).value)}
              >
                ${ANIMATIONS.map(
                  (level) =>
                    html`<option
                      value=${level}
                      ?selected=${(ANIMATIONS.includes(config.dosing_animation) ? config.dosing_animation : "simple") === level}
                    >
                      ${t(lang, `ed_anim_${level}` as TextKey)}
                    </option>`,
                )}
              </select>
            </label>
            <label class="check">
              <input
                type="checkbox"
                .checked=${config.force_animation === true}
                @change=${(event: Event) => this._set("force_animation", (event.target as HTMLInputElement).checked)}
              />
              <span>${t(lang, "ed_force_animation")}</span>
            </label>`
        : nothing}
      <label class="field">
        <span>${t(lang, "ed_background_effects")}</span>
        <select
          @change=${(event: Event) => this._set("background_effects", (event.target as HTMLSelectElement).value)}
        >
          ${EFFECTS.map(
            (level) =>
              html`<option
                value=${level}
                ?selected=${(EFFECTS.includes(config.background_effects) ? config.background_effects : "auto") === level}
              >
                ${t(lang, `ed_effects_${level}` as TextKey)}
              </option>`,
          )}
        </select>
      </label>
      <fieldset>
        <legend>${t(lang, "ed_sections")}</legend>
        ${this.sections.map(
          (section) =>
            html`<label class="check">
              <input
                type="checkbox"
                .checked=${config[section] !== false}
                @change=${(event: Event) => this._set(section, (event.target as HTMLInputElement).checked)}
              />
              <span>${t(lang, `ed_${section}` as TextKey)}</span>
            </label>`,
        )}
      </fieldset>
    </div>`;
  }

  static styles = css`
    .form {
      display: flex;
      flex-direction: column;
      gap: 16px;
      color: var(--primary-text-color);
    }
    .field {
      display: flex;
      flex-direction: column;
      gap: 6px;
      font-size: 13px;
    }
    .field > span,
    legend {
      color: var(--secondary-text-color);
      font-size: 12px;
    }
    input[type="text"],
    select {
      font: inherit;
      font-size: 14px;
      color: var(--primary-text-color);
      background: var(--input-fill-color, var(--secondary-background-color, transparent));
      border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.4));
      border-radius: 8px;
      padding: 10px 12px;
      min-height: 42px;
      box-sizing: border-box;
    }
    input[type="text"]:focus,
    select:focus {
      outline: 2px solid var(--primary-color);
      outline-offset: -1px;
    }
    fieldset {
      border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.4));
      border-radius: 8px;
      margin: 0;
      padding: 8px 12px 12px;
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
      gap: 6px 12px;
    }
    .check {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 14px;
      min-height: 32px;
      cursor: pointer;
    }
    .check input {
      width: 18px;
      height: 18px;
      accent-color: var(--primary-color);
    }
  `;
}

export class PoolWiseCardEditor extends PoolWiseEditorBase {
  protected sections = STATUS_SECTIONS;
  protected withRange = false;
  protected withDosing = true;
}

export class PoolWiseChartCardEditor extends PoolWiseEditorBase {
  protected sections = CHART_SECTIONS;
  protected withRange = true;
}
