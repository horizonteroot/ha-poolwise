/** PoolWise cards: the status card, the chart card and their editors. */

import { PoolWiseChartCard } from "./chart-card";
import { PoolWiseCardEditor, PoolWiseChartCardEditor } from "./editors";
import { PoolWiseKitPhoto } from "./kit-photo";
import { PoolWiseCard } from "./status-card";

const ELEMENTS: Array<[string, CustomElementConstructor]> = [
  ["poolwise-card", PoolWiseCard as unknown as CustomElementConstructor],
  ["poolwise-chart-card", PoolWiseChartCard as unknown as CustomElementConstructor],
  ["poolwise-card-editor", PoolWiseCardEditor as unknown as CustomElementConstructor],
  ["poolwise-chart-card-editor", PoolWiseChartCardEditor as unknown as CustomElementConstructor],
  ["poolwise-kit-photo", PoolWiseKitPhoto as unknown as CustomElementConstructor],
];

for (const [name, element] of ELEMENTS) {
  if (!customElements.get(name)) customElements.define(name, element);
}

interface CardEntry {
  type: string;
  name: string;
  description: string;
  preview: boolean;
  documentationURL: string;
}

const registry = window as unknown as { customCards?: CardEntry[] };
registry.customCards = registry.customCards || [];
// The card picker reads these once, before any card exists: the language of
// the page (Home Assistant sets it from the user profile) is all there is.
const spanish = (document.documentElement.lang || navigator.language || "")
  .toLowerCase()
  .startsWith("es");
const CARDS: CardEntry[] = [
  {
    type: "poolwise-card",
    name: "PoolWise",
    description: spanish
      ? "La piscina de un vistazo: agua, pH, ORP, plan de filtrado, garrafas y sondas."
      : "The pool at a glance: water, pH, ORP, filtration plan, bottles and probes.",
    preview: true,
    documentationURL: "https://github.com/horizonteroot/ha-poolwise",
  },
  {
    type: "poolwise-chart-card",
    name: spanish ? "Gráficas de PoolWise" : "PoolWise charts",
    description: spanish
      ? "pH, ORP, temperatura, producto dosificado y horas de filtrado a lo largo del tiempo."
      : "pH, ORP, temperature, product dosed and filtration hours over time.",
    preview: true,
    documentationURL: "https://github.com/horizonteroot/ha-poolwise",
  },
];
for (const card of CARDS) {
  if (!registry.customCards.some((known) => known.type === card.type)) {
    registry.customCards.push(card);
  }
}
