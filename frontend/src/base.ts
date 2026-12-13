/** What both cards share: the PoolWise config of their entry and its entities. */

import { LitElement, type PropertyValues } from "lit";

import { fetchConfig, isOn, numeric, usable } from "./data";
import type { HassEntity, HomeAssistant, PoolWiseConfig, Theme } from "./types";

const RETRY_MS = 30000;

interface BaseConfig {
  entry_id?: string;
  theme?: Theme;
}

export abstract class PoolWiseBase<C extends BaseConfig> extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
    _pool: { state: true },
    _failed: { state: true },
  };

  hass?: HomeAssistant;
  protected _config?: C;
  protected _pool?: PoolWiseConfig;
  protected _failed = false;

  private _loading = false;
  private _loadedEntry?: string | null;
  private _retryAt = 0;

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
    this._maybeLoad();
  }

  protected shouldUpdate(changed: PropertyValues): boolean {
    if (changed.size > 1 || !changed.has("hass")) return true;
    const previous = changed.get("hass") as HomeAssistant | undefined;
    if (!previous || !this.hass || !this._pool) return true;
    if (previous.locale?.language !== this.hass.locale?.language) return true;
    const ids = [
      ...Object.values(this._pool.entities),
      ...Object.values(this._pool.sources),
      ...this.extraEntities(),
    ];
    for (const id of ids) {
      if (id && previous.states[id] !== this.hass.states[id]) return true;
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

  /** Translated state of an entity, as Home Assistant shows it. */
  protected stateText(key: string): string | null {
    const state = this.entity(key);
    if (!state) return null;
    try {
      return this.hass?.formatEntityState?.(state) ?? state.state;
    } catch {
      return state.state;
    }
  }
}
