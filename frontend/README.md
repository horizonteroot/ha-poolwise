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
layout, the states without flow, the languages and the error message. The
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

The demo is not part of the bundle.
