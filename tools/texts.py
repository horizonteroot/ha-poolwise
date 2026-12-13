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
    "low_confidence_policy": (
        ("With a probe that is not trusted", "Con una sonda no fiable"),
        (
            "Stop dosing its product, or go on with minimum doses only.",
            "Dejar de dosificar su producto, o seguir solo con dosis mínimas.",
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
            "attributes": {"reasons": ("Reasons", "Motivos")},
        },
        "boost_active": {"name": ("Boost active", "Boost activo")},
        "interlock_alarm": {
            "name": ("Dosing without flow", "Dosificación sin caudal"),
            "attributes": {
                "trips": ("Interlock trips", "Actuaciones del enclavamiento"),
                "last_trip": ("Last trip", "Última actuación"),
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
    "probe": {"ph": ("pH", "pH"), "orp": ("ORP", "ORP")},
    "probe_type": PROBE_TYPE_STATES,
    "calibration_kind": CALIBRATION_KIND_STATES,
    "low_confidence_policy": {
        "stop": ("Stop dosing", "Dejar de dosificar"),
        "minimum": ("Minimum doses only", "Solo dosis mínimas"),
    },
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
SERVICES["new_probe"] = {
    "name": ("New probe", "Sonda nueva"),
    "description": (
        "Tells PoolWise that a new probe was fitted: its age, calibrations and checks start again.",
        "Indica a PoolWise que se ha puesto una sonda nueva: su edad, calibraciones y pruebas empiezan de cero.",
    ),
    "fields": {"config_entry_id": ENTRY_FIELD, "probe": PROBE_FIELD},
}

EXCEPTIONS: dict[str, Pair] = {
    "reference_no_reading": (
        "There is no probe reading taken with flow in the last 30 minutes to compare with. Enter the reference with the pump running.",
        "No hay una lectura de la sonda tomada con caudal en los últimos 30 minutos con la que comparar. Introduce la referencia con la bomba en marcha.",
    ),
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
