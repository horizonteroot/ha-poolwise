/** Texts of the cards, in English and Spanish. */

import type { HomeAssistant } from "./types";

const EN = {
  loading: "Loading PoolWise…",
  error: "PoolWise is not available",
  error_hint: "Check that the integration is set up and loaded.",
  water: "Water",
  air: "Air",
  stale: "old reading",
  no_flow: "no flow",
  not_validated: "not validated",
  valid_in: "valid in {minutes} min",
  ago_hours: "{hours} h ago",
  ago_days: "{days} d ago",
  render_error: "PoolWise could not draw this card",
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
  ed_language: "Language",
  ed_language_auto: "Automatic (your profile, then the server)",
  ed_language_es: "Spanish",
  ed_language_en: "English",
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
  uv: "UV",
  dose_progress: "{product} {done}/{target} mL",
  dose_volume: "{product} {done} mL",
  dose_minutes: "{minutes} min",
  dose_last: "Last dose: {product} {volume} · {time}",
  dose_no_flow: "Dosing without flow",
  dose_origin: "Origin",
  dose_started: "Started",
  dose_ended: "Ended",
  dose_mode: "Mode",
  origin_poolwise_auto: "PoolWise automatic",
  origin_poolwise_manual: "PoolWise manual",
  origin_external: "External",
  origin_manual_log: "Poured by hand",
  mode_off: "Off",
  mode_shadow: "Shadow",
  mode_auto: "Automatic",
  suggest_add: "Add ~{amount} of {product}",
  suggest_half: "half now: {amount}",
  suggest_none: "No {product} needed",
  log_dose: "Log dose",
  log_confirm: "Save",
  log_cancel: "Cancel",
  log_volume: "Amount poured",
  alarm: "Alarm",
  ed_dosing_animation: "Dose animations",
  ed_anim_off: "Off (progress and texts only)",
  ed_anim_simple: "Simple (bubbles)",
  ed_anim_full: "Full (dosers, drops and bubbles)",
  ed_force_animation: "Keep this level on slow devices",
  log_failed: "The dose could not be logged",
  ed_show_weather: "Weather line",
  pump_start_question: "Start a {hours} h boost?",
  pump_start_question_plain: "Start a boost?",
  pump_start_note: "The pump runs for that long, then PoolWise goes back to its plan.",
  pump_start: "Start boost",
  pump_cancel_question: "Cancel the boost?",
  pump_cancel_note: "PoolWise takes the pump back to its plan.",
  pump_reason_note: "Switching it off by hand would block today's filtration, so it is not offered here.",
  pump_back: "Back",
  pump_close: "Close",
  pump_failed: "The order could not be sent",
  bottle_unconfirmed: "{amount} counted without effect",
  ratio: "Learned dose response",
  ratio_acid: "{amount} mL per 0.1 pH",
  ratio_chlorine: "{amount} mL per 10 mV",
  ratio_configured: "configured {amount}",
  ed_show_pump_button: "Pump button (boost, with confirmation)",
  ed_show_ratio: "Learned dose response",
  ed_background_effects: "Background effects (waves and blur)",
  ed_effects_auto: "Automatic (light on slow devices)",
  ed_effects_full: "Full",
  ed_effects_light: "Light (slow waves, no blur)",
  ed_effects_off: "Off (still water, no blur)",
};

type Key = keyof typeof EN;

const ES: Record<Key, string> = {
  loading: "Cargando PoolWise…",
  error: "PoolWise no está disponible",
  error_hint: "Comprueba que la integración está configurada y cargada.",
  water: "Agua",
  air: "Aire",
  stale: "lectura antigua",
  no_flow: "sin caudal",
  not_validated: "sin validar",
  valid_in: "válido en {minutes} min",
  ago_hours: "hace {hours} h",
  ago_days: "hace {days} d",
  render_error: "PoolWise no ha podido dibujar esta tarjeta",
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
  ed_language: "Idioma",
  ed_language_auto: "Automático (tu perfil y, si no, el servidor)",
  ed_language_es: "Español",
  ed_language_en: "Inglés",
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
  uv: "UV",
  dose_progress: "{product} {done}/{target} mL",
  dose_volume: "{product} {done} mL",
  dose_minutes: "{minutes} min",
  dose_last: "Última dosis: {product} {volume} · {time}",
  dose_no_flow: "Dosificando sin caudal",
  dose_origin: "Origen",
  dose_started: "Inicio",
  dose_ended: "Fin",
  dose_mode: "Modo",
  origin_poolwise_auto: "PoolWise automático",
  origin_poolwise_manual: "PoolWise manual",
  origin_external: "Externa",
  origin_manual_log: "Echada a mano",
  mode_off: "Apagado",
  mode_shadow: "Sombra",
  mode_auto: "Automático",
  suggest_add: "Echa ~{amount} de {product}",
  suggest_half: "la mitad ahora: {amount}",
  suggest_none: "No hace falta {product}",
  log_dose: "Apuntar dosis",
  log_confirm: "Guardar",
  log_cancel: "Cancelar",
  log_volume: "Cantidad echada",
  alarm: "Alarma",
  ed_dosing_animation: "Animaciones de dosis",
  ed_anim_off: "Desactivadas (solo progreso y textos)",
  ed_anim_simple: "Simple (burbujas)",
  ed_anim_full: "Completa (dosificadores, gotas y burbujas)",
  ed_force_animation: "Mantener este nivel en dispositivos lentos",
  log_failed: "No se ha podido apuntar la dosis",
  ed_show_weather: "Línea del tiempo meteorológico",
  pump_start_question: "¿Iniciar un Boost de {hours} h?",
  pump_start_question_plain: "¿Iniciar un Boost?",
  pump_start_note: "La bomba funciona ese tiempo y después PoolWise vuelve a su plan.",
  pump_start: "Iniciar Boost",
  pump_cancel_question: "¿Cancelar el Boost?",
  pump_cancel_note: "PoolWise devuelve la bomba a su plan.",
  pump_reason_note: "Apagarla a mano bloquearía el filtrado de hoy, por eso no se ofrece aquí.",
  pump_back: "Volver",
  pump_close: "Cerrar",
  pump_failed: "No se ha podido enviar la orden",
  bottle_unconfirmed: "{amount} contados sin efecto",
  ratio: "Respuesta aprendida a la dosis",
  ratio_acid: "{amount} mL por 0,1 pH",
  ratio_chlorine: "{amount} mL por 10 mV",
  ratio_configured: "configurado {amount}",
  ed_show_pump_button: "Botón de la bomba (Boost, con confirmación)",
  ed_show_ratio: "Respuesta aprendida a la dosis",
  ed_background_effects: "Efectos de fondo (olas y desenfoque)",
  ed_effects_auto: "Automático (ligero en dispositivos lentos)",
  ed_effects_full: "Completo",
  ed_effects_light: "Ligero (olas lentas, sin desenfoque)",
  ed_effects_off: "Desactivado (agua quieta, sin desenfoque)",
};

/** States of the PoolWise sensors the cards show, as the integration names them. */
const FILTRATION_STATES: Record<"en" | "es", Record<string, string>> = {
  en: {
    boost: "Boost",
    running: "Filtering",
    pending: "Hours pending",
    guaranteed_done: "Guaranteed hours done",
    done: "Done for today",
  },
  es: {
    boost: "Boost",
    running: "Filtrando",
    pending: "Horas pendientes",
    guaranteed_done: "Horas garantizadas hechas",
    done: "Hecho por hoy",
  },
};

const CHEMISTRY_STATES: Record<"en" | "es", Record<string, string>> = {
  en: {
    off: "Off",
    management_off: "Automatic management off",
    not_configured: "Dose actions not set",
    pump_off: "Waiting for the pump",
    waiting_flow: "Waiting for flow",
    no_reading: "No reading",
    stale_reading: "Reading too old",
    out_of_range: "Reading not credible",
    verifying: "Probe being checked",
    dosing: "Dosing",
    mixing: "Mixing",
    blocked: "Blocked",
    in_range: "Fine",
    cannot_correct: "Cannot correct",
    ph_first: "pH goes first",
    ph_too_high: "pH too high",
    low_confidence: "Probe not trusted",
    bottle_empty: "Bottle empty",
    waiting_other: "Pause between products",
    daily_limit: "Daily limit reached",
    would_dose: "Would dose (shadow)",
    dose_requested: "Dose requested",
    retry_wait: "Waiting to retry",
  },
  es: {
    off: "Apagado",
    management_off: "Gestión automática apagada",
    not_configured: "Acciones de dosis sin configurar",
    pump_off: "Esperando a la bomba",
    waiting_flow: "Esperando caudal",
    no_reading: "Sin lectura",
    stale_reading: "Lectura antigua",
    out_of_range: "Lectura no creíble",
    verifying: "Verificando la sonda",
    dosing: "Dosificando",
    mixing: "Mezclando",
    blocked: "Bloqueado",
    in_range: "Correcto",
    cannot_correct: "No puede corregir",
    ph_first: "Primero el pH",
    ph_too_high: "pH demasiado alto",
    low_confidence: "Sonda no fiable",
    bottle_empty: "Garrafa vacía",
    waiting_other: "Pausa entre productos",
    daily_limit: "Tope diario alcanzado",
    would_dose: "Dosificaría (sombra)",
    dose_requested: "Dosis pedida",
    retry_wait: "Esperando para reintentar",
  },
};

function supported(language: string | undefined | null): language is string {
  const code = (language || "").toLowerCase();
  return code.startsWith("es") || code.startsWith("en");
}

export function isSpanish(language: string): boolean {
  return language.toLowerCase().startsWith("es");
}

/** Language the user picked in their Home Assistant profile. */
export function profileLanguage(hass?: HomeAssistant): string | undefined {
  return hass?.locale?.language || hass?.language || undefined;
}

/**
 * Language of a card. With `es` or `en` in its options, that one. Otherwise
 * the language of the user profile; if it is missing or the cards are not
 * translated into it, the language of the server; and failing that, English.
 */
export function resolveLanguage(hass: HomeAssistant | undefined, option?: string): string {
  if (option === "es" || option === "en") return option;
  const profile = profileLanguage(hass);
  if (supported(profile)) return profile;
  const server = hass?.config?.language;
  if (supported(server)) return server;
  return "en";
}

/** Whether two language tags are the same language (es-419 and es are). */
export function sameLanguage(a: string | undefined, b: string | undefined): boolean {
  if (!a || !b) return false;
  return a.toLowerCase().split("-")[0] === b.toLowerCase().split("-")[0];
}

/** Name of a state of a PoolWise sensor in a language, if the cards know it. */
export function stateLabel(language: string, key: string, state: string): string | undefined {
  const code = isSpanish(language) ? "es" : "en";
  if (key === "filtration_status") return FILTRATION_STATES[code][state];
  if (key === "acid_status" || key === "chlorine_status") return CHEMISTRY_STATES[code][state];
  return undefined;
}

/** Text of a key in a language. */
export function t(
  language: string,
  key: Key,
  values: Record<string, string | number> = {},
): string {
  let text = (isSpanish(language) ? ES : EN)[key] ?? EN[key] ?? key;
  for (const [name, value] of Object.entries(values)) {
    text = text.replace(`{${name}}`, String(value));
  }
  return text;
}

/** Format a number with the decimal separator of the language. */
export function num(
  language: string,
  value: number | null | undefined,
  decimals = 1,
): string {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return "—";
  }
  const text = value.toFixed(decimals);
  return isSpanish(language) ? text.replace(".", ",") : text;
}

export type { Key as TextKey };
