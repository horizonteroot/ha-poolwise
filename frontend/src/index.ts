/** PoolWise cards: the status card, the chart card and their editors. */

import { PoolWiseChartCard } from "./chart-card";
import { PoolWiseCardEditor, PoolWiseChartCardEditor } from "./editors";
import { PoolWiseCard } from "./status-card";

const ELEMENTS: Array<[string, CustomElementConstructor]> = [
  ["poolwise-card", PoolWiseCard as unknown as CustomElementConstructor],
  ["poolwise-chart-card", PoolWiseChartCard as unknown as CustomElementConstructor],
  ["poolwise-card-editor", PoolWiseCardEditor as unknown as CustomElementConstructor],
  ["poolwise-chart-card-editor", PoolWiseChartCardEditor as unknown as CustomElementConstructor],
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
const CARDS: CardEntry[] = [
  {
    type: "poolwise-card",
    name: "PoolWise",
    description: "The pool at a glance: water, pH, ORP, filtration plan, bottles and probes.",
    preview: true,
    documentationURL: "https://github.com/horizonteroot/ha-poolwise",
  },
  {
    type: "poolwise-chart-card",
    name: "PoolWise charts",
    description: "pH, ORP, temperature, product dosed and filtration hours over time.",
    preview: true,
    documentationURL: "https://github.com/horizonteroot/ha-poolwise",
  },
];
for (const card of CARDS) {
  if (!registry.customCards.some((known) => known.type === card.type)) {
    registry.customCards.push(card);
  }
}
