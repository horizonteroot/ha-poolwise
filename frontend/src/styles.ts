/** Look shared by both cards: dark glass by default, or the Home Assistant theme. */

import { css, unsafeCSS, type CSSResult } from "lit";

/**
 * Rules for a range of card widths. Written once, emitted twice: inside a
 * container query, and under a class of the host for the browsers without
 * container queries, where the card measures itself and sets that class.
 */
export function sized(
  query: string,
  hostClass: string,
  rules: Array<[selector: string, declarations: string]>,
): CSSResult {
  const scoped = (selector: string): string =>
    selector
      .split(",")
      .map((part) => `:host(.${hostClass}) ${part.trim()}`)
      .join(",");
  const inner = rules.map(([selector, body]) => `${selector}{${body}}`).join("");
  const fallback = rules.map(([selector, body]) => `${scoped(selector)}{${body}}`).join("");
  return unsafeCSS(`@container ${query}{${inner}}${fallback}`);
}

/**
 * Margins that stand in for `gap` in flex containers, for the browsers that
 * only know it in grids. The card sets the class when it detects them.
 */
export function gapFallback(
  rules: Array<[selector: string, side: "left" | "right" | "top", pixels: number]>,
): CSSResult {
  return unsafeCSS(
    rules
      .map(
        ([selector, side, pixels]) =>
          `:host(.pw-no-gap) ${selector}{margin-${side}:${pixels}px}`,
      )
      .join(""),
  );
}

const NO_BLUR =
  "@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px)))";

/**
 * Rules for where nothing is blurred, which needs more body behind the
 * texts: a browser without `backdrop-filter`, and the light and off levels
 * of the background effects, which also switch the blur off.
 */
export function unblurred(
  rules: Array<[selector: string, declarations: string]>,
): CSSResult {
  const scoped = (selector: string): string =>
    selector
      .split(",")
      .map((part) => `:host([effects="light"]) ${part.trim()},:host([effects="off"]) ${part.trim()}`)
      .join(",");
  const inner = rules.map(([selector, body]) => `${selector}{${body}}`).join("");
  const levels = rules
    .map(
      ([selector, body]) =>
        `${scoped(selector)}{${body};-webkit-backdrop-filter:none;backdrop-filter:none}`,
    )
    .join("");
  return unsafeCSS(`${NO_BLUR}{${inner}}${levels}`);
}

/** The glass without a blur behind it: more opaque. */
const SOLID_GLASS = unsafeCSS(
  "--pw-bg:linear-gradient(150deg,rgba(16,34,54,0.95) 0%,rgba(8,20,36,0.93) 55%,rgba(6,26,40,0.94) 100%)",
);

export const themeStyles = css`
  :host {
    display: block;
    container-type: inline-size;
    --pw-bg: linear-gradient(
      150deg,
      rgba(16, 34, 54, 0.78) 0%,
      rgba(8, 20, 36, 0.7) 55%,
      rgba(6, 26, 40, 0.74) 100%
    );
    --pw-border: rgba(94, 234, 255, 0.28);
    --pw-shadow:
      0 0 0 1px rgba(94, 234, 255, 0.05), 0 10px 40px rgba(0, 0, 0, 0.35),
      0 0 34px rgba(0, 229, 255, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    --pw-blur: blur(18px) saturate(140%);
    --pw-text: #eaf7ff;
    --pw-muted: rgba(226, 243, 255, 0.62);
    --pw-faint: rgba(226, 243, 255, 0.14);
    --pw-panel: rgba(255, 255, 255, 0.045);
    --pw-panel-border: rgba(255, 255, 255, 0.07);
    --pw-accent: #5eeaff;
    --pw-ok: #4ade80;
    --pw-warn: #fbbf24;
    --pw-bad: #fb7185;
    --pw-solar: #fbbf24;
    --pw-grid: #a78bfa;
    /* Product colours: red for pH and acid, yellow for ORP and chlorine. A
       theme can set --poolwise-ph-color and --poolwise-chlorine-color. The
       "-text" tones are the ones used for text and thin lines. */
    --pw-acid: var(--poolwise-ph-color, #f87171);
    --pw-chlorine: var(--poolwise-chlorine-color, #facc15);
    --pw-acid-text: var(--pw-acid);
    --pw-chlorine-text: var(--pw-chlorine);
    /* Over the water, which is always dark, whatever the theme. */
    --pw-acid-bright: var(--poolwise-ph-color, #f87171);
    --pw-chlorine-bright: var(--poolwise-chlorine-color, #facc15);
    --pw-air: #c4b5fd;
    --pw-radius: 22px;
    /* Tints of the colours above. Fixed values here, for the browsers
       without color-mix(); the real mixes are set further down. */
    --pw-ok-40: rgba(74, 222, 128, 0.4);
    --pw-ok-70: rgba(74, 222, 128, 0.7);
    --pw-accent-4: rgba(94, 234, 255, 0.04);
    --pw-accent-12: rgba(94, 234, 255, 0.12);
    --pw-accent-25: rgba(94, 234, 255, 0.25);
    --pw-accent-40: rgba(94, 234, 255, 0.4);
    --pw-accent-50: rgba(94, 234, 255, 0.5);
    --pw-accent-60: rgba(94, 234, 255, 0.6);
    --pw-warn-45: rgba(251, 191, 36, 0.45);
    --pw-bad-12: rgba(251, 113, 133, 0.12);
    --pw-bad-50: rgba(251, 113, 133, 0.5);
    --pw-acid-bubble: rgb(252, 196, 196);
    --pw-chlorine-bubble: rgb(253, 236, 160);
  }
  :host([theme="auto"]) {
    --pw-bg: var(--ha-card-background, var(--card-background-color, #fff));
    --pw-border: var(--ha-card-border-color, var(--divider-color, #e0e0e0));
    --pw-shadow: var(--ha-card-box-shadow, none);
    --pw-blur: none;
    --pw-text: var(--primary-text-color, #1c1c1c);
    --pw-muted: var(--secondary-text-color, #6b7280);
    --pw-faint: var(--divider-color, rgba(0, 0, 0, 0.12));
    --pw-panel: rgba(127, 127, 127, 0.08);
    --pw-panel-border: rgba(127, 127, 127, 0.14);
    --pw-accent: var(--primary-color, #03a9f4);
    --pw-ok: var(--success-color, #2e9e5b);
    --pw-warn: var(--warning-color, #e59a00);
    --pw-bad: var(--error-color, #db4437);
    --pw-solar: #e8a400;
    --pw-grid: #7c5cd6;
    /* On a light background the yellow is too pale for text: it gets a
       darker tone, and so does the red. */
    --pw-acid: var(--poolwise-ph-color, #e53935);
    --pw-chlorine: var(--poolwise-chlorine-color, #e0aa00);
    --pw-acid-text: var(--poolwise-ph-color, #c62828);
    --pw-chlorine-text: var(--poolwise-chlorine-color, #8a6a00);
    --pw-air: #8e6bd8;
    --pw-radius: var(--ha-card-border-radius, 12px);
    /* The theme colours are not known here: lines fall back to the plain
       colour, fills to the panel tint and glows to nothing. */
    --pw-ok-40: var(--pw-ok);
    --pw-ok-70: transparent;
    --pw-accent-4: var(--pw-panel);
    --pw-accent-12: var(--pw-panel);
    --pw-accent-25: var(--pw-accent);
    --pw-accent-40: var(--pw-accent);
    --pw-accent-50: transparent;
    --pw-accent-60: transparent;
    --pw-warn-45: var(--pw-warn);
    --pw-bad-12: var(--pw-panel);
    --pw-bad-50: var(--pw-bad);
  }
  /* The Home Assistant theme is dark: the bright tones read well as text. */
  :host([theme="auto"][dark]) {
    --pw-acid: var(--poolwise-ph-color, #f87171);
    --pw-chlorine: var(--poolwise-chlorine-color, #facc15);
    --pw-acid-text: var(--pw-acid);
    --pw-chlorine-text: var(--pw-chlorine);
    --pw-air: #c4b5fd;
  }
  @supports (color: color-mix(in srgb, red 50%, blue)) {
    :host,
    :host([theme="auto"]) {
      --pw-ok-40: color-mix(in srgb, var(--pw-ok) 40%, transparent);
      --pw-ok-70: color-mix(in srgb, var(--pw-ok) 70%, transparent);
      --pw-accent-4: color-mix(in srgb, var(--pw-accent) 4%, transparent);
      --pw-accent-12: color-mix(in srgb, var(--pw-accent) 12%, transparent);
      --pw-accent-25: color-mix(in srgb, var(--pw-accent) 25%, transparent);
      --pw-accent-40: color-mix(in srgb, var(--pw-accent) 40%, transparent);
      --pw-accent-50: color-mix(in srgb, var(--pw-accent) 50%, transparent);
      --pw-accent-60: color-mix(in srgb, var(--pw-accent) 60%, transparent);
      --pw-warn-45: color-mix(in srgb, var(--pw-warn) 45%, transparent);
      --pw-bad-12: color-mix(in srgb, var(--pw-bad) 12%, transparent);
      --pw-bad-50: color-mix(in srgb, var(--pw-bad) 50%, transparent);
      --pw-acid-bubble: color-mix(in srgb, var(--pw-acid-bright) 45%, #fff);
      --pw-chlorine-bubble: color-mix(in srgb, var(--pw-chlorine-bright) 40%, #fff);
    }
    /* Whatever colour the theme sets, its text tone is darkened on light. */
    :host([theme="auto"]:not([dark])) {
      --pw-acid-text: color-mix(in srgb, var(--pw-acid) 68%, #000);
      --pw-chlorine-text: color-mix(in srgb, var(--pw-chlorine) 55%, #000);
    }
  }
  /* Without the blur behind the card, the glass needs to be more opaque. */
  @supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
    :host(:not([theme="auto"])) {
      ${SOLID_GLASS};
    }
  }
  /* Background effects light and off: no blur anywhere. */
  :host([effects="light"]),
  :host([effects="off"]) {
    --pw-blur: none;
  }
  :host([effects="light"]:not([theme="auto"])),
  :host([effects="off"]:not([theme="auto"])) {
    ${SOLID_GLASS};
  }
  ha-card {
    display: block;
    position: relative;
    overflow: hidden;
    box-sizing: border-box;
    height: 100%;
    padding: 16px;
    color: var(--pw-text);
    background: var(--pw-bg);
    border: 1px solid var(--pw-border);
    border-radius: var(--pw-radius);
    box-shadow: var(--pw-shadow);
    -webkit-backdrop-filter: var(--pw-blur);
    backdrop-filter: var(--pw-blur);
    font-family: var(
      --paper-font-body1_-_font-family,
      var(--ha-font-family-body, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif)
    );
  }
  .panel {
    background: var(--pw-panel);
    border: 1px solid var(--pw-panel-border);
    border-radius: 16px;
    padding: 12px;
    min-width: 0;
  }
  .label {
    font-size: 11px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--pw-muted);
    font-weight: 600;
  }
  .muted {
    color: var(--pw-muted);
  }
  .header {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 12px;
    min-width: 0;
  }
  .title {
    font-size: 18px;
    font-weight: 650;
    letter-spacing: 0.01em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    flex: 1 1 auto;
    min-width: 0;
  }
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
    background: var(--pw-panel);
    border: 1px solid var(--pw-panel-border);
    color: var(--pw-text);
  }
  .chip.ok {
    color: var(--pw-ok);
    border-color: var(--pw-ok-40);
  }
  .chip.accent {
    color: var(--pw-accent);
    border-color: var(--pw-accent-40);
  }
  .chip.warn {
    color: var(--pw-warn);
    border-color: var(--pw-warn-45);
  }
  .chip.bad {
    color: var(--pw-bad);
    border-color: var(--pw-bad-50);
    background: var(--pw-bad-12);
  }
  /* An alarm is never told by colour alone (red is also the colour of the
     pH): it carries this icon, which blinks. */
  .alarm-icon {
    width: 14px;
    height: 14px;
    flex: none;
    fill: currentColor;
    animation: pw-blink 1.2s steps(2, start) infinite;
  }
  @keyframes pw-blink {
    to {
      opacity: 0.35;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .alarm-icon {
      animation: none;
    }
  }
  .dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: currentColor;
    box-shadow: 0 0 8px currentColor;
    flex: none;
  }
  .message {
    padding: 28px 12px;
    text-align: center;
    color: var(--pw-muted);
  }
  .message b {
    display: block;
    color: var(--pw-text);
    margin-bottom: 4px;
  }
  .message code {
    display: block;
    margin-top: 8px;
    font-size: 12px;
    white-space: pre-wrap;
    word-break: break-word;
    color: var(--pw-bad);
  }
  ${gapFallback([
    [".header > * + *", "left", 8],
    [".chip > .dot", "right", 6],
    [".chip > svg", "right", 6],
  ])}
`;
