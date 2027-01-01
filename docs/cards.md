# Cards

PoolWise brings its own two Lovelace cards. There is nothing to install: the
integration serves them and adds them to the dashboard resources by itself
when it is set up (and removes the resource when the last PoolWise entry is
deleted). Nothing is loaded from the internet. If your dashboard resources
are kept in YAML, add `/poolwise/poolwise-card.js` as a JavaScript module
yourself.

To add one, edit a dashboard, press **Add card** and search for *PoolWise*.
Both have a visual editor with the PoolWise entry to show, a title, the theme,
the language and what to show. The screenshots here use example data.

The cards work on old browsers too, such as the WebView of a wall tablet
running Fully Kiosk Browser: the bundle is plain ES2019 and needs Chromium 80
or later (Chrome 80, Android System WebView 80). Where the browser lacks
`color-mix()`, container queries or `backdrop-filter`, the cards fall back to
fixed colours, to measuring their own width and to a more opaque background.
If a card cannot be drawn, it says so inside the card and in the browser
console instead of leaving an empty space.

**Language.** With `language: auto` (the default) the cards use the language
of your Home Assistant user profile; if it is not English or Spanish, the
language of the server; and failing that, English. Set `language: es` or
`language: en` to fix it, for example on a tablet whose user has another
language. The sentence that says what PoolWise is doing is written by the
integration, always in the language of the server.

### Status card

```yaml
type: custom:poolwise-card
```

| | |
| --- | --- |
| <img src="images/card-status.png" alt="Status card, glass theme" width="340"> | <img src="images/card-status-light.png" alt="Status card following a light theme" width="340"> |

- An animated pool: the waves move faster with the pump running, the water
  colour follows its temperature and bubbles rise at the injector while a
  product is dosed.
- The dose in progress, from the real state of the peristaltic pump: a pill
  with its progress (*Acid 120/300 mL · 6 min*) that opens the origin, the
  start and the mode when tapped; for 30 minutes after it ends, the last dose
  and its response once measured (*Last dose: acid 300 mL · 15:25*); and a
  red pill, *Dosing without flow*, if a peristaltic pump runs with the
  filtration stopped. Products without a dosing pump show the suggested dose
  and a button to log what you poured.
- A discreet line with the air temperature, the UV index and a weather icon,
  when there is environment data.
- Arc gauges of pH and ORP with the ideal band, the setpoint, the value and
  the trend of the last hour, and a 24 hour sparkline of each.
- Water and air temperature, the pump, and the boost with its button. The
  pump pill is a button too (see below).
- The filtration of the day on a 24 hour line: hours done and, read from the
  SolarSplit plan when its sensor is set in the options, the hours planned
  with solar surplus and from the grid, and the deadline.
- The bottles with their days remaining, the health of the probes and of the
  model, and the sentence that says what PoolWise is doing and why.
- **Pool care**: whether the pool is safe to swim in and why not, the
  coordination with SolarSplit (the request in force, the last one refused
  and its reason), a dose the scale did not confirm, a probe that is not
  trusted, the water balance (Langelier index), the stabiliser, the state of
  the filter, the tablets in the floater and what to add by hand. Each line
  only when there is something to say.

  ![Pool care block of the status card](images/card-care.png)
- Under the filtration line, one line that tells why today has the hours it
  has (*6.5 h: water at 26.4 °C, UV 9 and 31 °C max*). In the manual mode it
  says so clearly, with the hours forced and until when:

  ![The manual mode on the status card](images/card-manual.png)

- While there is no validated reading, no dashes: PoolWise only trusts pH, ORP
  and the water temperature with the pump running for a while, so until then
  the card shows what the source probe reads, in grey, with the label
  *no flow*, the ideal band not coloured and the needle dimmed. With the pump
  running it says how long is left (*valid in 6 min*), and a validated
  reading older than 24 hours says its age (*30 h ago*).

The default theme is dark glass, made for a dark tablet dashboard;
`theme: auto` follows the Home Assistant theme. The card adapts to its width
(4 to 12 columns in a sections view) and honours *reduce motion*.

| Option | Default | Meaning |
| --- | --- | --- |
| `entry_id` | first entry | PoolWise entry to show |
| `title` | name of the entry | |
| `theme` | `glass` | `glass` or `auto` |
| `language` | `auto` | `auto` (user profile, then server, then English), `es` or `en` |
| `show_pool`, `show_gauges`, `show_sparklines`, `show_timeline`, `show_bottles`, `show_probes`, `show_care`, `show_explanation` | `true` | Blocks of the card |
| `show_weather` | `auto` | The weather: `auto` shows the *Weather* section only with a warning in force, an episode within 48 hours or a source that fails; `always` also says when there is nothing; `off` hides it and the line with the air temperature and the UV index. `true` and `false`, of older cards, mean `auto` and `off` |
| `show_cost` | `true` | The cost line: today and this month, electricity and product, solar share. Shown only with prices |
| `show_pump_button` | `true` | The pump pill is a button; `false` leaves a plain pill |
| `dosing_animation` | `simple` | `off` (the pill only), `simple` (bubbles at the injector) or `full` (a doser per product as well) |
| `force_animation` | `false` | *Always animate at this level (no slow-device check)* in the visual editor: the level of `dosing_animation` is kept whatever the frames of the device say |
| `background_effects` | `auto` | `auto`, `full`, `light` or `off`: the waves and the blur (see below) |

| | | |
| --- | --- | --- |
| <img src="images/card-dose-progress.png" alt="A dose in progress" width="260"> | <img src="images/card-dose-last.png" alt="The last dose and its response" width="260"> | <img src="images/card-dose-no-flow.png" alt="Dosing without flow" width="260"> |
| <img src="images/card-dose-full.png" alt="Full dosing animation" width="260"> | <img src="images/card-single-pump.png" alt="One product with a dosing pump" width="260"> | <img src="images/card-no-pumps.png" alt="A pool without dosing pumps" width="260"> |
| <img src="images/card-dose-external.png" alt="A dose started outside PoolWise, with no target" width="260"> | <img src="images/card-dose-mixing.png" alt="A dose mixing" width="260"> | <img src="images/card-dose-mixing-paused.png" alt="A dose mixing with the pump stopped" width="260"> |

**Animations and slow devices.** The dose animations only move `transform`
and `opacity`, with at most 8 bubbles and 6 drops, and nothing is animated
while the card is off screen or no dose is in progress. A state update does
not restart them. *Reduce motion* stills them.

The card measures its frames during every dose, and only once the animation
has been running for five seconds with the card on screen, never while the
dashboard loads. If the typical (median) frame of two three-second samples
in a row is slower than about 30 a second, the animation goes one step
down, and it is measured again: `full` → `simple` → four slower bubbles
instead of seven → still bubbles. The next dose starts from the level asked
for again. The number of cores of the device is not looked at.

To skip the measurement and keep the level, set `force_animation`:

```yaml
type: custom:poolwise-card
dosing_animation: simple   # off, simple or full
force_animation: true      # never step down on this device
```

What the card decided is on its element, and it is logged once to the
console of the browser when it measures or steps down (*PoolWise card: dose
animation requested=simple applied=simple-reduced reason=slow-frames
fps=14*):

| Attribute of `<poolwise-card>` | Values |
| --- | --- |
| `data-animation-requested` | `off`, `simple`, `full` |
| `data-animation-applied` | `off`, `simple`, `full`, `simple-reduced`, `still` |
| `data-animation-reason` | `not-measured` (no dose measured yet), `measured` (fast enough), `slow-frames`, `forced`, `reduced-motion`, `off` |
| `data-animation-fps` | Frames a second of the last sample, absent until there is one |

**The pump button.** Tapping the pump pill opens a confirmation inside the
card, and nothing is sent before it is confirmed:

- pump stopped: *Start a 2 h boost?*, with the configured boost duration;
- a boost under way: *Cancel the boost?*, which ends it and hands the pump
  back as described in [Boost](filtration.md#boost);
- pump running on the plan: why it runs. The pump is never switched off
  from the card.

No script or helper is needed any more to start the filtration from the
dashboard. `show_pump_button: false` hides the button.

<img src="images/card-pump-button.png" alt="The pump button and its confirmation" width="340">

**Suction.** A small chip next to the pump says where the pump takes its
water from; touching it offers the four positions, for when you move the
valves. See [Suction and pool cleaner](care.md#suction-and-pool-cleaner).

<img src="images/card-suction.png" alt="The suction chip next to the pump" width="340"> <img src="images/card-suction-menu.png" alt="The four positions of the suction" width="340">

**Background effects.** The moving waves and the blur behind the card cost
nearly all of its CPU on a device that draws without a GPU, such as an old
wall tablet. `background_effects` chooses how much of them to draw:

- `full`: every wave layer moves and everything is blurred;
- `light`: one wave layer moving slowly and in steps, and no blur;
- `off`: still water and no blur;
- `auto` (default): `off` with *reduce motion*, `light` on a device that
  looks slow (four cores or fewer, except on an iPhone or an iPad, which
  never report more; slow frames; or an old Android WebView)
  and `full` otherwise.

| | | |
| --- | --- | --- |
| <img src="images/card-effects-full.png" alt="Background effects: full" width="260"> | <img src="images/card-effects-light.png" alt="Background effects: light" width="260"> | <img src="images/card-effects-off.png" alt="Background effects: off" width="260"> |

Measured with `npm run perf` (headless Chrome, 412 × 915 viewport, card at
rest, CPU of every process of the browser over ten seconds):

| `background_effects` | CPU slowed down 4× | No slow-down |
| --- | --- | --- |
| `full` | 103 % | 31 % |
| `light` | 79 % | 5 % |
| `off` | 77 % | 0.2 % |

The slow-down itself keeps the renderer at about 77 % with nothing on the
page, so the first column has that floor: over it, `full` costs about 26
points, `light` 2 and `off` none.

**Colours.** pH and acid are red, ORP and chlorine yellow, in both cards and
in the icons of the entities. Alarm states keep their own look (an icon and a
blink), so they are not told by colour alone. A theme can change the two
colours:

```yaml
my-theme:
  poolwise-ph-color: "#fb923c"
  poolwise-chlorine-color: "#84cc16"
```

| | |
| --- | --- |
| <img src="images/card-colours-dark.png" alt="Colours on the dark theme" width="340"> | <img src="images/card-colours-light.png" alt="Colours on a light theme" width="340"> |

### Chart card

```yaml
type: custom:poolwise-chart-card
range: 7d
```

<img src="images/card-charts.png" alt="Chart card" width="640">

pH and ORP over their ideal bands with a mark at each dose (automatic,
manual, external or logged by hand, with its volume) and stripes while
the pump runs, the water against the air temperature, the product dosed and
the hours filtered each day, and how the learned response to the doses of
each product has evolved. Ranges of 24 hours, 7 days, 30 days and 1 year,
read from the history and the long-term statistics of Home Assistant.

| Option | Default | Meaning |
| --- | --- | --- |
| `entry_id` | first entry | PoolWise entry to show |
| `title` | *Pool charts* | |
| `theme` | `glass` | `glass` or `auto` |
| `language` | `auto` | `auto` (user profile, then server, then English), `es` or `en` |
| `range` | `24h` | `24h`, `7d`, `30d` or `1y` |
| `show_ph`, `show_orp`, `show_temperature`, `show_consumption`, `show_filtration` | `true` | Charts of the card |
| `show_ratio` | `true` | Chart of the learned response to the doses |
| `background_effects` | `auto` | As in the status card; here only the blur behind the card |

### A dashboard view

```yaml
type: sections
title: Pool
max_columns: 3
sections:
  - type: grid
    cards:
      - type: custom:poolwise-card
        grid_options:
          columns: 12
  - type: grid
    column_span: 2
    cards:
      - type: custom:poolwise-chart-card
        range: 7d
        grid_options:
          columns: 12
```

The sources of the cards are in [`frontend/`](../frontend/) (TypeScript and
Lit); the compiled bundle is committed, so there is no build step to install.
