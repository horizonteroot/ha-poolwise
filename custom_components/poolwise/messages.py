"""Texts of the notifications and of the explanation sensor (English, Spanish)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "product_acid": "acid",
        "product_chlorine": "chlorine",
        "bottle_low_title": "PoolWise: {product} bottle low",
        "bottle_low": (
            "The {product} bottle has {percent} % left ({liters} L){days}. "
            "Have a new one ready."
        ),
        "bottle_low_days": ", about {days} days",
        "bottle_empty_title": "PoolWise: {product} bottle empty",
        "bottle_empty": (
            "The {product} bottle is empty: PoolWise does not dose it until you "
            "fit a new one and press New bottle."
        ),
        "explain_boost": "Boost on until {time}: the pump runs whatever the plan.",
        "explain_running": "The pump is running.",
        "explain_stopped": "The pump is stopped.",
        "explain_unknown": "The pump state is not known.",
        "explain_hours": "{done} of {target} h filtered today (up to {maximum} h with solar surplus).",
        "explain_reason_temperature": "Hours from the water at {temperature} °C.",
        "explain_reason_winter": "Winter hours: the water is at {temperature} °C.",
        "explain_reason_minimum": "Minimum hours: the water is at {temperature} °C.",
        "explain_reason_maximum": "Maximum hours: the water is at {temperature} °C.",
        "explain_reason_fallback": (
            "Fallback hours: there is no recent water temperature taken with the "
            "pump running."
        ),
        "explain_reason_away": "Away hours: the house is not occupied.",
        "explain_reason_smart": (
            "Hours from the learned model with the water at {temperature} °C."
        ),
        "explain_reason_chemistry": (
            "Extra circulation because the chemistry needs a correction."
        ),
        "explain_smart_shadow": (
            "Smart mode in shadow: it would filter {smart} h instead of {basic} h."
        ),
    },
    "es": {
        "product_acid": "ácido",
        "product_chlorine": "cloro",
        "bottle_low_title": "PoolWise: garrafa de {product} baja",
        "bottle_low": (
            "A la garrafa de {product} le queda un {percent} % ({liters} L){days}. "
            "Ten una nueva preparada."
        ),
        "bottle_low_days": ", unos {days} días",
        "bottle_empty_title": "PoolWise: garrafa de {product} vacía",
        "bottle_empty": (
            "La garrafa de {product} está vacía: PoolWise no lo dosifica hasta que "
            "pongas una nueva y pulses Garrafa nueva."
        ),
        "explain_boost": (
            "Boost activo hasta las {time}: la bomba funciona al margen del plan."
        ),
        "explain_running": "La bomba está en marcha.",
        "explain_stopped": "La bomba está parada.",
        "explain_unknown": "No se conoce el estado de la bomba.",
        "explain_hours": "{done} de {target} h filtradas hoy (hasta {maximum} h con excedente solar).",
        "explain_reason_temperature": "Horas según el agua a {temperature} °C.",
        "explain_reason_winter": "Horas de invierno: el agua está a {temperature} °C.",
        "explain_reason_minimum": "Horas mínimas: el agua está a {temperature} °C.",
        "explain_reason_maximum": "Horas máximas: el agua está a {temperature} °C.",
        "explain_reason_fallback": (
            "Horas de reserva: no hay una temperatura reciente del agua medida con "
            "la bomba en marcha."
        ),
        "explain_reason_away": "Horas de ausencia: la casa no está habitada.",
        "explain_reason_smart": (
            "Horas del modelo aprendido con el agua a {temperature} °C."
        ),
        "explain_reason_chemistry": (
            "Circulación extra porque la química necesita una corrección."
        ),
        "explain_smart_shadow": (
            "Modo inteligente en sombra: filtraría {smart} h en vez de {basic} h."
        ),
    },
}


# Chemistry: one sentence per status of a product, and the warnings.
_CHEMISTRY: dict[str, dict[str, str]] = {
    "en": {
        "probe_ph": "pH",
        "probe_orp": "ORP",
        "chem_off": "{probe} {value}: {product} dosing is off.",
        "chem_management_off": "{probe} {value}: automatic management is off.",
        "chem_not_configured": "{probe} {value}: {volume} mL of {product} needed, but its dose and stop actions are not set.",
        "chem_pump_off": "{probe} {value} (last reading with flow): {product} waits for the pump.",
        "chem_waiting_flow": "{probe}: waiting for the water to flow long enough to trust the reading.",
        "chem_no_reading": "{probe}: there is no reading.",
        "chem_stale_reading": "{probe}: the reading is too old.",
        "chem_out_of_range": "{probe}: the reading is not credible, {product} is not dosed.",
        "chem_verifying": "{probe}: the probe is being checked, {product} is not dosed.",
        "chem_dosing": "{probe} {value}: dosing {product}.",
        "chem_mixing": "{probe} {value}: waiting for the {product} to mix before measuring again.",
        "chem_mixing_dose": "{probe} {value}: waiting for the {time} {product} dose to mix before measuring again · ~{minutes} min left.",
        "chem_mixing_settling": "{probe} {value}: the {time} {product} dose has mixed, waiting for the reading to settle.",
        "chem_mixing_paused": "{probe} {value} (last reading with flow): the {time} {product} dose still has ~{minutes} min of mixing left; the mixing goes on when the pump starts.",
        "chem_blocked": "{probe} {value}: {product} is blocked, its doses had no effect.",
        "chem_slow": "At this rate the {probe} will take about {days} days to reach {setpoint} ({daily} mL of {product} a day fit in the filtration hours): consider a manual dose of {volume} mL.",
        "chem_slow_never": "At this rate the {probe} will not reach {setpoint}: the {daily} mL of {product} a day that fit in the filtration hours do not make up for its natural drift. Consider a manual dose of {volume} mL.",
        "chem_slow_wait": "{dosed} mL of {product} have already been dosed today and {mixing} mL are still to be measured: wait for the reading after the mix before another manual dose.",
        "chem_in_range": "{probe} {value}: fine.",
        "chem_cannot_correct": "{probe} {value}: out of its band on the side {product} cannot correct.",
        "chem_ph_first": "{probe} {value}: {product} waits, the pH goes first.",
        "chem_ph_too_high": "{probe} {value}: {product} waits, the pH is too high for it to work.",
        "chem_low_confidence": "{probe} {value}: the probe is not trusted, {product} is not dosed.",
        "chem_bottle_empty": "{probe} {value}: the {product} bottle is empty.",
        "chem_waiting_other": "{probe} {value}: {volume} mL of {product} after the pause between products.",
        "chem_daily_limit": "{probe} {value}: the daily limit of {product} is reached.",
        "chem_would_dose": "{probe} {value}: would dose {volume} mL of {product} (shadow mode).",
        "chem_dose_requested": "{probe} {value}: dosing {volume} mL of {product}.",
        "chem_retry_wait": "{probe} {value}: the last {product} dose did not start, trying again shortly.",
        "interlock_title": "PoolWise: {product} dosing stopped",
        "interlock": "The filtration pump is not running: the {product} dose in progress was stopped, whoever started it, so product does not build up in the injection chamber.",
        "interlock_unconfirmed_title": "PoolWise: the {product} pump does not stop",
        "interlock_unconfirmed": "The filtration pump is not running and the {product} pump still reports it is dosing after several stop requests. Check the controller now. PoolWise keeps asking it to stop.",
        "boost_manage_title": "PoolWise: the pump was not handed back",
        "boost_manage": "The boost ended and {entity} should be on again, but it is still off after several attempts. Until it is on, whoever manages the pump does not run its filtration hours. PoolWise keeps trying; you can also turn it on yourself.",
        "interlock_stuck_title": "PoolWise: the {product} pump is still running without flow",
        "interlock_stuck": "The {product} pump is still running without flow after a minute of stop requests: check the controller. The dosing without flow alarm stays on, and PoolWise keeps asking it to stop every 30 seconds, until the pump is seen stopped or the water flows again.",
        "blocked_no_effect_title": "PoolWise: {product} blocked",
        "blocked_no_effect": "Two {product} doses in a row had no effect. Check the probe, that the bottle is not empty and that the peristaltic pump is primed, then press Resume.",
        "blocked_reversed_title": "PoolWise: {product} blocked",
        "blocked_reversed": "After two {product} doses in a row the reading moved the wrong way. Check the probe and that each bottle is on its pump, then press Resume.",
        "blocked_not_started_title": "PoolWise: {product} blocked",
        "blocked_not_started": "Three {product} doses in a row did not start. Check the controller and its dose action, then press Resume.",
        "daily_limit_title": "PoolWise: daily limit of {product}",
        "daily_limit": "The daily limit of {limit} mL of {product} is reached and the water still needs correcting. No more is dosed today.",
        "ph_low_title": "PoolWise: pH low",
        "ph_low": "The pH is {value}, below {limit}.",
        "ph_high_title": "PoolWise: pH high",
        "ph_high": "The pH is {value}, above {limit}.",
        "orp_low_title": "PoolWise: ORP low",
        "orp_low": "The ORP is {value} mV, below {limit} mV.",
        "orp_high_title": "PoolWise: ORP high",
        "orp_high": "The ORP is {value} mV, above {limit} mV.",
    },
    "es": {
        "probe_ph": "pH",
        "probe_orp": "ORP",
        "chem_off": "{probe} {value}: la dosificación de {product} está apagada.",
        "chem_management_off": "{probe} {value}: la gestión automática está apagada.",
        "chem_not_configured": "{probe} {value}: hacen falta {volume} mL de {product}, pero no están configuradas sus acciones de dosis y parada.",
        "chem_pump_off": "{probe} {value} (última lectura con caudal): el {product} espera a la bomba.",
        "chem_waiting_flow": "{probe}: esperando a que el agua circule lo suficiente para fiarse de la lectura.",
        "chem_no_reading": "{probe}: no hay lectura.",
        "chem_stale_reading": "{probe}: la lectura es demasiado antigua.",
        "chem_out_of_range": "{probe}: la lectura no es creíble, no se dosifica {product}.",
        "chem_verifying": "{probe}: se está verificando la sonda, no se dosifica {product}.",
        "chem_dosing": "{probe} {value}: dosificando {product}.",
        "chem_mixing": "{probe} {value}: esperando a que el {product} se mezcle para volver a medir.",
        "chem_mixing_dose": "{probe} {value}: esperando la mezcla de la dosis de {product} de las {time} para volver a medir · faltan ~{minutes} min.",
        "chem_mixing_settling": "{probe} {value}: la dosis de {product} de las {time} ya se ha mezclado, esperando a que la lectura se estabilice.",
        "chem_mixing_paused": "{probe} {value} (última lectura con caudal): a la dosis de {product} de las {time} le faltan ~{minutes} min de mezcla; la mezcla sigue cuando arranque la depuradora.",
        "chem_blocked": "{probe} {value}: el {product} está bloqueado, sus dosis no hicieron efecto.",
        "chem_slow": "A este ritmo, el {probe} tardará ~{days} días en llegar a {setpoint} (caben {daily} mL de {product} al día en las horas de filtrado): considera una dosis manual de {volume} mL.",
        "chem_slow_never": "A este ritmo, el {probe} no llegará a {setpoint}: los {daily} mL de {product} al día que caben en las horas de filtrado no compensan su deriva natural. Considera una dosis manual de {volume} mL.",
        "chem_slow_wait": "Hoy ya se han echado {dosed} mL de {product} y {mixing} mL aún no se han medido: espera a la lectura tras la mezcla antes de otra dosis manual.",
        "chem_in_range": "{probe} {value}: correcto.",
        "chem_cannot_correct": "{probe} {value}: fuera de su banda por el lado que el {product} no puede corregir.",
        "chem_ph_first": "{probe} {value}: el {product} espera, primero va el pH.",
        "chem_ph_too_high": "{probe} {value}: el {product} espera, el pH está demasiado alto para que actúe.",
        "chem_low_confidence": "{probe} {value}: la sonda no es fiable, no se dosifica {product}.",
        "chem_bottle_empty": "{probe} {value}: la garrafa de {product} está vacía.",
        "chem_waiting_other": "{probe} {value}: {volume} mL de {product} tras la pausa entre productos.",
        "chem_daily_limit": "{probe} {value}: se ha alcanzado el tope diario de {product}.",
        "chem_would_dose": "{probe} {value}: dosificaría {volume} mL de {product} (modo sombra).",
        "chem_dose_requested": "{probe} {value}: dosificando {volume} mL de {product}.",
        "chem_retry_wait": "{probe} {value}: la última dosis de {product} no arrancó, se reintenta en breve.",
        "interlock_title": "PoolWise: dosis de {product} parada",
        "interlock": "La depuradora no está en marcha: se ha parado la dosis de {product} en curso, la haya arrancado quien la haya arrancado, para que no se acumule producto en la cámara de inyección.",
        "interlock_unconfirmed_title": "PoolWise: la peristáltica de {product} no se para",
        "interlock_unconfirmed": "La depuradora no está en marcha y la peristáltica de {product} sigue indicando que dosifica tras varias órdenes de parada. Revisa el controlador ahora. PoolWise sigue pidiéndole que pare.",
        "boost_manage_title": "PoolWise: no se ha devuelto el control de la depuradora",
        "boost_manage": "El Boost ha terminado y {entity} debería estar otra vez encendido, pero sigue apagado tras varios intentos. Mientras no lo esté, quien gestiona la depuradora no hará sus horas de filtrado. PoolWise sigue intentándolo; también puedes encenderlo tú.",
        "interlock_stuck_title": "PoolWise: la peristáltica de {product} sigue en marcha sin caudal",
        "interlock_stuck": "La peristáltica de {product} sigue en marcha sin caudal tras un minuto de órdenes de parada: revisa el controlador. La alarma de dosificación sin caudal sigue activa, y PoolWise le sigue pidiendo que pare cada 30 segundos, hasta que se vea parada o vuelva el caudal.",
        "blocked_no_effect_title": "PoolWise: {product} bloqueado",
        "blocked_no_effect": "Dos dosis seguidas de {product} no han hecho efecto. Revisa la sonda, que la garrafa no esté vacía y que la peristáltica esté cebada, y pulsa Reanudar.",
        "blocked_reversed_title": "PoolWise: {product} bloqueado",
        "blocked_reversed": "Tras dos dosis seguidas de {product} la lectura se ha movido al revés. Revisa la sonda y que cada garrafa esté en su peristáltica, y pulsa Reanudar.",
        "blocked_not_started_title": "PoolWise: {product} bloqueado",
        "blocked_not_started": "Tres dosis seguidas de {product} no han arrancado. Revisa el controlador y su acción de dosis, y pulsa Reanudar.",
        "daily_limit_title": "PoolWise: tope diario de {product}",
        "daily_limit": "Se ha alcanzado el tope diario de {limit} mL de {product} y el agua sigue necesitando corrección. Hoy no se dosifica más.",
        "ph_low_title": "PoolWise: pH bajo",
        "ph_low": "El pH está en {value}, por debajo de {limit}.",
        "ph_high_title": "PoolWise: pH alto",
        "ph_high": "El pH está en {value}, por encima de {limit}.",
        "orp_low_title": "PoolWise: ORP bajo",
        "orp_low": "El ORP está en {value} mV, por debajo de {limit} mV.",
        "orp_high_title": "PoolWise: ORP alto",
        "orp_high": "El ORP está en {value} mV, por encima de {limit} mV.",
    },
}
for _language, _texts in _CHEMISTRY.items():
    MESSAGES[_language].update(_texts)


# Probes: warnings and the sentence of the explanation.
_PROBES: dict[str, dict[str, str]] = {
    "en": {
        "probe_test_reference": "reference reading",
        "probe_test_secondary": "secondary probe",
        "probe_test_model": "response to the doses",
        "probe_test_signal": "signal",
        "probe_test_verification": "check in a standard solution",
        "probe_test_calibration": "calibration",
        "probe_test_life": "end of life",
        "probe_confidence_medium": "The {probe} probe is under watch (estimated deviation {deviation}).",
        "probe_confidence_low": "The {probe} probe is not trusted (estimated deviation {deviation}).",
        "calibration_due_title": "PoolWise: calibrate the {probe} probe",
        "calibration_due": "The {probe} probe is due for calibration in {days} days.",
        "calibration_overdue_title": "PoolWise: calibrate the {probe} probe",
        "calibration_overdue": "The calibration of the {probe} probe is {days} days overdue.",
        "life_ending_title": "PoolWise: the {probe} probe is near its end of life",
        "life_ending": "The {probe} probe reaches the end of its typical life in {days} days. Have a new one ready.",
        "life_ended_title": "PoolWise: the {probe} probe is past its life",
        "life_ended": "The {probe} probe is {days} days past its typical life. Replace it and press New probe.",
        "confidence_low_title": "PoolWise: the {probe} probe is not trusted",
        "confidence_low": "The {probe} probe failed these checks: {reasons}. The {product} is not dosed on its readings (or only the minimum dose, if you chose so) until it is calibrated, checked or replaced.",
    },
    "es": {
        "probe_test_reference": "medida de referencia",
        "probe_test_secondary": "sonda secundaria",
        "probe_test_model": "respuesta a las dosis",
        "probe_test_signal": "señal",
        "probe_test_verification": "verificación con solución patrón",
        "probe_test_calibration": "calibración",
        "probe_test_life": "fin de vida",
        "probe_confidence_medium": "La sonda de {probe} está en observación (desviación estimada {deviation}).",
        "probe_confidence_low": "La sonda de {probe} no es fiable (desviación estimada {deviation}).",
        "calibration_due_title": "PoolWise: calibra la sonda de {probe}",
        "calibration_due": "A la sonda de {probe} le toca calibración en {days} días.",
        "calibration_overdue_title": "PoolWise: calibra la sonda de {probe}",
        "calibration_overdue": "La calibración de la sonda de {probe} lleva {days} días de retraso.",
        "life_ending_title": "PoolWise: la sonda de {probe} se acerca al fin de su vida",
        "life_ending": "La sonda de {probe} llega al final de su vida típica en {days} días. Ten una nueva preparada.",
        "life_ended_title": "PoolWise: la sonda de {probe} ha superado su vida",
        "life_ended": "La sonda de {probe} lleva {days} días por encima de su vida típica. Cámbiala y pulsa Sonda nueva.",
        "confidence_low_title": "PoolWise: la sonda de {probe} no es fiable",
        "confidence_low": "La sonda de {probe} ha fallado estas pruebas: {reasons}. El {product} no se dosifica con sus lecturas (o solo la dosis mínima, si así lo elegiste) hasta que se calibre, se verifique o se cambie.",
    },
}
for _language, _texts in _PROBES.items():
    MESSAGES[_language].update(_texts)


# Bottles, suggested doses and manual doses.
_DOSES: dict[str, dict[str, str]] = {
    "en": {
        "bottle_low_by_percent": (
            "The {product} bottle has {percent} % left ({liters} L), below the "
            "{threshold} % warning level. Have a new one ready."
        ),
        "bottle_low_by_days": (
            "The {product} bottle has about {days} days left at the current rate "
            "({percent} %, {liters} L). Have a new one ready."
        ),
        "acid_safety_note": (
            "Add half now with the pump running, wait for it to mix and measure "
            "again before adding the rest. Wear gloves and goggles, pour the acid "
            "into the water (never water into acid) and never mix it with chlorine."
        ),
        "manual_no_response_title": "PoolWise: the {product} dose did nothing",
        "manual_no_response": (
            "The pump turned for {volume} mL of {product} but the {probe} did not "
            "move: is liquid coming out? Is the pump primed? Check the tube, the "
            "injector and the bottle."
        ),
        "manual_no_response_none_title": "PoolWise: the {product} dose did nothing",
        "manual_no_response_none": (
            "The pump turned for {volume} mL of {product} but the {probe} did not "
            "move, and the scale says nothing left the bottle: the pump is not "
            "primed, the tube is out of the liquid or the bottle is empty."
        ),
        "manual_no_response_left_title": "PoolWise: the {product} dose did nothing",
        "manual_no_response_left": (
            "The pump turned for {volume} mL of {product} and the scale says the "
            "liquid left the bottle, but the {probe} did not move: check for a leak "
            "before the injector, the product in the bottle and the probe."
        ),
        "manual_dose_failed_title": "PoolWise: the {product} dose was not given",
        "manual_dose_failed": "The suggested {product} dose failed: {error}",
    },
    "es": {
        "bottle_low_by_percent": (
            "A la garrafa de {product} le queda un {percent} % ({liters} L), por "
            "debajo del aviso del {threshold} %. Ten una nueva preparada."
        ),
        "bottle_low_by_days": (
            "A la garrafa de {product} le quedan ~{days} días al ritmo actual "
            "({percent} %, {liters} L). Ten una nueva preparada."
        ),
        "acid_safety_note": (
            "Echa la mitad ahora con la bomba en marcha, espera a que se mezcle y "
            "vuelve a medir antes de echar el resto. Usa guantes y gafas, vierte "
            "el ácido sobre el agua (nunca agua sobre ácido) y no lo mezcles nunca "
            "con cloro."
        ),
        "manual_no_response_title": "PoolWise: la dosis de {product} no ha hecho nada",
        "manual_no_response": (
            "La bomba ha girado para {volume} mL de {product} pero el {probe} no se "
            "ha movido: ¿sale líquido? ¿está cebada? Revisa el tubo, el inyector y "
            "la garrafa."
        ),
        "manual_no_response_none_title": (
            "PoolWise: la dosis de {product} no ha hecho nada"
        ),
        "manual_no_response_none": (
            "La bomba ha girado para {volume} mL de {product} pero el {probe} no se "
            "ha movido, y la báscula dice que no ha salido nada de la garrafa: la "
            "bomba no está cebada, el tubo no llega al líquido o la garrafa está "
            "vacía."
        ),
        "manual_no_response_left_title": (
            "PoolWise: la dosis de {product} no ha hecho nada"
        ),
        "manual_no_response_left": (
            "La bomba ha girado para {volume} mL de {product} y la báscula dice que "
            "el líquido ha salido de la garrafa, pero el {probe} no se ha movido: "
            "revisa si hay una fuga antes del inyector, el producto de la garrafa y "
            "la sonda."
        ),
        "manual_dose_failed_title": "PoolWise: no se ha dado la dosis de {product}",
        "manual_dose_failed": "La dosis sugerida de {product} ha fallado: {error}",
    },
}
for _language, _texts in _DOSES.items():
    MESSAGES[_language].update(_texts)


# --- 0.7.1: doses without effect, the learned ratio, the chlorine dose ------
_TEXTS_0_7_1: dict[str, dict[str, str]] = {
    "en": {
        "blocked_no_effect": (
            "{volume} mL of {product} were counted in {doses} doses with no effect: "
            "check the suction tube and the priming of the bottle (the pump may "
            "turn without taking any liquid), and the probe. Automatic dosing of "
            "{product} is blocked until you press Resume. Those doses are marked "
            "as unconfirmed in the bottle: with Adjust a bottle you can give them "
            "back or keep them counted."
        ),
        "blocked_no_effect_none_title": "PoolWise: {product} blocked",
        "blocked_no_effect_none": (
            "{volume} mL of {product} were counted with no effect, and the scale "
            "says nothing left the bottle: check the suction tube and the priming "
            "of the bottle. Automatic dosing of {product} is blocked until you "
            "press Resume. The volume is marked as unconfirmed in the bottle: "
            "with Adjust a bottle you can give it back."
        ),
        "blocked_no_effect_left_title": "PoolWise: {product} blocked",
        "blocked_no_effect_left": (
            "{volume} mL of {product} were dosed in {doses} doses with no effect, "
            "although the scale says the liquid left the bottle: the suction "
            "works. Check for a leak before the injector, the product in the "
            "bottle and the probe, then press Resume."
        ),
        "ratio_shift_title": "PoolWise: the {product} dose ratio changed suddenly",
        "ratio_shift_more": (
            "The last doses of {product} did about {percent} % less than the ones "
            "before, and it holds. A new bottle of another product? A problem "
            "with the suction or the priming? Has the alkalinity changed?"
        ),
        "ratio_shift_less": (
            "The last doses of {product} did about {percent} % more than the ones "
            "before, and it holds. A new bottle of another product? Has the "
            "alkalinity changed? Has the pool lost water?"
        ),
        "chlorine_safety_note": (
            "Add half now with the pump running, wait for it to mix and measure "
            "the free chlorine again before adding the rest. Wear gloves and "
            "goggles and never mix chlorine with acid."
        ),
    },
    "es": {
        "blocked_no_effect": (
            "Se han contado {volume} mL de {product} en {doses} dosis sin efecto: "
            "revisa la aspiración y el cebado de la garrafa (la bomba puede girar "
            "sin aspirar líquido), y la sonda. La dosificación automática de "
            "{product} queda bloqueada hasta que pulses Reanudar. Esas dosis "
            "quedan marcadas como sin confirmar en la garrafa: con Ajustar una "
            "garrafa puedes devolverlas o dejarlas contadas."
        ),
        "blocked_no_effect_none_title": "PoolWise: {product} bloqueado",
        "blocked_no_effect_none": (
            "Se han contado {volume} mL de {product} sin efecto, y la báscula dice "
            "que no ha salido nada de la garrafa: revisa la aspiración y el cebado "
            "de la garrafa. La dosificación automática de {product} queda "
            "bloqueada hasta que pulses Reanudar. El volumen queda marcado como "
            "sin confirmar en la garrafa: con Ajustar una garrafa puedes "
            "devolverlo."
        ),
        "blocked_no_effect_left_title": "PoolWise: {product} bloqueado",
        "blocked_no_effect_left": (
            "Se han dosificado {volume} mL de {product} en {doses} dosis sin "
            "efecto, aunque la báscula dice que el líquido ha salido de la "
            "garrafa: la aspiración funciona. Revisa si hay una fuga antes del "
            "inyector, el producto de la garrafa y la sonda, y pulsa Reanudar."
        ),
        "ratio_shift_title": (
            "PoolWise: el ratio de dosis de {product} ha cambiado de golpe"
        ),
        "ratio_shift_more": (
            "Las últimas dosis de {product} han hecho alrededor de un {percent} % "
            "menos que las anteriores, y se mantiene. ¿Garrafa nueva de otro "
            "producto? ¿Aspiración o cebado? ¿Ha cambiado la alcalinidad?"
        ),
        "ratio_shift_less": (
            "Las últimas dosis de {product} han hecho alrededor de un {percent} % "
            "más que las anteriores, y se mantiene. ¿Garrafa nueva de otro "
            "producto? ¿Ha cambiado la alcalinidad? ¿Ha perdido agua la piscina?"
        ),
        "chlorine_safety_note": (
            "Añade la mitad ahora con la bomba en marcha, espera a que se mezcle y "
            "vuelve a medir el cloro libre antes de añadir el resto. Usa guantes "
            "y gafas y no mezcles nunca cloro con ácido."
        ),
    },
}
for _language, _texts in _TEXTS_0_7_1.items():
    MESSAGES[_language].update(_texts)


def language(hass: HomeAssistant) -> str:
    """Return the language of the messages for this Home Assistant."""
    code = (hass.config.language or "en").split("-")[0].lower()
    return code if code in MESSAGES else "en"


def text(hass: HomeAssistant, key: str, **placeholders: Any) -> str:
    """Return a message in the language of Home Assistant."""
    lang = language(hass)
    template = MESSAGES[lang].get(key) or MESSAGES["en"][key]
    return template.format(**placeholders)


def number(hass: HomeAssistant, value: float, decimals: int = 1) -> str:
    """Format a number with the decimal separator of the language."""
    formatted = f"{value:.{decimals}f}"
    if decimals:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted.replace(".", ",") if language(hass) == "es" else formatted
