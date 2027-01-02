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
  opaque background through `unblurred()`, which emits it behind
  `@supports not` and for the light and off levels of the background
  effects.
- **Checks that old browsers can run.** `Element.getAnimations` does not
  exist before Chromium 84: the smoke test reads computed styles where it
  can and skips what needs the newer API.
- **Never an empty space.** `render()` of the base class catches what the
  cards throw and shows the error inside an `ha-card`.

## Build

```bash
cd frontend
npm ci
npm run build
```

`npm run check` type-checks the sources and `npm run watch` rebuilds on every
change. `npm run syntax` checks that the bundle parses as ES2019,
`npm run ticks` checks that the value axis of the charts ends and stays sane
on any input (equal values, rounding noise, negatives, zero, huge ranges,
NaN and infinity) and
`npm run smoke` loads the demo in a headless Chrome or Chromium (set
`CHROME_BIN` to pick one) and checks what the cards draw: both cards, the wide
layout, the states without flow, the languages, the dose states and
animation levels, the products dosed by hand, the weather line, the pump
button and its confirmation, the levels of the background effects, the
bottles, the suggested doses, the chart of the learned response, the charts
of values that never changed but for rounding noise, the photo
of the test kit (a synthetic kit drawn in the page, marked, read, logged and
proposed again; and a large photo with a small kit, turned, that is cut out
around the kit, framed upright, zoomed, panned and turned while a touch and
a drag still give the right place on the photo, corrected, read and logged)
and the error message. The `Frontend` workflow runs it twice, in the current Chrome
and in Chromium 80. The build is deterministic and the `Frontend` workflow
fails when the committed bundle does not match the sources, so rebuild and
commit the bundle together with any change under `frontend/src/`.

## Options

Both cards take `entry_id`, `title`, `theme` (`glass`, `auto`), `language`
(`auto`, `es`, `en`) and `background_effects`; all of them are in the visual
editors.

Status card (`custom:poolwise-card`):

| Option | Default | |
| --- | --- | --- |
| `show_pool`, `show_gauges`, `show_sparklines`, `show_timeline`, `show_bottles`, `show_probes`, `show_explanation`, `show_weather` | `true` | Blocks of the card |
| `show_pump_button` | `true` | The pump pill is a button (see below); `false` leaves a plain pill |
| `dosing_animation` | `simple` | `off`, `simple`, `full` |
| `force_animation` | `false` | Keep the dose animation level whatever the frames of the device say (*Always animate at this level* in the editor) |
| `background_effects` | `auto` | `auto`, `full`, `light`, `off` (see below) |

Chart card (`custom:poolwise-chart-card`):

| Option | Default | |
| --- | --- | --- |
| `range` | `24h` | `24h`, `7d`, `30d`, `1y` |
| `show_ph`, `show_orp`, `show_temperature`, `show_consumption`, `show_filtration` | `true` | Charts of the card |
| `show_ratio` | `true` | Chart of the learned response to the doses |
| `background_effects` | `auto` | Only the blur behind the card: none in `light` and `off` |

## Pump button

With `show_pump_button` the pill *Pump running / Pump stopped* is a button
that opens a dialog inside the pool block, and nothing is sent before the
dialog is confirmed:

- pump stopped: *Start a 2 h boost?* (the duration of the `boost_duration`
  number), which presses the `boost` button of the integration;
- a boost under way: *Cancel the boost?*, which presses `cancel_boost`;
- pump running on the plan: why it runs (the filtration status and the
  explanation). The pump is never switched off from here: doing it by hand
  would block the filtration of the day.

The dialog takes the focus on *Back* (a held Enter does not confirm),
Escape closes it, and the focus returns to the pill. The separate boost
button works as before, without a confirmation.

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
| `offset` | readings corrected for the pump: `none` (an integration that does not correct them), `running` (probe 7.88, correction −0.52), `started` and `stopped` (the value held as an estimate), `rest` (the probe at rest, settled), `problem` (an offset that is not applied) | `none` |
| `fail` | `1`: a state the card cannot draw, to see its error message | |
| `range` | `24h`, `7d`, `30d`, `1y` | `24h` |
| `width` | width of the status card in pixels | `520` |
| `now` | time of day shown, `HH:MM` | `13:40` |
| `dose` | `progress` (acid 120/300 mL, 6 min left), `external` (started outside PoolWise, no target), `unknown` (no volume reported yet), `mixing`, `mixing_paused` (pump stopped) and `mixing_settle` (a dose mixing), `last` (last dose 15 min ago), `response` (the same, with its measured response), `no_flow` (dosing with the filtration pump stopped), `both` (acid in progress and an external chlorine dose), `none` | `progress` |
| `anim` | option `dosing_animation` of the status card: `off`, `simple`, `full` | `simple` |
| `force` | `1`: option `force_animation` (no slow-device detection for the dose animations) | |
| `effects` | option `background_effects` of both cards: `auto`, `full`, `light`, `off` | `auto` |
| `device` | what the browser pretends to be, set before the bundle loads: `slow` (two cores), `iphone` (four cores and the user agent of an iPhone), `fast` (eight cores), `webview` (eight cores and the user agent of an Android WebView with Chromium 80) | the real one |
| `busy` | milliseconds of work added to every frame: a device that is really slow | |
| `busy_load` | the same, only for the first six seconds: a dashboard that is still loading | |
| `boost` | `1`: a boost under way, 80 minutes left | |
| `pump_button` | `false`: option `show_pump_button` of the status card | |
| `bottles` | `full` (volume and weight), `unconfirmed` (also 1.3 L of chlorine counted without effect), `legacy` (an older integration: volume only) | `full` |
| `suggest` | the suggested chlorine dose, shown with `pumps=none` or `pumps=acid`: `on`, `unknown`, `absent` (an older integration) | `on` |
| `ratio` | `on`, `none` (no response sensors: the chart of the learned response is not drawn) | `on` |
| `show_ratio` | `false`: option `show_ratio` of the chart card | |
| `card` | with `view=editor`, whose editor: `status`, `charts` | `status` |
| `pumps` | which products have a peristaltic pump: `both`, `acid`, `chlorine`, `none` (the others are dosed by hand and have no bottle) | `both` |
| `sky` | state of the weather entity (`sunny`, `cloudy`, `rainy`, `partlycloudy`, `clear-night`, `fog`, …), `legacy` (only the air temperature source of an older integration) or `none` (no weather data) | `sunny` |
| `show_weather` | `false`: option `show_weather` of the status card | |
| `ph_color`, `chlorine_color` | values for `--poolwise-ph-color` and `--poolwise-chlorine-color`, URL-encoded (`%23fb923c`) | |

The mock answers `poolwise/config`, `poolwise/entries`, `poolwise/doses`,
the history and the statistics. It logs the services the cards call in the
console and keeps them in `window.poolwiseServiceCalls`, where the smoke
test reads them. The demo is not part of the bundle.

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
`prefers-reduced-motion` the bubbles are drawn still.

Slow devices are found by measuring, in `src/animation.ts`, during every
dose: after the animation has run for five seconds with the card settled
and on screen, the median frame of a three-second sample is taken; two
samples in a row under 27 frames a second (30, with a tolerance for screens
and browsers that pace 30) take the animation one step down, and the
measurement starts again with its five seconds. The steps are `full` →
`simple` → `simple` with four bubbles at two thirds of the speed (class
`anim-reduced`) → still bubbles (`anim-still`). A sample that is fast enough
ends the measurement for that dose; the next dose starts from the level
asked for. `force_animation: true` skips all of it, never the
reduced-motion preference. The number of cores only counts for the
background effects.

The decision is on the element (`data-animation-requested`,
`data-animation-applied`, `data-animation-reason`, `data-animation-fps`) and
is logged once with `console.info` when it changes. `npm run animation`
checks the steps in a real browser, with the demo adding work to every
frame.

## Background effects

The waves and the blur (`backdrop-filter` behind the card, the pills over
the water and the boost button) cost nearly all the CPU of the card on a
device without a GPU. Option `background_effects`:

- `full`: three wave layers and the shimmer under them move every frame,
  and everything is blurred.
- `light`: the same drawing, but only one wave layer moves, six times
  slower and in steps (two to four a second with the pump running, about
  one with it stopped), so most frames have nothing new to paint; the jet
  and the fan of the pump pill turn in steps too; no blur anywhere, with
  more opaque backgrounds instead.
- `off`: still water, a still fan, no blur.
- `auto` (the default): `off` with `prefers-reduced-motion`; `light` on a
  device that looks slow, by the same detection as the dose animations
  (four cores or fewer, or frames slower than 25 a second in a two-second
  sample, here taken three seconds after the card appears) and on an old Android
  WebView (user agent with `Android`, the `wv` or `Version/x.y Chrome/`
  mark and a Chromium older than 100, of March 2022: a tablet that no
  longer gets updates); `full` otherwise.

The level in use is the `effects` attribute of the card element. The option
does not touch the dose animations, which have their own, and an explicit
level is never stepped down; reduced motion still stops the waves of
`full`. On the chart card, which has no animation, `light` and `off` only
remove the blur behind the card.

## Measuring

`npm run perf` measures all of this: it loads the status card of the demo
in a headless Chrome with a phone viewport (412 × 915) and the CPU slowed
down four times, and for each case reports, over ten seconds, the share of
the main thread busy with tasks and with style recalculation, the CPU of
the renderer and GPU processes and of every process of the browser ("all
%", what the device pays in the end), the frame rate, and the animations
running on the water and on the dose elements. The cases are the three dose
animation levels while dosing and at rest (with the effects at `full`, as
they were before the option existed) and the three levels of
`background_effects` at rest; it fails when a dose animation runs at rest
or off screen, or when a level moves more of the water than it should. It
runs twice: with the animations on the compositor, as current Chrome runs
them, and forced onto the main thread (`--disable-threaded-animation`),
closer to an old WebView. `THROTTLE` and `MEASURE_MS` change the slow-down
and the time per case.

## Screenshots

`npm run shots` (after `npm run build`) takes the screenshots of
`docs/images/` from the demo; `node scripts/shots.mjs card-status` takes
only some of them. The shots set `background_effects: full` unless they are
about another level, so that they do not depend on what the machine taking
them would pick.
