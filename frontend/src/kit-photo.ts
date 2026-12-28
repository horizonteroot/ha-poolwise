/**
 * poolwise-kit-photo: read the test kit from a photo.
 *
 * Opens the camera of the phone and sends the photo to PoolWise, which
 * looks for the kit in it and says where its tubes and the strips of their
 * scales are. The user checks those marks on a view that zooms, pans and
 * turns (the marks are always kept as fractions of the photo as it was
 * taken), or places them by hand where the kit is not known or not found.
 * The card then shows what PoolWise reads and logs it when the user says
 * so. What was read can always be corrected and logged: a reading that is
 * not good says what failed and asks once more before it is logged, as
 * doubtful, each value by itself. In its manual mode there is no photo:
 * only the two values the user read on the kit.
 */

import { LitElement, css, html, nothing, type TemplateResult } from "lit";

import { num, t, type TextKey } from "./i18n";
import { KitView, MAX_ZOOM, uprightAngle } from "./kit-view";
import type { HomeAssistant, KitPhoto, KitPoint, KitPositions, KitResult, KitTubeReading } from "./types";

/** Longest side of the photo that is sent: more adds nothing to a colour. */
const MAX_SIDE = 1600;
/** A websocket message of Home Assistant holds 4 MiB: the photo stays well under. */
const MAX_LENGTH = 3000000;
const TUBES = ["free_chlorine", "ph"];
/** A strip narrower than this in the photo that was sent: cut the kit out of the file. */
const SMALL_STRIP = 24;
/** The file must have this many times the pixels that were sent, across. */
const MIN_GAIN = 1.25;
/** What is kept around the marks in a cut-out, in widths of a strip. */
const CUT_MARGIN = 3;
/** What is kept around the marks when the view frames the kit, in strips apart. */
const FRAME_MARGIN = 1.3;
/** The zones PoolWise reads, in strips apart: the same as the integration. */
const STRIP_ZONE = 0.22;
const TUBE_LENGTH = 0.6;
const TUBE_WIDTH = 0.18;
const ZOOM_STEP = 1.5;
const DOUBLE_TAP_MS = 320;
const DOUBLE_TAP_PX = 28;
/** A pointer that moves less than this has not dragged anything. */
const DRAG_START_PX = 4;
/** The magnifier shown while a mark is dragged. */
const LOUPE_SIZE = 112;
const LOUPE_ZOOM = 2.5;
const LOUPE_MIN_SCALE = 1.5;
const LOUPE_AWAY = 36;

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

/** A photo file, opened: its pixels and how to hold them upright. */
export interface PhotoSource {
  image: HTMLImageElement;
  url: string;
  /** 1 to 8, as EXIF says; 1 when the browser turns the photo by itself. */
  orientation: number;
  /** Size of the photo once upright. */
  width: number;
  height: number;
}

/** Open a photo file, from the camera or from the photo library. */
export async function openPhoto(file: Blob): Promise<PhotoSource> {
  const url = URL.createObjectURL(file);
  try {
    const [image, start, turnedAlready] = await Promise.all([loadImage(url), readStart(file), drawsUpright()]);
    const width = image.naturalWidth;
    const height = image.naturalHeight;
    if (!width || !height) throw new Error("not an image");
    const orientation = turnedAlready ? 1 : exifOrientation(start);
    const sideways = orientation >= 5;
    return { image, url, orientation, width: sideways ? height : width, height: sideways ? width : height };
  } catch (error) {
    URL.revokeObjectURL(url);
    throw error;
  }
}

/** A part of a photo: left, top, right and bottom, as fractions of it. */
export type PhotoFrame = [number, number, number, number];

/**
 * A photo, or a part of it, as a JPEG data URL: upright and no larger
 * than needed. A current browser draws a photo as its EXIF data says; for
 * one that does not, it is turned here. Either way the marks and the
 * colours PoolWise sees are the ones on screen.
 */
export function drawPhoto(source: PhotoSource, frame: PhotoFrame | null = null): string {
  const [left, top, right, bottom] = frame ?? [0, 0, 1, 1];
  const wide = (right - left) * source.width;
  const tall = (bottom - top) * source.height;
  const scale = Math.min(1, MAX_SIDE / Math.max(wide, tall));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(wide * scale));
  canvas.height = Math.max(1, Math.round(tall * scale));
  const context = canvas.getContext("2d");
  if (!context) throw new Error("no canvas");
  // The whole photo, upright, at this scale: W by H. The pixels of the
  // file are w by h, the other way round when it lies on its side.
  const W = canvas.width / (right - left);
  const H = canvas.height / (bottom - top);
  const sideways = source.orientation >= 5;
  const w = sideways ? H : W;
  const h = sideways ? W : H;
  const turns: Record<number, [number, number, number, number, number, number]> = {
    2: [-1, 0, 0, 1, w, 0],
    3: [-1, 0, 0, -1, w, h],
    4: [1, 0, 0, -1, 0, h],
    5: [0, 1, 1, 0, 0, 0],
    6: [0, 1, -1, 0, h, 0],
    7: [0, -1, -1, 0, h, w],
    8: [0, -1, 1, 0, 0, w],
  };
  context.translate(-left * W, -top * H);
  const turn = turns[source.orientation];
  if (turn) context.transform(...turn);
  context.drawImage(source.image, 0, 0, w, h);
  let encoded = canvas.toDataURL("image/jpeg", 0.92);
  for (const quality of [0.8, 0.6, 0.4]) {
    if (encoded.length <= MAX_LENGTH) break;
    encoded = canvas.toDataURL("image/jpeg", quality);
  }
  return encoded;
}

/** The photo of a file as the JPEG data URL that is sent. */
export async function preparePhoto(file: Blob): Promise<string> {
  const source = await openPhoto(file);
  try {
    return drawPhoto(source);
  } finally {
    URL.revokeObjectURL(source.url);
  }
}

/**
 * The part of a photo to cut out around some marks: their box and `pad`
 * around it (fractions of the width and of the height), inside the photo.
 */
export function cutOut(points: KitPoint[], padX: number, padY: number): PhotoFrame {
  const xs = points.map((point) => point[0]);
  const ys = points.map((point) => point[1]);
  const round = (value: number) => Number(Math.min(1, Math.max(0, value)).toFixed(4));
  return [
    round(Math.min(...xs) - padX),
    round(Math.min(...ys) - padY),
    round(Math.max(...xs) + padX),
    round(Math.max(...ys) + padY),
  ];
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
    _reviewed: { state: true },
    _locating: { state: true },
    _cropped: { state: true },
    _loupe: { state: true },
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
  /** The file the photo comes from, kept to cut the kit out of it. */
  private _source: PhotoSource | null = null;
  /** Where each mark is, by its key; missing: not placed yet. */
  private _points: Record<string, KitPoint> = {};
  private _active = 0;
  private _result: KitResult | null = null;
  private _error: TextKey | null = null;
  private _busy = false;
  /** The marks of the last photo were checked on this one, expressly. */
  private _reviewed = false;
  private _locating = false;
  /** The photo on screen is a cut-out around the kit. */
  private _cropped = false;
  /** The marks the user has moved or placed on this photo. */
  private _touched = new Set<string>();

  // --- the view ----------------------------------------------------------------
  private _view = new KitView();
  /** The view frames the kit by itself: kept so when the card changes size. */
  private _framed = false;
  private _observer: ResizeObserver | null = null;
  private _observed: Element | null = null;
  /** Fingers and the mouse on the photo, by pointer. */
  private _pointers = new Map<number, [number, number]>();
  private _pinch = 0;
  /** The pointer has moved the photo or a mark: the click that follows is not a touch. */
  private _moved = false;
  /** The mark being dragged, and where the pointer holds it. */
  private _drag: { key: string; pointer: number; dx: number; dy: number; moved: boolean } | null = null;
  /** Where the pointer is while a mark is dragged, for the magnifier. */
  private _loupe: [number, number] | null = null;
  /** The last touch that placed a mark, to tell a double tap and undo it. */
  private _tap: { time: number; x: number; y: number; points: Record<string, KitPoint>; active: number } | null = null;

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this._endDrag();
    if (this._observer) this._observer.disconnect();
    this._observer = null;
    this._observed = null;
    window.removeEventListener("resize", this._resized);
    this._discard();
  }

  connectedCallback(): void {
    super.connectedCallback();
    window.addEventListener("resize", this._resized);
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

  protected updated(): void {
    const photo = this.renderRoot.querySelector(".photo");
    if (photo !== this._observed) {
      if (this._observer) this._observer.disconnect();
      this._observed = photo;
      if (photo && typeof ResizeObserver !== "undefined") {
        this._observer = this._observer ?? new ResizeObserver(() => this._measure());
        this._observer.observe(photo);
      }
    }
    this._measure();
  }

  private _resized = (): void => this._measure();

  /** The width the photo has on screen: the view is worked out from it. */
  private _measure(): void {
    const photo = this._observed as HTMLElement | null;
    if (!photo) return;
    const width = photo.clientWidth;
    if (width <= 0 || Math.abs(width - this._view.vw) < 0.5) return;
    this._view.vw = width;
    if (this._framed) this._frameKit();
    this.requestUpdate();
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
      const source = await openPhoto(file);
      this._source = source;
      let image = drawPhoto(source);
      let photo = await this.hass.callWS<KitPhoto>({
        type: "poolwise/kit_photo/upload",
        entry_id: this.entryId,
        image,
      });
      let cropped = false;
      const frame = this._cutOutFor(source, photo);
      if (frame) {
        // The kit is small in what was sent and the file has more of it:
        // a cut-out around the kit takes the place of the photo.
        try {
          const part = drawPhoto(source, frame);
          const next = await this.hass.callWS<KitPhoto>({
            type: "poolwise/kit_photo/upload",
            entry_id: this.entryId,
            image: part,
            frame,
            replaces: photo.photo_id,
          });
          if (!next.located || next.located.confidence === "low" || !next.positions) {
            // Not found again in the cut-out: the marks it had, moved into it.
            const gain = next.width / ((frame[2] - frame[0]) * photo.width);
            next.positions = this._intoFrame(photo.positions!, frame);
            next.source = photo.source;
            next.located = { ...photo.located!, strip_px: (photo.located!.strip_px ?? 0) * gain };
          }
          photo = next;
          image = part;
          cropped = true;
        } catch {
          // The whole photo is still there.
        }
      }
      this._image = image;
      this._cropped = cropped;
      this._adopt(photo);
      this._stage = "marking";
    } catch (error) {
      this._fail(error);
      this._stage = "tips";
    }
  }

  /**
   * The part of the file to send instead of the whole photo, when the kit
   * was found small in it and the file has more pixels than were sent.
   */
  private _cutOutFor(source: PhotoSource, photo: KitPhoto): PhotoFrame | null {
    const located = photo.located;
    if (!located || located.confidence === "low" || !photo.positions) return null;
    const strip = located.strip_px;
    if (strip === null || strip <= 0 || strip >= SMALL_STRIP) return null;
    if (source.width < photo.width * MIN_GAIN) return null;
    const points: KitPoint[] = [];
    for (const where of Object.values(photo.positions)) points.push(where.tube, ...where.strips);
    const pad = CUT_MARGIN * strip;
    const frame = cutOut(points, pad / photo.width, pad / photo.height);
    return frame[2] - frame[0] > 0.01 && frame[3] - frame[1] > 0.01 ? frame : null;
  }

  private _intoFrame(positions: KitPositions, frame: PhotoFrame): KitPositions {
    const [left, top, right, bottom] = frame;
    const move = (point: KitPoint): KitPoint => [
      Number(((point[0] - left) / (right - left)).toFixed(4)),
      Number(((point[1] - top) / (bottom - top)).toFixed(4)),
    ];
    const moved: KitPositions = {};
    for (const [tube, where] of Object.entries(positions)) {
      moved[tube] = { tube: move(where.tube), strips: where.strips.map(move) };
    }
    return moved;
  }

  /** Take a photo as PoolWise describes it: its marks and its view. */
  private _adopt(photo: KitPhoto): void {
    this._photo = photo;
    this._points = {};
    this._touched = new Set();
    this._reviewed = false;
    if (photo.positions) {
      for (const [tube, where] of Object.entries(photo.positions)) {
        this._points[`${tube}:-1`] = where.tube;
        where.strips.forEach((point, index) => {
          this._points[`${tube}:${index}`] = point;
        });
      }
    }
    this._active = this._nextMissing(0);
    const view = this._view;
    view.width = photo.width;
    view.height = photo.height;
    view.reset();
    // Found in the photo: the view stands the kit upright and fills with it.
    this._framed = photo.source === "located" && this._missing() === 0;
    if (this._framed) this._frameKit();
  }

  /** Whether the marks on screen are those of another photo, not checked yet. */
  private _needsReview(): boolean {
    return this._photo?.source === "template" && !this._reviewed;
  }

  private async _locate(reset = false): Promise<void> {
    const photo = this._photo;
    if (!photo || !this.hass || this._locating) return;
    this._locating = true;
    this._error = null;
    try {
      const answer = await this.hass.callWS<KitPhoto>({
        type: "poolwise/kit_photo/locate",
        entry_id: this.entryId,
        photo_id: photo.photo_id,
        ...(reset ? { reset_geometry: true } : {}),
      });
      if (answer.source === "located" && answer.positions) {
        this._adopt(answer);
      } else {
        // Not found: what is on screen stays, with what was said of the photo.
        this._photo = { ...photo, located: answer.located, geometry: answer.geometry };
      }
    } catch (error) {
      this._fail(error);
      if (this._error === "kit_error_expired") {
        this._photo = null;
        this._image = "";
        this._stage = "tips";
      }
    } finally {
      this._locating = false;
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
    this._cropped = false;
    this._loupe = null;
    if (this._source) URL.revokeObjectURL(this._source.url);
    this._source = null;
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

  private _text(value: number): string {
    return String(Number(value.toFixed(2))).replace(".", this.language === "es" ? "," : ".");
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
    return this._nextMissingIn(this._points, from);
  }

  private _nextMissingIn(points: Record<string, KitPoint>, from: number): number {
    const marks = this._marks();
    for (let offset = 0; offset < marks.length; offset++) {
      const index = (from + offset) % marks.length;
      if (!points[this._key(marks[index])]) return index;
    }
    return -1;
  }

  private _missing(): number {
    return this._marks().filter((mark) => !this._points[this._key(mark)]).length;
  }

  /** A point of the viewport, from an event, in its own pixels. */
  private _at(event: { clientX: number; clientY: number }): [number, number] {
    const photo = this.renderRoot.querySelector(".photo") as HTMLElement | null;
    const box = photo ? photo.getBoundingClientRect() : { left: 0, top: 0, width: 0 };
    // The view may not have been measured yet when the first event comes.
    if (box.width > 0 && Math.abs(box.width - this._view.vw) >= 0.5) this._measure();
    return [event.clientX - box.left, event.clientY - box.top];
  }

  private _fraction(sx: number, sy: number): KitPoint {
    const point = this._view.toPhoto(sx, sy);
    const clamp = (value: number) => Number(Math.min(1, Math.max(0, value)).toFixed(4));
    return [clamp(point[0]), clamp(point[1])];
  }

  /** A touch on the photo: the active mark goes there. Twice: zoom. */
  private _place(event: MouseEvent): void {
    if (this._moved) {
      // The end of a drag of the photo or of a mark, not a touch.
      this._moved = false;
      return;
    }
    const [sx, sy] = this._at(event);
    const now = Date.now();
    const last = this._tap;
    if (last && now - last.time < DOUBLE_TAP_MS && Math.hypot(sx - last.x, sy - last.y) < DOUBLE_TAP_PX) {
      // The second touch of a double tap: the first one placed nothing.
      this._points = last.points;
      this._active = last.active;
      this._tap = null;
      this._framed = false;
      if (this._view.zoom < MAX_ZOOM / 2) this._view.zoomAt(2.5, sx, sy);
      else this._view.fit();
      this.requestUpdate();
      return;
    }
    this._tap = { time: now, x: sx, y: sy, points: this._points, active: this._active };
    const marks = this._marks();
    const mark = marks[this._active];
    if (!mark) return;
    const raw = this._view.toPhoto(sx, sy);
    // Beside the photo, on the band a turned photo leaves: not a place.
    if (raw[0] < -0.01 || raw[0] > 1.01 || raw[1] < -0.01 || raw[1] > 1.01) return;
    const point = this._fraction(sx, sy);
    const points = { ...this._points, [this._key(mark)]: point };
    this._touched.add(this._key(mark));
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

  // --- dragging a mark ---------------------------------------------------------
  private _grab(event: PointerEvent, index: number): void {
    if (this._stage !== "marking" || this._drag) return;
    if (event.pointerType === "mouse" && event.button !== 0) return;
    const mark = this._marks()[index];
    const point = mark && this._points[this._key(mark)];
    if (!point) return;
    // The photo under the mark is not to be moved by this finger.
    event.stopPropagation();
    const [sx, sy] = this._at(event);
    const [mx, my] = this._view.toScreen(point);
    this._drag = { key: this._key(mark), pointer: event.pointerId, dx: sx - mx, dy: sy - my, moved: false };
    this._active = index;
    window.addEventListener("pointermove", this._dragMove);
    window.addEventListener("pointerup", this._dragEnd);
    window.addEventListener("pointercancel", this._dragEnd);
  }

  private _dragMove = (event: PointerEvent): void => {
    const drag = this._drag;
    if (!drag || event.pointerId !== drag.pointer) return;
    const [sx, sy] = this._at(event);
    const [mx, my] = this._view.toScreen(this._points[drag.key]);
    if (!drag.moved && Math.hypot(sx - drag.dx - mx, sy - drag.dy - my) < DRAG_START_PX) return;
    drag.moved = true;
    event.preventDefault();
    this._points = { ...this._points, [drag.key]: this._fraction(sx - drag.dx, sy - drag.dy) };
    this._touched.add(drag.key);
    this._loupe = [sx, sy];
  };

  private _dragEnd = (event: PointerEvent): void => {
    const drag = this._drag;
    if (!drag || event.pointerId !== drag.pointer) return;
    this._endDrag();
    // The click that follows on the mark selects it; after a drag it does nothing.
    this._moved = drag.moved;
    if (drag.moved) setTimeout(() => (this._moved = false), 0);
  };

  private _endDrag(): void {
    this._drag = null;
    this._loupe = null;
    window.removeEventListener("pointermove", this._dragMove);
    window.removeEventListener("pointerup", this._dragEnd);
    window.removeEventListener("pointercancel", this._dragEnd);
  }

  /** The arrow keys move a mark a pixel of the screen; with shift, ten. */
  private _markKey(event: KeyboardEvent, index: number): void {
    const steps: Record<string, [number, number]> = {
      ArrowLeft: [-1, 0],
      ArrowRight: [1, 0],
      ArrowUp: [0, -1],
      ArrowDown: [0, 1],
    };
    const step = steps[event.key];
    const mark = this._marks()[index];
    const point = mark && this._points[this._key(mark)];
    if (!step || !point || this._stage !== "marking") return;
    event.preventDefault();
    event.stopPropagation();
    const size = event.shiftKey ? 10 : 1;
    const [sx, sy] = this._view.toScreen(point);
    this._points = { ...this._points, [this._key(mark)]: this._fraction(sx + step[0] * size, sy + step[1] * size) };
    this._touched.add(this._key(mark));
    this._active = index;
  }

  // --- moving the photo --------------------------------------------------------
  private _changed(): void {
    this._framed = false;
    this.requestUpdate();
  }

  private _down(event: PointerEvent): void {
    if (this._drag) return;
    this._pointers.set(event.pointerId, this._at(event));
    this._pinch = 0;
    if (this._pointers.size === 1) this._moved = false;
    if (this._view.zoomed) {
      // The photo keeps following a pointer that leaves it.
      try {
        (event.currentTarget as Element).setPointerCapture(event.pointerId);
      } catch {
        // Not a pointer the browser knows: nothing to hold.
      }
    }
  }

  private _move(event: PointerEvent): void {
    const before = this._pointers.get(event.pointerId);
    if (!before || this._drag) return;
    const now = this._at(event);
    const view = this._view;
    if (this._pointers.size >= 2) {
      // Two fingers: the photo follows their middle and their spread.
      const other = [...this._pointers.entries()].find(([id]) => id !== event.pointerId)![1];
      const spread = Math.hypot(now[0] - other[0], now[1] - other[1]);
      const middle: [number, number] = [(now[0] + other[0]) / 2, (now[1] + other[1]) / 2];
      const was: [number, number] = [(before[0] + other[0]) / 2, (before[1] + other[1]) / 2];
      if (this._pinch > 0 && spread > 0) view.zoomAt(spread / this._pinch, middle[0], middle[1]);
      view.panBy(middle[0] - was[0], middle[1] - was[1]);
      this._pinch = spread;
      this._moved = true;
      this._pointers.set(event.pointerId, now);
      event.preventDefault();
      this._changed();
      return;
    }
    if (!view.zoomed) return;
    if (!this._moved && Math.hypot(now[0] - before[0], now[1] - before[1]) < DRAG_START_PX) return;
    this._moved = true;
    view.panBy(now[0] - before[0], now[1] - before[1]);
    this._pointers.set(event.pointerId, now);
    event.preventDefault();
    this._changed();
  }

  private _up(event: PointerEvent): void {
    this._pointers.delete(event.pointerId);
    this._pinch = 0;
    // The click of this pointer, if there is one, comes before any timer:
    // after it, a touch is a touch again.
    if (this._moved && !this._pointers.size) setTimeout(() => (this._moved = false), 0);
  }

  /**
   * While the photo is zoomed, or a mark is held, a finger does not scroll
   * the page. Not zoomed, it does: `touch-action` leaves that to the browser.
   */
  private _touchMove = {
    handleEvent: (event: TouchEvent): void => {
      if (this._drag || this._view.zoomed || event.touches.length > 1) {
        if (event.cancelable) event.preventDefault();
      }
    },
    passive: false,
  };

  private _wheel(event: WheelEvent): void {
    // Turning the wheel away zooms out: at the whole photo it scrolls the page.
    if (event.deltaY > 0 && !this._view.zoomed) return;
    event.preventDefault();
    const [sx, sy] = this._at(event);
    this._view.zoomAt(Math.exp(-event.deltaY * 0.0022), sx, sy);
    this._changed();
  }

  /** Zoom from a button: about the active mark, if it is placed and in sight. */
  private _zoom(factor: number): void {
    const view = this._view;
    const mark = this._marks()[this._active];
    const point = this._stage === "marking" && mark ? this._points[this._key(mark)] : undefined;
    if (point) {
      const [sx, sy] = view.toScreen(point);
      if (sx >= 0 && sx <= view.vw && sy >= 0 && sy <= view.vh) {
        view.zoomAt(factor, sx, sy);
        this._changed();
        return;
      }
    }
    view.zoomAt(factor);
    this._changed();
  }

  private _pan(dx: number, dy: number): void {
    this._view.panBy(dx * this._view.vw * 0.25, dy * this._view.vh * 0.25);
    this._changed();
  }

  private _viewKey(event: KeyboardEvent): void {
    const pans: Record<string, [number, number]> = {
      ArrowLeft: [1, 0],
      ArrowRight: [-1, 0],
      ArrowUp: [0, 1],
      ArrowDown: [0, -1],
    };
    if (event.key === "+" || event.key === "=") this._zoom(ZOOM_STEP);
    else if (event.key === "-") this._zoom(1 / ZOOM_STEP);
    else if (event.key === "0") this._fit();
    else if (pans[event.key] && this._view.zoomed) this._pan(pans[event.key][0], pans[event.key][1]);
    else return;
    event.preventDefault();
  }

  private _quarter(): void {
    this._view.quarter();
    this._changed();
  }

  private _fine(event: Event): void {
    this._view.turn(Number((event.target as HTMLInputElement).value));
    this._changed();
  }

  private _fit(): void {
    this._view.fit();
    this._changed();
  }

  private _whole(): void {
    this._view.reset();
    this._changed();
  }

  /** The direction of a scale on the photo and the spacing of its strips, in pixels. */
  private _scaleFrame(tube: { key: string; scale: number[] }): { axis: [number, number]; spacing: number } | null {
    const photo = this._photo;
    if (!photo) return null;
    const strips: Array<[number, number]> = [];
    for (let index = 0; index < tube.scale.length; index++) {
      const point = this._points[`${tube.key}:${index}`];
      if (!point) return null;
      strips.push([point[0] * photo.width, point[1] * photo.height]);
    }
    if (strips.length < 2) return null;
    const first = strips[0];
    const last = strips[strips.length - 1];
    const length = Math.hypot(last[0] - first[0], last[1] - first[1]);
    if (length < 1e-6) return null;
    const gaps = strips
      .slice(1)
      .map((strip, index) => Math.hypot(strip[0] - strips[index][0], strip[1] - strips[index][1]))
      .sort((a, b) => a - b);
    const middle = gaps.length >> 1;
    const spacing = gaps.length % 2 ? gaps[middle] : (gaps[middle - 1] + gaps[middle]) / 2;
    return { axis: [(last[0] - first[0]) / length, (last[1] - first[1]) / length], spacing };
  }

  /**
   * Frame the kit: upright (the lowest value of each scale at the bottom,
   * the caps of the tubes up) and filling the view, with a small margin.
   */
  private _frameKit(): boolean {
    const photo = this._photo;
    const tubes = photo?.profile.tubes ?? [];
    const reference = tubes.find((tube) => tube.key === "ph") ?? tubes[tubes.length - 1];
    const frame = reference && this._scaleFrame(reference);
    if (!photo || !frame || this._missing() > 0) return false;
    const angle = uprightAngle([0, 0], frame.axis);
    this._view.frame(Object.values(this._points), angle, FRAME_MARGIN * frame.spacing);
    this._framed = true;
    this.requestUpdate();
    return true;
  }

  private _positions(): KitPositions {
    const positions: KitPositions = {};
    for (const tube of this._photo?.profile.tubes ?? []) {
      positions[tube.key] = {
        tube: this._points[`${tube.key}:-1`],
        strips: tube.scale.map((_value, index) => this._points[`${tube.key}:${index}`]),
      };
    }
    return positions;
  }

  private async _analyse(): Promise<void> {
    const photo = this._photo;
    if (!photo || !this.hass || this._missing() > 0 || this._needsReview()) return;
    this._error = null;
    this._stage = "analysing";
    try {
      this._result = await this.hass.callWS<KitResult>({
        type: "poolwise/kit_photo/analyze",
        entry_id: this.entryId,
        photo_id: photo.photo_id,
        positions: this._positions(),
        // The marks were on screen, on this photo, before this was pressed.
        confirmed: true,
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

  /** Whether a value of the reading on screen is one to ask twice about. */
  private _doubtfulTube(tube: string): boolean {
    const result = this._result;
    if (this.mode === "manual" || !result) return false;
    const apart = result.tubes && result.tubes[tube];
    return apart ? apart.doubtful : !result.can_log;
  }

  /**
   * Log the values of the fields. A doubtful value asks once more first;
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
    const doubtful = Object.keys(values).filter((tube) => this._doubtfulTube(tube));
    if (doubtful.length && !sure) {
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
          // Every value, or only those named: the others are good ones.
          ...(doubtful.length
            ? { doubtful: doubtful.length === Object.keys(values).length ? true : doubtful }
            : {}),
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

  /** The marks a reading found fault with, by their key. */
  private _faults(): Set<string> {
    const faults = new Set<string>();
    const marks = this._stage === "result" ? this._result?.local.marks : undefined;
    for (const keys of Object.values(marks ?? {})) keys.forEach((key) => faults.add(key));
    return faults;
  }

  /** The outline of the zone that is read around each mark, at its real size. */
  private _renderZones(): TemplateResult[] {
    const view = this._view;
    const k = view.scale();
    const zones: TemplateResult[] = [];
    for (const tube of this._photo?.profile.tubes ?? []) {
      const frame = this._scaleFrame(tube);
      if (!frame) continue;
      const turn = (Math.atan2(frame.axis[1], frame.axis[0]) * 180) / Math.PI + view.angle;
      const add = (key: string, along: number, across: number, kind: string) => {
        const point = this._points[key];
        if (!point) return;
        const [x, y] = view.toScreen(point);
        const wide = Math.max(2, 2 * along * frame.spacing * k);
        const tall = Math.max(2, 2 * across * frame.spacing * k);
        zones.push(
          html`<span
            class="zone ${kind}"
            data-key=${key}
            style="left:${x.toFixed(2)}px;top:${y.toFixed(2)}px;width:${wide.toFixed(2)}px;height:${tall.toFixed(
              2,
            )}px;margin:${(-tall / 2).toFixed(2)}px 0 0 ${(-wide / 2).toFixed(2)}px;transform:rotate(${turn.toFixed(
              2,
            )}deg)"
          ></span>`,
        );
      };
      add(`${tube.key}:-1`, TUBE_LENGTH, TUBE_WIDTH, "tube");
      tube.scale.forEach((_value, index) => add(`${tube.key}:${index}`, STRIP_ZONE, STRIP_ZONE, "strip"));
    }
    return zones;
  }

  /** The magnifier: what is under the mark being dragged, away from the finger. */
  private _renderLoupe(): TemplateResult | typeof nothing {
    const drag = this._drag;
    const at = this._loupe;
    const point = drag && this._points[drag.key];
    if (!drag || !at || !point) return nothing;
    const view = this._view;
    const k = Math.max(view.scale() * LOUPE_ZOOM, LOUPE_MIN_SCALE);
    const half = LOUPE_SIZE / 2;
    const cos = Math.cos((view.angle * Math.PI) / 180);
    const sin = Math.sin((view.angle * Math.PI) / 180);
    const x = point[0] * view.width * k;
    const y = point[1] * view.height * k;
    const e = half - (x * cos - y * sin);
    const f = half - (x * sin + y * cos);
    // Above the finger; below it when there is no room above.
    const above = at[1] - LOUPE_AWAY - LOUPE_SIZE >= 0;
    const left = Math.min(view.vw - LOUPE_SIZE, Math.max(0, at[0] - half));
    const top = above ? at[1] - LOUPE_AWAY - LOUPE_SIZE : Math.min(view.vh - LOUPE_SIZE, at[1] + LOUPE_AWAY);
    return html`<div class="loupe" aria-hidden="true" style="left:${left.toFixed(1)}px;top:${Math.max(0, top).toFixed(1)}px">
      <img
        src=${this._image}
        alt=""
        draggable="false"
        style="width:${(view.width * k).toFixed(2)}px;height:${(view.height * k).toFixed(
          2,
        )}px;transform:matrix(${cos.toFixed(6)},${sin.toFixed(6)},${(-sin).toFixed(6)},${cos.toFixed(6)},${e.toFixed(
          2,
        )},${f.toFixed(2)})"
      />
      <i></i>
    </div>`;
  }

  private _renderPhoto(editable: boolean): TemplateResult {
    const marks = this._marks();
    const view = this._view;
    const k = view.scale();
    const located = this._photo?.located;
    const doubts = new Set(this._stage === "marking" && located ? located.doubtful : []);
    const faults = this._faults();
    const guess = this._needsReview();
    return html`<div
      class="photo ${editable ? "editable" : ""} ${view.zoomed ? "zoomed" : ""}"
      style="padding-top:${(view.ratio * 100).toFixed(4)}%"
      tabindex="0"
      role="group"
      aria-label=${this._t("kit_view")}
      @click=${editable ? this._place : null}
      @pointerdown=${this._down}
      @pointermove=${this._move}
      @pointerup=${this._up}
      @pointercancel=${this._up}
      @pointerleave=${this._up}
      @touchmove=${this._touchMove}
      @wheel=${this._wheel}
      @keydown=${this._viewKey}
    >
      <img
        class="picture"
        src=${this._image}
        alt=""
        draggable="false"
        style="width:${(view.width * k).toFixed(2)}px;height:${(view.height * k).toFixed(
          2,
        )}px;transform:${view.transform()}"
      />
      ${this._renderZones()}
      ${marks.map((mark, index) => {
        const key = this._key(mark);
        const point = this._points[key];
        if (!point) return nothing;
        const [x, y] = view.toScreen(point);
        const classes = [
          "mark",
          mark.strip < 0 ? "tube" : "strip",
          mark.tube,
          index === this._active && editable ? "active" : "",
          doubts.has(key) && !this._touched.has(key) ? "doubt" : "",
          faults.has(key) ? "fault" : "",
          guess && !this._touched.has(key) ? "guess" : "",
          this._drag && this._drag.key === key ? "held" : "",
        ];
        return html`<button
          type="button"
          class=${classes.filter(Boolean).join(" ")}
          data-key=${key}
          style="left:${x.toFixed(2)}px;top:${y.toFixed(2)}px"
          aria-label=${editable ? this._t("kit_mark_move", { name: this._markName(mark) }) : this._markName(mark)}
          ?disabled=${!editable}
          @pointerdown=${(event: PointerEvent) => this._grab(event, index)}
          @keydown=${(event: KeyboardEvent) => this._markKey(event, index)}
          @click=${(event: Event) => {
            event.stopPropagation();
            if (this._moved) this._moved = false;
            else if (editable) this._active = index;
          }}
        >
          ${mark.strip < 0 ? "" : num(this.language, mark.value, 1)}
        </button>`;
      })}
      ${this._renderLoupe()}
    </div>`;
  }

  /** The buttons of the view: enough without a gesture or a mouse. */
  private _renderControls(): TemplateResult {
    const view = this._view;
    const tool = (name: string, label: TextKey, glyph: string, run: () => void, off = false) =>
      html`<button
        type="button"
        class="tool ${name}"
        title=${this._t(label)}
        aria-label=${this._t(label)}
        ?disabled=${off}
        @click=${run}
      >
        ${glyph}
      </button>`;
    const canFrame = this._missing() === 0 && Boolean(this._photo);
    return html`<div class="controls">
      <div class="tools">
        ${tool("zoom-out", "kit_zoom_out", "−", () => this._zoom(1 / ZOOM_STEP), !view.zoomed)}
        ${tool("zoom-in", "kit_zoom_in", "+", () => this._zoom(ZOOM_STEP), view.zoom >= MAX_ZOOM - 0.001)}
        ${tool("rotate", "kit_rotate", "⟳ 90°", () => this._quarter())}
        <button type="button" class="tool text fit" @click=${this._fit}>${this._t("kit_fit")}</button>
        ${canFrame && !this._framed
          ? html`<button type="button" class="tool text frame" @click=${() => this._frameKit()}>
              ${this._t("kit_frame")}
            </button>`
          : nothing}
        ${view.whole
          ? nothing
          : html`<button type="button" class="tool text whole" @click=${this._whole}>${this._t("kit_whole")}</button>`}
      </div>
      ${view.zoomed
        ? html`<div class="tools pan">
            ${tool("pan-left", "kit_pan_left", "←", () => this._pan(1, 0))}
            ${tool("pan-up", "kit_pan_up", "↑", () => this._pan(0, 1))}
            ${tool("pan-down", "kit_pan_down", "↓", () => this._pan(0, -1))}
            ${tool("pan-right", "kit_pan_right", "→", () => this._pan(-1, 0))}
          </div>`
        : nothing}
      <label class="fine">
        <span>${this._t("kit_fine")}</span>
        <input type="range" min="-45" max="45" step="1" .value=${String(view.fine)} @input=${this._fine} />
        <span class="degrees">${this._t("kit_degrees", { value: num(this.language, view.fine, 0) })}</span>
      </label>
    </div>`;
  }

  /** What looking for the kit in the photo gave, and what to do about it. */
  private _renderFound(): TemplateResult | typeof nothing {
    const photo = this._photo;
    if (!photo) return nothing;
    const located = photo.located;
    const lines: TemplateResult[] = [];
    let level = "";
    if (photo.geometry === null) {
      lines.push(html`<span>${this._t("kit_no_geometry")}</span>`);
    } else if (located && located.confidence === "high" && photo.source === "located") {
      level = "good";
      lines.push(html`<span>${this._t("kit_found_high")}</span>`);
    } else if (located && located.confidence === "medium" && photo.source === "located") {
      level = "doubt";
      lines.push(html`<span>${this._t("kit_found_medium")}</span>`);
      if (located.reason) lines.push(html`<span>${this._t(`kit_reason_${located.reason}` as TextKey)}</span>`);
      if (located.doubtful.length) lines.push(html`<span>${this._t("kit_found_doubtful")}</span>`);
    } else if (located) {
      level = "poor";
      lines.push(html`<span>${this._t("kit_not_found")}</span>`);
      if (located.reason) lines.push(html`<span>${this._t(`kit_reason_${located.reason}` as TextKey)}</span>`);
      if (photo.source !== "template") lines.push(html`<span>${this._t("kit_manual_marks")}</span>`);
    }
    if (photo.source === "template") {
      lines.push(html`<span>${this._t("kit_template")}</span>`);
      lines.push(
        html`<button
          type="button"
          class="button ${this._reviewed ? "" : "primary"} reviewed-button"
          aria-pressed=${this._reviewed ? "true" : "false"}
          ?disabled=${this._missing() > 0}
          @click=${() => (this._reviewed = !this._reviewed)}
        >
          ${this._t(this._reviewed ? "kit_reviewed_done" : "kit_reviewed")}
        </button>`,
      );
    }
    if (this._cropped) lines.push(html`<span class="muted">${this._t("kit_cropped")}</span>`);
    if (!lines.length) return nothing;
    return html`<div class="found ${level}" role="status">${lines}</div>`;
  }

  private _renderMarking(): TemplateResult {
    const marks = this._marks();
    const missing = this._missing();
    const active = marks[this._active];
    const photo = this._photo;
    return html`${this._renderFound()}
      <div class="hint" aria-live="polite">
        ${active && !this._points[this._key(active)]
          ? this._t("kit_mark_next", { name: this._markName(active) })
          : this._t("kit_mark_check")}
      </div>
      ${this._renderPhoto(true)} ${this._renderControls()}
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
        <button
          type="button"
          class="button primary analyse"
          ?disabled=${missing > 0 || this._needsReview()}
          @click=${this._analyse}
        >
          ${this._t("kit_analyse")}
        </button>
        ${this._renderPicker("kit_retake", false)}
        ${photo && photo.geometry
          ? html`<button type="button" class="button locate" ?disabled=${this._locating} @click=${() => this._locate()}>
              ${this._t(this._locating ? "kit_locating" : "kit_locate")}
            </button>`
          : nothing}
        ${photo && photo.geometry === "learned"
          ? html`<button type="button" class="button forget" ?disabled=${this._locating} @click=${() => this._locate(true)}>
              ${this._t("kit_forget")}
            </button>`
          : nothing}
        ${missing > 0 ? html`<span class="muted">${this._t("kit_mark_missing", { count: missing })}</span>` : nothing}
      </div>`;
  }

  /** "glare_free_chlorine" as its text, with the name of the tube. */
  private _coded(prefix: "kit_issue_" | "kit_warn_", code: string): string {
    const tube = TUBES.find((key) => code.endsWith(`_${key}`));
    let kind = tube ? code.slice(0, -tube.length - 1) : code;
    // A shadow on one scale is said apart from one across the whole kit.
    if (prefix === "kit_issue_" && tube && kind === "shadow") kind = "shadow_scale";
    return this._t(`${prefix}${kind}` as TextKey, { name: tube ? this._tubeName(tube) : "" });
  }

  private _setValue(tube: string, value: number): void {
    this._values = { ...this._values, [tube]: this._text(value) };
    this._confirm = false;
  }

  /**
   * The comparison by eye: the colour measured in the liquid over the
   * colour of each strip, with its value. Touching a strip, or the gap
   * between two, puts that value in the field.
   */
  private _renderCompare(tube: string, reading: KitTubeReading): TemplateResult | typeof nothing {
    const scale = this._photo?.profile.tubes.find((item) => item.key === tube)?.scale;
    const strips = reading.strips;
    if (!scale || !strips || !reading.colour || strips.length !== scale.length) return nothing;
    const lang = this.language;
    const liquid = reading.colour;
    const picked = (this._values[tube] ?? "").trim().replace(",", ".");
    const chosen = picked ? Number(picked) : NaN;
    const same = (value: number) => Math.abs(value - chosen) < 1e-6;
    const cells: TemplateResult[] = [];
    scale.forEach((value, index) => {
      cells.push(
        html`<button
          type="button"
          class="cell strip ${reading.nearest === value ? "nearest" : ""} ${same(value) ? "picked" : ""}"
          data-value=${String(value)}
          @click=${() => this._setValue(tube, value)}
        >
          <i style="background:${liquid}"></i><i style="background:${strips[index]}"></i>
          <span>${num(lang, value, 1)}</span>
        </button>`,
      );
      if (index + 1 >= scale.length) return;
      const middle = Number(((value + scale[index + 1]) / 2).toFixed(2));
      cells.push(
        html`<button
          type="button"
          class="cell gap ${same(middle) ? "picked" : ""}"
          data-value=${String(middle)}
          aria-label=${this._t("kit_compare_between", {
            low: num(lang, value, 1),
            high: num(lang, scale[index + 1], 1),
          })}
          @click=${() => this._setValue(tube, middle)}
        >
          <i style="background:${liquid}"></i
          ><i style="background:linear-gradient(to right, ${strips[index]}, ${strips[index + 1]})"></i>
          <span>·</span>
        </button>`,
      );
    });
    return html`<div class="compare ${tube}" role="group" aria-label=${this._t("kit_compare", { name: this._tubeName(tube) })}>
      ${cells}
    </div>`;
  }

  private _renderResult(): TemplateResult {
    const result = this._result;
    if (!result) return html``;
    const lang = this.language;
    const decimals = (tube: string) => (tube === "ph" ? 2 : 1);
    const unit = (tube: string) => (tube === "ph" ? "" : ` ${this._t("kit_ppm")}`);
    const ai = result.ai && !result.ai.error ? (result.ai as Record<string, unknown>) : null;
    const good = result.can_log;
    const entered = this._entered() ?? {};
    const doubtful = Object.keys(entered).filter((tube) => this._doubtfulTube(tube));
    const compared = Object.values(result.local.tubes).some((reading) => reading.strips && reading.colour);
    return html`${this._renderPhoto(false)} ${this._renderControls()}
      <div class="readings">
        ${Object.entries(result.local.tubes).map(([tube, reading]) => {
          const other = ai ? ai[tube] : null;
          const range = reading.range;
          const above = reading.above ?? null;
          return html`<div class="reading ${tube} ${this._doubtfulTube(tube) ? "doubtful" : ""}">
            <span class="name"
              >${TUBES.includes(tube) ? this._t(`kit_name_${tube}` as TextKey) : tube}</span
            >
            <span class="value">
              <small class="muted">${this._t("kit_local")}</small>
              ${above !== null
                ? html`<b class="range above">${this._t("kit_more_than", { value: `${num(lang, above, 1)}${unit(tube)}` })}</b>`
                : range
                  ? html`<b class="range"
                      >${range[1] === null
                        ? this._t("kit_or_more", { value: `${num(lang, range[0], 1)}${unit(tube)}` })
                        : `${this._t("kit_between", {
                            low: num(lang, range[0], 1),
                            high: num(lang, range[1], 1),
                          })}${unit(tube)}`}</b
                    >`
                : reading.value === null || reading.uncertainty === null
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
            ${this._renderCompare(tube, reading)}
          </div>`;
        })}
      </div>
      ${compared ? html`<div class="muted compare-hint">${this._t("kit_compare_hint")}</div>` : nothing}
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
            <span
              >${doubtful.length && doubtful.length < Object.keys(entered).length
                ? this._t("kit_doubtful_some", { names: doubtful.map((tube) => this._tubeName(tube)).join(", ") })
                : this._t("kit_doubtful")}</span
            >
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
      height: 0;
      border-radius: 10px;
      overflow: hidden;
      background: rgba(0, 0, 0, 0.35);
      outline: none;
      -webkit-user-select: none;
      user-select: none;
      -webkit-touch-callout: none;
      /* Not zoomed, a finger on the photo still scrolls the page. */
      touch-action: pan-y;
    }
    .photo:focus {
      box-shadow: 0 0 0 2px var(--pw-accent, #03a9f4);
    }
    .photo.zoomed {
      touch-action: none;
      cursor: grab;
    }
    .photo.editable {
      cursor: crosshair;
    }
    .photo img {
      position: absolute;
      left: 0;
      top: 0;
      max-width: none;
      transform-origin: 0 0;
      pointer-events: none;
    }
    .zone {
      position: absolute;
      box-sizing: border-box;
      border: 1px solid rgba(255, 255, 255, 0.95);
      box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.65);
      pointer-events: none;
    }
    .zone.tube {
      border-radius: 3px;
    }
    .mark {
      position: absolute;
      box-sizing: border-box;
      width: 26px;
      height: 26px;
      margin: -13px 0 0 -13px;
      padding: 0;
      border-radius: 50%;
      border: 2px solid #fff;
      box-shadow: 0 0 0 1px #000;
      /* A ring: the colour under the mark stays in sight. */
      background: none;
      color: #fff;
      font: inherit;
      font-size: 9px;
      font-weight: 700;
      line-height: 22px;
      text-align: center;
      text-shadow:
        0 0 2px #000,
        0 0 2px #000;
      cursor: grab;
      /* A finger on a mark moves the mark, never the page. */
      touch-action: none;
    }
    .mark::after {
      /* Room for a finger around the ring. */
      content: "";
      position: absolute;
      left: -10px;
      top: -10px;
      right: -10px;
      bottom: -10px;
      border-radius: 50%;
    }
    .mark.tube {
      width: 20px;
      height: 20px;
      margin: -10px 0 0 -10px;
    }
    .mark[disabled] {
      pointer-events: none;
      cursor: default;
    }
    .mark.active {
      border-color: var(--pw-accent, #03a9f4);
      box-shadow:
        0 0 0 1px #000,
        0 0 0 4px rgba(3, 169, 244, 0.45);
    }
    .mark.guess {
      border-style: dashed;
    }
    .mark.doubt {
      border-color: var(--pw-warn, #e59a00);
      border-style: dashed;
      box-shadow:
        0 0 0 1px #000,
        0 0 0 5px rgba(229, 154, 0, 0.5);
    }
    .mark.fault {
      border-color: var(--pw-bad, #db4437);
      box-shadow:
        0 0 0 1px #000,
        0 0 0 6px rgba(219, 68, 55, 0.55);
    }
    .mark.held {
      opacity: 0.4;
    }
    .loupe {
      position: absolute;
      z-index: 3;
      width: 112px;
      height: 112px;
      border-radius: 50%;
      overflow: hidden;
      box-sizing: border-box;
      border: 2px solid #fff;
      box-shadow:
        0 0 0 1px #000,
        0 4px 14px rgba(0, 0, 0, 0.5);
      background: #000;
      pointer-events: none;
    }
    .loupe i {
      position: absolute;
      left: 50%;
      top: 50%;
      width: 14px;
      height: 14px;
      margin: -9px 0 0 -9px;
      border: 2px solid #fff;
      border-radius: 50%;
      box-shadow: 0 0 0 1px #000;
    }
    .controls > * + * {
      margin-top: 6px;
    }
    .tools {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      margin: -3px;
    }
    .tool {
      margin: 3px;
      min-width: 38px;
      height: 32px;
      padding: 0 10px;
      font: inherit;
      font-size: 15px;
      font-weight: 600;
      border-radius: 999px;
      border: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.3));
      background: var(--pw-panel, rgba(127, 127, 127, 0.08));
      color: var(--pw-text, inherit);
      cursor: pointer;
    }
    .tool.text,
    .tool.rotate {
      font-size: 12px;
    }
    .tool[disabled] {
      opacity: 0.45;
      cursor: default;
    }
    .fine {
      display: flex;
      align-items: center;
      font-size: 12px;
      color: var(--pw-muted, #6b7280);
    }
    .fine input {
      flex: 1 1 60px;
      min-width: 0;
      margin: 0 8px;
    }
    .fine .degrees {
      min-width: 30px;
      text-align: right;
    }
    .found {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      padding: 8px 10px;
      border-radius: 10px;
      border: 1px solid var(--pw-panel-border, rgba(127, 127, 127, 0.3));
      overflow-wrap: anywhere;
    }
    .found > * + * {
      margin-top: 4px;
    }
    .found.good {
      border-color: var(--pw-ok, #2e9e5b);
    }
    .found.doubt {
      border-color: var(--pw-warn, #e59a00);
    }
    .found.poor {
      border-color: var(--pw-bad, #db4437);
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
    .reading.doubtful .name {
      color: var(--pw-warn, #e59a00);
    }
    .compare {
      display: flex;
      flex: 1 1 100%;
      align-items: stretch;
      margin-top: 6px;
    }
    .cell {
      display: flex;
      flex: 1 1 0;
      flex-direction: column;
      min-width: 0;
      margin: 0 1px;
      padding: 0;
      overflow: hidden;
      border-radius: 6px;
      border: 2px solid transparent;
      background: none;
      color: var(--pw-text, inherit);
      font: inherit;
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
    }
    .cell.gap {
      flex: 0.45 1 0;
      color: var(--pw-muted, #6b7280);
    }
    .cell i {
      display: block;
      height: 18px;
    }
    .cell span {
      padding: 2px 0;
      text-align: center;
      white-space: nowrap;
    }
    .cell.nearest {
      border-color: var(--pw-muted, #6b7280);
    }
    .cell.picked {
      border-color: var(--pw-accent, #03a9f4);
    }
    .compare-hint {
      font-size: 12px;
      overflow-wrap: anywhere;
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
