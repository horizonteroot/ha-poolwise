/** What the device can take: reduced motion, slow hardware, old WebViews. */

export const reducedMotion = (): boolean =>
  typeof window.matchMedia === "function" &&
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/**
 * An Android WebView whose Chromium is older than this is taken for a wall
 * tablet that no longer gets updates: Chromium 100 dates from March 2022, and
 * those devices draw without a GPU more often than not.
 */
const OLD_WEBVIEW_BEFORE = 100;

/** Whether the page runs in an old Android WebView, from its user agent. */
export function oldWebView(userAgent: string = navigator.userAgent || ""): boolean {
  if (!/Android/i.test(userAgent)) return false;
  const chromium = /Chrome\/(\d+)/.exec(userAgent);
  if (!chromium) return false;
  const webView = /;\s*wv\)/.test(userAgent) || /Version\/\d+\.\d+ Chrome\//.test(userAgent);
  return webView && Number(chromium[1]) < OLD_WEBVIEW_BEFORE;
}

/**
 * WebKit on an iPhone or an iPad (every browser and the companion app there)
 * reports a capped number of cores whatever the device: the count says
 * nothing about it.
 */
export function cappedCores(
  userAgent: string = navigator.userAgent || "",
  touchPoints: number = navigator.maxTouchPoints || 0,
): boolean {
  if (/iPhone|iPad|iPod/i.test(userAgent)) return true;
  // An iPad that asks for the desktop site says it is a Mac.
  return /Macintosh/i.test(userAgent) && touchPoints > 1;
}

/**
 * Whether this device looks too slow for the animations: few cores (where
 * the count can be trusted), or slow frames measured for two seconds while
 * something is animated. Undefined until one of the two says so.
 */
let slow: boolean | undefined =
  typeof navigator !== "undefined" &&
  typeof navigator.hardwareConcurrency === "number" &&
  navigator.hardwareConcurrency <= 4 &&
  !cappedCores()
    ? true
    : undefined;
/** Whether a sample was taken with a dose animated, the heaviest case. */
let sampledDosing = false;
let sampling = false;
const SAMPLE_MS = 2000;
const SLOW_FRAME_MS = 40;
const listeners = new Set<() => void>();

export function slowDevice(): boolean | undefined {
  return slow;
}

/** Be told when the device turns out to be slow; returns how to stop it. */
export function onSlowDevice(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/**
 * Measure the frames once. A sample taken with only the water moving says
 * nothing about the dose animations: the first dose animated asks again.
 */
export function sampleFrames(dosing: boolean): void {
  if (sampling || slow === true) return;
  if (slow === false && (!dosing || sampledDosing)) return;
  sampling = true;
  const frames: number[] = [];
  let first = 0;
  let last = 0;
  const step = (time: number): void => {
    if (!first) first = time;
    else frames.push(time - last);
    last = time;
    if (time - first < SAMPLE_MS) {
      window.requestAnimationFrame(step);
      return;
    }
    sampling = false;
    // A page in the background gets no frames: that says nothing.
    if (document.hidden || !frames.length) return;
    // The typical frame, not the mean: a few long frames while the page is
    // still loading or a state update is drawn do not make a device slow.
    frames.sort((a, b) => a - b);
    slow = frames[Math.floor(frames.length / 2)] > SLOW_FRAME_MS;
    if (dosing) sampledDosing = true;
    if (slow) listeners.forEach((listener) => listener());
  };
  window.requestAnimationFrame(step);
}
