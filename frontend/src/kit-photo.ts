/**
 * poolwise-kit-photo: read the test kit from a photo.
 *
 * Opens the camera of the phone, sends the photo to PoolWise, lets the user
 * say where the tubes and the strips of their scales are (the first time;
 * afterwards the marks of the last photo are proposed), shows what PoolWise
 * reads and logs it when the user says so. What was read can always be
 * corrected and logged: a photo that is not good says what failed and asks
 * once more before it is logged, as doubtful. In its manual mode there is no
 * photo: only the two values the user read on the kit.
 */

import { LitElement, css, html, nothing, type TemplateResult } from "lit";

import { num, t, type TextKey } from "./i18n";
import type { HomeAssistant, KitPhoto, KitPoint, KitResult } from "./types";

/** Longest side of the photo that is sent: more adds nothing to a colour. */
const MAX_SIDE = 1600;
/** A websocket message of Home Assistant holds 4 MiB: the photo stays well under. */
const MAX_LENGTH = 3000000;
const TUBES = ["free_chlorine", "ph"];

type Stage = "tips" | "uploading" | "marking" | "analysing" | "result" | "manual" | "logged";
/** What a value of the kit may be: the same limits as the action that logs it. */
const LIMITS: Record<string, [number, number]> = { free_chlorine: [0, 50], ph: [0, 14] };

/** One thing to point at on the photo: a tube, or a strip of its scale. */
interface Mark {
  tube: string;
  /** -1: the tube itself; else the index of the strip in the scale. */
  strip: number;
  value?: number;
}

function loadImage(url: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error("not an image"));
    image.src = url;
  });
}

/** As much of a file as may hold the EXIF data of a photo. */
const EXIF_BYTES = 262144;
/**
 * A JPEG of 2 × 1 pixels whose EXIF data says "turn me a quarter": a
 * browser that draws photos upright reads it as 1 × 2.
 */
const TURNED =
  "data:image/jpeg;base64,/9j/4QAiRXhpZgAASUkqAAgAAAABABIBAwABAAAABgAAAAAAAAD/2wBDACgcHiMeGSgjISMtKygwPGRBPDc3PHtYXUlkkYCZlo+AjIqgtObDoKrarYqMyP/L2u71////m8H////6/+b9//j/2wBDASstLTw1PHZBQXb4pYyl+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj/wAARCAABAAIDASIAAhEBAxEB/8QAFAABAAAAAAAAAAAAAAAAAAAAAP/EABQQAQAAAAAAAAAAAAAAAAAAAAD/xAAUAQEAAAAAAAAAAAAAAAAAAAAA/8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAwDAQACEQMRAD8AAA//2Q==";

/**
 * How a photo must be turned to stand upright, from its EXIF data: 1 (as it
 * is) to 8. A phone keeps the pixels as its sensor gave them and writes
 * down how it was held. 1 for anything that is not a JPEG that says so.
 */
export function exifOrientation(bytes: Uint8Array): number {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const size = view.byteLength;
  if (size < 4 || view.getUint16(0) !== 0xffd8) return 1;
  let offset = 2;
  while (offset + 4 <= size) {
    if (view.getUint8(offset) !== 0xff) return 1;
    const marker = view.getUint8(offset + 1);
    // The image itself starts: no EXIF data before it.
    if (marker === 0xda || marker === 0xd9) return 1;
    const length = view.getUint16(offset + 2);
    if (length < 2) return 1;
    const start = offset + 4;
    if (marker === 0xe1 && start + 14 <= size && view.getUint32(start) === 0x45786966 && view.getUint16(start + 4) === 0) {
      const tiff = start + 6;
      const order = view.getUint16(tiff);
      if (order !== 0x4949 && order !== 0x4d4d) return 1;
      const little = order === 0x4949;
      const directory = tiff + view.getUint32(tiff + 4, little);
      if (directory + 2 > size) return 1;
      const entries = view.getUint16(directory, little);
      for (let index = 0; index < entries; index += 1) {
        const entry = directory + 2 + index * 12;
        if (entry + 12 > size) return 1;
        if (view.getUint16(entry, little) === 0x0112) {
          const value = view.getUint16(entry + 8, little);
          return value >= 1 && value <= 8 ? value : 1;
        }
      }
      return 1;
    }
    offset = start + length - 2;
  }
  return 1;
}

function readStart(file: Blob): Promise<Uint8Array> {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => resolve(new Uint8Array(reader.result as ArrayBuffer));
    reader.onerror = () => resolve(new Uint8Array(0));
    reader.readAsArrayBuffer(file.slice(0, EXIF_BYTES));
  });
}

let upright: Promise<boolean> | undefined;
/** Whether this browser draws a photo as its EXIF data says to hold it. */
function drawsUpright(): Promise<boolean> {
  upright ??= loadImage(TURNED).then(
    (image) => image.naturalWidth === 1 && image.naturalHeight === 2,
    () => false,
  );
  return upright;
}

/**
 * The photo as a JPEG data URL, upright and no larger than needed, whether
 * it comes from the camera or from the photo library. A current browser
 * draws it as its EXIF data says; for one that does not, it is turned
 * here. Either way the marks and the colours PoolWise sees are the ones on
 * screen.
 */
export async function preparePhoto(file: Blob): Promise<string> {
  const url = URL.createObjectURL(file);
  try {
    const [image, start, turnedAlready] = await Promise.all([loadImage(url), readStart(file), drawsUpright()]);
    const width = image.naturalWidth;
    const height = image.naturalHeight;
    if (!width || !height) throw new Error("not an image");
    const orientation = turnedAlready ? 1 : exifOrientation(start);
    const scale = Math.min(1, MAX_SIDE / Math.max(width, height));
    const w = Math.max(1, Math.round(width * scale));
    const h = Math.max(1, Math.round(height * scale));
    const sideways = orientation >= 5;
    const canvas = document.createElement("canvas");
    canvas.width = sideways ? h : w;
    canvas.height = sideways ? w : h;
    const context = canvas.getContext("2d");
    if (!context) throw new Error("no canvas");
    const turns: Record<number, [number, number, number, number, number, number]> = {
      2: [-1, 0, 0, 1, w, 0],
      3: [-1, 0, 0, -1, w, h],
      4: [1, 0, 0, -1, 0, h],
      5: [0, 1, 1, 0, 0, 0],
      6: [0, 1, -1, 0, h, 0],
      7: [0, -1, -1, 0, h, w],
      8: [0, -1, 1, 0, 0, w],
    };
    const turn = turns[orientation];
    if (turn) context.transform(...turn);
    context.drawImage(image, 0, 0, w, h);
    let encoded = canvas.toDataURL("image/jpeg", 0.92);
    for (const quality of [0.8, 0.6, 0.4]) {
      if (encoded.length <= MAX_LENGTH) break;
      encoded = canvas.toDataURL("image/jpeg", quality);
    }
    return encoded;
  } finally {
    URL.revokeObjectURL(url);
  }
}

export class PoolWiseKitPhoto extends LitElement {
  /** How a file becomes the photo that is sent (also for the tests). */
  static prepare = preparePhoto;

  static properties = {
    hass: { attribute: false },
    entryId: { attribute: false },
    language: { attribute: false },
    mode: { attribute: false },
    task: { attribute: false },
    _stage: { state: true },
    _values: { state: true },
    _confirm: { state: true },
    _logged: { state: true },
    _image: { state: true },
    _photo: { state: true },
    _points: { state: true },
    _active: { state: true },
    _result: { state: true },
    _error: { state: true },
    _busy: { state: true },
  };

  hass?: HomeAssistant;
  entryId?: string;
  language = "en";
  /** "photo": read the kit from a photo; "manual": only the two values. */
  mode: "photo" | "manual" = "photo";
  /** Whether a task waits for this reading: logging it closes the task. */
  task = false;

  private _stage: Stage = "tips";
  /** The values to log, as the user sees and corrects them. */
  private _values: Record<string, string> = {};
  /** A doubtful photo is being logged: asked once more. */
  private _confirm = false;
  private _logged: Record<string, number> = {};
  /** What PoolWise said of the reading logged, when it checked nothing. */
  private _notes: string[] = [];
  /** Whether a task was waiting when the reading was logged: it is closed by now. */
  private _taskClosed = false;
  private _image = "";
  private _photo: KitPhoto | null = null;
  /** Where each mark is, by its key; missing: not placed yet. */
  private _points: Record<string, KitPoint> = {};
  private _active = 0;
  private _result: KitResult | null = null;
  private _error: TextKey | null = null;
  private _busy = false;

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this._discard();
  }

  protected willUpdate(changed: Map<string, unknown>): void {
    if (!changed.has("mode")) return;
    this._discard();
    this._result = null;
    this._error = null;
    this._confirm = false;
    this._values = {};
    this._stage = this.mode === "manual" ? "manual" : "tips";
  }

  /** Whether a photo was read and what it said was not logged. */
  get unsaved(): boolean {
    return this._stage === "result";
  }

  private _t(key: TextKey, values: Record<string, string | number> = {}): string {
    return t(this.language, key, values);
  }

  /** The marks of the kit, in the order they are asked for. */
  private _marks(): Mark[] {
    const marks: Mark[] = [];
    for (const tube of this._photo?.profile.tubes ?? []) {
      const last = tube.scale.length - 1;
      marks.push({ tube: tube.key, strip: -1 });
      // The two ends first: the strips in between are then proposed.
      marks.push({ tube: tube.key, strip: 0, value: tube.scale[0] });
      marks.push({ tube: tube.key, strip: last, value: tube.scale[last] });
      for (let index = 1; index < last; index++) {
        marks.push({ tube: tube.key, strip: index, value: tube.scale[index] });
      }
    }
    return marks;
  }

  private _key(mark: Mark): string {
    return `${mark.tube}:${mark.strip}`;
  }

  private _tubeName(tube: string): string {
    return TUBES.includes(tube) ? this._t(`kit_${tube}` as TextKey) : tube;
  }

  private _markName(mark: Mark): string {
    const name = this._tubeName(mark.tube);
    return mark.strip < 0
      ? this._t("kit_tube", { name })
      : this._t("kit_strip", { name, value: num(this.language, mark.value, 1) });
  }

  // --- photo -----------------------------------------------------------------
  private async _picked(event: Event): Promise<void> {
    const input = event.target as HTMLInputElement;
    const file = input.files && input.files[0];
    input.value = "";
    if (!file || !this.hass) return;
    this._discard();
    this._error = null;
    this._result = null;
    this._stage = "uploading";
    try {
      const image = await preparePhoto(file);
      const photo = await this.hass.callWS<KitPhoto>({
        type: "poolwise/kit_photo/upload",
        entry_id: this.entryId,
        image,
      });
      this._image = image;
      this._photo = photo;
      this._points = {};
      if (photo.positions) {
        for (const [tube, where] of Object.entries(photo.positions)) {
          this._points[`${tube}:-1`] = where.tube;
          where.strips.forEach((point, index) => {
            this._points[`${tube}:${index}`] = point;
          });
        }
      }
      this._active = this._nextMissing(0);
      this._stage = "marking";
    } catch (error) {
      this._fail(error);
      this._stage = "tips";
    }
  }

  private _fail(error: unknown): void {
    const code = (error as { code?: string } | null)?.code;
    this._error =
      code === "kit_photo_not_found"
        ? "kit_error_expired"
        : code === "kit_photo_invalid" || (error instanceof Error && error.message === "not an image")
          ? "kit_error_invalid"
          : "kit_error";
  }

  /** Tell PoolWise the photo is done with: it is deleted there. */
  private _discard(): void {
    const photo = this._photo;
    this._photo = null;
    this._image = "";
    if (!photo || !this.hass) return;
    Promise.resolve(
      this.hass.callWS({
        type: "poolwise/kit_photo/discard",
        entry_id: this.entryId,
        photo_id: photo.photo_id,
      }),
    ).catch(() => undefined);
  }

  private _close(): void {
    const unsaved = this.unsaved;
    this._discard();
    this._stage = this.mode === "manual" ? "manual" : "tips";
    this._result = null;
    this._error = null;
    this._confirm = false;
    this._values = {};
    this.dispatchEvent(new CustomEvent("kit-closed", { bubbles: true, composed: true, detail: { unsaved } }));
  }

  /** The values of a reading as the text of their fields. */
  private _fill(values: Record<string, number | null> | null): void {
    const filled: Record<string, string> = {};
    for (const tube of TUBES) {
      const value = values ? values[tube] : null;
      filled[tube] = typeof value === "number" ? String(value).replace(".", this.language === "es" ? "," : ".") : "";
    }
    this._values = filled;
    this._confirm = false;
  }

  /** The values of the fields as numbers; null when one of them is wrong or all are empty. */
  private _entered(): Record<string, number> | null {
    const entered: Record<string, number> = {};
    for (const tube of TUBES) {
      const text = (this._values[tube] ?? "").trim().replace(",", ".");
      if (!text) continue;
      const value = Number(text);
      const [low, high] = LIMITS[tube];
      if (!Number.isFinite(value) || value < low || value > high) return null;
      entered[tube] = value;
    }
    return Object.keys(entered).length ? entered : null;
  }

  // --- marks -----------------------------------------------------------------
  private _nextMissing(from: number): number {
    const marks = this._marks();
    for (let offset = 0; offset < marks.length; offset++) {
      const index = (from + offset) % marks.length;
      if (!this._points[this._key(marks[index])]) return index;
    }
    return -1;
  }

  private _missing(): number {
    return this._marks().filter((mark) => !this._points[this._key(mark)]).length;
  }

  private _place(event: MouseEvent): void {
    const marks = this._marks();
    const mark = marks[this._active];
    if (!mark) return;
    const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
    if (!box.width || !box.height) return;
    const clamp = (value: number) => Math.min(1, Math.max(0, value));
    const point: KitPoint = [
      Number(clamp((event.clientX - box.left) / box.width).toFixed(4)),
      Number(clamp((event.clientY - box.top) / box.height).toFixed(4)),
    ];
    const points = { ...this._points, [this._key(mark)]: point };
    // Both ends of a scale are placed: propose the strips in between,
    // evenly spaced, where they are not placed yet.
    const tube = this._photo?.profile.tubes.find((item) => item.key === mark.tube);
    if (tube && mark.strip >= 0) {
      const last = tube.scale.length - 1;
      const first = points[`${mark.tube}:0`];
      const end = points[`${mark.tube}:${last}`];
      if (first && end) {
        for (let index = 1; index < last; index++) {
          const key = `${mark.tube}:${index}`;
          if (points[key]) continue;
          const share = index / last;
          points[key] = [
            Number((first[0] + share * (end[0] - first[0])).toFixed(4)),
            Number((first[1] + share * (end[1] - first[1])).toFixed(4)),
          ];
        }
      }
    }
    this._points = points;
    this._active = this._nextMissingIn(points, this._active + 1);
  }

  private _nextMissingIn(points: Record<string, KitPoint>, from: number): number {
    const marks = this._marks();
    for (let offset = 0; offset < marks.length; offset++) {
      const index = (from + offset) % marks.length;
      if (!points[this._key(marks[index])]) return index;
    }
    return -1;
  }

  private async _analyse(): Promise<void> {
    const photo = this._photo;
    if (!photo || !this.hass || this._missing() > 0) return;
    const positions: Record<string, { tube: KitPoint; strips: KitPoint[] }> = {};
    for (const tube of photo.profile.tubes) {
      positions[tube.key] = {
        tube: this._points[`${tube.key}:-1`],
        strips: tube.scale.map((_value, index) => this._points[`${tube.key}:${index}`]),
      };
    }
    this._error = null;
    this._stage = "analysing";
    try {
      this._result = await this.hass.callWS<KitResult>({
        type: "poolwise/kit_photo/analyze",
        entry_id: this.entryId,
        photo_id: photo.photo_id,
        positions,
      });
      this._fill(this._result.values);
      if (this._result.logged) {
        this._photo = null;
        this._logged = this._entered() ?? {};
        this._taskClosed = this.task;
        this._stage = "logged";
      } else {
        this._stage = "result";
      }
    } catch (error) {
      this._fail(error);
      if (this._error === "kit_error_expired") {
        this._photo = null;
        this._image = "";
        this._stage = "tips";
      } else {
        this._stage = "marking";
      }
    }
  }

  /** Whether the reading on screen is one to ask twice about before it is logged. */
  private _doubtful(): boolean {
    const result = this._result;
    return this.mode !== "manual" && Boolean(result) && !result!.can_log;
  }

  /**
   * Log the values of the fields. A doubtful photo asks once more first;
   * `sure` is the answer to that.
   */
  private async _log(sure = false): Promise<void> {
    if (!this.hass || this._busy) return;
    const manual = this.mode === "manual";
    if (!manual && !this._result) return;
    const values = this._entered();
    if (!values) {
      this._error = "kit_error_values";
      return;
    }
    this._error = null;
    const doubtful = this._doubtful();
    if (doubtful && !sure) {
      this._confirm = true;
      return;
    }
    this._busy = true;
    try {
      // The answer says whether the reading could check the probes; an
      // older Home Assistant gives none, and nothing is said then.
      const answer = (await this.hass.callService(
        "poolwise",
        "log_water_test",
        {
          config_entry_id: this.entryId,
          ...values,
          source: manual ? "kit" : "photo",
          ...(doubtful ? { doubtful: true } : {}),
        },
        undefined,
        true,
        true,
      )) as { response?: { notes?: unknown } } | undefined;
      const notes = answer?.response?.notes;
      this._notes = Array.isArray(notes) ? notes.filter((note): note is string => typeof note === "string") : [];
      this._discard();
      this._logged = values;
      this._taskClosed = this.task;
      this._confirm = false;
      this._stage = "logged";
    } catch {
      this._error = "kit_error_log";
    } finally {
      this._busy = false;
    }
  }

  // --- drawing ---------------------------------------------------------------
  protected render(): TemplateResult {
    return html`<div class="kit">
      <div class="head">
        <b>${this._t(this.mode === "manual" ? "kit_manual_title" : "kit_title")}</b>
        <button type="button" class="button close" @click=${this._close}>${this._t("kit_close")}</button>
      </div>
      ${this._error ? html`<div class="error" role="alert">${this._t(this._error)}</div>` : nothing}
      ${this._renderStage()}
    </div>`;
  }

  private _renderStage(): TemplateResult {
    switch (this._stage) {
      case "uploading":
        return html`<div class="busy">${this._t("kit_uploading")}</div>`;
      case "marking":
        return this._renderMarking();
      case "analysing":
        return html`${this._renderPhoto(false)}
          <div class="busy">${this._t("kit_analysing")}</div>`;
      case "result":
        return this._renderResult();
      case "manual":
        return this._renderManual();
      case "logged":
        return this._renderLogged();
      default:
        return this._renderTips();
    }
  }

  /**
   * Two ways to give a photo: the camera, and one already taken. An input
   * with `capture` opens the camera of a phone at once; one without it
   * lets the system offer the photo library and the files (and, on a
   * computer, both simply open the file dialog).
   */
  private _renderPicker(label: TextKey, primary: boolean): TemplateResult {
    return html`<label class="button ${primary ? "primary" : ""} picker camera">
        ${this._t(label)}
        <input type="file" accept="image/*" capture="environment" @change=${this._picked} />
      </label>
      <label class="button picker library">
        ${this._t("kit_choose")}
        <input type="file" accept="image/*" @change=${this._picked} />
      </label>`;
  }

  private _renderTips(): TemplateResult {
    const tips: TextKey[] = [
      "kit_tip_light",
      "kit_tip_background",
      "kit_tip_shadows",
      "kit_tip_strips",
      "kit_tip_straight",
    ];
    return html`<div class="tips">
        <span class="muted">${this._t("kit_tips_title")}</span>
        <ul>
          ${tips.map((tip) => html`<li>${this._t(tip)}</li>`)}
        </ul>
      </div>
      <div class="actions">${this._renderPicker("kit_take", true)}</div>`;
  }

  private _renderPhoto(editable: boolean): TemplateResult {
    const marks = this._marks();
    return html`<div class="photo ${editable ? "editable" : ""}" @click=${editable ? this._place : null}>
      <img src=${this._image} alt="" draggable="false" />
      ${marks.map((mark, index) => {
        const point = this._points[this._key(mark)];
        if (!point) return nothing;
        return html`<span
          class="mark ${mark.strip < 0 ? "tube" : "strip"} ${mark.tube} ${index === this._active && editable
            ? "active"
            : ""}"
          style="left:${point[0] * 100}%;top:${point[1] * 100}%"
          >${mark.strip < 0 ? "" : num(this.language, mark.value, 1)}</span
        >`;
      })}
    </div>`;
  }

  private _renderMarking(): TemplateResult {
    const marks = this._marks();
    const missing = this._missing();
    const active = marks[this._active];
    return html`<div class="hint" aria-live="polite">
        ${active ? this._t("kit_mark_next", { name: this._markName(active) }) : this._t("kit_mark_check")}
      </div>
      ${this._renderPhoto(true)}
      <div class="chips">
        ${marks.map(
          (mark, index) =>
            html`<button
              type="button"
              class="chip ${mark.tube} ${index === this._active ? "active" : ""} ${this._points[this._key(mark)]
                ? "placed"
                : ""}"
              aria-pressed=${index === this._active ? "true" : "false"}
              @click=${() => (this._active = index === this._active ? -1 : index)}
            >
              ${this._markName(mark)}
            </button>`,
        )}
      </div>
      <div class="actions">
        <button type="button" class="button primary analyse" ?disabled=${missing > 0} @click=${this._analyse}>
          ${this._t("kit_analyse")}
        </button>
        ${this._renderPicker("kit_retake", false)}
        ${missing > 0 ? html`<span class="muted">${this._t("kit_mark_missing", { count: missing })}</span>` : nothing}
      </div>`;
  }

  /** "glare_free_chlorine" as its text, with the name of the tube. */
  private _coded(prefix: "kit_issue_" | "kit_warn_", code: string): string {
    const tube = TUBES.find((key) => code.endsWith(`_${key}`));
    const kind = tube ? code.slice(0, -tube.length - 1) : code;
    return this._t(`${prefix}${kind}` as TextKey, { name: tube ? this._tubeName(tube) : "" });
  }

  private _renderResult(): TemplateResult {
    const result = this._result;
    if (!result) return html``;
    const lang = this.language;
    const decimals = (tube: string) => (tube === "ph" ? 2 : 1);
    const unit = (tube: string) => (tube === "ph" ? "" : ` ${this._t("kit_ppm")}`);
    const ai = result.ai && !result.ai.error ? (result.ai as Record<string, unknown>) : null;
    const good = result.can_log;
    return html`${this._renderPhoto(false)}
      <div class="readings">
        ${Object.entries(result.local.tubes).map(([tube, reading]) => {
          const other = ai ? ai[tube] : null;
          return html`<div class="reading ${tube}">
            <span class="name"
              >${TUBES.includes(tube) ? this._t(`kit_name_${tube}` as TextKey) : tube}</span
            >
            <span class="value">
              <small class="muted">${this._t("kit_local")}</small>
              ${reading.value === null || reading.uncertainty === null
                ? html`<b>—</b>`
                : html`<b
                      >${this._t("kit_value", {
                        value: num(lang, reading.value, decimals(tube)),
                        doubt: num(lang, reading.uncertainty, decimals(tube)),
                      })}${unit(tube)}</b
                    >
                    ${reading.between
                      ? html`<small class="muted"
                          >${this._t("kit_between", {
                            low: num(lang, reading.between[0], 1),
                            high: num(lang, reading.between[1], 1),
                          })}</small
                        >`
                      : nothing}`}
            </span>
            ${result.ai
              ? html`<span class="value ai">
                  <small class="muted">${this._t("kit_ai")}</small>
                  <b>${typeof other === "number" ? `${num(lang, other, decimals(tube))}${unit(tube)}` : "—"}</b>
                </span>`
              : nothing}
          </div>`;
        })}
      </div>
      ${ai && ai.notes ? html`<div class="notes muted">${this._t("kit_ai")}: ${ai.notes}</div>` : nothing}
      ${result.local.issues.length
        ? html`<ul class="issues">
            ${result.local.issues.map((issue) => html`<li>${this._coded("kit_issue_", issue)}</li>`)}
          </ul>`
        : nothing}
      ${result.local.warnings.length
        ? html`<ul class="warnings">
            ${result.local.warnings.map((warning) => html`<li>${this._coded("kit_warn_", warning)}</li>`)}
          </ul>`
        : nothing}
      <div class="verdict ${good ? "good" : "poor"}" role="status">
        ${this._t(`kit_verdict_${result.verdict}` as TextKey)}
      </div>
      ${this._renderFields()}
      ${this._confirm
        ? html`<div class="confirm" role="alertdialog" aria-label=${this._t("kit_doubtful")}>
            <span>${this._t("kit_doubtful")}</span>
            <div class="actions">
              <button type="button" class="button primary sure" ?disabled=${this._busy} @click=${() => this._log(true)}>
                ${this._t("kit_log_anyway")}
              </button>
              <button type="button" class="button unsure" @click=${() => (this._confirm = false)}>
                ${this._t("kit_cancel")}
              </button>
            </div>
          </div>`
        : html`<div class="actions">
            <button
              type="button"
              class="button ${good ? "primary" : ""} log"
              ?disabled=${this._busy}
              @click=${() => this._log()}
            >
              ${this._t("kit_log")}
            </button>
            ${this._renderPicker("kit_retake", !good)}
            <button type="button" class="button marks" @click=${() => (this._stage = "marking")}>
              ${this._t("kit_fix_marks")}
            </button>
          </div>`}`;
  }

  /** The two values, to correct before they are logged. */
  private _renderFields(): TemplateResult {
    return html`<div class="fields">
      ${TUBES.map(
        (tube) => html`<label class="field ${tube}">
          <span>${this._t(`kit_field_${tube}` as TextKey)}</span>
          <input
            type="text"
            inputmode="decimal"
            autocomplete="off"
            .value=${this._values[tube] ?? ""}
            @input=${(event: Event) => {
              this._values = { ...this._values, [tube]: (event.target as HTMLInputElement).value };
              this._confirm = false;
            }}
          />
        </label>`,
      )}
    </div>`;
  }

  /** No photo: the values the user read on the kit. */
  private _renderManual(): TemplateResult {
    return html`<div class="hint">${this._t("kit_manual_hint")}</div>
      ${this._renderFields()}
      <div class="actions">
        <button type="button" class="button primary log" ?disabled=${this._busy} @click=${() => this._log()}>
          ${this._t("kit_log")}
        </button>
        <button type="button" class="button" @click=${this._close}>${this._t("kit_cancel")}</button>
      </div>`;
  }

  private _renderLogged(): TemplateResult {
    const values = this._logged;
    const parts: string[] = [];
    if (typeof values.free_chlorine === "number") {
      parts.push(this._t("kit_logged_chlorine", { value: num(this.language, values.free_chlorine, 1) }));
    }
    if (typeof values.ph === "number") {
      parts.push(this._t("kit_logged_ph", { value: num(this.language, values.ph, 2) }));
    }
    return html`<div class="verdict good logged" role="status">
        ${this._t("kit_logged", { values: parts.join(", ") })}${this._taskClosed ? ` ${this._t("kit_logged_task")}` : ""}
      </div>
      ${this._notes.map((note) => html`<div class="verdict doubtful log-note" role="status">${note}</div>`)}
      <div class="actions">
        <button type="button" class="button primary done" @click=${this._close}>${this._t("kit_close")}</button>
      </div>`;
  }

  static styles = css`
    :host {
      display: block;
    }
    .kit {
      padding: 12px 14px;
      border-radius: 16px;
      border: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.14));
      background: var(--pw-panel, rgba(127, 127, 127, 0.08));
      color: var(--pw-text, inherit);
      font-size: 13px;
    }
    .kit > * + * {
      margin-top: 10px;
    }
    .head {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .muted {
      color: var(--pw-muted, #6b7280);
    }
    .tips ul,
    .issues,
    .warnings {
      margin: 4px 0 0;
      padding-left: 18px;
    }
    .issues {
      color: var(--pw-bad, #db4437);
    }
    .warnings {
      color: var(--pw-warn, #e59a00);
    }
    .error {
      color: var(--pw-bad, #db4437);
      font-weight: 600;
    }
    .busy {
      color: var(--pw-muted, #6b7280);
    }
    .hint {
      font-weight: 600;
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      margin: 6px -4px -4px;
    }
    .actions > * {
      margin: 4px;
    }
    .button {
      display: inline-flex;
      align-items: center;
      font: inherit;
      font-size: 13px;
      font-weight: 600;
      padding: 7px 14px;
      border-radius: 999px;
      border: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.3));
      background: var(--pw-panel, rgba(127, 127, 127, 0.08));
      color: var(--pw-text, inherit);
      cursor: pointer;
    }
    .button.primary {
      border-color: var(--pw-accent, #03a9f4);
      color: var(--pw-accent, #03a9f4);
    }
    .button[disabled] {
      opacity: 0.45;
      cursor: default;
    }
    .button.close {
      padding: 3px 10px;
      font-size: 12px;
    }
    .picker {
      position: relative;
      overflow: hidden;
    }
    .picker input {
      position: absolute;
      left: 0;
      top: 0;
      width: 100%;
      height: 100%;
      opacity: 0;
      cursor: pointer;
    }
    .photo {
      position: relative;
      line-height: 0;
      border-radius: 10px;
      overflow: hidden;
      -webkit-user-select: none;
      user-select: none;
      touch-action: manipulation;
    }
    .photo.editable {
      cursor: crosshair;
    }
    .photo img {
      display: block;
      width: 100%;
      height: auto;
      pointer-events: none;
    }
    .mark {
      position: absolute;
      width: 22px;
      height: 22px;
      margin: -12px 0 0 -12px;
      border-radius: 50%;
      border: 2px solid #fff;
      box-shadow: 0 0 0 1px #000;
      /* A ring: the colour under the mark stays in sight. */
      background: none;
      color: #fff;
      font-size: 9px;
      font-weight: 700;
      line-height: 22px;
      text-align: center;
      text-shadow:
        0 0 2px #000,
        0 0 2px #000;
      pointer-events: none;
    }
    .mark.tube {
      width: 16px;
      height: 44px;
      margin: -23px 0 0 -9px;
      border-radius: 9px;
    }
    .mark.active {
      border-color: var(--pw-accent, #03a9f4);
      box-shadow:
        0 0 0 1px #000,
        0 0 0 4px rgba(3, 169, 244, 0.45);
    }
    .chips {
      display: flex;
      flex-wrap: wrap;
      margin: 6px -3px -3px;
    }
    .chip {
      margin: 3px;
      font: inherit;
      font-size: 11px;
      padding: 3px 9px;
      border-radius: 999px;
      border: 1px dashed var(--pw-panel-border, rgba(127, 127, 127, 0.4));
      background: none;
      color: var(--pw-muted, #6b7280);
      cursor: pointer;
    }
    .chip.placed {
      border-style: solid;
      color: var(--pw-text, inherit);
    }
    .chip.active {
      border-color: var(--pw-accent, #03a9f4);
      color: var(--pw-accent, #03a9f4);
    }
    .reading {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      padding: 6px 0;
      border-top: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.14));
    }
    .reading .name {
      width: 70px;
      font-weight: 600;
    }
    .reading .value {
      flex: 1 1 110px;
    }
    .reading b {
      font-size: 16px;
      margin: 0 4px;
      white-space: nowrap;
    }
    .reading .value small + b + small {
      display: block;
    }
    .verdict {
      font-weight: 600;
    }
    .fields {
      display: flex;
      flex-wrap: wrap;
      margin: 6px -4px -4px;
    }
    .field {
      display: flex;
      flex-direction: column;
      flex: 1 1 110px;
      min-width: 0;
      margin: 4px;
      font-size: 12px;
      color: var(--pw-muted, #6b7280);
    }
    .field input {
      box-sizing: border-box;
      width: 100%;
      min-width: 0;
      margin-top: 3px;
      padding: 6px 10px;
      font: inherit;
      font-size: 15px;
      font-weight: 600;
      border-radius: 10px;
      border: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.3));
      background: var(--pw-panel, rgba(127, 127, 127, 0.08));
      color: var(--pw-text, inherit);
    }
    .confirm {
      padding: 8px 10px;
      border-radius: 10px;
      border: 1px solid var(--pw-warn, #e59a00);
      font-weight: 600;
    }
    .issues li,
    .warnings li,
    .confirm span,
    .verdict,
    .hint {
      overflow-wrap: anywhere;
    }
    .log-note {
      margin-top: 6px;
      font-weight: 500;
      color: var(--pw-warn, #b7791f);
    }
    .verdict.good {
      color: var(--pw-ok, #2e9e5b);
    }
    .verdict.poor {
      color: var(--pw-bad, #db4437);
    }
  `;
}
