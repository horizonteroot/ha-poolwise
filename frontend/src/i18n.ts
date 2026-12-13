/** Texts of the cards, in English and Spanish. */

import type { HomeAssistant } from "./types";

const EN = {
  loading: "Loading PoolWise…",
  error: "PoolWise is not available",
  error_hint: "Check that the integration is set up and loaded.",
  water: "Water",
  air: "Air",
  stale: "old reading",
  pump_on: "Pump running",
  pump_off: "Pump stopped",
  pump_unknown: "Pump unknown",
  boost: "Boost",
  boost_start: "Boost {hours} h",
  boost_cancel: "Cancel boost",
  boost_left: "{time} left",
  urgency: "Urgent",
  interlock: "Dosing without flow",
  ph: "pH",
  orp: "ORP",
  setpoint: "setpoint",
  filtration: "Filtration today",
  done: "Done",
  solar: "Solar",
  grid: "Grid",
  pending: "Pending",
  deadline: "Deadline",
  hours_of: "{done} of {target} h",
  hours_max: "max {max} h",
  acid: "Acid",
  chlorine: "Chlorine",
  days_left: "{days} d left",
  low: "low",
  empty: "empty",
  blocked: "blocked",
  probes: "Probes",
  probe_ph: "pH probe",
  probe_orp: "ORP probe",
  confidence_high: "High confidence",
  confidence_medium: "Medium confidence",
  confidence_low: "Low confidence",
  recalibrate_in: "recalibrate in {days} d",
  recalibrate_overdue: "recalibration {days} d overdue",
  life_left: "{percent} % life",
  model: "Model",
  model_learning: "Learning",
  temperature: "Temperature",
  consumption: "Product dosed",
  filtration_hours: "Filtration hours per day",
  dose: "dose",
  average: "average",
  pump_running_band: "pump running",
  ideal_band: "ideal band",
  no_data: "No data in this range",
  range_24h: "24 h",
  range_7d: "7 d",
  range_30d: "30 d",
  range_1y: "1 year",
  charts_title: "Pool charts",
  ed_entry: "PoolWise entry",
  ed_title: "Title",
  ed_theme: "Style",
  ed_theme_glass: "Dark glass",
  ed_theme_auto: "Follow the Home Assistant theme",
  ed_range: "Default range",
  ed_show_pool: "Pool",
  ed_show_gauges: "pH and ORP gauges",
  ed_show_sparklines: "24 h mini charts",
  ed_show_timeline: "Filtration plan",
  ed_show_bottles: "Bottles",
  ed_show_probes: "Probes",
  ed_show_explanation: "What it is doing and why",
  ed_show_ph: "pH",
  ed_show_orp: "ORP",
  ed_show_temperature: "Temperature",
  ed_show_consumption: "Product dosed",
  ed_show_filtration: "Filtration hours",
  ed_sections: "Sections",
  ed_only_entry: "(the only pool)",
};

type Key = keyof typeof EN;

const ES: Record<Key, string> = {
  loading: "Cargando PoolWise…",
  error: "PoolWise no está disponible",
  error_hint: "Comprueba que la integración está configurada y cargada.",
  water: "Agua",
  air: "Aire",
  stale: "lectura antigua",
  pump_on: "Bomba en marcha",
  pump_off: "Bomba parada",
  pump_unknown: "Bomba desconocida",
  boost: "Boost",
  boost_start: "Boost {hours} h",
  boost_cancel: "Cancelar Boost",
  boost_left: "quedan {time}",
  urgency: "Urgente",
  interlock: "Dosificación sin caudal",
  ph: "pH",
  orp: "ORP",
  setpoint: "consigna",
  filtration: "Filtrado de hoy",
  done: "Hecho",
  solar: "Solar",
  grid: "Red",
  pending: "Pendiente",
  deadline: "Hora límite",
  hours_of: "{done} de {target} h",
  hours_max: "máx. {max} h",
  acid: "Ácido",
  chlorine: "Cloro",
  days_left: "{days} d restantes",
  low: "baja",
  empty: "vacía",
  blocked: "bloqueado",
  probes: "Sondas",
  probe_ph: "Sonda de pH",
  probe_orp: "Sonda de ORP",
  confidence_high: "Confianza alta",
  confidence_medium: "Confianza media",
  confidence_low: "Confianza baja",
  recalibrate_in: "recalibrar en {days} d",
  recalibrate_overdue: "recalibración atrasada {days} d",
  life_left: "{percent} % de vida",
  model: "Modelo",
  model_learning: "Aprendiendo",
  temperature: "Temperatura",
  consumption: "Producto dosificado",
  filtration_hours: "Horas de filtrado por día",
  dose: "dosis",
  average: "media",
  pump_running_band: "bomba en marcha",
  ideal_band: "banda ideal",
  no_data: "Sin datos en este rango",
  range_24h: "24 h",
  range_7d: "7 d",
  range_30d: "30 d",
  range_1y: "1 año",
  charts_title: "Gráficas de la piscina",
  ed_entry: "Entrada de PoolWise",
  ed_title: "Título",
  ed_theme: "Estilo",
  ed_theme_glass: "Cristal oscuro",
  ed_theme_auto: "Seguir el tema de Home Assistant",
  ed_range: "Rango por defecto",
  ed_show_pool: "Piscina",
  ed_show_gauges: "Indicadores de pH y ORP",
  ed_show_sparklines: "Minigráficas de 24 h",
  ed_show_timeline: "Plan de filtrado",
  ed_show_bottles: "Garrafas",
  ed_show_probes: "Sondas",
  ed_show_explanation: "Qué está haciendo y por qué",
  ed_show_ph: "pH",
  ed_show_orp: "ORP",
  ed_show_temperature: "Temperatura",
  ed_show_consumption: "Producto dosificado",
  ed_show_filtration: "Horas de filtrado",
  ed_sections: "Secciones",
  ed_only_entry: "(la única piscina)",
};

export function languageOf(hass?: HomeAssistant): string {
  return hass?.locale?.language || hass?.language || "en";
}

export function isSpanish(hass?: HomeAssistant): boolean {
  return languageOf(hass).toLowerCase().startsWith("es");
}

/** Text of a key in the language of Home Assistant. */
export function t(
  hass: HomeAssistant | undefined,
  key: Key,
  values: Record<string, string | number> = {},
): string {
  let text = (isSpanish(hass) ? ES : EN)[key] ?? EN[key] ?? key;
  for (const [name, value] of Object.entries(values)) {
    text = text.replace(`{${name}}`, String(value));
  }
  return text;
}

/** Format a number with the decimal separator of the language. */
export function num(
  hass: HomeAssistant | undefined,
  value: number | null | undefined,
  decimals = 1,
): string {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return "—";
  }
  const text = value.toFixed(decimals);
  return isSpanish(hass) ? text.replace(".", ",") : text;
}

export type { Key as TextKey };
