# PoolWise cards

Sources of the two Lovelace cards that ship with the integration:
`poolwise-card` (status) and `poolwise-chart-card` (history), with their visual
editors. They are written in TypeScript with Lit and compiled into a single
minified ES module, `custom_components/poolwise/frontend/poolwise-card.js`,
which is committed: installing the integration needs no build step.

## Build

```bash
cd frontend
npm ci
npm run build
```

`npm run check` type-checks the sources and `npm run watch` rebuilds on every
change. The build is deterministic and the `Frontend` workflow fails when the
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
| `lang` | `en`, `es` | `en` |
| `range` | `24h`, `7d`, `30d`, `1y` | `24h` |
| `width` | width of the status card in pixels | `520` |
| `now` | time of day shown, `HH:MM` | `13:40` |

The demo is not part of the bundle.
