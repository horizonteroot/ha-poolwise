/**
 * How much of the dose animation this device can take, measured while a
 * dose is animated.
 *
 * Nothing is measured while the animation gets going: a dashboard that is
 * still loading, or drawing its charts, drops frames on any device. After
 * that the typical frame of a few seconds is looked at, and only a rate
 * that stays low takes the animation one step down; the measurement then
 * starts again, so that the animation is only stilled when the lighter
 * steps were not enough. Every dose starts again from the level asked for:
 * one slow dose says nothing about the next.
 */

/** Time the animation runs before its frames are looked at. */
export const WARMUP_MS = 5000;
/** Length of one sample of frames. */
export const WINDOW_MS = 3000;
/** Samples in a row that must be slow before a step down. */
export const SLOW_WINDOWS = 2;
/** Frames a second below which a sample is slow. */
export const SLOW_FPS = 30;
/**
 * Tolerance of the limit: a screen that draws 30 frames a second, or a
 * browser that paces them so, is not a slow device.
 */
const TOLERANCE = 0.9;

/** Frames a second of the typical (median) frame of a sample. */
export function medianFps(intervals: number[]): number | undefined {
  if (intervals.length < 3) return undefined;
  const sorted = [...intervals].sort((a, b) => a - b);
  const median = sorted[Math.floor(sorted.length / 2)];
  return median > 0 ? 1000 / median : undefined;
}

export const slowRate = (fps: number): boolean => fps < SLOW_FPS * TOLERANCE;

export class AnimationMeter {
  /** Steps taken down from the level asked for. */
  step = 0;
  /** Frames a second of the last sample, undefined until there is one. */
  fps: number | undefined;
  /** Whether the frames of this dose have been judged good enough. */
  settled = false;
  private _running = false;
  private _timer?: number;
  private _frame?: number;
  private _slowWindows = 0;

  constructor(private readonly _changed: () => void) {}

  /** A dose starts: back to the level asked for. */
  reset(): void {
    this.stop();
    this.step = 0;
    this.fps = undefined;
    this.settled = false;
    this._slowWindows = 0;
  }

  /**
   * Measure while the animation is drawn, with up to `steps` steps to take.
   * Called again and again while it is: only the first call starts it.
   */
  run(steps: number): void {
    if (this._running || this.settled || this.step >= steps) return;
    this._running = true;
    this._slowWindows = 0;
    this._timer = window.setTimeout(() => this._sample(steps), WARMUP_MS);
  }

  /** The animation is not drawn (hidden, off screen, no dose): what was being measured is dropped. */
  stop(): void {
    this._running = false;
    if (this._timer !== undefined) window.clearTimeout(this._timer);
    if (this._frame !== undefined) window.cancelAnimationFrame(this._frame);
    this._timer = undefined;
    this._frame = undefined;
  }

  private _sample(steps: number): void {
    this._timer = undefined;
    const intervals: number[] = [];
    let first = 0;
    let last = 0;
    const frame = (time: number): void => {
      if (!this._running) return;
      if (!first) first = time;
      else intervals.push(time - last);
      last = time;
      if (time - first < WINDOW_MS) {
        this._frame = window.requestAnimationFrame(frame);
        return;
      }
      this._frame = undefined;
      this._judge(intervals, steps);
    };
    this._frame = window.requestAnimationFrame(frame);
  }

  private _judge(intervals: number[], steps: number): void {
    const fps = document.hidden ? undefined : medianFps(intervals);
    if (fps === undefined) {
      // A page in the background gets no frames: that says nothing.
      this._running = false;
      this.run(steps);
      return;
    }
    this.fps = Math.round(fps);
    if (!slowRate(fps)) {
      this._running = false;
      this.settled = true;
      this._changed();
      return;
    }
    this._slowWindows += 1;
    if (this._slowWindows < SLOW_WINDOWS) {
      this._sample(steps);
      return;
    }
    this._running = false;
    this.step += 1;
    this._changed();
    // The lighter step gets its own time to prove itself.
    this.run(steps);
  }
}
