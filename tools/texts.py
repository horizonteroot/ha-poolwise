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
    "chemistry": (
        ("Chemistry: common rules", "Química: reglas comunes"),
        (
            "Rules shared by both products. The interlock with the filtration pump is not an option: it is always on.",
            "Reglas comunes a los dos productos. El enclavamiento con la depuradora no es una opción: está siempre activo.",
        ),
    ),
    "ph": (
        ("pH and acid", "pH y ácido"),
        (
            "Setpoint and ranges of the pH, and limits of the acid doses.",
            "Consigna y rangos del pH, y límites de las dosis de ácido.",
        ),
    ),
    "orp": (
        ("ORP and chlorine", "ORP y cloro"),
        (
            "Setpoint and ranges of the ORP, and limits of the chlorine doses.",
            "Consigna y rangos del ORP, y límites de las dosis de cloro.",
        ),
    ),
    "probes": (
        ("Probes", "Sondas"),
        (
            "Type and dates of each probe, and when a reading stops being trusted. Life and recalibration are filled in from the type when left empty (Atlas Scientific: pH consumer 15 and 12 months, lab 30 and 12, industrial 48 and 12; ORP consumer 15 and 3, lab 24 and 12, industrial 48 and 12).",
            "Tipo y fechas de cada sonda, y cuándo deja de ser fiable una lectura. La vida y la recalibración se rellenan según el tipo si se dejan vacías (Atlas Scientific: pH consumer 15 y 12 meses, lab 30 y 12, industrial 48 y 12; ORP consumer 15 y 3, lab 24 y 12, industrial 48 y 12).",
        ),
    ),
    "verify_probe": (
        (
            "Check a probe in a standard solution",
            "Verificar una sonda con solución patrón",
        ),
        None,
    ),
}

# Sections of the options menu, in order.
MENU_STEPS: tuple[str, ...] = (
    "pump",
    "controller",
    "environment",
    "filtration",
    "chemistry",
    "ph",
    "orp",
    "probes",
    "bottles",
    "verify_probe",
)

# Options steps that are not a plain list of fields.
EXTRA_OPTIONS_STEPS: dict[str, dict[str, Any]] = {
    "verify_probe": {
        "title": (
            "Check a probe in a standard solution",
            "Verificar una sonda con solución patrón",
        ),
        "description": (
            "Take the probe out of the pipe, rinse it and dip it in the standard solution. Dosing of its product is paused while it is checked and for ten minutes afterwards. Then press Submit: PoolWise waits until the reading is stable (up to five minutes).",
            "Saca la sonda de la tubería, enjuágala y sumérgela en la solución patrón. La dosificación de su producto se pausa durante la verificación y diez minutos después. Luego pulsa Enviar: PoolWise espera a que la lectura sea estable (hasta cinco minutos).",
        ),
        "data": {
            "probe": (
                ("Probe", "Sonda"),
                (
                    "The probe that is in the solution.",
                    "La sonda que está en la solución.",
                ),
            ),
            "standard": (
                ("Value of the solution", "Valor de la solución"),
                (
                    "Empty: 7.00 for pH, 225 mV for ORP.",
                    "Vacío: 7,00 para pH, 225 mV para ORP.",
                ),
            ),
        },
    },
    "verify_result": {
        "title": ("Result of the check", "Resultado de la verificación"),
        "description": (
            "Solution: {standard}. Stable reading: {reading}. Error: {error}. Result: {status}.\n\nok: the probe reads well. warn: more than half the tolerance, calibrate it soon. fail: decalibrated, calibrate it now.\n\nRinse the probe and put it back in the pipe.",
            "Solución: {standard}. Lectura estable: {reading}. Error: {error}. Resultado: {status}.\n\nok: la sonda mide bien. warn: más de la mitad de la tolerancia, calíbrala pronto. fail: descalibrada, calíbrala ahora.\n\nEnjuaga la sonda y vuelve a ponerla en la tubería.",
        ),
    },
    "verify_unstable": {
        "title": ("The reading did not settle", "La lectura no se estabilizó"),
        "description": (
            "The reading was not stable within five minutes. A probe that cannot settle in a standard solution is worn or dirty: clean it and try again, or replace it. Rinse the probe and put it back in the pipe.",
            "La lectura no fue estable en cinco minutos. Una sonda que no se estabiliza en una solución patrón está gastada o sucia: límpiala y repite, o cámbiala. Enjuaga la sonda y vuelve a ponerla en la tubería.",
        ),
    },
}
OPTIONS_ABORT: dict[str, Pair] = {}
OPTIONS_PROGRESS: dict[str, Pair] = {
    "verify_wait": (
        "Waiting for a stable reading in the {standard} solution…",
        "Esperando una lectura estable en la solución de {standard}…",
    ),
}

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
    "import_history": (
        ("Import the history", "Importar el historial"),
        (
            "Start the pool model from the long-term statistics the recorder already has of these sensors (up to one year). It is done once, in the background.",
            "Arrancar el modelo de la piscina con las estadísticas a largo plazo que el recorder ya tiene de estos sensores (hasta un año). Se hace una vez, en segundo plano.",
        ),
    ),
    "notify_service": (
        ("Notify action", "Acción de notificación"),
        (
            "Action that sends the warnings, for example notify.mobile_app_phone. Empty: a persistent notification in Home Assistant.",
            "Acción que envía los avisos, por ejemplo notify.mobile_app_telefono. Vacío: una notificación persistente en Home Assistant.",
        ),
    ),
    "notice_reminder_hours": (
        (
            "Reminder of a notice that has not changed",
            "Recordatorio de un aviso sin cambios",
        ),
        (
            "A notice is sent again only when what it says really changed (another reason, or an amount more than 20 % away) or after this many hours, if it still stands. 0: what was said is never repeated. Default 12 h.",
            "Un aviso solo se vuelve a enviar si cambia de verdad lo que dice (otro motivo, o una cantidad más de un 20 % distinta) o pasadas estas horas, si sigue vigente. 0: lo ya dicho no se repite nunca. Por defecto 12 h.",
        ),
    ),
    "notice_stable_minutes": (
        (
            "Time a suggestion must stand before it is sent",
            "Tiempo mínimo estable antes de avisar",
        ),
        (
            "A new suggestion to add something by hand, and the notice that withdraws one, are sent only after standing for this many minutes. If it is gone before, nothing is sent. Critical notices never wait. Default 10 min.",
            "Una sugerencia nueva de añadir algo a mano, y el aviso que la anula, solo se envían después de mantenerse estos minutos. Si desaparece antes, no se envía nada. Los avisos críticos no esperan nunca. Por defecto 10 min.",
        ),
    ),
    "notice_max_per_hour": (
        (
            "Most notices an hour that are not critical",
            "Máximo de avisos no críticos por hora",
        ),
        (
            "Above this many in an hour the rest are kept and sent together in one summary when the hour ends. Critical notices (safety stop, interlock, pH or ORP out of range, empty bottle, a dosing pump that failed) are never limited. 0: no limit. Default 4.",
            "Por encima de estos en una hora, los demás se guardan y se envían juntos en un resumen al acabar la hora. Los avisos críticos (parada de seguridad, enclavamiento, pH u ORP fuera de rango, botella vacía, fallo de la bomba dosificadora) no se limitan nunca. 0: sin límite. Por defecto 4.",
        ),
    ),
    "notice_grace_minutes": (
        ("Quiet time after a start", "Periodo de gracia tras arrancar"),
        (
            "For this many minutes after Home Assistant starts, or the integration is loaded again, notices that are not critical are held back; those that still stand are sent afterwards. Default 15 min.",
            "Durante estos minutos tras arrancar Home Assistant, o recargar la integración, los avisos no críticos se retienen; los que sigan vigentes se envían después. Por defecto 15 min.",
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
    "chemistry_urgency_max_hours": (
        (
            "Maximum extra hours for a chemical correction",
            "Horas extra máximas por urgencia química",
        ),
        (
            "The most hours a day PoolWise adds when a correction in automatic mode does not fit in the hours of the day, or needs the water to keep flowing. 0: never add any.",
            "Lo máximo que PoolWise añade al día cuando una corrección en modo automático no cabe en las horas del día, o necesita que el agua siga circulando. 0: no añadir nunca.",
        ),
    ),
    "chemistry_urgency_grid": (
        (
            "Chemical correction hours from the grid",
            "Horas de urgencia química con red",
        ),
        (
            "On: the extra hours are added to the guaranteed hours, so SolarSplit runs them from the grid if there is no surplus. Off: they are only added to the maximum hours, used with solar surplus.",
            "Activado: las horas extra se suman a las garantizadas, así que SolarSplit las hace con red si no hay excedente. Desactivado: solo se suman a las horas máximas, que se usan con excedente solar.",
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
    "smart_min_share": (
        ("Smart mode lower limit", "Límite inferior del modo inteligente"),
        (
            "The smart mode never proposes fewer hours than this share of the basic rule (temperature / divisor), whatever it learns.",
            "El modo inteligente nunca propone menos horas que esta parte de la regla básica (temperatura / divisor), aprenda lo que aprenda.",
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
    "min_flow_minutes": (
        ("Flow before trusting the probes", "Caudal antes de fiarse de las sondas"),
        (
            "Minutes the pump must have been running before the pH and ORP readings are used.",
            "Minutos que la bomba debe llevar en marcha antes de usar las lecturas de pH y ORP.",
        ),
    ),
    "reading_max_age": (
        ("Reading valid for", "Validez de una lectura"),
        (
            "A reading not reported for this many minutes is not used.",
            "Una lectura que lleva estos minutos sin actualizarse no se usa.",
        ),
    ),
    "kit_priority_hours": (
        ("Priority of a water test", "Prioridad del análisis del kit"),
        (
            "For this many hours a water test is the value suggestions are worked out from, ahead of the probe, as long as nothing that changes it was added to the pool since. After that, or once something was added, the corrected and settled reading of the probe is used, and an older test only stands in for a probe with no valid reading or of low confidence. Doses PoolWise gives by itself always come from the probe. 0: the probe always comes first. Default 3 h.",
            "Durante estas horas un análisis del kit es el valor con el que se calculan las sugerencias, por delante de la sonda, siempre que después no se haya añadido a la piscina nada que lo cambie. Pasado ese tiempo, o en cuanto se añade algo, se usa la lectura corregida y asentada de la sonda, y un análisis más antiguo solo sustituye a una sonda sin lectura válida o de confianza baja. Las dosis que PoolWise da por sí solo salen siempre de la sonda. 0: la sonda va siempre primero. Por defecto 3 h.",
        ),
    ),
    "product_gap": (
        ("Pause between products", "Pausa entre productos"),
        (
            "Minutes between the end of a dose of one product and a dose of the other. The two are never dosed at once.",
            "Minutos entre el final de una dosis de un producto y una dosis del otro. Nunca se dosifican los dos a la vez.",
        ),
    ),
    "chlorine_max_ph": (
        ("Highest pH to dose chlorine", "pH máximo para dosificar cloro"),
        (
            "Chlorine is only dosed with the pH below this: the ORP depends on the pH, and at a high pH chlorine hardly acts.",
            "El cloro solo se dosifica con el pH por debajo de esto: el ORP depende del pH y con el pH alto el cloro apenas actúa.",
        ),
    ),
    "alarm_delay": (
        ("Alarm delay", "Retardo de las alarmas"),
        (
            "Minutes the pH or the ORP must stay out of its alarm range before a warning is sent.",
            "Minutos que el pH o el ORP deben seguir fuera de su rango de alarma antes de avisar.",
        ),
    ),
    "dose_volume_field": (
        ("Volume field of the dose action", "Campo de volumen de la acción de dosis"),
        (
            "Name of the field of the dose action that takes the volume in mL.",
            "Nombre del campo de la acción de dosis que recibe el volumen en mL.",
        ),
    ),
    "dose_duration_field": (
        (
            "Duration field of the dose action",
            "Campo de duración de la acción de dosis",
        ),
        (
            "Name of the field that takes the duration in minutes. Empty if the action has none (not recommended: the duration bounds the dose).",
            "Nombre del campo que recibe la duración en minutos. Vacío si la acción no lo tiene (no recomendado: la duración acota la dosis).",
        ),
    ),
    "ph_setpoint": (
        ("pH setpoint", "Consigna de pH"),
        ("The value PoolWise aims for.", "El valor al que apunta PoolWise."),
    ),
    "ph_hysteresis": (
        ("Hysteresis", "Histéresis"),
        (
            "A dose is only given when the pH is this far from the setpoint.",
            "Solo se dosifica cuando el pH se aleja esto de la consigna.",
        ),
    ),
    "ph_band_low": (
        ("Ideal band, low", "Banda ideal, mínimo"),
        ("Lower end of the ideal band.", "Extremo inferior de la banda ideal."),
    ),
    "ph_band_high": (
        ("Ideal band, high", "Banda ideal, máximo"),
        ("Upper end of the ideal band.", "Extremo superior de la banda ideal."),
    ),
    "ph_alarm_low": (
        ("Alarm below", "Alarma por debajo de"),
        (
            "A warning is sent when the pH stays below this.",
            "Se avisa cuando el pH se mantiene por debajo de esto.",
        ),
    ),
    "ph_alarm_high": (
        ("Alarm above", "Alarma por encima de"),
        (
            "A warning is sent when the pH stays above this.",
            "Se avisa cuando el pH se mantiene por encima de esto.",
        ),
    ),
    "ph_valid_min": (
        ("Credible range, low", "Rango creíble, mínimo"),
        (
            "A reading below this is a probe fault, not the water: nothing is dosed on it.",
            "Una lectura por debajo de esto es un fallo de sonda, no el agua: no se dosifica con ella.",
        ),
    ),
    "ph_valid_max": (
        ("Credible range, high", "Rango creíble, máximo"),
        (
            "A reading above this is a probe fault, not the water: nothing is dosed on it.",
            "Una lectura por encima de esto es un fallo de sonda, no el agua: no se dosifica con ella.",
        ),
    ),
    "orp_setpoint": (
        ("ORP setpoint", "Consigna de ORP"),
        ("The value PoolWise aims for.", "El valor al que apunta PoolWise."),
    ),
    "orp_hysteresis": (
        ("Hysteresis", "Histéresis"),
        (
            "A dose is only given when the ORP is this far from the setpoint.",
            "Solo se dosifica cuando el ORP se aleja esto de la consigna.",
        ),
    ),
    "orp_band_low": (
        ("Ideal band, low", "Banda ideal, mínimo"),
        ("Lower end of the ideal band.", "Extremo inferior de la banda ideal."),
    ),
    "orp_band_high": (
        ("Ideal band, high", "Banda ideal, máximo"),
        ("Upper end of the ideal band.", "Extremo superior de la banda ideal."),
    ),
    "orp_alarm_low": (
        ("Alarm below", "Alarma por debajo de"),
        (
            "A warning is sent when the ORP stays below this.",
            "Se avisa cuando el ORP se mantiene por debajo de esto.",
        ),
    ),
    "orp_alarm_high": (
        ("Alarm above", "Alarma por encima de"),
        (
            "A warning is sent when the ORP stays above this.",
            "Se avisa cuando el ORP se mantiene por encima de esto.",
        ),
    ),
    "orp_valid_min": (
        ("Credible range, low", "Rango creíble, mínimo"),
        (
            "A reading below this is a probe fault, not the water: nothing is dosed on it.",
            "Una lectura por debajo de esto es un fallo de sonda, no el agua: no se dosifica con ella.",
        ),
    ),
    "orp_valid_max": (
        ("Credible range, high", "Rango creíble, máximo"),
        (
            "A reading above this is a probe fault, not the water: nothing is dosed on it.",
            "Una lectura por encima de esto es un fallo de sonda, no el agua: no se dosifica con ella.",
        ),
    ),
    "acid_fixed_dose": (
        ("Dose without a learned response", "Dosis sin respuesta aprendida"),
        (
            "Volume of each acid dose until PoolWise has measured how the pool responds.",
            "Volumen de cada dosis de ácido hasta que PoolWise haya medido cómo responde la piscina.",
        ),
    ),
    "acid_min_dose": (
        ("Minimum dose", "Dosis mínima"),
        ("Smallest acid dose.", "Dosis de ácido más pequeña."),
    ),
    "acid_max_dose": (
        ("Maximum dose", "Dosis máxima"),
        (
            "Largest acid dose, also for a manual dose. A hard limit: nothing learned goes past it.",
            "Dosis de ácido más grande, también para una dosis manual. Límite duro: nada de lo aprendido lo supera.",
        ),
    ),
    "acid_daily_limit": (
        ("Daily limit", "Tope diario"),
        (
            "Most acid dosed in a day, whoever dosed it. A hard limit: nothing learned goes past it.",
            "Máximo de ácido dosificado en un día, lo haya dosificado quien sea. Límite duro: nada de lo aprendido lo supera.",
        ),
    ),
    "acid_mixing_minutes": (
        ("Mixing time", "Tiempo de mezcla"),
        (
            "Minutes to wait after a dose before measuring its effect and dosing again. The smart mode learns it.",
            "Minutos de espera tras una dosis antes de medir su efecto y volver a dosificar. El modo inteligente lo aprende.",
        ),
    ),
    "acid_min_effect": (
        (
            "Smallest change that counts as effect",
            "Cambio mínimo que cuenta como efecto",
        ),
        (
            "A dose that moves the pH less than this had no effect. Two in a row block the product.",
            "Una dosis que mueve el pH menos que esto no ha hecho efecto. Dos seguidas bloquean el producto.",
        ),
    ),
    "acid_flow_rate": (
        ("Peristaltic pump flow rate", "Caudal de la peristáltica"),
        (
            "Used to give each dose a bounded duration, so the pump stops by itself even if Home Assistant goes down.",
            "Se usa para dar a cada dosis una duración acotada, de modo que la peristáltica pare sola aunque Home Assistant caiga.",
        ),
    ),
    "chlorine_fixed_dose": (
        ("Dose without a learned response", "Dosis sin respuesta aprendida"),
        (
            "Volume of each chlorine dose until PoolWise has measured how the pool responds.",
            "Volumen de cada dosis de cloro hasta que PoolWise haya medido cómo responde la piscina.",
        ),
    ),
    "chlorine_min_dose": (
        ("Minimum dose", "Dosis mínima"),
        ("Smallest chlorine dose.", "Dosis de cloro más pequeña."),
    ),
    "chlorine_max_dose": (
        ("Maximum dose", "Dosis máxima"),
        (
            "Largest chlorine dose, also for a manual dose. A hard limit: nothing learned goes past it.",
            "Dosis de cloro más grande, también para una dosis manual. Límite duro: nada de lo aprendido lo supera.",
        ),
    ),
    "chlorine_daily_limit": (
        ("Daily limit", "Tope diario"),
        (
            "Most chlorine dosed in a day, whoever dosed it. A hard limit: nothing learned goes past it.",
            "Máximo de cloro dosificado en un día, lo haya dosificado quien sea. Límite duro: nada de lo aprendido lo supera.",
        ),
    ),
    "chlorine_mixing_minutes": (
        ("Mixing time", "Tiempo de mezcla"),
        (
            "Minutes to wait after a dose before measuring its effect and dosing again. The smart mode learns it.",
            "Minutos de espera tras una dosis antes de medir su efecto y volver a dosificar. El modo inteligente lo aprende.",
        ),
    ),
    "chlorine_min_effect": (
        (
            "Smallest change that counts as effect",
            "Cambio mínimo que cuenta como efecto",
        ),
        (
            "A dose that moves the ORP less than this had no effect. Two in a row block the product.",
            "Una dosis que mueve el ORP menos que esto no ha hecho efecto. Dos seguidas bloquean el producto.",
        ),
    ),
    "chlorine_flow_rate": (
        ("Peristaltic pump flow rate", "Caudal de la peristáltica"),
        (
            "Used to give each dose a bounded duration, so the pump stops by itself even if Home Assistant goes down.",
            "Se usa para dar a cada dosis una duración acotada, de modo que la peristáltica pare sola aunque Home Assistant caiga.",
        ),
    ),
    "ph_probe_type": (
        ("pH probe type", "Tipo de sonda de pH"),
        (
            "Sets the typical life and recalibration interval.",
            "Fija la vida y el intervalo de recalibración típicos.",
        ),
    ),
    "ph_probe_installed": (
        ("pH probe installed on", "Sonda de pH instalada el"),
        (
            "Date the probe was fitted. The New probe button sets it to today.",
            "Fecha en la que se puso la sonda. El botón Sonda nueva la pone a hoy.",
        ),
    ),
    "ph_probe_life": (
        ("pH probe life", "Vida de la sonda de pH"),
        ("Months. Empty: typical for the type.", "Meses. Vacío: típica del tipo."),
    ),
    "ph_probe_recalibration": (
        ("pH recalibration every", "Recalibración de pH cada"),
        ("Months. Empty: typical for the type.", "Meses. Vacío: típica del tipo."),
    ),
    "orp_probe_type": (
        ("ORP probe type", "Tipo de sonda de ORP"),
        (
            "Sets the typical life and recalibration interval.",
            "Fija la vida y el intervalo de recalibración típicos.",
        ),
    ),
    "orp_probe_installed": (
        ("ORP probe installed on", "Sonda de ORP instalada el"),
        (
            "Date the probe was fitted. The New probe button sets it to today.",
            "Fecha en la que se puso la sonda. El botón Sonda nueva la pone a hoy.",
        ),
    ),
    "orp_probe_life": (
        ("ORP probe life", "Vida de la sonda de ORP"),
        ("Months. Empty: typical for the type.", "Meses. Vacío: típica del tipo."),
    ),
    "orp_probe_recalibration": (
        ("ORP recalibration every", "Recalibración de ORP cada"),
        ("Months. Empty: typical for the type.", "Meses. Vacío: típica del tipo."),
    ),
    "ph_reference_tolerance": (
        (
            "pH deviation that means decalibrated",
            "Desvío de pH que indica descalibración",
        ),
        (
            "Against a reference reading or a standard solution. More than this fails the probe; more than half is a warning.",
            "Frente a una medida de referencia o una solución patrón. Más que esto suspende la sonda; más de la mitad es un aviso.",
        ),
    ),
    "orp_reference_tolerance": (
        (
            "ORP deviation that means decalibrated",
            "Desvío de ORP que indica descalibración",
        ),
        (
            "Against a reference reading or a standard solution. More than this fails the probe; more than half is a warning.",
            "Frente a una medida de referencia o una solución patrón. Más que esto suspende la sonda; más de la mitad es un aviso.",
        ),
    ),
    "ph_secondary_threshold": (
        (
            "pH difference with the secondary probe",
            "Diferencia de pH con la sonda secundaria",
        ),
        (
            "A larger difference that lasts is a warning; twice as much fails the probe.",
            "Una diferencia mayor que se mantiene es un aviso; el doble suspende la sonda.",
        ),
    ),
    "orp_secondary_threshold": (
        (
            "ORP difference with the secondary probe",
            "Diferencia de ORP con la sonda secundaria",
        ),
        (
            "A larger difference that lasts is a warning; twice as much fails the probe.",
            "Una diferencia mayor que se mantiene es un aviso; el doble suspende la sonda.",
        ),
    ),
    "secondary_hours": (
        ("Time the difference must last", "Tiempo que debe durar la diferencia"),
        (
            "Hours the difference with the secondary probe must be sustained before it counts.",
            "Horas que debe mantenerse la diferencia con la sonda secundaria para que cuente.",
        ),
    ),
    "flat_hours": (
        ("Flat reading after", "Lectura plana tras"),
        (
            "Hours of pump running with no change at all in the reading after which the probe is taken as dead.",
            "Horas de bomba en marcha sin ningún cambio en la lectura tras las que la sonda se da por muerta.",
        ),
    ),
    "probe_warning_days": (
        ("Advance warning", "Antelación de los avisos"),
        (
            "Days before a recalibration is due or the life ends at which the warning is sent.",
            "Días antes de que toque recalibrar o acabe la vida a los que se envía el aviso.",
        ),
    ),
    "orp_kit_tolerance": (
        (
            "ORP deviation from the free chlorine of the kit",
            "Desvío del ORP frente al cloro libre del kit",
        ),
        (
            "With a test of the free chlorine and a pH that can be trusted, PoolWise works out the ORP the probe should read. A reading further than this from it, above or below, marks the ORP probe as decalibrated. With very little free chlorine only a reading that is too high counts. Default 150 mV.",
            "Con un análisis del cloro libre y un pH fiable, PoolWise calcula el ORP que debería marcar la sonda. Una lectura más lejos que esto, por encima o por debajo, marca la sonda de ORP como descalibrada. Con muy poco cloro libre solo cuenta una lectura demasiado alta. Por defecto 150 mV.",
        ),
    ),
}

ERRORS: dict[str, Pair] = {
    "invalid_action": (
        "Write the action as domain.name, for example esphome.pool_controller_ph_stop_dosing.",
        "Escribe la acción como dominio.nombre, por ejemplo esphome.pool_controller_ph_stop_dosing.",
    ),
    "setpoint_outside_band": (
        "The setpoint must be inside the ideal band.",
        "La consigna debe estar dentro de la banda ideal.",
    ),
    "min_above_max": (
        "The maximum must not be below the minimum.",
        "El máximo no puede ser menor que el mínimo.",
    ),
}

DEVICES: dict[str, Pair] = {
    "acid_tank": ("Acid tank", "Garrafa de ácido"),
    "chlorine_tank": ("Chlorine tank", "Garrafa de cloro"),
    "ph_probe": ("Probe pH", "Sonda de pH"),
    "orp_probe": ("Probe ORP", "Sonda de ORP"),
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


CHEMISTRY_STATUS_STATES: dict[str, Pair] = {
    "off": ("Off", "Apagado"),
    "management_off": ("Automatic management off", "Gestión automática apagada"),
    "not_configured": ("Dose actions not set", "Acciones de dosis sin configurar"),
    "pump_off": ("Waiting for the pump", "Esperando a la bomba"),
    "waiting_flow": ("Waiting for flow", "Esperando caudal"),
    "no_reading": ("No reading", "Sin lectura"),
    "stale_reading": ("Reading too old", "Lectura antigua"),
    "out_of_range": ("Reading not credible", "Lectura no creíble"),
    "verifying": ("Probe being checked", "Verificando la sonda"),
    "dosing": ("Dosing", "Dosificando"),
    "mixing": ("Mixing", "Mezclando"),
    "blocked": ("Blocked", "Bloqueado"),
    "in_range": ("Fine", "Correcto"),
    "cannot_correct": ("Cannot correct", "No puede corregir"),
    "ph_first": ("pH goes first", "Primero el pH"),
    "ph_too_high": ("pH too high", "pH demasiado alto"),
    "low_confidence": ("Probe not trusted", "Sonda no fiable"),
    "bottle_empty": ("Bottle empty", "Garrafa vacía"),
    "waiting_other": ("Pause between products", "Pausa entre productos"),
    "daily_limit": ("Daily limit reached", "Tope diario alcanzado"),
    "would_dose": ("Would dose (shadow)", "Dosificaría (sombra)"),
    "dose_requested": ("Dose requested", "Dosis pedida"),
    "retry_wait": ("Waiting to retry", "Esperando para reintentar"),
}
MODE_STATES: dict[str, Pair] = {
    "off": ("Off", "Apagado"),
    "shadow": ("Shadow", "Sombra"),
    "auto": ("Automatic", "Automático"),
}
BLOCK_STATES: dict[str, Pair] = {
    "no_effect": ("Doses without effect", "Dosis sin efecto"),
    "reversed": ("Doses with the opposite effect", "Dosis con efecto contrario"),
    "not_started": ("Doses that did not start", "Dosis que no arrancaron"),
}


def _chemistry_sensors(product: str, en: str, es: str) -> dict[str, Any]:
    return {
        f"{product}_status": {
            "name": (f"{en} status", f"Estado del {es.lower()}"),
            "state": CHEMISTRY_STATUS_STATES,
            "attributes": {
                "mode": {"name": ("Mode", "Modo"), "state": MODE_STATES},
                "proposed_dose": ("Proposed dose", "Dosis propuesta"),
                "blocked_reason": {
                    "name": ("Blocked because", "Bloqueado por"),
                    "state": BLOCK_STATES,
                },
                "doses_without_effect": (
                    "Doses without effect",
                    "Dosis sin efecto",
                ),
                "last_assessment": ("Last dose check", "Última comprobación de dosis"),
                "possibly_unprimed": (
                    "Pump possibly unprimed",
                    "Posible peristáltica descebada",
                ),
                "mixing_dose": ("Dose that is mixing", "Dosis que se está mezclando"),
                "mixing_minutes_left": (
                    "Minutes of mixing left",
                    "Minutos de mezcla que faltan",
                ),
                "mixing_paused": (
                    "Mixing paused (pump stopped)",
                    "Mezcla en pausa (bomba parada)",
                ),
                "remaining_today": ("Remaining today", "Restante hoy"),
            },
        },
        f"{product}_proposed_dose": {
            "name": (f"{en} proposed dose", f"Dosis propuesta de {es.lower()}")
        },
        f"{product}_dosed_today": {
            "name": (f"{en} dosed today", f"{es} dosificado hoy")
        },
    }


def _reading_sensor(en: str, es: str) -> dict[str, Any]:
    return {
        "name": (en, es),
        "attributes": {
            "valid_now": ("Valid now", "Válida ahora"),
            "measured_at": ("Measured at", "Medida a las"),
            "setpoint": ("Setpoint", "Consigna"),
            "band_low": ("Ideal band, low", "Banda ideal, mínimo"),
            "band_high": ("Ideal band, high", "Banda ideal, máximo"),
        },
    }


RESULT_STATES: dict[str, Pair] = {
    "ok": ("OK", "Correcta"),
    "warn": ("Warning", "Aviso"),
    "fail": ("Failed", "Fallo"),
    "unknown": ("Not known", "Sin datos"),
}
PROBE_TYPE_STATES: dict[str, Pair] = {
    "atlas_consumer": ("Atlas Scientific consumer", "Atlas Scientific consumer"),
    "atlas_lab": ("Atlas Scientific lab", "Atlas Scientific lab"),
    "atlas_industrial": ("Atlas Scientific industrial", "Atlas Scientific industrial"),
    "other": ("Other", "Otra"),
}
CALIBRATION_KIND_STATES: dict[str, Pair] = {
    "manual": ("Calibration", "Calibración"),
    "low": ("Low point (pH 4)", "Punto bajo (pH 4)"),
    "mid": ("Mid point (pH 7)", "Punto medio (pH 7)"),
    "high": ("High point (pH 10)", "Punto alto (pH 10)"),
    "single": ("Single point", "Punto único"),
    "clear": ("Calibration cleared", "Calibración borrada"),
}
TEST_NAMES: dict[str, Pair] = {
    "reference": ("Reference reading", "Medida de referencia"),
    "secondary": ("Secondary probe", "Sonda secundaria"),
    "model": ("Coherence with the model", "Coherencia con el modelo"),
    "signal": ("Signal health", "Salud de la señal"),
    "verification": ("Standard solution check", "Verificación con patrón"),
    "calibration": ("Calibration", "Calibración"),
    "life": ("Life", "Vida"),
}


def _probe_sensors(probe: str) -> dict[str, Any]:
    tests: dict[str, Any] = {}
    for test, (en, es) in TEST_NAMES.items():
        tests[test] = {"name": (en, es), "state": RESULT_STATES}
        tests[f"{test}_detail"] = (f"{en}: detail", f"{es}: detalle")
        tests[f"{test}_value"] = (f"{en}: value", f"{es}: valor")
    return {
        f"{probe}_confidence": {
            "name": ("Confidence", "Confianza"),
            "state": {
                "high": ("High", "Alta"),
                "medium": ("Medium", "Media"),
                "low": ("Low", "Baja"),
            },
            "attributes": {
                **tests,
                "last_calibration": ("Last calibration", "Última calibración"),
                "last_calibration_kind": {
                    "name": ("Last calibration kind", "Tipo de la última calibración"),
                    "state": CALIBRATION_KIND_STATES,
                },
            },
        },
        f"{probe}_probe_age": {
            "name": ("Age", "Edad"),
            "attributes": {
                "installed_on": ("Installed on", "Instalada el"),
                "probe_type": {"name": ("Type", "Tipo"), "state": PROBE_TYPE_STATES},
            },
        },
        f"{probe}_calibration_due": {
            "name": ("Days until recalibration", "Días hasta recalibrar")
        },
        f"{probe}_probe_life": {"name": ("Life remaining", "Vida restante")},
        f"{probe}_deviation": {"name": ("Estimated deviation", "Desviación estimada")},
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


LEVEL_STATES: dict[str, Pair] = {
    "learning": ("Learning", "Aprendiendo"),
    "low": ("Low", "Baja"),
    "medium": ("Medium", "Media"),
    "high": ("High", "Alta"),
}
FILTRATION_MODE_STATES: dict[str, Pair] = {
    "basic": ("Basic", "Básico"),
    "smart_shadow": ("Smart (shadow)", "Inteligente (sombra)"),
    "smart": ("Smart", "Inteligente"),
}
MODEL_ATTRIBUTES: dict[str, Any] = {
    "thermal": {"name": ("Thermal model", "Modelo térmico"), "state": LEVEL_STATES},
    "ph": {"name": ("pH model", "Modelo de pH"), "state": LEVEL_STATES},
    "chlorine": {"name": ("Chlorine model", "Modelo de cloro"), "state": LEVEL_STATES},
    "filtration": {
        "name": ("Filtration model", "Modelo de filtrado"),
        "state": LEVEL_STATES,
    },
    "thermal_base": ("Thermal: base change (°C/day)", "Térmico: cambio base (°C/día)"),
    "thermal_air": (
        "Thermal: per °C of air over water",
        "Térmico: por °C de aire sobre el agua",
    ),
    "thermal_uv": ("Thermal: per UV index point", "Térmico: por punto de índice UV"),
    "thermal_pump": ("Thermal: per hour of pump", "Térmico: por hora de bomba"),
    "thermal_samples": ("Thermal: days learned", "Térmico: días aprendidos"),
    "thermal_error": ("Thermal: usual error (°C)", "Térmico: error habitual (°C)"),
    "ph_drift_base": ("pH drift at 25 °C (per day)", "Deriva de pH a 25 °C (por día)"),
    "ph_drift_temperature": (
        "pH drift: per 10 °C of water",
        "Deriva de pH: por 10 °C de agua",
    ),
    "ph_drift_pump": (
        "pH drift: per 10 hours of pump",
        "Deriva de pH: por 10 horas de bomba",
    ),
    "ph_samples": ("pH: days learned", "pH: días aprendidos"),
    "ph_error": ("pH: usual error", "pH: error habitual"),
    "chlorine_demand_base": (
        "Chlorine demand at 25 °C (mV/day)",
        "Demanda de cloro a 25 °C (mV/día)",
    ),
    "chlorine_demand_temperature": (
        "Chlorine demand: per 10 °C of water",
        "Demanda de cloro: por 10 °C de agua",
    ),
    "chlorine_demand_uv": (
        "Chlorine demand: per 10 points of UV index",
        "Demanda de cloro: por 10 puntos de índice UV",
    ),
    "chlorine_demand_bathers": (
        "Chlorine demand: per hour of bathers",
        "Demanda de cloro: por hora de baño",
    ),
    "chlorine_demand_rain": (
        "Chlorine demand: per hour of rain",
        "Demanda de cloro: por hora de lluvia",
    ),
    "chlorine_samples": ("Chlorine: days learned", "Cloro: días aprendidos"),
    "chlorine_error": ("Chlorine: usual error (mV)", "Cloro: error habitual (mV)"),
    "days": ("Days learned", "Días aprendidos"),
    "imported_days": (
        "Days imported from the history",
        "Días importados del historial",
    ),
    "last_learned": ("Last day learned", "Último día aprendido"),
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
        "notices": {
            "name": ("Notices", "Avisos"),
        },
        "explanation": {
            "name": ("What I am doing", "Qué estoy haciendo"),
            "attributes": {"text": ("Full text", "Texto completo")},
        },
        "boost_end": {"name": ("Boost end", "Fin del Boost")},
        "smart_hours": {
            "name": ("Smart mode hours", "Horas del modo inteligente"),
            "attributes": {
                "mode": {"name": ("Mode", "Modo"), "state": FILTRATION_MODE_STATES},
                "learned": ("Learned", "Aprendidas"),
                "applied": ("Applied today", "Aplicadas hoy"),
                "shadow": ("Shadow", "En sombra"),
                "table": (
                    "Hours by water temperature",
                    "Horas por temperatura del agua",
                ),
            },
        },
        "model_confidence": {
            "name": ("Model confidence", "Confianza del modelo"),
            "state": LEVEL_STATES,
            "attributes": MODEL_ATTRIBUTES,
        },
        "water_temperature_forecast": {
            "name": (
                "Water temperature tomorrow",
                "Temperatura del agua mañana",
            ),
            "attributes": {
                "air_temperature": (
                    "Air temperature expected",
                    "Temperatura del aire prevista",
                ),
                "uv_index": ("UV index expected", "Índice UV previsto"),
                "source": {
                    "name": ("Source", "Origen"),
                    "state": {
                        "weather": ("Weather forecast", "Previsión del tiempo"),
                        "today": ("Same as today", "Igual que hoy"),
                    },
                },
            },
        },
        "tomorrow_hours": {
            "name": ("Guaranteed hours tomorrow", "Horas garantizadas mañana")
        },
        "ph_drift": {"name": ("pH drift", "Deriva del pH")},
        "chlorine_demand": {"name": ("Chlorine demand", "Demanda de cloro")},
        "ph": _reading_sensor("pH", "pH"),
        "orp": _reading_sensor("ORP", "ORP"),
        **_chemistry_sensors("acid", "Acid", "Ácido"),
        **_chemistry_sensors("chlorine", "Chlorine", "Cloro"),
        **_probe_sensors("ph"),
        **_probe_sensors("orp"),
        "acid_response": {
            "name": ("Acid response", "Respuesta al ácido"),
            "attributes": {"samples": ("Samples", "Muestras")},
        },
        "chlorine_response": {
            "name": ("Chlorine response", "Respuesta al cloro"),
            "attributes": {"samples": ("Samples", "Muestras")},
        },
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
            "attributes": {
                "reasons": ("Reasons", "Motivos"),
                "extra_hours_needed": (
                    "Extra hours needed",
                    "Horas extra necesarias",
                ),
                "extra_hours": ("Extra hours added today", "Horas extra añadidas hoy"),
                "extra_hours_maximum": (
                    "Maximum extra hours",
                    "Horas extra máximas",
                ),
                "extra_hours_from_grid": (
                    "Extra hours from the grid",
                    "Horas extra con red",
                ),
                "corrections": ("Pending corrections", "Correcciones pendientes"),
            },
        },
        "boost_active": {"name": ("Boost active", "Boost activo")},
        "interlock_alarm": {
            "name": ("Dosing without flow", "Dosificación sin caudal"),
            "attributes": {
                "trips": ("Interlock trips", "Actuaciones del enclavamiento"),
                "last_trip": ("Last trip", "Última actuación"),
                "stopping": ("Being stopped", "Parando"),
                "unconfirmed": ("Stop not confirmed", "Parada sin confirmar"),
            },
        },
        "ph_alarm": {"name": ("pH alarm", "Alarma de pH")},
        "orp_alarm": {"name": ("ORP alarm", "Alarma de ORP")},
        "acid_blocked": {
            "name": ("Acid blocked", "Ácido bloqueado"),
            "attributes": {
                "reason": {"name": ("Reason", "Motivo"), "state": BLOCK_STATES}
            },
        },
        "chlorine_blocked": {
            "name": ("Chlorine blocked", "Cloro bloqueado"),
            "attributes": {
                "reason": {"name": ("Reason", "Motivo"), "state": BLOCK_STATES}
            },
        },
        "acid_bottle_low": {"name": ("Bottle low", "Garrafa baja")},
        "chlorine_bottle_low": {"name": ("Bottle low", "Garrafa baja")},
    },
    "button": {
        "boost": {"name": ("Boost", "Boost")},
        "cancel_boost": {"name": ("Cancel boost", "Cancelar Boost")},
        "reset_learning": {"name": ("Reset learning", "Reiniciar aprendizaje")},
        "acid_resume": {"name": ("Resume acid", "Reanudar ácido")},
        "chlorine_resume": {"name": ("Resume chlorine", "Reanudar cloro")},
        "ph_new_probe": {"name": ("New probe", "Sonda nueva")},
        "orp_new_probe": {"name": ("New probe", "Sonda nueva")},
        "acid_new_bottle": {"name": ("New bottle", "Garrafa nueva")},
        "chlorine_new_bottle": {"name": ("New bottle", "Garrafa nueva")},
    },
    "number": {
        "boost_duration": {"name": ("Boost duration", "Duración del Boost")},
        "reference_ph": {
            "name": ("Reference pH", "pH de referencia"),
            "attributes": {"measured_at": ("Measured at", "Medida a las")},
        },
        "reference_orp": {
            "name": ("Reference ORP", "ORP de referencia"),
            "attributes": {"measured_at": ("Measured at", "Medida a las")},
        },
        "reference_free_chlorine": {
            "name": ("Reference free chlorine", "Cloro libre de referencia"),
            "attributes": {"measured_at": ("Measured at", "Medida a las")},
        },
    },
    "select": {
        "filtration_mode": {
            "name": ("Filtration mode", "Modo de filtrado"),
            "state": FILTRATION_MODE_STATES,
        },
        "acid_mode": {"name": ("Acid mode", "Modo del ácido"), "state": MODE_STATES},
        "chlorine_mode": {
            "name": ("Chlorine mode", "Modo del cloro"),
            "state": MODE_STATES,
        },
    },
    "switch": {
        "automatic_management": {
            "name": ("Automatic management", "Gestión automática")
        },
    },
}

SELECTORS: dict[str, dict[str, Pair]] = {
    "learned_model": {
        "thermal": ("Water temperature model", "Modelo térmico del agua"),
        "ph": ("pH drift model", "Modelo de deriva del pH"),
        "chlorine": ("Chlorine demand model", "Modelo de demanda de cloro"),
        "filtration": ("Learned filtration hours", "Horas de filtrado aprendidas"),
        "acid_response": ("Response to the acid", "Respuesta al ácido"),
        "chlorine_response": ("Response to the chlorine", "Respuesta al cloro"),
    },
    "probe": {"ph": ("pH", "pH"), "orp": ("ORP", "ORP")},
    "probe_type": PROBE_TYPE_STATES,
    "calibration_kind": CALIBRATION_KIND_STATES,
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

SERVICES["dose"] = {
    "name": ("Manual dose", "Dosis manual"),
    "description": (
        "Doses a volume of a product now. It respects the interlock and the limits: it is refused if the filtration pump is not running, if the other product is being dosed or was dosed a moment ago, above the maximum dose or above what is left of the daily limit.",
        "Dosifica ahora un volumen de un producto. Respeta el enclavamiento y los topes: se rechaza si la depuradora no está en marcha, si se está dosificando el otro producto o se acaba de dosificar, por encima de la dosis máxima o de lo que queda del tope diario.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "product": PRODUCT_FIELD,
        "volume": (
            ("Volume", "Volumen"),
            ("Volume to dose, in mL.", "Volumen que se dosifica, en mL."),
        ),
    },
}

PROBE_FIELD: tuple[Pair, Pair] = (
    ("Probe", "Sonda"),
    ("pH or ORP.", "pH u ORP."),
)
SERVICES["reference_reading"] = {
    "name": ("Reference reading", "Medida de referencia"),
    "description": (
        "Enters readings taken with a test kit or a photometer. pH and ORP are compared with what the probes read with flow in the last 30 minutes: a deviation above the tolerance marks the probe as decalibrated.",
        "Introduce medidas hechas con un kit o un fotómetro. El pH y el ORP se comparan con lo que leen las sondas con caudal en los últimos 30 minutos: un desvío mayor que la tolerancia marca la sonda como descalibrada.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "ph": (("pH", "pH"), ("pH of the reference.", "pH de la referencia.")),
        "orp": (
            ("ORP", "ORP"),
            ("ORP of the reference, in mV.", "ORP de la referencia, en mV."),
        ),
        "free_chlorine": (
            ("Free chlorine", "Cloro libre"),
            ("Free chlorine, in ppm.", "Cloro libre, en ppm."),
        ),
    },
}
SERVICES["log_calibration"] = {
    "name": ("Log a calibration", "Apuntar una calibración"),
    "description": (
        "Logs that a probe was calibrated. Calibrations done with the buttons of the controller are logged by themselves.",
        "Apunta que se ha calibrado una sonda. Las calibraciones hechas con los botones del controlador se apuntan solas.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "probe": PROBE_FIELD,
        "kind": (
            ("Kind", "Tipo"),
            ("What was done.", "Qué se ha hecho."),
        ),
    },
}
SERVICES["reset_learning"] = {
    "name": ("Reset learning", "Reiniciar aprendizaje"),
    "description": (
        "Forgets everything learned: the pool model, the response to the doses and the settling times. The settings, the bottles and the probes stay.",
        "Olvida todo lo aprendido: el modelo de la piscina, la respuesta a las dosis y los tiempos de estabilización. La configuración, las garrafas y las sondas se quedan.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "import_history": (
            ("Import the history again", "Importar el historial otra vez"),
            (
                "Start again from the statistics of the recorder.",
                "Empezar de nuevo desde las estadísticas del recorder.",
            ),
        ),
    },
}
SERVICES["reset_learning"]["fields"]["models"] = (
    ("Models", "Modelos"),
    (
        "What to forget. Empty: everything, as before.",
        "Qué olvidar. Vacío: todo, como hasta ahora.",
    ),
)
SERVICES["discard_doses"] = {
    "name": ("Discard doses", "Descartar dosis"),
    "description": (
        "Marks the doses of a period as never given: the controller counted them but the product did not reach the water (a pump that lost its prime). They leave the statistics (dosed today, usual consumption, days left) and what was learned from those days is worked out again. The bottle is not touched: use Adjust a bottle for that.",
        "Marca como no dosificadas las dosis de un periodo: el controlador las contó pero el producto no llegó al agua (una peristáltica descebada). Salen de las estadísticas (dosificado hoy, consumo medio, días restantes) y se rehace lo aprendido de esos días. No toca la garrafa: para eso usa Ajustar una garrafa.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "product": (
            ("Product", "Producto"),
            (
                "The product whose doses are discarded.",
                "El producto cuyas dosis se descartan.",
            ),
        ),
        "start": (
            ("From", "Desde"),
            (
                "Doses started from this moment on. Empty: from the first dose remembered.",
                "Dosis iniciadas a partir de este momento. Vacío: desde la primera dosis recordada.",
            ),
        ),
        "end": (
            ("Until", "Hasta"),
            (
                "Doses started up to this moment. Empty: until now.",
                "Dosis iniciadas hasta este momento. Vacío: hasta ahora.",
            ),
        ),
    },
}
SERVICES["new_probe"] = {
    "name": ("New probe", "Sonda nueva"),
    "description": (
        "Tells PoolWise that a new probe was fitted: its age, calibrations and checks start again.",
        "Indica a PoolWise que se ha puesto una sonda nueva: su edad, calibraciones y pruebas empiezan de cero.",
    ),
    "fields": {"config_entry_id": ENTRY_FIELD, "probe": PROBE_FIELD},
}

EXCEPTIONS: dict[str, Pair] = {
    "reference_empty": (
        "Give at least one reading: pH, ORP or free chlorine.",
        "Indica al menos una medida: pH, ORP o cloro libre.",
    ),
    "dose_not_configured": (
        "The dose action of this product is not set.",
        "La acción de dosis de este producto no está configurada.",
    ),
    "dose_pump_stopped": (
        "The filtration pump is not running: nothing is dosed without flow.",
        "La depuradora no está en marcha: no se dosifica sin caudal.",
    ),
    "dose_above_maximum": (
        "The volume is above the maximum dose of {maximum} mL.",
        "El volumen supera la dosis máxima de {maximum} mL.",
    ),
    "dose_daily_limit": (
        "Only {remaining} mL are left of today's limit.",
        "Solo quedan {remaining} mL del tope de hoy.",
    ),
    "dose_bottle_empty": (
        "The bottle of this product is empty.",
        "La garrafa de este producto está vacía.",
    ),
    "dose_busy": (
        "A product is being dosed, or the other one was dosed a moment ago. Try again later.",
        "Se está dosificando un producto, o el otro se acaba de dosificar. Inténtalo más tarde.",
    ),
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


# --- 0.7.0: pool geometry, suggested dose, environment, manual doses --------
STEPS["pool"] = (
    ("Pool: shape and volume", "Piscina: forma y volumen"),
    (
        "Measures of the pool, to work out its surface and its volume. Fill in what applies to the shape: length and width (rectangular, oval), diameter (round) or the surface by hand (L-shaped, freeform). A volume entered by hand wins over the calculation. Everything is optional, but without a volume PoolWise cannot suggest doses.\n\nExample: a rectangular pool of 8 × 4 m, from 1.05 to 1.6 m deep on a continuous slope, with Roman steps of 1.25 m radius, holds about 43.7 m³.",
        "Medidas de la piscina, para calcular su superficie y su volumen. Rellena lo que corresponda a la forma: largo y ancho (rectangular, ovalada), diámetro (redonda) o la superficie a mano (en L, libre). Un volumen puesto a mano manda sobre el cálculo. Todo es opcional, pero sin volumen PoolWise no puede sugerir dosis.\n\nEjemplo: una piscina rectangular de 8 × 4 m, de 1,05 a 1,6 m de fondo en pendiente continua, con escalera romana de 1,25 m de radio, tiene unos 43,7 m³.",
    ),
)
STEPS["environment"] = (
    ("Environment and notifications", "Entorno y notificaciones"),
    (
        "Optional inputs that improve the decisions and the learned model. For the weather each value is taken from its own sensor while it is valid and recent, else from the weather entity; the irradiance is estimated from the height of the sun and the cloud cover when nothing measures it.",
        "Entradas opcionales que mejoran las decisiones y el modelo aprendido. Para la meteorología cada valor se toma de su propio sensor mientras sea válido y reciente, y si no de la entidad del tiempo; la irradiancia se estima con la altura del sol y la nubosidad cuando nada la mide.",
    ),
)
STEPS["chemistry"] = (
    ("Chemistry: common rules", "Química: reglas comunes"),
    (
        "Rules shared by both products. PoolWise never doses without flow; whether the doses it did not ask for are stopped too is the interlock option below.",
        "Reglas comunes a los dos productos. PoolWise nunca dosifica sin caudal; que pare también las dosis que no ha pedido es la opción de enclavamiento de abajo.",
    ),
)
MENU_STEPS = ("pump", "pool", *MENU_STEPS[1:])

FIELDS.update(
    {
        "pool_shape": (
            ("Shape", "Forma"),
            (
                "Rectangular, oval, round, L-shaped or freeform.",
                "Rectangular, ovalada, redonda, en L o libre.",
            ),
        ),
        "pool_length": (
            ("Length", "Largo"),
            (
                "Rectangular and oval pools, in metres.",
                "Piscinas rectangulares y ovaladas, en metros.",
            ),
        ),
        "pool_width": (
            ("Width", "Ancho"),
            (
                "Rectangular and oval pools, in metres.",
                "Piscinas rectangulares y ovaladas, en metros.",
            ),
        ),
        "pool_diameter": (
            ("Diameter", "Diámetro"),
            ("Round pools, in metres.", "Piscinas redondas, en metros."),
        ),
        "pool_surface": (
            ("Surface by hand", "Superficie a mano"),
            (
                "L-shaped and freeform pools: surface of the water in m², without steps or extensions.",
                "Piscinas en L y de forma libre: superficie del agua en m², sin escaleras ni ampliaciones.",
            ),
        ),
        "pool_depth_min": (
            ("Shallowest depth", "Profundidad mínima"),
            (
                "Depth of the water at the shallow end, in metres.",
                "Profundidad del agua en la parte menos honda, en metros.",
            ),
        ),
        "pool_depth_max": (
            ("Deepest depth", "Profundidad máxima"),
            (
                "Depth of the water at the deep end, in metres.",
                "Profundidad del agua en la parte más honda, en metros.",
            ),
        ),
        "pool_profile": (
            ("Floor profile", "Perfil del fondo"),
            (
                "Continuous slope from one end to the other; flat, slope and flat; or the same depth everywhere (the mean of the two depths).",
                "Pendiente continua de un extremo a otro; plano, pendiente y plano; o la misma profundidad en todas partes (la media de las dos).",
            ),
        ),
        "pool_shallow_percent": (
            ("Flat shallow part", "Parte plana poco honda"),
            (
                "Flat-slope-flat floor: share of the length that is flat at the shallowest depth.",
                "Fondo plano-pendiente-plano: parte del largo que es plana en la profundidad mínima.",
            ),
        ),
        "pool_deep_percent": (
            ("Flat deep part", "Parte plana honda"),
            (
                "Flat-slope-flat floor: share of the length that is flat at the deepest depth.",
                "Fondo plano-pendiente-plano: parte del largo que es plana en la profundidad máxima.",
            ),
        ),
        "pool_steps_radius": (
            ("Roman steps: radius", "Escalera romana: radio"),
            (
                "Roman (omega) steps add a half circle of this radius, in metres.",
                "La escalera romana (omega) añade un semicírculo de este radio, en metros.",
            ),
        ),
        "pool_steps_surface": (
            ("Steps: surface by hand", "Escalera: superficie a mano"),
            (
                "Surface the steps add, in m², instead of the radius.",
                "Superficie que añade la escalera, en m², en lugar del radio.",
            ),
        ),
        "pool_steps_depth": (
            ("Steps: mean depth", "Escalera: profundidad media"),
            (
                "Mean depth of the water over the steps. Empty: half the shallowest depth.",
                "Profundidad media del agua sobre la escalera. Vacío: la mitad de la profundidad mínima.",
            ),
        ),
        "pool_extra_surface": (
            ("Other extensions", "Otras ampliaciones"),
            (
                "Any other surface to add, in m², taken at the mean depth of the pool.",
                "Cualquier otra superficie que añadir, en m², a la profundidad media de la piscina.",
            ),
        ),
        "pool_volume": (
            ("Volume by hand", "Volumen a mano"),
            (
                "If you know the volume (from the builder or the water meter), enter it in m³: it wins over the calculation.",
                "Si conoces el volumen (por el constructor o el contador de agua), ponlo en m³: manda sobre el cálculo.",
            ),
        ),
        "pump_flow": (
            ("Pump flow", "Caudal de la bomba"),
            (
                "Real flow of the filtration pump in m³/h, to tell how long a turnover of the whole volume takes.",
                "Caudal real de la depuradora en m³/h, para saber cuánto tarda una renovación de todo el volumen.",
            ),
        ),
        "irradiance_sensor": (
            ("Solar irradiance sensor", "Sensor de irradiancia solar"),
            (
                "Solar radiation in W/m² (a sensor in lux is converted approximately).",
                "Radiación solar en W/m² (un sensor en lux se convierte de forma aproximada).",
            ),
        ),
        "cloud_sensor": (
            ("Cloud cover sensor", "Sensor de nubosidad"),
            ("Cloud cover in %.", "Nubosidad en %."),
        ),
        "environment_max_age": (
            (
                "Longest age of a weather reading",
                "Antigüedad máxima de un dato meteorológico",
            ),
            (
                "A sensor that has not reported for longer is left aside and the weather entity is used instead.",
                "Un sensor que lleva más tiempo sin informar se deja de lado y se usa la entidad del tiempo.",
            ),
        ),
        "acid_scale": (
            ("Acid bottle scale", "Báscula de la garrafa de ácido"),
            (
                "Weight of the bottle (g or kg). Only used to tell whether liquid left the bottle when a manual dose does not move the pH.",
                "Peso de la garrafa (g o kg). Solo se usa para saber si ha salido líquido cuando una dosis manual no mueve el pH.",
            ),
        ),
        "chlorine_scale": (
            ("Chlorine bottle scale", "Báscula de la garrafa de cloro"),
            (
                "Weight of the bottle (g or kg). Only used to tell whether liquid left the bottle when a manual dose does not move the ORP.",
                "Peso de la garrafa (g o kg). Solo se usa para saber si ha salido líquido cuando una dosis manual no mueve el ORP.",
            ),
        ),
        "bottle_low_min_history": (
            ("History before warning by days", "Historial antes de avisar por días"),
            (
                "Days of consumption history needed before the bottle can warn by days left; until then it only warns by percentage.",
                "Días de historial de consumo necesarios para que la garrafa avise por días restantes; hasta entonces solo avisa por porcentaje.",
            ),
        ),
        "acid_type": (
            ("pH-minus product", "Producto para bajar el pH"),
            (
                "Hydrochloric (muriatic) acid, sulfuric acid, or dry sodium bisulfate (dosed in grams, by hand).",
                "Ácido clorhídrico (salfumán), ácido sulfúrico o bisulfato sódico seco (se dosifica en gramos, a mano).",
            ),
        ),
        "acid_density": (
            ("Acid density", "Densidad del ácido"),
            (
                "In g/mL. Empty: the usual one for the concentration (1.16 for hydrochloric acid at 33 %).",
                "En g/mL. Vacío: la habitual para la concentración (1,16 para clorhídrico al 33 %).",
            ),
        ),
        "acid_max_flow_rate": (
            ("Highest flow of the acid pump", "Caudal máximo de la bomba de ácido"),
            (
                "The most the pump can deliver, in mL/min (105 for an EZO-PMP). The counter cannot have dosed more than this for the time the pump ran: what exceeds it is cut and logged.",
                "Lo máximo que puede dar la bomba, en mL/min (105 en una EZO-PMP). El contador no puede haber dosificado más que esto durante el tiempo que la bomba giró: lo que lo supere se recorta y se anota.",
            ),
        ),
        "chlorine_max_flow_rate": (
            ("Highest flow of the chlorine pump", "Caudal máximo de la bomba de cloro"),
            (
                "The most the pump can deliver, in mL/min (105 for an EZO-PMP).",
                "Lo máximo que puede dar la bomba, en mL/min (105 en una EZO-PMP).",
            ),
        ),
        "interlock_all_doses": (
            ("Interlock for any dose", "Enclavamiento para cualquier dosis"),
            (
                "On: when the filtration pump stops (or is not known to run) both peristaltic pumps are stopped at once, whoever started the dose and whatever the mode. Off: only the doses PoolWise asked for are stopped.",
                "Activado: cuando la depuradora se para (o no se sabe si funciona) se paran las dos peristálticas al momento, las haya arrancado quien las haya arrancado y en cualquier modo. Desactivado: solo se paran las dosis que pidió PoolWise.",
            ),
        ),
        "manual_dose_flow_wait": (
            ("Flow before a manual dose", "Caudal antes de una dosis manual"),
            (
                "Minutes the water must have been flowing before the dose action starts dosing.",
                "Minutos que el agua debe llevar circulando antes de que la acción de dosis empiece a dosificar.",
            ),
        ),
    }
)
FIELDS["acid_concentration"] = (
    ("Acid concentration", "Concentración del ácido"),
    (
        "% by weight. Empty: the usual one for the product (33 % hydrochloric, 38 % sulfuric, 93 % bisulfate).",
        "% en peso. Vacío: la habitual del producto (33 % clorhídrico, 38 % sulfúrico, 93 % bisulfato).",
    ),
)
FIELDS["uv_sensor"] = (
    ("UV index sensor", "Sensor de índice UV"),
    (
        "UV index (0 to 11+). A solar radiation sensor in W/m² goes in the irradiance field.",
        "Índice UV (de 0 a 11+). Un sensor de radiación solar en W/m² va en el campo de irradiancia.",
    ),
)
FIELDS["weather_entity"] = (
    ("Weather entity", "Entidad del tiempo"),
    (
        "Fallback for what no sensor measures (temperature, UV, cloud cover) and source of the forecast of the next 24 hours.",
        "Respaldo de lo que ningún sensor mide (temperatura, UV, nubosidad) y origen de la previsión de las próximas 24 horas.",
    ),
)

ERRORS.update(
    {
        "pool_shape_required": (
            "Choose the shape of the pool.",
            "Elige la forma de la piscina.",
        ),
        "pool_measure_required": (
            "This shape needs this measure (or enter the volume by hand).",
            "Esta forma necesita esta medida (o pon el volumen a mano).",
        ),
        "pool_depth_required": (
            "Enter at least one depth (or the volume by hand).",
            "Indica al menos una profundidad (o el volumen a mano).",
        ),
        "pool_percent_total": (
            "The two flat parts cannot add up to more than 100 %.",
            "Las dos partes planas no pueden sumar más del 100 %.",
        ),
        "pool_percent_required": (
            "A flat-slope-flat floor needs the share of at least one flat part.",
            "Un fondo plano-pendiente-plano necesita la parte de al menos un tramo plano.",
        ),
    }
)

SELECTORS.update(
    {
        "pool_shape": {
            "rectangular": ("Rectangular", "Rectangular"),
            "oval": ("Oval", "Ovalada"),
            "round": ("Round", "Redonda"),
            "l_shaped": ("L-shaped", "En L"),
            "freeform": ("Freeform", "Forma libre"),
        },
        "pool_profile": {
            "slope": ("Continuous slope", "Pendiente continua"),
            "flat_slope_flat": ("Flat, slope, flat", "Plano, pendiente, plano"),
            "uniform": ("Uniform depth", "Profundidad uniforme"),
        },
        "acid_type": {
            "hydrochloric": (
                "Hydrochloric (muriatic) acid",
                "Ácido clorhídrico (salfumán)",
            ),
            "sulfuric": ("Sulfuric acid", "Ácido sulfúrico"),
            "sodium_bisulfate": ("Sodium bisulfate (dry)", "Bisulfato sódico (seco)"),
        },
        "learned_volume_action": {
            "accept": ("Use the learned volume", "Usar el volumen aprendido"),
            "ignore": ("Keep the configured volume", "Mantener el volumen configurado"),
        },
    }
)

SOURCE_STATES: dict[str, Pair] = {
    "sensor": ("Own sensor", "Sensor propio"),
    "weather": ("Weather entity", "Entidad del tiempo"),
    "estimated": ("Estimated", "Estimado"),
}
SOURCE_ATTRIBUTES: dict[str, Any] = {
    "source": {"name": ("Source", "Origen"), "state": SOURCE_STATES},
    "source_entity": ("Source entity", "Entidad de origen"),
}
ORIGIN_STATES: dict[str, Pair] = {
    "poolwise_auto": ("PoolWise, automatic", "PoolWise, automática"),
    "poolwise_manual": ("PoolWise, manual", "PoolWise, manual"),
    "external": ("External", "Externa"),
    "manual_log": ("Poured by hand", "Echada a mano"),
}
DOSE_STATE_STATES: dict[str, Pair] = {
    "idle": ("Idle", "En reposo"),
    "dosing": ("Dosing", "Dosificando"),
    "no_flow": ("Dosing without flow", "Dosificando sin caudal"),
}


def _dose_sensor(en: str, es: str) -> dict[str, Any]:
    return {
        "name": (f"{en} dose in progress", f"Dosis de {es} en curso"),
        "state": DOSE_STATE_STATES,
        "attributes": {
            "volume_ml": ("Volume dosed", "Volumen dosificado"),
            "target_ml": ("Target volume", "Volumen objetivo"),
            "started_at": ("Started at", "Inicio"),
            "origin": {"name": ("Origin", "Origen"), "state": ORIGIN_STATES},
            "mode": {"name": ("Mode", "Modo"), "state": MODE_STATES},
            "remaining_minutes": ("Minutes left", "Minutos restantes"),
            "last_dose": ("Last dose", "Última dosis"),
            "warning": ("Warning", "Aviso"),
        },
    }


ENTITIES["sensor"].update(
    {
        "water_surface": {"name": ("Water surface", "Superficie del agua")},
        "pool_volume": {
            "name": ("Pool volume", "Volumen de la piscina"),
            "attributes": {
                "source": {
                    "name": ("Source", "Origen"),
                    "state": {
                        "calculated": ("Calculated", "Calculado"),
                        "manual": ("Entered by hand", "Puesto a mano"),
                        "learned": ("Learned", "Aprendido"),
                    },
                },
                "calculated": ("Calculated", "Calculado"),
                "manual": ("Entered by hand", "Puesto a mano"),
                "learned": ("Learned", "Aprendido"),
                "inputs": ("Measures", "Medidas"),
            },
        },
        "mean_depth": {"name": ("Mean depth", "Profundidad media")},
        "turnover_time": {"name": ("Turnover time", "Tiempo de renovación")},
        "turnovers_today": {
            "name": ("Turnovers planned today", "Renovaciones previstas hoy"),
            "attributes": {
                "guaranteed_hours": ("Guaranteed hours", "Horas garantizadas"),
                "with_maximum_hours": (
                    "With the maximum hours",
                    "Con las horas máximas",
                ),
                "done_today": ("Done today", "Hechas hoy"),
                "pump_flow": ("Pump flow", "Caudal de la bomba"),
            },
        },
        "learned_volume": {
            "name": ("Learned volume", "Volumen aprendido"),
            "attributes": {
                "confidence": {
                    "name": ("Confidence", "Confianza"),
                    "state": {
                        "low": ("Low", "Baja"),
                        "medium": ("Medium", "Media"),
                        "high": ("High", "Alta"),
                    },
                },
                "samples": ("Samples", "Muestras"),
                "spread": ("Scatter", "Dispersión"),
                "configured": ("Configured volume", "Volumen configurado"),
                "deviation_percent": ("Deviation", "Desviación"),
                "accepted": ("In use", "En uso"),
            },
        },
        "acid_suggested_dose": {
            "name": ("Suggested acid dose", "Dosis de ácido sugerida"),
            "attributes": {
                "reason": {
                    "name": ("Why it is unknown", "Por qué no se conoce"),
                    "state": {
                        "no_volume": (
                            "The volume of the pool is not set",
                            "Falta el volumen de la piscina",
                        ),
                        "no_ph": ("There is no valid pH", "No hay un pH válido"),
                    },
                },
                "unit": ("Unit", "Unidad"),
                "add_now": ("Add now (half)", "Echar ahora (la mitad)"),
                "ph_from": ("pH now", "pH actual"),
                "ph_target": ("Target pH", "pH objetivo"),
                "ph_measured_at": ("pH measured at", "pH medido a las"),
                "volume_m3": ("Volume used", "Volumen usado"),
                "volume_source": ("Volume source", "Origen del volumen"),
                "total_alkalinity": (
                    "Total alkalinity used",
                    "Alcalinidad total usada",
                ),
                "total_alkalinity_assumed": (
                    "Alkalinity assumed",
                    "Alcalinidad supuesta",
                ),
                "total_alkalinity_measured_at": (
                    "Alkalinity measured at",
                    "Alcalinidad medida el",
                ),
                "cyanuric_acid": ("Cyanuric acid used", "Ácido cianúrico usado"),
                "cyanuric_acid_assumed": (
                    "Cyanuric acid assumed",
                    "Ácido cianúrico supuesto",
                ),
                "water_temperature": ("Water temperature", "Temperatura del agua"),
                "acid_type": ("Product", "Producto"),
                "concentration": ("Concentration", "Concentración"),
                "safety_note": ("Safety note", "Nota de seguridad"),
            },
        },
        "acid_dose": _dose_sensor("Acid", "ácido"),
        "chlorine_dose": _dose_sensor("Chlorine", "cloro"),
        "air_temperature": {
            "name": ("Air temperature", "Temperatura del aire"),
            "attributes": {
                **SOURCE_ATTRIBUTES,
                "condition": ("Weather", "Tiempo"),
            },
        },
        "irradiance": {
            "name": ("Solar irradiance", "Irradiancia solar"),
            "attributes": SOURCE_ATTRIBUTES,
        },
        "uv_index": {
            "name": ("UV index", "Índice UV"),
            "attributes": SOURCE_ATTRIBUTES,
        },
        "irradiation_today": {
            "name": ("Solar irradiation today", "Irradiación solar de hoy"),
            "attributes": {
                "day": ("Day", "Día"),
                "yesterday": ("Yesterday", "Ayer"),
            },
        },
        "forecast_24h": {
            "name": ("Forecast for 24 hours", "Previsión a 24 horas"),
            "attributes": {
                "max_temperature": ("Highest temperature", "Temperatura máxima"),
                "irradiation": ("Estimated irradiation", "Irradiación estimada"),
                "uv_max": ("Highest UV index", "Índice UV máximo"),
                "rain_probability": ("Chance of rain", "Probabilidad de lluvia"),
                "forecast_type": ("Forecast type", "Tipo de previsión"),
                "updated_at": ("Updated at", "Actualizada a las"),
                "condition": ("Weather now", "Tiempo ahora"),
            },
        },
        "evaporation": {"name": ("Estimated evaporation", "Evaporación estimada")},
    }
)
ENTITIES["button"].update(
    {
        "acid_dose_suggested": {
            "name": ("Dose suggested acid", "Echar ácido sugerido")
        },
        "chlorine_dose_suggested": {
            "name": ("Dose suggested chlorine", "Echar cloro sugerido")
        },
    }
)
ENTITIES["number"].update(
    {
        "reference_total_alkalinity": {
            "name": ("Total alkalinity (test)", "Alcalinidad total (análisis)")
        },
        "reference_cyanuric_acid": {
            "name": ("Cyanuric acid (test)", "Ácido cianúrico (análisis)")
        },
    }
)
ENTITIES["select"]["environment_mode"] = {
    "name": ("Weather in the forecast", "Meteorología en la previsión"),
    "state": {
        "off": ("Off", "Apagada"),
        "shadow": ("Shadow", "Sombra"),
        "active": ("Active", "Activa"),
    },
}

SERVICES["dose"] = {
    "name": ("Manual dose", "Dosis manual"),
    "description": (
        "Doses a product now, safely. If the filtration pump is stopped it starts a boost that covers the dose, the mixing time and a valid reading, and waits for the water to flow before dosing. It respects the interlock, the limits and the blocks, and it ends with an error if the dose cannot be given or is stopped. The response is measured after the mixing time and used for learning.",
        "Dosifica ahora un producto, de forma segura. Si la depuradora está parada arranca un Boost que cubre la dosis, la espera de mezcla y una lectura válida, y espera a que el agua circule antes de dosificar. Respeta el enclavamiento, los topes y los bloqueos, y termina con error si la dosis no se puede dar o se interrumpe. La respuesta se mide tras la espera de mezcla y se usa para aprender.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "product": PRODUCT_FIELD,
        "volume": (
            ("Volume", "Volumen"),
            (
                "Volume to dose, in mL. Not needed with the suggested dose.",
                "Volumen que se dosifica, en mL. No hace falta con la dosis sugerida.",
            ),
        ),
        "use_suggested": (
            ("Use the suggested dose", "Usar la dosis sugerida"),
            (
                "Dose what PoolWise suggests, cut to the maximum dose and to what is left of the daily limit.",
                "Dosifica lo que PoolWise sugiere, recortado a la dosis máxima y a lo que queda del tope diario.",
            ),
        ),
        "half": (
            ("Half of it", "La mitad"),
            (
                "With the suggested dose, give only half now (on by default).",
                "Con la dosis sugerida, echar solo la mitad ahora (activado por defecto).",
            ),
        ),
        "duration_min": (
            ("Duration", "Duración"),
            (
                "Minutes over which the volume is dosed. Empty: from the flow rate of the pump.",
                "Minutos en los que se reparte el volumen. Vacío: según el caudal de la bomba.",
            ),
        ),
    },
}
SERVICES["reference_reading"]["description"] = (
    "Enters readings taken with a test kit or a photometer. pH and ORP are compared with what the probes read with flow in the last 30 minutes: a deviation above the tolerance marks the probe as decalibrated. Total alkalinity and cyanuric acid are kept for the suggested acid dose.",
    "Introduce medidas hechas con un kit o un fotómetro. El pH y el ORP se comparan con lo que leen las sondas con caudal en los últimos 30 minutos: un desvío mayor que la tolerancia marca la sonda como descalibrada. La alcalinidad total y el ácido cianúrico se guardan para la dosis de ácido sugerida.",
)
SERVICES["reference_reading"]["fields"].update(
    {
        "total_alkalinity": (
            ("Total alkalinity", "Alcalinidad total"),
            ("In ppm of CaCO₃.", "En ppm de CaCO₃."),
        ),
        "cyanuric_acid": (
            ("Cyanuric acid", "Ácido cianúrico"),
            ("Stabiliser, in ppm.", "Estabilizante, en ppm."),
        ),
    }
)
SERVICES["log_manual_dose"] = {
    "name": ("Log a manual dose", "Apuntar una dosis manual"),
    "description": (
        "Logs a dose poured by hand into the pool. It counts towards today's total, shows in the charts and its response is measured like any other dose.",
        "Apunta una dosis echada a mano en la piscina. Cuenta en el total de hoy, aparece en las gráficas y su respuesta se mide como la de cualquier otra dosis.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "product": PRODUCT_FIELD,
        "volume": (
            ("Amount", "Cantidad"),
            (
                "What was poured, in mL (grams for a dry product).",
                "Lo que se ha echado, en mL (gramos si el producto es seco).",
            ),
        ),
        "time": (
            ("Time", "Hora"),
            ("When it was poured. Empty: now.", "Cuándo se echó. Vacío: ahora."),
        ),
    },
}
SERVICES["adjust_bottle"] = {
    "name": ("Adjust a bottle", "Ajustar una garrafa"),
    "description": (
        "Corrects what a bottle holds without touching the statistics or the learning. Give what has been used or what is left. To fit a new bottle use New bottle.",
        "Corrige lo que queda en una garrafa sin tocar las estadísticas ni el aprendizaje. Indica lo consumido o lo que queda. Para poner una garrafa nueva usa Garrafa nueva.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "product": PRODUCT_FIELD,
        "consumed": (
            ("Used", "Consumido"),
            (
                "Volume used of the bottle, in mL.",
                "Volumen consumido de la garrafa, en mL.",
            ),
        ),
        "remaining": (
            ("Left", "Restante"),
            (
                "Volume left in the bottle, in mL.",
                "Volumen que queda en la garrafa, en mL.",
            ),
        ),
    },
}

EXCEPTIONS.update(
    {
        "reference_empty": (
            "Give at least one reading: pH, ORP, free chlorine, total alkalinity or cyanuric acid.",
            "Indica al menos una medida: pH, ORP, cloro libre, alcalinidad total o ácido cianúrico.",
        ),
        "dose_pump_stopped": (
            "The filtration pump is not running and PoolWise has no pump switch to start it: nothing is dosed without flow.",
            "La depuradora no está en marcha y PoolWise no tiene un interruptor de bomba para arrancarla: no se dosifica sin caudal.",
        ),
        "dose_volume_required": (
            "Give a volume, or ask for the suggested dose.",
            "Indica un volumen, o pide la dosis sugerida.",
        ),
        "dose_no_suggestion": (
            "There is no suggested dose now: the reading is in range, or there is no valid reading.",
            "Ahora no hay dosis sugerida: la lectura está en rango, o no hay una lectura válida.",
        ),
        "dose_blocked": (
            "This product is blocked: its doses had no effect. Check it and press Resume.",
            "Este producto está bloqueado: sus dosis no hicieron efecto. Revísalo y pulsa Reanudar.",
        ),
        "dose_probe_not_trusted": (
            "The probe of this product is not trusted (decalibrated, low confidence or calibration overdue) or is being checked: no dose is worked out from its readings.",
            "La sonda de este producto no es fiable (descalibrada, confianza baja o recalibración vencida) o se está verificando: no se calcula ninguna dosis con sus lecturas.",
        ),
        "dose_no_flow": (
            "The water did not start flowing: the dose was not given.",
            "El agua no ha empezado a circular: no se ha dado la dosis.",
        ),
        "dose_interrupted": (
            "The filtration pump stopped during the dose: the interlock stopped it before it was complete.",
            "La depuradora se ha parado durante la dosis: el enclavamiento la ha interrumpido antes de completarse.",
        ),
        "dose_not_started": (
            "The dosing pump did not start: the dose was not given.",
            "La bomba dosificadora no ha arrancado: no se ha dado la dosis.",
        ),
        "time_in_future": (
            "The time of the dose cannot be in the future.",
            "La hora de la dosis no puede estar en el futuro.",
        ),
        "period_reversed": (
            "The end of the period is before its start.",
            "El final del periodo es anterior a su inicio.",
        ),
        "adjust_empty": (
            "Give what has been used or what is left.",
            "Indica lo consumido o lo que queda.",
        ),
    }
)

# --- Repairs: (title, description), and the steps of their fix flows --------
ISSUES: dict[str, dict[str, Any]] = {
    "pool_geometry_missing": {
        "title": (
            "{name}: tell PoolWise the size of the pool",
            "{name}: indica a PoolWise el tamaño de la piscina",
        ),
        "steps": {
            "pool": {
                "title": STEPS["pool"][0],
                "description": (
                    "PoolWise does not know the volume of the pool, so it cannot suggest doses. Enter its shape and measures (or the volume by hand). You can change them later in the Pool section of the options.",
                    "PoolWise no conoce el volumen de la piscina, así que no puede sugerir dosis. Indica su forma y sus medidas (o el volumen a mano). Puedes cambiarlas después en la sección Piscina de las opciones.",
                ),
                "fields": "pool",
            },
        },
        "abort": {
            "entry_missing": (
                "The PoolWise entry is not loaded.",
                "La entrada de PoolWise no está cargada.",
            ),
        },
    },
    "learned_volume_differs": {
        "title": (
            "{name}: the learned volume differs from the configured one",
            "{name}: el volumen aprendido no coincide con el configurado",
        ),
        "steps": {
            "choose": {
                "title": (
                    "Which volume is right?",
                    "¿Qué volumen es el correcto?",
                ),
                "description": (
                    "From the response of the pH to the acid doses PoolWise works out a volume of {learned} m³, while {configured} m³ is configured. If the total alkalinity entered is right, the learned volume is usually the better one. You can use it from now on, or keep the configured one (PoolWise will only ask again if the learned volume moves a good deal).",
                    "Por la respuesta del pH a las dosis de ácido, PoolWise calcula un volumen de {learned} m³, y hay configurados {configured} m³. Si la alcalinidad total introducida es correcta, el volumen aprendido suele ser el bueno. Puedes usarlo a partir de ahora, o mantener el configurado (PoolWise solo volverá a preguntar si el volumen aprendido cambia bastante).",
                ),
                "data": {
                    "action": (
                        ("What to do", "Qué hacer"),
                        (
                            "The configured measures are not changed either way.",
                            "Las medidas configuradas no se cambian en ningún caso.",
                        ),
                    ),
                },
            },
        },
        "abort": {
            "entry_missing": (
                "The PoolWise entry is not loaded.",
                "La entrada de PoolWise no está cargada.",
            ),
        },
    },
}

# --- 0.7.1: products by their data, bottles in kg, the learned dose ratio ----
STEPS["bottles"] = (
    ("Products and bottles", "Productos y garrafas"),
    (
        "What is in each bottle and how big it is. Choosing a type of product fills its fields with typical values, which you can change: use the ones on the label or the data sheet of your product. Nothing here is fixed.",
        "Qué hay en cada garrafa y de qué tamaño es. Al elegir un tipo de producto se rellenan sus campos con valores típicos, que puedes cambiar: pon los de la etiqueta o la ficha técnica de tu producto. Nada de esto es fijo.",
    ),
)
STEPS["learning"] = (
    ("Dose ratio and learning", "Ratio de dosis y aprendizaje"),
    (
        "How PoolWise learns the product this pool really needs, how carefully it uses it, and the free chlorine target of the suggested chlorine dose. See docs/chemistry.md.",
        "Cómo aprende PoolWise el producto que de verdad necesita esta piscina, con cuánta prudencia lo usa, y el objetivo de cloro libre de la dosis de cloro sugerida. Consulta docs/chemistry.md.",
    ),
)
MENU_STEPS = (
    *MENU_STEPS[: MENU_STEPS.index("probes")],
    "learning",
    *MENU_STEPS[MENU_STEPS.index("probes") :],
)
EXTRA_OPTIONS_STEPS["product_defaults"] = {
    "title": ("Replace the values you edited?", "¿Sustituir los valores que editaste?"),
    "description": (
        "You have chosen another type of product, and some of its fields hold values you had changed by hand. The fields you had not touched are filled with the typical values of the new type either way; you will see everything before it is saved.",
        "Has elegido otro tipo de producto, y algunos de sus campos tienen valores que habías cambiado a mano. Los campos que no habías tocado se rellenan en cualquier caso con los valores típicos del tipo nuevo; lo verás todo antes de guardar.",
    ),
    "data": {
        "load_defaults": (
            ("Replace my values too", "Sustituir también mis valores"),
            (
                "On: every field of the product takes the typical value of the new type. Off: the values you edited stay.",
                "Activado: todos los campos del producto toman el valor típico del tipo nuevo. Desactivado: se conservan los valores que editaste.",
            ),
        ),
    },
}
ERRORS["product_defaults_loaded"] = (
    "The typical values of the product chosen have been loaded. Check them against the label or the data sheet and submit again to save.",
    "Se han cargado los valores típicos del producto elegido. Compruébalos con la etiqueta o la ficha técnica y envía de nuevo para guardar.",
)
FIELDS.update(
    {
        "acid_type": (
            ("pH-minus product", "Producto para bajar el pH"),
            (
                "Commercial pH reducer (a liquid sold as «pH minus», described by the dosing rule on its label), hydrochloric (muriatic) acid, sulfuric acid, or dry sodium bisulfate (dosed in grams, by hand). Changing it loads the typical values of the type in the fields below.",
                "Reductor de pH comercial (un líquido vendido como «pH minus», descrito por la regla de dosis de su etiqueta), ácido clorhídrico (salfumán), ácido sulfúrico o bisulfato sódico seco (se dosifica en gramos, a mano). Al cambiarlo se cargan los valores típicos del tipo en los campos de abajo.",
            ),
        ),
        "acid_concentration": (
            ("Acid concentration", "Concentración del ácido"),
            (
                "% by weight, from the label or the safety data sheet (typical: 33 % hydrochloric, 38 % sulfuric, 93 % bisulfate). Not used for a commercial pH reducer, which goes by its dosing rule.",
                "% en peso, de la etiqueta o de la ficha de seguridad (típico: 33 % clorhídrico, 38 % sulfúrico, 93 % bisulfato). No se usa con un reductor de pH comercial, que va por su regla de dosis.",
            ),
        ),
        "acid_density": (
            (
                "Density of the pH-minus product",
                "Densidad del producto para bajar el pH",
            ),
            (
                "In g/mL, from the technical or safety data sheet (typical: 1.10 a commercial pH reducer, 1.16 hydrochloric acid at 33 %, 1.29 sulfuric at 38 %). It converts a bottle sold by weight into litres. Empty: the typical one.",
                "En g/mL, de la ficha técnica o de seguridad (típico: 1,10 un reductor de pH comercial, 1,16 clorhídrico al 33 %, 1,29 sulfúrico al 38 %). Convierte una garrafa vendida por peso en litros. Vacío: la típica.",
            ),
        ),
        "acid_rule_volume": (
            ("Dosing rule: litres of product", "Regla de dosis: litros de producto"),
            (
                "Only for a commercial pH reducer. The label or the data sheet gives a rule like «X L lower the pH by Y in Z m³»: this is X (typical: 3.25 L).",
                "Solo para un reductor de pH comercial. La etiqueta o la ficha técnica da una regla del tipo «X L bajan el pH Y unidades en Z m³»: esto es X (típico: 3,25 L).",
            ),
        ),
        "acid_rule_ph": (
            ("Dosing rule: pH it lowers", "Regla de dosis: pH que baja"),
            (
                "The Y of the rule: the pH units that amount lowers (typical: 0.2).",
                "La Y de la regla: las unidades de pH que baja esa cantidad (típico: 0,2).",
            ),
        ),
        "acid_rule_water": (
            ("Dosing rule: volume of water", "Regla de dosis: volumen de agua"),
            (
                "The Z of the rule: the m³ of water it is given for (typical: 100 m³).",
                "La Z de la regla: los m³ de agua para los que se da (típico: 100 m³).",
            ),
        ),
        "acid_capacity": (
            ("Size of the pH-minus bottle", "Tamaño de la garrafa de reductor de pH"),
            (
                "What a full bottle holds, as its label says: carboys are usually sold by weight (23 kg). Choose the unit below.",
                "Lo que contiene una garrafa llena, según su etiqueta: las garrafas suelen venderse por peso (23 kg). Elige la unidad debajo.",
            ),
        ),
        "acid_capacity_unit": (
            ("Unit of that size", "Unidad de ese tamaño"),
            (
                "kg or L, as on the label. Kilograms are converted to litres with the density of the product (23 kg at 1.10 g/mL are 20.9 L).",
                "kg o L, como en la etiqueta. Los kilos se pasan a litros con la densidad del producto (23 kg a 1,10 g/mL son 20,9 L).",
            ),
        ),
        "chlorine_type": (
            ("Chlorine product", "Producto de cloro"),
            (
                "Liquid sodium hypochlorite (the usual one for a dosing pump), or a dry one dosed by hand in grams: calcium hypochlorite, trichlor or dichlor. Changing it loads the typical values of the type in the fields below.",
                "Hipoclorito sódico líquido (el habitual con bomba dosificadora), o uno seco que se dosifica a mano en gramos: hipoclorito cálcico, tricloro o dicloro. Al cambiarlo se cargan los valores típicos del tipo en los campos de abajo.",
            ),
        ),
        "chlorine_concentration": (
            ("Available chlorine", "Cloro activo"),
            (
                "% of available (active) chlorine, from the label or the data sheet (typical: 13 % liquid hypochlorite, 65 % calcium hypochlorite, 90 % trichlor, 56 % dichlor). Empty: the typical one.",
                "% de cloro activo (disponible), de la etiqueta o de la ficha técnica (típico: 13 % hipoclorito líquido, 65 % hipoclorito cálcico, 90 % tricloro, 56 % dicloro). Vacío: el típico.",
            ),
        ),
        "chlorine_density": (
            ("Density of the chlorine product", "Densidad del producto de cloro"),
            (
                "In g/mL, from the technical or safety data sheet (typical: 1.20 for sodium hypochlorite at 13 %). It converts a bottle sold by weight into litres. Not used for a dry product.",
                "En g/mL, de la ficha técnica o de seguridad (típico: 1,20 para hipoclorito sódico al 13 %). Convierte una garrafa vendida por peso en litros. No se usa con un producto seco.",
            ),
        ),
        "chlorine_capacity": (
            ("Size of the chlorine bottle", "Tamaño de la garrafa de cloro"),
            (
                "What a full bottle holds, as its label says: carboys are usually sold by weight (23 kg). Choose the unit below.",
                "Lo que contiene una garrafa llena, según su etiqueta: las garrafas suelen venderse por peso (23 kg). Elige la unidad debajo.",
            ),
        ),
        "chlorine_capacity_unit": (
            ("Unit of that size", "Unidad de ese tamaño"),
            (
                "kg or L, as on the label. Kilograms are converted to litres with the density of the product (23 kg at 1.20 g/mL are 19.2 L).",
                "kg o L, como en la etiqueta. Los kilos se pasan a litros con la densidad del producto (23 kg a 1,20 g/mL son 19,2 L).",
            ),
        ),
        "acid_initial_consumed": (
            ("pH-minus product already used", "Reductor de pH ya consumido"),
            (
                "What has already been dosed from the bottle fitted now, in mL.",
                "Lo que ya se ha dosificado de la garrafa puesta ahora, en mL.",
            ),
        ),
        "chlorine_initial_consumed": (
            ("Chlorine already used", "Cloro ya consumido"),
            (
                "What has already been dosed from the bottle fitted now, in mL.",
                "Lo que ya se ha dosificado de la garrafa puesta ahora, en mL.",
            ),
        ),
        "dose_fraction": (
            ("Share of the calculated dose", "Fracción de la dosis calculada"),
            (
                "In automatic, each correction gives this share of the dose worked out and leaves the rest for the next one, once the effect has been measured. Lower is slower and safer. The maximum dose, the daily limit and the interlock always apply.",
                "En automático, cada corrección da esta fracción de la dosis calculada y deja el resto para la siguiente, una vez medido el efecto. Más baja es más lenta y más segura. La dosis máxima, el tope diario y el enclavamiento se aplican siempre.",
            ),
        ),
        "response_memory_days": (
            ("Memory of the learned ratio", "Memoria del ratio aprendido"),
            (
                "A dose this many days old weighs about a third of a new one. The alkalinity falls as acid is added, so recent doses must count more. Shorter follows changes faster; longer is steadier.",
                "Una dosis de esta antigüedad pesa más o menos un tercio que una nueva. La alcalinidad baja al añadir ácido, así que las dosis recientes deben contar más. Más corto sigue antes los cambios; más largo es más estable.",
            ),
        ),
        "response_max_deviation": (
            (
                "Largest difference used without asking",
                "Mayor diferencia que se usa sin preguntar",
            ),
            (
                "If the product needed that was learned is further than this from what the configuration says, PoolWise warns (a repair) and keeps the configured ratio in automatic until you accept the learned one.",
                "Si el producto necesario aprendido se aleja más que esto de lo que dice la configuración, PoolWise avisa (una reparación) y sigue con el ratio configurado en automático hasta que aceptes el aprendido.",
            ),
        ),
        "ph_natural_drift": (
            ("Natural drift of the pH", "Deriva natural del pH"),
            (
                "What the pH rises in a day by itself (carbon dioxide leaving the water, a salt cell, fill water). It is the starting value: PoolWise learns the real one from the days without acid and shows it in the acid response sensor.",
                "Lo que sube el pH en un día por sí solo (dióxido de carbono que sale del agua, clorador salino, agua de relleno). Es el valor de partida: PoolWise aprende el real en los días sin ácido y lo muestra en el sensor de respuesta al ácido.",
            ),
        ),
        "chlorine_ph_effect": (
            ("pH rise per litre of chlorine", "Subida de pH por litro de cloro"),
            (
                "Liquid chlorine is alkaline: it is taken out before learning from an acid dose. Starting value (0.02 pH per litre in a mid-size pool); PoolWise learns the real one from the days with chlorine and no acid.",
                "El cloro líquido es alcalino: se descuenta antes de aprender de una dosis de ácido. Valor de partida (0,02 de pH por litro en una piscina mediana); PoolWise aprende el real en los días con cloro y sin ácido.",
            ),
        ),
        "acid_dose_factor": (
            (
                "Accepted strength factor of the pH-minus product",
                "Factor de fuerza aceptado del reductor de pH",
            ),
            (
                "1 means the product acts in this pool exactly as its data say. «Accept the learned ratio» writes here what the pool taught (0.8: the pool needs 25 % more product). Set it back to 1 to go by the data of the product alone.",
                "1 significa que el producto actúa en esta piscina tal como dicen sus datos. «Aceptar el ratio aprendido» escribe aquí lo que ha enseñado la piscina (0,8: la piscina necesita un 25 % más de producto). Vuelve a 1 para guiarte solo por los datos del producto.",
            ),
        ),
        "chlorine_dose_factor": (
            (
                "Accepted strength factor of the chlorine",
                "Factor de fuerza aceptado del cloro",
            ),
            (
                "The same for the chlorine: learned from reference readings of free chlorine before and after a dose. 1: as the label says.",
                "Lo mismo para el cloro: se aprende con lecturas de referencia de cloro libre antes y después de una dosis. 1: como dice la etiqueta.",
            ),
        ),
        "free_chlorine_target": (
            ("Free chlorine target", "Objetivo de cloro libre"),
            (
                "What the suggested chlorine dose aims for, in ppm (mg/L).",
                "A lo que apunta la dosis de cloro sugerida, en ppm (mg/L).",
            ),
        ),
        "free_chlorine_max_age": (
            (
                "Longest age of a free chlorine reading",
                "Antigüedad máxima de una medida de cloro libre",
            ),
            (
                "A reference reading of free chlorine older than this is not used for the suggested chlorine dose.",
                "Una medida de referencia de cloro libre más antigua que esto no se usa para la dosis de cloro sugerida.",
            ),
        ),
    }
)
SELECTORS["acid_type"] = {
    "ph_reducer": (
        "Commercial pH reducer (liquid)",
        "Reductor de pH comercial (líquido)",
    ),
    "hydrochloric": ("Hydrochloric (muriatic) acid", "Ácido clorhídrico (salfumán)"),
    "sulfuric": ("Sulfuric acid", "Ácido sulfúrico"),
    "sodium_bisulfate": ("Sodium bisulfate (dry)", "Bisulfato sódico (seco)"),
}
SELECTORS.update(
    {
        "chlorine_type": {
            "sodium_hypochlorite": (
                "Sodium hypochlorite (liquid)",
                "Hipoclorito sódico (líquido)",
            ),
            "calcium_hypochlorite": (
                "Calcium hypochlorite (dry)",
                "Hipoclorito cálcico (seco)",
            ),
            "trichlor": ("Trichlor (dry)", "Tricloro (seco)"),
            "dichlor": ("Dichlor (dry)", "Dicloro (seco)"),
        },
        "capacity_unit": {"kg": ("kg", "kg"), "l": ("L", "L")},
        "amount_unit": {"ml": ("mL", "mL"), "l": ("L", "L"), "kg": ("kg", "kg")},
        "unconfirmed_doses": {
            "refund": ("Give them back to the bottle", "Devolverlas a la garrafa"),
            "keep": ("Keep them counted", "Dejarlas contadas"),
        },
        "learned_ratio_action": {
            "accept": ("Use the learned ratio", "Usar el ratio aprendido"),
            "ignore": ("Keep the configured ratio", "Mantener el ratio configurado"),
        },
    }
)

LEARNING_STATES: dict[str, Pair] = {
    "off": ("Off", "Apagado"),
    "shadow": ("Shadow", "Sombra"),
    "active": ("Active", "Activo"),
}
CONFIDENCE_ATTRIBUTE: dict[str, Any] = {
    "name": ("Confidence", "Confianza"),
    "state": {
        "low": ("Low", "Baja"),
        "medium": ("Medium", "Media"),
        "high": ("High", "Alta"),
    },
}
IN_USE_ATTRIBUTE: dict[str, Any] = {
    "name": ("Ratio in use", "Ratio en uso"),
    "state": {
        "learned": ("Learned", "Aprendido"),
        "configured": ("Configured", "Configurado"),
    },
}
ENTITIES["select"]["dose_learning_mode"] = {
    "name": ("Dose ratio learning", "Aprendizaje del ratio de dosis"),
    "state": LEARNING_STATES,
}
ENTITIES["button"].update(
    {
        "acid_accept_ratio": {
            "name": (
                "Accept the learned acid ratio",
                "Aceptar el ratio de ácido aprendido",
            )
        },
        "chlorine_accept_ratio": {
            "name": (
                "Accept the learned chlorine ratio",
                "Aceptar el ratio de cloro aprendido",
            )
        },
    }
)
ENTITIES["sensor"]["acid_response"] = {
    "name": ("Acid response", "Respuesta al ácido"),
    "attributes": {
        "ml_per_tenth": ("Learned: mL per 0.1 pH", "Aprendido: mL por 0,1 de pH"),
        "configured_ml_per_tenth": (
            "Configured: mL per 0.1 pH",
            "Configurado: mL por 0,1 de pH",
        ),
        "ml_per_tenth_now": (
            "In use now: mL per 0.1 pH",
            "En uso ahora: mL por 0,1 de pH",
        ),
        "at_ph": ("At pH", "Con pH"),
        "at_temperature": ("At water temperature", "Con el agua a"),
        "effectiveness": ("Learned effectiveness", "Efectividad aprendida"),
        "configured_effectiveness": (
            "Configured effectiveness",
            "Efectividad configurada",
        ),
        "uncertainty_percent": ("Uncertainty", "Incertidumbre"),
        "confidence": CONFIDENCE_ATTRIBUTE,
        "samples": ("Samples", "Muestras"),
        "effective_samples": ("Samples by weight", "Muestras por peso"),
        "deviation_percent": (
            "Difference from the configured",
            "Diferencia con el configurado",
        ),
        "max_deviation_percent": ("Largest difference allowed", "Diferencia máxima"),
        "in_use": IN_USE_ATTRIBUTE,
        "reason": ("Reason", "Motivo"),
        "learning_mode": {
            "name": ("Learning", "Aprendizaje"),
            "state": LEARNING_STATES,
        },
        "per_dose_effectiveness": ("From single doses", "Por dosis sueltas"),
        "daily_effectiveness": ("From daily balances", "Por balances diarios"),
        "natural_drift": ("Natural pH drift per day", "Deriva natural del pH al día"),
        "natural_drift_samples": ("Drift samples", "Muestras de deriva"),
        "chlorine_ph_effect": (
            "pH rise per litre of chlorine",
            "Subida de pH por litro de cloro",
        ),
        "chlorine_ph_effect_samples": (
            "Chlorine effect samples",
            "Muestras del efecto del cloro",
        ),
        "sudden_change": ("Sudden change", "Cambio brusco"),
        "implied_volume": (
            "Volume it would imply",
            "Volumen que implicaría",
        ),
        "implied_total_alkalinity": (
            "Alkalinity it would imply",
            "Alcalinidad que implicaría",
        ),
        "implied_strength": (
            "Strength it would imply",
            "Fuerza que implicaría",
        ),
    },
}
ENTITIES["sensor"]["chlorine_response"] = {
    "name": ("Chlorine response", "Respuesta al cloro"),
    "attributes": {
        "ml_per_10mv": ("Learned: mL per 10 mV", "Aprendido: mL por 10 mV"),
        "configured_ml_per_10mv": (
            "Configured: mL per 10 mV",
            "Configurado: mL por 10 mV",
        ),
        "at_ph": ("At pH", "Con pH"),
        "confidence": CONFIDENCE_ATTRIBUTE,
        "samples": ("Samples", "Muestras"),
        "effective_samples": ("Samples by weight", "Muestras por peso"),
        "sudden_change": ("Sudden change", "Cambio brusco"),
        "ppm_per_100ml": ("Learned: ppm per 100 mL", "Aprendido: ppm por 100 mL"),
        "configured_ppm_per_100ml": (
            "Configured: ppm per 100 mL",
            "Configurado: ppm por 100 mL",
        ),
        "ppm_confidence": {
            "name": ("Confidence of the ppm", "Confianza de los ppm"),
            "state": CONFIDENCE_ATTRIBUTE["state"],
        },
        "ppm_samples": ("Free chlorine samples", "Muestras de cloro libre"),
        "deviation_percent": (
            "Difference from the configured",
            "Diferencia con el configurado",
        ),
        "in_use": IN_USE_ATTRIBUTE,
        "reason": ("Reason", "Motivo"),
        "learning_mode": {
            "name": ("Learning", "Aprendizaje"),
            "state": LEARNING_STATES,
        },
    },
}
ENTITIES["sensor"]["chlorine_suggested_dose"] = {
    "name": ("Suggested chlorine dose", "Dosis de cloro sugerida"),
    "attributes": {
        "reason": {
            "name": ("Reason", "Motivo"),
            "state": {
                "no_volume": (
                    "The pool volume is not known",
                    "No se conoce el volumen",
                ),
                "no_free_chlorine": (
                    "No recent free chlorine reading",
                    "Sin medida reciente de cloro libre",
                ),
            },
        },
        "unit": ("Unit", "Unidad"),
        "add_now": ("Add now (half)", "Añadir ahora (la mitad)"),
        "free_chlorine": ("Free chlorine", "Cloro libre"),
        "free_chlorine_target": ("Free chlorine target", "Objetivo de cloro libre"),
        "free_chlorine_measured_at": ("Measured at", "Medido a las"),
        "free_chlorine_source": {
            "name": ("Source of the free chlorine", "Origen del cloro libre"),
            "state": {
                "reference": ("Reference reading", "Medida de referencia"),
                "probe": ("Chlorine probe", "Sonda de cloro"),
            },
        },
        "volume_m3": ("Pool volume", "Volumen de la piscina"),
        "volume_source": ("Source of the volume", "Origen del volumen"),
        "chlorine_type": ("Product", "Producto"),
        "concentration": (
            "Available chlorine on the label",
            "Cloro activo de la etiqueta",
        ),
        "concentration_now": (
            "Available chlorine estimated now",
            "Cloro activo estimado ahora",
        ),
        "manufactured_on": ("Manufactured on", "Fabricado el"),
        "ratio": IN_USE_ATTRIBUTE,
        "warnings": ("Warnings", "Avisos"),
        "safety_note": ("Safety note", "Nota de seguridad"),
    },
}
for _product in ("acid", "chlorine"):
    ENTITIES["sensor"][f"{_product}_remaining"]["attributes"] = {
        "capacity_ml": ("Capacity (mL)", "Capacidad (mL)"),
        "capacity_kg": ("Capacity (kg)", "Capacidad (kg)"),
        "remaining_kg": ("Remaining (kg)", "Restante (kg)"),
        "density": ("Density", "Densidad"),
        "unconfirmed_ml": ("Counted without effect", "Contado sin efecto"),
        "unconfirmed_doses": ("Unconfirmed doses", "Dosis sin confirmar"),
        "manufactured_on": ("Manufactured on", "Fabricado el"),
        "concentration": (
            "Available chlorine on the label",
            "Cloro activo de la etiqueta",
        ),
        "concentration_now": (
            "Available chlorine estimated now",
            "Cloro activo estimado ahora",
        ),
        "flow_rate": ("Usual flow rate", "Caudal habitual"),
        "flow_rate_max": ("Highest flow rate", "Caudal máximo"),
        "counter_jumps": ("Counter jumps", "Saltos del contador"),
        "replaced_on": ("Replaced on", "Cambiada el"),
    }

UNIT_FIELD: tuple[Pair, Pair] = (
    ("Unit", "Unidad"),
    (
        "Unit of the amounts: mL (default), L or kg. Kilograms are converted with the density of the product.",
        "Unidad de las cantidades: mL (por defecto), L o kg. Los kilos se convierten con la densidad del producto.",
    ),
)
SERVICES["new_bottle"]["fields"].update(
    {
        "consumed": (
            ("Already used", "Ya consumido"),
            (
                "Amount already used of the bottle (0 for a full one), in the unit below.",
                "Cantidad ya consumida de la garrafa (0 si está llena), en la unidad de abajo.",
            ),
        ),
        "unit": UNIT_FIELD,
        "manufactured": (
            ("Date of manufacture", "Fecha de fabricación"),
            (
                "Optional, from the label. Sodium hypochlorite loses strength with age: with this date PoolWise estimates what is left of it for the suggested chlorine dose (an approximation).",
                "Opcional, de la etiqueta. El hipoclorito sódico pierde fuerza con el tiempo: con esta fecha PoolWise estima cuánta le queda para la dosis de cloro sugerida (una aproximación).",
            ),
        ),
    }
)
SERVICES["adjust_bottle"]["description"] = (
    "Corrects what a bottle holds without touching the statistics or the learning. Give what has been used or what is left, in mL, L or kg. It also settles the doses that were counted but had no effect (maybe the pump turned without taking liquid): give them back to the bottle or keep them counted. To fit a new bottle use New bottle.",
    "Corrige lo que queda en una garrafa sin tocar las estadísticas ni el aprendizaje. Indica lo consumido o lo que queda, en mL, L o kg. También resuelve las dosis contadas que no hicieron efecto (quizá la bomba giró sin aspirar líquido): devuélvelas a la garrafa o déjalas contadas. Para poner una garrafa nueva usa Garrafa nueva.",
)
SERVICES["adjust_bottle"]["fields"].update(
    {
        "consumed": (
            ("Used", "Consumido"),
            (
                "Amount used of the bottle, in the unit below.",
                "Cantidad consumida de la garrafa, en la unidad de abajo.",
            ),
        ),
        "remaining": (
            ("Left", "Restante"),
            (
                "Amount left in the bottle, in the unit below.",
                "Cantidad que queda en la garrafa, en la unidad de abajo.",
            ),
        ),
        "unit": UNIT_FIELD,
        "unconfirmed": (
            ("Doses without effect", "Dosis sin efecto"),
            (
                "What to do with the doses marked as unconfirmed (see the attributes of the Remaining sensor): give their volume back to the bottle, or keep it counted. Empty: they stay unconfirmed.",
                "Qué hacer con las dosis marcadas como sin confirmar (mira los atributos del sensor Restante): devolver su volumen a la garrafa, o dejarlo contado. Vacío: siguen sin confirmar.",
            ),
        ),
    }
)
EXCEPTIONS.update(
    {
        "adjust_empty": (
            "Give what has been used, what is left, or what to do with the unconfirmed doses.",
            "Indica lo consumido, lo que queda, o qué hacer con las dosis sin confirmar.",
        ),
        "accept_ratio_nothing": (
            "Nothing has been learned yet: there is no ratio to accept.",
            "Todavía no se ha aprendido nada: no hay ratio que aceptar.",
        ),
        "accept_ratio_confirm": (
            "The learned ratio means {percent} % product per correction compared with the configuration. Press again within a minute to write it to the options.",
            "El ratio aprendido supone un {percent} % de producto por corrección respecto a la configuración. Pulsa otra vez antes de un minuto para escribirlo en las opciones.",
        ),
    }
)
ISSUES["acid_product_unconfirmed"] = {
    "title": (
        "{name}: confirm the pH-minus product",
        "{name}: confirma el producto para bajar el pH",
    ),
    "steps": {
        "product": {
            "title": (
                "Which product lowers the pH here?",
                "¿Qué producto baja el pH aquí?",
            ),
            "description": (
                "PoolWise is working with hydrochloric acid at 33 %, the product it came with, and nobody has confirmed it. A commercial liquid pH reducer is about five times weaker: with the wrong product the suggested acid dose comes out far too small. Choose what is in the bottle. The typical values of the type are loaded, and you can enter the ones on your label (density, dosing rule, bottle size in kg) in Options, Products and bottles.",
                "PoolWise está trabajando con ácido clorhídrico al 33 %, el producto con el que venía, y nadie lo ha confirmado. Un reductor de pH líquido comercial es unas cinco veces más débil: con el producto equivocado la dosis de ácido sugerida sale demasiado corta. Elige lo que hay en la garrafa. Se cargan los valores típicos del tipo, y puedes poner los de tu etiqueta (densidad, regla de dosis, tamaño de la garrafa en kg) en Opciones, Productos y garrafas.",
            ),
            "data": {
                "acid_type": (
                    ("pH-minus product", "Producto para bajar el pH"),
                    (
                        "Nothing else is changed.",
                        "No se cambia nada más.",
                    ),
                ),
            },
        },
    },
    "abort": {
        "entry_missing": (
            "The PoolWise entry is not loaded.",
            "La entrada de PoolWise no está cargada.",
        ),
    },
}
ISSUES["learned_ratio_differs"] = {
    "title": (
        "{name}: the learned {product} ratio is far from the configured one",
        "{name}: el ratio de {product} aprendido se aleja del configurado",
    ),
    "steps": {
        "choose": {
            "title": ("Which ratio is right?", "¿Qué ratio es el correcto?"),
            "description": (
                "From the response of the water to the doses, this pool needs a different amount of product per correction than the configuration says, and the difference is beyond the limit you set. Until you decide, the automatic dosing keeps the configured ratio. Possible causes: a bottle of another product, a wrong volume or alkalinity, or a pump that does not take all the liquid. Accepting writes the learned ratio to the options as the new configured value.",
                "Por la respuesta del agua a las dosis, esta piscina necesita una cantidad de producto por corrección distinta de la que dice la configuración, y la diferencia supera el límite que pusiste. Hasta que decidas, la dosificación automática sigue con el ratio configurado. Causas posibles: una garrafa de otro producto, un volumen o una alcalinidad equivocados, o una bomba que no aspira todo el líquido. Al aceptar, el ratio aprendido se escribe en las opciones como nuevo valor configurado.",
            ),
            "data": {
                "action": (
                    ("What to do", "Qué hacer"),
                    (
                        "If you keep the configured one, PoolWise only asks again if the learned ratio moves a good deal.",
                        "Si mantienes el configurado, PoolWise solo vuelve a preguntar si el ratio aprendido cambia bastante.",
                    ),
                ),
            },
        },
    },
    "abort": {
        "entry_missing": (
            "The PoolWise entry is not loaded.",
            "La entrada de PoolWise no está cargada.",
        ),
    },
}


# --- 0.8.0: cooperative mode, good practice, filter, chlorine by hand -------
STEPS.update(
    {
        "coordination": (
            (
                "Energy coordination (SolarSplit)",
                "Coordinación energética (SolarSplit)",
            ),
            (
                "PoolWise and SolarSplit find each other on their own. With Cooperative mode on in both, SolarSplit is the only one that switches the filtration pump: PoolWise tells it the hours the water needs and asks for runs and holds (boost, doses, frost). With it off, or without SolarSplit, PoolWise works as it always has. See docs/solarsplit.md.",
                "PoolWise y SolarSplit se encuentran solas. Con el Modo cooperativo activado en las dos, SolarSplit es la única que conmuta la depuradora: PoolWise le dice las horas que necesita el agua y le pide marchas y retenciones (Boost, dosis, antiheladas). Con él apagado, o sin SolarSplit, PoolWise funciona como siempre. Mira docs/solarsplit.md.",
            ),
        ),
        "care": (
            ("Good practice", "Buenas prácticas"),
            (
                "Minimum circulation, frost protection, rain, reminders, safe to swim and doses checked by weight.",
                "Recirculación mínima, antiheladas, lluvia, recordatorios, apta para el baño y dosis verificadas por peso.",
            ),
        ),
        "filter": (
            ("Filter and pump power", "Filtro y consumo de la bomba"),
            (
                "When to clean the filter, and how to tell a clogged filter or a pump that moves no water from the power it draws. All of it is optional.",
                "Cuándo limpiar el filtro, y cómo detectar un filtro obstruido o una bomba que no mueve agua por la potencia que consume. Todo es opcional.",
            ),
        ),
        "manual_products": (
            ("Chlorine added by hand", "Cloro añadido a mano"),
            (
                "The tablets and the granular chlorine you keep at home. PoolWise suggests when to use them and how much, and never doses them itself.",
                "Las pastillas y el cloro granulado que tienes en casa. PoolWise sugiere cuándo usarlos y cuánto, y nunca los dosifica por sí misma.",
            ),
        ),
    }
)
MENU_STEPS = (
    *MENU_STEPS[:-1],
    "coordination",
    "care",
    "filter",
    "manual_products",
    MENU_STEPS[-1],
)

FIELDS.update(
    {
        "cooperative_mode": (
            ("Cooperative mode", "Modo cooperativo"),
            (
                "Off by default. On here and in SolarSplit: SolarSplit switches the pump and PoolWise asks it for what the water needs; PoolWise no longer touches the Manage switch. The interlock of the dosing pumps does not change.",
                "Apagado por defecto. Activado aquí y en SolarSplit: SolarSplit conmuta la bomba y PoolWise le pide lo que necesita el agua; PoolWise ya no toca el interruptor Gestionar. El enclavamiento de las dosificadoras no cambia.",
            ),
        ),
        "hold_max": (
            ("Longest hold for a dose", "Retención máxima por dosis"),
            (
                "Minutes PoolWise may ask SolarSplit not to stop the pump for one dose (dose, mixing wait and check reading). Keep it at or below the limit set for the load in SolarSplit. Default 60.",
                "Minutos que PoolWise puede pedir a SolarSplit que no pare la bomba por una dosis (dosis, espera de mezcla y lectura de comprobación). Déjalo igual o por debajo del límite de la carga en SolarSplit. Por defecto 60.",
            ),
        ),
        "reading_request_hours": (
            ("Ask for a reading after", "Pedir una lectura tras"),
            (
                "Cooperative mode: with the pump stopped and no valid pH or ORP reading for this many hours, PoolWise asks for a short run to read them. 0: never. Default 12.",
                "Modo cooperativo: con la bomba parada y sin una lectura válida de pH u ORP durante estas horas, PoolWise pide una marcha corta para leerlos. 0: nunca. Por defecto 12.",
            ),
        ),
        "chlorine_evening": (
            ("Chlorine at dusk", "Cloro al atardecer"),
            (
                "Cooperative mode: the automatic chlorine waits for the sun to go down, when it is no longer burnt off, unless the water is very bad or the energy policy is Saving. On by default.",
                "Modo cooperativo: el cloro automático espera a que se ponga el sol, cuando ya no se consume, salvo que el agua esté muy mal o la política energética sea Ahorro. Activado por defecto.",
            ),
        ),
        "very_bad_ph": (
            ("Very bad water: pH above", "Agua muy mal: pH por encima de"),
            (
                "Above this pH the water counts as very bad for the energy policy. Default 7.8.",
                "Por encima de este pH el agua cuenta como muy mal para la política energética. Por defecto 7,8.",
            ),
        ),
        "very_bad_orp": (
            ("Very bad water: ORP below", "Agua muy mal: ORP por debajo de"),
            (
                "Below this ORP the water counts as very bad. Empty: the low end of the ORP range.",
                "Por debajo de este ORP el agua cuenta como muy mal. Vacío: el mínimo del rango de ORP.",
            ),
        ),
        "min_turnovers": (
            ("Minimum turnovers a day", "Renovaciones mínimas al día"),
            (
                "With the pump flow set in Pool, the guaranteed hours never go below this many full turnovers of the water (volume ÷ flow), whatever the temperature rule says. 0: no floor. Default 1.",
                "Con el caudal de la bomba indicado en Piscina, las horas garantizadas nunca bajan de estas renovaciones completas del agua (volumen ÷ caudal), diga lo que diga la regla de temperatura. 0: sin mínimo. Por defecto 1.",
            ),
        ),
        "frost_protection": (
            ("Frost protection", "Protección antiheladas"),
            (
                "Runs the pump while the air is below the frost temperature (it needs the air temperature in Environment). In cooperative mode it is a run request with reason frost; otherwise PoolWise switches the pump itself. Off by default.",
                "Mantiene la bomba en marcha mientras el aire esté por debajo de la temperatura de helada (necesita la temperatura del aire en Entorno). En modo cooperativo es una petición de marcha con motivo frost; si no, PoolWise conmuta la bomba. Apagada por defecto.",
            ),
        ),
        "frost_temperature": (
            ("Frost temperature", "Temperatura de helada"),
            (
                "Air temperature below which the pump runs. Default 3 °C.",
                "Temperatura del aire por debajo de la cual funciona la bomba. Por defecto 3 °C.",
            ),
        ),
        "frost_hysteresis": (
            ("Frost hysteresis", "Histéresis de helada"),
            (
                "The protection ends when the air is this much above the frost temperature. Default 1 °C.",
                "La protección termina cuando el aire supera en esto la temperatura de helada. Por defecto 1 °C.",
            ),
        ),
        "rain_threshold": (
            ("Heavy rain from", "Lluvia fuerte a partir de"),
            (
                "Rain of the day (from the rain sensor in Environment) from which it counts as heavy: more hours and a fresh pH and ORP reading. 0: off. Default 10 mm.",
                "Lluvia del día (del sensor de lluvia de Entorno) a partir de la cual cuenta como fuerte: más horas y una lectura fresca de pH y ORP. 0: desactivado. Por defecto 10 mm.",
            ),
        ),
        "rain_extra_hours": (
            ("Extra hours after heavy rain", "Horas extra tras lluvia fuerte"),
            (
                "Hours added to the day. Default 1.",
                "Horas que se añaden al día. Por defecto 1.",
            ),
        ),
        "water_test_days": (
            ("Water test reminder", "Recordatorio de análisis del agua"),
            (
                "Days after which PoolWise reminds you to test the water (poolwise.log_water_test). 0: never. Default 14.",
                "Días tras los que PoolWise te recuerda analizar el agua (poolwise.log_water_test). 0: nunca. Por defecto 14.",
            ),
        ),
        "kit_reminder_days": (
            ("Kit check reminder", "Recordatorio de comprobación con kit"),
            (
                "Days after which PoolWise reminds you to compare each probe with a test kit. 0: never. Default 7.",
                "Días tras los que PoolWise te recuerda comparar cada sonda con un kit. 0: nunca. Por defecto 7.",
            ),
        ),
        "probe_reminder_hours": (
            ("Decalibrated probe reminder", "Recordatorio de sonda descalibrada"),
            (
                "A probe that is not trusted is notified once and reminded every this many hours until it is recalibrated or acknowledged. 0: no reminders. Default 24.",
                "Una sonda no fiable se avisa una vez y se recuerda cada estas horas hasta recalibrarla o reconocer el aviso. 0: sin recordatorios. Por defecto 24.",
            ),
        ),
        "cya_limit": (
            ("Cyanuric acid limit", "Límite de ácido cianúrico"),
            (
                "Above it PoolWise warns and stops suggesting trichlor or dichlor. Default 50 ppm.",
                "Por encima PoolWise avisa y deja de sugerir tricloro o dicloro. Por defecto 50 ppm.",
            ),
        ),
        "swim_wait_minutes": (
            ("Wait after a dose to swim", "Espera tras una dosis para bañarse"),
            (
                "Safe to swim is off for this long after any dose. Default 30 min.",
                "Apta para el baño se apaga este tiempo tras cualquier dosis. Por defecto 30 min.",
            ),
        ),
        "scale_tolerance": (
            ("Scale tolerance", "Tolerancia de la báscula"),
            (
                "With a scale under a bottle: a dose is stopped and not counted when the bottle has lost less than the expected weight (volume × density) by more than this share. Default 50 %.",
                "Con una báscula bajo una garrafa: una dosis se detiene y no se cuenta cuando la garrafa ha perdido menos del peso esperado (volumen × densidad) en más de esta proporción. Por defecto 50 %.",
            ),
        ),
        "acid_scale_tare": (
            ("Acid bottle: empty weight", "Garrafa de ácido: peso en vacío"),
            (
                "Weight of the empty bottle. With it, what is left in the bottle comes from the scale. Empty: it comes from the counter, as without a scale.",
                "Peso de la garrafa vacía. Con él, lo que queda en la garrafa sale de la báscula. Vacío: sale del contador, como sin báscula.",
            ),
        ),
        "chlorine_scale_tare": (
            ("Chlorine bottle: empty weight", "Garrafa de cloro: peso en vacío"),
            (
                "Weight of the empty bottle. With it, what is left in the bottle comes from the scale.",
                "Peso de la garrafa vacía. Con él, lo que queda en la garrafa sale de la báscula.",
            ),
        ),
        "filter_hours": (
            ("Clean the filter every", "Limpiar el filtro cada"),
            (
                "Hours of pump after which PoolWise reminds you to clean the filter. 0: never. Default 40.",
                "Horas de bomba tras las que PoolWise te recuerda limpiar el filtro. 0: nunca. Por defecto 40.",
            ),
        ),
        "filter_pressure_sensor": (
            ("Filter pressure", "Presión del filtro"),
            (
                "Optional pressure sensor of the filter.",
                "Sensor de presión del filtro, opcional.",
            ),
        ),
        "filter_pressure_max": (
            ("Pressure limit", "Límite de presión"),
            (
                "Pressure from which the filter needs cleaning, in the unit of the sensor.",
                "Presión a partir de la cual hay que limpiar el filtro, en la unidad del sensor.",
            ),
        ),
        "pump_power_sensor": (
            ("Pump power", "Potencia de la bomba"),
            (
                "Power the filtration pump draws, in W. With it PoolWise learns the power with a clean filter and warns when it drops (filter or basket clogged), rises (mechanical problem) or collapses (no water: safety stop).",
                "Potencia que consume la depuradora, en W. Con ella PoolWise aprende el consumo con el filtro limpio y avisa cuando baja (filtro o cesto obstruidos), sube (problema mecánico) o se hunde (sin agua: parada de seguridad).",
            ),
        ),
        "pump_voltage_sensor": (
            ("Mains voltage", "Tensión de red"),
            (
                "Optional. The power is corrected to a reference voltage so that mains swings do not look like a dirty filter.",
                "Opcional. La potencia se corrige a una tensión de referencia para que las variaciones de la red no parezcan un filtro sucio.",
            ),
        ),
        "filter_clog_drop": (
            ("Clogged: power drop", "Obstruido: bajada de potencia"),
            (
                "Sustained drop below the clean-filter power, over several runs, that means a clogged filter. Default 8 %.",
                "Bajada sostenida respecto al consumo con filtro limpio, durante varias marchas, que indica filtro obstruido. Por defecto 8 %.",
            ),
        ),
        "filter_no_flow_share": (
            (
                "No flow: share of the usual power",
                "Sin caudal: parte del consumo habitual",
            ),
            (
                "With the pump on, a power below this share of the clean-filter power means it moves no water. Default 40 %.",
                "Con la bomba encendida, una potencia por debajo de esta parte del consumo con filtro limpio significa que no mueve agua. Por defecto 40 %.",
            ),
        ),
        "filter_no_flow_watts": (
            ("No flow: power below", "Sin caudal: potencia por debajo de"),
            (
                "With the pump on, a power below this also means no flow, even before a baseline is learned. Default 50 W.",
                "Con la bomba encendida, una potencia por debajo de esta también significa sin caudal, incluso antes de aprender la referencia. Por defecto 50 W.",
            ),
        ),
        "filter_rise": (
            ("Mechanical problem: power rise", "Problema mecánico: subida de potencia"),
            (
                "Sustained rise over the clean-filter power that suggests a mechanical problem. Default 12 %.",
                "Subida sostenida respecto al consumo con filtro limpio que sugiere un problema mecánico. Por defecto 12 %.",
            ),
        ),
        "tablet_type": (
            ("Tablets: product", "Pastillas: producto"),
            ("Trichlor or dichlor.", "Tricloro o dicloro."),
        ),
        "tablet_concentration": (
            ("Tablets: available chlorine", "Pastillas: cloro activo"),
            (
                "From the label. Empty: the typical value of the product (trichlor 90 %, dichlor 56 %).",
                "De la etiqueta. Vacío: el valor típico del producto (tricloro 90 %, dicloro 56 %).",
            ),
        ),
        "tablet_weight": (
            ("Tablets: weight of one", "Pastillas: peso de una"),
            ("Default 200 g.", "Por defecto 200 g."),
        ),
        "tablet_days": (
            ("Tablets: days to dissolve", "Pastillas: días en disolverse"),
            (
                "How long a tablet lasts in your floater or skimmer. Default 7 days.",
                "Cuánto dura una pastilla en tu flotador o skimmer. Por defecto 7 días.",
            ),
        ),
        "granular_type": (
            ("Granules: product", "Granulado: producto"),
            ("Dichlor or calcium hypochlorite.", "Dicloro o hipoclorito cálcico."),
        ),
        "granular_concentration": (
            ("Granules: available chlorine", "Granulado: cloro activo"),
            (
                "From the label. Empty: the typical value of the product (dichlor 56 %, calcium hypochlorite 65 %).",
                "De la etiqueta. Vacío: el valor típico del producto (dicloro 56 %, hipoclorito cálcico 65 %).",
            ),
        ),
        "zero_chlorine_orp": (
            ("No chlorine below", "Sin cloro por debajo de"),
            (
                "ORP below which the water is taken to have no free chlorine at all when PoolWise works out how much chlorine to add by hand. Above it, and with no recent test of the free chlorine, it is estimated from the ORP and the pH. Default 450 mV.",
                "ORP por debajo del cual se supone que el agua no tiene nada de cloro libre al calcular cuánto cloro añadir a mano. Por encima, y sin un análisis reciente del cloro libre, se estima con el ORP y el pH. Por defecto 450 mV.",
            ),
        ),
    }
)

FILTRATION_REASON_STATES.update(
    {
        "turnover": ("One full turnover", "Una renovación completa"),
        "rain": ("Heavy rain", "Lluvia fuerte"),
    }
)
CHEMISTRY_STATUS_STATES.update(
    {
        "waiting_hold": ("Waiting for SolarSplit", "Esperando a SolarSplit"),
        "hold_rejected": ("Pump not guaranteed", "Bomba no garantizada"),
        "stop_soon": ("The pump stops soon", "La bomba se para pronto"),
        "waiting_evening": ("Waiting for dusk", "Esperando al atardecer"),
        "scale_unconfirmed": (
            "Dose not confirmed by the scale",
            "Dosis sin confirmar por la báscula",
        ),
        "safety_stop": ("Pump stopped for safety", "Bomba parada por seguridad"),
    }
)
SELECTORS.update(
    {
        "manual_chlorine_type": {
            "trichlor": ("Trichlor", "Tricloro"),
            "dichlor": ("Dichlor", "Dicloro"),
            "calcium_hypochlorite": ("Calcium hypochlorite", "Hipoclorito cálcico"),
        },
        "manual_product": {
            "acid": ("Acid (mL)", "Ácido (mL)"),
            "chlorine": ("Liquid chlorine (mL)", "Cloro líquido (mL)"),
            "tablets": ("Chlorine tablets (count)", "Pastillas de cloro (unidades)"),
            "granular": ("Granular chlorine (g)", "Cloro granulado (g)"),
        },
    }
)

_PART_OF_DAY: dict[str, Pair] = {
    "night": ("Night", "Noche"),
    "morning": ("Morning", "Mañana"),
    "afternoon": ("Afternoon", "Tarde"),
    "evening": ("Evening", "Atardecer"),
}
_FILTER_STATES: dict[str, Pair] = {
    "ok": ("Fine", "Correcto"),
    "getting_dirty": ("Getting dirty", "Ensuciándose"),
    "clogged": ("Clogged", "Obstruido"),
    "no_flow": ("No flow", "Sin caudal"),
    "learning": ("Learning", "Aprendiendo"),
}
ENTITIES["sensor"].update(
    {
        "coordination": {
            "name": ("Coordination", "Coordinación"),
            "state": {
                "independent": ("Independent", "Independiente"),
                "proposed": ("Proposed", "Propuesto"),
                "cooperative": ("Cooperative", "Cooperativo"),
                "degraded": ("Degraded", "Degradado"),
            },
            "attributes": {
                "managed": (
                    "Pump managed by SolarSplit",
                    "Bomba gestionada por SolarSplit",
                ),
                "unmanaged_reason": ("Why it is not managed", "Por qué no la gestiona"),
                "active_request": ("Request in force", "Petición en vigor"),
                "runs": ("Runs asked for", "Marchas pedidas"),
                "holds": ("Holds asked for", "Retenciones pedidas"),
                "last_result": ("Last refusal", "Último rechazo"),
                "stop_notice": ("Stop announced", "Parada anunciada"),
                "plan": ("Plan of the pump", "Plan de la bomba"),
                "energy_policy": ("Energy policy", "Política energética"),
                "grid_policy": ("Grid hours", "Horas de red"),
                "water_very_bad": ("Water very bad", "Agua muy mal"),
                "safety_stop": ("Safety stop", "Parada de seguridad"),
            },
        },
        "langelier_index": {
            "name": ("Langelier index", "Índice de Langelier"),
            "attributes": {
                "state": {
                    "name": ("Balance", "Equilibrio"),
                    "state": {
                        "balanced": ("Balanced", "Equilibrada"),
                        "slightly_corrosive": ("Slightly corrosive", "Algo corrosiva"),
                        "slightly_scaling": ("Slightly scaling", "Algo incrustante"),
                        "corrosive": ("Corrosive", "Corrosiva"),
                        "scaling": ("Scaling", "Incrustante"),
                        "unknown": ("Unknown", "Desconocido"),
                    },
                },
                "advice": ("What to do", "Qué hacer"),
                "total_alkalinity": ("Total alkalinity", "Alcalinidad total"),
                "calcium_hardness": ("Calcium hardness", "Dureza cálcica"),
                "cyanuric_acid": ("Cyanuric acid", "Ácido cianúrico"),
                "water_temperature": ("Water temperature", "Temperatura del agua"),
            },
        },
        "min_free_chlorine": {
            "name": ("Minimum free chlorine", "Cloro libre mínimo"),
            "attributes": {
                "cyanuric_acid": (
                    "Cyanuric acid (estimated)",
                    "Ácido cianúrico (estimado)",
                ),
                "measured": ("Last test", "Último análisis"),
                "measured_at": ("Measured at", "Medido el"),
                "estimated_added": (
                    "Added since the test",
                    "Añadido desde el análisis",
                ),
                "limit": ("Limit", "Límite"),
                "high": ("Too high", "Demasiado alto"),
            },
        },
        "filter_state": {
            "name": ("Filter", "Filtro"),
            "state": _FILTER_STATES,
            "attributes": {
                "hours_since_cleaning": (
                    "Hours since cleaning",
                    "Horas desde la limpieza",
                ),
                "hours_limit": ("Hours limit", "Límite de horas"),
                "cleaned_at": ("Cleaned at", "Limpiado el"),
                "pressure_high": ("Pressure high", "Presión alta"),
                "high_power": (
                    "Power higher than usual",
                    "Consumo más alto de lo habitual",
                ),
                "trend_percent_per_day": ("Trend per day", "Tendencia diaria"),
            },
        },
        "filter_hours": {
            "name": (
                "Filter hours since cleaning",
                "Horas del filtro desde la limpieza",
            )
        },
        "filter_days_since_cleaning": {
            "name": (
                "Days since the filter was cleaned",
                "Días desde la limpieza del filtro",
            )
        },
        "pump_power_normalised": {
            "name": ("Pump power (normalised)", "Potencia de la bomba (normalizada)")
        },
        "pump_power_baseline": {
            "name": (
                "Pump power with a clean filter",
                "Potencia de la bomba con filtro limpio",
            )
        },
        "pump_power_deviation": {
            "name": ("Pump power deviation", "Desviación de la potencia de la bomba")
        },
        "tablets": {
            "name": ("Tablets in the floater", "Pastillas en el flotador"),
            "attributes": {
                "product_type": ("Product", "Producto"),
                "added_at": ("Added at", "Añadidas el"),
                "ends_at": ("Dissolved by", "Disueltas el"),
                "days_left": ("Days left", "Días restantes"),
                "chlorine_ppm_per_day": (
                    "Chlorine supplied a day",
                    "Cloro aportado al día",
                ),
            },
        },
        "shock": {
            "name": ("Shock chlorination", "Cloración de choque"),
            "state": {
                "idle": ("None", "Ninguna"),
                "pending": ("Waiting for the night", "Esperando a la noche"),
                "dosing": ("Dosing", "Dosificando"),
                "active": ("Do not swim yet", "Aún sin baño"),
            },
            "attributes": {
                "cause": ("Cause", "Causa"),
                "since": ("Since", "Desde"),
                "given_ml": ("Given", "Dado"),
                "total_ml": ("Total", "Total"),
                "last_shock_at": ("Last shock", "Último choque"),
                "target_free_chlorine": (
                    "Target free chlorine",
                    "Cloro libre objetivo",
                ),
            },
        },
        "manual_suggestion": {
            "name": ("Suggestion by hand", "Sugerencia manual"),
            "state": {
                "none": ("None", "Ninguna"),
                "tablets": ("Tablets", "Pastillas"),
                "granular": ("Granules", "Granulado"),
                "liquid": ("No stabilised chlorine", "Sin cloro estabilizado"),
            },
            "attributes": {"suggestions": ("Suggestions", "Sugerencias")},
        },
        "acid_best_time": {
            "name": ("Best time for acid", "Mejor momento para el ácido"),
            "state": _PART_OF_DAY,
        },
        "chlorine_best_time": {
            "name": ("Best time for chlorine", "Mejor momento para el cloro"),
            "state": _PART_OF_DAY,
        },
    }
)
ENTITIES["binary_sensor"].update(
    {
        "safe_to_swim": {
            "name": ("Safe to swim", "Apta para el baño"),
            "attributes": {
                "reasons": ("Why not", "Por qué no"),
                "last_dose_at": ("Last dose", "Última dosis"),
                "wait_minutes": ("Wait after a dose", "Espera tras una dosis"),
            },
        },
        "ph_probe_decalibrated": {
            "name": ("pH probe decalibrated", "Sonda de pH descalibrada"),
            "attributes": {
                "since": ("Since", "Desde"),
                "reasons": ("Why", "Por qué"),
                "acknowledged": ("Acknowledged", "Reconocido"),
            },
        },
        "orp_probe_decalibrated": {
            "name": ("ORP probe decalibrated", "Sonda de ORP descalibrada"),
            "attributes": {
                "since": ("Since", "Desde"),
                "reasons": ("Why", "Por qué"),
                "acknowledged": ("Acknowledged", "Reconocido"),
            },
        },
        "frost_protection": {"name": ("Frost protection", "Protección antiheladas")},
        "safety_stop": {
            "name": ("Pump safety stop", "Parada de seguridad de la bomba"),
            "attributes": {
                "reason": ("Reason", "Motivo"),
                "stopped_by": ("Stopped by", "Parada por"),
            },
        },
        "filter_needs_cleaning": {
            "name": ("Filter needs cleaning", "El filtro necesita limpieza")
        },
    }
)
ENTITIES["button"].update(
    {
        "filter_cleaned": {"name": ("Filter cleaned", "Filtro limpiado")},
        "tablets_removed": {"name": ("Tablets removed", "Pastillas retiradas")},
        "acknowledge_safety_stop": {
            "name": ("Acknowledge the safety stop", "Reconocer la parada de seguridad")
        },
        "ph_acknowledge_probe": {
            "name": (
                "Acknowledge the pH probe warning",
                "Reconocer el aviso de la sonda de pH",
            )
        },
        "orp_acknowledge_probe": {
            "name": (
                "Acknowledge the ORP probe warning",
                "Reconocer el aviso de la sonda de ORP",
            )
        },
        "shock": {"name": ("Shock chlorination", "Cloración de choque")},
        "cancel_shock": {"name": ("Cancel the shock", "Cancelar el choque")},
    }
)
ENTITIES["select"].update(
    {
        "energy_policy": {
            "name": ("Energy policy", "Política energética"),
            "state": {
                "automatic": ("Automatic", "Automático"),
                "quality_first": ("Quality first", "Calidad primero"),
                "saving": ("Saving", "Ahorro"),
            },
        },
    }
)
ENTITIES["switch"].update(
    {"automatic_shock": {"name": ("Automatic shock", "Choque automático")}}
)
ENTITIES["number"].update(
    {
        "reference_calcium_hardness": {
            "name": ("Calcium hardness (test)", "Dureza cálcica (análisis)"),
            "attributes": {"measured_at": ("Measured at", "Medida el")},
        },
        "reference_tds": {
            "name": (
                "Total dissolved solids (test)",
                "Sólidos disueltos totales (análisis)",
            ),
            "attributes": {"measured_at": ("Measured at", "Medidos el")},
        },
    }
)

SERVICES["log_manual_dose"]["description"] = (
    "Logs a product added by hand: acid or liquid chlorine in mL (volume), chlorine tablets put in the floater (amount, how many) or granular chlorine (amount, in grams). Tablets count as a slow supply of chlorine while they dissolve; stabilised chlorine also raises the estimated cyanuric acid.",
    "Anota un producto añadido a mano: ácido o cloro líquido en mL (volume), pastillas de cloro puestas en el flotador (amount, cuántas) o cloro granulado (amount, en gramos). Las pastillas cuentan como un aporte lento de cloro mientras se disuelven; el cloro estabilizado sube además el ácido cianúrico estimado.",
)
SERVICES["log_manual_dose"]["fields"].update(
    {
        "product": (
            ("Product", "Producto"),
            (
                "acid, chlorine (liquid), tablets or granular.",
                "acid, chlorine (líquido), tablets (pastillas) o granular (granulado).",
            ),
        ),
        "amount": (
            ("Amount", "Cantidad"),
            (
                "Number of tablets, or grams of granules.",
                "Número de pastillas, o gramos de granulado.",
            ),
        ),
    }
)
_PPM: Pair = ("In ppm.", "En ppm.")
SERVICES.update(
    {
        "log_water_test": {
            "name": ("Log a water test", "Anotar un análisis del agua"),
            "description": (
                "Stores the values of a water test with their date. All of them are optional. They feed the Langelier index, the minimum free chlorine and the suggestions; the pH and the free chlorine are also a check of the probes.",
                "Guarda los valores de un análisis del agua con su fecha. Todos son opcionales. Alimentan el índice de Langelier, el cloro libre mínimo y las sugerencias; el pH y el cloro libre sirven además para comprobar las sondas.",
            ),
            "fields": {
                "config_entry_id": ENTRY_FIELD,
                "ph": (
                    ("pH", "pH"),
                    ("From the kit or photometer.", "Del kit o del fotómetro."),
                ),
                "free_chlorine": (("Free chlorine", "Cloro libre"), _PPM),
                "total_alkalinity": (("Total alkalinity", "Alcalinidad total"), _PPM),
                "calcium_hardness": (("Calcium hardness", "Dureza cálcica"), _PPM),
                "cyanuric_acid": (("Cyanuric acid", "Ácido cianúrico"), _PPM),
                "tds": (
                    ("Total dissolved solids", "Sólidos disueltos totales"),
                    (
                        "In ppm. Empty: 1000 is assumed.",
                        "En ppm. Vacío: se suponen 1000.",
                    ),
                ),
            },
        },
        "shock": {
            "name": ("Shock chlorination", "Cloración de choque"),
            "description": (
                "Asks for a shock chlorination with the chlorine pump: PoolWise waits for the night and for the pH to be in range, runs the pump (a run request with reason shock in cooperative mode) and gives the chlorine dose by dose. It never goes over the daily limit unless confirm is set.",
                "Pide una cloración de choque con la bomba de cloro: PoolWise espera a la noche y a que el pH esté en rango, pone la bomba en marcha (una petición con motivo shock en modo cooperativo) y da el cloro dosis a dosis. Nunca supera el tope diario salvo que se indique confirm.",
            ),
            "fields": {
                "config_entry_id": ENTRY_FIELD,
                "confirm": (
                    ("Go over the daily limit", "Superar el tope diario"),
                    (
                        "Give the whole shock even when it is more than the daily limit of chlorine.",
                        "Dar el choque entero aunque supere el tope diario de cloro.",
                    ),
                ),
                "now": (
                    ("Now", "Ahora"),
                    (
                        "Do not wait for the night. The pH must already be in range.",
                        "No esperar a la noche. El pH tiene que estar ya en rango.",
                    ),
                ),
            },
        },
        "tablets_removed": {
            "name": ("Tablets removed", "Pastillas retiradas"),
            "description": (
                "The floater was emptied: the tablets stop counting as a supply of chlorine.",
                "Se ha vaciado el flotador: las pastillas dejan de contar como aporte de cloro.",
            ),
            "fields": {"config_entry_id": ENTRY_FIELD},
        },
        "filter_cleaned": {
            "name": ("Filter cleaned", "Filtro limpiado"),
            "description": (
                "The filter was cleaned: its hours start again and the clean-filter power is learned again.",
                "Se ha limpiado el filtro: sus horas empiezan de nuevo y se vuelve a aprender el consumo con filtro limpio.",
            ),
            "fields": {"config_entry_id": ENTRY_FIELD},
        },
    }
)
SERVICES["boost"]["description"] = (
    "Runs the filtration pump now for a while, whatever the plan. In cooperative mode it is a run request to SolarSplit and the Manage switch is never touched. Otherwise, if the SolarSplit Manage switch is configured it is turned off for the boost and restored at the end.",
    "Pone la depuradora en marcha ahora durante un tiempo, al margen del plan. En modo cooperativo es una petición de marcha a SolarSplit y nunca se toca el interruptor Gestionar. Si no, y está configurado el interruptor Gestionar de SolarSplit, se apaga durante el Boost y se restaura al acabar.",
)

EXCEPTIONS.update(
    {
        "run_rejected": (
            "SolarSplit did not allow the pump to run now: {reason}.",
            "SolarSplit no ha permitido poner la bomba en marcha ahora: {reason}.",
        ),
        "dose_hold_rejected": (
            "Not dosed: SolarSplit did not guarantee the pump for the dose ({reason}).",
            "No se dosifica: SolarSplit no ha garantizado la bomba para la dosis ({reason}).",
        ),
        "dose_safety_stop": (
            "The filtration pump is stopped for safety: check it and acknowledge the safety stop first.",
            "La depuradora está parada por seguridad: revísala y reconoce antes la parada de seguridad.",
        ),
        "dose_scale_unconfirmed": (
            "The dose was stopped: the scale says the liquid did not leave the bottle (air in the line or an empty bottle). It is not counted and the product is blocked until you press Resume.",
            "La dosis se ha detenido: la báscula dice que el líquido no ha salido de la garrafa (aire en el conducto o garrafa vacía). No se cuenta y el producto queda bloqueado hasta que pulses Reanudar.",
        ),
        "manual_amount_required": (
            "Give the {field} of this product.",
            "Indica {field} para este producto.",
        ),
        "shock_running": (
            "A shock chlorination is already being dosed.",
            "Ya se está dosificando una cloración de choque.",
        ),
        "shock_no_pump": (
            "There is no chlorine pump configured: use the granular chlorine suggestion instead.",
            "No hay bomba de cloro configurada: usa la sugerencia de cloro granulado.",
        ),
        "shock_no_volume": (
            "The shock dose cannot be worked out: the volume of the pool is not known, or the chlorine is not a liquid.",
            "No se puede calcular la dosis de choque: no se conoce el volumen de la piscina, o el cloro no es líquido.",
        ),
        "shock_ph_first": (
            "The pH must be at or below {limit} before a shock: chlorine works badly with a high pH.",
            "El pH tiene que estar en {limit} o menos antes de un choque: el cloro trabaja mal con el pH alto.",
        ),
    }
)

# Repair issues without a fix flow: they only tell.
ISSUES["cooperative_available"] = {
    "title": (
        "PoolWise: SolarSplit can run the pool pump",
        "PoolWise: SolarSplit puede manejar la depuradora",
    ),
    "description": (
        "SolarSplit is installed and speaks the coordination protocol. Turn on Cooperative mode in the options of PoolWise (Energy coordination) and in SolarSplit, and add the pool pump as a load there: SolarSplit will then be the only one that switches the pump, and PoolWise will ask it for what the water needs. Until then nothing changes.",
        "SolarSplit está instalada y habla el protocolo de coordinación. Activa el Modo cooperativo en las opciones de PoolWise (Coordinación energética) y en SolarSplit, y añade allí la depuradora como carga: SolarSplit será entonces la única que conmute la bomba, y PoolWise le pedirá lo que necesite el agua. Hasta entonces no cambia nada.",
    ),
}
ISSUES["coordination_incompatible"] = {
    "title": (
        "PoolWise: SolarSplit speaks another version of the protocol",
        "PoolWise: SolarSplit habla otra versión del protocolo",
    ),
    "description": (
        "PoolWise and SolarSplit share no version of the coordination protocol. Update both. Meanwhile each one works on its own, as without Cooperative mode.",
        "PoolWise y SolarSplit no comparten ninguna versión del protocolo de coordinación. Actualiza las dos. Mientras tanto cada una funciona por su cuenta, como sin Modo cooperativo.",
    ),
}

# --- 0.8.1: automatic hours from the weather and the water, manual mode ----
FILTRATION_MODE_STATES.clear()
FILTRATION_MODE_STATES.update(
    {
        "automatic": ("Automatic", "Automático"),
        "automatic_shadow": ("Automatic (shadow)", "Automático en sombra"),
        "basic": ("Basic (T/2)", "Básico (T/2)"),
        "manual": ("Manual", "Manual"),
    }
)
FILTRATION_REASON_STATES.update(
    {
        "automatic": (
            "Automatic: water, weather and quality",
            "Automático: agua, meteorología y calidad",
        ),
        "manual": ("Hours forced by hand", "Horas forzadas a mano"),
    }
)
_DURATION_STATES: dict[str, Pair] = {
    "until_changed": ("Until I change it", "Hasta que lo cambie"),
    "today": ("Today only", "Solo hoy"),
    "days": ("For a number of days", "Durante N días"),
}
SELECTORS["forced_duration"] = _DURATION_STATES

STEPS["filtration"] = (
    ("Filtration hours", "Horas de filtrado"),
    (
        "The water temperature rule and the limits of the hours of a day. The filtration mode (Automatic, Automatic in shadow, Basic or Manual) is chosen in the Filtration mode select of the device; what the weather and the quality of the water add is under Automatic hours.",
        "La regla de la temperatura del agua y los límites de las horas de un día. El modo de filtrado (Automático, Automático en sombra, Básico o Manual) se elige en el selector Modo de filtrado del dispositivo; lo que añaden la meteorología y la calidad del agua está en Horas automáticas.",
    ),
)
STEPS["automatic_hours"] = (
    ("Automatic hours", "Horas automáticas"),
    (
        "In the Automatic mode the hours of a day are: base × weather factor + quality adjustment, between the minimum and maximum hours and never under one full turnover nor the winter hours. The base is the water temperature rule or what the model learned. The weather factor grows with the sun (the irradiation of the day when there is irradiance, else the UV index) and with the heat of the air; the model adjusts it with what it learns. The quality adjustment adds hours with a low or falling ORP, a pH out of range, bathers, recent rain or high cyanuric acid, and takes a little away after several stable days. The defaults suit most pools.",
        "En el modo Automático las horas de un día son: base × factor meteorológico + ajuste por calidad, entre las horas mínimas y máximas y nunca por debajo de una renovación completa ni de las horas de invierno. La base es la regla de la temperatura del agua o lo que aprendió el modelo. El factor meteorológico crece con el sol (la irradiación del día si hay irradiancia, y si no el índice UV) y con el calor del aire; el modelo lo ajusta con lo que aprende. El ajuste por calidad añade horas con el ORP bajo o bajando, el pH fuera de rango, bañistas, lluvia reciente o cianúrico alto, y quita un poco tras varios días estables. Los valores por defecto sirven para casi todas las piscinas.",
    ),
)
STEPS["environment"] = (
    ("Environment and notifications", "Entorno y notificaciones"),
    (
        "Optional inputs that improve the decisions, the automatic filtration hours and the learned model. For the weather, the sensors of your own station come first: each value (air temperature, irradiance, UV index) is taken from its sensor while it is valid and recent. A weather entity (OpenWeatherMap or any other) is the backup for what no sensor measures and the source of the forecast for the rest of the day and for tomorrow. With neither, the irradiance is estimated from the height of the sun and the cloud cover.",
        "Entradas opcionales que mejoran las decisiones, las horas de filtrado automáticas y el modelo aprendido. Para la meteorología mandan los sensores de tu propia estación: cada valor (temperatura del aire, irradiancia, índice UV) se toma de su sensor mientras sea válido y reciente. Una entidad weather (OpenWeatherMap u otra) es el respaldo de lo que ningún sensor mide y el origen de la previsión del resto del día y de mañana. Sin ninguno de los dos, la irradiancia se estima con la altura del sol y la nubosidad.",
    ),
)
MENU_STEPS = tuple(
    step
    for item in MENU_STEPS
    for step in ((item, "automatic_hours") if item == "filtration" else (item,))
)

FIELDS.update(
    {
        "air_temperature_sensor": (
            ("Air temperature sensor", "Sensor de temperatura del aire"),
            (
                "Outdoor air temperature of your own station (preferred). Without it, or while it has no recent value, the weather entity is used.",
                "Temperatura del aire exterior de tu propia estación (preferido). Sin él, o mientras no tenga un valor reciente, se usa la entidad weather.",
            ),
        ),
        "irradiance_sensor": (
            ("Solar irradiance sensor", "Sensor de irradiancia solar"),
            (
                "Solar radiation of your own station in W/m² (a sensor in lux is converted approximately). PoolWise adds it up into the irradiation of the day (kWh/m²), which the automatic hours use. Without it the irradiance is estimated from the height of the sun and the cloud cover.",
                "Radiación solar de tu propia estación en W/m² (un sensor en lux se convierte de forma aproximada). PoolWise la integra en la irradiación del día (kWh/m²), que usan las horas automáticas. Sin él la irradiancia se estima con la altura del sol y la nubosidad.",
            ),
        ),
        "uv_sensor": (
            ("UV index sensor", "Sensor de índice UV"),
            (
                "UV index of your own station (0 to 11+). Without it the UV index of the weather entity is used. A solar radiation sensor in W/m² goes in the irradiance field.",
                "Índice UV de tu propia estación (de 0 a 11+). Sin él se usa el índice UV de la entidad weather. Un sensor de radiación solar en W/m² va en el campo de irradiancia.",
            ),
        ),
        "weather_entity": (
            ("Weather entity", "Entidad weather"),
            (
                "A weather entity (OpenWeatherMap or any other). Backup for what no sensor of yours measures (temperature, UV index, cloud cover) and source of the forecast (weather.get_forecasts) for the rest of the day and for tomorrow.",
                "Una entidad weather (OpenWeatherMap u otra). Respaldo de lo que ningún sensor tuyo mide (temperatura, índice UV, nubosidad) y origen de la previsión (weather.get_forecasts) del resto del día y de mañana.",
            ),
        ),
        "weather_uv_low": (
            ("UV index with no adjustment", "Índice UV sin ajuste"),
            (
                "Up to this highest UV index of the day the sun adds no hours. Default 3.",
                "Hasta este índice UV máximo del día el sol no añade horas. Por defecto 3.",
            ),
        ),
        "weather_uv_high": (
            ("UV index of the full increase", "Índice UV del aumento completo"),
            (
                "From this highest UV index the sun adds its whole increase; in between it grows in a straight line. Default 8.",
                "A partir de este índice UV máximo el sol añade todo su aumento; entre medias crece en línea recta. Por defecto 8.",
            ),
        ),
        "weather_irradiation_low": (
            ("Irradiation with no adjustment", "Irradiación sin ajuste"),
            (
                "Used instead of the UV index when there is an irradiance sensor: up to this irradiation of the day the sun adds no hours. Default 4 kWh/m².",
                "Se usa en lugar del índice UV cuando hay sensor de irradiancia: hasta esta irradiación del día el sol no añade horas. Por defecto 4 kWh/m².",
            ),
        ),
        "weather_irradiation_high": (
            ("Irradiation of the full increase", "Irradiación del aumento completo"),
            (
                "From this irradiation of the day the sun adds its whole increase. Default 7 kWh/m².",
                "A partir de esta irradiación del día el sol añade todo su aumento. Por defecto 7 kWh/m².",
            ),
        ),
        "weather_max_increase": (
            ("Most the sun adds", "Máximo que añade el sol"),
            (
                "Increase of the hours on the sunniest days. 0: the sun is not counted. Default 30 %.",
                "Aumento de las horas en los días de más sol. 0: no se cuenta el sol. Por defecto 30 %.",
            ),
        ),
        "weather_air_threshold": (
            (
                "Air temperature from which heat adds",
                "Temperatura del aire desde la que suma el calor",
            ),
            (
                "Above this highest air temperature of the day the heat adds hours. Default 28 °C.",
                "Por encima de esta temperatura máxima del aire del día el calor añade horas. Por defecto 28 °C.",
            ),
        ),
        "weather_air_increase": (
            ("Increase per degree of heat", "Aumento por grado de calor"),
            (
                "What each degree over that temperature adds. 0: the air is not counted. Default 2 %.",
                "Lo que añade cada grado por encima de esa temperatura. 0: no se cuenta el aire. Por defecto 2 %.",
            ),
        ),
        "weather_air_max_increase": (
            ("Most the heat adds", "Máximo que añade el calor"),
            (
                "Limit of the increase from the air temperature. Default 10 %.",
                "Límite del aumento por la temperatura del aire. Por defecto 10 %.",
            ),
        ),
        "quality_max_extra_hours": (
            ("Most hours added for quality", "Máximo de horas añadidas por calidad"),
            (
                "Limit of what a low or falling ORP, a pH out of range, bathers, rain and high cyanuric acid add together in a day. 0: nothing is added. Default 2 h.",
                "Límite de lo que añaden juntos en un día el ORP bajo o bajando, el pH fuera de rango, los bañistas, la lluvia y el cianúrico alto. 0: no se añade nada. Por defecto 2 h.",
            ),
        ),
        "quality_max_reduction": (
            (
                "Most hours taken away when stable",
                "Máximo de horas que se quitan con el agua estable",
            ),
            (
                "Half an hour less for each period of stable days, up to this limit and never under the minimum hours, one turnover or the winter hours. 0: never less. Default 1 h.",
                "Media hora menos por cada periodo de días estables, hasta este límite y nunca por debajo de las horas mínimas, de una renovación o de las horas de invierno. 0: nunca menos. Por defecto 1 h.",
            ),
        ),
        "quality_stable_days": (
            ("Stable days for fewer hours", "Días estables para quitar horas"),
            (
                "Days in a row with the pH and the ORP stable and in range before hours are taken away. Default 3.",
                "Días seguidos con el pH y el ORP estables y en rango antes de quitar horas. Por defecto 3.",
            ),
        ),
    }
)

ENTITIES["select"]["filtration_mode"] = {
    "name": ("Filtration mode", "Modo de filtrado"),
    "state": FILTRATION_MODE_STATES,
}
ENTITIES["select"]["forced_duration"] = {
    "name": ("Forced hours duration", "Duración del forzado"),
    "state": _DURATION_STATES,
}
ENTITIES["number"].update(
    {
        "forced_hours": {"name": ("Forced hours", "Horas forzadas")},
        "forced_days": {"name": ("Forced hours days", "Días de forzado")},
    }
)
ENTITIES["switch"]["manual_quality_extras"] = {
    "name": (
        "Allow quality extras in manual",
        "Permitir extras por calidad en manual",
    )
}
ENTITIES["sensor"]["guaranteed_hours"]["attributes"].update(
    {
        "mode": {"name": ("Mode", "Modo"), "state": FILTRATION_MODE_STATES},
        "summary": ("Why", "Por qué"),
        "base_hours": ("Base hours", "Horas base"),
        "base_reason": {
            "name": ("Base from", "Origen de la base"),
            "state": FILTRATION_REASON_STATES,
        },
        "weather_factor": ("Weather factor", "Factor meteorológico"),
        "weather_basis": {
            "name": ("Sun measured by", "Sol medido por"),
            "state": {
                "irradiation": ("Irradiation of the day", "Irradiación del día"),
                "uv": ("UV index", "Índice UV"),
            },
        },
        "weather_level": {
            "name": ("Kind of day", "Tipo de día"),
            "state": {
                "low": ("Mild", "Suave"),
                "medium": ("Sunny or warm", "Soleado o cálido"),
                "high": ("Strong sun or heat", "Sol o calor fuertes"),
            },
        },
        "weather_available": ("Weather data", "Datos meteorológicos"),
        "radiation_increase": ("Increase from the sun", "Aumento por el sol"),
        "air_increase": ("Increase from the heat", "Aumento por el calor"),
        "learned_adjustment": ("Learned adjustment", "Ajuste aprendido"),
        "irradiation_expected": (
            "Irradiation expected today",
            "Irradiación prevista hoy",
        ),
        "uv_max_expected": ("Highest UV index expected", "Índice UV máximo previsto"),
        "uv_mean": (
            "Mean UV index of the sun hours",
            "Índice UV medio de las horas de sol",
        ),
        "air_max_expected": (
            "Highest air temperature expected",
            "Temperatura máxima del aire prevista",
        ),
        "air_mean": ("Mean air temperature", "Temperatura media del aire"),
        "quality_adjustment": ("Quality adjustment", "Ajuste por calidad"),
        "quality_reasons": ("Quality reasons", "Motivos de calidad"),
        "stable_days": ("Stable days in a row", "Días estables seguidos"),
        "automatic_hours": ("Automatic hours", "Horas automáticas"),
        "limit": {
            "name": ("Limit applied", "Límite aplicado"),
            "state": {
                "minimum": ("Minimum hours", "Horas mínimas"),
                "maximum": ("Maximum hours", "Horas máximas"),
                "turnover": ("One full turnover", "Una renovación completa"),
                "winter": ("Winter hours", "Horas de invierno"),
            },
        },
        "pending_hours": (
            "Hours that no longer fit today",
            "Horas que ya no caben hoy",
        ),
        "forced_hours": ("Forced hours", "Horas forzadas"),
        "forced_until": ("Forced until", "Forzado hasta"),
        "forced_duration": {
            "name": ("Forced for", "Duración del forzado"),
            "state": _DURATION_STATES,
        },
        "quality_extras_in_manual": (
            "Quality extras in manual",
            "Extras por calidad en manual",
        ),
        "previous_mode": {
            "name": ("Mode before", "Modo anterior"),
            "state": FILTRATION_MODE_STATES,
        },
    }
)
ENTITIES["sensor"]["smart_hours"]["name"] = (
    "Learned base hours",
    "Horas base aprendidas",
)
_WEATHER_SOURCE_STATES: dict[str, Pair] = {
    **SOURCE_STATES,
    "none": ("No data", "Sin datos"),
}
ENTITIES["sensor"].update(
    {
        "uv_max_today": {"name": ("Highest UV index today", "Índice UV máximo de hoy")},
        "air_temperature_max_today": {
            "name": (
                "Highest air temperature today",
                "Temperatura máxima del aire de hoy",
            )
        },
        "forecast_tomorrow": {
            "name": ("Forecast for tomorrow", "Previsión de mañana"),
            "attributes": {
                "uv_max": ("Highest UV index", "Índice UV máximo"),
                "irradiation": ("Estimated irradiation", "Irradiación estimada"),
                "forecast_type": ("Forecast type", "Tipo de previsión"),
            },
        },
        "weather_source": {
            "name": ("Weather source", "Origen de la meteorología"),
            "state": _WEATHER_SOURCE_STATES,
            "attributes": {
                "air_temperature": {
                    "name": ("Air temperature", "Temperatura del aire"),
                    "state": _WEATHER_SOURCE_STATES,
                },
                "air_temperature_entity": (
                    "Air temperature entity",
                    "Entidad de la temperatura del aire",
                ),
                "irradiance": {
                    "name": ("Irradiance", "Irradiancia"),
                    "state": _WEATHER_SOURCE_STATES,
                },
                "irradiance_entity": (
                    "Irradiance entity",
                    "Entidad de la irradiancia",
                ),
                "uv_index": {
                    "name": ("UV index", "Índice UV"),
                    "state": _WEATHER_SOURCE_STATES,
                },
                "uv_index_entity": ("UV index entity", "Entidad del índice UV"),
                "forecast": ("Forecast", "Previsión"),
            },
        },
    }
)

SERVICES.update(
    {
        "set_filtration_hours": {
            "name": ("Force the filtration hours", "Forzar las horas de filtrado"),
            "description": (
                "Goes to the Manual filtration mode: the hours given replace the guaranteed hours of the day, and the maximum is them plus the solar extra. When the duration ends PoolWise goes back by itself to the mode in use before and tells you.",
                "Pasa al modo de filtrado Manual: las horas indicadas sustituyen a las garantizadas del día, y el máximo son ellas más el extra solar. Al acabar la duración PoolWise vuelve sola al modo que había antes y te avisa.",
            ),
            "fields": {
                "config_entry_id": ENTRY_FIELD,
                "hours": (
                    ("Hours", "Horas"),
                    (
                        "Guaranteed hours a day, from 0 to 24.",
                        "Horas garantizadas al día, de 0 a 24.",
                    ),
                ),
                "duration": (
                    ("Duration", "Duración"),
                    (
                        "Until changed, today only or a number of days. Left out: what the Forced hours duration select says.",
                        "Hasta que se cambie, solo hoy o un número de días. Si se omite: lo que diga el selector Duración del forzado.",
                    ),
                ),
                "days": (
                    ("Days", "Días"),
                    (
                        "Days the forced hours last, today included, when the duration is a number of days.",
                        "Días que duran las horas forzadas, contando hoy, cuando la duración es un número de días.",
                    ),
                ),
            },
        },
        "resume_auto": {
            "name": ("Resume the automatic hours", "Volver a las horas automáticas"),
            "description": (
                "Leaves the Manual filtration mode now and goes back to the mode in use before it (Automatic unless another one was chosen).",
                "Sale ahora del modo de filtrado Manual y vuelve al modo que había antes (Automático salvo que se hubiera elegido otro).",
            ),
            "fields": {"config_entry_id": ENTRY_FIELD},
        },
    }
)

# --- 0.8.2: a pump out of service, chlorine by hand whenever it is needed --
ENTITIES["switch"].update(
    {
        "acid_out_of_service": {
            "name": (
                "Acid pump out of service",
                "Peristáltica de ácido fuera de servicio",
            )
        },
        "chlorine_out_of_service": {
            "name": (
                "Chlorine pump out of service",
                "Peristáltica de cloro fuera de servicio",
            )
        },
    }
)
ENTITIES["sensor"]["manual_suggestion"]["state"].update(
    {
        "liquid": ("Liquid chlorine", "Cloro líquido"),
        "acid": ("Acid", "Ácido"),
        "acid_then_chlorine": ("Acid, then chlorine", "Ácido y después cloro"),
    }
)
ENTITIES["sensor"]["manual_suggestion"]["attributes"].update(
    {
        "headline": ("Summary", "Resumen"),
        "amount": ("Amount", "Cantidad"),
        "unit": ("Unit", "Unidad"),
        "steps": ("Steps", "Pasos"),
        "since": ("Since", "Desde"),
        "notified_at": ("Last notice", "Último aviso"),
    }
)
_UNAVAILABLE_STATES: dict[str, Pair] = {
    "no_pump": ("No dosing pump", "Sin peristáltica"),
    "out_of_service": ("Out of service", "Fuera de servicio"),
    "management_off": ("Automatic management off", "Gestión automática apagada"),
    "off": ("Mode off", "Modo apagado"),
    "shadow": ("Shadow mode", "Modo sombra"),
    "blocked": ("Blocked", "Bloqueada"),
    "unconfirmed": ("Dose not confirmed by the scale", "Dosis sin confirmar"),
    "bottle": ("Empty bottle", "Garrafa vacía"),
    "daily_limit": ("Daily limit reached", "Tope diario alcanzado"),
}
_UNAVAILABLE_ATTRIBUTE: dict[str, Any] = {
    "name": ("Not dosed because", "No se dosifica por"),
    "state": _UNAVAILABLE_STATES,
}
for _status in ("acid_status", "chlorine_status"):
    ENTITIES["sensor"][_status]["attributes"].update(
        {
            "out_of_service": ("Out of service", "Fuera de servicio"),
            "available": ("Dosed by PoolWise", "Lo dosifica PoolWise"),
            "unavailable_reason": _UNAVAILABLE_ATTRIBUTE,
        }
    )
ENTITIES["sensor"]["chlorine_suggested_dose"]["attributes"]["free_chlorine_source"][
    "state"
].update(
    {
        "reference": ("Test kit", "Kit de análisis"),
        "orp_learned": (
            "Estimated from the ORP (learned curve)",
            "Estimado por el ORP (curva aprendida)",
        ),
        "orp_default": (
            "Estimated from the ORP (default table)",
            "Estimado por el ORP (tabla por defecto)",
        ),
        "orp_very_low": (
            "Taken as none: very low ORP",
            "Se supone nulo: ORP muy bajo",
        ),
    }
)
ENTITIES["sensor"]["chlorine_suggested_dose"]["attributes"]["reason"]["state"][
    "no_free_chlorine"
] = (
    "Neither a free chlorine test nor an ORP reading",
    "Sin análisis de cloro libre ni lectura de ORP",
)
ENTITIES["sensor"]["chlorine_suggested_dose"]["attributes"].update(
    {
        "free_chlorine_estimated": (
            "Free chlorine is an estimate",
            "El cloro libre es una estimación",
        ),
        "free_chlorine_minimum": (
            "Recommended minimum free chlorine",
            "Cloro libre mínimo recomendado",
        ),
        "rise_ppm": ("Rise wanted", "Subida necesaria"),
        "active_chlorine_g": ("Available chlorine needed", "Cloro activo necesario"),
        "granular_g": ("The same in granules", "Equivalente en granulado"),
        "granular_type": ("Granules", "Granulado"),
        "tablets": ("Tablets to keep it up", "Pastillas de mantenimiento"),
        "tablet_type": ("Tablets", "Pastillas"),
        "orp": ("ORP", "ORP"),
        "ph": ("pH", "pH"),
        "ph_first": ("Lower the pH first", "Bajar antes el pH"),
        "needed": ("The pool needs chlorine", "El agua necesita cloro"),
        "dosed_by_poolwise": ("Dosed by PoolWise", "Lo dosifica PoolWise"),
        "unavailable_reason": _UNAVAILABLE_ATTRIBUTE,
        "steps": ("Steps", "Pasos"),
    }
)

# --- 0.8.4: no dose from a probe that is not trusted, tests without flow ----
ENTITIES["sensor"]["manual_suggestion"]["state"]["measure"] = (
    "Measure with the kit",
    "Mide con el kit",
)
_UNRELIABLE_STATES: dict[str, Pair] = {
    "decalibrated": ("Decalibrated", "Descalibrada"),
    "low_confidence": ("Low confidence", "Confianza baja"),
    "calibration_overdue": ("Calibration overdue", "Recalibración vencida"),
}
_UNRELIABLE_ATTRIBUTE: dict[str, Any] = {
    "name": ("Not used for doses because", "No se usa para dosis por"),
    "state": _UNRELIABLE_STATES,
}
_COMPARISON_STATES: dict[str, Pair] = {
    "compared": ("Compared with the probe", "Comparado con la sonda"),
    "pending": (
        "Waiting for a reading with flow",
        "Esperando una lectura con caudal",
    ),
    "skipped_dose": (
        "Not compared: something was dosed first",
        "Sin comparar: se dosificó antes",
    ),
    "skipped_no_reading": (
        "Not compared: no reading with flow in 3 hours",
        "Sin comparar: sin lectura con caudal en 3 horas",
    ),
    "skipped_no_ph": (
        "Not compared: no pH that can be trusted",
        "Sin comparar: sin un pH fiable",
    ),
}
for _probe in ("ph", "orp"):
    ENTITIES["sensor"][f"{_probe}_confidence"]["attributes"].update(
        {
            "unreliable": _UNRELIABLE_ATTRIBUTE,
            "reference_reading": ("Last test", "Último análisis"),
            "reference_at": ("Last test at", "Último análisis a las"),
            "reference_comparison": {
                "name": ("Last test against the probe", "Último análisis y la sonda"),
                "state": _COMPARISON_STATES,
            },
        }
    )
ENTITIES["sensor"]["orp_confidence"]["attributes"].update(
    {
        "free_chlorine_reading": ("Free chlorine test", "Análisis de cloro libre"),
        "free_chlorine_at": (
            "Free chlorine test at",
            "Análisis de cloro libre a las",
        ),
        "free_chlorine_comparison": {
            "name": (
                "Free chlorine test against the probe",
                "Análisis de cloro libre y la sonda",
            ),
            "state": _COMPARISON_STATES,
        },
        "free_chlorine_expected_orp": (
            "ORP expected from the test",
            "ORP esperable según el análisis",
        ),
    }
)
_PH_SOURCE: dict[str, Any] = {
    "name": ("pH from", "Origen del pH"),
    "state": {
        "probe": ("Probe", "Sonda"),
        "reference": ("Test kit", "Kit de análisis"),
    },
}
for _dose in ("acid_suggested_dose", "chlorine_suggested_dose"):
    ENTITIES["sensor"][_dose]["attributes"]["reason"]["state"]["probe_not_trusted"] = (
        "The probe is not trusted and there is no recent test",
        "La sonda no es fiable y no hay un análisis reciente",
    )
    ENTITIES["sensor"][_dose]["attributes"]["probe_unreliable"] = _UNRELIABLE_ATTRIBUTE
ENTITIES["sensor"]["acid_suggested_dose"]["attributes"]["ph_source"] = _PH_SOURCE

# --- 0.8.5: life cycle of the probes, tasks for the user, checks on demand --
STEPS["lifecycle"] = (
    (
        "Probes: calibration, checks and tasks",
        "Sondas: calibración, comprobaciones y tareas",
    ),
    (
        "How the calibration assistant works, when a probe is good, fair or worn, how a new probe is validated, when PoolWise asks for a check against a reference, and how the tasks for you are reminded.",
        "Cómo funciona el asistente de calibración, cuándo una sonda está bien, regular o gastada, cómo se valida una sonda nueva, cuándo pide PoolWise una comprobación con una referencia y cómo se recuerdan las tareas que tienes que hacer.",
    ),
)
MENU_STEPS = (
    *MENU_STEPS[: MENU_STEPS.index("probes") + 1],
    "lifecycle",
    *MENU_STEPS[MENU_STEPS.index("probes") + 1 :],
)
FIELDS.pop("kit_reminder_days", None)
FIELDS.update(
    {
        "calibration_min_wait": (
            ("Minimum time in each solution", "Tiempo mínimo en cada solución"),
            (
                "Seconds the calibration assistant waits in each solution before it looks for a stable reading. Default 30.",
                "Segundos que el asistente de calibración espera en cada solución antes de buscar una lectura estable. Por defecto 30.",
            ),
        ),
        "calibration_stable_seconds": (
            ("Stable for", "Estable durante"),
            (
                "Seconds the reading must stay within the tolerance to count as stable. Default 30.",
                "Segundos que la lectura debe mantenerse dentro de la tolerancia para darla por estable. Por defecto 30.",
            ),
        ),
        "ph_stable_tolerance": (
            ("pH: stable within", "pH: estable dentro de"),
            (
                "Largest change of the pH reading over that time for it to be stable. Default 0.02.",
                "Variación máxima de la lectura de pH en ese tiempo para darla por estable. Por defecto 0,02.",
            ),
        ),
        "orp_stable_tolerance": (
            ("ORP: stable within", "ORP: estable dentro de"),
            (
                "Largest change of the ORP reading over that time for it to be stable, in mV. Default 2.",
                "Variación máxima de la lectura de ORP en ese tiempo para darla por estable, en mV. Por defecto 2.",
            ),
        ),
        "calibration_max_minutes": (
            ("Longest wait in a solution", "Espera máxima en una solución"),
            (
                "Minutes after which a reading that does not settle is reported as a slow probe: you can go on with it or cancel. Default 10.",
                "Minutos tras los que una lectura que no se estabiliza se avisa como sonda lenta: puedes seguir con ella o cancelar. Por defecto 10.",
            ),
        ),
        "orp_standard": (
            ("ORP calibration solution", "Solución de calibración de ORP"),
            (
                "Value of your ORP calibration solution, in mV. Default 225.",
                "Valor de tu solución de calibración de ORP, en mV. Por defecto 225.",
            ),
        ),
        "health_slope_good": (
            ("Good probe: slope from", "Sonda buena: pendiente desde"),
            (
                "A pH probe whose answer between two standards is at least this share of the ideal one is good. Default 90 %.",
                "Una sonda de pH cuya respuesta entre dos patrones es al menos este porcentaje de la ideal está bien. Por defecto 90 %.",
            ),
        ),
        "health_slope_fair": (
            ("Fair probe: slope from", "Sonda regular: pendiente desde"),
            (
                "Below this share the probe is worn. Default 80 %.",
                "Por debajo de este porcentaje la sonda está gastada. Por defecto 80 %.",
            ),
        ),
        "health_response_good": (
            ("Good probe: settles within", "Sonda buena: se estabiliza en"),
            (
                "Seconds a good probe takes to settle in a solution. Default 60.",
                "Segundos que tarda una sonda buena en estabilizarse en una solución. Por defecto 60.",
            ),
        ),
        "health_response_fair": (
            ("Fair probe: settles within", "Sonda regular: se estabiliza en"),
            (
                "A probe slower than this is worn. Default 180 s.",
                "Una sonda más lenta que esto está gastada. Por defecto 180 s.",
            ),
        ),
        "validation_checks": (
            (
                "New probe: checks to trust it",
                "Sonda nueva: comprobaciones para fiarse",
            ),
            (
                "Checks against a reference (test kit or standard solution) within tolerance after its calibration before a new probe doses by itself. Default 2.",
                "Comprobaciones con una referencia (kit o solución patrón) dentro de tolerancia tras su calibración antes de que una sonda nueva dosifique sola. Por defecto 2.",
            ),
        ),
        "validation_days": (
            ("New probe: over at least", "Sonda nueva: durante al menos"),
            (
                "Days from the installation the checks must cover. Default 3.",
                "Días desde la instalación que deben cubrir las comprobaciones. Por defecto 3.",
            ),
        ),
        "check_start_days": (
            ("First routine check after", "Primera comprobación rutinaria a los"),
            (
                "With no other reason, a probe is checked against a reference after this many days; the interval doubles every time it agrees. Default 14.",
                "Sin otro motivo, una sonda se comprueba con una referencia tras estos días; el intervalo se duplica cada vez que cuadra. Por defecto 14.",
            ),
        ),
        "check_max_days": (
            (
                "Longest interval between checks",
                "Intervalo máximo entre comprobaciones",
            ),
            (
                "Days. Empty: 60 for laboratory and industrial probes, 30 for any other.",
                "Días. Vacío: 60 para sondas de laboratorio e industriales, 30 para el resto.",
            ),
        ),
        "big_correction_share": (
            ("Large correction from", "Corrección grande a partir de"),
            (
                "A correction larger than this share of the daily limit of the product waits for a check of the probe made in the last 24 hours. 0: never. Default 50 %.",
                "Una corrección mayor que este porcentaje del tope diario del producto espera a una comprobación de la sonda de las últimas 24 horas. 0: nunca. Por defecto 50 %.",
            ),
        ),
        "kit_ph_uncertainty": (
            ("Doubt of the kit: pH", "Incertidumbre del kit: pH"),
            (
                "How far a reading of the test kit may be from the truth; it is added to the tolerance of the probe when both are compared. Default 0.2.",
                "Cuánto puede alejarse de la realidad una lectura del kit; se suma a la tolerancia de la sonda al compararlas. Por defecto 0,2.",
            ),
        ),
        "kit_chlorine_uncertainty": (
            ("Doubt of the kit: chlorine", "Incertidumbre del kit: cloro"),
            (
                "Likewise for the free chlorine, in ppm. Default 0.5.",
                "Lo mismo para el cloro libre, en ppm. Por defecto 0,5.",
            ),
        ),
        "task_reminder_hours": (
            ("Remind open tasks every", "Recordar las tareas pendientes cada"),
            (
                "Hours between reminders of a task that is still open. 0: never. Default 24.",
                "Horas entre recordatorios de una tarea que sigue pendiente. 0: nunca. Por defecto 24.",
            ),
        ),
        "ph_increaser_type": (
            ("pH increaser", "Incrementador de pH"),
            (
                "Product you use to raise the pH by hand: a powder, measured in grams and dissolved first, or a liquid alkaline increaser (a caustic solution such as sodium hydroxide), measured in millilitres and poured as it is. After changing between a powder and a liquid, enter the dose of the new label; the old one is not kept.",
                "Producto que usas para subir el pH a mano: en polvo, medido en gramos y disuelto antes, o un elevador líquido alcalino (una solución cáustica, como la de hidróxido sódico), medido en mililitros y vertido tal cual. Al cambiar entre polvo y líquido, pon la dosis de la etiqueta nueva; la anterior no se conserva.",
            ),
        ),
        "ph_increaser_dose": (
            (
                "pH increaser: dose of the label",
                "Incrementador de pH: dosis de la etiqueta",
            ),
            (
                "Amount per 10 m³ that raises the pH by 0.2, as the label says: grams for a powder, millilitres for the liquid (3.5 L per 100 m³ is 350 mL). Empty: a typical value for the product (350 mL for the liquid).",
                "Cantidad por 10 m³ que sube el pH 0,2, según la etiqueta: gramos para un producto en polvo, mililitros para el líquido (3,5 L por 100 m³ son 350 mL). Vacío: un valor típico del producto (350 mL para el líquido).",
            ),
        ),
    }
)
SELECTORS["ph_increaser_type"] = {
    "sodium_carbonate": ("Sodium carbonate (soda ash)", "Carbonato sódico"),
    "sodium_sesquicarbonate": ("Sodium sesquicarbonate", "Sesquicarbonato sódico"),
    "sodium_bicarbonate": ("Sodium bicarbonate", "Bicarbonato sódico"),
    "liquid_alkaline": (
        "Liquid alkaline increaser (sodium hydroxide solution)",
        "Elevador líquido alcalino (solución de hidróxido sódico)",
    ),
}
SELECTORS["calibration_mode"] = {
    "calibrate": ("Calibrate", "Calibrar"),
    "check": ("Check only", "Solo comprobar"),
}
SELECTORS["manual_product"]["ph_increaser"] = (
    "pH increaser (g, or mL if liquid)",
    "Incrementador de pH (g, o mL si es líquido)",
)
CHEMISTRY_STATUS_STATES["awaiting_check"] = (
    "Waiting for a check of the probe",
    "Esperando una comprobación de la sonda",
)
ENTITIES["sensor"]["manual_suggestion"]["state"].update(
    {
        "ph_up": ("Raise the pH", "Sube el pH"),
        "remove_tablet": ("Remove a tablet", "Retira una pastilla"),
    }
)
_UNRELIABLE_STATES.update(
    {
        "validating": ("New probe being validated", "Sonda nueva en validación"),
        "calibrating": ("Being calibrated", "Calibrándose"),
    }
)
_HEALTH_STATES: dict[str, Pair] = {
    "good": ("Good", "Buena"),
    "fair": ("Fair", "Regular"),
    "worn": ("Worn", "Gastada"),
    "unknown": ("Not known", "Sin datos"),
}
_INTERVAL_STATES: dict[str, Pair] = {
    "type": ("Usual for the type", "Habitual del tipo"),
    "drift": ("The probe drifts", "La sonda deriva"),
    "stable": ("The probe stays put", "La sonda se mantiene"),
    "health": ("The probe is worn or fair", "La sonda está gastada o regular"),
}
_CHECK_REASON_STATES: dict[str, Pair] = {
    "validation": ("Validation of a new probe", "Validación de una sonda nueva"),
    "calibrated": ("Confirm a calibration", "Confirmar una calibración"),
    "anomaly": ("Something does not add up", "Algo no cuadra"),
    "big_correction": ("Before a large correction", "Antes de una corrección grande"),
    "interval": ("Long without a check", "Mucho tiempo sin comprobar"),
    "unreliable": ("The probe is not trusted", "La sonda no es fiable"),
}
for _probe in ("ph", "orp"):
    ENTITIES["sensor"][f"{_probe}_confidence"]["attributes"].update(
        {
            "wear": {"name": ("Wear", "Desgaste"), "state": RESULT_STATES},
            "wear_detail": ("Wear: detail", "Desgaste: detalle"),
            "wear_value": ("Wear: value", "Desgaste: valor"),
        }
    )
    ENTITIES["sensor"][f"{_probe}_calibration_due"]["attributes"] = {
        "interval_days": ("Days between calibrations", "Días entre calibraciones"),
        "interval_reason": {
            "name": ("Interval set by", "Intervalo según"),
            "state": _INTERVAL_STATES,
        },
    }
    ENTITIES["sensor"][f"{_probe}_health"] = {
        "name": ("Health", "Salud"),
        "state": _HEALTH_STATES,
        "attributes": {
            "offset": (
                "Offset at the last calibration",
                "Desvío en la última calibración",
            ),
            "slope": ("Slope", "Pendiente"),
            "response_s": ("Response time", "Tiempo de respuesta"),
            "calibrated_at": ("Calibrated at", "Calibrada el"),
            "validating": ("Being validated", "En validación"),
            "check_reason": {
                "name": ("Check wanted because", "Comprobación pedida por"),
                "state": _CHECK_REASON_STATES,
            },
            "next_check": ("Next routine check", "Próxima comprobación rutinaria"),
            "installed": ("Installed", "Instalada"),
            "last_calibrations": ("Last calibrations", "Últimas calibraciones"),
            "last_checks": ("Last checks", "Últimas comprobaciones"),
            "retired": ("Probes retired", "Sondas retiradas"),
            "validation": ("Validation", "Validación"),
            "check_interval_days": (
                "Days between routine checks",
                "Días entre comprobaciones rutinarias",
            ),
        },
    }
ENTITIES["sensor"]["open_tasks"] = {
    "name": ("Tasks for you", "Tareas para ti"),
    "attributes": {"tasks": ("Tasks", "Tareas")},
}
ENTITIES["sensor"]["calibration_assistant"] = {
    "name": ("Calibration assistant", "Asistente de calibración"),
    "state": {
        "idle": ("Idle", "En reposo"),
        "prepare": ("Put the probe in the solution", "Pon la sonda en la solución"),
        "settling": ("Waiting for a stable reading", "Esperando una lectura estable"),
        "slow": ("The probe is slow", "La sonda es lenta"),
        "rinse": ("Rinse and next solution", "Aclara y siguiente solución"),
        "done": ("Done", "Terminado"),
        "cancelled": ("Cancelled", "Cancelado"),
        "failed": ("Failed", "Ha fallado"),
    },
    "attributes": {
        "probe": {"name": ("Probe", "Sonda"), "state": SELECTORS["probe"]},
        "mode": {"name": ("Mode", "Modo"), "state": SELECTORS["calibration_mode"]},
        "points": ("Solutions", "Soluciones"),
        "point": ("Solution now", "Solución actual"),
        "step": ("Step", "Paso"),
        "steps": ("Steps", "Pasos"),
        "instructions": ("What to do", "Qué hacer"),
        "reading": ("Reading", "Lectura"),
        "elapsed_s": ("Seconds in the solution", "Segundos en la solución"),
        "readings": ("Readings of each solution", "Lecturas de cada solución"),
        "result": ("Result", "Resultado"),
        "started_at": ("Started at", "Empezado a las"),
    },
}
ENTITIES["button"].update(
    {
        "ph_calibrate": {"name": ("Calibrate probe", "Calibrar sonda")},
        "orp_calibrate": {"name": ("Calibrate probe", "Calibrar sonda")},
        "ph_check": {"name": ("Check in pH 7", "Comprobar en pH 7")},
        "orp_check": {"name": ("Check in the standard", "Comprobar en el patrón")},
        "calibration_next": {
            "name": ("Calibration: next step", "Calibración: siguiente paso")
        },
        "calibration_cancel": {
            "name": ("Calibration: cancel", "Calibración: cancelar")
        },
    }
)
ENTITIES["todo"] = {"tasks": {"name": ("Pool tasks", "Tareas de la piscina")}}
ENTITIES["calendar"] = {"maintenance": {"name": ("Maintenance", "Mantenimiento")}}
SERVICES["new_probe"]["fields"].update(
    {
        "probe_type": (
            ("Type", "Tipo"),
            (
                "Type of the new probe; it sets its life and its intervals. Empty: the one configured.",
                "Tipo de la sonda nueva; fija su vida y sus intervalos. Vacío: el configurado.",
            ),
        ),
        "model": (
            ("Model", "Modelo"),
            (
                "Model of the probe, for the history (optional).",
                "Modelo de la sonda, para el historial (opcional).",
            ),
        ),
    }
)
SERVICES["calibrate_probe"] = {
    "name": ("Calibrate a probe", "Calibrar una sonda"),
    "description": (
        "Starts the calibration assistant: it tells you each step, waits for a stable reading in each solution, presses the calibration button of the controller and works out the health of the probe. The pump is kept stopped and the product is not dosed while it runs. With mode check nothing is calibrated: the reading in the standard is compared with its value.",
        "Inicia el asistente de calibración: te dice cada paso, espera una lectura estable en cada solución, pulsa el botón de calibración del controlador y calcula la salud de la sonda. Mientras dura, la bomba se mantiene parada y no se dosifica el producto. Con el modo comprobar no se calibra nada: se compara la lectura en el patrón con su valor.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "probe": PROBE_FIELD,
        "mode": (
            ("Mode", "Modo"),
            ("Calibrate, or check only.", "Calibrar, o solo comprobar."),
        ),
        "points": (
            ("Solutions", "Soluciones"),
            (
                "pH solutions to use, the midpoint first. Default 7 and 4; 10 can be added. For ORP, the value of the solution (default the one in the options).",
                "Soluciones de pH a usar, empezando por el punto medio. Por defecto 7 y 4; se puede añadir 10. Para ORP, el valor de la solución (por defecto el de las opciones).",
            ),
        ),
    },
}
SERVICES["calibration_next"] = {
    "name": ("Calibration: next step", "Calibración: siguiente paso"),
    "description": (
        "Tells the assistant the probe is in the solution, or goes on with the last reading of a slow probe.",
        "Indica al asistente que la sonda está en la solución, o sigue con la última lectura de una sonda lenta.",
    ),
    "fields": {"config_entry_id": ENTRY_FIELD},
}
SERVICES["calibration_cancel"] = {
    "name": ("Calibration: cancel", "Calibración: cancelar"),
    "description": (
        "Stops the calibration or check under way; nothing is kept and the pump is released.",
        "Detiene la calibración o comprobación en curso; no se guarda nada y la bomba queda libre.",
    ),
    "fields": {"config_entry_id": ENTRY_FIELD},
}
EXCEPTIONS.update(
    {
        "calibration_running": (
            "A calibration is already under way.",
            "Ya hay una calibración en curso.",
        ),
        "calibration_no_probe": (
            "The {probe} probe is not configured.",
            "La sonda {probe} no está configurada.",
        ),
        "calibration_no_button": (
            "There is no calibration button of the controller for {points}: add it in the options (controller).",
            "No hay botón de calibración del controlador para {points}: añádelo en las opciones (controlador).",
        ),
        "calibration_points": (
            "Unknown pH solution: {points}. Use 7, 4 or 10.",
            "Solución de pH desconocida: {points}. Usa 7, 4 o 10.",
        ),
        "calibration_not_waiting": (
            "The assistant is not waiting for you now.",
            "El asistente no te está esperando ahora.",
        ),
        "calibration_not_running": (
            "No calibration is under way.",
            "No hay ninguna calibración en curso.",
        ),
        "calibration_no_reading": (
            "There is no reading to go on with.",
            "No hay ninguna lectura con la que seguir.",
        ),
    }
)

# --- 0.8.6: the test kit read from a photo ---------------------------------
STEPS["kit_photo"] = (
    ("Test kit: reading it from a photo", "Kit de análisis: leerlo con una foto"),
    (
        "Take a photo of the comparator kit from the PoolWise card (Analyse kit photo) and PoolWise tells the pH and the free chlorine by comparing the colour of each tube with the strips printed next to it. Tips for the photo: daylight without direct sun, a white background, no shadows or reflections, each tube in front of its strips, and the camera straight on. Nothing is logged until you confirm it.",
        "Haz una foto del kit comparador desde la tarjeta de PoolWise (Analizar foto del kit) y PoolWise te dice el pH y el cloro libre comparando el color de cada tubo con las franjas impresas a su lado. Consejos para la foto: luz de día sin sol directo, fondo blanco, sin sombras ni reflejos, cada tubo delante de sus franjas y la cámara de frente. No se anota nada hasta que lo confirmas.",
    ),
)
MENU_STEPS = (
    *MENU_STEPS[: MENU_STEPS.index("lifecycle") + 1],
    "kit_photo",
    *MENU_STEPS[MENU_STEPS.index("lifecycle") + 1 :],
)
FIELDS.update(
    {
        "kit_profile": (
            ("Kind of kit", "Tipo de kit"),
            (
                "The reagents of your kit. OTO turns the chlorine tube yellow and DPD turns it pink; both read the pH with phenol red. Default: OTO and phenol red.",
                "Los reactivos de tu kit. El OTO pone amarillo el tubo de cloro y el DPD lo pone rosa; los dos leen el pH con rojo fenol. Por defecto: OTO y rojo fenol.",
            ),
        ),
        "kit_chlorine_scale": (
            ("Chlorine scale", "Escala de cloro"),
            (
                "Values printed on the strips of the chlorine tube, from the lowest to the highest, separated by spaces. Empty: the usual ones of the kind of kit (OTO: 0.3 0.5 1.0 1.5 3.0; DPD: 0.5 1.0 1.5 2.0 3.0).",
                "Valores impresos en las franjas del tubo de cloro, de menor a mayor, separados por espacios. Vacío: los habituales del tipo de kit (OTO: 0,3 0,5 1,0 1,5 3,0; DPD: 0,5 1,0 1,5 2,0 3,0).",
            ),
        ),
        "kit_ph_scale": (
            ("pH scale", "Escala de pH"),
            (
                "Values printed on the strips of the pH tube, from the lowest to the highest, separated by spaces. Empty: 6.8 7.2 7.6 7.8 8.2.",
                "Valores impresos en las franjas del tubo de pH, de menor a mayor, separados por espacios. Vacío: 6,8 7,2 7,6 7,8 8,2.",
            ),
        ),
        "kit_photo_ai_task": (
            (
                "AI task to read the photo as well",
                "Tarea de IA que también lee la foto",
            ),
            (
                "Optional. An AI Task entity that accepts images: the photo is sent to it and its reading is shown next to the one PoolWise works out by itself. If the two do not agree within the doubt of the kit, the reading cannot be logged and you are asked for another photo. Empty: only the local method, and the photo never leaves Home Assistant.",
                "Opcional. Una entidad de AI Task que acepte imágenes: se le envía la foto y su lectura se muestra junto a la que calcula PoolWise por sí mismo. Si las dos no coinciden dentro de la incertidumbre del kit, la lectura no se puede anotar y se te pide otra foto. Vacío: solo el método local, y la foto no sale de Home Assistant.",
            ),
        ),
        "kit_photo_auto_log": (
            (
                "Log by itself when both methods agree",
                "Anotar solo cuando ambos métodos coinciden",
            ),
            (
                "With an AI task set: when the photo is good and both readings agree, the reading is logged without asking. Off by default: nothing is logged until you press Log.",
                "Con una tarea de IA configurada: si la foto es buena y las dos lecturas coinciden, la lectura se anota sin preguntar. Desactivado por defecto: no se anota nada hasta que pulsas Anotar.",
            ),
        ),
        "kit_photo_keep_minutes": (
            ("Keep the photo for", "Conservar la foto durante"),
            (
                "Minutes a photo stays in memory after it is logged or discarded. 0 (default): it is deleted at once. A photo that is neither logged nor discarded is deleted after 15 minutes. Photos are never written to the configuration folder.",
                "Minutos que una foto sigue en memoria después de anotarla o descartarla. 0 (por defecto): se borra al momento. Una foto que ni se anota ni se descarta se borra a los 15 minutos. Las fotos nunca se guardan en la carpeta de configuración.",
            ),
        ),
    }
)
SELECTORS["kit_profile"] = {
    "oto_phenol_red": ("OTO (yellow) and phenol red", "OTO (amarillo) y rojo fenol"),
    "dpd_phenol_red": ("DPD (pink) and phenol red", "DPD (rosa) y rojo fenol"),
}
SELECTORS["reading_source"] = {
    "kit": ("Test kit, read by eye", "Kit, leído a ojo"),
    "photo": ("Photo of the test kit", "Foto del kit"),
}
ERRORS["kit_scale"] = (
    "Write two or more values that go up, separated by spaces.",
    "Escribe dos o más valores de menor a mayor, separados por espacios.",
)
SERVICES["log_water_test"]["fields"]["source"] = (
    ("Source", "Origen"),
    (
        "Where the values come from: the kit read by eye (default) or a photo of the kit. It is kept with the check in the history of the probe.",
        "De dónde salen los valores: el kit leído a ojo (por defecto) o una foto del kit. Se guarda con la comprobación en el historial de la sonda.",
    ),
)
SERVICES["analyze_kit_photo"] = {
    "name": ("Analyse a photo of the test kit", "Analizar una foto del kit"),
    "description": (
        "Reads the pH and the free chlorine from a photo of the comparator kit, taken from an image or camera entity or from a media file, and returns the reading with its doubt and the quality of the photo. It uses the positions of the tubes and the strips marked the last time from the card, unless they are given. Nothing is logged, unless the option to log by itself when both methods agree is on.",
        "Lee el pH y el cloro libre de una foto del kit comparador, tomada de una entidad de imagen o de cámara o de un fichero de medios, y devuelve la lectura con su incertidumbre y la calidad de la foto. Usa las posiciones de los tubos y las franjas marcadas la última vez desde la tarjeta, salvo que se indiquen. No se anota nada, salvo que esté activada la opción de anotar solo cuando ambos métodos coinciden.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "entity_id": (
            ("Image or camera", "Imagen o cámara"),
            (
                "Entity the photo is taken from.",
                "Entidad de la que se toma la foto.",
            ),
        ),
        "media": (
            ("Media file", "Fichero de medios"),
            (
                "Instead of an entity: a media source id of a local file, or a path Home Assistant is allowed to read.",
                "En lugar de una entidad: un identificador de medios de un fichero local, o una ruta que Home Assistant tenga permitido leer.",
            ),
        ),
        "positions": (
            ("Positions", "Posiciones"),
            (
                "Centre of each tube and of each strip, as fractions of the width and the height of the photo: under ph and under free_chlorine, a tube [x, y] and a list of strips [[x, y], ...] from the lowest value to the highest. Empty: the ones marked the last time from the card.",
                "Centro de cada tubo y de cada franja, como fracciones del ancho y del alto de la foto: dentro de ph y de free_chlorine, un tube [x, y] y una lista strips [[x, y], ...] de menor a mayor valor. Vacío: las marcadas la última vez desde la tarjeta.",
            ),
        ),
    },
}
EXCEPTIONS.update(
    {
        "kit_photo_invalid": (
            "That file is not an image PoolWise can read.",
            "Ese fichero no es una imagen que PoolWise pueda leer.",
        ),
        "kit_photo_too_large": (
            "The image is too large (20 MB at most).",
            "La imagen es demasiado grande (20 MB como máximo).",
        ),
        "kit_photo_not_found": (
            "That photo is no longer kept: take it again.",
            "Esa foto ya no se conserva: hazla otra vez.",
        ),
        "kit_photo_no_template": (
            "The positions of the tubes and the strips are not known yet: analyse a photo from the PoolWise card once and mark them, or give them in positions.",
            "Aún no se conocen las posiciones de los tubos y las franjas: analiza una foto desde la tarjeta de PoolWise una vez y márcalas, o indícalas en positions.",
        ),
        "kit_photo_positions": (
            "The positions do not fit the kit: one for each tube and one for each strip of its scale, between 0 and 1.",
            "Las posiciones no corresponden al kit: una por cada tubo y una por cada franja de su escala, entre 0 y 1.",
        ),
        "kit_photo_no_image": (
            "Give an image or camera entity, or a media file.",
            "Indica una entidad de imagen o de cámara, o un fichero de medios.",
        ),
        "kit_photo_source": (
            "The image could not be read from {source}.",
            "No se ha podido leer la imagen de {source}.",
        ),
        "kit_photo_path_not_allowed": (
            "Home Assistant is not allowed to read {source}: add its folder to allowlist_external_dirs or use the media folder.",
            "Home Assistant no tiene permitido leer {source}: añade su carpeta a allowlist_external_dirs o usa la carpeta de medios.",
        ),
    }
)

# --- 0.8.7: weather episodes and the cleaning mode --------------------------
STEPS["weather"] = (
    ("Weather episodes", "Episodios meteorológicos"),
    (
        "PoolWise looks ahead for heavy rain, thunderstorms, mud rain, strong wind, heat and frost, and adjusts the plan before, during and after each one. It reads the forecast of the weather entity (set it under Environment), official warnings from the entities given here and, if you give a key, from AEMET OpenData, and the Saharan dust forecast from Open-Meteo (CAMS), which needs no key. Every source is optional: one that fails is left out and shown in the diagnostics. What only you can do (cleaning the filter, emptying the baskets, vacuuming) arrives as a task. AEMET OpenData: {aemet_key}.",
        "PoolWise se adelanta a la lluvia fuerte, las tormentas, la lluvia de barro, el viento fuerte, el calor y las heladas, y ajusta el plan antes, durante y después de cada episodio. Lee la previsión de la entidad meteorológica (se elige en Entorno), los avisos oficiales de las entidades indicadas aquí y, si das una clave, de AEMET OpenData, y la previsión de polvo sahariano de Open-Meteo (CAMS), que no necesita clave. Todas las fuentes son opcionales: la que falla se deja fuera y se ve en los diagnósticos. Lo que solo puedes hacer tú (limpiar el filtro, vaciar los cestos, pasar el limpiafondos) te llega como tarea. AEMET OpenData: {aemet_key}.",
    ),
)
STEPS["cleaning"] = (
    ("Cleaning mode", "Modo limpieza"),
    (
        "The cleaning mode guides you step by step while you vacuum the pool or backwash the filter: it keeps the pump running while you vacuum, stops it before every move of the multiport valve and doses nothing meanwhile. Start it from the card, the buttons or the poolwise.start_cleaning action.",
        "El modo limpieza te guía paso a paso mientras pasas el limpiafondos o lavas el filtro: mantiene la bomba en marcha mientras aspiras, la para antes de cada cambio de la válvula selectora y no dosifica nada entretanto. Se inicia desde la tarjeta, los botones o la acción poolwise.start_cleaning.",
    ),
)
MENU_STEPS = (
    *MENU_STEPS[: MENU_STEPS.index("care") + 1],
    "weather",
    *MENU_STEPS[MENU_STEPS.index("care") + 1 : MENU_STEPS.index("filter") + 1],
    "cleaning",
    *MENU_STEPS[MENU_STEPS.index("filter") + 1 :],
)
FIELDS.update(
    {
        "weather_alert_entities": (
            ("Official warning entities", "Entidades de avisos oficiales"),
            (
                "Optional. One or more entities with official weather warnings, for example the binary sensor of the MeteoAlarm integration. PoolWise reads the kind, the level and the times of the warning from their attributes. Empty: no warnings from entities.",
                "Opcional. Una o más entidades con avisos meteorológicos oficiales, por ejemplo el sensor binario de la integración MeteoAlarm. PoolWise lee de sus atributos el tipo, el nivel y las horas del aviso. Vacío: sin avisos de entidades.",
            ),
        ),
        "aemet_api_key": (
            ("AEMET OpenData key", "Clave de AEMET OpenData"),
            (
                "Optional, for Spain. Your own free key from AEMET OpenData: with it PoolWise reads the official warnings every 30 minutes. The stored key is never shown: leave this empty to keep it, or paste a new one to replace it. With no key stored, AEMET is not asked.",
                "Opcional, para España. Tu propia clave gratuita de AEMET OpenData: con ella PoolWise lee los avisos oficiales cada 30 minutos. La clave guardada no se muestra nunca: déjalo vacío para conservarla, o pega una nueva para sustituirla. Sin clave guardada no se consulta a AEMET.",
            ),
        ),
        "aemet_zone": (
            ("AEMET warning zone", "Zona de avisos de AEMET"),
            (
                "The six digits of your warning zone in AEMET's warnings (for example 722802). Only the warnings of that zone count. Empty: every warning of the country counts, which is rarely what you want.",
                "Los seis dígitos de tu zona de avisos de AEMET (por ejemplo 722802). Solo cuentan los avisos de esa zona. Vacío: cuentan todos los avisos del país, que casi nunca es lo que quieres.",
            ),
        ),
        "weather_dust": (
            ("Saharan dust forecast", "Previsión de polvo sahariano"),
            (
                "Reads the dust and the aerosol optical depth forecast from Open-Meteo Air Quality (CAMS) for the location of Home Assistant, rounded to about 1 km, every 3 hours at most and with no key. It needs a weather entity, because mud rain is dust together with rain. On by default.",
                "Lee la previsión de polvo y de espesor óptico de aerosoles de Open-Meteo Air Quality (CAMS) para la ubicación de Home Assistant, redondeada a 1 km aproximadamente, cada 3 horas como mucho y sin clave. Necesita una entidad meteorológica, porque la lluvia de barro es polvo junto con lluvia. Activado por defecto.",
            ),
        ),
        "weather_lead_hours": (
            ("Prepare this long before", "Preparar con esta antelación"),
            (
                "Hours before an episode at which PoolWise starts to prepare: chlorine towards the top of its range, the task of cleaning the filter, the notice. Default: 24 h.",
                "Horas antes de un episodio a las que PoolWise empieza a prepararse: cloro hacia la parte alta de su rango, la tarea de limpiar el filtro, el aviso. Por defecto: 24 h.",
            ),
        ),
        "weather_rain_hour": (
            ("Heavy rain: per hour", "Lluvia fuerte: por hora"),
            (
                "Forecast rain in one hour from which it counts as heavy rain. Default: 8 mm/h.",
                "Lluvia prevista en una hora a partir de la cual cuenta como lluvia fuerte. Por defecto: 8 mm/h.",
            ),
        ),
        "weather_rain_day": (
            ("Heavy rain: per day", "Lluvia fuerte: por día"),
            (
                "Forecast rain in a day from which it counts as heavy rain. Default: 20 mm.",
                "Lluvia prevista en un día a partir de la cual cuenta como lluvia fuerte. Por defecto: 20 mm.",
            ),
        ),
        "weather_dust_threshold": (
            ("Mud rain: dust", "Lluvia de barro: polvo"),
            (
                "Dust in the air from which rain counts as mud rain. Default: 100 µg/m³.",
                "Polvo en el aire a partir del cual la lluvia cuenta como lluvia de barro. Por defecto: 100 µg/m³.",
            ),
        ),
        "weather_mud_hours": (
            (
                "Mud rain: hours between dust and rain",
                "Lluvia de barro: horas entre polvo y lluvia",
            ),
            (
                "Rain this close to the dust still brings it down as mud. Dust with no rain near it is not mud rain. Default: 6 h.",
                "La lluvia así de cerca del polvo todavía lo baja como barro. El polvo sin lluvia cerca no es lluvia de barro. Por defecto: 6 h.",
            ),
        ),
        "weather_gust": (
            ("Strong wind: gusts", "Viento fuerte: rachas"),
            (
                "Forecast gusts from which it counts as strong wind. Default: 60 km/h.",
                "Rachas previstas a partir de las cuales cuenta como viento fuerte. Por defecto: 60 km/h.",
            ),
        ),
        "weather_heat": (
            ("Heat: temperature", "Calor: temperatura"),
            (
                "Forecast air temperature from which it counts as a heat episode. Default: 35 °C.",
                "Temperatura del aire prevista a partir de la cual cuenta como episodio de calor. Por defecto: 35 °C.",
            ),
        ),
        "weather_uv": (
            ("Heat: UV index", "Calor: índice UV"),
            (
                "Forecast UV index from which it counts as a heat episode too. Default: 11.",
                "Índice UV previsto a partir del cual cuenta también como episodio de calor. Por defecto: 11.",
            ),
        ),
        "weather_extra_hours": (
            ("Extra hours for an episode", "Horas extra por episodio"),
            (
                "Filtration hours added for a medium episode: half for a low one, one and a half times for a high one, and corrected with what earlier episodes of the same kind needed. They are added to the hours of the day, so they follow your energy policy. Default: 1 h.",
                "Horas de filtración que se añaden por un episodio medio: la mitad si es bajo, vez y media si es alto, y corregidas con lo que necesitaron episodios anteriores del mismo tipo. Se suman a las horas del día, así que siguen tu política de energía. Por defecto: 1 h.",
            ),
        ),
        "weather_storm_stop": (
            ("Stop during a thunderstorm", "Parar durante una tormenta"),
            (
                "Stops the pump and the dosing while a thunderstorm is overhead and resumes when it is over. It never replaces a stop set for another reason. On by default.",
                "Para la bomba y la dosificación mientras hay tormenta encima y reanuda cuando pasa. Nunca sustituye a una parada puesta por otro motivo. Activado por defecto.",
            ),
        ),
        "pool_cover": (
            ("I have a cover", "Tengo cubierta"),
            (
                "With a cover, PoolWise asks you to put it on before heavy rain, mud rain or strong wind. Off by default: you are never asked to cover the pool.",
                "Con cubierta, PoolWise te pide ponerla antes de la lluvia fuerte, la lluvia de barro o el viento fuerte. Desactivado por defecto: nunca se te pide cubrir la piscina.",
            ),
        ),
        "cleaning_hold_hours": (
            ("Time to vacuum", "Tiempo para pasar el limpiafondos"),
            (
                "Hours the pump is kept running while you vacuum. Press Next for the same time again. Default: 3 h.",
                "Horas que la bomba se mantiene en marcha mientras pasas el limpiafondos. Pulsa Siguiente para tener otra vez el mismo tiempo. Por defecto: 3 h.",
            ),
        ),
        "backwash_seconds": (
            ("Backwash time", "Tiempo de lavado"),
            (
                "Seconds the pump runs with the multiport valve on backwash. Default: 120 s.",
                "Segundos que la bomba funciona con la válvula selectora en lavado. Por defecto: 120 s.",
            ),
        ),
        "rinse_seconds": (
            ("Rinse time", "Tiempo de enjuague"),
            (
                "Seconds the pump runs with the multiport valve on rinse. Default: 30 s.",
                "Segundos que la bomba funciona con la válvula selectora en enjuague. Por defecto: 30 s.",
            ),
        ),
    }
)
ERRORS["aemet_zone"] = (
    "The warning zone is six digits, for example 722802.",
    "La zona de avisos son seis dígitos, por ejemplo 722802.",
)
SELECTORS["cleaning_mode"] = {
    "vacuum": ("Vacuum through the filter", "Limpiafondos a través del filtro"),
    "vacuum_to_waste": ("Vacuum to waste", "Limpiafondos a desagüe"),
    "backwash": ("Backwash and rinse the filter", "Lavado y enjuague del filtro"),
}
FILTRATION_REASON_STATES["weather"] = ("Weather episode", "Episodio meteorológico")
CHEMISTRY_STATUS_STATES.update(
    {
        "rain_pause": ("Paused while it rains", "En pausa mientras llueve"),
        "cleaning": ("Paused for the cleaning", "En pausa por la limpieza"),
    }
)
_RISK_STATES: dict[str, Pair] = {
    "none": ("None", "Ninguno"),
    "low": ("Low", "Bajo"),
    "medium": ("Medium", "Medio"),
    "high": ("High", "Alto"),
}
ENTITIES["sensor"]["weather_risk"] = {
    "name": ("Weather risk", "Riesgo meteorológico"),
    "state": _RISK_STATES,
    "attributes": {
        "summary": ("Change of plan", "Cambio de plan"),
        "episodes": ("Episodes", "Episodios"),
        "alerts": ("Official warnings", "Avisos oficiales"),
        "adjustments": ("Adjustments", "Ajustes"),
        "sources": ("Sources", "Fuentes"),
    },
}
ENTITIES["sensor"]["cleaning_assistant"] = {
    "name": ("Cleaning mode", "Modo limpieza"),
    "state": {
        "idle": ("Idle", "En reposo"),
        "valves": (
            "Set the valves for the vacuum",
            "Prepara las válvulas del limpiafondos",
        ),
        "to_waste": ("Put the valve on waste", "Pon la válvula en desagüe"),
        "vacuuming": ("Vacuuming", "Pasando el limpiafondos"),
        "restore": ("Put the valves back", "Deja las válvulas como estaban"),
        "from_waste": (
            "Put the valve back on filter",
            "Vuelve a poner la válvula en filtración",
        ),
        "to_backwash": ("Put the valve on backwash", "Pon la válvula en lavado"),
        "backwashing": ("Backwashing", "Lavando"),
        "to_rinse": ("Put the valve on rinse", "Pon la válvula en enjuague"),
        "rinsing": ("Rinsing", "Enjuagando"),
        "to_filter": (
            "Put the valve back on filter",
            "Vuelve a poner la válvula en filtración",
        ),
        "done": ("Done", "Terminado"),
        "cancelled": ("Cancelled", "Cancelado"),
    },
    "attributes": {
        "mode": {"name": ("Mode", "Modo"), "state": SELECTORS["cleaning_mode"]},
        "step": ("Step", "Paso"),
        "steps": ("Steps", "Pasos"),
        "instructions": ("What to do now", "Qué hacer ahora"),
        "waiting": ("Waiting for you", "Esperándote"),
        "pump_held_stopped": ("Pump held stopped", "Bomba retenida parada"),
        "ends_at": ("Ends at", "Termina a las"),
        "started_at": ("Started at", "Iniciada a las"),
        "power_drop": ("Pump power dropped", "Caída de potencia de la bomba"),
        "problem": ("Problem", "Problema"),
        "vacuum_wanted": ("Vacuum pending", "Limpiafondos pendiente"),
        "vacuum_asked_again_at": ("Asked again at", "Se vuelve a pedir"),
        "backwash_due": ("Backwash due", "Lavado pendiente"),
        "last": ("Last cleaning", "Última limpieza"),
    },
}
ENTITIES["button"].update(
    {
        "cleaning_start": {
            "name": ("Start the cleaning mode", "Iniciar el modo limpieza")
        },
        "cleaning_start_waste": {
            "name": ("Start vacuuming to waste", "Iniciar limpiafondos a desagüe")
        },
        "backwash_start": {
            "name": ("Start a guided backwash", "Iniciar un lavado guiado")
        },
        "cleaning_next": {"name": ("Cleaning: next step", "Limpieza: siguiente paso")},
        "cleaning_stop": {"name": ("Stop the cleaning", "Parar la limpieza")},
        "cleaning_floor_clean": {
            "name": ("The floor is clean", "El fondo está limpio")
        },
        "mud_rain_happened": {"name": ("It rained mud", "Ha llovido barro")},
    }
)
SERVICES.update(
    {
        "start_cleaning": {
            "name": ("Start the cleaning mode", "Iniciar el modo limpieza"),
            "description": (
                "Starts a guided cleaning: vacuuming through the filter, vacuuming to waste, or a backwash and rinse of the filter. Nothing is dosed until it ends, and the pump is stopped before every move of the multiport valve. While the floor is being vacuumed, calling it again gives the time again.",
                "Inicia una limpieza guiada: limpiafondos a través del filtro, limpiafondos a desagüe, o lavado y enjuague del filtro. No se dosifica nada hasta que termina, y la bomba se para antes de cada cambio de la válvula selectora. Mientras se pasa el limpiafondos, llamarla otra vez renueva el tiempo.",
            ),
            "fields": {
                "config_entry_id": ENTRY_FIELD,
                "mode": (
                    ("Mode", "Modo"),
                    (
                        "What to clean. Default: vacuum through the filter.",
                        "Qué se limpia. Por defecto: limpiafondos a través del filtro.",
                    ),
                ),
            },
        },
        "cleaning_next": {
            "name": ("Cleaning: next step", "Limpieza: siguiente paso"),
            "description": (
                "Says that the step the cleaning mode is waiting for is done. While vacuuming, it gives the time to vacuum again.",
                "Indica que el paso que espera el modo limpieza está hecho. Mientras se pasa el limpiafondos, renueva el tiempo.",
            ),
            "fields": {"config_entry_id": ENTRY_FIELD},
        },
        "stop_cleaning": {
            "name": ("Stop the cleaning mode", "Parar el modo limpieza"),
            "description": (
                "Ends the cleaning from wherever it is. If the valves were moved, it goes to the step that puts them back, with the pump stopped when the multiport valve is involved, and ends when you confirm it.",
                "Termina la limpieza desde donde esté. Si se movieron válvulas, pasa al paso que las deja como estaban, con la bomba parada cuando interviene la válvula selectora, y termina cuando lo confirmas.",
            ),
            "fields": {
                "config_entry_id": ENTRY_FIELD,
                "floor_clean": (
                    ("The floor is clean", "El fondo está limpio"),
                    (
                        "Says the floor is clean, so that vacuuming is not asked again the next day. Default: no.",
                        "Indica que el fondo está limpio, para que no se vuelva a pedir el limpiafondos al día siguiente. Por defecto: no.",
                    ),
                ),
            },
        },
        "report_mud_rain": {
            "name": ("Report mud rain", "Indicar lluvia de barro"),
            "description": (
                "Confirms or discards a mud rain that PoolWise could not confirm by itself, or reports one it did not see coming. If it happened, the recovery and the task of vacuuming follow.",
                "Confirma o descarta una lluvia de barro que PoolWise no ha podido confirmar por sí mismo, o indica una que no vio venir. Si ocurrió, siguen la recuperación y la tarea de pasar el limpiafondos.",
            ),
            "fields": {
                "config_entry_id": ENTRY_FIELD,
                "happened": (
                    ("It happened", "Ha ocurrido"),
                    (
                        "Whether it rained mud. Default: yes.",
                        "Si ha llovido barro. Por defecto: sí.",
                    ),
                ),
            },
        },
    }
)
EXCEPTIONS.update(
    {
        "cleaning_running": (
            "A cleaning is already under way: finish or stop it first.",
            "Ya hay una limpieza en marcha: termínala o párala antes.",
        ),
        "cleaning_mode": (
            "That cleaning mode does not exist: use vacuum, vacuum_to_waste or backwash.",
            "Ese modo de limpieza no existe: usa vacuum, vacuum_to_waste o backwash.",
        ),
        "cleaning_safety_stop": (
            "The pump is stopped for another reason (a safety stop, a storm or a calibration): the cleaning cannot start until it is over.",
            "La bomba está parada por otro motivo (parada de seguridad, tormenta o calibración): la limpieza no puede empezar hasta que termine.",
        ),
        "cleaning_not_waiting": (
            "The cleaning is not waiting for you now.",
            "La limpieza no está esperándote ahora.",
        ),
        "cleaning_not_running": (
            "There is no cleaning under way.",
            "No hay ninguna limpieza en marcha.",
        ),
        "dose_cleaning": (
            "Nothing is dosed during the cleaning mode.",
            "No se dosifica nada durante el modo limpieza.",
        ),
    }
)

# --- 0.8.8: large doses by hand wait for a reference ------------------------
EXCEPTIONS.update(
    {
        "task_dose_withdrawn": (
            "PoolWise no longer asks for this dose, so nothing was logged. If you did add product, log it with poolwise.log_manual_dose.",
            "PoolWise ya no pide esta dosis, así que no se ha anotado nada. Si has añadido producto, anótalo con poolwise.log_manual_dose.",
        ),
        "task_dose_changed": (
            "The amount has changed and nothing was logged. The task now says: {task}. Mark it as done again if that is what you added, or log what you added with poolwise.log_manual_dose.",
            "La cantidad ha cambiado y no se ha anotado nada. La tarea dice ahora: {task}. Márcala otra vez como hecha si eso es lo que has añadido, o anota lo que has añadido con poolwise.log_manual_dose.",
        ),
    }
)

# --- 0.8.9: what the pool costs, and the cheapest way to keep the water well -
STEPS["cost"] = (
    ("Cost", "Coste"),
    (
        "PoolWise keeps the water as well as it can, and among the ways of doing so it chooses the cheapest. Give it the prices of the electricity (what you pay and what your surplus is paid at) and it counts what the pump and every product cost, values the solar energy the pump uses at the price of the surplus, and shows the cheapest hours for what the sun does not cover. The prices of the products are set in their own numbers (price and size of the package), or with a sensor of yours here. Cost never lowers the quality: the guaranteed hours, the minimum circulation and the frost protection stay as they are. Everything here is optional; without prices the cost sensors have no value.",
        "PoolWise mantiene el agua lo mejor posible y, entre las formas de conseguirlo, elige la más barata. Dale los precios de la electricidad (lo que pagas y lo que te pagan por los excedentes) y cuenta lo que cuestan la bomba y cada producto, valora la energía solar que usa la bomba al precio de los excedentes y muestra las horas más baratas para lo que no cubre el sol. Los precios de los productos se ponen en sus propios números (precio y tamaño del envase), o con un sensor tuyo aquí. El coste nunca baja la calidad: las horas garantizadas, la recirculación mínima y la protección antiheladas siguen como están. Todo es opcional; sin precios, los sensores de coste quedan sin valor.",
    ),
)
MENU_STEPS = (*MENU_STEPS, "cost")
FIELDS.update(
    {
        "price_buy_sensor": (
            ("Electricity price sensor", "Sensor del precio de la electricidad"),
            (
                "Optional. What you pay for a kWh from the grid, in your currency per kWh. If the sensor has the attributes price_00h … price_23h (as the ESIOS/PVPC ones do), they are used as the prices of every hour of the day; otherwise only its value now.",
                "Opcional. Lo que pagas por un kWh de la red, en tu moneda por kWh. Si el sensor tiene los atributos price_00h … price_23h (como los de ESIOS/PVPC), se usan como precios de cada hora del día; si no, solo su valor actual.",
            ),
        ),
        "price_buy_fixed": (
            ("Fixed electricity price", "Precio fijo de la electricidad"),
            (
                "Optional. Used when there is no price sensor, or while it has no value. In your currency per kWh.",
                "Opcional. Se usa cuando no hay sensor de precio, o mientras no tenga valor. En tu moneda por kWh.",
            ),
        ),
        "price_sell_sensor": (
            ("Surplus price sensor", "Sensor del precio de los excedentes"),
            (
                "Optional. What your solar surplus is paid at, in your currency per kWh. The solar energy the pump uses is valued at this price (what you no longer earn), not at zero. Hourly attributes are used as for the electricity price.",
                "Opcional. Lo que te pagan por los excedentes solares, en tu moneda por kWh. La energía solar que usa la bomba se valora a este precio (lo que dejas de cobrar), no a cero. Los atributos por hora se usan igual que en el precio de la electricidad.",
            ),
        ),
        "price_sell_fixed": (
            ("Fixed surplus price", "Precio fijo de los excedentes"),
            (
                "Optional. Used when there is no surplus price sensor, or while it has no value. In your currency per kWh.",
                "Opcional. Se usa cuando no hay sensor del precio de los excedentes, o mientras no tenga valor. En tu moneda por kWh.",
            ),
        ),
        "grid_power_sensor": (
            ("Grid power sensor", "Sensor de potencia de red"),
            (
                "Optional. Power at the meter: positive when you buy, negative when you export. While you export with the pump running, the pump runs on the sun; while you buy less than the pump takes, the rest of it does. Without it PoolWise uses what SolarSplit says about the pump, and without either all its energy counts as bought.",
                "Opcional. Potencia en el contador: positiva cuando compras, negativa cuando viertes. Mientras viertes con la bomba en marcha, la bomba funciona con el sol; mientras compras menos de lo que gasta la bomba, el resto es solar. Sin él PoolWise usa lo que SolarSplit dice de la bomba, y sin ninguno de los dos toda su energía cuenta como comprada.",
            ),
        ),
        "pump_nominal_power": (
            ("Nominal pump power", "Potencia nominal de la bomba"),
            (
                "Optional. Used to count the energy when there is no pump power sensor, or while it has no value.",
                "Opcional. Se usa para contar la energía cuando no hay sensor de potencia de la bomba, o mientras no tenga valor.",
            ),
        ),
        "cost_balance": (
            ("Balance hours and chlorine", "Equilibrar horas y cloro"),
            (
                "PoolWise keeps, every day, the hours filtered, the chlorine dosed, the water temperature and the UV. Once there is enough to tell how much chlorine an hour more of filtration saves, it adds hours when they cost less than that chlorine. It only ever adds hours, within the maximum; it never takes any from what the water needs. Off: it only keeps the data. Default: on.",
                "PoolWise guarda cada día las horas filtradas, el cloro dosificado, la temperatura del agua y el UV. Cuando hay datos suficientes para saber cuánto cloro ahorra una hora más de filtrado, añade horas si cuestan menos que ese cloro. Solo añade horas, dentro del máximo; nunca quita de las que necesita el agua. Desactivado: solo guarda los datos. Por defecto: activado.",
            ),
        ),
        "acid_price_sensor": (
            ("Price sensor: acid", "Sensor de precio: ácido"),
            (
                "Optional. An entity of yours with the price of a bottle of acid, used instead of PoolWise's own number. The size of the bottle stays in its number.",
                "Opcional. Una entidad tuya con el precio de una garrafa de ácido, que se usa en vez del número propio de PoolWise. El tamaño de la garrafa sigue en su número.",
            ),
        ),
        "chlorine_price_sensor": (
            ("Price sensor: chlorine", "Sensor de precio: cloro"),
            (
                "Optional. An entity of yours with the price of a bottle of chlorine, used instead of PoolWise's own number. The size of the bottle stays in its number.",
                "Opcional. Una entidad tuya con el precio de una garrafa de cloro, que se usa en vez del número propio de PoolWise. El tamaño de la garrafa sigue en su número.",
            ),
        ),
        "granular_price_sensor": (
            ("Price sensor: granular chlorine", "Sensor de precio: cloro granulado"),
            (
                "Optional. An entity of yours with the price of a tub of granular chlorine, used instead of PoolWise's own number. The size of the tub stays in its number.",
                "Opcional. Una entidad tuya con el precio de un bote de cloro granulado, que se usa en vez del número propio de PoolWise. El tamaño del bote sigue en su número.",
            ),
        ),
        "tablets_price_sensor": (
            ("Price sensor: tablets", "Sensor de precio: pastillas"),
            (
                "Optional. An entity of yours with the price of a tub of tablets, used instead of PoolWise's own number. The size of the tub stays in its number.",
                "Opcional. Una entidad tuya con el precio de un bote de pastillas, que se usa en vez del número propio de PoolWise. El tamaño del bote sigue en su número.",
            ),
        ),
        "ph_increaser_price_sensor": (
            ("Price sensor: pH increaser", "Sensor de precio: incrementador de pH"),
            (
                "Optional. An entity of yours with the price of a package of pH increaser, used instead of PoolWise's own number. The size of the package stays in its number.",
                "Opcional. Una entidad tuya con el precio de un envase de incrementador de pH, que se usa en vez del número propio de PoolWise. El tamaño del envase sigue en su número.",
            ),
        ),
    }
)
_PRICE_ATTRIBUTES: dict[str, Any] = {
    "unit_price": ("Price per unit", "Precio por unidad"),
    "unit": ("Unit", "Unidad"),
    "price_source": {
        "name": ("Price from", "Precio tomado de"),
        "state": {
            "own": ("This number", "Este número"),
            "sensor": ("Your sensor", "Tu sensor"),
        },
    },
}
ENTITIES["number"].update(
    {
        "acid_price": {
            "name": ("Acid price", "Precio de ácido"),
            "attributes": _PRICE_ATTRIBUTES,
        },
        "acid_package": {
            "name": ("Acid package size", "Tamaño del envase de ácido"),
            "attributes": _PRICE_ATTRIBUTES,
        },
        "chlorine_price": {
            "name": ("Chlorine price", "Precio de cloro"),
            "attributes": _PRICE_ATTRIBUTES,
        },
        "chlorine_package": {
            "name": ("Chlorine package size", "Tamaño del envase de cloro"),
            "attributes": _PRICE_ATTRIBUTES,
        },
        "granular_price": {
            "name": ("Granular chlorine price", "Precio de cloro granulado"),
            "attributes": _PRICE_ATTRIBUTES,
        },
        "granular_package": {
            "name": (
                "Granular chlorine package size",
                "Tamaño del envase de cloro granulado",
            ),
            "attributes": _PRICE_ATTRIBUTES,
        },
        "tablets_price": {
            "name": ("Tablets price", "Precio de pastillas"),
            "attributes": _PRICE_ATTRIBUTES,
        },
        "tablets_package": {
            "name": ("Tablets package size", "Tamaño del envase de pastillas"),
            "attributes": _PRICE_ATTRIBUTES,
        },
        "ph_increaser_price": {
            "name": ("pH increaser price", "Precio de incrementador de pH"),
            "attributes": _PRICE_ATTRIBUTES,
        },
        "ph_increaser_package": {
            "name": (
                "pH increaser package size",
                "Tamaño del envase de incrementador de pH",
            ),
            "attributes": _PRICE_ATTRIBUTES,
        },
    }
)
_COST_ATTRIBUTES: dict[str, Any] = {
    "electricity": ("Electricity", "Electricidad"),
    "electricity_grid": ("Electricity from the grid", "Electricidad de la red"),
    "electricity_solar": ("Solar energy used", "Energía solar usada"),
    "product": ("Products", "Productos"),
    "products": ("Cost by product", "Coste por producto"),
    "amounts": ("Amount by product", "Cantidad por producto"),
    "energy_kwh": ("Pump energy", "Energía de la bomba"),
    "grid_kwh": ("Energy from the grid", "Energía de la red"),
    "solar_kwh": ("Solar energy", "Energía solar"),
    "solar_share": ("Solar share", "Parte solar"),
    "currency": ("Currency", "Moneda"),
}
ENTITIES["sensor"].update(
    {
        "cost_today": {
            "name": ("Cost today", "Coste de hoy"),
            "attributes": {
                **_COST_ATTRIBUTES,
                "buy_price": (
                    "Electricity price now",
                    "Precio de la electricidad ahora",
                ),
                "sell_price": ("Surplus price now", "Precio de los excedentes ahora"),
                "month": ("This month", "Este mes"),
                "daily_average": ("Daily average", "Media diaria"),
                "now": ("Pump energy now", "Energía de la bomba ahora"),
                "unit_prices": ("Prices per unit", "Precios por unidad"),
            },
        },
        "cost_month": {
            "name": ("Cost this month", "Coste de este mes"),
            "attributes": _COST_ATTRIBUTES,
        },
        "cost_year": {
            "name": ("Cost this year", "Coste de este año"),
            "attributes": _COST_ATTRIBUTES,
        },
        "electricity_cost_today": {
            "name": ("Electricity cost today", "Coste de electricidad de hoy")
        },
        "product_cost_today": {
            "name": ("Product cost today", "Coste de producto de hoy")
        },
        "pump_energy_today": {"name": ("Pump energy today", "Energía de la bomba hoy")},
        "pump_solar_share": {"name": ("Pump solar share", "Parte solar de la bomba")},
        "cost_daily_average": {"name": ("Average daily cost", "Coste medio diario")},
        "cheapest_hours": {
            "name": ("Cheapest hours", "Horas más baratas"),
            "attributes": {
                "source": {
                    "name": ("Plan from", "Plan de"),
                    "state": {
                        "prices": ("The prices of the day", "Los precios del día"),
                        "energy_coordinator": ("SolarSplit", "SolarSplit"),
                    },
                },
                "hours_missing": (
                    "Guaranteed hours missing",
                    "Horas garantizadas que faltan",
                ),
                "hours_solar_expected": (
                    "Hours expected from the sun",
                    "Horas esperadas del sol",
                ),
                "hours_to_buy": ("Hours to buy", "Horas a comprar"),
                "deadline": ("Deadline", "Hora límite"),
                "slots": ("Cheapest periods", "Periodos más baratos"),
                "mean_price": ("Mean price", "Precio medio"),
                "cheap_now": ("Cheap hour now", "Hora barata ahora"),
                "prices": ("Prices of the day", "Precios del día"),
            },
        },
        "hours_chlorine_balance": {
            "name": ("Hours and chlorine balance", "Equilibrio de horas y cloro"),
            "state": {
                "none": ("Not enough data", "Datos insuficientes"),
                "low": ("Learning", "Aprendiendo"),
                "high": ("Learned", "Aprendido"),
            },
            "attributes": {
                "days": ("Days of data", "Días de datos"),
                "saved_ml_per_hour": (
                    "Chlorine saved per hour more",
                    "Cloro ahorrado por hora más",
                ),
                "t_value": ("Strength of the effect", "Claridad del efecto"),
                "hours_spread": ("Spread of the hours", "Variación de las horas"),
                "confidence": ("Confidence", "Confianza"),
                "reason": ("State of the learning", "Estado del aprendizaje"),
                "enabled": ("Decides", "Decide"),
                "extra_hours": ("Hours added today", "Horas añadidas hoy"),
                "hour_cost": ("Cost of an hour more", "Coste de una hora más"),
                "chlorine_saved_cost": (
                    "Chlorine an hour more saves",
                    "Cloro que ahorra una hora más",
                ),
                "choice": ("Choice of today", "Decisión de hoy"),
            },
        },
    }
)
ENTITIES["binary_sensor"]["cheap_hour"] = {
    "name": ("Cheap hour", "Hora barata"),
    "attributes": {
        "source": ("Plan from", "Plan de"),
        "hours_to_buy": ("Hours to buy", "Horas a comprar"),
        "slots": ("Cheapest periods", "Periodos más baratos"),
        "mean_price": ("Mean price", "Precio medio"),
    },
}

# --- 0.8.10: a liquid pH increaser ------------------------------------------
SERVICES["log_manual_dose"]["description"] = (
    "Logs a product added by hand: acid or liquid chlorine in mL (volume), chlorine tablets put in the floater (amount, how many), granular chlorine (amount, in grams) or pH increaser (amount: grams of a powder, millilitres of the liquid one). Tablets count as a slow supply of chlorine while they dissolve; stabilised chlorine also raises the estimated cyanuric acid.",
    "Anota un producto añadido a mano: ácido o cloro líquido en mL (volume), pastillas de cloro puestas en el flotador (amount, cuántas), cloro granulado (amount, en gramos) o incrementador de pH (amount: gramos si es en polvo, mililitros si es el líquido). Las pastillas cuentan como un aporte lento de cloro mientras se disuelven; el cloro estabilizado sube además el ácido cianúrico estimado.",
)
SERVICES["log_manual_dose"]["fields"].update(
    {
        "product": (
            ("Product", "Producto"),
            (
                "acid, chlorine (liquid), tablets, granular or ph_increaser.",
                "acid, chlorine (líquido), tablets (pastillas), granular (granulado) o ph_increaser (incrementador de pH).",
            ),
        ),
        "amount": (
            ("Amount", "Cantidad"),
            (
                "Number of tablets, grams of granules, or pH increaser: grams of a powder, millilitres of the liquid one.",
                "Número de pastillas, gramos de granulado, o incrementador de pH: gramos si es en polvo, mililitros si es el líquido.",
            ),
        ),
    }
)

# --- 0.8.11: the key of AEMET, the weather at a glance ------------------------
FIELDS.update(
    {
        "aemet_remove_key": (
            ("Remove the AEMET key", "Quitar la clave de AEMET"),
            (
                "Deletes the stored key: AEMET is no longer asked.",
                "Borra la clave guardada: deja de consultarse a AEMET.",
            ),
        ),
        "aemet_key_notice_days": (
            (
                "Warn before the AEMET key expires",
                "Avisar antes de que caduque la clave de AEMET",
            ),
            (
                "AEMET OpenData keys expire. This many days before, a task asks you to renew it and you are notified once. 0: no notice ahead. Default 14.",
                "Las claves de AEMET OpenData caducan. Estos días antes, una tarea te pide renovarla y se te avisa una vez. 0: sin aviso previo. Por defecto 14.",
            ),
        ),
    }
)
ERRORS["increaser_unit_changed"] = (
    "The unit has changed with the product: this is the typical dose of the new one. Replace it with the dose of your label, in the unit shown, and submit again.",
    "La unidad ha cambiado con el producto: esta es la dosis típica del nuevo. Sustitúyela por la de tu etiqueta, en la unidad que se muestra, y vuelve a enviar.",
)
_AEMET_KEY_HOW: Pair = (
    "Ask for a new key at AEMET OpenData (opendata.aemet.es) with the same e-mail address and paste it in the options of PoolWise: Weather episodes → AEMET OpenData key. The other weather sources go on meanwhile. This notice closes by itself with the new key.",
    "Pide otra clave en AEMET OpenData (opendata.aemet.es) con el mismo correo y pégala en las opciones de PoolWise: Episodios meteorológicos → Clave de AEMET OpenData. El resto de fuentes meteorológicas siguen mientras tanto. Este aviso se cierra solo con la clave nueva.",
)
ISSUES["aemet_key_expired"] = {
    "title": (
        "{name}: the AEMET key has expired",
        "{name}: la clave de AEMET ha caducado",
    ),
    "description": (
        "The AEMET OpenData key has expired, so the official warnings of AEMET no longer come. "
        + _AEMET_KEY_HOW[0],
        "La clave de AEMET OpenData ha caducado, así que ya no llegan los avisos oficiales de AEMET. "
        + _AEMET_KEY_HOW[1],
    ),
}
ISSUES["aemet_key_rejected"] = {
    "title": (
        "{name}: AEMET refuses the key",
        "{name}: AEMET rechaza la clave",
    ),
    "description": (
        "AEMET OpenData refuses the key (it may have expired or been replaced), so the official warnings of AEMET no longer come. PoolWise looks again once a day. "
        + _AEMET_KEY_HOW[0],
        "AEMET OpenData rechaza la clave (puede haber caducado o haberse sustituido), así que ya no llegan los avisos oficiales de AEMET. PoolWise vuelve a probar una vez al día. "
        + _AEMET_KEY_HOW[1],
    ),
}
ENTITIES["binary_sensor"]["weather_alert"] = {
    "name": ("Official weather warning", "Aviso meteorológico oficial"),
    "attributes": {
        "max_level": {
            "name": ("Highest level", "Nivel máximo"),
            "state": {
                "yellow": ("Yellow", "Amarillo"),
                "orange": ("Orange", "Naranja"),
                "red": ("Red", "Rojo"),
            },
        },
        "alerts": ("Warnings in force", "Avisos en vigor"),
    },
}
ENTITIES["sensor"]["weather_risk"]["attributes"].update(
    {
        "next_episode": ("Next episode", "Próximo episodio"),
        "active_alerts": ("Warnings in force", "Avisos en vigor"),
        "sources_ok": ("Sources working", "Fuentes en buen estado"),
        "sources_failing": ("Sources failing", "Fuentes con fallo"),
        "aemet_key_expires": ("AEMET key expires", "La clave de AEMET caduca"),
        "aemet_key_notice": (
            "AEMET key needs renewing",
            "Hay que renovar la clave de AEMET",
        ),
    }
)

# --- 0.8.12: the suction, the pool cleaner and the wind with leaves ---------
_SUCTION_STATES: dict[str, Pair] = {
    "skimmers": ("Skimmers", "Skimmers"),
    "main_drain": ("Main drain", "Sumidero de fondo"),
    "cleaner": ("Pool cleaner", "Limpiafondos"),
    "mixed": ("Mixed", "Mezcla"),
}
SELECTORS["suction"] = _SUCTION_STATES
STEPS["cleaner"] = (
    ("Suction and pool cleaner", "Aspiración y limpiafondos"),
    (
        "Where the pump takes its water from changes the flow, and with it the power the pump draws: PoolWise keeps one clean-filter power for each position of the suction, so tell it where the valves are with the Suction select, the chip on the card or the poolwise.set_suction action. With the suction on a pool cleaner that is always connected, the power of the pump also tells when the cleaner gets blocked or takes air, and a camera can tell when it stands still. None of these notices stops the pump or the dosing. They need the power sensor of the pump (set it under Filter).",
        "De dónde aspira la bomba cambia el caudal y, con él, la potencia que consume: PoolWise guarda una potencia de filtro limpio para cada posición de la aspiración, así que dile dónde están las válvulas con el selector Aspiración, el chip de la tarjeta o la acción poolwise.set_suction. Con la aspiración en un limpiafondos que está siempre conectado, la potencia de la bomba también dice cuándo se atasca o toma aire, y una cámara puede decir cuándo se queda quieto. Ninguno de estos avisos para la bomba ni la dosificación. Necesitan el sensor de potencia de la bomba (se elige en Filtro).",
    ),
)
MENU_STEPS = (
    *MENU_STEPS[: MENU_STEPS.index("filter") + 1],
    "cleaner",
    *MENU_STEPS[MENU_STEPS.index("filter") + 1 :],
)
FIELDS.update(
    {
        "suction_default": (
            ("Usual suction", "Aspiración habitual"),
            (
                "Where the pump takes its water from until you say otherwise with the Suction select. Default: skimmers.",
                "De dónde aspira la bomba mientras no digas otra cosa con el selector Aspiración. Por defecto: skimmers.",
            ),
        ),
        "cleaner_step_drop": (
            (
                "Blocked cleaner: fall of the power",
                "Limpiafondos tapado: caída de potencia",
            ),
            (
                "With the suction on the pool cleaner (or mixed), a fall of the pump power larger than this within a few minutes, and that stays, counts as a blocked cleaner. The slow fall of a filter that loads up does not count. Default: 5 %.",
                "Con la aspiración en el limpiafondos (o en mezcla), una caída de la potencia de la bomba mayor que esta en pocos minutos, y que se mantiene, cuenta como limpiafondos tapado. La bajada lenta de un filtro que se ensucia no cuenta. Por defecto: 5 %.",
            ),
        ),
        "cleaner_step_minutes": (
            (
                "Blocked cleaner: how long it has to last",
                "Limpiafondos tapado: cuánto tiene que durar",
            ),
            (
                "Minutes the power has to stay down before you are told. Default: 5.",
                "Minutos que la potencia tiene que seguir baja antes de avisarte. Por defecto: 5.",
            ),
        ),
        "cleaner_air_swing": (
            (
                "Air in the line: swing of the power",
                "Aire en la línea: oscilación de la potencia",
            ),
            (
                "The pump power going up and down by this much, from the lowest to the highest, means the pump is swallowing air: the hose of the cleaner is out of the water or loose. Default: 10 %.",
                "Que la potencia de la bomba suba y baje esta cantidad, del valor más bajo al más alto, indica que la bomba traga aire: la manguera del limpiafondos está fuera del agua o desconectada. Por defecto: 10 %.",
            ),
        ),
        "cleaner_air_minutes": (
            ("Air in the line: window", "Aire en la línea: ventana"),
            (
                "Minutes in which the swings are looked for. Default: 5.",
                "Minutos en los que se buscan las oscilaciones. Por defecto: 5.",
            ),
        ),
        "cleaner_camera_check": (
            (
                "Check with a camera that the cleaner moves",
                "Comprobar con una cámara que el limpiafondos se mueve",
            ),
            (
                "A cleaner that stands still without changing the flow cannot be seen in the power. With this on, the suction on the pool cleaner and the pump running, PoolWise takes two images of the camera a few minutes apart and asks the AI task whether the cleaner has changed its place; two answers of no in a row raise the task of checking the cleaner. The images are deleted as soon as the answer comes. It needs the camera and the AI task below: without them it stays off. Default: off.",
                "Un limpiafondos que se queda quieto sin cambiar el caudal no se ve en la potencia. Con esto activado, la aspiración en el limpiafondos y la bomba en marcha, PoolWise toma dos imágenes de la cámara separadas unos minutos y pregunta a la tarea de IA si el limpiafondos ha cambiado de sitio; dos «no» seguidos crean la tarea de revisar el limpiafondos. Las imágenes se borran en cuanto llega la respuesta. Necesita la cámara y la tarea de IA de abajo: sin ellas queda desactivado. Por defecto: desactivado.",
            ),
        ),
        "pool_camera": (
            ("Pool camera", "Cámara de la piscina"),
            (
                "Optional. A camera that sees the floor of the pool. Empty: the cleaner is not looked at.",
                "Opcional. Una cámara que ve el fondo de la piscina. Vacío: no se mira el limpiafondos.",
            ),
        ),
        "cleaner_ai_task": (
            (
                "AI task that compares the images",
                "Tarea de IA que compara las imágenes",
            ),
            (
                "Optional. An AI task entity that accepts images. Empty: the cleaner is not looked at.",
                "Opcional. Una entidad de tarea de IA que acepte imágenes. Vacío: no se mira el limpiafondos.",
            ),
        ),
        "cleaner_camera_gap": (
            ("Minutes between the two images", "Minutos entre las dos imágenes"),
            (
                "Default: 10.",
                "Por defecto: 10.",
            ),
        ),
        "cleaner_camera_every": (
            ("Look at the cleaner every", "Mirar el limpiafondos cada"),
            (
                "Hours of pump, with the suction on the cleaner, between two checks. After an answer of no the next check comes at once. Default: 2 h.",
                "Horas de bomba, con la aspiración en el limpiafondos, entre dos comprobaciones. Tras un «no», la siguiente comprobación llega enseguida. Por defecto: 2 h.",
            ),
        ),
        "gust_sensor": (
            ("Measured gusts sensor", "Sensor de rachas medidas"),
            (
                "Optional. A sensor of a weather station with the wind gusts (km/h, or another unit of speed it states). When they go over the threshold below you get the task of checking the baskets and the pool cleaner once the wind is over, once a day at most, and with the suction on the cleaner the filter is watched closer for some hours. Empty: off.",
                "Opcional. Un sensor de una estación meteorológica con las rachas de viento (km/h, u otra unidad de velocidad que indique). Cuando superan el umbral de abajo recibes la tarea de revisar los cestos y el limpiafondos al terminar el viento, una al día como mucho, y con la aspiración en el limpiafondos el filtro se vigila más de cerca durante unas horas. Vacío: desactivado.",
            ),
        ),
        "leaf_wind_gust": (
            ("Wind with leaves: gusts", "Viento con hojas: rachas"),
            (
                "Gusts from which leaves are expected in the pool, for example with a tree next to it. It is apart from the strong wind threshold of the episodes: wind well under an episode is enough to fill the baskets. It is used with the measured gusts and with the forecast, which adds a line to the weather of the card. 0: off. Default: 35 km/h.",
                "Rachas a partir de las cuales se esperan hojas en la piscina, por ejemplo con un árbol al lado. Es independiente del umbral de viento fuerte de los episodios: un viento muy por debajo de un episodio basta para llenar los cestos. Se usa con las rachas medidas y con la previsión, que añade una línea al tiempo de la tarjeta. 0: desactivado. Por defecto: 35 km/h.",
            ),
        ),
    }
)
ERRORS["cleaner_camera_needs"] = (
    "Choose the pool camera and the AI task first: without both the check stays off.",
    "Elige antes la cámara de la piscina y la tarea de IA: sin las dos la comprobación queda desactivada.",
)
ENTITIES["select"]["suction"] = {
    "name": ("Suction", "Aspiración"),
    "state": _SUCTION_STATES,
}
_FILTER_ATTRIBUTES = ENTITIES["sensor"]["filter_state"]["attributes"]
_FILTER_ATTRIBUTES.pop("trend_percent_per_day", None)
_FILTER_ATTRIBUTES.update(
    {
        "suction": {"name": ("Suction", "Aspiración"), "state": _SUCTION_STATES},
        "learning": ("Learning this position", "Aprendiendo esta posición"),
        "baseline_runs": ("Runs of the baseline", "Marchas de la línea base"),
        "baselines": (
            "Clean-filter power by position",
            "Potencia con filtro limpio por posición",
        ),
        "relearn": ("Positions to learn again", "Posiciones por reaprender"),
        "trend_percent_per_hour": (
            "Trend per hour of filtration",
            "Tendencia por hora de filtrado",
        ),
        "hours_to_saturation": ("Hours until saturated", "Horas hasta saturarse"),
        "watched_closely": (
            "Watched closely after wind",
            "Vigilancia fina tras el viento",
        ),
    }
)
ENTITIES["sensor"]["filter_saturation_hours"] = {
    "name": ("Filter: hours until saturated", "Filtro: horas hasta saturarse"),
    "attributes": {
        "suction": {"name": ("Suction", "Aspiración"), "state": _SUCTION_STATES},
        "trend_percent_per_hour": (
            "Trend per hour of filtration",
            "Tendencia por hora de filtrado",
        ),
        "threshold_percent": ("Dirty filter threshold", "Umbral de filtro sucio"),
        "wind_factor": ("Faster because of the wind", "Aceleración por el viento"),
        "learned_wind_ratio": (
            "Learned pace after wind",
            "Ritmo aprendido tras el viento",
        ),
        "leaf_wind_expected": (
            "Wind with leaves expected",
            "Viento con hojas previsto",
        ),
    },
}
ENTITIES["sensor"]["pool_cleaner"] = {
    "name": ("Pool cleaner", "Limpiafondos"),
    "state": {
        "ok": ("Fine", "Correcto"),
        "stuck": ("Stuck or blocked", "Atascado o tapado"),
        "air": ("Taking air", "Tomando aire"),
        "not_watched": ("Not watched", "Sin vigilar"),
    },
    "attributes": {
        "suction": {"name": ("Suction", "Aspiración"), "state": _SUCTION_STATES},
        "power_watched": ("Watched by the power", "Vigilado por la potencia"),
        "usual_power": ("Usual power", "Potencia habitual"),
        "blocked_since": ("Blocked since", "Tapado desde"),
        "power_drop": ("Fall of the power", "Caída de la potencia"),
        "taking_air_since": ("Taking air since", "Tomando aire desde"),
        "power_swing": ("Swing of the power", "Oscilación de la potencia"),
        "camera_check": ("Checked with the camera", "Comprobado con la cámara"),
        "camera_not_moved": ("Checks without moving", "Comprobaciones sin moverse"),
        "camera_last_check": ("Last camera check", "Última comprobación con la cámara"),
        "leaf_wind": ("Wind with leaves now", "Viento con hojas ahora"),
        "leaf_wind_gust": ("Highest gust", "Racha máxima"),
        "leaf_wind_last": (
            "Last gust over the threshold",
            "Última racha sobre el umbral",
        ),
        "filter_watched_closely": (
            "Filter watched closely",
            "Filtro en vigilancia fina",
        ),
    },
}
ENTITIES["sensor"]["weather_risk"]["attributes"]["leaf_wind"] = (
    "Wind with leaves forecast",
    "Viento con hojas previsto",
)
SERVICES["set_suction"] = {
    "name": ("Set the suction", "Indicar la aspiración"),
    "description": (
        "Says where the pump takes its water from after you move the valves: the skimmers, the main drain, the pool cleaner or a mix. Each position has its own clean-filter power, so a change of position is never taken for a dirty filter.",
        "Indica de dónde aspira la bomba después de mover las válvulas: los skimmers, el sumidero de fondo, el limpiafondos o una mezcla. Cada posición tiene su propia potencia de filtro limpio, así que un cambio de posición nunca se toma por un filtro sucio.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "position": (
            ("Position", "Posición"),
            (
                "Where the valves are now.",
                "Dónde están ahora las válvulas.",
            ),
        ),
    },
}

# --- 0.8.13: what is done by hand and was not written down ------------------
FIELDS["filter_cleaned_rise"] = (
    (
        "Cleaned filter: rise of the power that asks",
        "Filtro limpiado: subida de potencia que pregunta",
    ),
    (
        "A filter loads up, it never clears by itself. When the pump starts after a stop and draws this much more than when it stopped, with the same suction, PoolWise asks whether you washed the filter or emptied the basket, with a notification and a task. With no answer in 24 hours the question closes and nothing changes. 0: never asked. Default: 4 %.",
        "Un filtro se carga, nunca se limpia solo. Cuando la bomba arranca tras una parada y consume esta cantidad más que cuando paró, con la misma aspiración, PoolWise pregunta si has lavado el filtro o vaciado el cestillo, con una notificación y una tarea. Sin respuesta en 24 horas la pregunta se cierra sin cambiar nada. 0: no se pregunta nunca. Por defecto: 4 %.",
    ),
)
SELECTORS["filter_answer"] = {
    "filter_washed": ("The filter was washed", "Filtro lavado"),
    "basket_only": ("Only the basket", "Solo el cestillo"),
    "no": ("No, nothing was cleaned", "No, no se ha limpiado nada"),
}
SERVICES["filter_cleaned"]["description"] = (
    "The filter was cleaned: its hours start again and the clean-filter power is learned again. With a time, it was cleaned then and is only told now: the hours of pump since count, and what the power read since is taken as the clean filter.",
    "Se ha limpiado el filtro: sus horas empiezan de nuevo y se vuelve a aprender el consumo con filtro limpio. Con una hora, se limpió entonces y se dice ahora: cuentan las horas de bomba desde entonces, y lo que la potencia ha leído desde entonces se toma como filtro limpio.",
)
SERVICES["filter_cleaned"]["fields"] = {
    "config_entry_id": ENTRY_FIELD,
    "at": (
        ("Cleaned at", "Limpiado a las"),
        (
            "Optional. When it was cleaned, if not now. A time in the future counts as now.",
            "Opcional. Cuándo se limpió, si no ha sido ahora. Una hora futura cuenta como ahora.",
        ),
    ),
}
SERVICES["answer_filter_question"] = {
    "name": (
        "Answer: was the filter cleaned?",
        "Responder: ¿se ha limpiado el filtro?",
    ),
    "description": (
        "Answers the question PoolWise asks when the pump draws clearly more power after a stop. Filter washed: it is logged as cleaned at the time the pump started. Only the basket: it is noted apart; the filter keeps its hours and its clean-filter power, and the trend starts again. No: nothing changes.",
        "Responde a la pregunta que hace PoolWise cuando la bomba consume claramente más tras una parada. Filtro lavado: se anota como limpiado a la hora en que arrancó la bomba. Solo el cestillo: se anota aparte; el filtro conserva sus horas y su consumo con filtro limpio, y la tendencia empieza de nuevo. No: no cambia nada.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "answer": (
            ("Answer", "Respuesta"),
            (
                "What was cleaned during the stop.",
                "Qué se limpió durante la parada.",
            ),
        ),
    },
}
SERVICES["log_water_test"]["fields"]["doubtful"] = (
    ("Doubtful photo", "Foto dudosa"),
    (
        "Only with the photo as the source: the photo was not a good one and its values are logged all the same. The reading is kept with that mark and counts for less when a probe is judged: the doubt of the kit is taken as twice as large.",
        "Solo con la foto como origen: la foto no era buena y sus valores se anotan de todas formas. La lectura se guarda con esa marca y pesa menos al juzgar una sonda: la incertidumbre del kit se toma como el doble.",
    ),
)
EXCEPTIONS.update(
    {
        "task_measure_not_logged": (
            "No test has been logged: the task will come back in {hours} h. Log it with the photo or by hand.",
            "No hay ningún análisis anotado: la tarea volverá en {hours} h. Anótalo con la foto o a mano.",
        ),
        "no_filter_question": (
            "PoolWise is not asking whether the filter was cleaned.",
            "PoolWise no está preguntando si se ha limpiado el filtro.",
        ),
    }
)
ENTITIES["sensor"]["filter_state"]["attributes"].update(
    {
        "basket_cleaned_at": ("Basket emptied at", "Cestillo vaciado"),
        "cleaning_question": (
            "Asking whether it was cleaned",
            "Preguntando si se ha limpiado",
        ),
    }
)

# --- 0.8.14: a calibration that waits for a settled reading, the health of a
# probe worked out again, what is known of a probe, priming -----------------
STEPS["lifecycle"] = (
    STEPS["lifecycle"][0],
    (
        "How the calibration assistant works (when a reading counts as settled, and when a point counts as set), when a probe is good, fair or worn, how a new probe is validated, when PoolWise asks for a check against a reference and how the tasks you have to do are reminded.",
        "Cómo funciona el asistente de calibración (cuándo una lectura se da por asentada y cuándo un punto se da por calibrado), cuándo una sonda está bien, regular o gastada, cómo se valida una sonda nueva, cuándo pide PoolWise una comprobación con una referencia y cómo se recuerdan las tareas que tienes que hacer.",
    ),
)
FIELDS.update(
    {
        "calibration_stable_seconds": (
            ("Settled for", "Asentada durante"),
            (
                "Seconds the reading must stay within the tolerance, from the lowest to the highest, to count as settled: a reading that still drifts slowly does not pass. Default 60.",
                "Segundos que la lectura debe mantenerse dentro de la tolerancia, de la más baja a la más alta, para darla por asentada: una lectura que aún deriva despacio no pasa. Por defecto 60.",
            ),
        ),
        "ph_stable_tolerance": (
            ("pH: settled within", "pH: asentada dentro de"),
            (
                "Largest change of the pH reading over that whole time for it to be settled. Default 0.01. With a noisy probe that never passes, raise it.",
                "Variación máxima de la lectura de pH en todo ese tiempo para darla por asentada. Por defecto 0,01. Si una sonda con ruido no pasa nunca, súbela.",
            ),
        ),
        "orp_stable_tolerance": (
            ("ORP: settled within", "ORP: asentada dentro de"),
            (
                "Largest change of the ORP reading over that whole time for it to be settled, in mV. Default 2.",
                "Variación máxima de la lectura de ORP en todo ese tiempo para darla por asentada, en mV. Por defecto 2.",
            ),
        ),
        "calibration_min_readings": (
            ("New readings of the sensor", "Lecturas nuevas del sensor"),
            (
                "Reports of the sensor the settled time must span, and why the reading taken once a point is set waits for two new ones: a sensor that has not reported since looks stable and says nothing. Default 3. Set 0 for a sensor that only reports when its value changes: the reports are then not counted, and the reading after a point is taken 10 seconds later.",
                "Envíos del sensor que debe abarcar el tiempo de asentamiento, y motivo por el que la lectura posterior a un punto espera a dos envíos nuevos: un sensor que no ha enviado nada parece estable y no dice nada. Por defecto 3. Pon 0 si tu sensor solo envía cuando cambia el valor: entonces no se cuentan los envíos, y la lectura posterior se toma 10 segundos después.",
            ),
        ),
        "calibration_max_minutes": (
            ("Longest wait in a solution", "Espera máxima en una solución"),
            (
                "Minutes after which a reading that still drifts is reported and you are asked: keep waiting, set the point anyway or cancel. The assistant never sets it by itself. Default 10.",
                "Minutos tras los que se avisa de una lectura que aún deriva y se te pregunta: seguir esperando, calibrar el punto igualmente o cancelar. El asistente nunca lo calibra por su cuenta. Por defecto 10.",
            ),
        ),
        "ph_calibration_accept": (
            ("pH: point set within", "pH: punto calibrado dentro de"),
            (
                "Once a point is set the probe must read its solution within this. If it does not, the wait is tried once more; if it still does not, the point is reported as failed and is not kept as calibrated. Default 0.1.",
                "Una vez calibrado un punto, la sonda debe leer su solución con esta diferencia como mucho. Si no, se repite la espera una vez; si sigue lejos, el punto se da por fallido y no se guarda como calibrado. Por defecto 0,1.",
            ),
        ),
        "orp_calibration_accept": (
            ("ORP: point set within", "ORP: punto calibrado dentro de"),
            (
                "The same for the ORP probe, in mV. Default 10.",
                "Lo mismo para la sonda de ORP, en mV. Por defecto 10.",
            ),
        ),
        "prime_volume": (
            ("Priming: volume of a run", "Cebado: volumen de una tanda"),
            (
                "Millilitres a peristaltic pump moves each time you prime it (after new tubes or a new bottle), when the action gives no volume. Default 50.",
                "Mililitros que mueve una peristáltica cada vez que la cebas (tras cambiar tubos o garrafa), si la acción no indica volumen. Por defecto 50.",
            ),
        ),
        "prime_max_minutes": (
            ("Priming: longest run", "Cebado: duración máxima"),
            (
                "Minutes after which a run of priming is cut and the interlock covers the pump again, whatever it has moved. Default 3.",
                "Minutos tras los que se corta una tanda de cebado y el enclavamiento vuelve a cubrir la bomba, haya movido lo que haya movido. Por defecto 3.",
            ),
        ),
    }
)
CALIBRATION_KIND_STATES.update(
    {
        "two_point": ("Two points", "Dos puntos"),
        "three_point": ("Three points", "Tres puntos"),
    }
)
DOSE_STATE_STATES["priming"] = ("Priming", "Cebando")
SELECTORS["probe_health"] = {
    "good": ("Good", "Buena"),
    "fair": ("Fair", "Regular"),
    "worn": ("Worn", "Gastada"),
}
ENTITIES["button"]["calibration_wait"] = {
    "name": ("Calibration: keep waiting", "Calibración: seguir esperando")
}
SERVICES["calibrate_probe"]["description"] = (
    "Starts the calibration assistant: it tells you each step, waits for a settled reading in each solution, presses the calibration button of the controller, checks that the probe then reads the solution and works out the health of the probe. A reading that still drifts is never calibrated on: you are asked. The first calibration of a new probe clears the calibration of the controller first, when one of its calibration buttons does that. The pump is kept stopped and the product is not dosed while it runs. With mode check nothing is calibrated: the reading in the standard is compared with its value.",
    "Inicia el asistente de calibración: te dice cada paso, espera una lectura asentada en cada solución, pulsa el botón de calibración del controlador, comprueba que la sonda lee después la solución y calcula la salud de la sonda. Nunca calibra con una lectura que aún deriva: te pregunta. La primera calibración de una sonda nueva borra antes la calibración del controlador, si uno de sus botones de calibración hace eso. Mientras dura, la bomba se mantiene parada y no se dosifica el producto. Con el modo comprobar no se calibra nada: se compara la lectura en el patrón con su valor.",
)
SERVICES["calibration_next"]["description"] = (
    "Tells the assistant the probe is in the solution. When a reading still drifts, it sets the point anyway on the last reading: that point then says nothing about the health of the probe.",
    "Indica al asistente que la sonda está en la solución. Cuando una lectura aún deriva, calibra el punto igualmente con la última lectura: ese punto no cuenta entonces para la salud de la sonda.",
)
SERVICES["calibration_wait"] = {
    "name": ("Calibration: keep waiting", "Calibración: seguir esperando"),
    "description": (
        "When a reading still drifts after the longest wait, gives it that long again before asking once more.",
        "Cuando una lectura aún deriva tras la espera máxima, le da otro tanto antes de volver a preguntar.",
    ),
    "fields": {"config_entry_id": ENTRY_FIELD},
}
SERVICES["reassess_probe"] = {
    "name": ("Reassess a probe", "Reevaluar una sonda"),
    "description": (
        "Works the health of a probe out again from its last calibration with readings, counting only the points that can be relied on, and with it the interval to the next calibration (the checks against a reference made since count as always). Use it when a probe was judged from a doubtful point. With a health and a reason it is set by hand instead, and the reason is kept in the history; the next calibration by the assistant works it out again.",
        "Vuelve a calcular la salud de una sonda con su última calibración con lecturas, contando solo los puntos fiables, y con ella el intervalo hasta la próxima calibración (las comprobaciones con una referencia hechas desde entonces cuentan como siempre). Úsala cuando una sonda se juzgó con un punto dudoso. Con una salud y un motivo se fija a mano, y el motivo queda en el historial; la próxima calibración con el asistente la vuelve a calcular.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "probe": PROBE_FIELD,
        "health": (
            ("Health", "Salud"),
            (
                "Set the health by hand. Empty: work it out again.",
                "Fija la salud a mano. Vacío: se vuelve a calcular.",
            ),
        ),
        "reason": (
            ("Reason", "Motivo"),
            (
                "Why it is set by hand; needed with a health. It is kept in the history of the probe.",
                "Por qué se fija a mano; obligatorio si indicas una salud. Queda en el historial de la sonda.",
            ),
        ),
    },
}
SERVICES["set_probe_info"] = {
    "name": ("Set probe details", "Datos de la sonda"),
    "description": (
        "Keeps what is known of the probe that is fitted: model, lot, date of manufacture and notes. Its age, calibrations and checks are not touched. Give only what you want to change; an empty text clears that detail.",
        "Guarda lo que se sabe de la sonda instalada: modelo, lote, fecha de fabricación y notas. No toca su edad, sus calibraciones ni sus comprobaciones. Indica solo lo que quieras cambiar; un texto vacío borra ese dato.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "probe": PROBE_FIELD,
        "model": (("Model", "Modelo"), ("Model of the probe.", "Modelo de la sonda.")),
        "lot": (
            ("Lot", "Lote"),
            ("Lot or serial number.", "Lote o número de serie."),
        ),
        "manufactured": (
            ("Manufactured", "Fabricación"),
            ("Date of manufacture.", "Fecha de fabricación."),
        ),
        "notes": (("Notes", "Notas"), ("Anything else.", "Cualquier otra cosa.")),
    },
}
SERVICES["new_probe"]["description"] = (
    "Tells PoolWise that a new probe was fitted: its age, calibrations and checks start again, and the probe it replaces goes to the history of retired probes. To change the details of the probe already fitted use Set probe details.",
    "Indica a PoolWise que se ha puesto una sonda nueva: su edad, calibraciones y pruebas empiezan de cero, y la sonda que sustituye pasa al historial de sondas retiradas. Para cambiar los datos de la sonda ya instalada usa Datos de la sonda.",
)
SERVICES["prime"] = {
    "name": ("Prime a dosing pump", "Cebar una peristáltica"),
    "description": (
        "Runs a peristaltic pump to fill its tubes after new tubes or a new bottle, with its outlet out of the injector, in a container. While it lasts the interlock lets that pump, and only that one, run with the filtration pump stopped; the run is cut at the longest time allowed. What it moves is not a dose: it does not count in the statistics, in what is learned or in the bottle. What you throw away afterwards is taken off the bottle with Adjust a bottle (wasted); what you pour into the pool is logged with Log a manual dose.",
        "Hace girar una peristáltica para llenar sus tubos tras cambiar tubos o garrafa, con la salida fuera del inyector, en un recipiente. Mientras dura, el enclavamiento permite esa bomba, y solo esa, con la depuradora parada; la tanda se corta al llegar al tiempo máximo. Lo que mueve no es una dosis: no cuenta en las estadísticas, en lo aprendido ni en la garrafa. Lo que tires después se descuenta de la garrafa con Ajustar una garrafa (desechado); lo que eches a la piscina se anota con Anotar una dosis manual.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "product": PRODUCT_FIELD,
        "volume": (
            ("Volume", "Volumen"),
            (
                "Millilitres of this run. Empty: the one in the options (50 mL).",
                "Mililitros de esta tanda. Vacío: el de las opciones (50 mL).",
            ),
        ),
        "confirm": (
            ("Outlet in a container", "Salida en un recipiente"),
            (
                "Confirm that the outlet of the pump is out of the injector, in a container. Without it nothing runs.",
                "Confirma que la salida de la bomba está fuera del inyector, en un recipiente. Sin esto no se hace nada.",
            ),
        ),
    },
}
SERVICES["cancel_prime"] = {
    "name": ("Stop priming", "Parar el cebado"),
    "description": (
        "Stops the run of priming in progress; the interlock covers the pump again at once.",
        "Para la tanda de cebado en curso; el enclavamiento vuelve a cubrir la bomba al momento.",
    ),
    "fields": {"config_entry_id": ENTRY_FIELD},
}
SERVICES["discard_doses"]["description"] = (
    "Marks the doses of a period as never given: the controller counted them but the product did not reach the water (a pump that lost its prime). They leave the statistics (dosed today, usual consumption, days left) and what was learned from those days is worked out again. The doses you poured by hand and logged are kept, unless you ask for them too. The bottle is not touched: use Adjust a bottle for that.",
    "Marca como no dosificadas las dosis de un periodo: el controlador las contó pero el producto no llegó al agua (una peristáltica descebada). Salen de las estadísticas (dosificado hoy, consumo medio, días restantes) y se rehace lo aprendido de esos días. Las dosis que echaste a mano y anotaste se conservan, salvo que pidas descartarlas también. No toca la garrafa: para eso usa Ajustar una garrafa.",
)
SERVICES["discard_doses"]["fields"]["include_manual"] = (
    ("Manual doses too", "También las manuales"),
    (
        "Also discard the doses poured by hand and logged with Log a manual dose. Off by default: those did reach the water.",
        "Descarta también las dosis echadas a mano y anotadas con Anotar una dosis manual. Desactivado por defecto: esas sí llegaron al agua.",
    ),
)
SERVICES["adjust_bottle"]["fields"]["wasted"] = (
    ("Wasted", "Desechado"),
    (
        "Product that left the bottle and never reached the pool (thrown away after priming, spilled), in the unit below. It is taken off the bottle and counts for nothing else.",
        "Producto que salió de la garrafa y no llegó a la piscina (tirado tras cebar, derramado), en la unidad de abajo. Se descuenta de la garrafa y no cuenta para nada más.",
    ),
)
EXCEPTIONS.update(
    {
        "adjust_empty": (
            "Give what has been used, what is left, what was wasted, or what to do with the unconfirmed doses.",
            "Indica lo consumido, lo que queda, lo desechado, o qué hacer con las dosis sin confirmar.",
        ),
        "calibration_not_slow": (
            "The assistant is not asking whether to keep waiting.",
            "El asistente no está preguntando si seguir esperando.",
        ),
        "reassess_health": (
            "The health to set must be good, fair or worn.",
            "La salud que se fija debe ser buena, regular o gastada.",
        ),
        "reassess_reason": (
            "Give the reason to set the health by hand: it is kept in the history.",
            "Indica el motivo para fijar la salud a mano: queda en el historial.",
        ),
        "probe_info_empty": (
            "Give at least one detail: model, lot, date of manufacture or notes.",
            "Indica al menos un dato: modelo, lote, fecha de fabricación o notas.",
        ),
        "prime_confirm": (
            "Confirm first that the outlet of the pump is out of the injector, in a container: priming runs the pump with the filtration pump stopped.",
            "Confirma antes que la salida de la bomba está fuera del inyector, en un recipiente: el cebado hace girar la bomba con la depuradora parada.",
        ),
        "prime_not_running": (
            "No pump is being primed.",
            "No se está cebando ninguna bomba.",
        ),
        "prime_failed": (
            "The pump could not be started to prime it: {error}",
            "No se ha podido arrancar la bomba para cebarla: {error}",
        ),
    }
)

# --- 0.8.15: a reading that still drifts after a pump start -----------------
FIELDS.update(
    {
        "start_settle_minutes": (
            (
                "After a pump start: settled over",
                "Tras arrancar la bomba: asentada durante",
            ),
            (
                "Some probes jump when the pump starts and take a long time to come back. Besides the minutes of flow above, the reading only counts once it has stopped drifting: over this many minutes, its second half must read as its first. A reading that never moved counts at once. 0: only the minutes of flow are asked for. Default 10.",
                "Algunas sondas dan un salto al arrancar la bomba y tardan mucho en volver. Además de los minutos de caudal de arriba, la lectura solo cuenta cuando deja de derivar: en estos minutos, su segunda mitad debe leer lo mismo que la primera. Una lectura que no se ha movido cuenta enseguida. 0: solo se piden los minutos de caudal. Por defecto 10.",
            ),
        ),
        "start_settle_ph": (
            (
                "After a pump start: pH settled within",
                "Tras arrancar la bomba: pH asentado dentro de",
            ),
            (
                "Largest change of the pH between both halves of that time for the reading to count. Default 0.02.",
                "Variación máxima del pH entre las dos mitades de ese tiempo para que la lectura cuente. Por defecto 0,02.",
            ),
        ),
        "start_settle_orp": (
            (
                "After a pump start: ORP settled within",
                "Tras arrancar la bomba: ORP asentado dentro de",
            ),
            (
                "The same for the ORP, in mV. Default 5.",
                "Lo mismo para el ORP, en mV. Por defecto 5.",
            ),
        ),
        "start_settle_max_minutes": (
            (
                "After a pump start: longest wait",
                "Tras arrancar la bomba: espera máxima",
            ),
            (
                "Minutes of flow after which a reading that still drifts is used as it is. Default 90.",
                "Minutos de caudal tras los que una lectura que sigue derivando se usa tal cual. Por defecto 90.",
            ),
        ),
    }
)
CHEMISTRY_STATUS_STATES["reading_settling"] = (
    "Reading settling",
    "Lectura asentándose",
)

# --- 0.8.16: what a probe reads more with the pump running ------------------
_FLOW_OFFSET_MODES: dict[str, Pair] = {
    "off": ("Off: the reading as it is", "Desactivada: la lectura tal cual"),
    "auto": ("Automatic: learned", "Automática: aprendida"),
    "manual": ("Manual: a fixed value", "Manual: un valor fijo"),
}
SELECTORS["flow_offset_mode"] = _FLOW_OFFSET_MODES
FIELDS.update(
    {
        "ph_flow_offset_mode": (
            ("pH: correction for the pump", "pH: compensación con la bomba"),
            (
                "Some probes in the pipe read differently with the pump running than with it stopped, with the same water. The reading at rest, once it has settled, is taken as the true one, and what the probe reads more with flow (the flow offset) is taken off the readings with flow. Automatic learns it from every stop and start of the pump; manual uses the value below; off leaves the reading as it is. Default automatic.",
                "Algunas sondas en la tubería leen distinto con la bomba en marcha que parada, con la misma agua. La lectura en reposo, una vez asentada, se toma como la real, y lo que la sonda marca de más con caudal (el desfase con la bomba) se resta a las lecturas en marcha. En automático se aprende en cada parada y arranque de la bomba; en manual se usa el valor de abajo; desactivada deja la lectura tal cual. Por defecto automática.",
            ),
        ),
        "ph_flow_offset_manual": (
            ("pH: manual offset", "pH: desfase manual"),
            (
                "What the pH probe reads more with the pump running than at rest (negative if it reads less). Used in manual mode, and in automatic until there is something learned. Default 0.",
                "Lo que la sonda de pH marca de más con la bomba en marcha respecto al reposo (negativo si marca menos). Se usa en modo manual, y en automático mientras no haya nada aprendido. Por defecto 0.",
            ),
        ),
        "ph_flow_offset_max": (
            ("pH: largest offset", "pH: desfase máximo"),
            (
                "A learned offset larger than this is not applied: the probe counts as of low confidence, you are told, and with the usual policy no acid is dosed. Default 1.0.",
                "Un desfase aprendido mayor que este no se aplica: la sonda cuenta como de confianza baja, se te avisa y, con la política habitual, no se dosifica ácido. Por defecto 1,0.",
            ),
        ),
        "ph_flow_offset_spread": (
            ("pH: largest spread", "pH: dispersión máxima"),
            (
                "How far the learned samples may typically lie from their median. With more spread the offset is not applied, as above. Default 0.15.",
                "Cuánto pueden apartarse, de forma típica, las muestras aprendidas de su mediana. Con más dispersión el desfase no se aplica, igual que arriba. Por defecto 0,15.",
            ),
        ),
        "orp_flow_offset_mode": (
            ("ORP: correction for the pump", "ORP: compensación con la bomba"),
            (
                "The same for the ORP probe. Default automatic.",
                "Lo mismo para la sonda de ORP. Por defecto automática.",
            ),
        ),
        "orp_flow_offset_manual": (
            ("ORP: manual offset", "ORP: desfase manual"),
            (
                "What the ORP probe reads more with the pump running than at rest, in mV. Default 0.",
                "Lo que la sonda de ORP marca de más con la bomba en marcha respecto al reposo, en mV. Por defecto 0.",
            ),
        ),
        "orp_flow_offset_max": (
            ("ORP: largest offset", "ORP: desfase máximo"),
            (
                "A learned offset larger than this is not applied and no chlorine is dosed from that probe. Default 100.",
                "Un desfase aprendido mayor que este no se aplica y no se dosifica cloro con esa sonda. Por defecto 100.",
            ),
        ),
        "orp_flow_offset_spread": (
            ("ORP: largest spread", "ORP: dispersión máxima"),
            (
                "The same as for the pH, in mV. Default 20.",
                "Lo mismo que para el pH, en mV. Por defecto 20.",
            ),
        ),
        "rest_settle_minutes": (
            ("At rest: shortest wait after a stop", "Reposo: espera mínima tras parar"),
            (
                "Minutes after the pump stops before the reading at rest may count as settled. It must also have stopped drifting, by the same test as after a pump start (see Chemistry). Until then the last corrected value is kept and shown as an estimate. Default 60.",
                "Minutos tras parar la bomba antes de que la lectura en reposo pueda darse por asentada. Además debe haber dejado de derivar, con el mismo criterio que tras un arranque (ver Química). Hasta entonces se mantiene el último valor corregido y se muestra como estimado. Por defecto 60.",
            ),
        ),
        "rest_settle_max_minutes": (
            ("At rest: longest wait", "Reposo: espera máxima"),
            (
                "Minutes after a stop after which a reading that still drifts is used as it is; nothing is learned from it. Default 240.",
                "Minutos tras una parada a partir de los cuales una lectura que sigue derivando se usa tal cual; de ella no se aprende. Por defecto 240.",
            ),
        ),
        "flow_offset_samples": (
            ("Samples for the learned offset", "Muestras para el aprendizaje"),
            (
                "The offset is the median of this many of the last valid samples; with fewer than 3 the one worked out from the history, or the manual one, is used. Default 7.",
                "El desfase es la mediana de estas últimas muestras válidas; con menos de 3 se usa el calculado con el historial, o el manual. Por defecto 7.",
            ),
        ),
        "flow_offset_history_days": (
            ("Days of history to start from", "Días de historial al sembrar"),
            (
                "When the correction is first used, or learned again, the offset is worked out from the stops and starts of the pump of this many days of the recorder. Default 14.",
                "Al usar la compensación por primera vez, o al volver a aprender, el desfase se calcula con las paradas y arranques de la bomba de estos días del recorder. Por defecto 14.",
            ),
        ),
    }
)
for _probe in ("ph", "orp"):
    ENTITIES["sensor"][f"{_probe}_flow_offset"] = {
        "name": ("Offset with the pump", "Desfase con la bomba"),
        "attributes": {
            "mode": {
                "name": ("Mode", "Modo"),
                "state": {
                    "off": ("Off", "Desactivada"),
                    "auto": ("Automatic", "Automática"),
                    "manual": ("Manual", "Manual"),
                },
            },
            "source": {
                "name": ("From", "Origen"),
                "state": {
                    "none": ("Nothing yet", "Nada todavía"),
                    "learned": ("Learned", "Aprendido"),
                    "seed": ("History", "Historial"),
                    "manual": ("Manual", "Manual"),
                },
            },
            "problem": {
                "name": ("Not applied because", "No se aplica por"),
                "state": {
                    "too_large": ("Too large", "Demasiado grande"),
                    "too_scattered": ("Samples disagree", "Muestras dispares"),
                },
            },
            "learned": ("Learned offset", "Desfase aprendido"),
            "spread": ("Spread", "Dispersión"),
            "samples": ("Samples", "Muestras"),
            "learned_at": ("Last sample", "Última muestra"),
            "seed": ("Offset from the history", "Desfase del historial"),
            "phase": {
                "name": ("Phase", "Fase"),
                "state": {
                    "running_settled": ("Running, settled", "En marcha, asentada"),
                    "running_settling": ("Running, settling", "En marcha, asentándose"),
                    "resting_settled": ("At rest, settled", "En reposo, asentada"),
                    "resting_settling": ("At rest, settling", "En reposo, asentándose"),
                },
            },
            "raw": ("Probe reading", "Lectura de la sonda"),
            "corrected": ("Corrected value", "Valor corregido"),
        },
    }
SERVICES["set_flow_offset"] = {
    "name": ("Set the offset with the pump", "Ajustar el desfase con la bomba"),
    "description": (
        "Changes how the reading of a probe is corrected for what it reads more with the pump running: off, automatic (learned) or manual (a fixed value). It can also drop the learned samples and learn the offset again from the history of the recorder. With a response it returns the state of the model.",
        "Cambia cómo se corrige la lectura de una sonda por lo que marca de más con la bomba en marcha: desactivada, automática (aprendida) o manual (un valor fijo). También puede borrar las muestras aprendidas y volver a aprender el desfase con el historial del recorder. Si se pide respuesta, devuelve el estado del modelo.",
    ),
    "fields": {
        "config_entry_id": ENTRY_FIELD,
        "probe": PROBE_FIELD,
        "mode": (
            ("Mode", "Modo"),
            (
                "Off, automatic or manual. Empty: as it is.",
                "Desactivada, automática o manual. Vacío: como está.",
            ),
        ),
        "value": (
            ("Manual offset", "Desfase manual"),
            (
                "What the probe reads more with the pump running, in pH or mV. Used in manual mode.",
                "Lo que la sonda marca de más con la bomba en marcha, en pH o mV. Se usa en modo manual.",
            ),
        ),
        "relearn": (
            ("Learn again", "Volver a aprender"),
            (
                "Drop the samples and learn the offset again from the history.",
                "Borra las muestras y vuelve a aprender el desfase con el historial.",
            ),
        ),
    },
}

# --- 0.8.19: the alkalinity increaser, the pump kept on while it mixes --------
FIELDS.update(
    {
        "alkalinity_increaser_dose": (
            (
                "Alkalinity increaser: dose of the label",
                "Elevador de alcalinidad: dosis de la etiqueta",
            ),
            (
                "Grams per 10 m³ that raise the total alkalinity by 10 ppm, as the label says. Default 168: pure sodium bicarbonate (84 g raise it as much as 50 g of calcium carbonate).",
                "Gramos por 10 m³ que suben la alcalinidad total 10 ppm, según la etiqueta. Por defecto 168: bicarbonato sódico puro (84 g suben lo mismo que 50 g de carbonato cálcico).",
            ),
        ),
        "alkalinity_min": (
            ("Total alkalinity: minimum", "Alcalinidad total: mínimo"),
            (
                "Below it, and only from a recent test, the alkalinity increaser is suggested. In ppm as calcium carbonate. Default 80.",
                "Por debajo, y solo con un análisis reciente, se sugiere el elevador de alcalinidad. En ppm como carbonato cálcico. Por defecto 80.",
            ),
        ),
        "alkalinity_target": (
            ("Total alkalinity: target", "Alcalinidad total: objetivo"),
            (
                "What the suggested amount aims at, one batch at a time. Default 100.",
                "A dónde apunta la cantidad sugerida, tanda a tanda. Por defecto 100.",
            ),
        ),
        "alkalinity_max": (
            ("Total alkalinity: maximum", "Alcalinidad total: máximo"),
            (
                "Above it PoolWise only says so: it never suggests acid to lower the alkalinity. Default 120.",
                "Por encima PoolWise solo lo indica: nunca sugiere ácido para bajar la alcalinidad. Por defecto 120.",
            ),
        ),
        "alkalinity_max_step": (
            (
                "Total alkalinity: largest rise in one batch",
                "Alcalinidad total: subida máxima por tanda",
            ),
            (
                "The most a single batch of increaser raises it, in ppm. After a batch nothing else is suggested until a new test made at least 24 hours later. Default 15.",
                "Lo máximo que sube una sola tanda de elevador, en ppm. Después de una tanda no se sugiere otra hasta tener un análisis nuevo hecho al menos 24 horas después. Por defecto 15.",
            ),
        ),
        "alkalinity_test_days": (
            (
                "Total alkalinity: a test counts for",
                "Alcalinidad total: validez del análisis",
            ),
            (
                "Days a test of the alkalinity is recent enough to work out an amount of increaser. Older than this, or with no test, PoolWise asks you to measure and never makes an amount up. Default 30.",
                "Días durante los que un análisis de alcalinidad es lo bastante reciente para calcular una cantidad de elevador. Más antiguo, o sin análisis, PoolWise te pide medir y nunca inventa una cantidad. Por defecto 30.",
            ),
        ),
        "alkalinity_ph_first": (
            ("Raise the pH first below", "Subir antes el pH por debajo de"),
            (
                "With both the alkalinity and the pH low, the alkalinity goes first and the pH increaser waits for the new test. Below this pH, from a test or a probe that can be trusted, the pH goes first. Default 6.8.",
                "Con la alcalinidad y el pH bajos, primero va la alcalinidad y el incrementador de pH espera al análisis nuevo. Por debajo de este pH, de un análisis o de una sonda fiable, va primero el pH. Por defecto 6,8.",
            ),
        ),
        "manual_mix_minutes": (
            (
                "Keep the pump on after adding by hand",
                "Mantener la bomba tras añadir a mano",
            ),
            (
                "Minutes the pump should stay on after you log a product poured in by hand (acid, liquid or granular chlorine, pH or alkalinity increaser; not tablets), counted from when it was added. In cooperative mode PoolWise asks SolarSplit not to stop the pump for that long, up to the longest hold; otherwise it tells you once that the pump may stop before the product has mixed. It never starts the pump. 0: off. Default 60.",
                "Minutos que la bomba debería seguir en marcha después de anotar un producto vertido a mano (ácido, cloro líquido o granulado, incrementador de pH o elevador de alcalinidad; no las pastillas), contados desde que se añadió. En modo cooperativo PoolWise pide a SolarSplit que no pare la bomba durante ese tiempo, hasta la retención más larga; si no, te avisa una vez de que la bomba puede pararse antes de que el producto se haya mezclado. Nunca arranca la bomba. 0: desactivado. Por defecto 60.",
            ),
        ),
        "alkalinity_increaser_price_sensor": (
            (
                "Price sensor: alkalinity increaser",
                "Sensor de precio: elevador de alcalinidad",
            ),
            (
                "Optional. An entity of yours with the price of a package of alkalinity increaser, used instead of PoolWise's own number. The size of the package stays in its number.",
                "Opcional. Una entidad tuya con el precio de un envase de elevador de alcalinidad, que se usa en vez del número propio de PoolWise. El tamaño del envase sigue en su número.",
            ),
        ),
    }
)
ENTITIES["number"].update(
    {
        "alkalinity_increaser_price": {
            "name": (
                "Alkalinity increaser price",
                "Precio de elevador de alcalinidad",
            ),
            "attributes": _PRICE_ATTRIBUTES,
        },
        "alkalinity_increaser_package": {
            "name": (
                "Alkalinity increaser package size",
                "Tamaño del envase de elevador de alcalinidad",
            ),
            "attributes": _PRICE_ATTRIBUTES,
        },
    }
)
_ALKALINITY_ESTIMATED: Pair = ("Alkalinity estimated", "Alcalinidad estimada")
_ALKALINITY_MEASURED: Pair = ("Alkalinity measured", "Alcalinidad medida")
_ALKALINITY_ADDED: Pair = (
    "Alkalinity added since the test",
    "Alcalinidad añadida desde el análisis",
)
ENTITIES["sensor"]["total_alkalinity"] = {
    "name": ("Total alkalinity", "Alcalinidad total"),
    "attributes": {
        "source": {
            "name": ("From", "Origen"),
            "state": {
                "measured": ("Measured", "Medida"),
                "estimated": ("Estimated", "Estimada"),
            },
        },
        "estimated": ("Estimated", "Estimada"),
        "measured": ("Last test", "Último análisis"),
        "measured_at": ("Measured at", "Medido el"),
        "added_ppm": ("Added since the test", "Añadido desde el análisis"),
        "added_grams": ("Increaser added", "Elevador añadido"),
        "added": ("Additions", "Adiciones"),
        "last_added_at": ("Increaser last added", "Último elevador añadido"),
        "state": {
            "name": ("State", "Estado"),
            "state": {
                "ok": ("In range", "En rango"),
                "low": ("Low", "Baja"),
                "high": ("High", "Alta"),
                "measure": ("Measure it", "Hay que medirla"),
                "waiting": (
                    "Measure 24 h after the increaser",
                    "Medir a las 24 h del elevador",
                ),
            },
        },
        "reason": {
            "name": ("Why measure", "Por qué medir"),
            "state": {
                "no_test": ("There is no test", "No hay análisis"),
                "test_old": ("The test is old", "El análisis es antiguo"),
                "after_increaser": (
                    "Increaser was added",
                    "Se añadió elevador",
                ),
            },
        },
        "retest_at": ("Measure again from", "Volver a medir desde"),
        "minimum": ("Minimum", "Mínimo"),
        "target": ("Target", "Objetivo"),
        "maximum": ("Maximum", "Máximo"),
        "suggested_grams": ("Suggested increaser", "Elevador sugerido"),
        "held_by": {
            "name": ("Suggestion held by", "Sugerencia retenida por"),
            "state": {
                "ph_first": ("The pH goes first", "Primero va el pH"),
                "ph_unknown": (
                    "The pH has to be measured",
                    "Hay que medir el pH",
                ),
            },
        },
    },
}
ENTITIES["sensor"]["langelier_index"]["attributes"].update(
    {
        "total_alkalinity_estimated": _ALKALINITY_ESTIMATED,
        "total_alkalinity_measured": _ALKALINITY_MEASURED,
        "total_alkalinity_added": _ALKALINITY_ADDED,
    }
)
ENTITIES["sensor"]["acid_suggested_dose"]["attributes"].update(
    {
        "total_alkalinity_estimated": _ALKALINITY_ESTIMATED,
        "total_alkalinity_measured": _ALKALINITY_MEASURED,
        "total_alkalinity_added": _ALKALINITY_ADDED,
    }
)
ENTITIES["sensor"]["manual_suggestion"]["state"].update(
    {
        "alkalinity_up": ("Raise the alkalinity", "Sube la alcalinidad"),
        "measure_alkalinity": ("Measure the alkalinity", "Mide la alcalinidad"),
    }
)
SELECTORS["manual_product"]["alkalinity_increaser"] = (
    "Alkalinity increaser (g)",
    "Elevador de alcalinidad (g)",
)
SERVICES["log_manual_dose"]["description"] = (
    "Logs a product added by hand: acid or liquid chlorine in mL (volume), chlorine tablets put in the floater (amount, how many), granular chlorine (amount, in grams), pH increaser (amount: grams of a powder, millilitres of the liquid one) or alkalinity increaser (amount, in grams). With time it is logged afterwards. Tablets count as a slow supply of chlorine while they dissolve; stabilised chlorine also raises the estimated cyanuric acid; the alkalinity increaser raises the estimated total alkalinity. A product poured in with the pump running asks for the pump to stay on while it mixes.",
    "Anota un producto añadido a mano: ácido o cloro líquido en mL (volume), pastillas de cloro puestas en el flotador (amount, cuántas), cloro granulado (amount, en gramos), incrementador de pH (amount: gramos si es en polvo, mililitros si es el líquido) o elevador de alcalinidad (amount, en gramos). Con time se anota a posteriori. Las pastillas cuentan como un aporte lento de cloro mientras se disuelven; el cloro estabilizado sube además el ácido cianúrico estimado; el elevador de alcalinidad sube la alcalinidad total estimada. Un producto vertido con la bomba en marcha pide que la bomba siga encendida mientras se mezcla.",
)
SERVICES["log_manual_dose"]["fields"].update(
    {
        "product": (
            ("Product", "Producto"),
            (
                "acid, chlorine (liquid), tablets, granular, ph_increaser or alkalinity_increaser.",
                "acid, chlorine (líquido), tablets (pastillas), granular (granulado), ph_increaser (incrementador de pH) o alkalinity_increaser (elevador de alcalinidad).",
            ),
        ),
        "amount": (
            ("Amount", "Cantidad"),
            (
                "Number of tablets, grams of granules, pH increaser (grams of a powder, millilitres of the liquid one) or grams of alkalinity increaser.",
                "Número de pastillas, gramos de granulado, incrementador de pH (gramos si es en polvo, mililitros si es el líquido) o gramos de elevador de alcalinidad.",
            ),
        ),
    }
)

# --- 0.8.20: the kit is located in the photo --------------------------------
FIELDS["kit_photo_auto_log"] = (
    FIELDS["kit_photo_auto_log"][0],
    (
        "With an AI task set: when the photo is good, both readings agree and the marks are reliable (the kit was located with high confidence, or you saw the marks on the card before analysing), the reading is logged without asking. Off by default: nothing is logged until you press Log.",
        "Con una tarea de IA configurada: si la foto es buena, las dos lecturas coinciden y las marcas son fiables (el kit se ha localizado con confianza alta, o has visto las marcas en la tarjeta antes de analizar), la lectura se anota sin preguntar. Desactivado por defecto: no se anota nada hasta que pulsas Anotar.",
    ),
)
SERVICES["analyze_kit_photo"]["description"] = (
    "Reads the pH and the free chlorine from a photo of the comparator kit, taken from an image or camera entity or from a media file, and returns the reading with its doubt and the quality of the photo. Without positions the kit is located in the photo first: when it is not found with high confidence the reading is doubtful and cannot be logged. When a value falls between two strips that cannot be told apart, its value is empty and the range is given apart. Nothing is logged, unless the option to log by itself when both methods agree is on.",
    "Lee el pH y el cloro libre de una foto del kit comparador, tomada de una entidad de imagen o de cámara o de un fichero de medios, y devuelve la lectura con su incertidumbre y la calidad de la foto. Sin posiciones, primero se localiza el kit en la foto: si no se encuentra con confianza alta, la lectura es dudosa y no se puede anotar. Si un valor queda entre dos franjas que no se distinguen, su valor va vacío y el rango se da aparte. No se anota nada, salvo que esté activada la opción de anotar solo cuando ambos métodos coinciden.",
)
SERVICES["analyze_kit_photo"]["fields"]["positions"] = (
    ("Positions", "Posiciones"),
    (
        "Centre of each tube and of each strip, as fractions of the width and the height of the photo: under ph and under free_chlorine, a tube [x, y] and a list of strips [[x, y], ...] from the lowest value to the highest. Empty: the kit is located in the photo; when that fails, the marks of the last photo analysed from the card are used and the reading is doubtful. A reading with given positions is never logged by itself.",
        "Centro de cada tubo y de cada franja, como fracciones del ancho y del alto de la foto: dentro de ph y de free_chlorine, un tube [x, y] y una lista strips [[x, y], ...] de menor a mayor valor. Vacío: se localiza el kit en la foto; si no se consigue, se usan las marcas de la última foto analizada desde la tarjeta y la lectura es dudosa. Una lectura con posiciones indicadas nunca se anota sola.",
    ),
)
SERVICES["log_water_test"]["fields"]["doubtful"] = (
    ("Doubtful photo", "Foto dudosa"),
    (
        "Only with the photo as the source: the photo was not a good one and its values are logged all the same. On: every value of the call. From YAML it can also be a list with only the doubtful values (for example [free_chlorine]): the others are logged as good ones. A doubtful value is kept with that mark and counts for less when a probe is judged: the doubt of the kit is taken as twice as large.",
        "Solo con la foto como origen: la foto no era buena y sus valores se anotan de todas formas. Activado: todos los valores de la llamada. Desde YAML también puede ser una lista con solo los valores dudosos (por ejemplo [free_chlorine]): los demás se anotan como buenos. Un valor dudoso se guarda con esa marca y pesa menos al juzgar una sonda: la incertidumbre del kit se toma como el doble.",
    ),
)
EXCEPTIONS["kit_photo_no_template"] = (
    "The kit was not found in the photo and there are no marks from an earlier one: analyse a photo from the PoolWise card once and mark the tubes and the strips, or give them in positions.",
    "No se ha encontrado el kit en la foto y no hay marcas de una anterior: analiza una foto desde la tarjeta de PoolWise una vez y marca los tubos y las franjas, o indícalas en positions.",
)

# --- 0.8.22: a cap of free chlorine, the test places the ORP, a careful pH ---
FIELDS.update(
    {
        "chlorine_max_free": (
            ("Highest free chlorine to dose to", "Cloro libre máximo para dosificar"),
            (
                "PoolWise never doses chlorine by itself past this free chlorine, whatever the ORP reads. Before each dose it works out the free chlorine the water may have, on the high side (the last test plus everything added since, or the highest value of the estimate from the ORP once there are tests of three days), adds what the dose would raise it, and cuts the dose or does not give it. The same in shadow mode. It cannot be below the free chlorine target nor below the minimum the stabiliser asks for. A dose asked for with poolwise.dose and the shock are not limited by it. Default 3 ppm.",
                "PoolWise nunca dosifica cloro por sí solo por encima de este cloro libre, lea lo que lea el ORP. Antes de cada dosis calcula el cloro libre que puede tener el agua, por lo alto (el último análisis más todo lo añadido desde entonces, o el valor más alto de la estimación por el ORP cuando ya hay análisis de tres días), le suma lo que subiría la dosis, y la recorta o no la da. Igual en modo sombra. No puede ser menor que el objetivo de cloro libre ni que el mínimo que pide el estabilizante. Una dosis pedida con poolwise.dose y el choque no se limitan con esto. Por defecto 3 ppm.",
            ),
        ),
        "chlorine_test_days": (
            (
                "Days a free chlorine test allows dosing for",
                "Días que un análisis de cloro libre permite dosificar",
            ),
            (
                "With no good test of the free chlorine in this many days, PoolWise does not dose chlorine by itself: the status says it is waiting for a check and, in automatic mode, one task asks you to measure. A doubtful test does not count, though it still stops the dosing when it reads at or above the cap. Default 14 days.",
                "Sin ningún análisis válido de cloro libre en estos días, PoolWise no dosifica cloro por sí solo: el estado indica que espera una comprobación y, en modo automático, una tarea te pide medir. Un análisis dudoso no cuenta, aunque sí detiene la dosificación si da el tope o más. Por defecto 14 días.",
            ),
        ),
        "orp_anchor_hours": (
            (
                "Hours the last test alone places the ORP",
                "Horas en que el último análisis sitúa por sí solo el ORP",
            ),
            (
                "A good test of the free chlorine, compared with a trusted ORP probe, says where the ORP of this pool lies. For this many hours the last test alone is used to estimate the free chlorine from the ORP; after that, the median of the last five days of tests, and the estimate widens with how far apart they are. Default 72 h.",
                "Un análisis válido de cloro libre, comparado con una sonda de ORP fiable, dice dónde queda el ORP de esta piscina. Durante estas horas se usa solo el último análisis para estimar el cloro libre por el ORP; después, la mediana de los últimos cinco días con análisis, y la estimación se ensancha según lo que difieran. Por defecto 72 h.",
            ),
        ),
        "ph_up_margin": (
            ("Margin before raising the pH", "Margen antes de subir el pH"),
            (
                "A pH increaser is not suggested until the pH is below its range by more than this, and seen there by a good test of the last day or by settled readings on two different days. Below 6.9 one settled reading is enough. Default 0.1.",
                "No se sugiere incrementador de pH hasta que el pH esté por debajo de su banda en más de este margen, y visto ahí por un análisis válido del último día o por lecturas asentadas de dos días distintos. Por debajo de 6,9 basta una lectura asentada. Por defecto 0,1.",
            ),
        ),
        "ph_up_max_step": (
            ("Most pH raised in one batch", "Subida máxima de pH por tanda"),
            (
                "Each batch of pH increaser raises the pH to the lower edge of its range at most, and never by more than this. After a batch, of pH increaser or of alkalinity increaser, another one is only suggested from what is measured a day later. Default 0.15.",
                "Cada tanda de incrementador sube el pH como mucho hasta el borde inferior de su banda, y nunca más que esto. Tras una tanda, de incrementador de pH o de elevador de alcalinidad, solo se sugiere otra con lo que se mida un día después. Por defecto 0,15.",
            ),
        ),
    }
)
ERRORS.update(
    {
        "chlorine_cap_below_target": (
            "The highest free chlorine to dose to cannot be below the free chlorine target.",
            "El cloro libre máximo para dosificar no puede ser menor que el objetivo de cloro libre.",
        ),
        "chlorine_cap_below_minimum": (
            "The highest free chlorine to dose to cannot be below the minimum the stabiliser of this pool asks for.",
            "El cloro libre máximo para dosificar no puede ser menor que el mínimo que pide el estabilizante de esta piscina.",
        ),
        "chlorine_target_above_cap": (
            "The free chlorine target cannot be above the highest free chlorine to dose to (chemistry rules).",
            "El objetivo de cloro libre no puede ser mayor que el cloro libre máximo para dosificar (reglas de química).",
        ),
    }
)
CHEMISTRY_STATUS_STATES["chlorine_cap"] = (
    "At the chlorine cap",
    "En el tope de cloro",
)
# Also the chlorine waiting for a test of the free chlorine: the explanation
# says which check it is.
CHEMISTRY_STATUS_STATES["awaiting_check"] = (
    "Waiting for a check",
    "Esperando una comprobación",
)
ENTITIES["sensor"]["chlorine_suggested_dose"]["attributes"]["free_chlorine_source"][
    "state"
]["orp_anchored"] = (
    "Estimated from the ORP, adjusted with the last test",
    "Estimado por el ORP, ajustado con el último análisis",
)
