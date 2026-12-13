"""Every user-facing text of PoolWise, in English and Spanish.

Each text is a pair ``(English, Spanish)``. ``build_translations.py`` turns
this file into ``strings.json`` and ``translations/*.json``.
"""

from __future__ import annotations

from typing import Any

type Pair = tuple[str, str]

# --- Steps of the flows: (title, description) ------------------------------
STEPS: dict[str, tuple[Pair, Pair | None]] = {
    "user": (
        ("PoolWise: filtration pump", "PoolWise: bomba depuradora"),
        (
            "PoolWise works out how many hours the pool must be filtered and publishes them as sensors; it only switches the pump itself during a boost. Everything can be changed later in the options.",
            "PoolWise calcula cuántas horas hay que filtrar la piscina y las publica como sensores; solo conmuta la bomba durante un Boost. Todo se puede cambiar después en las opciones.",
        ),
    ),
    "controller": (
        ("Dosing controller", "Controlador de dosificación"),
        (
            "Entities and actions of the controller that measures pH and ORP and drives the peristaltic pumps (for example an ESPHome device). All of them are optional: leave empty what you do not have.",
            "Entidades y acciones del controlador que mide pH y ORP y maneja las peristálticas (por ejemplo un dispositivo ESPHome). Todas son opcionales: deja vacío lo que no tengas.",
        ),
    ),
    "environment": (
        ("Environment and notifications", "Entorno y notificaciones"),
        (
            "Optional inputs that improve the decisions and the learned model.",
            "Entradas opcionales que mejoran las decisiones y el modelo aprendido.",
        ),
    ),
    "bottles": (
        ("Product bottles", "Garrafas de producto"),
        (
            'Capacity of each bottle. In "already used" enter what has been dosed from the bottles fitted now, to carry on from your current count.',
            "Capacidad de cada garrafa. En «ya consumido» indica lo dosificado de las garrafas puestas ahora, para seguir con tu cuenta actual.",
        ),
    ),
    "init": (("PoolWise options", "Opciones de PoolWise"), None),
    "pump": (("Filtration pump", "Bomba depuradora"), None),
    "filtration": (
        ("Filtration hours", "Horas de filtrado"),
        (
            "How the hours of each day are worked out from the water temperature.",
            "Cómo se calculan las horas de cada día a partir de la temperatura del agua.",
        ),
    ),
}

# Sections of the options menu, in order.
MENU_STEPS: tuple[str, ...] = (
    "pump",
    "controller",
    "environment",
    "filtration",
    "bottles",
)

# Options steps that are not a plain list of fields.
EXTRA_OPTIONS_STEPS: dict[str, dict[str, Any]] = {}
OPTIONS_ABORT: dict[str, Pair] = {}
OPTIONS_PROGRESS: dict[str, Pair] = {}

# --- Fields: (label, help) --------------------------------------------------
FIELDS: dict[str, tuple[Pair, Pair]] = {
    "name": (
        ("Name", "Nombre"),
        ("Name of the pool device.", "Nombre del dispositivo de la piscina."),
    ),
    "pump_switch": (
        ("Pump switch", "Interruptor de la bomba"),
        (
            "Switch of the filtration pump. PoolWise only switches it during a boost.",
            "Interruptor de la bomba depuradora. PoolWise solo lo conmuta durante un Boost.",
        ),
    ),
    "pump_running_entity": (
        ("Pump running source", "Fuente de «bomba en marcha»"),
        (
            "What tells that water is really flowing: a flow switch, or a power sensor (the pump runs above the threshold below). Empty: the pump switch. A flow switch or a power sensor is safer, because a switch that is on does not prove the pump is moving water.",
            "Lo que indica que el agua circula de verdad: un detector de caudal o un sensor de potencia (la bomba está en marcha por encima del umbral de abajo). Vacío: el interruptor de la bomba. Un detector de caudal o un sensor de potencia es más seguro, porque un interruptor encendido no demuestra que la bomba mueva agua.",
        ),
    ),
    "pump_power_threshold": (
        ("Pump running power threshold", "Umbral de potencia de bomba en marcha"),
        (
            "Only used when the source above is a power sensor: the pump is running above this power.",
            "Solo se usa si la fuente de arriba es un sensor de potencia: la bomba está en marcha por encima de esta potencia.",
        ),
    ),
    "water_temperature_sensor": (
        ("Water temperature", "Temperatura del agua"),
        (
            "Probe of the water temperature. If it is in the pipe it only measures the pool while the pump runs: PoolWise keeps the last reading taken with flow.",
            "Sonda de la temperatura del agua. Si está en la tubería solo mide la piscina con la bomba en marcha: PoolWise guarda la última lectura tomada con caudal.",
        ),
    ),
    "manage_switch": (
        ('SolarSplit "Manage" switch', "Interruptor «Gestionar» de SolarSplit"),
        (
            "Optional. The Manage switch of the pump's load in SolarSplit. A boost turns it off, runs the pump and restores it at the end.",
            "Opcional. El interruptor Gestionar de la carga de la bomba en SolarSplit. Un Boost lo apaga, pone la bomba en marcha y lo restaura al acabar.",
        ),
    ),
    "plan_sensor": (
        ("SolarSplit plan sensor", "Sensor del plan de SolarSplit"),
        (
            "Optional. The estimated cost sensor of the pump's load in SolarSplit (its plan attribute holds the planned hours). The card draws the plan of the day from it.",
            "Opcional. El sensor de coste estimado de la carga de la bomba en SolarSplit (su atributo plan tiene las horas planificadas). La tarjeta dibuja con él el plan del día.",
        ),
    ),
    "ph_sensor": (
        ("pH", "pH"),
        ("pH probe of the controller.", "Sonda de pH del controlador."),
    ),
    "orp_sensor": (
        ("ORP", "ORP"),
        ("ORP probe of the controller, in mV.", "Sonda de ORP del controlador, en mV."),
    ),
    "acid_counter": (
        ("Acid dosed (cumulative)", "Ácido dosificado (acumulado)"),
        (
            "Total volume dosed by the acid pump, in mL. It may go back to zero when the controller restarts: only its increments are used.",
            "Volumen total dosificado por la peristáltica de ácido, en mL. Puede volver a cero si el controlador se reinicia: solo se usan sus incrementos.",
        ),
    ),
    "chlorine_counter": (
        ("Chlorine dosed (cumulative)", "Cloro dosificado (acumulado)"),
        (
            "Total volume dosed by the chlorine pump, in mL. It may go back to zero when the controller restarts: only its increments are used.",
            "Volumen total dosificado por la peristáltica de cloro, en mL. Puede volver a cero si el controlador se reinicia: solo se usan sus incrementos.",
        ),
    ),
    "acid_pump_state": (
        ("Acid pump running", "Peristáltica de ácido en marcha"),
        (
            "Binary sensor that is on while the acid pump doses. PoolWise uses it to confirm that a stop worked.",
            "Sensor binario encendido mientras la peristáltica de ácido dosifica. PoolWise lo usa para confirmar que una parada ha funcionado.",
        ),
    ),
    "chlorine_pump_state": (
        ("Chlorine pump running", "Peristáltica de cloro en marcha"),
        (
            "Binary sensor that is on while the chlorine pump doses. PoolWise uses it to confirm that a stop worked.",
            "Sensor binario encendido mientras la peristáltica de cloro dosifica. PoolWise lo usa para confirmar que una parada ha funcionado.",
        ),
    ),
    "acid_dose_action": (
        ("Acid dose action", "Acción de dosis de ácido"),
        (
            "Action that doses a volume over a time, for example esphome.pool_controller_ph_dose_volume_over_time. It is called with the volume in mL and the duration in minutes.",
            "Acción que dosifica un volumen durante un tiempo, por ejemplo esphome.pool_controller_ph_dose_volume_over_time. Se llama con el volumen en mL y la duración en minutos.",
        ),
    ),
    "acid_stop_action": (
        ("Acid stop action", "Acción de parada de ácido"),
        (
            "Action that stops the acid pump at once, for example esphome.pool_controller_ph_stop_dosing. The interlock calls it whenever the filtration pump is not running.",
            "Acción que para la peristáltica de ácido al momento, por ejemplo esphome.pool_controller_ph_stop_dosing. El enclavamiento la llama siempre que la depuradora no está en marcha.",
        ),
    ),
    "chlorine_dose_action": (
        ("Chlorine dose action", "Acción de dosis de cloro"),
        (
            "Action that doses a volume over a time, for example esphome.pool_controller_cl_dose_volume_over_time. It is called with the volume in mL and the duration in minutes.",
            "Acción que dosifica un volumen durante un tiempo, por ejemplo esphome.pool_controller_cl_dose_volume_over_time. Se llama con el volumen en mL y la duración en minutos.",
        ),
    ),
    "chlorine_stop_action": (
        ("Chlorine stop action", "Acción de parada de cloro"),
        (
            "Action that stops the chlorine pump at once, for example esphome.pool_controller_cl_stop_dosing. The interlock calls it whenever the filtration pump is not running.",
            "Acción que para la peristáltica de cloro al momento, por ejemplo esphome.pool_controller_cl_stop_dosing. El enclavamiento la llama siempre que la depuradora no está en marcha.",
        ),
    ),
    "ph_calibration_buttons": (
        ("pH calibration buttons", "Botones de calibración de pH"),
        (
            "Buttons of the controller that calibrate the pH probe (4.00, 7.00, 10.00, clear). Pressing one is logged as a calibration.",
            "Botones del controlador que calibran la sonda de pH (4,00, 7,00, 10,00, borrar). Al pulsar uno se apunta una calibración.",
        ),
    ),
    "orp_calibration_buttons": (
        ("ORP calibration buttons", "Botones de calibración de ORP"),
        (
            "Buttons of the controller that calibrate the ORP probe. Pressing one is logged as a calibration.",
            "Botones del controlador que calibran la sonda de ORP. Al pulsar uno se apunta una calibración.",
        ),
    ),
    "secondary_ph_sensor": (
        ("Secondary pH", "pH secundario"),
        (
            "A second pH reading (for example a floating BLE probe), used to notice when the main probe drifts. It may be unknown most of the time.",
            "Una segunda lectura de pH (por ejemplo una sonda BLE flotante), para notar cuándo se desvía la sonda principal. Puede estar desconocida casi siempre.",
        ),
    ),
    "secondary_orp_sensor": (
        ("Secondary ORP", "ORP secundario"),
        (
            "A second ORP reading, used to notice when the main probe drifts.",
            "Una segunda lectura de ORP, para notar cuándo se desvía la sonda principal.",
        ),
    ),
    "secondary_chlorine_sensor": (
        ("Secondary free chlorine", "Cloro libre secundario"),
        (
            "Free chlorine in ppm from a second probe, shown and kept for reference.",
            "Cloro libre en ppm de una segunda sonda; se muestra y se guarda como referencia.",
        ),
    ),
    "secondary_temperature_sensor": (
        ("Secondary water temperature", "Temperatura del agua secundaria"),
        (
            "Water temperature from a second probe that is in the pool itself.",
            "Temperatura del agua de una segunda sonda que está en la propia piscina.",
        ),
    ),
    "air_temperature_sensor": (
        ("Air temperature", "Temperatura del aire"),
        ("Outdoor air temperature.", "Temperatura del aire exterior."),
    ),
    "uv_sensor": (
        ("UV index or irradiance", "Índice UV o irradiancia"),
        (
            "UV index or solar irradiance. Sunlight destroys chlorine: the model learns how much.",
            "Índice UV o irradiancia solar. El sol destruye el cloro: el modelo aprende cuánto.",
        ),
    ),
    "rain_sensor": (
        ("Rain", "Lluvia"),
        (
            "Rain rate or a binary rain sensor of a weather station.",
            "Intensidad de lluvia o un sensor binario de lluvia de una estación meteorológica.",
        ),
    ),
    "bathers_entity": (
        ("People in the pool", "Personas en la piscina"),
        (
            "Binary sensor that is on while someone is detected in the pool (for example by a camera). Bathers use up chlorine.",
            "Sensor binario encendido mientras se detecta a alguien en la piscina (por ejemplo con una cámara). Los baños consumen cloro.",
        ),
    ),
    "occupancy_entity": (
        ("House occupied", "Casa habitada"),
        (
            "On while the house is occupied. While it is off PoolWise filters the away hours; the chemistry goes on.",
            "Encendida mientras la casa está habitada. Mientras está apagada PoolWise filtra las horas de ausencia; la química sigue.",
        ),
    ),
    "weather_entity": (
        ("Weather forecast", "Previsión del tiempo"),
        (
            "Weather entity with a daily forecast, to estimate tomorrow's water temperature.",
            "Entidad weather con previsión diaria, para estimar la temperatura del agua de mañana.",
        ),
    ),
    "notify_service": (
        ("Notify action", "Acción de notificación"),
        (
            "Action that sends the warnings, for example notify.mobile_app_phone. Empty: a persistent notification in Home Assistant.",
            "Acción que envía los avisos, por ejemplo notify.mobile_app_telefono. Vacío: una notificación persistente en Home Assistant.",
        ),
    ),
    "temperature_min_run": (
        (
            "Pump run before trusting the temperature",
            "Marcha de la bomba antes de fiarse de la temperatura",
        ),
        (
            "Minutes the pump must have been running before the probe is taken as the pool temperature.",
            "Minutos que la bomba debe llevar en marcha antes de tomar la sonda como temperatura de la piscina.",
        ),
    ),
    "temperature_max_age": (
        ("Temperature valid for", "Validez de la temperatura"),
        (
            "Hours the last valid temperature is used. After that the fallback hours apply.",
            "Horas durante las que se usa la última temperatura válida. Después se aplican las horas de reserva.",
        ),
    ),
    "divisor": (
        ("Temperature divisor", "Divisor de la temperatura"),
        (
            "Guaranteed hours = water temperature / divisor. 2 is the usual rule: 28 °C gives 14 h, limited by the maximum.",
            "Horas garantizadas = temperatura del agua / divisor. 2 es la regla habitual: 28 °C dan 14 h, limitadas por el máximo.",
        ),
    ),
    "min_hours": (
        ("Minimum hours", "Horas mínimas"),
        (
            "The guaranteed hours are never below this.",
            "Las horas garantizadas nunca bajan de aquí.",
        ),
    ),
    "max_hours": (
        ("Maximum hours", "Horas máximas"),
        (
            "The guaranteed hours are never above this.",
            "Las horas garantizadas nunca pasan de aquí.",
        ),
    ),
    "winter_temperature": (
        ("Winter temperature", "Temperatura de invierno"),
        (
            "Below this water temperature the winter hours apply.",
            "Por debajo de esta temperatura del agua se aplican las horas de invierno.",
        ),
    ),
    "winter_hours": (
        ("Winter hours", "Horas de invierno"),
        ("Guaranteed hours with cold water.", "Horas garantizadas con el agua fría."),
    ),
    "solar_extra_hours": (
        ("Extra hours with solar surplus", "Horas extra con excedente solar"),
        (
            "Maximum hours = guaranteed hours + this. SolarSplit only uses them with surplus.",
            "Horas máximas = horas garantizadas + esto. SolarSplit solo las usa con excedente.",
        ),
    ),
    "fallback_hours": (
        ("Fallback hours", "Horas de reserva"),
        (
            "Guaranteed hours when there is no valid water temperature.",
            "Horas garantizadas cuando no hay una temperatura válida del agua.",
        ),
    ),
    "away_hours": (
        ("Away hours", "Horas de ausencia"),
        (
            "Guaranteed hours while the house is not occupied.",
            "Horas garantizadas mientras la casa no está habitada.",
        ),
    ),
    "recalc_delta": (
        ("Temperature change that recalculates", "Cambio de temperatura que recalcula"),
        (
            "The hours are frozen when the day starts and only recalculated if the water temperature moves this much.",
            "Las horas se congelan al empezar el día y solo se recalculan si la temperatura del agua cambia esto.",
        ),
    ),
    "day_start": (
        ("Day start", "Inicio del día"),
        (
            "Local time at which the filtration day starts. Use the same as the day start of the SolarSplit load.",
            "Hora local a la que empieza el día de filtrado. Usa la misma que el inicio del día de la carga de SolarSplit.",
        ),
    ),
    "deadline": (
        ("Deadline", "Hora límite"),
        (
            "Local time by which the guaranteed hours should be done. It is published as a timestamp sensor for SolarSplit.",
            "Hora local a la que deben estar hechas las horas garantizadas. Se publica como sensor de fecha y hora para SolarSplit.",
        ),
    ),
    "acid_capacity": (
        ("Acid bottle capacity", "Capacidad de la garrafa de ácido"),
        ("Volume of a full bottle.", "Volumen de una garrafa llena."),
    ),
    "chlorine_capacity": (
        ("Chlorine bottle capacity", "Capacidad de la garrafa de cloro"),
        ("Volume of a full bottle.", "Volumen de una garrafa llena."),
    ),
    "acid_concentration": (
        ("Acid concentration", "Concentración del ácido"),
        ("Optional, for your records.", "Opcional, para tu referencia."),
    ),
    "chlorine_concentration": (
        ("Chlorine concentration", "Concentración del cloro"),
        ("Optional, for your records.", "Opcional, para tu referencia."),
    ),
    "acid_initial_consumed": (
        ("Acid already used", "Ácido ya consumido"),
        (
            "What has already been dosed from the bottle fitted now.",
            "Lo que ya se ha dosificado de la garrafa puesta ahora.",
        ),
    ),
    "chlorine_initial_consumed": (
        ("Chlorine already used", "Cloro ya consumido"),
        (
            "What has already been dosed from the bottle fitted now.",
            "Lo que ya se ha dosificado de la garrafa puesta ahora.",
        ),
    ),
    "bottle_low_percent": (
        ("Bottle low below", "Garrafa baja por debajo de"),
        (
            "A bottle is low when this share or less is left.",
            "Una garrafa está baja cuando queda este porcentaje o menos.",
        ),
    ),
    "bottle_low_days": (
        ("Bottle low with days left", "Garrafa baja con días restantes"),
        (
            "A bottle is also low when it will last this many days or fewer at the average rate.",
            "Una garrafa también está baja cuando, al ritmo medio, durará estos días o menos.",
        ),
    ),
}

ERRORS: dict[str, Pair] = {
    "invalid_action": (
        "Write the action as domain.name, for example esphome.pool_controller_ph_stop_dosing.",
        "Escribe la acción como dominio.nombre, por ejemplo esphome.pool_controller_ph_stop_dosing.",
    ),
    "min_above_max": (
        "The maximum must not be below the minimum.",
        "El máximo no puede ser menor que el mínimo.",
    ),
}

DEVICES: dict[str, Pair] = {
    "acid_tank": ("Acid tank", "Garrafa de ácido"),
    "chlorine_tank": ("Chlorine tank", "Garrafa de cloro"),
}

FILTRATION_REASON_STATES: dict[str, Pair] = {
    "temperature": ("Water temperature", "Temperatura del agua"),
    "winter": ("Winter hours", "Horas de invierno"),
    "minimum": ("Minimum hours", "Horas mínimas"),
    "maximum": ("Maximum hours", "Horas máximas"),
    "fallback": ("Fallback (no valid temperature)", "Reserva (sin temperatura válida)"),
    "away": ("House not occupied", "Casa no habitada"),
    "smart": ("Learned model", "Modelo aprendido"),
    "chemistry": ("Chemistry needs circulation", "La química pide circulación"),
}


def _bottle_sensors(product: str, en: str, es: str) -> dict[str, Any]:
    return {
        f"{product}_remaining": {"name": ("Remaining", "Restante")},
        f"{product}_remaining_percent": {"name": ("Remaining level", "Nivel restante")},
        f"{product}_consumed": {"name": (f"{en} dosed", f"{es} dosificado")},
        f"{product}_daily_consumption": {
            "name": ("Daily consumption", "Consumo diario")
        },
        f"{product}_days_remaining": {"name": ("Days remaining", "Días restantes")},
    }


ENTITIES: dict[str, dict[str, dict[str, Any]]] = {
    "sensor": {
        "water_temperature": {
            "name": ("Water temperature", "Temperatura del agua"),
            "attributes": {
                "measured_at": ("Measured at", "Medida a las"),
                "stale": ("Stale", "Caducada"),
            },
        },
        "guaranteed_hours": {
            "name": ("Guaranteed hours today", "Horas garantizadas hoy"),
            "attributes": {
                "reason": {
                    "name": ("Reason", "Motivo"),
                    "state": FILTRATION_REASON_STATES,
                },
                "temperature": ("Temperature used", "Temperatura usada"),
                "day": ("Day", "Día"),
                "away": ("Away", "Ausencia"),
                "chemistry_extra_hours": (
                    "Extra hours for chemistry",
                    "Horas extra por la química",
                ),
            },
        },
        "maximum_hours": {"name": ("Maximum hours today", "Horas máximas hoy")},
        "filtration_deadline": {
            "name": ("Filtration deadline", "Hora límite de filtrado")
        },
        "filtered_hours_today": {
            "name": ("Filtered hours today", "Horas filtradas hoy"),
            "attributes": {
                "day": ("Day", "Día"),
                "history": ("History", "Historial"),
            },
        },
        "filtration_status": {
            "name": ("Filtration status", "Estado del filtrado"),
            "state": {
                "boost": ("Boost", "Boost"),
                "running": ("Filtering", "Filtrando"),
                "pending": ("Hours pending", "Horas pendientes"),
                "guaranteed_done": (
                    "Guaranteed hours done",
                    "Horas garantizadas hechas",
                ),
                "done": ("Done for today", "Hecho por hoy"),
            },
            "attributes": {
                "reason": {
                    "name": ("Reason", "Motivo"),
                    "state": FILTRATION_REASON_STATES,
                },
            },
        },
        "filtration_reason": {
            "name": ("Filtration hours reason", "Motivo de las horas de filtrado"),
            "state": FILTRATION_REASON_STATES,
        },
        "explanation": {
            "name": ("What I am doing", "Qué estoy haciendo"),
            "attributes": {"text": ("Full text", "Texto completo")},
        },
        "boost_end": {"name": ("Boost end", "Fin del Boost")},
        **_bottle_sensors("acid", "Acid", "Ácido"),
        **_bottle_sensors("chlorine", "Chlorine", "Cloro"),
    },
    "binary_sensor": {
        "pump_running": {
            "name": ("Pump running", "Bomba en marcha"),
            "attributes": {"since": ("Since", "Desde")},
        },
        "urgency": {
            "name": ("Filtration urgency", "Urgencia de filtrado"),
            "attributes": {"reasons": ("Reasons", "Motivos")},
        },
        "boost_active": {"name": ("Boost active", "Boost activo")},
        "acid_bottle_low": {"name": ("Bottle low", "Garrafa baja")},
        "chlorine_bottle_low": {"name": ("Bottle low", "Garrafa baja")},
    },
    "button": {
        "boost": {"name": ("Boost", "Boost")},
        "cancel_boost": {"name": ("Cancel boost", "Cancelar Boost")},
        "acid_new_bottle": {"name": ("New bottle", "Garrafa nueva")},
        "chlorine_new_bottle": {"name": ("New bottle", "Garrafa nueva")},
    },
    "number": {
        "boost_duration": {"name": ("Boost duration", "Duración del Boost")},
    },
}

SELECTORS: dict[str, dict[str, Pair]] = {
    "product": {
        "acid": ("Acid (pH)", "Ácido (pH)"),
        "chlorine": ("Chlorine (ORP)", "Cloro (ORP)"),
    },
}

ENTRY_FIELD: tuple[Pair, Pair] = (
    ("PoolWise entry", "Entrada de PoolWise"),
    (
        "Only needed when there is more than one pool.",
        "Solo hace falta cuando hay más de una piscina.",
    ),
)
PRODUCT_FIELD: tuple[Pair, Pair] = (
    ("Product", "Producto"),
    ("Acid (pH) or chlorine (ORP).", "Ácido (pH) o cloro (ORP)."),
)

SERVICES: dict[str, dict[str, Any]] = {
    "boost": {
        "name": ("Boost", "Boost"),
        "description": (
            "Runs the filtration pump now for a while, whatever the plan. If the SolarSplit Manage switch is configured it is turned off for the boost and restored at the end.",
            "Pone la depuradora en marcha ahora durante un tiempo, al margen del plan. Si está configurado el interruptor Gestionar de SolarSplit, se apaga durante el Boost y se restaura al acabar.",
        ),
        "fields": {
            "config_entry_id": ENTRY_FIELD,
            "duration": (
                ("Duration", "Duración"),
                (
                    "Hours. Empty: the boost duration set in PoolWise.",
                    "Horas. Vacío: la duración del Boost configurada en PoolWise.",
                ),
            ),
        },
    },
    "cancel_boost": {
        "name": ("Cancel boost", "Cancelar Boost"),
        "description": (
            "Ends the boost in progress: the pump is switched off and the SolarSplit Manage switch is restored.",
            "Termina el Boost en curso: se apaga la bomba y se restaura el interruptor Gestionar de SolarSplit.",
        ),
        "fields": {"config_entry_id": ENTRY_FIELD},
    },
    "new_bottle": {
        "name": ("New bottle", "Garrafa nueva"),
        "description": (
            "Tells PoolWise that a new bottle of a product has been fitted.",
            "Indica a PoolWise que se ha puesto una garrafa nueva de un producto.",
        ),
        "fields": {
            "config_entry_id": ENTRY_FIELD,
            "product": PRODUCT_FIELD,
            "consumed": (
                ("Already used", "Ya consumido"),
                (
                    "Volume already used of the bottle, in mL (0 for a full one).",
                    "Volumen ya consumido de la garrafa, en mL (0 si está llena).",
                ),
            ),
        },
    },
}

EXCEPTIONS: dict[str, Pair] = {
    "entry_not_found": (
        "There is no loaded PoolWise entry with the ID {entry_id}.",
        "No hay ninguna entrada de PoolWise cargada con el ID {entry_id}.",
    ),
    "entry_not_loaded": (
        "PoolWise is not set up.",
        "PoolWise no está configurado.",
    ),
    "entry_required": (
        "There is more than one pool: say which PoolWise entry the action is for.",
        "Hay más de una piscina: indica para qué entrada de PoolWise es la acción.",
    ),
}
