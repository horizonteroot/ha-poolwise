# PoolWise cards

Sources of the two Lovelace cards that ship with the integration:
`poolwise-card` (status) and `poolwise-chart-card` (history), with their visual
editors. They are written in TypeScript with Lit and compiled into a single
minified ES module, `custom_components/poolwise/frontend/poolwise-card.js`,
which is committed: installing the integration needs no build step.

## Browser support

The bundle must load on the old WebViews of wall tablets: **Chromium 80 or
later**. That means:

- **ES2019 syntax only.** Lit ships ES2021 (`??=` and the like), so the build
  lowers the whole bundle, Lit included, with TypeScript after bundling
  (`rollup.config.mjs`). No polyfills are added: do not use APIs newer than
  Chromium 80 without a guard.
- **CSS that degrades.** `color-mix()` only inside the `@supports` block of
  `src/styles.ts`, with a fixed colour as the default; width-dependent rules
  through `sized()`, which emits a container query and the same rules under a
  class the card sets from its measured width; `gap` in a flex container
  together with a `gapFallback()` margin; `backdrop-filter` with a more
  opaque background behind `@supports not`.
- **Never an empty space.** `render()` of the base class catches what the
  cards throw and shows the error inside an `ha-card`.

## Build

```bash
cd frontend
npm ci
npm run build
```

`npm run check` type-checks the sources and `npm run watch` rebuilds on every
change. `npm run syntax` checks that the bundle parses as ES2019 and
`npm run smoke` loads the demo in a headless Chrome or Chromium (set
`CHROME_BIN` to pick one) and checks what the cards draw: both cards, the wide
layout, the states without flow, the languages, the dose states and
animation levels, the products dosed by hand, the weather line and the error
message. The
`Frontend` workflow runs it twice, in the current Chrome and in Chromium 80. The build is deterministic and the `Frontend` workflow fails when the
committed bundle does not match the sources, so rebuild and commit the bundle
together with any change under `frontend/src/`.

## Demo

```bash
npm run build
npm run demo
```

Then open <http://127.0.0.1:8125/frontend/demo/>. The page loads the built
bundle with a mock of Home Assistant (synthetic states, history and
statistics), so no Home Assistant is needed. Query parameters:

| Parameter | Values | Default |
| --- | --- | --- |
| `view` | `status`, `charts`, `both`, `editor` | `both` |
| `theme` | `glass`, `auto` | `glass` |
| `mode` | `dark`, `light` (page background and theme colours) | `dark` |
| `lang` | language of the user profile: `en`, `es`, … | `en` |
| `server` | language of the server | same as `lang` |
| `language` | option of the cards: `auto`, `es`, `en` | `auto` |
| `flow` | `on`, `off` (pump stopped, no validated reading), `waiting` (pump just started), `old` (validated 30 hours ago) | `on` |
| `fail` | `1`: a state the card cannot draw, to see its error message | |
| `range` | `24h`, `7d`, `30d`, `1y` | `24h` |
| `width` | width of the status card in pixels | `520` |
| `now` | time of day shown, `HH:MM` | `13:40` |
| `dose` | `progress` (acid 120/300 mL, 6 min left), `external` (started outside PoolWise, no target), `last` (last dose 15 min ago), `response` (the same, with its measured response), `no_flow` (dosing with the filtration pump stopped), `both` (acid in progress and an external chlorine dose), `none` | `progress` |
| `anim` | option `dosing_animation` of the status card: `off`, `simple`, `full` | `simple` |
| `force` | `1`: option `force_animation` (no slow-device detection) | |
| `pumps` | which products have a peristaltic pump: `both`, `acid`, `chlorine`, `none` (the others are dosed by hand and have no bottle) | `both` |
| `sky` | state of the weather entity (`sunny`, `cloudy`, `rainy`, `partlycloudy`, `clear-night`, `fog`, …), `legacy` (only the air temperature source of an older integration) or `none` (no weather data) | `sunny` |
| `show_weather` | `false`: option `show_weather` of the status card | |
| `ph_color`, `chlorine_color` | values for `--poolwise-ph-color` and `--poolwise-chlorine-color`, URL-encoded (`%23fb923c`) | |

The mock answers `poolwise/config`, `poolwise/entries`, `poolwise/doses`,
the history and the statistics, and logs the services the cards call in the
console. The demo is not part of the bundle.

## Colours

pH and acid are red, ORP and chlorine yellow, in both cards. A Home
Assistant theme can change them:

```yaml
poolwise-theme:
  poolwise-ph-color: "#fb923c"
  poolwise-chlorine-color: "#84cc16"
```

They are identity, not judgement: the gauges keep green, amber and red for
the band and the marker, and an alarm always carries an icon. On a light
theme, text and thin lines in these colours use a darker tone (mixed with
black where `color-mix()` exists) so that the yellow stays legible.

## Dose animations

Option `dosing_animation` of the status card: `off` (the pill with the
progress and the texts only), `simple` (bubbles at the return, the default)
or `full` (also a peristaltic doser per product, drops down its tube and a
trail where it enters the water). They animate only `transform` and
`opacity`, with fixed pools of elements that stay mounted (a dose switches a
class); with no dose under way they have no animation at all, and they are
paused while the card is off screen or the tab is hidden. With
`prefers-reduced-motion`, or on a device that looks slow (four cores or
fewer, or slow frames in a two-second sample taken the first time a dose is
animated), `full` drops to `simple` and `simple` keeps its bubbles still;
`force_animation: true` skips the device detection, never the
reduced-motion preference.

`npm run perf` measures them: it loads the demo in a headless Chrome with a
phone viewport and the CPU slowed down four times, and reports the CPU and
the frame rate while dosing in each level, and that no dose animation runs
at rest or off screen. It runs twice: with the animations on the
compositor, as current Chrome runs them, and forced onto the main thread
(`--disable-threaded-animation`), closer to an old WebView.

## Screenshots

`npm run shots` (after `npm run build`) takes the screenshots of
`docs/images/` from the demo; `node scripts/shots.mjs card-status` takes
only some of them.
