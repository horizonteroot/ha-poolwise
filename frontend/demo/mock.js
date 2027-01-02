// Mock of Home Assistant for the demo page: states, the two PoolWise
// WebSocket commands, history and statistics, all with synthetic data.

const params = new URLSearchParams(location.search);
const HOUR = 3600000;
const DAY = 24 * HOUR;

// Freeze the time of day so that the demo always shows the same moment.
const [demoHour, demoMinute] = (params.get("now") || "13:40").split(":").map(Number);
const RealDate = Date;
const target = new RealDate();
target.setHours(demoHour, demoMinute || 0, 0, 0);
const offset = target.getTime() - RealDate.now();
class DemoDate extends RealDate {
  constructor(...args) {
    if (args.length) super(...args);
    else super(RealDate.now() + offset);
  }
  static now() {
    return RealDate.now() + offset;
  }
}
window.Date = DemoDate;

const now = Date.now();
const midnight = new Date(now);
midnight.setHours(0, 0, 0, 0);
const today = midnight.getTime();
const at = (hours) => new Date(today + hours * HOUR).toISOString();

// lang: language of the user profile; server: language of the server.
const language = params.get("lang") || "en";
const serverLanguage = params.get("server") || language;
const cardLanguage = params.get("language") || "auto";
const shown = cardLanguage === "auto"
  ? (/^(es|en)/.test(language) ? language : /^(es|en)/.test(serverLanguage) ? serverLanguage : "en")
  : cardLanguage;
const spanish = shown.startsWith("es");
// flow: on (default) | off | waiting | old. What the cards show while the
// probes have no validated reading.
const flow = params.get("flow") || "on";
// dose: progress (default) | external | unknown | last | response | no_flow |
// both | none | mixing | mixing_paused | mixing_settle. external: started outside PoolWise, with no target; unknown:
// the same with no volume either (no counter, flow rate not known).
const dose = params.get("dose") || "progress";
// pumps: both (default) | acid | chlorine | none. Which products have a
// peristaltic pump; a product without one is dosed by hand and has no bottle.
const pumps = params.get("pumps") || "both";
const hasPump = (product) => pumps === "both" || pumps === product;
// sky: condition of the weather entity, or none (no weather data at all), or
// legacy (only the air temperature of an older integration).
const sky = params.get("sky") || "sunny";
// boost: 1 (a boost under way, 80 minutes left).
const boost = params.get("boost") === "1";
// bottles: full (default: volume and weight) | unconfirmed (chlorine doses
// counted without effect) | legacy (an older integration: volume only).
const bottles = params.get("bottles") || "full";
// suggest: on (default) | unknown | absent. The suggested chlorine dose of a
// pool whose chlorine is dosed by hand.
const suggest = params.get("suggest") || "on";
// care: on (default: all is well, cooperative with SolarSplit) | issues (a
// request refused, a dose the scale did not confirm, a probe not trusted,
// the filter clogged, tablets and something to add by hand) | none (an
// integration older than the pool care sensors).
const care = params.get("care") || "on";
// What the pool costs: on | long (large amounts in a long currency) | none
// (no prices, or an older integration: no block).
const cost = params.get("cost") || "on";
// hours: auto (default: the automatic mode tells why today has its hours) |
// manual (hours forced for three days) | forced (forced until changed) |
// none (an integration older than the breakdown of the hours).
const hoursMode = params.get("hours") || "auto";
// kit: on (default: the test kit can be read from a photo) | task (a task
// to measure with the kit is open too) | ai (an AI task reads the photo as
// well, and agrees) | disagree (it does not agree) | retake (a reflection on
// the photo) | range (a chlorine deeper than its last strip: 1.5 ppm or
// more) | above (a chlorine turned orange: above its scale, and a pH that
// cannot be trusted) | none (an integration older than the photo of the kit).
const kit = params.get("kit") || "on";
// filter: none (default) | question (the pump draws more after a stop:
// PoolWise asks whether the filter or the basket were cleaned).
const filterMode = params.get("filter") || "none";
// tasks: default (those of the other parameters) | long (a dose by hand
// with a very long title, a task whose description repeats its title, and
// a long line of the weather plan: nothing may run past the card).
const tasksMode = params.get("tasks") || "default";
// weather: none (default) | mud (mud rain tomorrow: the plan is adjusted and
// the vacuum is asked for) | cleaning (the cleaning mode, vacuuming) | alert
// (an orange warning for rain in force) | failing (the key of AEMET has
// expired) | expiring (it expires in 9 days) | quiet (nothing to tell).
const weather = params.get("weather") || "none";
// ratio: on (default) | none (an integration without the response sensors)
// | noise (the first day of the chlorine response: one value, whose first
// mean is off by rounding noise, and nothing yet for the acid).
const ratio = params.get("ratio") || "on";
// temps: default | noise (water and air at the same constant temperature,
// but for rounding noise in the first statistic).
const temps = params.get("temps") || "default";
// suction: none (default: an integration without the select) | skimmers |
// main_drain | cleaner | mixed.
const suction = params.get("suction") || "none";

function hoursAttributes() {
  if (hoursMode === "none") return {};
  if (hoursMode === "manual" || hoursMode === "forced") {
    return {
      mode: "manual",
      reason: "manual",
      forced_hours: 5,
      forced_duration: hoursMode === "manual" ? "days" : "until_changed",
      forced_until: hoursMode === "manual" ? at(24 * 3) : null,
      summary: spanish ? "5 h forzadas a mano" : "5 h forced by hand",
    };
  }
  return {
    mode: "automatic",
    reason: "automatic",
    base_hours: 5,
    weather_factor: 1.3,
    summary: spanish
      ? "6,5 h: agua a 26,4 °C, UV 9 y 31 °C de máxima"
      : "6.5 h: water at 26.4 °C, UV 9 and 31 °C max",
  };
}

const KEYS = {
  sensor: [
    "water_temperature", "ph", "orp", "guaranteed_hours", "maximum_hours",
    "filtered_hours_today", "filtration_deadline", "filtration_status",
    "explanation", "boost_end", "acid_status", "chlorine_status",
    "acid_dosed_today", "chlorine_dosed_today", "acid_proposed_dose",
    "chlorine_proposed_dose", "acid_remaining", "chlorine_remaining",
    "acid_remaining_percent", "chlorine_remaining_percent", "acid_consumed",
    "chlorine_consumed", "acid_days_remaining", "chlorine_days_remaining",
    "ph_confidence", "orp_confidence", "ph_calibration_due",
    "orp_calibration_due", "ph_probe_life", "orp_probe_life",
    "model_confidence", "smart_hours", "acid_suggested_dose", "irradiance",
    "irradiation_today", "forecast_24h",
    ...(cost === "none" ? [] : ["cost_today", "cost_month"]),
    ...((kit === "on" || kit === "none") && weather === "none" && tasksMode !== "long" && filterMode !== "question" ? [] : ["open_tasks"]),
    ...(weather === "none" ? [] : ["cleaning_assistant"]),
    ...(weather === "none" && tasksMode !== "long" ? [] : ["weather_risk"]),
    ...(suggest === "absent" ? [] : ["chlorine_suggested_dose"]),
    ...(ratio === "none" ? [] : ["acid_response", "chlorine_response"]),
    ...(sky === "none" || sky === "legacy" ? [] : ["air_temperature", "uv_index"]),
    ...["acid", "chlorine"].filter(hasPump).map((product) => `${product}_dose`),
    ...(care === "none"
      ? []
      : [
          "coordination", "langelier_index", "min_free_chlorine", "filter_state",
          "filter_hours", "pump_power_deviation", "tablets", "shock",
          "manual_suggestion",
          ...(care.startsWith("alkalinity") ? ["total_alkalinity"] : []),
        ]),
  ],
  binary_sensor: [
    "pump_running", "urgency", "boost_active", "interlock_alarm", "ph_alarm",
    "orp_alarm", "acid_blocked", "chlorine_blocked", "acid_bottle_low",
    "chlorine_bottle_low",
    ...(care === "none"
      ? []
      : [
          "safe_to_swim", "safety_stop", "ph_probe_decalibrated",
          "orp_probe_decalibrated", "frost_protection",
        ]),
  ],
  todo: (kit === "on" || kit === "none") && weather === "none" && tasksMode !== "long" && filterMode !== "question" ? [] : ["tasks"],
  button: [
    "boost", "cancel_boost", "acknowledge_safety_stop",
    ...(weather === "none"
      ? []
      : [
          "cleaning_start", "cleaning_start_waste", "backwash_start",
          "cleaning_next", "cleaning_stop", "cleaning_floor_clean",
        ]),
    ...["acid", "chlorine"].filter(hasPump).map((product) => `${product}_dose_suggested`),
  ],
  number: ["boost_duration"],
  select: suction === "none" ? [] : ["suction"],
};
const entities = {};
for (const [domain, keys] of Object.entries(KEYS)) {
  for (const key of keys) entities[key] = `${domain}.poolwise_${key}`;
}

const SOURCES = {
  pump: "switch.pool_pump",
  pump_running: "binary_sensor.pool_pump_running",
  air_temperature: "sensor.outdoor_temperature",
  plan: "sensor.solarsplit_pool_pump_plan",
  acid_pump_state: "binary_sensor.acid_pump",
  chlorine_pump_state: "binary_sensor.chlorine_pump",
  ph: "sensor.pool_ph",
  orp: "sensor.pool_orp",
  water_temperature: "sensor.pool_water_temperature",
  weather: sky === "none" || sky === "legacy" ? null : "weather.home",
};

const config = {
  entry_id: "demo",
  title: "PoolWise",
  version: "0.8.4",
  entities,
  sources: SOURCES,
  settings: {
    ph: { setpoint: 7.3, band_low: 7.2, band_high: 7.5, alarm_low: 6.8, alarm_high: 7.8, valid_min: 6, valid_max: 9 },
    orp: { setpoint: 720, band_low: 680, band_high: 760, alarm_low: 600, alarm_high: 820, valid_min: 200, valid_max: 950 },
    day_start: "00:00:00",
    deadline: "17:00:00",
    min_flow_minutes: 15,
    temperature_min_run: 10,
    dosing: {
      acid: { pump: hasPump("acid"), bottle: hasPump("acid") },
      chlorine: { pump: hasPump("chlorine"), bottle: hasPump("chlorine") },
    },
    prime: { volume_ml: 50, max_minutes: 3 },
  },
  ...(kit === "none" ? {} : { kit_photo: { ai: kit === "ai" || kit === "disagree" } }),
};

const explanation = !hasPump("acid")
  ? spanish
    ? "Filtrando con excedente solar: llevo 3,2 de las 6,5 h de hoy. El pH está algo alto (7,42): echa unos 0,6 L de ácido a mano, la mitad ahora."
    : "Filtering on solar surplus: 3.2 of today's 6.5 h are done. pH is slightly high (7.42): add about 0.6 L of acid by hand, half of it now."
  : spanish
  ? "Filtrando con excedente solar: llevo 3,2 de las 6,5 h de hoy y el plan termina antes de las 17:00. El pH está algo alto (7,42), así que estoy dosificando 300 mL de ácido."
  : "Filtering on solar surplus: 3.2 of today's 6.5 h are done and the plan ends before 17:00. pH is slightly high (7.42), so I am dosing 300 mL of acid.";

const STATES = {
  water_temperature: ["26.4", { measured_at: at(13.6), stale: false, unit_of_measurement: "°C" }],
  ph: ["7.42", { valid_now: true, setpoint: 7.3, band_low: 7.2, band_high: 7.5 }],
  orp: ["712", { valid_now: true, setpoint: 720, band_low: 680, band_high: 760, unit_of_measurement: "mV" }],
  guaranteed_hours: [hoursMode === "auto" || hoursMode === "none" ? "6.5" : "5", hoursAttributes()],
  maximum_hours: ["9", {}],
  filtered_hours_today: ["3.2", {}],
  filtration_deadline: [at(17), {}],
  filtration_status: ["running", {}],
  explanation: ["running", { text: explanation }],
  boost_end: ["unknown", {}],
  acid_status: ["dosing", { mode: "automatic", proposed_dose: 60 }],
  chlorine_status: ["in_band", { mode: "automatic", proposed_dose: 0 }],
  acid_dosed_today: ["140", {}],
  chlorine_dosed_today: ["220", {}],
  acid_proposed_dose: ["60", {}],
  chlorine_proposed_dose: ["0", {}],
  acid_remaining: ["16400", bottles === "legacy" ? {} : {
    capacity_ml: 25000, capacity_kg: 28.8, remaining_kg: 18.9, density: 1.15, unconfirmed_ml: 0,
  }],
  chlorine_remaining: ["5200", bottles === "legacy" ? {} : {
    capacity_ml: 25000, capacity_kg: 30, remaining_kg: 6.2, density: 1.2,
    unconfirmed_ml: bottles === "unconfirmed" ? 1300 : 0,
  }],
  acid_remaining_percent: ["66", {}],
  chlorine_remaining_percent: ["21", {}],
  acid_consumed: ["8600", {}],
  chlorine_consumed: ["19800", {}],
  acid_days_remaining: ["74", {}],
  chlorine_days_remaining: ["19", {}],
  ph_confidence: ["high", {}],
  orp_confidence: ["medium", {}],
  ph_calibration_due: ["23", {}],
  orp_calibration_due: ["-4", {}],
  ph_probe_life: ["82", {}],
  orp_probe_life: ["64", {}],
  model_confidence: ["high", {}],
  smart_hours: ["6.5", {}],
  pump_running: ["on", { since: at(10.5) }],
  urgency: ["off", {}],
  boost_active: ["off", {}],
  interlock_alarm: ["off", {}],
  ph_alarm: ["off", {}],
  orp_alarm: ["off", {}],
  acid_blocked: ["off", {}],
  chlorine_blocked: ["off", {}],
  acid_bottle_low: ["off", {}],
  chlorine_bottle_low: ["on", {}],
  boost: ["unknown", {}],
  cancel_boost: ["unknown", {}],
  boost_duration: ["2", {}],
  acid_suggested_dose: ["620", {
    unit: "mL", add_now: 310, ph_from: 7.62, ph_target: 7.3, volume_m3: 48, volume_source: "configured",
    total_alkalinity: 110, total_alkalinity_assumed: true, cyanuric_acid: 30, cyanuric_acid_assumed: true,
    safety_note: spanish
      ? "Echa el ácido con la bomba en marcha, cerca de la impulsión y repartido."
      : "Pour the acid with the pump running, near a return, spread out.",
    reason: null,
  }],
  chlorine_suggested_dose: suggest === "unknown"
    ? ["unknown", { reason: "no_free_chlorine", add_now: null, free_chlorine: null, free_chlorine_target: 1.5 }]
    : ["800", { unit_of_measurement: "mL", add_now: 400, free_chlorine: 0.6, free_chlorine_target: 1.5, reason: null }],
  acid_response: ["0.0145", {
    unit_of_measurement: "pH/100 mL", samples: 14, ml_per_tenth: 690, configured_ml_per_tenth: 700,
    confidence: "high", deviation_percent: -1.4,
  }],
  chlorine_response: ["11.8", {
    unit_of_measurement: "mV/100 mL", samples: 6, ml_per_10mv: 85, configured_ml_per_10mv: 80,
    confidence: "medium", deviation_percent: 6.3,
  }],
  air_temperature: ["29.1", { source: "sensor", source_entity: "sensor.outdoor_temperature", unit_of_measurement: "°C" }],
  uv_index: ["7", { source: "weather", source_entity: "weather.home" }],
  irradiance: ["812", { source: "estimated", source_entity: null, unit_of_measurement: "W/m²" }],
  irradiation_today: ["4.1", { unit_of_measurement: "kWh/m²" }],
  forecast_24h: ["sunny", {}],
  acid_dose: ["idle", { volume_ml: 0, target_ml: null, started_at: null, origin: null, mode: "auto", remaining_minutes: null, last_dose: null, priming: null, last_prime: null }],
  chlorine_dose: ["idle", { volume_ml: 0, target_ml: null, started_at: null, origin: null, mode: "auto", remaining_minutes: null, last_dose: null, priming: null, last_prime: null }],
  acid_dose_suggested: ["unknown", {}],
  chlorine_dose_suggested: ["unknown", {}],
};

const careIssues = care === "issues";
// Chlorine by hand: the pump of the chlorine is being repaired and the pH is high.
const careByHand = care === "byhand";
// A pH probe that is not trusted and no recent test: measure, no amount.
const careMeasure = care === "measure";
const MEASURE = {
  amount: null,
  unit: null,
  since: at(9),
  headline: spanish
    ? "Mide el pH con el kit y anótalo con poolwise.log_water_test: la sonda de pH está descalibrada, así que no se calcula ninguna dosis de ácido con ella."
    : "Measure the pH with the test kit and log it with poolwise.log_water_test: the pH probe is decalibrated, so no acid dose is worked out from it.",
  steps: spanish
    ? [
        "Mide el pH con el kit y anótalo con poolwise.log_water_test: la sonda de pH está descalibrada, así que no se calcula ninguna dosis de ácido con ella.",
        "Recalibra la sonda de pH (o verifícala en una solución patrón) y anótalo con poolwise.log_calibration.",
      ]
    : [
        "Measure the pH with the test kit and log it with poolwise.log_water_test: the pH probe is decalibrated, so no acid dose is worked out from it.",
        "Recalibrate the pH probe (or check it in a standard solution) and log it with poolwise.log_calibration.",
      ],
  suggestions: [{ kind: "measure", product: "acid", probe: "ph", reason: "decalibrated", amount: null, unit: null }],
};
const BY_HAND = {
  amount: 560,
  unit: "mL",
  since: at(9),
  headline: spanish
    ? "Añade 560 mL de cloro líquido (13 %) a mano: la peristáltica de cloro está fuera de servicio."
    : "Add 560 mL of liquid chlorine (13 %) by hand: the chlorine pump is out of service.",
  steps: spanish
    ? [
        "Primero baja el pH (ahora 8,31): añade 800 mL de ácido a mano, la mitad ahora y el resto tras volver a medir (la peristáltica de ácido está bloqueada). Con el pH alto el cloro rinde poco y el ORP sale bajo.",
        "Al menos 30 minutos después, y por otro punto de la piscina, añade el cloro: 560 mL de cloro líquido.",
        "En lugar del cloro líquido: 160 g de dicloro granulado, disuelto antes en un cubo de agua.",
        "Después, como mantenimiento: 4 pastillas de tricloro en el flotador.",
        "Con la bomba en marcha, repártelo por el perímetro o échalo frente a las impulsiones.",
        "No mezcles nunca cloro y ácido: sepáralos al menos 30 minutos y échalos por puntos distintos.",
        "Sin bañistas hasta que lo diga «Apta para el baño».",
        "Anota lo añadido con la acción poolwise.log_manual_dose: el aviso se cierra entonces, o cuando la lectura vuelva a su rango.",
      ]
    : [
        "First lower the pH (now 8.31): add 800 mL of acid by hand, half now and the rest after measuring again (the acid pump is blocked). With a high pH the chlorine does little and the ORP reads low.",
        "At least 30 minutes later, and at another point of the pool, add the chlorine: 560 mL of liquid chlorine.",
        "Instead of the liquid chlorine: 160 g of dichlor granules, dissolved in a bucket of water first.",
        "Afterwards, to keep it up: 4 trichlor tablets in the floater.",
        "With the pump running, spread it around the edge of the pool or pour it in front of the returns.",
        "Never mix chlorine and acid: leave at least 30 minutes between them and add them at different points.",
        "Nobody in the water until Safe to swim says so.",
        "Log what you added with the action poolwise.log_manual_dose: this notice closes then, or when the reading is back in its range.",
      ],
  suggestions: [],
};
if (cost !== "none") {
  // With prices, the cheapest way to add the same chlorine is marked.
  const cheapest = spanish
    ? "Lo más barato: 160 g de dicloro granulado, unos 0,48 EUR (cloro líquido: 0,62 EUR)."
    : "The cheapest: 160 g of dichlor granules, about 0.48 EUR (liquid chlorine: 0.62 EUR).";
  BY_HAND.steps = [...BY_HAND.steps, cheapest];
  BY_HAND.cost_eur = 0.62;
  BY_HAND.currency = "EUR";
  BY_HAND.cheapest = {
    kind: "granular", product: "granular", product_type: "dichlor", amount: 160,
    unit: "g", cost_eur: 0.48, text: cheapest,
  };
}
const CARE_STATES = {
  safe_to_swim: [careIssues ? "off" : "on", { reasons: careIssues ? ["recent_dose", "ph_out_of_range"] : [], wait_minutes: 30 }],
  safety_stop: ["off", { reason: null, stopped_by: "solarsplit" }],
  coordination: ["cooperative", {
    managed: true,
    unmanaged_reason: null,
    active_request: careIssues ? null : { kind: "hold", id: "dose_acid", reason: "dose_acid", status: "accepted", until: at(14.4) },
    last_result: careIssues
      ? { request: "run_request", id: "boost", what: "boost", status: "rejected", reason: "water_heater_priority", at: at(13.2) }
      : null,
    energy_policy: "automatic",
    grid_policy: "cheapest",
  }],
  ph_probe_decalibrated: ["off", { reasons: [], acknowledged: false }],
  orp_probe_decalibrated: [careIssues ? "on" : "off", { reasons: careIssues ? ["reference"] : [], acknowledged: false }],
  frost_protection: ["off", {}],
  shock: ["idle", {}],
  langelier_index: [careIssues ? "-0.62" : "-0.12", {
    state: careIssues ? "corrosive" : "balanced", ph: 7.42, total_alkalinity: careIssues ? 50 : 110,
    calcium_hardness: 250, cyanuric_acid: 30, target_low: -0.3, target_high: 0.3,
    advice: careIssues ? (spanish ? "sube la alcalinidad" : "raise the alkalinity") : null,
  }],
  min_free_chlorine: [careIssues ? "6" : "2.3", { cyanuric_acid: careIssues ? 80 : 30, high: careIssues, limit: 50, unit_of_measurement: "ppm" }],
  filter_state: [careIssues ? "clogged" : "ok", { hours_since_cleaning: careIssues ? 44 : 12 }],
  filter_hours: [careIssues ? "44" : "12", { unit_of_measurement: "h" }],
  pump_power_deviation: [careIssues ? "-11" : "-1", { unit_of_measurement: "%" }],
  tablets: [careIssues ? "2" : "0", { product_type: "trichlor", days_left: careIssues ? 3.5 : null }],
  manual_suggestion: [careByHand ? "acid_then_chlorine" : careMeasure ? "measure" : careIssues ? "granular" : "none", careByHand ? BY_HAND : careMeasure ? MEASURE : {
    suggestions: careIssues
      ? [{
          kind: "granular", reason: "orp_low", product_type: "dichlor", amount: 120, unit: "g",
          cost_eur: cost === "none" ? null : 0.36, cheapest: cost !== "none",
          text: spanish
            ? "Echa 120 g de dicloro granulado (sube el cloro libre unos 1,5 ppm) y espera 1 h antes de bañarte."
            : "Add 120 g of granular dichlor (raises the free chlorine by about 1.5 ppm) and wait 1 h before swimming.",
        }]
      : [],
  }],
};
Object.assign(STATES, CARE_STATES);
const costLong = cost === "long";
STATES.cost_today = [costLong ? "1234.56" : "0.42", {
  electricity: costLong ? 1000.5 : 0.3, electricity_grid: costLong ? 900.25 : 0.21,
  electricity_solar: costLong ? 100.25 : 0.09, product: costLong ? 234.06 : 0.12,
  energy_kwh: 3.1, grid_kwh: 1.1, solar_kwh: 2.0, solar_share: costLong ? 100 : 64,
  currency: costLong ? "CHF" : "EUR", unit_of_measurement: costLong ? "CHF" : "EUR",
}];
STATES.cost_month = [costLong ? "23456.78" : "9.8", {
  electricity: costLong ? 20000.5 : 6.9, product: costLong ? 3456.28 : 2.9,
  solar_share: costLong ? 100 : 58,
  currency: costLong ? "CHF" : "EUR", unit_of_measurement: costLong ? "CHF" : "EUR",
}];
STATES.open_tasks = [
  "1",
  {
    tasks: [
      {
        uid: "kit",
        kind: "measure_kit",
        title: spanish ? "Mide el agua con el kit" : "Measure the water with the kit",
        description: spanish
          ? "La sonda de ORP lleva mucho tiempo sin comprobarse.\nMide el cloro libre y el pH con el kit, con la bomba en marcha."
          : "The ORP probe has gone long without a check.\nMeasure the free chlorine and the pH with the kit, with the pump running.",
        probe: "orp",
        reason: "interval",
        since: at(9),
      },
    ],
  },
];
if (filterMode === "question") {
  const question = {
    uid: "filter",
    kind: "filter_question",
    title: spanish ? "¿Has limpiado el filtro o el cestillo?" : "Have you cleaned the filter or the basket?",
    description: spanish
      ? "La bomba consume un 5 % más que cuando paró la última vez, con la misma aspiración. Sin respuesta en 24 horas se cierra sin cambiar nada."
      : "The pump draws 5 % more power than when it last stopped, with the same suction. With no answer in 24 hours it closes and nothing changes.",
    reason: "power_up",
    since: at(9),
  };
  const others = kit === "task" ? STATES.open_tasks[1].tasks : [];
  STATES.open_tasks = [String(others.length + 1), { tasks: [question, ...others] }];
}
if (tasksMode === "long") {
  const tablets = spanish
    ? "Pon 2 pastillas de tricloro en el dosificador flotante: el cloro tiene el tope diario alcanzado."
    : "Put 2 trichlor tablets in the floating dispenser: the chlorine has reached its daily limit.";
  STATES.open_tasks = [
    "2",
    {
      tasks: [
        {
          uid: "chlorine",
          kind: "add_chlorine",
          title: spanish
            ? "Añade 560 mL de cloro líquido (13 %) a mano: la peristáltica de cloro está fuera de servicio y el ORP lee por debajo de su rango"
            : "Add 560 mL of liquid chlorine (13 %) by hand: the chlorine dosing pump is out of service and the ORP reads below its range",
          description: spanish
            ? "1. Añade 560 mL de cloro líquido (13 %) a mano: la peristáltica de cloro está fuera de servicio y el ORP lee por debajo de su rango.\n2. Con la bomba en marcha, repártelo delante de los impulsores.\n3. Anótalo con poolwise.log_manual_dose_con_un_nombre_de_servicio_muy_largo_que_no_se_puede_partir."
            : "1. Add 560 mL of liquid chlorine (13 %) by hand: the chlorine dosing pump is out of service and the ORP reads below its range.\n2. With the pump running, pour it in front of the return jets.\n3. Log it with poolwise.log_manual_dose_with_a_very_long_service_name_that_cannot_be_broken.",
          product: "chlorine",
          amount: 560,
          unit: "mL",
          reason: "out_of_service",
          since: at(9),
        },
        {
          uid: "tablets",
          kind: "add_tablets",
          title: tablets,
          description: tablets,
          product: "tablets",
          amount: 2,
          unit: "tablets",
          reason: "demand",
          since: at(9),
        },
      ],
    },
  ];
  STATES.weather_risk = [
    "high",
    {
      summary: spanish
        ? "Plan ajustado: aviso naranja de lluvia y tormenta esta tarde, lluvia de barro mañana y viento fuerte el jueves; la filtración se adelanta y la dosificación espera a que pase."
        : "Plan adjusted: orange warning of rain and storm this afternoon, mud rain tomorrow and strong wind on Thursday; the filtration is brought forward and the dosing waits for it to pass.",
      episodes: [],
    },
  ];
}
if (weather !== "none") {
  STATES.open_tasks = [
    "1",
    {
      tasks: [
        {
          uid: "vacuum",
          kind: "vacuum",
          title: spanish ? "Pasa el limpiafondos" : "Vacuum the pool",
          description: spanish
            ? "La lluvia de barro ha dejado suciedad en el fondo."
            : "The mud rain left dirt on the floor.",
          reason: "mud_rain",
          since: at(9),
        },
      ],
    },
  ];
  const SOURCES_OK = {
    forecast: { configured: true, ok: true },
    alert_entities: { configured: false, ok: null },
    aemet: { configured: true, ok: true },
    dust: { configured: true, ok: true },
  };
  const QUIET = {
    summary: null,
    next_episode: null,
    active_alerts: [],
    sources_ok: true,
    sources_failing: [],
    aemet_key_expires: new Date(Date.now() + 90 * 24 * HOUR).toISOString(),
    aemet_key_notice: false,
    episodes: [],
    alerts: [],
    adjustments: { chlorine_setpoint: null, extra_hours: 0, dosing_paused: false, storm_stop: false, frost_ahead: false },
    sources: SOURCES_OK,
  };
  const mud = {
    kind: "mud_rain",
    level: "medium",
    start: at(38),
    end: at(44),
    phase: "before",
    reason: spanish
      ? "Lluvia de barro mañana: 4 mm en una hora, polvo 180 µg/m³"
      : "Mud rain tomorrow: 4 mm in an hour, dust 180 µg/m³",
    adjusts: true,
    extra_hours: 1,
  };
  const rain = {
    kind: "rain",
    level: "orange",
    start: at(0),
    end: new Date(today + 24 * HOUR - 60000).toISOString(),
    area: "Example zone",
    headline: "Orange rain warning",
  };
  const plan = spanish
    ? ["No se dosifica mientras llueve.", "Después, 1 h más de filtrado.", "Después habrá que pasar el limpiafondos."]
    : ["Nothing is dosed while it rains.", "Afterwards, 1 h more of filtration.", "Afterwards the pool will need vacuuming."];
  const WEATHER = {
    quiet: ["none", QUIET],
    alert: ["high", {
      ...QUIET,
      active_alerts: [rain],
      alerts: [{ ...rain, source: "aemet" }],
      next_episode: { kind: "heavy_rain", level: "high", start: rain.start, end: rain.end, phase: "during", reason: "", adjusts: true, extra_hours: 2 },
      episodes: [{
        kind: "heavy_rain", level: "high", start: rain.start, end: rain.end, phase: "during", status: "active",
        reason: spanish ? "Lluvia fuerte ahora: aviso naranja" : "Heavy rain now: orange warning",
        plan: plan.slice(0, 1), actions: ["no_dosing_rain"], extra_hours: 0,
      }],
      adjustments: { ...QUIET.adjustments, dosing_paused: true },
    }],
    // Gusts under a wind episode, over the leaves threshold, tomorrow.
    leaves: ["none", { ...QUIET, leaf_wind: { start: at(34), gust: 46, cleaner: suction === "cleaner" || suction === "mixed" } }],
    leaves_mud: ["medium", {
      ...QUIET,
      next_episode: mud,
      episodes: [{ ...mud, status: "forecast", plan, actions: ["no_dosing_rain", "hours_after", "mud_vacuum"] }],
      leaf_wind: { start: at(34), gust: 46, cleaner: true },
    }],
    failing: ["none", {
      ...QUIET,
      sources_ok: false,
      sources_failing: [{ source: "aemet", reason: "key_expired" }],
      aemet_key_expires: new Date(Date.now() - 2 * 24 * HOUR).toISOString(),
      aemet_key_notice: true,
      sources: { ...SOURCES_OK, aemet: { configured: true, ok: false, error: "key expired" } },
    }],
    expiring: ["medium", {
      ...QUIET,
      summary: spanish ? "Plan ajustado: lluvia de barro mañana" : "Plan adjusted: mud rain tomorrow",
      next_episode: mud,
      episodes: [{ ...mud, status: "forecast", plan, actions: ["no_dosing_rain", "hours_after", "mud_vacuum"] }],
      aemet_key_expires: new Date(Date.now() + 9 * 24 * HOUR - 60000).toISOString(),
      aemet_key_notice: true,
    }],
  };
  STATES.weather_risk = WEATHER[weather] || [
    "medium",
    {
      ...QUIET,
      summary: spanish ? "Plan ajustado: lluvia de barro mañana" : "Plan adjusted: mud rain tomorrow",
      next_episode: mud,
      episodes: [{ ...mud, status: "forecast", plan, actions: ["no_dosing_rain", "hours_after", "mud_vacuum"] }],
      adjustments: { ...QUIET.adjustments, chlorine_setpoint: null, extra_hours: 0 },
    },
  ];
  STATES.cleaning_assistant =
    weather === "cleaning"
      ? [
          "vacuuming",
          {
            mode: "vacuum",
            step: 2,
            steps: 3,
            waiting: false,
            instructions: spanish
              ? "Pasa el limpiafondos: la bomba se mantiene en marcha hasta las 16:40, sin dosificar."
              : "Vacuum the floor: the pump is kept running until 16:40, with no dosing.",
          },
        ]
      : ["idle", { mode: null, instructions: null }];
}
STATES.tasks = ["1", {}];
STATES.suction = [suction, { options: ["skimmers", "main_drain", "cleaner", "mixed"] }];
if (careIssues) {
  STATES.chlorine_status = ["scale_unconfirmed", { mode: "automatic", proposed_dose: 0 }];
}
// The total alkalinity: a low test with its batch of increaser suggested
// ("alkalinity"), and the estimate once the batch was logged
// ("alkalinity_estimated").
if (care.startsWith("alkalinity")) {
  const estimated = care === "alkalinity_estimated";
  const tested = new Date(today - 2 * 24 * HOUR + 9 * HOUR).toISOString();
  STATES.total_alkalinity = [estimated ? "84.9" : "70", {
    unit_of_measurement: "ppm",
    source: estimated ? "estimated" : "measured",
    estimated,
    measured: 70,
    measured_at: tested,
    added_ppm: estimated ? 14.9 : 0,
    added_grams: estimated ? 1300 : 0,
    last_added_at: estimated ? at(12.7) : null,
    state: estimated ? "waiting" : "low",
    reason: null,
    retest_at: estimated ? at(36.7) : null,
    minimum: 80, target: 100, maximum: 120,
    suggested_grams: estimated ? null : 1310,
    held_by: null,
  }];
  if (!estimated) {
    STATES.manual_suggestion = ["alkalinity_up", {
      suggestions: [{
        kind: "alkalinity_up", product: "alkalinity_increaser", product_type: "sodium_bicarbonate",
        reason: "alkalinity_low", amount: 1310, unit: "g", pump_running: true,
        cost_eur: cost === "none" ? null : 2.62, cheapest: false,
        text: spanish
          ? "Alcalinidad total baja: 70 ppm (medida hace 2 días). Añade 1310 g de elevador de alcalinidad (bicarbonato sódico): unos +15 ppm."
          : "Low total alkalinity: 70 ppm (measured 2 days ago). Add 1310 g of alkalinity increaser (sodium bicarbonate): about +15 ppm.",
      }],
      steps: [], headline: null, amount: null, unit: null, currency: "EUR",
    }];
  }
}

const states = {};
for (const [key, [state, attributes]] of Object.entries(STATES)) {
  if (entities[key]) states[entities[key]] = { entity_id: entities[key], state, attributes };
}
states[SOURCES.air_temperature] = { entity_id: SOURCES.air_temperature, state: "29.1", attributes: {} };
states[SOURCES.pump_running] = { entity_id: SOURCES.pump_running, state: "on", attributes: {} };
states[SOURCES.acid_pump_state] = { entity_id: SOURCES.acid_pump_state, state: "on", attributes: {} };
states[SOURCES.chlorine_pump_state] = { entity_id: SOURCES.chlorine_pump_state, state: "off", attributes: {} };
states[SOURCES.ph] = { entity_id: SOURCES.ph, state: "7.42", attributes: {} };
states[SOURCES.orp] = { entity_id: SOURCES.orp, state: "712", attributes: { unit_of_measurement: "mV" } };
states[SOURCES.water_temperature] = { entity_id: SOURCES.water_temperature, state: "26.4", attributes: {} };

const patch = (key, state, attributes = {}) => {
  const entity = states[entities[key]];
  entity.state = state;
  entity.attributes = { ...entity.attributes, ...attributes };
};
if (careByHand) {
  // The water the suggestion is for: hardly any chlorine and a high pH.
  states[SOURCES.ph].state = "8.31";
  states[SOURCES.orp].state = "289";
  patch("ph", "8.31");
  patch("orp", "289");
  patch("acid_status", "blocked");
  patch("acid_blocked", "on");
  patch("chlorine_status", "off");
  patch("safe_to_swim", "off", { reasons: ["ph_out_of_range", "orp_out_of_range"] });
  patch(
    "explanation",
    spanish
      ? "El agua necesita cloro y PoolWise no lo va a dosificar: añade 560 mL de cloro líquido a mano, después de bajar el pH."
      : "The pool needs chlorine and PoolWise will not dose it: add 560 mL of liquid chlorine by hand, after lowering the pH.",
    {
      text: spanish
        ? "El agua necesita cloro y PoolWise no lo va a dosificar: añade 560 mL de cloro líquido a mano, después de bajar el pH."
        : "The pool needs chlorine and PoolWise will not dose it: add 560 mL of liquid chlorine by hand, after lowering the pH.",
    },
  );
}
if (flow === "settling") {
  // Flow for long enough, but the pH probe is still coming back from the
  // jump it gave when the pump started; the ORP never moved.
  states[SOURCES.ph].state = "7.61";
  patch("pump_running", "on", { since: new Date(now - 25 * 60000).toISOString() });
  patch("ph", "unknown", {
    valid_now: false, measured_at: null, waiting_reason: "reading_settling",
    settling: { drift: -0.06, tolerance: 0.02, window_minutes: 10 },
  });
  patch("acid_status", "reading_settling");
} else if (flow !== "on") {
  const stopped = flow !== "waiting";
  // The raw probes read on, whatever the pump does.
  states[SOURCES.ph].state = "7.61";
  states[SOURCES.orp].state = "655";
  states[SOURCES.water_temperature].state = "24.9";
  states[SOURCES.acid_pump_state].state = "off";
  states[SOURCES.pump_running].state = stopped ? "off" : "on";
  patch("pump_running", stopped ? "off" : "on", {
    since: stopped ? null : new Date(now - 9 * 60000).toISOString(),
  });
  patch("filtration_status", stopped ? "pending" : "running");
  patch("acid_status", stopped ? "pump_off" : "waiting_flow");
  patch("chlorine_status", stopped ? "pump_off" : "waiting_flow");
  if (flow === "old") {
    const measured = new Date(now - 30 * HOUR).toISOString();
    patch("ph", "7.42", { valid_now: false, measured_at: measured });
    patch("orp", "712", { valid_now: false, measured_at: measured });
    patch("water_temperature", "26.4", { measured_at: measured, stale: true });
  } else {
    patch("ph", "unknown", { valid_now: false, measured_at: null });
    patch("orp", "unknown", { valid_now: false, measured_at: null });
    patch("water_temperature", "unknown", { measured_at: null, stale: true });
  }
}
// offset: none (default: an integration that does not correct the probes) |
// running | started | stopped | rest | problem. What the probes read more
// with the pump running, and the value corrected for it.
const flowOffset = params.get("offset") || "none";
if (flowOffset !== "none") {
  const learned = new Date(now - 20 * HOUR).toISOString();
  const model = (value, samples, spread) => ({
    flow_offset: value, offset_mode: "auto", offset_source: "learned", offset_problem: null,
    offset_samples: samples, offset_spread: spread, offset_learned_at: learned,
  });
  const cases = {
    // Settled with flow: 7.88 on the probe, 0.52 too much.
    running: ["7.36", "690", "running_settled", false, null, 7.88, 688, true],
    // The pump just started and the probe jumped: the value of before.
    started: ["7.34", "690", "running_settling", true, "pump_started", 8.11, 680, false],
    // The pump just stopped and the probe dropped.
    stopped: ["7.36", "690", "resting_settling", true, "pump_stopped", 6.43, 704, false],
    // An hour at rest: the reading of the probe is the reference.
    rest: ["7.34", "690", "resting_settled", false, null, 7.34, 690, false],
    problem: ["7.88", "688", "running_settled", false, null, 7.88, 688, true],
  };
  const [ph, orp, phase, estimated, reason, rawPh, rawOrp, valid] = cases[flowOffset] || cases.running;
  const measured = new Date(now - (estimated ? 12 : 1) * 60000).toISOString();
  const shared = { phase, estimated, estimated_reason: reason, valid_now: valid, measured_at: measured };
  patch("ph", ph, { ...model(0.52, 5, 0.02), ...shared, raw: rawPh });
  patch("orp", orp, { ...model(-2, 5, 1), ...shared, raw: rawOrp });
  if (flowOffset === "problem") {
    patch("ph", ph, { flow_offset: 0, offset_problem: "too_scattered", offset_spread: 0.31 });
    patch("acid_status", "low_confidence");
  }
  states[SOURCES.ph].state = String(rawPh);
  states[SOURCES.orp].state = String(rawOrp);
  if (phase.startsWith("resting")) {
    states[SOURCES.pump_running].state = "off";
    patch("pump_running", "off", { since: null });
    patch("acid_status", "pump_off");
    patch("chlorine_status", "pump_off");
  }
}
// The doses. The real state of each peristaltic pump goes with its sensor.
const minutesAgo = (minutes) => new Date(now - minutes * 60000).toISOString();
const setDose = (product, state, attributes) => {
  if (!entities[`${product}_dose`]) return;
  patch(`${product}_dose`, state, attributes);
  states[SOURCES[`${product}_pump_state`]].state = state === "idle" ? "off" : "on";
};
if (flow === "on") {
  const progress = {
    volume_ml: 120, target_ml: 300, started_at: minutesAgo(12), origin: "poolwise_auto",
    mode: "auto", remaining_minutes: 6,
  };
  const lastDose = (response) => ({
    last_dose: {
      volume_ml: 300, target_ml: 300, started_at: minutesAgo(30), ended_at: minutesAgo(15),
      origin: "poolwise_auto", response,
    },
  });
  states[SOURCES.acid_pump_state].state = "off";
  if (dose === "progress" || dose === "both") setDose("acid", "dosing", progress);
  if (dose === "both") {
    setDose("chlorine", "dosing", {
      volume_ml: 340, target_ml: null, started_at: minutesAgo(9), origin: "external",
      mode: "shadow", remaining_minutes: null,
    });
  }
  if (dose === "external") {
    setDose("acid", "dosing", {
      volume_ml: 120, target_ml: null, started_at: minutesAgo(5), origin: "external",
      mode: "shadow", remaining_minutes: null,
    });
  }
  if (dose === "unknown") {
    setDose("acid", "dosing", {
      volume_ml: null, target_ml: null, started_at: minutesAgo(1), origin: "external",
      mode: "auto", remaining_minutes: null,
    });
  }
  if (dose === "last") setDose("acid", "idle", lastDose(null));
  if (dose === "response") setDose("acid", "idle", lastDose(-0.06));
  if (dose === "no_flow") {
    // The peristaltic pump runs with the filtration pump stopped.
    setDose("acid", "no_flow", { ...progress, volume_ml: 40, remaining_minutes: 10 });
    states[SOURCES.pump_running].state = "off";
    patch("pump_running", "off", { since: null });
    patch("interlock_alarm", "on");
    patch("filtration_status", "pending");
  }
  if (!["progress", "both", "external", "unknown"].includes(dose)) {
    patch("acid_status", "in_range");
  }
  if (!hasPump("acid")) {
    patch("acid_status", "would_dose");
    states[SOURCES.acid_pump_state].state = "off";
  }
}
// dose=priming: the chlorine pump is being primed, its outlet in a
// container, with the filtration pump stopped. It is no dose without flow.
if (dose === "priming") {
  setDose("chlorine", "priming", {
    priming: {
      product: "chlorine", target_ml: 50, volume_ml: 18, started_at: minutesAgo(1),
      until: new Date(now + 2 * 60000).toISOString(), seen_running: true,
    },
  });
  states[SOURCES.pump_running].state = "off";
  patch("pump_running", "off", { since: null });
  patch("filtration_status", "pending");
}
// care=stop: the pump was switched on and drew no power (its own switch
// was off); care=watching: the stop has just been acknowledged.
if (care === "stop" || care === "watching") {
  const acknowledged = care === "watching";
  patch("safety_stop", acknowledged ? "off" : "on", {
    reason: acknowledged ? null : "no_flow", stopped_by: acknowledged ? null : "poolwise",
    detail: "no_power", power: 0, since: minutesAgo(6), watching: acknowledged,
  });
  if (!acknowledged) {
    states[SOURCES.pump_running].state = "off";
    patch("pump_running", "off", { since: null });
    patch("filtration_status", "pending");
  }
}
// A dose that ended and is waiting for the water to mix: the status sensor
// says which one and the minutes of flow left (none while the pump is
// stopped, when the wait is paused).
if (dose.startsWith("mixing")) {
  const paused = dose === "mixing_paused";
  const ended = new Date(now - 81 * 60000).toISOString();
  patch("acid_status", paused ? "pump_off" : "mixing", {
    mode: "auto",
    mixing_dose: { started_at: ended, ended_at: ended, volume_ml: 100, origin: "external" },
    mixing_minutes_left: dose === "mixing_settle" ? 0 : 50,
    mixing_paused: paused,
  });
  if (paused) {
    states[SOURCES.pump_running].state = "off";
    patch("pump_running", "off", { since: null });
    patch("filtration_status", "pending");
  }
}
if (boost) {
  patch("boost_active", "on");
  patch("boost_end", new Date(now + 80 * 60000).toISOString());
  patch("filtration_status", "boost");
  patch("pump_running", "on", { since: minutesAgo(40) });
  states[SOURCES.pump_running].state = "on";
}
if (sky !== "none" && sky !== "legacy") {
  states["weather.home"] = { entity_id: "weather.home", state: sky, attributes: { temperature: 29 } };
}
if (sky === "none") delete states[SOURCES.air_temperature];

// fail=1: a state the card cannot draw, to see its error message.
// water: the temperature of the water, which sets its colour (12 is cold
// and deep blue, 28 warm and turquoise). The one of each scene by default.
if (params.get("water")) {
  states[SOURCES.water_temperature].state = params.get("water");
  if (states[entities.water_temperature].state !== "unknown") patch("water_temperature", params.get("water"));
}
if (params.get("fail")) states[entities.ph].attributes = null;

states[SOURCES.plan] = {
  entity_id: SOURCES.plan,
  state: "3.3",
  attributes: {
    plan: [
      { start: at(10.5), hours: 5, kwh: 3.75, grid: false, estimated: false, source: "surplus" },
      { start: at(15.5), hours: 0.5, kwh: 0.38, grid: true, estimated: false, source: "grid" },
    ],
  },
};

const STATE_TEXT = {
  en: {
    running: "Filtering", pending: "Pending", done: "Done", boost: "Boost",
    guaranteed_done: "Guaranteed hours done", dosing: "Dosing", in_band: "In band",
    high: "High", medium: "Medium", low: "Low", pump_off: "Waiting for the pump",
    waiting_flow: "Waiting for flow", reading_settling: "Reading settling", scale_unconfirmed: "Dose not confirmed by the scale", in_range: "Fine", would_dose: "Would dose (shadow)",
  },
  es: {
    running: "Filtrando", pending: "Pendiente", done: "Hecho", boost: "Boost",
    guaranteed_done: "Horas garantizadas hechas", dosing: "Dosificando", in_band: "En banda",
    high: "Alta", medium: "Media", low: "Baja", pump_off: "Esperando a la bomba",
    waiting_flow: "Esperando caudal", reading_settling: "Lectura asentándose", scale_unconfirmed: "Dosis no confirmada por la báscula", in_range: "Correcto", would_dose: "Dosificaría (sombra)",
  },
};

// --- synthetic series --------------------------------------------------------
function noise(seed) {
  const x = Math.sin(seed * 12.9898) * 43758.5453;
  return x - Math.floor(x);
}
const dayOf = (time) => Math.floor((time - today) / DAY);
const hourOf = (time) => ((time - today) / HOUR) % 24 + ((time - today) / HOUR < 0 ? 24 : 0);
const pumpOn = (time) => {
  const hour = ((hourOf(time) % 24) + 24) % 24;
  const start = 10.5 + (noise(dayOf(time) + 3) - 0.5);
  const hours = 5.5 + noise(dayOf(time) + 11) * 3;
  return hour >= start && hour < start + hours;
};
const DOSES = { acid: [11.2, 13.4], chlorine: [10.8, 12.1, 14.6] };
const doseSize = (product, time, index) =>
  Math.round((product === "acid" ? 55 : 60) + noise(dayOf(time) * 7 + index) * 40);

// The learned response to the doses: it settles as the doses add up, and
// only changes a while after each dose, once its effect has been measured.
const RESPONSE_DELAY = 1.5;
function learned(product, time) {
  const daysAgo = Math.max((now - time) / DAY, 0);
  const hour = ((hourOf(time) % 24) + 24) % 24;
  const measured = DOSES[product].filter((dose) => hour >= dose + RESPONSE_DELAY).length;
  const jitter = noise(dayOf(time) * 5 + measured + (product === "acid" ? 31 : 47)) - 0.5;
  const settling = 1 - Math.exp(-daysAgo / 45);
  return product === "acid"
    ? 0.0145 + 0.003 * settling + 0.0012 * jitter
    : 11.8 - 3 * settling + 0.5 * jitter;
}

function sample(key, time) {
  const hour = ((hourOf(time) % 24) + 24) % 24;
  const day = dayOf(time);
  const season = Math.cos(((time - today) / DAY / 365) * 2 * Math.PI);
  const wobble = noise(Math.floor(time / (10 * 60000))) - 0.5;
  switch (key) {
    case "ph":
      // Drifts up through the day and is pulled back by the acid doses.
      return 7.31 + 0.1 * Math.sin(((hour - 5) / 24) * 2 * Math.PI) + 0.05 * (noise(day) - 0.5) + 0.012 * wobble;
    case "orp":
      return 716 - 26 * Math.sin(((hour - 6) / 24) * 2 * Math.PI) + 18 * (noise(day + 5) - 0.5) + 4 * wobble;
    case "water_temperature":
      return 22.3 + 4 * season + 0.7 * Math.sin(((hour - 10) / 24) * 2 * Math.PI) + 0.05 * wobble;
    case "acid_response":
      return learned("acid", time);
    case "chlorine_response":
      return learned("chlorine", time);
    case "air":
      return 19 + 6 * season + 5 * Math.sin(((hour - 9) / 24) * 2 * Math.PI) + 2 * (noise(day + 9) - 0.5) + 0.3 * wobble;
    default:
      return 0;
  }
}

const keyOf = (entityId) => {
  if (entityId === SOURCES.air_temperature) return "air";
  return Object.keys(entities).find((key) => entities[key] === entityId) || "";
};

function history(entityId, start, end) {
  const key = keyOf(entityId);
  const items = [];
  if (key === "pump_running") {
    let previous = null;
    for (let time = start; time <= end; time += 5 * 60000) {
      const state = pumpOn(time) ? "on" : "off";
      if (state !== previous) items.push({ s: state, lu: time / 1000 });
      previous = state;
    }
    return items;
  }
  if (key === "acid_dosed_today" || key === "chlorine_dosed_today") {
    const product = key.startsWith("acid") ? "acid" : "chlorine";
    for (let day = Math.floor((start - today) / DAY); today + day * DAY <= end; day++) {
      const base = today + day * DAY;
      let total = 0;
      if (base >= start) items.push({ s: "0", lu: base / 1000 });
      DOSES[product].forEach((hour, index) => {
        const time = base + hour * HOUR;
        total += doseSize(product, time, index);
        if (time >= start && time <= end) items.push({ s: String(total), lu: time / 1000 });
      });
    }
    if (items.length && items[0].lu * 1000 > start) items.unshift({ s: items[0].s === "0" ? "200" : "0", lu: start / 1000 });
    return items;
  }
  if (key === "acid_response" || key === "chlorine_response") {
    const product = key.startsWith("acid") ? "acid" : "chlorine";
    const text = (time) => learned(product, time).toFixed(product === "acid" ? 4 : 1);
    items.push({ s: text(start), lu: start / 1000 });
    for (let day = Math.floor((start - today) / DAY); today + day * DAY <= end; day++) {
      for (const dose of DOSES[product]) {
        const time = today + day * DAY + (dose + RESPONSE_DELAY) * HOUR;
        if (time > start && time <= end && time <= now) items.push({ s: text(time), lu: time / 1000 });
      }
    }
    return items;
  }
  for (let time = start; time <= end; time += 5 * 60000) {
    items.push({ s: sample(key, time).toFixed(key === "ph" ? 2 : 1), lu: time / 1000 });
  }
  return items;
}

const PERIODS = { "5minute": 5 * 60000, hour: HOUR, day: DAY, week: 7 * DAY, month: 30 * DAY };

// Statistics of a value that never changed, as the recorder gives them: the
// mean of the first period is not the value to the last bit.
function noisyStatistics(end, step, value, noisy, noisyMin) {
  const last = Math.floor(Math.min(end, now) / step) * step;
  const items = [];
  for (let i = 11; i >= 1; i--) {
    const first = i === 11;
    items.push({
      start: last - i * step,
      end: last - (i - 1) * step,
      mean: first ? noisy : value,
      min: first && noisyMin ? noisy : value,
      max: value,
    });
  }
  return items;
}

function statistics(entityId, start, end, period) {
  const key = keyOf(entityId);
  const step = PERIODS[period];
  if (ratio === "noise" && key === "chlorine_response") {
    return noisyStatistics(end, step, 385.9, 385.8999999999999, false);
  }
  if (ratio === "noise" && key === "acid_response") return [];
  if (temps === "noise" && (key === "water_temperature" || key === "air")) {
    return noisyStatistics(end, step, 21.4, 21.399999999999995, true);
  }
  const first = today - Math.ceil((today - start) / step) * step;
  const items = [];
  for (let time = first; time < end; time += step) {
    const item = { start: time, end: time + step };
    if (key === "acid_consumed" || key === "chlorine_consumed") {
      const product = key.startsWith("acid") ? "acid" : "chlorine";
      let change = 0;
      for (let base = today + Math.floor((time - today) / DAY) * DAY; base < time + step; base += DAY) {
        DOSES[product].forEach((hour, index) => {
          const when = base + hour * HOUR;
          if (when >= time && when < time + step && when <= now) change += doseSize(product, when, index);
        });
      }
      item.change = change;
    } else if (key === "filtered_hours_today") {
      let hours = 0;
      for (let base = time; base < time + step && base < now; base += DAY) {
        hours += base >= today ? 3.2 : 5.5 + noise(dayOf(base) + 11) * 3;
      }
      item.change = hours;
      if (step === DAY) item.max = hours;
    } else {
      const values = [];
      for (let i = 0; i < 12; i++) values.push(sample(key, time + ((i + 0.5) / 12) * step));
      item.mean = values.reduce((sum, value) => sum + value, 0) / values.length;
      item.min = Math.min(...values);
      item.max = Math.max(...values);
    }
    items.push(item);
  }
  return items;
}

// The dose log of the integration: the same doses as the daily counters,
// mostly started by PoolWise, some from outside, one poured by hand.
const ORIGINS = ["poolwise_auto", "poolwise_auto", "poolwise_auto", "external", "poolwise_manual", "manual_log"];
function doseLog(start, end) {
  const doses = [];
  for (let day = Math.floor((start - today) / DAY); today + day * DAY <= end; day++) {
    const base = today + day * DAY;
    for (const product of ["acid", "chlorine"]) {
      DOSES[product].forEach((hour, index) => {
        const time = base + hour * HOUR;
        if (time < start || time > end || time > now) return;
        const volume = doseSize(product, time, index);
        const origin = ORIGINS[Math.floor(noise(day * 13 + index + (product === "acid" ? 1 : 2)) * ORIGINS.length)];
        const response = product === "acid" ? -(volume / 1000).toFixed(2) : Math.round(volume / 6);
        doses.push({
          product,
          started_at: new Date(time).toISOString(),
          ended_at: new Date(time + volume * 3000).toISOString(),
          volume_ml: volume,
          target_ml: origin === "external" || origin === "manual_log" ? null : volume,
          origin,
          response: time + 2 * HOUR < now ? response : null,
        });
      });
    }
  }
  return doses;
}

// The photo of the test kit: a stand-in for the integration that reads the
// pixels under the marks and places the tube between its two closest strips
// (plain RGB, enough for the flat colours of a synthetic kit). The marks of
// the last photo are kept and proposed, as the integration does.
const KIT_PROFILE = {
  key: "oto_phenol_red",
  tubes: [
    { key: "free_chlorine", scale: [0.3, 0.5, 1.0, 1.5, 3.0] },
    { key: "ph", scale: [6.8, 7.2, 7.6, 7.8, 8.2] },
  ],
};
const kitPhotos = {};
let kitTemplate = null;
let kitCount = 0;
// What the cards asked about photos, for the smoke test to read.
const kitCalls = [];
window.poolwiseKitCalls = kitCalls;

function kitPixels(dataUrl) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      const context = canvas.getContext("2d");
      context.drawImage(image, 0, 0);
      resolve({ context, width: canvas.width, height: canvas.height });
    };
    image.onerror = () => reject({ code: "kit_photo_invalid", message: "Not an image" });
    image.src = dataUrl;
  });
}

function kitColour(photo, point) {
  const x = Math.round(point[0] * (photo.width - 1));
  const y = Math.round(point[1] * (photo.height - 1));
  const data = photo.context.getImageData(Math.max(x - 3, 0), Math.max(y - 3, 0), 7, 7).data;
  const sum = [0, 0, 0];
  for (let index = 0; index < data.length; index += 4) {
    sum[0] += data[index];
    sum[1] += data[index + 1];
    sum[2] += data[index + 2];
  }
  return sum.map((value) => value / (data.length / 4));
}

function kitRead(photo, tube, where) {
  const sample = kitColour(photo, where.tube);
  const strips = where.strips.map((point) => kitColour(photo, point));
  const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
  let best = null;
  for (let low = 0; low < strips.length - 1; low++) {
    const line = strips[low + 1].map((value, index) => value - strips[low][index]);
    const length = line[0] ** 2 + line[1] ** 2 + line[2] ** 2;
    const along = length
      ? sample.reduce((total, value, index) => total + (value - strips[low][index]) * line[index], 0) / length
      : 0;
    const share = Math.min(1, Math.max(0, along));
    const on = strips[low].map((value, index) => value + share * line[index]);
    const off = distance(sample, on);
    if (!best || off < best.off) best = { off, low, share };
  }
  const step = tube.scale[best.low + 1] - tube.scale[best.low];
  return {
    value: Number((tube.scale[best.low] + best.share * step).toFixed(2)),
    uncertainty: Number(Math.max(0.1, 0.15 * step).toFixed(2)),
    between: [tube.scale[best.low], tube.scale[best.low + 1]],
    issues: [],
    warnings: [],
  };
}

// Where the kit is in a photo. The stand-in cannot look for it: the page
// that draws a synthetic kit says where it drew it, in
// window.poolwiseKitTruth: { positions (fractions of the whole photo),
// strip (width of a strip over the width of the photo), angle, and what to
// answer instead of the plain truth: confidence, reason, doubtful,
// mirrored }. Without it no kit is found, as in a photo of something else.
function kitInto(positions, frame) {
  if (!positions) return null;
  const [left, top, right, bottom] = frame || [0, 0, 1, 1];
  const moved = {};
  let inside = true;
  const move = (point) => {
    const x = (point[0] - left) / (right - left);
    const y = (point[1] - top) / (bottom - top);
    if (x < 0 || x > 1 || y < 0 || y > 1) inside = false;
    return [Number(x.toFixed(4)), Number(y.toFixed(4))];
  };
  for (const [key, where] of Object.entries(positions)) {
    moved[key] = { tube: move(where.tube), strips: where.strips.map(move) };
  }
  return inside ? moved : null;
}

function kitWhole(positions, frame) {
  if (!frame) return positions;
  const [left, top, right, bottom] = frame;
  const move = (point) => [
    Number((left + point[0] * (right - left)).toFixed(4)),
    Number((top + point[1] * (bottom - top)).toFixed(4)),
  ];
  const moved = {};
  for (const [key, where] of Object.entries(positions)) {
    moved[key] = { tube: move(where.tube), strips: where.strips.map(move) };
  }
  return moved;
}

function kitLocate(photo) {
  const truth = window.poolwiseKitTruth;
  const nothing = { confidence: "low", angle: null, strip_px: null, mirrored: false, doubtful: [], reason: "no_kit", positions: null };
  if (!truth) return nothing;
  const positions = kitInto(truth.positions, photo.frame);
  if (!positions) return { ...nothing, reason: "cut" };
  const frame = photo.frame || [0, 0, 1, 1];
  const strip = (truth.strip * photo.width) / (frame[2] - frame[0]);
  const confidence = truth.confidence || (strip < 24 ? "medium" : "high");
  if (confidence === "low") return { ...nothing, reason: truth.reason || "no_kit" };
  return {
    confidence,
    angle: truth.angle,
    strip_px: Number(strip.toFixed(1)),
    mirrored: Boolean(truth.mirrored),
    doubtful: truth.doubtful || [],
    reason: truth.reason || null,
    positions,
  };
}

function kitDescribe(id) {
  const photo = kitPhotos[id];
  const { positions, ...located } = photo.located;
  const proposed = positions || kitInto(kitTemplate, photo.frame);
  return {
    photo_id: id,
    width: photo.width,
    height: photo.height,
    profile: KIT_PROFILE,
    positions: proposed,
    source: positions ? "located" : proposed ? "template" : null,
    located,
    geometry: "factory",
    ai: kit === "ai" || kit === "disagree",
    tolerances: { ph: 0.2, free_chlorine: 0.5 },
  };
}

const kitHex = (colour) => `#${colour.map((value) => Math.round(value).toString(16).padStart(2, "0")).join("")}`;

async function kitCommand(message) {
  kitCalls.push({
    type: message.type,
    photo_id: message.photo_id || null,
    frame: message.frame || null,
    replaces: message.replaces || null,
    positions: message.positions || null,
    confirmed: message.confirmed === undefined ? null : message.confirmed,
  });
  if (message.type === "poolwise/kit_photo/upload") {
    const photo = await kitPixels(message.image);
    const id = `demo-${++kitCount}`;
    photo.frame = message.frame || null;
    if (message.replaces) delete kitPhotos[message.replaces];
    kitPhotos[id] = photo;
    photo.located = kitLocate(photo);
    return kitDescribe(id);
  }
  const photo = kitPhotos[message.photo_id];
  if (message.type === "poolwise/kit_photo/discard") {
    delete kitPhotos[message.photo_id];
    return null;
  }
  if (!photo) throw { code: "kit_photo_not_found", message: "That photo is no longer kept" };
  if (message.type === "poolwise/kit_photo/locate") {
    photo.located = kitLocate(photo);
    return kitDescribe(message.photo_id);
  }
  // Kept as marks of the whole photo, as the integration does.
  kitTemplate = kitWhole(message.positions, photo.frame);
  const tubes = {};
  for (const tube of KIT_PROFILE.tubes) {
    const where = message.positions[tube.key];
    const reading = kitRead(photo, tube, where);
    const [low, high] = reading.between;
    tubes[tube.key] = {
      ...reading,
      nearest: reading.value - low <= high - reading.value ? low : high,
      quality: "good",
      // What was measured, to compare by eye.
      colour: kitHex(kitColour(photo, where.tube)),
      strips: where.strips.map((point) => kitHex(kitColour(photo, point))),
    };
  }
  const result = {
    photo_id: message.photo_id,
    verdict: "local",
    marks: message.confirmed ? "confirmed" : "given",
    can_log: true,
    doubtful: false,
    logged: false,
    values: { free_chlorine: tubes.free_chlorine.value, ph: tubes.ph.value },
    tubes: {
      free_chlorine: { doubtful: false, range: null },
      ph: { doubtful: false, range: null },
    },
    tolerances: { ph: 0.2, free_chlorine: 0.5 },
    local: { quality: "good", issues: [], warnings: [], marks: {}, tubes },
    ai: null,
  };
  if (kit === "retake") {
    tubes.ph.value = null;
    tubes.ph.uncertainty = null;
    tubes.ph.issues = ["glare"];
    tubes.ph.quality = "poor";
    tubes.free_chlorine.quality = "poor";
    result.local.quality = "poor";
    result.local.issues = ["shadow", "glare_ph"];
    result.local.marks = { glare_ph: ["ph:-1"] };
    result.local.warnings = ["shake_tube"];
    // What was read is still offered, to correct and log as doubtful.
    Object.assign(result, {
      verdict: "retake",
      can_log: false,
      doubtful: true,
      values: { free_chlorine: tubes.free_chlorine.value, ph: null },
      tubes: {
        free_chlorine: { doubtful: true, range: null },
        ph: { doubtful: true, range: null },
      },
    });
  } else if (kit === "range") {
    // A chlorine deeper than its last strip: that strip is not a cap, so
    // "1.5 or more" and no value; the pH is still a good one.
    Object.assign(tubes.free_chlorine, {
      value: null,
      uncertainty: null,
      range: [1.5, null],
      nearest: undefined,
      between: undefined,
      issues: ["range"],
      quality: "poor",
    });
    result.local.quality = "poor";
    result.local.issues = ["range_free_chlorine"];
    result.local.marks = { range_free_chlorine: ["free_chlorine:-1"] };
    result.local.warnings = ["maybe_high_chlorine"];
    Object.assign(result, {
      verdict: "retake",
      can_log: false,
      doubtful: true,
      values: { free_chlorine: null, ph: tubes.ph.value },
      tubes: {
        free_chlorine: { doubtful: true, range: [1.5, null], above: null },
        ph: { doubtful: false, range: null, above: null },
      },
    });
  } else if (kit === "above") {
    // OTO turned orange: above its scale. No chlorine is proposed, and the
    // pH read next to it is doubtful.
    Object.assign(tubes.free_chlorine, {
      value: null,
      uncertainty: null,
      above: 3.0,
      nearest: undefined,
      between: undefined,
      colour: "#c8640f",
      issues: ["off_scale"],
      quality: "poor",
    });
    tubes.ph.issues = ["high_chlorine"];
    tubes.ph.quality = "poor";
    result.local.quality = "poor";
    result.local.issues = ["off_scale_free_chlorine", "high_chlorine_ph"];
    result.local.marks = { off_scale_free_chlorine: ["free_chlorine:-1"], high_chlorine_ph: ["ph:-1"] };
    result.local.warnings = ["above_scale_free_chlorine", "high_chlorine", "dilute"];
    Object.assign(result, {
      verdict: "retake",
      can_log: false,
      doubtful: true,
      values: { free_chlorine: null, ph: tubes.ph.value },
      tubes: {
        free_chlorine: { doubtful: true, range: null, above: 3.0 },
        ph: { doubtful: true, range: null, above: null },
      },
    });
  } else if (kit === "ai" || kit === "disagree") {
    const apart = kit === "disagree" ? 0.6 : 0.1;
    result.ai = {
      ph: Number((tubes.ph.value + apart).toFixed(2)),
      free_chlorine: tubes.free_chlorine.value,
      confidence: 0.8,
      notes: spanish ? "Luz uniforme, sin reflejos." : "Even light, no reflections.",
      error: null,
    };
    if (kit === "disagree") {
      Object.assign(result, { verdict: "disagree", can_log: false, doubtful: true });
      // Only the value the two readings are apart on.
      result.tubes.ph.doubtful = true;
    } else result.verdict = "agree";
  }
  return result;
}

// The services the cards call, for the smoke test to read.
const serviceCalls = [];
window.poolwiseServiceCalls = serviceCalls;

export const hass = {
  states,
  language,
  locale: { language },
  config: { language: serverLanguage },
  themes: { darkMode: params.get("mode") !== "light" },
  // Home Assistant translates states into the language of the profile.
  formatEntityState: (stateObj) =>
    (STATE_TEXT[language.startsWith("es") ? "es" : "en"][stateObj.state]) || stateObj.state,
  async callWS(message) {
    switch (message.type) {
      case "poolwise/entries":
        return [{ entry_id: "demo", title: "PoolWise" }];
      case "poolwise/config":
        return config;
      case "history/history_during_period": {
        const start = Date.parse(message.start_time);
        const end = Date.parse(message.end_time);
        return Object.fromEntries(message.entity_ids.map((id) => [id, history(id, start, end)]));
      }
      case "poolwise/doses": {
        const start = Date.parse(message.start);
        const end = Date.parse(message.end);
        return doseLog(start, end);
      }
      case "recorder/statistics_during_period": {
        const start = Date.parse(message.start_time);
        const end = Date.parse(message.end_time);
        return Object.fromEntries(
          message.statistic_ids.map((id) => [id, statistics(id, start, end, message.period)]),
        );
      }
      case "poolwise/kit_photo/upload":
      case "poolwise/kit_photo/locate":
      case "poolwise/kit_photo/analyze":
      case "poolwise/kit_photo/discard":
        return kitCommand(message);
      default:
        throw new Error(`Unknown command ${message.type}`);
    }
  },
  async callService(domain, service, data) {
    serviceCalls.push({ domain, service, data });
    console.info("callService", domain, service, data);
    if (domain === "todo" && service === "update_item" && data.item === "kit") {
      // A task to measure marked as done with no test logged.
      throw {
        code: "service_validation_error",
        translation_domain: "poolwise",
        translation_key: "task_measure_not_logged",
        translation_placeholders: { hours: "12" },
      };
    }
    if (domain === "poolwise" && service === "log_water_test" && data.free_chlorine !== undefined && data.ph === undefined) {
      // Free chlorine alone, with no pH to judge the ORP with.
      return {
        response: {
          comparisons: { free_chlorine: "skipped_no_ph" },
          notes: [
            language === "es"
              ? "El cloro libre solo se compara con la sonda de ORP si también apuntas el pH: este análisis no cuenta para validarla."
              : "The free chlorine is only compared with the ORP probe if you also log the pH: this test does not count to validate it.",
          ],
        },
      };
    }
  },
};
