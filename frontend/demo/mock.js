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
    "model_confidence", "smart_hours",
  ],
  binary_sensor: [
    "pump_running", "urgency", "boost_active", "interlock_alarm", "ph_alarm",
    "orp_alarm", "acid_blocked", "chlorine_blocked", "acid_bottle_low",
    "chlorine_bottle_low",
  ],
  button: ["boost", "cancel_boost"],
  number: ["boost_duration"],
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
};

const config = {
  entry_id: "demo",
  title: "PoolWise",
  version: "0.6.2",
  entities,
  sources: SOURCES,
  settings: {
    ph: { setpoint: 7.3, band_low: 7.2, band_high: 7.5, alarm_low: 6.8, alarm_high: 7.8, valid_min: 6, valid_max: 9 },
    orp: { setpoint: 720, band_low: 680, band_high: 760, alarm_low: 600, alarm_high: 820, valid_min: 200, valid_max: 950 },
    day_start: "00:00:00",
    deadline: "17:00:00",
    min_flow_minutes: 15,
    temperature_min_run: 10,
  },
};

const explanation = spanish
  ? "Filtrando con excedente solar: llevo 3,2 de las 6,5 h de hoy y el plan termina antes de las 17:00. El pH está algo alto (7,42), así que estoy dosificando 60 mL de ácido."
  : "Filtering on solar surplus: 3.2 of today's 6.5 h are done and the plan ends before 17:00. pH is slightly high (7.42), so I am dosing 60 mL of acid.";

const STATES = {
  water_temperature: ["26.4", { measured_at: at(13.6), stale: false, unit_of_measurement: "°C" }],
  ph: ["7.42", { valid_now: true, setpoint: 7.3, band_low: 7.2, band_high: 7.5 }],
  orp: ["712", { valid_now: true, setpoint: 720, band_low: 680, band_high: 760, unit_of_measurement: "mV" }],
  guaranteed_hours: ["6.5", {}],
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
  acid_remaining: ["16400", {}],
  chlorine_remaining: ["5200", {}],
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
};

const states = {};
for (const [key, [state, attributes]] of Object.entries(STATES)) {
  states[entities[key]] = { entity_id: entities[key], state, attributes };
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
if (flow !== "on") {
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
// fail=1: a state the card cannot draw, to see its error message.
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
    waiting_flow: "Waiting for flow",
  },
  es: {
    running: "Filtrando", pending: "Pendiente", done: "Hecho", boost: "Boost",
    guaranteed_done: "Horas garantizadas hechas", dosing: "Dosificando", in_band: "En banda",
    high: "Alta", medium: "Media", low: "Baja", pump_off: "Esperando a la bomba",
    waiting_flow: "Esperando caudal",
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
  for (let time = start; time <= end; time += 5 * 60000) {
    items.push({ s: sample(key, time).toFixed(key === "ph" ? 2 : 1), lu: time / 1000 });
  }
  return items;
}

const PERIODS = { "5minute": 5 * 60000, hour: HOUR, day: DAY, week: 7 * DAY, month: 30 * DAY };

function statistics(entityId, start, end, period) {
  const key = keyOf(entityId);
  const step = PERIODS[period];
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
      case "recorder/statistics_during_period": {
        const start = Date.parse(message.start_time);
        const end = Date.parse(message.end_time);
        return Object.fromEntries(
          message.statistic_ids.map((id) => [id, statistics(id, start, end, message.period)]),
        );
      }
      default:
        throw new Error(`Unknown command ${message.type}`);
    }
  },
  async callService(domain, service, data) {
    console.info("callService", domain, service, data);
  },
};
