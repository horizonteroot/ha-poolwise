/**
 * The view of a photo of the test kit: zoom, pan and rotation.
 *
 * Only a transform between two frames: a point of the photo, as fractions
 * of its width and its height, and a point of the viewport in CSS pixels.
 * The photo itself is never drawn again, turned or compressed: the marks
 * are always kept and sent as fractions of the photo as it was taken.
 */

import type { KitPoint } from "./types";

export const MAX_ZOOM = 8;
/** The viewport is never taller than this many times its width. */
const MAX_RATIO = 1.4;
const MIN_RATIO = 0.5;
/** The same limits for a view that frames the kit. */
const KIT_RATIO: [number, number] = [0.75, 1.3];

const RADIANS = Math.PI / 180;

function clamp(value: number, low: number, high: number): number {
  return Math.min(high, Math.max(low, value));
}

export class KitView {
  /** Size of the photo, in its own pixels. */
  width = 1;
  height = 1;
  /** Width of the viewport, in CSS pixels; its height follows from `ratio`. */
  vw = 1;
  /** Height of the viewport over its width. */
  ratio = 1;
  /** The turn in steps (or the one that stands the kit upright), in degrees. */
  base = 0;
  /** The fine turn on top of it: -45 to 45 degrees. */
  fine = 0;
  /** 1: the whole photo fits in the viewport. */
  zoom = 1;
  /** The point of the photo at the centre of the viewport. */
  cx = 0.5;
  cy = 0.5;

  get vh(): number {
    return this.vw * this.ratio;
  }

  get angle(): number {
    return this.base + this.fine;
  }

  /** Whether more than the fitted photo is on screen: the view pans. */
  get zoomed(): boolean {
    return this.zoom > 1.001;
  }

  /** Whether the view is the whole photo as it was taken. */
  get whole(): boolean {
    return !this.zoomed && Math.abs(((this.angle % 360) + 360) % 360) < 0.01;
  }

  private _box(angle: number): [number, number] {
    const cos = Math.abs(Math.cos(angle * RADIANS));
    const sin = Math.abs(Math.sin(angle * RADIANS));
    return [this.width * cos + this.height * sin, this.width * sin + this.height * cos];
  }

  /** CSS pixels for each pixel of the photo when the whole photo fits. */
  fitScale(): number {
    const [wide, tall] = this._box(this.angle);
    return Math.min(this.vw / wide, this.vh / tall);
  }

  /** CSS pixels for each pixel of the photo. */
  scale(): number {
    return this.fitScale() * this.zoom;
  }

  /** Where a point of the photo is in the viewport. */
  toScreen(point: KitPoint): [number, number] {
    const k = this.scale();
    const cos = Math.cos(this.angle * RADIANS);
    const sin = Math.sin(this.angle * RADIANS);
    const x = (point[0] - this.cx) * this.width * k;
    const y = (point[1] - this.cy) * this.height * k;
    return [this.vw / 2 + x * cos - y * sin, this.vh / 2 + x * sin + y * cos];
  }

  /** The point of the photo under a point of the viewport (it may be off the photo). */
  toPhoto(sx: number, sy: number): KitPoint {
    const k = this.scale();
    const cos = Math.cos(this.angle * RADIANS);
    const sin = Math.sin(this.angle * RADIANS);
    const x = (sx - this.vw / 2) / k;
    const y = (sy - this.vh / 2) / k;
    return [this.cx + (x * cos + y * sin) / this.width, this.cy + (-x * sin + y * cos) / this.height];
  }

  /** The CSS transform of the photo, drawn at `scale()` with its origin at its corner. */
  transform(): string {
    const [e, f] = this.toScreen([0, 0]);
    const cos = Math.cos(this.angle * RADIANS);
    const sin = Math.sin(this.angle * RADIANS);
    const n = (value: number) => Number(value.toFixed(6));
    return `matrix(${n(cos)},${n(sin)},${n(-sin)},${n(cos)},${n(e)},${n(f)})`;
  }

  private _settle(): void {
    this.zoom = clamp(this.zoom, 1, MAX_ZOOM);
    if (!this.zoomed) {
      this.cx = 0.5;
      this.cy = 0.5;
    } else {
      this.cx = clamp(this.cx, 0, 1);
      this.cy = clamp(this.cy, 0, 1);
    }
  }

  /** Zoom by a factor, keeping the point under (sx, sy) where it is. */
  zoomAt(factor: number, sx = this.vw / 2, sy = this.vh / 2): void {
    const held = this.toPhoto(sx, sy);
    this.zoom = clamp(this.zoom * factor, 1, MAX_ZOOM);
    const now = this.toPhoto(sx, sy);
    this.cx += held[0] - now[0];
    this.cy += held[1] - now[1];
    this._settle();
  }

  /** Move the photo by some CSS pixels. */
  panBy(dx: number, dy: number): void {
    if (!this.zoomed) return;
    const from = this.toPhoto(0, 0);
    const to = this.toPhoto(dx, dy);
    this.cx -= to[0] - from[0];
    this.cy -= to[1] - from[1];
    this._settle();
  }

  /** The height of the viewport for the photo turned as `base` says. */
  private _wholeRatio(): number {
    const [wide, tall] = this._box(this.base);
    return clamp(tall / wide, MIN_RATIO, MAX_RATIO);
  }

  /** Turn a quarter. */
  quarter(): void {
    this.base = (this.base + 90) % 360;
    this.ratio = this._wholeRatio();
    this._settle();
  }

  /** The fine turn, from -45 to 45 degrees. */
  turn(fine: number): void {
    this.fine = clamp(fine, -45, 45);
    this._settle();
  }

  /** The whole photo in the viewport, turned as it is. */
  fit(): void {
    this.zoom = 1;
    this.ratio = this._wholeRatio();
    this._settle();
  }

  /** The whole photo as it was taken. */
  reset(): void {
    this.base = 0;
    this.fine = 0;
    this.fit();
  }

  /**
   * Frame some points of the photo, turned by `angle`: they fill the
   * viewport with `margin` pixels of the photo around them.
   */
  frame(points: KitPoint[], angle: number, margin: number): void {
    if (!points.length) return;
    this.base = ((angle % 360) + 360) % 360;
    this.fine = 0;
    const cos = Math.cos(this.base * RADIANS);
    const sin = Math.sin(this.base * RADIANS);
    let left = Infinity;
    let right = -Infinity;
    let top = Infinity;
    let bottom = -Infinity;
    for (const [px, py] of points) {
      const x = px * this.width;
      const y = py * this.height;
      const u = x * cos - y * sin;
      const v = x * sin + y * cos;
      left = Math.min(left, u);
      right = Math.max(right, u);
      top = Math.min(top, v);
      bottom = Math.max(bottom, v);
    }
    const wide = right - left + 2 * margin;
    const tall = bottom - top + 2 * margin;
    this.ratio = clamp(tall / wide, KIT_RATIO[0], KIT_RATIO[1]);
    // The middle of the box, back in the frame of the photo.
    const u = (left + right) / 2;
    const v = (top + bottom) / 2;
    this.cx = (u * cos + v * sin) / this.width;
    this.cy = (-u * sin + v * cos) / this.height;
    this.zoom = 1;
    const wanted = Math.min(this.vw / wide, this.vh / tall);
    this.zoom = clamp(wanted / this.fitScale(), 1, MAX_ZOOM);
    this._settle();
  }
}

/**
 * The angle that stands a scale upright: its first strip at the bottom and
 * its last one at the top, from where they are on the photo (in pixels).
 */
export function uprightAngle(first: [number, number], last: [number, number]): number {
  const along = Math.atan2(last[1] - first[1], last[0] - first[0]) / RADIANS;
  return -90 - along;
}
