/** What both cards share: the PoolWise config of their entry and its entities. */

import { LitElement, html, type PropertyValues, type TemplateResult } from "lit";

import { fetchConfig, isOn, numeric, usable } from "./data";
import { oldWebView, onSlowDevice, reducedMotion, slowDevice } from "./device";
import { profileLanguage, resolveLanguage, sameLanguage, stateLabel, t } from "./i18n";
import type { BackgroundEffects, HassEntity, HomeAssistant, PoolWiseConfig, Theme } from "./types";

const RETRY_MS = 30000;

interface BaseConfig {
  entry_id?: string;
  theme?: Theme;
  language?: string;
  background_effects?: BackgroundEffects;
}

/** What the card showed the last time it was drawn. */
interface Drawn {
  /** The watched entity IDs, in order. */
  ids: string[];
  /** The state object of each of them. */
  states: Array<HassEntity | undefined>;
  /** Language of the texts and language of the user profile. */
  language: string;
  profile: string | undefined;
}

const CONTAINER_QUERIES =
  typeof CSS !== "undefined" &&
  typeof CSS.supports === "function" &&
  CSS.supports("container-type", "inline-size");

let flexGap: boolean | undefined;

/** Whether `gap` works in flex containers (it came later than in grids). */
function supportsFlexGap(): boolean {
  if (flexGap === undefined) {
    if (!document.body) return true;
    const probe = document.createElement("div");
    probe.style.cssText =
      "display:flex;flex-direction:column;row-gap:1px;position:absolute;visibility:hidden";
    probe.appendChild(document.createElement("div"));
    probe.appendChild(document.createElement("div"));
    document.body.appendChild(probe);
    flexGap = probe.scrollHeight === 1;
    document.body.removeChild(probe);
  }
  return flexGap;
}

export abstract class PoolWiseBase<C extends BaseConfig> extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
    _pool: { state: true },
    _failed: { state: true },
    _slow: { state: true },
  };

  hass?: HomeAssistant;
  protected _config?: C;
  protected _pool?: PoolWiseConfig;
  protected _failed = false;
  /** The device turned out to be slow: effects and animations step down. */
  protected _slow = slowDevice() === true;

  private _loading = false;
  private _loadedEntry?: string | null;
  private _retryAt = 0;
  private _sizer?: ResizeObserver;
  private _lastError?: string;
  private _stopListening?: () => void;
  /**
   * What the last drawing showed. A new `hass` is compared with this and
   * not with the `hass` before it: since Home Assistant 2027.1 `hass.states`
   * may be a live view, where the old and the new `hass` read the same.
   */
  private _drawn?: Drawn;

  /** Card widths, in pixels, from which it is wide and up to which it is narrow. */
  protected abstract breakpoints: { wide: number; narrow: number };

  /** The card itself; `render` wraps it so that a failure does not blank it. */
  protected abstract renderCard(): TemplateResult;

  /** Language of the texts: the option of the card, or the one of Home Assistant. */
  protected get _lang(): string {
    return resolveLanguage(this.hass, this._config?.language);
  }

  connectedCallback(): void {
    super.connectedCallback();
    if (slowDevice() === true) this._slow = true;
    this._stopListening = onSlowDevice(() => {
      this._slow = true;
    });
    if (!supportsFlexGap()) this.classList.add("pw-no-gap");
    // Without container queries the card measures itself and says so with
    // classes that the styles understand.
    if (!CONTAINER_QUERIES && "ResizeObserver" in window && !this._sizer) {
      this._sizer = new ResizeObserver((entries) => {
        const width = entries[0].contentRect.width;
        if (!width) return;
        this.classList.toggle("pw-wide", width >= this.breakpoints.wide);
        this.classList.toggle("pw-narrow", width <= this.breakpoints.narrow);
      });
      this._sizer.observe(this);
    }
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this._stopListening?.();
    this._stopListening = undefined;
    if (this._sizer) {
      this._sizer.disconnect();
      this._sizer = undefined;
    }
  }

  protected render(): TemplateResult {
    this._drawn = this._snapshot();
    try {
      const result = this.renderCard();
      this._lastError = undefined;
      return result;
    } catch (error) {
      const detail = error instanceof Error ? error.message : String(error);
      if (detail !== this._lastError) {
        this._lastError = detail;
        console.error("PoolWise: the card could not be drawn", error);
      }
      return html`<ha-card>
        <div class="message">
          <b>${t(this._lang, "render_error")}</b>
          <code>${detail}</code>
        </div>
      </ha-card>`;
    }
  }

  /** Whether the language of the texts changed since the card was drawn. */
  protected languageChanged(): boolean {
    const drawn = this._drawn;
    if (!drawn) return true;
    return (
      drawn.language !== resolveLanguage(this.hass, this._config?.language) ||
      drawn.profile !== profileLanguage(this.hass)
    );
  }

  /** The entities whose changes redraw the card. */
  private _watched(): string[] {
    if (!this._pool) return [];
    const ids: string[] = [];
    const all = [
      ...Object.values(this._pool.entities),
      ...Object.values(this._pool.sources),
      ...this.extraEntities(),
    ];
    for (const id of all) {
      if (id) ids.push(id);
    }
    return ids;
  }

  private _snapshot(): Drawn {
    const ids = this._watched();
    const states = this.hass ? this.hass.states : undefined;
    return {
      ids,
      states: ids.map((id) => (states ? states[id] : undefined)),
      language: resolveLanguage(this.hass, this._config?.language),
      profile: profileLanguage(this.hass),
    };
  }

  /** Entities, besides those of PoolWise, whose changes redraw the card. */
  protected extraEntities(): Array<string | null | undefined> {
    return [];
  }

  /** Called once the config of the entry is known (and when it changes). */
  protected poolReady(): void {}

  protected willUpdate(changed: PropertyValues): void {
    if (changed.has("_config")) {
      const theme = this._config?.theme === "auto" ? "auto" : "glass";
      if (this.getAttribute("theme") !== theme) this.setAttribute("theme", theme);
    }
    const effects = this.effects();
    if (this.getAttribute("effects") !== effects) this.setAttribute("effects", effects);
    this._maybeLoad();
  }

  /**
   * Waves and blur in use. The option of the card or, with `auto`, what the
   * device can take: nothing with reduced motion, the light version on a
   * slow device or an old Android WebView, everything otherwise.
   */
  protected effects(): Exclude<BackgroundEffects, "auto"> {
    const option = this._config?.background_effects;
    if (option === "full" || option === "light" || option === "off") return option;
    if (reducedMotion()) return "off";
    if (this._slow || slowDevice() === true || oldWebView()) return "light";
    return "full";
  }

  /** Tell the styles whether the Home Assistant theme is dark. */
  protected syncDark(): void {
    const dark = this.hass?.themes?.darkMode === true;
    if (this.hasAttribute("dark") !== dark) this.toggleAttribute("dark", dark);
  }

  protected shouldUpdate(changed: PropertyValues): boolean {
    this.syncDark();
    if (changed.size > 1 || !changed.has("hass")) return true;
    const drawn = this._drawn;
    if (!drawn || !changed.get("hass") || !this.hass || !this._pool) return true;
    if (this.languageChanged()) return true;
    const ids = this._watched();
    if (ids.length !== drawn.ids.length) return true;
    const states = this.hass.states;
    for (let i = 0; i < ids.length; i++) {
      if (ids[i] !== drawn.ids[i] || states[ids[i]] !== drawn.states[i]) return true;
    }
    return false;
  }

  private _maybeLoad(): void {
    if (!this.hass || !this._config || this._loading) return;
    const wanted = this._config.entry_id || null;
    if (this._pool && this._loadedEntry === wanted) return;
    if (this._failed && this._loadedEntry === wanted && Date.now() < this._retryAt) {
      return;
    }
    this._loading = true;
    this._loadedEntry = wanted;
    fetchConfig(this.hass, wanted || undefined)
      .then((pool) => {
        this._pool = pool;
        this._failed = false;
        this.poolReady();
      })
      .catch(() => {
        this._pool = undefined;
        this._failed = true;
        this._retryAt = Date.now() + RETRY_MS;
        window.setTimeout(() => this.requestUpdate(), RETRY_MS + 100);
      })
      .finally(() => {
        this._loading = false;
      });
  }

  /** Entity ID of a PoolWise entity key. */
  protected eid(key: string): string | undefined {
    return this._pool?.entities[key];
  }

  protected entity(key: string): HassEntity | undefined {
    return usable(this.hass, this.eid(key));
  }

  protected value(key: string): number | null {
    return numeric(this.hass, this.eid(key));
  }

  protected on(key: string): boolean | null {
    return isOn(this.hass, this.eid(key));
  }

  /**
   * Translated state of an entity. Home Assistant translates it into the
   * language of the user profile; when the card speaks another one, the card
   * names the state itself.
   */
  protected stateText(key: string): string | null {
    const state = this.entity(key);
    if (!state) return null;
    const own = stateLabel(this._lang, key, state.state);
    if (own && !sameLanguage(this._lang, profileLanguage(this.hass))) return own;
    try {
      return this.hass?.formatEntityState?.(state) ?? own ?? state.state;
    } catch {
      return own ?? state.state;
    }
  }
}
