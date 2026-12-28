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

# Texts added in 0.8.0: (key, English, Spanish).
_TEXTS_0_8: tuple[tuple[str, str, str], ...] = (
    (
        "explain_reason_turnover",
        "Hours of a full turnover of the water: the rule asked for less.",
        "Horas de una renovación completa del agua: la regla pedía menos.",
    ),
    (
        "explain_reason_rain",
        "More hours today after the heavy rain.",
        "Más horas hoy por la lluvia fuerte.",
    ),
    (
        "explain_unmanaged",
        "Cooperative mode is on, but SolarSplit does not switch the pump now ({reason}).",
        "El modo cooperativo está activo, pero SolarSplit no maneja la bomba ahora ({reason}).",
    ),
    (
        "explain_run_active",
        "SolarSplit runs the pump at PoolWise's request ({what}) until {time}.",
        "SolarSplit mantiene la bomba en marcha a petición de PoolWise ({what}) hasta las {time}.",
    ),
    (
        "explain_hold_active",
        "SolarSplit will not stop the pump until {time} ({what}).",
        "SolarSplit no parará la bomba hasta las {time} ({what}).",
    ),
    (
        "explain_request_refused",
        "SolarSplit did not allow the request ({what}): {reason}.",
        "SolarSplit no ha permitido la petición ({what}): {reason}.",
    ),
    (
        "explain_dose_refused",
        "The {product} dose waits: {reason}.",
        "La dosis de {product} espera: {reason}.",
    ),
    (
        "explain_safety_stop",
        "The pump is stopped for safety: it was on and moved no water. Check it "
        "and press Acknowledge the safety stop.",
        "La bomba está parada por seguridad: estaba encendida y no movía agua. "
        "Revísala y pulsa Reconocer la parada de seguridad.",
    ),
    (
        "explain_frost",
        "Frost protection: the pump runs while the air is this cold.",
        "Protección antiheladas: la bomba funciona mientras el aire esté tan frío.",
    ),
    (
        "explain_shock_pending",
        "A shock chlorination is waiting for the night and for the pH to be in range.",
        "Hay una cloración de choque esperando a la noche y a que el pH esté en rango.",
    ),
    (
        "explain_shock_dosing",
        "Shock chlorination in progress: do not swim.",
        "Cloración de choque en curso: no te bañes.",
    ),
    (
        "explain_shock_active",
        "After the shock chlorination: wait for the ORP to come back into its range before swimming.",
        "Tras la cloración de choque: espera a que el ORP vuelva a su rango antes de bañarte.",
    ),
    (
        "explain_scale_unconfirmed",
        "The last {product} dose did not leave the bottle (the scale expected "
        "{expected} g): {product} is blocked until you press Resume.",
        "La última dosis de {product} no ha salido de la garrafa (la báscula "
        "esperaba {expected} g): {product} queda bloqueado hasta que pulses Reanudar.",
    ),
    (
        "chem_waiting_hold",
        "{probe} at {value}: {volume} mL of {product} wait for SolarSplit to keep the pump running.",
        "{probe} en {value}: {volume} mL de {product} esperan a que SolarSplit mantenga la bomba en marcha.",
    ),
    (
        "chem_hold_rejected",
        "{probe} at {value}: SolarSplit did not guarantee the pump for the "
        "{product} dose; PoolWise asks again in a few minutes.",
        "{probe} en {value}: SolarSplit no ha garantizado la bomba para la dosis "
        "de {product}; PoolWise lo vuelve a pedir en unos minutos.",
    ),
    (
        "chem_stop_soon",
        "{probe} at {value}: the pump stops before the {product} dose would end; it waits for the next run.",
        "{probe} en {value}: la bomba se para antes de que acabe la dosis de {product}; espera a la siguiente marcha.",
    ),
    (
        "chem_waiting_evening",
        "{probe} at {value}: the {product} is kept for dusk, when the sun no longer burns it.",
        "{probe} en {value}: el {product} se guarda para el atardecer, cuando el sol ya no lo consume.",
    ),
    (
        "chem_scale_unconfirmed",
        "{probe} at {value}: {product} is blocked, the last dose did not leave the bottle.",
        "{probe} en {value}: {product} bloqueado, la última dosis no salió de la garrafa.",
    ),
    (
        "chem_safety_stop",
        "{probe} at {value}: no {product} while the pump is stopped for safety.",
        "{probe} en {value}: sin {product} mientras la bomba esté parada por seguridad.",
    ),
    ("request_boost", "boost", "boost"),
    ("request_dose", "a dose", "una dosis"),
    ("request_dose_acid", "the acid dose", "la dosis de ácido"),
    ("request_dose_chlorine", "the chlorine dose", "la dosis de cloro"),
    ("request_reading", "a fresh reading", "una lectura fresca"),
    ("request_shock", "shock chlorination", "cloración de choque"),
    ("request_frost", "frost protection", "protección antiheladas"),
    ("request_other", "{reason}", "{reason}"),
    (
        "refusal_water_heater_priority",
        "hot water comes first right now",
        "el agua caliente va primero ahora mismo",
    ),
    (
        "refusal_safety_stop",
        "the pump is stopped for safety",
        "la bomba está parada por seguridad",
    ),
    (
        "refusal_grid_limit",
        "the grid limit would be exceeded",
        "se superaría el límite de red",
    ),
    (
        "refusal_shadow",
        "the load is in shadow mode in SolarSplit",
        "la carga está en modo sombra en SolarSplit",
    ),
    (
        "refusal_unmanaged",
        "SolarSplit does not manage the load",
        "SolarSplit no gestiona la carga",
    ),
    ("refusal_paused", "SolarSplit is paused", "SolarSplit está en pausa"),
    (
        "refusal_blocked",
        "the load is blocked in SolarSplit",
        "la carga está bloqueada en SolarSplit",
    ),
    (
        "refusal_manual",
        "the pump was switched by hand",
        "la bomba se ha accionado a mano",
    ),
    (
        "refusal_unavailable",
        "the pump switch is unavailable",
        "el interruptor de la bomba no está disponible",
    ),
    (
        "refusal_expired",
        "the request arrived too late",
        "la petición llegó demasiado tarde",
    ),
    (
        "refusal_invalid",
        "SolarSplit did not understand the request",
        "SolarSplit no ha entendido la petición",
    ),
    (
        "refusal_not_supported",
        "SolarSplit does not support this request",
        "SolarSplit no admite esta petición",
    ),
    (
        "refusal_too_short",
        "the pump was only guaranteed for less than the dose takes",
        "solo se garantizaba la bomba menos de lo que dura la dosis",
    ),
    (
        "refusal_dose_too_long",
        "the dose takes longer than the longest hold allowed",
        "la dosis dura más que la retención máxima permitida",
    ),
    ("refusal_no_answer", "SolarSplit did not answer", "SolarSplit no ha contestado"),
    (
        "refusal_not_sent",
        "the request could not be sent",
        "no se ha podido enviar la petición",
    ),
    (
        "refusal_stop_notice",
        "the pump is about to stop",
        "la bomba está a punto de pararse",
    ),
    ("refusal_rejected", "SolarSplit refused it", "SolarSplit la ha rechazado"),
    ("refusal_other", "{reason}", "{reason}"),
    ("chlorine_trichlor", "trichlor", "tricloro"),
    ("chlorine_dichlor", "dichlor", "dicloro"),
    ("chlorine_calcium_hypochlorite", "calcium hypochlorite", "hipoclorito cálcico"),
    ("chlorine_sodium_hypochlorite", "liquid chlorine", "cloro líquido"),
    (
        "balance_advice_corrosive",
        "raise the total alkalinity (sodium bicarbonate) or the calcium "
        "hardness, or let the pH sit a little higher",
        "sube la alcalinidad total (bicarbonato sódico) o la dureza cálcica, o "
        "deja el pH un poco más alto",
    ),
    (
        "balance_advice_scaling",
        "lower the pH or the total alkalinity (acid), or dilute with fresh "
        "water if the hardness is high",
        "baja el pH o la alcalinidad total (ácido), o diluye con agua nueva si "
        "la dureza es alta",
    ),
    (
        "balance_corrosive_title",
        "PoolWise: corrosive water",
        "PoolWise: agua corrosiva",
    ),
    (
        "balance_corrosive",
        "The Langelier index is {index} (target −0.3 to +0.3): the water "
        "attacks grout, metal and the heater. What to do: {advice}.",
        "El índice de Langelier es {index} (objetivo −0,3 a +0,3): el agua "
        "ataca las juntas, el metal y el calentador. Qué hacer: {advice}.",
    ),
    ("balance_scaling_title", "PoolWise: scaling water", "PoolWise: agua incrustante"),
    (
        "balance_scaling",
        "The Langelier index is {index} (target −0.3 to +0.3): scale will "
        "form on the walls, the filter and the probes. What to do: {advice}.",
        "El índice de Langelier es {index} (objetivo −0,3 a +0,3): se formará "
        "cal en las paredes, el filtro y las sondas. Qué hacer: {advice}.",
    ),
    (
        "cya_high_title",
        "PoolWise: too much stabiliser",
        "PoolWise: demasiado estabilizante",
    ),
    (
        "cya_high",
        "The cyanuric acid is about {value} ppm (limit {limit}): chlorine works "
        "worse and needs at least {minimum} ppm of free chlorine. Do not add "
        "trichlor or dichlor; the only way down is to renew part of the water.",
        "El ácido cianúrico está en unos {value} ppm (límite {limit}): el cloro "
        "trabaja peor y hacen falta al menos {minimum} ppm de cloro libre. No "
        "añadas tricloro ni dicloro; solo baja renovando parte del agua.",
    ),
    (
        "water_test_due_title",
        "PoolWise: time for a water test",
        "PoolWise: toca analizar el agua",
    ),
    (
        "water_test_due",
        "The last water test is more than {days} days old. Measure pH, free "
        "chlorine, total alkalinity, calcium hardness and cyanuric acid and "
        "enter them with poolwise.log_water_test.",
        "El último análisis del agua tiene más de {days} días. Mide pH, cloro "
        "libre, alcalinidad total, dureza cálcica y ácido cianúrico y "
        "anótalos con poolwise.log_water_test.",
    ),
    (
        "kit_check_due_title",
        "PoolWise: check the {probe} probe with the kit",
        "PoolWise: comprueba la sonda de {probe} con el kit",
    ),
    (
        "kit_check_due",
        "The {probe} probe has not been compared with a test kit for more "
        "than {days} days. Measure with the kit and enter the value: that is "
        "how PoolWise knows whether the probe can still be trusted.",
        "Hace más de {days} días que no se compara la sonda de {probe} con un "
        "kit. Mide con el kit y anota el valor: así sabe PoolWise si la sonda "
        "sigue siendo fiable.",
    ),
    (
        "probe_decalibrated_title",
        "PoolWise: the {probe} probe is still not trusted",
        "PoolWise: la sonda de {probe} sigue sin ser fiable",
    ),
    (
        "probe_decalibrated",
        "The {probe} probe is still not trusted ({reasons}) and {product} is "
        "not dosed. What to do: {advice} If you have checked it and want "
        "{product} dosed anyway, press Acknowledge.",
        "La sonda de {probe} sigue sin ser fiable ({reasons}) y no se dosifica "
        "{product}. Qué hacer: {advice} Si ya la has revisado y quieres que se "
        "dosifique {product} igualmente, pulsa Reconocer.",
    ),
    (
        "probe_advice_ph",
        "clean the probe, recalibrate it with the pH 4, 7 and 10 buffers and, "
        "if it still drifts or answers slowly, replace it.",
        "limpia la sonda, recalíbrala con los tampones de pH 4, 7 y 10 y, si "
        "sigue derivando o responde despacio, cámbiala.",
    ),
    (
        "probe_advice_orp",
        "clean the probe, check it with the ORP reference solution and, if it "
        "reads far from it or answers slowly, replace it.",
        "limpia la sonda, compruébala con la solución patrón de ORP y, si lee "
        "lejos de ella o responde despacio, cámbiala.",
    ),
    (
        "frost_on_title",
        "PoolWise: frost protection",
        "PoolWise: protección antiheladas",
    ),
    (
        "frost_on",
        "The air is at {temperature} °C: the pump runs so the water does not "
        "freeze in the pipes.",
        "El aire está a {temperature} °C: la bomba funciona para que el agua no "
        "se hiele en las tuberías.",
    ),
    ("rain_heavy_title", "PoolWise: heavy rain", "PoolWise: lluvia fuerte"),
    (
        "rain_heavy",
        "About {rain} mm of rain today: {hours} h more of filtration and a "
        "fresh pH and ORP reading. Rain dilutes the chlorine and brings dirt.",
        "Unos {rain} mm de lluvia hoy: {hours} h más de filtración y una lectura "
        "fresca de pH y ORP. La lluvia diluye el cloro y trae suciedad.",
    ),
    (
        "filter_hours_due_title",
        "PoolWise: time to clean the filter",
        "PoolWise: toca limpiar el filtro",
    ),
    (
        "filter_hours_due",
        "The pump has run {hours} h since the filter was last cleaned. "
        "Backwash it (or clean the cartridge) and press Filter cleaned.",
        "La bomba lleva {hours} h desde la última limpieza del filtro. Haz un "
        "lavado (o limpia el cartucho) y pulsa Filtro limpiado.",
    ),
    (
        "filter_pressure_high_title",
        "PoolWise: filter pressure high",
        "PoolWise: presión del filtro alta",
    ),
    (
        "filter_pressure_high",
        "The pressure of the filter is over its limit: backwash it and press "
        "Filter cleaned.",
        "La presión del filtro supera su límite: haz un lavado y pulsa Filtro "
        "limpiado.",
    ),
    (
        "filter_clogged_title",
        "PoolWise: filter or basket probably clogged",
        "PoolWise: filtro o cesto probablemente obstruidos",
    ),
    (
        "filter_clogged",
        "The pump has been drawing {deviation} % less power than with a "
        "clean filter for several runs: the filter or the pump basket are "
        "probably clogged. Clean them and press Filter cleaned.",
        "La bomba lleva varias marchas consumiendo un {deviation} % menos que "
        "con el filtro limpio: el filtro o el cesto de la bomba probablemente "
        "estén obstruidos. Límpialos y pulsa Filtro limpiado.",
    ),
    (
        "filter_high_power_title",
        "PoolWise: the pump draws more power than usual",
        "PoolWise: la bomba consume más de lo habitual",
    ),
    (
        "filter_high_power",
        "The pump has been drawing {deviation} % more power than usual for "
        "several runs: there may be a mechanical problem (bearings, impeller, "
        "a valve half closed).",
        "La bomba lleva varias marchas consumiendo un {deviation} % más de lo "
        "habitual: puede haber un problema mecánico (rodamientos, turbina, "
        "una válvula a medio cerrar).",
    ),
    (
        "pump_no_flow_title",
        "PoolWise: URGENT, the pump moves no water",
        "PoolWise: URGENTE, la bomba no mueve agua",
    ),
    (
        "pump_no_flow",
        "The pump is on and draws only {power} W: it is running dry or "
        "blocked. PoolWise has stopped both dosing pumps and the filtration "
        "pump. Check the water level, the basket and the valves, then press "
        "Acknowledge the safety stop.",
        "La bomba está encendida y solo consume {power} W: trabaja en seco o "
        "está bloqueada. PoolWise ha parado las dos dosificadoras y la bomba "
        "de filtración. Revisa el nivel del agua, el cesto y las válvulas y "
        "pulsa Reconocer la parada de seguridad.",
    ),
    (
        "tablets_replenish_title",
        "PoolWise: the tablets are running out",
        "PoolWise: las pastillas se acaban",
    ),
    (
        "tablets_replenish",
        "The tablets in the floater are about to dissolve completely. Add "
        "more (and log them) or press Tablets removed.",
        "Las pastillas del flotador están a punto de disolverse del todo. "
        "Repón (y anótalas) o pulsa Pastillas retiradas.",
    ),
    (
        "suggest_tablets",
        "Put {count} {product} tablets in the floater: {why}.",
        "Pon {count} pastillas de {product} en el flotador: {why}.",
    ),
    (
        "suggest_no_stabilised",
        "The pool needs more chlorine, but the cyanuric acid is about {cya} ppm "
        "(limit {limit}): no trichlor or dichlor; use liquid chlorine or "
        "calcium hypochlorite.",
        "La piscina necesita más cloro, pero el ácido cianúrico está en unos "
        "{cya} ppm (límite {limit}): ni tricloro ni dicloro; usa cloro líquido "
        "o hipoclorito cálcico.",
    ),
    (
        "suggest_granular",
        "Dissolve {grams} g of {product} and pour it in with the pump "
        "running (raises the free chlorine about {rise} ppm). Do not swim "
        "for about {hours} h.",
        "Disuelve {grams} g de {product} y échalo con la bomba en marcha (sube "
        "el cloro libre unos {rise} ppm). No te bañes durante unas {hours} h.",
    ),
    (
        "suggest_why_demand",
        "the pool asks for more chlorine than the pump may give in a day",
        "la piscina pide más cloro del que la bomba puede dar en un día",
    ),
    (
        "suggest_why_blocked",
        "the chlorine pump is blocked",
        "la bomba de cloro está bloqueada",
    ),
    (
        "suggest_why_unconfirmed",
        "the last chlorine dose did not leave the bottle",
        "la última dosis de cloro no salió de la garrafa",
    ),
    (
        "suggest_why_bottle",
        "the chlorine bottle is running out",
        "la garrafa de cloro se acaba",
    ),
    ("suggest_why_heat", "the water is very warm", "el agua está muy caliente"),
    (
        "suggest_why_away",
        "the house has been empty for days",
        "la casa lleva días vacía",
    ),
    (
        "manual_suggestion_title",
        "PoolWise: something to add by hand",
        "PoolWise: algo que añadir a mano",
    ),
    ("manual_suggestion", "{suggestion}", "{suggestion}"),
    (
        "shock_planned_title",
        "PoolWise: shock chlorination planned",
        "PoolWise: cloración de choque prevista",
    ),
    (
        "shock_planned",
        "PoolWise will shock the pool tonight, once the pH is in range: {why}. "
        "Do not swim until the ORP is back in its range.",
        "PoolWise hará una cloración de choque esta noche, con el pH en rango: "
        "{why}. No te bañes hasta que el ORP vuelva a su rango.",
    ),
    ("shock_why_rain", "it has rained heavily", "ha llovido con fuerza"),
    ("shock_why_bathers", "many hours of swimming today", "muchas horas de baño hoy"),
    ("shock_why_heat", "the water is very warm", "el agua está muy caliente"),
    ("shock_why_orp_low", "the ORP has been low for hours", "el ORP lleva horas bajo"),
    (
        "shock_done_title",
        "PoolWise: shock chlorination done",
        "PoolWise: cloración de choque hecha",
    ),
    (
        "shock_done",
        "{given} mL of chlorine given. Do not swim until the ORP is back in its range.",
        "Se han dado {given} mL de cloro. No te bañes hasta que el ORP vuelva a su rango.",
    ),
    (
        "shock_partial_title",
        "PoolWise: shock chlorination cut short",
        "PoolWise: cloración de choque incompleta",
    ),
    (
        "shock_partial",
        "{given} of the {total} mL of the shock were given: the rest would go "
        "over the daily limit. To give it all, call poolwise.shock with confirm.",
        "Se han dado {given} de los {total} mL del choque: el resto superaría "
        "el tope diario. Para darlo entero, llama a poolwise.shock con confirm.",
    ),
    (
        "shock_failed_title",
        "PoolWise: the shock chlorination stopped",
        "PoolWise: la cloración de choque se ha detenido",
    ),
    (
        "shock_failed",
        "The shock stopped after {given} of {total} mL: {error}",
        "El choque se ha detenido tras {given} de {total} mL: {error}",
    ),
    (
        "scale_unconfirmed_title",
        "PoolWise: the {product} dose did not leave the bottle",
        "PoolWise: la dosis de {product} no ha salido de la garrafa",
    ),
    (
        "scale_unconfirmed",
        "The scale expected the {product} bottle to lose {expected} g and it "
        "lost {dropped} g: air in the line or an empty bottle. The dosing pump "
        "was stopped, the dose is not counted and {product} is blocked until "
        "you check it and press Resume.",
        "La báscula esperaba que la garrafa de {product} perdiera {expected} g "
        "y ha perdido {dropped} g: aire en el conducto o garrafa vacía. Se ha "
        "parado la dosificadora, la dosis no se cuenta y {product} queda "
        "bloqueado hasta que lo revises y pulses Reanudar.",
    ),
)
# Texts added in 0.8.1: (key, English, Spanish).
_TEXTS_0_8_1: tuple[tuple[str, str, str], ...] = (
    (
        "explain_automatic_shadow",
        "Automatic mode in shadow: it would filter {automatic} h instead of {basic} h.",
        "Modo automático en sombra: filtraría {automatic} h en vez de {basic} h.",
    ),
    ("explain_summary", "{summary}.", "{summary}."),
    (
        "explain_reason_automatic",
        "Automatic hours with the water at {temperature} °C.",
        "Horas automáticas con el agua a {temperature} °C.",
    ),
    ("explain_reason_manual", "Hours forced by hand.", "Horas forzadas a mano."),
    ("filtration_mode_automatic", "Automatic", "Automático"),
    ("filtration_mode_automatic_shadow", "Automatic (shadow)", "Automático en sombra"),
    ("filtration_mode_basic", "Basic (T/2)", "Básico (T/2)"),
    ("filtration_mode_manual", "Manual", "Manual"),
    (
        "manual_over_title",
        "PoolWise: forced hours over",
        "PoolWise: fin de las horas forzadas",
    ),
    (
        "manual_over",
        "The {hours} h a day forced by hand have ended: the filtration is back in the {mode} mode.",
        "Las {hours} h al día forzadas a mano han terminado: el filtrado vuelve al modo {mode}.",
    ),
    ("summary", "{hours} h: {reasons}", "{hours} h: {reasons}"),
    ("summary_join", "{first} and {last}", "{first} y {last}"),
    ("summary_water", "water at {temperature} °C", "agua a {temperature} °C"),
    ("summary_uv", "UV {value}", "UV {value}"),
    ("summary_irradiation", "{value} kWh/m² of sun", "{value} kWh/m² de sol"),
    ("summary_air", "{value} °C max", "{value} °C de máxima"),
    ("summary_quality_orp_low", "ORP low", "ORP bajo"),
    ("summary_quality_orp_falling", "ORP falling", "ORP bajando"),
    ("summary_quality_ph_out_of_range", "pH out of range", "pH fuera de rango"),
    ("summary_quality_bathers", "bathers", "bañistas"),
    ("summary_quality_rain", "recent rain", "lluvia reciente"),
    (
        "summary_quality_cyanuric_acid_high",
        "high cyanuric acid",
        "cianúrico alto",
    ),
    ("summary_quality_stable", "water stable for days", "agua estable desde hace días"),
    ("summary_chemistry", "a correction under way", "una corrección en marcha"),
    ("summary_limit_minimum", "the minimum hours", "las horas mínimas"),
    ("summary_limit_maximum", "the maximum hours", "las horas máximas"),
    ("summary_limit_turnover", "one full turnover", "una renovación completa"),
    ("summary_limit_winter", "the winter hours", "las horas de invierno"),
    ("summary_manual", "{hours} h forced by hand", "{hours} h forzadas a mano"),
    (
        "summary_manual_until",
        "{hours} h forced by hand until {date}",
        "{hours} h forzadas a mano hasta el {date}",
    ),
    ("summary_rule", "{hours} h: {reason}", "{hours} h: {reason}"),
    (
        "summary_reason_temperature",
        "water at {temperature} °C",
        "agua a {temperature} °C",
    ),
    (
        "summary_reason_winter",
        "winter hours, water at {temperature} °C",
        "horas de invierno, agua a {temperature} °C",
    ),
    (
        "summary_reason_minimum",
        "minimum hours, water at {temperature} °C",
        "horas mínimas, agua a {temperature} °C",
    ),
    (
        "summary_reason_maximum",
        "maximum hours, water at {temperature} °C",
        "horas máximas, agua a {temperature} °C",
    ),
    (
        "summary_reason_fallback",
        "no recent water temperature",
        "sin temperatura del agua reciente",
    ),
    ("summary_reason_away", "house not occupied", "casa no habitada"),
    (
        "summary_reason_smart",
        "learned model, water at {temperature} °C",
        "modelo aprendido, agua a {temperature} °C",
    ),
    (
        "summary_reason_chemistry",
        "the chemistry needs flow",
        "la química pide circulación",
    ),
    ("summary_reason_turnover", "one full turnover", "una renovación completa"),
    ("summary_reason_rain", "more after the heavy rain", "más por la lluvia fuerte"),
)
_TEXTS_0_8_2: tuple[tuple[str, str, str], ...] = (
    (
        "byhand_why_no_pump",
        "PoolWise has no {product} pump to dose with",
        "PoolWise no tiene peristáltica de {product} con la que dosificar",
    ),
    (
        "byhand_why_out_of_service",
        "the {product} pump is out of service",
        "la peristáltica de {product} está fuera de servicio",
    ),
    (
        "byhand_why_management_off",
        "the automatic management is off",
        "la gestión automática está apagada",
    ),
    (
        "byhand_why_off",
        "the {product} is not dosed automatically (mode off)",
        "el {product} no se dosifica en automático (modo apagado)",
    ),
    (
        "byhand_why_shadow",
        "the {product} is in shadow mode, so PoolWise does not dose it",
        "el {product} está en modo sombra y PoolWise no lo dosifica",
    ),
    (
        "byhand_why_blocked",
        "the {product} pump is blocked",
        "la peristáltica de {product} está bloqueada",
    ),
    (
        "byhand_why_unconfirmed",
        "the scale did not confirm the last {product} dose",
        "la báscula no confirmó la última dosis de {product}",
    ),
    (
        "byhand_why_bottle",
        "the {product} bottle is empty",
        "la garrafa de {product} está vacía",
    ),
    (
        "byhand_why_daily_limit",
        "the {product} PoolWise may dose today is already used up",
        "ya se ha gastado el {product} que PoolWise puede dosificar hoy",
    ),
    ("byhand_source_reference", "from the test kit", "del kit de análisis"),
    ("byhand_source_probe", "from the chlorine probe", "de la sonda de cloro"),
    (
        "byhand_source_orp_learned",
        "estimated from the ORP and the pH with the curve learned for this pool",
        "estimado por el ORP y el pH con la curva aprendida de esta piscina",
    ),
    (
        "byhand_source_orp_default",
        "estimated from the ORP and the pH with a cautious default table; a test "
        "kit gives the real figure",
        "estimado por el ORP y el pH con una tabla por defecto conservadora; un "
        "kit de análisis da el valor real",
    ),
    (
        "byhand_source_orp_very_low",
        "taken as none, the ORP is very low",
        "se supone que no hay, el ORP es muy bajo",
    ),
    (
        "byhand_headline",
        "Add {amount} {unit} of {product} ({strength} %) by hand: {why}.",
        "Añade {amount} {unit} de {product} ({strength} %) a mano: {why}.",
    ),
    (
        "byhand_basis",
        "Free chlorine about {current} ppm ({source}); the target is {target} "
        "ppm: {rise} ppm more, {grams} g of available chlorine in {volume} m³.",
        "Cloro libre en unos {current} ppm ({source}); el objetivo son {target} "
        "ppm: {rise} ppm más, {grams} g de cloro activo en {volume} m³.",
    ),
    (
        "byhand_ph_acid",
        "First lower the pH ({ph}, {source}): add {amount} {unit} of acid by hand, "
        "half now and the rest after measuring again ({why}). With a high pH "
        "the chlorine does little and the ORP reads low.",
        "Primero baja el pH ({ph}, {source}): añade {amount} {unit} de ácido a mano, "
        "la mitad ahora y el resto tras volver a medir ({why}). Con el pH alto "
        "el cloro rinde poco y el ORP sale bajo.",
    ),
    (
        "byhand_acid_only",
        "Lower the pH by hand ({ph}, {source}): add {amount} {unit} of acid, half now "
        "and the rest after measuring again: {why}.",
        "Baja el pH a mano ({ph}, {source}): añade {amount} {unit} de ácido, la "
        "mitad ahora y el resto tras volver a medir: {why}.",
    ),
    (
        "byhand_ph_wait",
        "The pH is high ({ph}) and PoolWise is lowering it. With a high pH the "
        "chlorine does little and the ORP reads low, so part of the low ORP is "
        "the pH.",
        "El pH está alto ({ph}) y PoolWise lo está bajando. Con el pH alto el "
        "cloro rinde poco y el ORP sale bajo, así que parte del ORP bajo es "
        "por el pH.",
    ),
    (
        "byhand_step_chlorine",
        "Add {amount} {unit} of {product}.",
        "Añade {amount} {unit} de {product}.",
    ),
    (
        "byhand_step_chlorine_after_acid",
        "At least 30 minutes later, and at another point of the pool, add the "
        "chlorine: {amount} {unit} of {product}.",
        "Al menos 30 minutos después, y por otro punto de la piscina, añade el "
        "cloro: {amount} {unit} de {product}.",
    ),
    (
        "byhand_alt_granular",
        "Instead of the liquid chlorine: {grams} g of {product} granules, "
        "dissolved in a bucket of water first.",
        "En lugar del cloro líquido: {grams} g de {product} granulado, disuelto "
        "antes en un cubo de agua.",
    ),
    (
        "byhand_alt_tablets",
        "Afterwards, to keep it up: {count} {product} tablets in the floater.",
        "Después, como mantenimiento: {count} pastillas de {product} en el flotador.",
    ),
    (
        "byhand_alt_tablets_one",
        "Afterwards, to keep it up: one {product} tablet in the floater.",
        "Después, como mantenimiento: una pastilla de {product} en el flotador.",
    ),
    (
        "byhand_no_stabilised",
        "No stabilised granules or tablets (trichlor, dichlor): the cyanuric "
        "acid is about {cya} ppm, over the limit of {limit}.",
        "Sin granulado ni pastillas estabilizados (tricloro, dicloro): el ácido "
        "cianúrico está en unos {cya} ppm, por encima del límite de {limit}.",
    ),
    (
        "byhand_how",
        "With the pump running, spread it around the edge of the pool or pour "
        "it in front of the returns.",
        "Con la bomba en marcha, repártelo por el perímetro o échalo frente a "
        "las impulsiones.",
    ),
    (
        "byhand_apart",
        "Never mix chlorine and acid: leave at least 30 minutes between them "
        "and add them at different points.",
        "No mezcles nunca cloro y ácido: sepáralos al menos 30 minutos y "
        "échalos por puntos distintos.",
    ),
    (
        "byhand_swim",
        "Nobody in the water until Safe to swim says so.",
        "Sin bañistas hasta que lo diga «Apta para el baño».",
    ),
    (
        "byhand_log",
        "Log what you added with the action poolwise.log_manual_dose: this "
        "notice closes then, or when the reading is back in its range.",
        "Anota lo añadido con la acción poolwise.log_manual_dose: el aviso se "
        "cierra entonces, o cuando la lectura vuelva a su rango.",
    ),
    (
        "manual_chlorine_title",
        "PoolWise: add chlorine by hand",
        "PoolWise: añade cloro a mano",
    ),
    (
        "manual_acid_title",
        "PoolWise: lower the pH by hand",
        "PoolWise: baja el pH a mano",
    ),
    (
        "manual_reminder_title",
        "PoolWise: still waiting for the product by hand",
        "PoolWise: sigue pendiente el producto a mano",
    ),
)
_TEXTS_0_8_4: tuple[tuple[str, str, str], ...] = (
    (
        "confidence_low",
        "The {probe} probe failed these checks: {reasons}. No dose of {product} "
        "is worked out from its readings, neither by PoolWise nor as a "
        "suggestion, until it is calibrated, checked or replaced. Measure with "
        "the test kit and log it with poolwise.log_water_test.",
        "La sonda de {probe} ha fallado estas pruebas: {reasons}. No se calcula "
        "ninguna dosis de {product} con sus lecturas, ni automática ni "
        "sugerida, hasta que se calibre, se verifique o se cambie. Mide con el "
        "kit y anótalo con poolwise.log_water_test.",
    ),
    (
        "byhand_probe_decalibrated",
        "the {probe} probe is decalibrated",
        "la sonda de {probe} está descalibrada",
    ),
    (
        "byhand_probe_low_confidence",
        "the {probe} probe is not trusted",
        "la sonda de {probe} no es fiable",
    ),
    (
        "byhand_probe_calibration_overdue",
        "the calibration of the {probe} probe is overdue",
        "la sonda de {probe} tiene la recalibración vencida",
    ),
    (
        "byhand_measure_ph",
        "Measure the pH with the test kit and log it with "
        "poolwise.log_water_test: {why}, so no acid dose is worked out from it.",
        "Mide el pH con el kit y anótalo con poolwise.log_water_test: {why}, así "
        "que no se calcula ninguna dosis de ácido con ella.",
    ),
    (
        "byhand_measure_orp",
        "Measure the free chlorine with the test kit and log it with "
        "poolwise.log_water_test: {why}, so no chlorine dose is worked out "
        "from it.",
        "Mide el cloro libre con el kit y anótalo con poolwise.log_water_test: "
        "{why}, así que no se calcula ninguna dosis de cloro con ella.",
    ),
    (
        "byhand_recalibrate",
        "Recalibrate the {probe} probe (or check it in a standard solution) and "
        "log it with poolwise.log_calibration.",
        "Recalibra la sonda de {probe} (o verifícala en una solución patrón) y "
        "anótalo con poolwise.log_calibration.",
    ),
    (
        "calibration_overdue",
        "The calibration of the {probe} probe is {days} days overdue. No dose "
        "is worked out from its readings until it is calibrated: measure with "
        "the test kit meanwhile and log it with poolwise.log_water_test.",
        "La calibración de la sonda de {probe} lleva {days} días de retraso. No "
        "se calcula ninguna dosis con sus lecturas hasta que se calibre: mide "
        "mientras tanto con el kit y anótalo con poolwise.log_water_test.",
    ),
    (
        "manual_withdrawn_title",
        "PoolWise: do not add what was suggested",
        "PoolWise: no añadas lo que se sugirió",
    ),
    (
        "manual_withdrawn",
        "The amount suggested before was worked out from the {probe} probe, "
        "which is no longer trusted. Do not add it: measure with the test kit "
        "first.",
        "La cantidad sugerida antes se calculó con la sonda de {probe}, que ya "
        "no es fiable. No la añadas: mide antes con el kit.",
    ),
)
_TEXTS_0_8_5: tuple[tuple[str, str, str], ...] = (
    ("probe_test_wear", "wear", "desgaste"),
    (
        "chem_awaiting_check",
        "{probe} at {value}: the correction is large, so {product} waits for a "
        "check of the probe (see the tasks).",
        "{probe} en {value}: la corrección es grande, así que el {product} espera "
        "a una comprobación de la sonda (mira las tareas).",
    ),
    (
        "byhand_probe_validating",
        "the {probe} probe is new and not yet validated",
        "la sonda de {probe} es nueva y aún no está validada",
    ),
    (
        "byhand_probe_calibrating",
        "the {probe} probe is being calibrated",
        "la sonda de {probe} se está calibrando",
    ),
    ("health_good", "good", "buena"),
    ("health_fair", "fair", "regular"),
    ("health_worn", "worn", "gastada"),
    ("health_unknown", "not known", "sin datos"),
    ("check_result_ok", "it agrees", "cuadra"),
    ("check_result_warn", "it is near the limit", "está cerca del límite"),
    ("check_result_fail", "it is off: calibrate it", "está desviada: calíbrala"),
    ("check_result_unknown", "not known", "sin datos"),
    (
        "probe_validated_title",
        "PoolWise: new probe validated",
        "PoolWise: sonda nueva validada",
    ),
    (
        "probe_validated",
        "The new {probe} probe agreed with the references: PoolWise trusts it "
        "and doses from it again in the mode it had.",
        "La sonda nueva de {probe} ha cuadrado con las referencias: PoolWise se "
        "fía de ella y vuelve a dosificar con ella en el modo que tenía.",
    ),
    (
        "probe_validation_failed_title",
        "PoolWise: the new probe does not agree",
        "PoolWise: la sonda nueva no cuadra",
    ),
    (
        "probe_validation_failed",
        "The new {probe} probe is {deviation} off the reference. Nothing is "
        "dosed from it yet: calibrate it again and check it once more.",
        "La sonda nueva de {probe} está desviada {deviation} de la referencia. "
        "Todavía no se dosifica con ella: vuelve a calibrarla y compruébala otra "
        "vez.",
    ),
    (
        "calibration_done_title",
        "PoolWise: probe calibrated",
        "PoolWise: sonda calibrada",
    ),
    (
        "calibration_done",
        "The {probe} probe is calibrated. Health: {health} (offset {offset}, "
        "slope {slope} %, settles in {response} s). Put it back in its place and "
        "open the valves.",
        "La sonda de {probe} está calibrada. Salud: {health} (desvío {offset}, "
        "pendiente {slope} %, se estabiliza en {response} s). Vuelve a ponerla en "
        "su sitio y abre las válvulas.",
    ),
    (
        "calibration_done_worn_title",
        "PoolWise: probe calibrated, but worn",
        "PoolWise: sonda calibrada, pero gastada",
    ),
    (
        "calibration_done_worn",
        "The {probe} probe is calibrated, but it is worn (offset {offset}, slope "
        "{slope} %, settles in {response} s): plan to replace it. Meanwhile it is "
        "trusted less and calibrated more often.",
        "La sonda de {probe} está calibrada, pero está gastada (desvío {offset}, "
        "pendiente {slope} %, se estabiliza en {response} s): prevé cambiarla. "
        "Mientras tanto se confía menos en ella y se calibra más a menudo.",
    ),
    ("check_done_title", "PoolWise: probe checked", "PoolWise: sonda comprobada"),
    (
        "check_done",
        "The {probe} probe reads {deviation} off the standard: {result}. Put it "
        "back in its place and open the valves.",
        "La sonda de {probe} lee {deviation} de diferencia con el patrón: "
        "{result}. Vuelve a ponerla en su sitio y abre las válvulas.",
    ),
    (
        "calibration_slow_title",
        "PoolWise: the probe is slow",
        "PoolWise: la sonda es lenta",
    ),
    (
        "calibration_slow",
        "The reading in {solution} does not settle. Go on with the last reading "
        "(the probe is slow, which is noted) or cancel the calibration.",
        "La lectura en {solution} no se estabiliza. Sigue con la última lectura "
        "(la sonda es lenta, y queda anotado) o cancela la calibración.",
    ),
    (
        "calibration_no_button_notice_title",
        "PoolWise: calibration stopped",
        "PoolWise: calibración detenida",
    ),
    (
        "calibration_no_button_notice",
        "The calibration of the {probe} probe stopped: there is no calibration "
        "button of the controller for that solution.",
        "La calibración de la sonda de {probe} se ha detenido: no hay botón de "
        "calibración del controlador para esa solución.",
    ),
    (
        "calibration_press_failed_notice_title",
        "PoolWise: calibration stopped",
        "PoolWise: calibración detenida",
    ),
    (
        "calibration_press_failed_notice",
        "The calibration of the {probe} probe stopped: the calibration button "
        "of the controller did not answer. Nothing was kept.",
        "La calibración de la sonda de {probe} se ha detenido: el botón de "
        "calibración del controlador no respondió. No se ha guardado nada.",
    ),
    (
        "calibration_step_prepare",
        "Stop the pump and close the valves, take the {probe} probe out, rinse "
        "it with distilled water, dry it with a paper towel and put it in "
        "{solution}. Then press Next step.",
        "Para la bomba y cierra las válvulas, saca la sonda de {probe}, aclárala "
        "con agua destilada, sécala con papel y métela en {solution}. Después "
        "pulsa Siguiente paso.",
    ),
    (
        "calibration_step_settling",
        "Leave the probe still in {solution}: waiting for a stable reading.",
        "Deja la sonda quieta en {solution}: esperando una lectura estable.",
    ),
    (
        "calibration_step_slow",
        "The reading in {solution} does not settle. Next step goes on with the "
        "last reading; cancel stops the calibration.",
        "La lectura en {solution} no se estabiliza. Siguiente paso sigue con la "
        "última lectura; cancelar detiene la calibración.",
    ),
    (
        "calibration_step_rinse",
        "Rinse the {probe} probe with distilled water, dry it and put it in "
        "{solution}. Then press Next step.",
        "Aclara la sonda de {probe} con agua destilada, sécala y métela en "
        "{solution}. Después pulsa Siguiente paso.",
    ),
    (
        "calibration_step_done",
        "Done. Put the {probe} probe back in its place and open the valves.",
        "Terminado. Vuelve a poner la sonda de {probe} en su sitio y abre las "
        "válvulas.",
    ),
    (
        "calibration_step_cancelled",
        "Cancelled. Put the {probe} probe back in its place and open the valves.",
        "Cancelado. Vuelve a poner la sonda de {probe} en su sitio y abre las "
        "válvulas.",
    ),
    (
        "calibration_step_failed",
        "The calibration of the {probe} probe stopped. Put it back in its place "
        "and open the valves.",
        "La calibración de la sonda de {probe} se ha detenido. Vuelve a ponerla en "
        "su sitio y abre las válvulas.",
    ),
    ("increaser_sodium_carbonate", "sodium carbonate", "carbonato sódico"),
    (
        "increaser_sodium_sesquicarbonate",
        "sodium sesquicarbonate",
        "sesquicarbonato sódico",
    ),
    ("increaser_sodium_bicarbonate", "sodium bicarbonate", "bicarbonato sódico"),
    (
        "suggest_ph_up",
        "Low pH: {ph} ({source}). Add {amount} of {product}.",
        "pH bajo: {ph} ({source}). Añade {amount} de {product}.",
    ),
    (
        "ph_up_step_dissolve",
        "Dissolve the {grams} g in a bucket of pool water.",
        "Disuelve los {grams} g en un cubo con agua de la piscina.",
    ),
    (
        "ph_up_step_pour",
        "With the pump running, pour it slowly in front of the return jets.",
        "Con la bomba en marcha, viértelo despacio delante de las boquillas de "
        "impulsión.",
    ),
    (
        "ph_up_step_measure",
        "Log it with poolwise.log_manual_dose and measure the pH again after a "
        "few hours of filtration.",
        "Anótalo con poolwise.log_manual_dose y vuelve a medir el pH tras unas "
        "horas de filtrado.",
    ),
    (
        "suggest_remove_tablet",
        "Take one trichlor tablet out of the floater: they lower the pH.",
        "Retira una pastilla de tricloro del flotador: bajan el pH.",
    ),
    ("task_title", "PoolWise: a task for you", "PoolWise: una tarea para ti"),
    ("task_reminder_title", "PoolWise: task still open", "PoolWise: tarea pendiente"),
    ("task_add_acid", "Add {amount} {unit} of acid", "Añade {amount} {unit} de ácido"),
    (
        "task_raise_ph",
        "Raise the pH: {amount} of increaser",
        "Sube el pH: {amount} de incrementador",
    ),
    (
        "task_remove_tablet",
        "Take a tablet out of the floater",
        "Retira una pastilla del flotador",
    ),
    (
        "task_calibrate_new",
        "Calibrate the new {probe} probe",
        "Calibra la sonda nueva de {probe}",
    ),
    ("task_calibrate", "Calibrate the {probe} probe", "Calibra la sonda de {probe}"),
    (
        "task_calibrate_how_ph",
        "Press Calibrate probe on the {probe} probe: the assistant tells you "
        "each step (pH 7, then pH 4) and does the rest.",
        "Pulsa Calibrar sonda en la sonda de {probe}: el asistente te dice cada "
        "paso (pH 7 y luego pH 4) y hace el resto.",
    ),
    (
        "task_calibrate_how_orp",
        "Press Calibrate probe on the {probe} probe: the assistant tells you "
        "each step (ORP calibration solution) and does the rest.",
        "Pulsa Calibrar sonda en la sonda de {probe}: el asistente te dice cada "
        "paso (solución de calibración de ORP) y hace el resto.",
    ),
    ("task_replace_probe", "Replace the {probe} probe", "Cambia la sonda de {probe}"),
    (
        "task_replace_why_worn",
        "Its last calibration showed it worn (slow or with little slope). When "
        "the new one is in, press New probe.",
        "Su última calibración la mostró gastada (lenta o con poca pendiente). "
        "Cuando pongas la nueva, pulsa Sonda nueva.",
    ),
    (
        "task_replace_why_age",
        "It has reached the end of its usual life. When the new one is in, "
        "press New probe.",
        "Ha llegado al final de su vida habitual. Cuando pongas la nueva, pulsa "
        "Sonda nueva.",
    ),
    (
        "task_check_standard",
        "Check the {probe} probe in pH 7",
        "Comprueba la sonda de {probe} en pH 7",
    ),
    (
        "task_check_standard_how",
        "Press Check in pH 7: the assistant tells you what to do (2 minutes in "
        "the pH 7 solution). Measuring the pH with the kit also counts.",
        "Pulsa Comprobar en pH 7: el asistente te dice qué hacer (2 minutos en "
        "la solución de pH 7). Medir el pH con el kit también vale.",
    ),
    ("task_measure_kit", "Measure the water with the kit", "Mide el agua con el kit"),
    (
        "task_measure_kit_how",
        "Measure the free chlorine and the pH with the kit, with the pump "
        "running. Then take a photo of the kit with Analyse kit photo on the "
        "PoolWise card and log what it reads, or log the values yourself with "
        "poolwise.log_water_test.",
        "Mide el cloro libre y el pH con el kit, con la bomba en marcha. "
        "Después haz una foto del kit con Analizar foto del kit en la tarjeta "
        "de PoolWise y anota lo que lea, o anota tú los valores con "
        "poolwise.log_water_test.",
    ),
    (
        "check_why_validation",
        "The {probe} probe is new: it is trusted once it agrees with a reference.",
        "La sonda de {probe} es nueva: se confía en ella cuando cuadre con una "
        "referencia.",
    ),
    (
        "check_why_calibrated",
        "The {probe} probe was just calibrated: a check confirms it.",
        "La sonda de {probe} se acaba de calibrar: una comprobación lo confirma.",
    ),
    (
        "check_why_anomaly",
        "Something about the {probe} probe does not add up (a dose with no "
        "effect, a drift that cannot be, a flat or noisy reading).",
        "Algo no cuadra en la sonda de {probe} (una dosis sin efecto, una deriva "
        "imposible, una lectura plana o con ruido).",
    ),
    (
        "check_why_big_correction",
        "The {probe} probe asks for a large correction and nothing has "
        "confirmed its reading in the last 24 hours: it is checked first, "
        "and no amount is given until then.",
        "La sonda de {probe} pide una corrección grande y nada ha confirmado su "
        "lectura en las últimas 24 horas: primero se comprueba, y hasta "
        "entonces no se da ninguna cantidad.",
    ),
    (
        "check_why_interval",
        "The {probe} probe has gone long without a check.",
        "La sonda de {probe} lleva mucho tiempo sin comprobarse.",
    ),
    (
        "check_why_unreliable",
        "The {probe} probe is not trusted and no recent reading stands in for it.",
        "La sonda de {probe} no es fiable y no hay una lectura reciente que la "
        "sustituya.",
    ),
    ("task_clean_filter", "Clean the filter", "Limpia el filtro"),
    (
        "task_clean_filter_how",
        "Clean the basket of the pump and press Filter cleaned; if your filter "
        "has a multiport valve, Start a guided backwash walks you through it "
        "and logs it.",
        "Limpia el cestillo de la bomba y pulsa Filtro limpiado; si tu filtro "
        "tiene válvula selectora, Iniciar un lavado guiado te lleva paso a paso "
        "y lo deja registrado.",
    ),
    (
        "task_new_bottle",
        "Change the {product} bottle",
        "Cambia la garrafa de {product}",
    ),
    (
        "task_new_bottle_how",
        "Fit a full bottle of {product} and press New bottle.",
        "Pon una garrafa llena de {product} y pulsa Garrafa nueva.",
    ),
    (
        "task_check_pump",
        "Check the {product} pump",
        "Revisa la peristáltica de {product}",
    ),
    (
        "task_check_pump_how",
        "Its doses did not reach the water: look for air in the tubes, a worn "
        "tube or an empty bottle, prime it and press Resume.",
        "Sus dosis no han llegado al agua: busca aire en los tubos, un tubo "
        "gastado o la garrafa vacía, cébala y pulsa Reanudar.",
    ),
    (
        "event_calibration",
        "Calibrate the {probe} probe",
        "Calibrar la sonda de {probe}",
    ),
    ("event_calibration_why", "Interval: {reason}.", "Intervalo: {reason}."),
    ("interval_type", "usual for the type", "habitual del tipo"),
    ("interval_drift", "shortened, the probe drifts", "acortado, la sonda deriva"),
    (
        "interval_stable",
        "lengthened, the probe stays put",
        "alargado, la sonda se mantiene",
    ),
    (
        "interval_health",
        "shortened, the probe is worn or fair",
        "acortado, la sonda está gastada o regular",
    ),
    (
        "event_life_end",
        "End of life of the {probe} probe",
        "Fin de vida de la sonda de {probe}",
    ),
    (
        "event_life_end_why",
        "The usual life of the {probe} probe ends: have a new one ready.",
        "Termina la vida habitual de la sonda de {probe}: ten una nueva a mano.",
    ),
    ("event_check", "Check the {probe} probe", "Comprobar la sonda de {probe}"),
    (
        "event_check_why",
        "Routine check against a reference; PoolWise reminds you if it is still needed.",
        "Comprobación rutinaria con una referencia; PoolWise te avisa si sigue haciendo falta.",
    ),
    (
        "event_validation",
        "Validation of the new {probe} probe",
        "Validación de la sonda nueva de {probe}",
    ),
    (
        "event_validation_why",
        "The new {probe} probe is checked against a reference before it doses by itself.",
        "La sonda nueva de {probe} se comprueba con una referencia antes de dosificar sola.",
    ),
    ("event_filter", "Clean the filter", "Limpiar el filtro"),
    (
        "event_filter_why",
        "From the hours the filter has run and the hours planned a day.",
        "Según las horas que lleva el filtro y las horas previstas al día.",
    ),
    (
        "event_bottle",
        "The {product} bottle runs out",
        "Se acaba la garrafa de {product}",
    ),
    (
        "event_bottle_why",
        "From what is left and the usual consumption.",
        "Según lo que queda y el consumo habitual.",
    ),
    ("event_tablets", "The tablets run out", "Se acaban las pastillas"),
    (
        "event_tablets_why",
        "The tablets in the floater are gone by then.",
        "Para entonces se habrán gastado las pastillas del flotador.",
    ),
)
_TEXTS_0_8_7: tuple[tuple[str, str, str], ...] = (
    (
        "task_ph_watch",
        "The pH has gone up {rise} since the mud rain: Saharan dust raises the pH and the alkalinity.",
        "El pH ha subido {rise} desde la lluvia de barro: el polvo sahariano sube el pH y la alcalinidad.",
    ),
    ("summary_reason_weather", "weather episode", "episodio meteorológico"),
    ("episode_heavy_rain", "heavy rain", "lluvia fuerte"),
    ("episode_storm", "thunderstorm", "tormenta"),
    ("episode_mud_rain", "mud rain", "lluvia de barro"),
    ("episode_wind", "strong wind", "viento fuerte"),
    ("episode_heat", "heat", "calor"),
    ("episode_frost", "frost", "helada"),
    ("when_now", "now", "ahora"),
    ("when_today", "today", "hoy"),
    ("when_tomorrow", "tomorrow", "mañana"),
    ("when_days", "in {days} days", "dentro de {days} días"),
    ("figure_mm_day", "{value} mm in the day", "{value} mm en el día"),
    ("figure_mm_hour", "up to {value} mm/h", "hasta {value} mm/h"),
    ("figure_dust", "dust at {value} µg/m³", "polvo a {value} µg/m³"),
    ("figure_gust", "gusts of {value} km/h", "rachas de {value} km/h"),
    ("figure_temperature", "up to {value} °C", "hasta {value} °C"),
    ("figure_temperature_min", "down to {value} °C", "mínima de {value} °C"),
    ("figure_uv", "UV index {value}", "índice UV {value}"),
    ("figure_probability", "{value} % likely", "probabilidad del {value} %"),
    ("figure_alert_1", "yellow warning", "aviso amarillo"),
    ("figure_alert_2", "orange warning", "aviso naranja"),
    ("figure_alert_3", "red warning", "aviso rojo"),
    ("episode_reason", "{episode} {when}: {figures}", "{episode} {when}: {figures}"),
    ("episode_reason_plain", "{episode} {when}", "{episode} {when}"),
    (
        "episode_after",
        "The pool is recovering from the {episode}",
        "La piscina se recupera tras el episodio de {episode}",
    ),
    ("episode_title", "PoolWise: {episode} {when}", "PoolWise: {episode} {when}"),
    (
        "plan_chlorine_up",
        "The chlorine is taken towards the top of its range beforehand.",
        "El cloro se lleva antes hacia la parte alta de su rango.",
    ),
    (
        "plan_hours_ahead",
        "About {hours} h more of filtration, brought forward.",
        "Unas {hours} h más de filtración, adelantadas.",
    ),
    (
        "plan_no_dosing_rain",
        "Nothing is dosed while it rains: the readings then are passing ones.",
        "No se dosifica mientras llueve: las lecturas de ese rato son transitorias.",
    ),
    (
        "plan_hours_after",
        "About {hours} h more of filtration afterwards.",
        "Unas {hours} h más de filtración después.",
    ),
    (
        "plan_mud_vacuum",
        "Afterwards the floor will need the vacuum: the cleaning mode guides you.",
        "Después habrá que pasar el limpiafondos: el modo limpieza te guía.",
    ),
    (
        "plan_mud_ph",
        "Saharan dust raises pH and alkalinity: for three days a rise of the pH asks for a check with the kit.",
        "El polvo sahariano sube el pH y la alcalinidad: durante tres días, una subida del pH pide una comprobación con el kit.",
    ),
    (
        "plan_storm_stop",
        "The pump and the dosing stop while the storm is overhead, and resume after it.",
        "La bomba y la dosificación se paran mientras la tormenta está encima, y se reanudan después.",
    ),
    (
        "plan_frost",
        "Frost protection is armed from the forecast.",
        "La protección antiheladas se activa ya con la previsión.",
    ),
    (
        "plan_reading_after",
        "pH and chlorine are reviewed once the water has mixed.",
        "El pH y el cloro se revisan cuando el agua se ha mezclado.",
    ),
    (
        "plan_adjusted",
        "Plan adjusted: {episode} {when}",
        "Plan ajustado: {episode} {when}",
    ),
    (
        "plan_adjusted_after",
        "Plan adjusted: recovering from the {episode}",
        "Plan ajustado: recuperación tras el episodio de {episode}",
    ),
    (
        "explain_storm_stop",
        "The pump and the dosing are stopped while the thunderstorm lasts.",
        "La bomba y la dosificación están paradas mientras dure la tormenta.",
    ),
    (
        "explain_rain_pause",
        "Nothing is dosed while it rains: the readings are passing ones.",
        "No se dosifica mientras llueve: las lecturas son transitorias.",
    ),
    (
        "explain_cleaning",
        "Cleaning mode: nothing is dosed and the pump follows the steps of the cleaning.",
        "Modo limpieza: no se dosifica y la bomba sigue los pasos de la limpieza.",
    ),
    (
        "explain_reason_weather",
        "More hours today because of the weather.",
        "Más horas hoy por la meteorología.",
    ),
    (
        "storm_stop_title",
        "PoolWise: stopped for the thunderstorm",
        "PoolWise: parada por tormenta",
    ),
    (
        "storm_stop",
        "There is a thunderstorm: the pump and the dosing are stopped until it passes.",
        "Hay tormenta: la bomba y la dosificación quedan paradas hasta que pase.",
    ),
    (
        "storm_over_title",
        "PoolWise: the thunderstorm is over",
        "PoolWise: la tormenta ha pasado",
    ),
    (
        "storm_over",
        "The thunderstorm is over: the pump and the dosing are back to their plan.",
        "La tormenta ha pasado: la bomba y la dosificación vuelven a su plan.",
    ),
    ("risk_none", "no risk", "sin riesgo"),
    ("risk_low", "low risk", "riesgo bajo"),
    ("risk_medium", "medium risk", "riesgo medio"),
    ("risk_high", "high risk", "riesgo alto"),
    ("event_episode", "{episode} ({level})", "{episode} ({level})"),
    (
        "task_prepare_filter",
        "Clean the filter: {episode} is coming",
        "Limpia el filtro: se espera {episode}",
    ),
    (
        "task_prepare_filter_how",
        "The filter is close to needing a clean and it will have a lot to hold. Clean the pump basket and backwash it (Start a guided backwash walks you through it) before it arrives.",
        "El filtro está cerca de necesitar limpieza y va a tener mucho que retener. Limpia el cestillo de la bomba y haz un lavado (Iniciar un lavado guiado te lleva paso a paso) antes de que llegue.",
    ),
    (
        "task_cover_pool",
        "Cover the pool: {episode} is coming",
        "Cubre la piscina: se espera {episode}",
    ),
    (
        "task_cover_pool_how",
        "Put the cover on before it starts and take it off when it is over.",
        "Pon la cubierta antes de que empiece y quítala cuando haya pasado.",
    ),
    (
        "task_empty_baskets",
        "Empty the skimmer baskets",
        "Vacía los cestos de los skimmers",
    ),
    ("task_after_episode", "There has been {episode}.", "Ha habido {episode}."),
    (
        "task_empty_baskets_how",
        "Empty the skimmer baskets and the pump basket, then mark this as done.",
        "Vacía los cestos de los skimmers y el cestillo de la bomba, y márcalo como hecho.",
    ),
    (
        "task_empty_baskets_power",
        "The pump is drawing less power than usual, as when something blocks the water.",
        "La bomba consume menos de lo normal, como cuando algo frena el agua.",
    ),
    ("task_confirm_mud", "Did it rain mud?", "¿Ha llovido barro?"),
    (
        "task_confirm_mud_how",
        "Mud rain was forecast but no rain was measured. Mark it as done if the pool got dirty; dismiss it if it did not.",
        "Se esperaba lluvia de barro pero no se ha medido lluvia. Márcalo como hecho si la piscina se ha ensuciado; descártalo si no.",
    ),
    (
        "task_episode_check",
        "Check the water with the kit",
        "Comprueba el agua con el kit",
    ),
    (
        "task_episode_check_heavy_rain",
        "A lot of rain dilutes the chlorine and moves the pH.",
        "Tanta lluvia diluye el cloro y mueve el pH.",
    ),
    (
        "task_episode_check_mud_rain",
        "Saharan dust raises the pH and the alkalinity.",
        "El polvo sahariano sube el pH y la alcalinidad.",
    ),
    (
        "task_episode_check_how",
        "Measure pH, chlorine and alkalinity and write them down with Record a water test.",
        "Mide pH, cloro y alcalinidad y anótalos con Registrar un análisis del agua.",
    ),
    ("task_vacuum", "Vacuum the pool", "Pasa el limpiafondos"),
    (
        "task_vacuum_why_mud_rain",
        "The mud rain left dirt on the floor.",
        "La lluvia de barro ha dejado suciedad en el fondo.",
    ),
    ("task_vacuum_why_request", "You asked to be reminded.", "Lo pediste."),
    (
        "task_vacuum_how",
        "Start the cleaning mode: it guides you through the valves and keeps the pump running with no dosing. It is asked again the next day until you say the floor is clean.",
        "Inicia el modo limpieza: te guía con las válvulas y mantiene la bomba en marcha sin dosificar. Se vuelve a pedir al día siguiente hasta que digas que el fondo está limpio.",
    ),
    ("task_backwash", "Backwash the filter", "Haz un lavado del filtro"),
    (
        "task_backwash_how",
        "The pump power dropped while vacuuming, as with a dirty filter. Start a guided backwash: the pump is stopped before every move of the multiport valve.",
        "La potencia de la bomba ha caído al pasar el limpiafondos, como con el filtro sucio. Inicia un lavado guiado: la bomba se para antes de cada cambio de la válvula selectora.",
    ),
    (
        "chem_rain_pause",
        "{probe} at {value}: no {product} while it rains, the reading is a passing one.",
        "{probe} en {value}: sin {product} mientras llueve, la lectura es transitoria.",
    ),
    (
        "chem_cleaning",
        "{probe} at {value}: no {product} during the cleaning.",
        "{probe} en {value}: sin {product} durante la limpieza.",
    ),
    ("request_cleaning", "the cleaning mode", "el modo limpieza"),
    (
        "cleaning_step_idle",
        "No cleaning under way.",
        "No hay ninguna limpieza en marcha.",
    ),
    (
        "cleaning_step_valves",
        "Close the skimmer valves, open the vacuum valve and connect the vacuum. Then press Next: the pump will be kept running for {hours} h, with no dosing.",
        "Cierra las válvulas de los skimmers, abre la del limpiafondos y conéctalo. Luego pulsa Siguiente: la bomba se mantendrá en marcha {hours} h, sin dosificar.",
    ),
    (
        "cleaning_step_to_waste",
        "The pump is stopped. Put the multiport valve on WASTE, close the skimmer valves, open the vacuum valve and connect the vacuum. Then press Next: the pump will run for up to {hours} h, with no dosing.",
        "La bomba está parada. Pon la válvula selectora en DESAGÜE, cierra las válvulas de los skimmers, abre la del limpiafondos y conéctalo. Luego pulsa Siguiente: la bomba funcionará hasta {hours} h, sin dosificar.",
    ),
    (
        "cleaning_step_vacuuming",
        "Vacuum the floor: the pump is kept running until {time}, with no dosing. Press Next for more time, or Stop when you finish.",
        "Pasa el limpiafondos: la bomba se mantiene en marcha hasta las {time}, sin dosificar. Pulsa Siguiente para tener más tiempo, o Parar cuando termines.",
    ),
    (
        "cleaning_step_restore",
        "Open the skimmer valves again and close the vacuum valve. Then press Next.",
        "Vuelve a abrir las válvulas de los skimmers y cierra la del limpiafondos. Luego pulsa Siguiente.",
    ),
    (
        "cleaning_step_from_waste",
        "The pump is stopped. Put the multiport valve back on FILTER, open the skimmer valves and close the vacuum valve. Then press Next.",
        "La bomba está parada. Vuelve a poner la válvula selectora en FILTRACIÓN, abre las válvulas de los skimmers y cierra la del limpiafondos. Luego pulsa Siguiente.",
    ),
    (
        "cleaning_step_to_backwash",
        "The pump is stopped. Put the multiport valve on BACKWASH, then press Next: the pump will run for {backwash} s.",
        "La bomba está parada. Pon la válvula selectora en LAVADO y pulsa Siguiente: la bomba funcionará {backwash} s.",
    ),
    (
        "cleaning_step_backwashing",
        "Backwashing until {time}. Do not touch the multiport valve: the pump stops by itself.",
        "Lavando hasta las {time}. No toques la válvula selectora: la bomba se para sola.",
    ),
    (
        "cleaning_step_to_rinse",
        "The pump is stopped. Put the multiport valve on RINSE, then press Next: the pump will run for {rinse} s.",
        "La bomba está parada. Pon la válvula selectora en ENJUAGUE y pulsa Siguiente: la bomba funcionará {rinse} s.",
    ),
    (
        "cleaning_step_rinsing",
        "Rinsing until {time}. Do not touch the multiport valve: the pump stops by itself.",
        "Enjuagando hasta las {time}. No toques la válvula selectora: la bomba se para sola.",
    ),
    (
        "cleaning_step_to_filter",
        "The pump is stopped. Put the multiport valve back on FILTER, then press Next: the pump goes back to its plan.",
        "La bomba está parada. Vuelve a poner la válvula selectora en FILTRACIÓN y pulsa Siguiente: la bomba vuelve a su plan.",
    ),
    (
        "cleaning_step_done",
        "The cleaning is finished and logged.",
        "La limpieza ha terminado y queda registrada.",
    ),
    (
        "cleaning_step_cancelled",
        "The cleaning was cancelled before it started.",
        "La limpieza se canceló antes de empezar.",
    ),
    (
        "cleaning_waste_note",
        "Vacuuming to waste throws water away: watch the level and top the pool up afterwards.",
        "Aspirar a desagüe tira agua: vigila el nivel y rellena la piscina después.",
    ),
    (
        "cleaning_power_note",
        "The pump power has dropped as with a dirty filter: it is time to backwash.",
        "La potencia de la bomba ha caído como con el filtro sucio: toca hacer un lavado.",
    ),
    (
        "cleaning_problem_restarted",
        "Home Assistant restarted in the middle of the cleaning.",
        "Home Assistant se reinició en mitad de la limpieza.",
    ),
    (
        "cleaning_problem_pump_refused",
        "The pump could not be started.",
        "No se ha podido arrancar la bomba.",
    ),
    (
        "cleaning_problem_pump_not_started",
        "The pump did not start.",
        "La bomba no ha arrancado.",
    ),
    (
        "cleaning_time_over_title",
        "PoolWise: the vacuum time is over",
        "PoolWise: se acabó el tiempo del limpiafondos",
    ),
    (
        "cleaning_time_over",
        "The time to vacuum is over. Put the valves back and press Next, or start the cleaning mode again for more time.",
        "Se ha acabado el tiempo del limpiafondos. Deja las válvulas como estaban y pulsa Siguiente, o inicia otra vez el modo limpieza si necesitas más.",
    ),
    (
        "cleaning_pump_stopped_title",
        "PoolWise: the pump stopped during the cleaning",
        "PoolWise: la bomba se ha parado durante la limpieza",
    ),
    (
        "cleaning_pump_stopped",
        "The pump stopped while you were vacuuming. Put the valves back and press Next.",
        "La bomba se ha parado mientras pasabas el limpiafondos. Deja las válvulas como estaban y pulsa Siguiente.",
    ),
    (
        "cleaning_pump_failed_title",
        "PoolWise: the pump did not run for the cleaning",
        "PoolWise: la bomba no ha funcionado para la limpieza",
    ),
    (
        "cleaning_pump_failed",
        "The pump could not run for this step. It stays stopped: check it and press Next to try again, or Stop to end the cleaning.",
        "La bomba no ha podido funcionar en este paso. Sigue parada: revísala y pulsa Siguiente para reintentar, o Parar para terminar la limpieza.",
    ),
    (
        "cleaning_power_drop_title",
        "PoolWise: the filter is filling up",
        "PoolWise: el filtro se está llenando",
    ),
    (
        "cleaning_power_drop",
        "The pump power has dropped {percent} % while vacuuming, as with a dirty filter. When you finish, do a guided backwash.",
        "La potencia de la bomba ha caído un {percent} % al pasar el limpiafondos, como con el filtro sucio. Cuando termines, haz un lavado guiado.",
    ),
)
_TEXTS_0_8_8: tuple[tuple[str, str, str], ...] = (
    (
        "byhand_probe_big_correction",
        "the {probe} probe asks for a large dose by hand and nothing has confirmed its reading in the last 24 hours",
        "la sonda de {probe} pide una dosis grande a mano y nada ha confirmado su lectura en las últimas 24 horas",
    ),
    (
        "byhand_then_amount",
        "Once the kit is logged, PoolWise tells you how much to add, if anything.",
        "Cuando anotes el kit, PoolWise te dirá cuánto añadir, si hace falta.",
    ),
)
_TEXTS_0_8_9: tuple[tuple[str, str, str], ...] = (
    (
        "explain_cheap_hours",
        "The {hours} h the sun is not expected to cover go in the cheapest hours before the deadline: {periods}, at {price} {currency}/kWh on average.",
        "Las {hours} h que no se espera que cubra el sol van en las horas más baratas antes de la hora límite: {periods}, a {price} {currency}/kWh de media.",
    ),
    (
        "explain_cheap_hours_coordinator",
        "SolarSplit buys the {hours} h the sun does not cover in the cheapest hours before the deadline: {periods}, at {price} {currency}/kWh on average.",
        "SolarSplit compra las {hours} h que no cubre el sol en las horas más baratas antes de la hora límite: {periods}, a {price} {currency}/kWh de media.",
    ),
    (
        "explain_cheap_hours_unpriced",
        "The {hours} h the sun is not expected to cover go in the cheapest hours before the deadline: {periods}.",
        "Las {hours} h que no se espera que cubra el sol van en las horas más baratas antes de la hora límite: {periods}.",
    ),
    (
        "explain_cheap_hours_coordinator_unpriced",
        "SolarSplit buys the {hours} h the sun does not cover in the cheapest hours before the deadline: {periods}.",
        "SolarSplit compra las {hours} h que no cubre el sol en las horas más baratas antes de la hora límite: {periods}.",
    ),
    (
        "byhand_cheapest",
        "The cheapest: {amount} {unit} of {product}, about {cost} {currency} ({others}).",
        "Lo más barato: {amount} {unit} de {product}, unos {cost} {currency} ({others}).",
    ),
    (
        "byhand_cost_other",
        "{product}: {cost} {currency}",
        "{product}: {cost} {currency}",
    ),
    (
        "explain_shock_cost",
        "The shock takes about {cost} {currency} of chlorine.",
        "El choque gasta unos {cost} {currency} de cloro.",
    ),
    (
        "summary_cost_balance",
        "{hours} h more because they cost less than the chlorine they save",
        "{hours} h más porque cuestan menos que el cloro que ahorran",
    ),
)

# 0.8.10: a liquid pH increaser, poured as it is and caustic.
_TEXTS_0_8_10: tuple[tuple[str, str, str], ...] = (
    ("increaser_liquid_alkaline", "liquid pH increaser", "elevador de pH líquido"),
    (
        "ph_up_liquid_step_pour",
        "Do not dissolve or dilute it. With the pump running, pour the {amount} "
        "slowly in front of the return jets, away from the skimmers.",
        "No lo disuelvas ni lo diluyas. Con la bomba en marcha, vierte los "
        "{amount} despacio delante de las boquillas de impulsión, lejos de los "
        "skimmers.",
    ),
    (
        "ph_up_liquid_step_caustic",
        "It is caustic: wear gloves and goggles, and rinse any splash with "
        "plenty of water.",
        "Es un producto cáustico: usa guantes y gafas, y aclara cualquier "
        "salpicadura con mucha agua.",
    ),
    (
        "ph_up_liquid_step_apart",
        "Never mix it with the acid or the chlorine, and do not add them at the "
        "same time: leave at least 30 minutes between them and use different "
        "points of the pool.",
        "No lo mezcles nunca con el ácido ni con el cloro, ni los eches a la "
        "vez: sepáralos al menos 30 minutos y échalos por puntos distintos de "
        "la piscina.",
    ),
)

# 0.8.11: the key of AEMET OpenData expires.
_TEXTS_0_8_11: tuple[tuple[str, str, str], ...] = (
    ("aemet_key_none", "no key stored", "no hay ninguna clave guardada"),
    (
        "aemet_key_stored",
        "a key is stored (it does not say when it expires)",
        "hay una clave guardada (no dice cuándo caduca)",
    ),
    (
        "aemet_key_until",
        "a key is stored, valid until {date}",
        "hay una clave guardada, válida hasta el {date}",
    ),
    (
        "aemet_key_expired",
        "the stored key expired on {date}",
        "la clave guardada caducó el {date}",
    ),
    (
        "task_renew_aemet_key",
        "Renew the AEMET key",
        "Renueva la clave de AEMET",
    ),
    (
        "task_renew_aemet_key_expiring",
        "The AEMET OpenData key expires in {days} d: after that the official "
        "warnings stop coming.",
        "La clave de AEMET OpenData caduca en {days} d: después dejan de llegar "
        "los avisos oficiales.",
    ),
    (
        "task_renew_aemet_key_expired",
        "The AEMET OpenData key has expired: the official warnings of AEMET no "
        "longer come. The other sources go on.",
        "La clave de AEMET OpenData ha caducado: ya no llegan los avisos "
        "oficiales de AEMET. El resto de fuentes siguen.",
    ),
    (
        "task_renew_aemet_key_rejected",
        "AEMET OpenData refuses the key: the official warnings of AEMET no "
        "longer come. The other sources go on.",
        "AEMET OpenData rechaza la clave: ya no llegan los avisos oficiales de "
        "AEMET. El resto de fuentes siguen.",
    ),
    (
        "task_renew_aemet_key_how",
        "1. Ask for a new key at AEMET OpenData (opendata.aemet.es) with the "
        "same e-mail address.\n"
        "2. Paste it in Options → Weather episodes → AEMET OpenData key.\n"
        "This task closes by itself with the new key.",
        "1. Pide otra clave en AEMET OpenData (opendata.aemet.es) con el mismo "
        "correo.\n"
        "2. Pégala en Opciones → Episodios meteorológicos → Clave de AEMET "
        "OpenData.\n"
        "Esta tarea se cierra sola con la clave nueva.",
    ),
)
_TEXTS_0_8_12: tuple[tuple[str, str, str], ...] = (
    (
        "cleaner_stuck_title",
        "PoolWise: check the pool cleaner",
        "PoolWise: revisa el limpiafondos",
    ),
    (
        "cleaner_stuck",
        "The pump power fell {percent} % within a few minutes and has stayed there: the pool cleaner looks stuck, or its mouth or hose are blocked. Nothing has been stopped.",
        "La potencia de la bomba ha caído un {percent} % en pocos minutos y se mantiene: el limpiafondos parece atascado, o tiene la boca o la manguera tapadas. No se ha parado nada.",
    ),
    (
        "cleaner_not_moving_title",
        "PoolWise: check the pool cleaner",
        "PoolWise: revisa el limpiafondos",
    ),
    (
        "cleaner_not_moving",
        "The camera shows the pool cleaner in the same place twice in a row: it looks stuck. Nothing has been stopped.",
        "La cámara muestra el limpiafondos en el mismo sitio dos veces seguidas: parece atascado. No se ha parado nada.",
    ),
    (
        "cleaner_air_title",
        "PoolWise: the pool cleaner is taking air",
        "PoolWise: el limpiafondos está tomando aire",
    ),
    (
        "cleaner_air",
        "The pump power is swinging by {percent} %: there is air in the line. The hose of the pool cleaner may be out of the water or loose. Nothing has been stopped.",
        "La potencia de la bomba oscila un {percent} %: hay aire en la línea. La manguera del limpiafondos puede estar fuera del agua o desconectada. No se ha parado nada.",
    ),
    (
        "task_check_cleaner",
        "Check the pool cleaner: it looks stuck or its mouth is blocked",
        "Revisa el limpiafondos: parece atascado o con la entrada tapada",
    ),
    (
        "task_check_cleaner_why_power",
        "The pump power fell {percent} % within a few minutes and has not come back.",
        "La potencia de la bomba ha caído un {percent} % en pocos minutos y no ha vuelto.",
    ),
    (
        "task_check_cleaner_why_camera",
        "The camera shows it in the same place twice in a row.",
        "La cámara lo muestra en el mismo sitio dos veces seguidas.",
    ),
    (
        "task_check_cleaner_how",
        "1. Take the cleaner out of the water.\n2. Remove the leaves from its blades and its mouth.\n3. Empty the pump basket if it is full.\n4. Put it back. This closes by itself when the power is back to its level.",
        "1. Saca el limpiafondos del agua.\n2. Quita las hojas de las aspas y de la boca.\n3. Vacía el cestillo de la bomba si hace falta.\n4. Vuelve a ponerlo. Se cierra sola cuando la potencia vuelve a su nivel.",
    ),
    (
        "task_cleaner_air",
        "The pool cleaner is taking air",
        "El limpiafondos está tomando aire",
    ),
    (
        "task_cleaner_air_how",
        "The pump power is swinging, as with air in the line. Check that the hose of the cleaner is under water all along and well connected at both ends, and that the water reaches the skimmers. This closes by itself when the power is steady again.",
        "La potencia de la bomba oscila, como con aire en la línea. Comprueba que la manguera del limpiafondos está bajo el agua en todo su recorrido y bien conectada en los dos extremos, y que el agua llega a los skimmers. Se cierra sola cuando la potencia vuelve a ser estable.",
    ),
    (
        "task_leaf_wind",
        "Check the baskets and the pool cleaner",
        "Revisa los cestos y el limpiafondos",
    ),
    (
        "task_leaf_wind_how",
        "The wind has gusted up to {gust} km/h: enough to fill the pool with leaves. Empty the skimmer baskets and the pump basket and see that the pool cleaner moves freely, then mark this as done.",
        "Ha habido rachas de hasta {gust} km/h: bastan para llenar la piscina de hojas. Vacía los cestos de los skimmers y el cestillo de la bomba y comprueba que el limpiafondos se mueve libremente, y márcalo como hecho.",
    ),
    (
        "task_vacuum_cleaner",
        "Check that the pool cleaner covers the floor",
        "Comprueba que el limpiafondos recorre el fondo",
    ),
    (
        "task_vacuum_how_cleaner",
        "The suction is already on the pool cleaner: there are no valves to move. See that it goes over the whole floor and does not get stuck; the cleaning mode keeps the pump running with no dosing meanwhile. It is asked again the next day until you say the floor is clean.",
        "La aspiración ya está en el limpiafondos: no hay que mover válvulas. Comprueba que recorre todo el fondo y no se queda atascado; el modo limpieza mantiene la bomba en marcha sin dosificar entretanto. Se vuelve a pedir al día siguiente hasta que digas que el fondo está limpio.",
    ),
    (
        "cleaning_step_valves_cleaner",
        "The suction is already on the pool cleaner: there are no valves to move. Press Next: the pump will be kept running for {hours} h, with no dosing.",
        "La aspiración ya está en el limpiafondos: no hay que mover válvulas. Pulsa Siguiente: la bomba se mantendrá en marcha {hours} h, sin dosificar.",
    ),
    (
        "cleaning_step_to_waste_cleaner",
        "The pump is stopped. Put the multiport valve on WASTE; the suction is already on the pool cleaner. Then press Next: the pump will run for up to {hours} h, with no dosing.",
        "La bomba está parada. Pon la válvula selectora en DESAGÜE; la aspiración ya está en el limpiafondos. Luego pulsa Siguiente: la bomba funcionará hasta {hours} h, sin dosificar.",
    ),
    (
        "cleaning_step_vacuuming_cleaner",
        "The pool cleaner is going over the floor: the pump is kept running until {time}, with no dosing. Press Next for more time, or Stop when the floor is clean.",
        "El limpiafondos está recorriendo el fondo: la bomba se mantiene en marcha hasta las {time}, sin dosificar. Pulsa Siguiente para tener más tiempo, o Parar cuando el fondo esté limpio.",
    ),
    (
        "cleaning_step_restore_cleaner",
        "Nothing to put back: the suction stays on the pool cleaner. Press Next.",
        "No hay nada que volver a poner: la aspiración sigue en el limpiafondos. Pulsa Siguiente.",
    ),
    (
        "cleaning_step_from_waste_cleaner",
        "The pump is stopped. Put the multiport valve back on FILTER; the suction stays on the pool cleaner. Then press Next.",
        "La bomba está parada. Vuelve a poner la válvula selectora en FILTRACIÓN; la aspiración sigue en el limpiafondos. Luego pulsa Siguiente.",
    ),
)
# 0.8.13: what is done by hand and was not written down.
_TEXTS_0_8_13: tuple[tuple[str, str, str], ...] = (
    (
        "task_measure_kit_how",
        "Measure the free chlorine and the pH with the kit, with the pump running. Then log them on the PoolWise card: Analyse kit photo reads them from a photo, and Log by hand takes the values you read. poolwise.log_water_test does the same. Marking the task as done logs nothing.",
        "Mide el cloro libre y el pH con el kit, con la bomba en marcha. Después anótalos en la tarjeta de PoolWise: Analizar foto del kit los lee de una foto, y Anotar a mano toma los valores que has leído tú. poolwise.log_water_test hace lo mismo. Marcar la tarea como hecha no anota nada.",
    ),
    (
        "task_check_standard_how",
        "Press Check in pH 7: the assistant tells you what to do (2 minutes in the pH 7 solution). Measuring the pH with the kit also counts: log it with the photo of the kit or with Log by hand on the PoolWise card. Marking the task as done logs nothing.",
        "Pulsa Comprobar en pH 7: el asistente te dice qué hacer (2 minutos en la solución de pH 7). Medir el pH con el kit también vale: anótalo con la foto del kit o con Anotar a mano en la tarjeta de PoolWise. Marcar la tarea como hecha no anota nada.",
    ),
    (
        "task_unlogged_title",
        "PoolWise: no test was logged",
        "PoolWise: no hay ningún análisis anotado",
    ),
    (
        "task_unlogged",
        "No test has been logged: the task will come back in {hours} h. Log it with the photo or by hand.",
        "No hay ningún análisis anotado: la tarea volverá en {hours} h. Anótalo con la foto o a mano.",
    ),
    (
        "filter_question_title",
        "PoolWise: have you cleaned the filter or the basket?",
        "PoolWise: ¿has limpiado el filtro o el cestillo?",
    ),
    (
        "filter_question",
        "After the last stop the pump draws {percent} % more power than when it stopped, with the same suction. Answer on the PoolWise card or in the task: filter washed, only the basket, or no. With no answer in 24 hours the question closes and nothing changes.",
        "Tras la última parada la bomba consume un {percent} % más que cuando paró, con la misma aspiración. Responde en la tarjeta de PoolWise o en la tarea: filtro lavado, solo el cestillo, o no. Sin respuesta en 24 horas la pregunta se cierra sin cambiar nada.",
    ),
    (
        "task_filter_question",
        "Have you cleaned the filter or the basket?",
        "¿Has limpiado el filtro o el cestillo?",
    ),
    (
        "task_filter_question_how",
        "The pump draws {percent} % more power than when it last stopped, with the same suction. Filter washed: mark the task as done, and it is logged as cleaned when the pump started. Only the basket: use the button on the PoolWise card or poolwise.answer_filter_question; the filter keeps its hours and the trend starts again. No: remove the task. With no answer in 24 hours it closes and nothing changes.",
        "La bomba consume un {percent} % más que cuando paró la última vez, con la misma aspiración. Filtro lavado: marca la tarea como hecha y se anota como limpiado cuando arrancó la bomba. Solo el cestillo: usa el botón de la tarjeta de PoolWise o poolwise.answer_filter_question; el filtro conserva sus horas y la tendencia empieza de nuevo. No: elimina la tarea. Sin respuesta en 24 horas se cierra sin cambiar nada.",
    ),
)
_TEXTS_0_8_14: tuple[tuple[str, str, str], ...] = (
    (
        "calibration_slow_title",
        "PoolWise: the reading still drifts",
        "PoolWise: la lectura sigue derivando",
    ),
    (
        "calibration_slow",
        "The reading in {solution} has not settled. Keep waiting, set the point anyway (it will not count for the health of the probe) or cancel the calibration. Nothing is calibrated until you choose.",
        "La lectura en {solution} no se ha asentado. Sigue esperando, calibra el punto igualmente (no contará para la salud de la sonda) o cancela la calibración. No se calibra nada hasta que elijas.",
    ),
    (
        "calibration_step_slow",
        "The reading in {solution} still drifts. Keep waiting gives it more time; Calibrate anyway sets the point on the last reading, which then says nothing about the health of the probe; Cancel stops the calibration.",
        "La lectura en {solution} sigue derivando. Seguir esperando le da más tiempo; Calibrar igualmente fija el punto con la última lectura, que entonces no cuenta para la salud de la sonda; Cancelar detiene la calibración.",
    ),
    (
        "calibration_step_settling",
        "Leave the probe still in {solution}: waiting for a settled reading, then checking that the point is set.",
        "Deja la sonda quieta en {solution}: esperando una lectura asentada y comprobando después que el punto queda calibrado.",
    ),
    (
        "calibration_point_failed_title",
        "PoolWise: a calibration point did not take",
        "PoolWise: un punto de calibración no ha quedado bien",
    ),
    (
        "calibration_point_failed",
        "After setting {solution} the {probe} probe reads {reading}: the point is not kept as calibrated. Check that the solution is the right one and fresh, and set that point again with the button of the controller while the probe is in it: PoolWise reads it again.",
        "Tras calibrar {solution}, la sonda de {probe} lee {reading}: el punto no se guarda como calibrado. Comprueba que la solución es la correcta y está en buen estado, y vuelve a calibrar ese punto con el botón del controlador mientras la sonda está en ella: PoolWise lo vuelve a leer.",
    ),
    (
        "calibration_done_failed_title",
        "PoolWise: calibration finished with a failed point",
        "PoolWise: calibración terminada con un punto fallido",
    ),
    (
        "calibration_done_failed",
        "The calibration of the {probe} probe finished, but these points did not take and are not kept as calibrated: {points}. Health from the rest: {health} (offset {offset}, slope {slope} %, settles in {response} s). Set those points again with the buttons of the controller within half an hour and PoolWise takes them in, or run the calibration again.",
        "La calibración de la sonda de {probe} ha terminado, pero estos puntos no han quedado bien y no se guardan como calibrados: {points}. Salud con el resto: {health} (desvío {offset}, pendiente {slope} %, se estabiliza en {response} s). Vuelve a calibrar esos puntos con los botones del controlador antes de media hora y PoolWise los tendrá en cuenta, o repite la calibración.",
    ),
    (
        "calibration_done_unknown_title",
        "PoolWise: probe calibrated",
        "PoolWise: sonda calibrada",
    ),
    (
        "calibration_done_unknown",
        "The {probe} probe is calibrated. Its health could not be worked out from this calibration (no point with a settled reading to judge it by), so it stays as it was. Put it back in its place and open the valves.",
        "La sonda de {probe} está calibrada. Su salud no se ha podido calcular con esta calibración (ningún punto con una lectura asentada con la que juzgarla), así que queda como estaba. Vuelve a ponerla en su sitio y abre las válvulas.",
    ),
    (
        "calibration_points_failed_notice_title",
        "PoolWise: calibration failed",
        "PoolWise: calibración fallida",
    ),
    (
        "calibration_points_failed_notice",
        "No point of the calibration of the {probe} probe took: after setting each one the probe did not read its solution. Nothing is kept as calibrated. Check the solutions and the calibration buttons of the controller, and run it again.",
        "Ningún punto de la calibración de la sonda de {probe} ha quedado bien: tras calibrar cada uno la sonda no leía su solución. No se guarda nada como calibrado. Revisa las soluciones y los botones de calibración del controlador, y repítela.",
    ),
    (
        "explain_priming",
        "Priming the {product} pump: {volume} mL, outlet in a container.",
        "Cebando la bomba de {product}: {volume} mL, salida en un recipiente.",
    ),
    (
        "prime_timeout_title",
        "PoolWise: priming stopped",
        "PoolWise: cebado detenido",
    ),
    (
        "prime_timeout",
        "The priming of the {product} pump reached its longest time and was stopped ({volume} mL counted). The interlock covers the pump again. Prime again if the tubes are not full yet.",
        "El cebado de la bomba de {product} ha llegado a su tiempo máximo y se ha detenido ({volume} mL contados). El enclavamiento vuelve a cubrir la bomba. Vuelve a cebar si los tubos aún no están llenos.",
    ),
    (
        "prime_over_volume_title",
        "PoolWise: priming stopped",
        "PoolWise: cebado detenido",
    ),
    (
        "prime_over_volume",
        "The priming of the {product} pump went well past the volume asked for and was stopped ({volume} mL counted). The interlock covers the pump again.",
        "El cebado de la bomba de {product} ha superado con mucho el volumen pedido y se ha detenido ({volume} mL contados). El enclavamiento vuelve a cubrir la bomba.",
    ),
    (
        "prime_not_started_title",
        "PoolWise: the pump did not start to prime",
        "PoolWise: la bomba no ha arrancado para cebar",
    ),
    (
        "prime_not_started",
        "The {product} pump was asked to prime and did not start. If the controller has its own interlock with the filtration pump, it refuses to run with the pump stopped: prime with the filtration pump running, or from the controller.",
        "Se pidió cebar la bomba de {product} y no ha arrancado. Si el controlador tiene su propio enclavamiento con la depuradora, se niega a girar con la bomba parada: ceba con la depuradora en marcha, o desde el controlador.",
    ),
    (
        "pump_no_power_title",
        "PoolWise: the pump was switched on and drew no power",
        "PoolWise: la bomba se encendió y no consumía",
    ),
    (
        "pump_no_power",
        "The pump was switched on and drew only {power} W: it did not start. Check its manual switch and the circuit breaker. PoolWise switches it off for safety every time it is switched on, until you press Acknowledge the safety stop.",
        "La bomba se encendió y solo consumía {power} W: no llegó a arrancar. Revisa el interruptor manual y el magnetotérmico. PoolWise la apaga por seguridad cada vez que se enciende, hasta que pulses Reconocer la parada de seguridad.",
    ),
    (
        "explain_safety_no_power",
        "The pump is stopped for safety: it was switched on and drew no power. Check its manual switch or the circuit breaker and press Acknowledge the safety stop; until then PoolWise switches it off whenever it is switched on.",
        "La bomba está parada por seguridad: se encendió y no consumía. Revisa el interruptor manual o el magnetotérmico y pulsa Reconocer la parada de seguridad; hasta entonces PoolWise la apaga cada vez que se enciende.",
    ),
    (
        "task_replace_why_worn",
        "Its last calibration showed it worn (slow or with little slope). When you fit the new one, press New probe. If you think it was judged wrongly, run Reassess a probe. Marking this task as done keeps the probe: PoolWise will not ask again unless a later check confirms it.",
        "Su última calibración la dio por gastada (lenta o con poca pendiente). Cuando pongas la nueva, pulsa Sonda nueva. Si crees que se juzgó mal, usa Reevaluar una sonda. Marcar esta tarea como hecha conserva la sonda: PoolWise no volverá a pedirlo salvo que una comprobación posterior lo confirme.",
    ),
)
# 0.8.16: readings corrected by what a probe reads more with the pump running.
# 0.8.17: where the value a suggestion is worked out from comes from.
_TEXTS_0_8_17: tuple[tuple[str, str, str], ...] = (
    ("work_probe_corrected", "probe, corrected", "sonda, corregido"),
    ("work_probe", "probe", "sonda"),
    (
        "work_probe_resting",
        "probe at rest, pump stopped",
        "sonda en reposo, bomba parada",
    ),
    ("work_estimated", "probe, last reading", "sonda, última lectura"),
    ("work_kit", "test kit", "kit"),
    ("work_with_age", "{source}, {age}", "{source}, {age}"),
    ("age_now", "just now", "ahora"),
    ("age_minutes", "{n} min ago", "hace {n} min"),
    ("age_hours", "{n} h ago", "hace {n} h"),
)
# 0.8.18: the notices over the limit of an hour, sent together.
_TEXTS_0_8_18: tuple[tuple[str, str, str], ...] = (
    (
        "notice_summary_title",
        "PoolWise: {count} more notices",
        "PoolWise: {count} avisos más",
    ),
    (
        "notice_summary",
        "Kept back so as not to send too many in an hour:\n\n{notices}",
        "Retenidos para no enviar demasiados en una hora:\n\n{notices}",
    ),
)
_TEXTS_0_8_16: tuple[tuple[str, str, str], ...] = (
    (
        "chem_flow_offset",
        "{probe} {value}: what the probe reads more with the pump running could not be learned reliably, so its reading is not corrected and {product} is not dosed.",
        "{probe} {value}: no se ha podido aprender con fiabilidad lo que la sonda marca de más con la bomba en marcha, así que su lectura no se corrige y no se dosifica {product}.",
    ),
    (
        "flow_offset_title",
        "PoolWise: {probe} probe, offset with the pump",
        "PoolWise: sonda de {probe}, desfase con la bomba",
    ),
    (
        "flow_offset_too_large",
        "The {probe} probe reads {offset} {unit} more with the pump running than at rest, above the largest offset allowed ({limit} {unit}). It is not applied: the reading is left as it is, the probe counts as of low confidence and {product} is not dosed from it. Check the probe and its wiring, raise the limit in the options (Probes), or set the offset by hand.",
        "La sonda de {probe} marca {offset} {unit} más con la bomba en marcha que en reposo, por encima del desfase máximo permitido ({limit} {unit}). No se aplica: la lectura se deja tal cual, la sonda cuenta como de confianza baja y no se dosifica {product} con ella. Revisa la sonda y su cableado, sube el límite en las opciones (Sondas) o fija el desfase a mano.",
    ),
    (
        "flow_offset_too_scattered",
        "What the {probe} probe reads more with the pump running changes too much from one stop to the next (offset {offset} {unit}, spread {spread} {unit}, {limit} {unit} allowed). It is not applied: the reading is left as it is, the probe counts as of low confidence and {product} is not dosed from it. Check the probe, or set the offset by hand in the options (Probes).",
        "Lo que la sonda de {probe} marca de más con la bomba en marcha cambia demasiado de una parada a otra (desfase {offset} {unit}, dispersión {spread} {unit}, se permite {limit} {unit}). No se aplica: la lectura se deja tal cual, la sonda cuenta como de confianza baja y no se dosifica {product} con ella. Revisa la sonda o fija el desfase a mano en las opciones (Sondas).",
    ),
    (
        "flow_offset_kit",
        "Two water tests in a row disagree with the corrected {probe} (last one: test {kit}, corrected {corrected} {unit}, with an offset of {offset} {unit} for the pump). The offset is not changed because of a test: review it in the options (Probes), learn it again with the action Set the offset with the pump, or calibrate the probe.",
        "Dos análisis seguidos no coinciden con el {probe} corregido (el último: análisis {kit}, corregido {corrected} {unit}, con un desfase de {offset} {unit} por la bomba). El desfase no se cambia por un análisis: revísalo en las opciones (Sondas), vuelve a aprenderlo con la acción Ajustar el desfase con la bomba, o calibra la sonda.",
    ),
)
# 0.8.15: a reading that still drifts after a pump start, a probe that is
# only waiting to be validated, a test that checked nothing.
_TEXTS_0_8_15: tuple[tuple[str, str, str], ...] = (
    (
        "chem_reading_settling",
        "{probe}: the reading still drifts after the pump start; it is not used, and nothing is asked for it, until it settles.",
        "{probe}: la lectura sigue derivando tras arrancar la bomba; no se usa, ni se pide nada por ella, hasta que se asiente.",
    ),
    (
        "chem_validating",
        "{probe} {value}: the probe is new and still has to be validated with the test kit; {product} is not dosed until then.",
        "{probe} {value}: la sonda es nueva y está pendiente de validar con el kit; hasta entonces no se dosifica {product}.",
    ),
    (
        "test_unused_title",
        "PoolWise: the test did not check the {probe} probe",
        "PoolWise: el análisis no ha servido para comprobar la sonda de {probe}",
    ),
    (
        "test_unused_no_ph",
        "The free chlorine you logged ({value} ppm) was not compared with the ORP probe: the free chlorine is only compared with the ORP when the pH is known too, and the pH probe cannot be relied on now (it is not trusted, or still has to be validated). Log the pH of the same test as well.",
        "El cloro libre que anotaste ({value} ppm) no se ha comparado con la sonda de ORP: el cloro libre solo se compara con el ORP si también se conoce el pH, y ahora no se puede contar con la sonda de pH (no es fiable, o está pendiente de validar). Anota también el pH del mismo análisis.",
    ),
    (
        "test_unused_dose",
        "The test you logged was not compared with the {probe} probe: product was added before the probe gave a valid reading, so the water was no longer the one you tested. Measure again with the pump running.",
        "El análisis que anotaste no se ha comparado con la sonda de {probe}: se añadió producto antes de que la sonda diera una lectura válida, así que el agua ya no era la que mediste. Vuelve a medir con la bomba en marcha.",
    ),
    (
        "test_unused_no_reading",
        "The test you logged was not compared with the {probe} probe: the probe gave no valid reading in the hours after it (the pump has to run until the reading settles). Measure again with the pump running.",
        "El análisis que anotaste no se ha comparado con la sonda de {probe}: la sonda no dio una lectura válida en las horas siguientes (la bomba tiene que estar en marcha hasta que la lectura se asiente). Vuelve a medir con la bomba en marcha.",
    ),
    (
        "test_note_no_ph",
        "The free chlorine is only compared with the ORP probe if you also log the pH: this test does not count to validate it.",
        "El cloro libre solo se compara con la sonda de ORP si también apuntas el pH: este análisis no cuenta para validarla.",
    ),
    (
        "test_note_pending",
        "The {probe} probe has no valid reading now: the test will be compared with the next one, with the pump running.",
        "La sonda de {probe} no tiene ahora una lectura válida: el análisis se comparará con la siguiente, con la bomba en marcha.",
    ),
)
# 0.8.19: the alkalinity increaser, and the pump kept on while a product mixes.
_TEXTS_0_8_19: tuple[tuple[str, str, str], ...] = (
    ("age_days", "{n} days ago", "hace {n} días"),
    ("poured_acid", "acid", "ácido"),
    ("poured_chlorine", "liquid chlorine", "cloro líquido"),
    ("poured_granular", "granular chlorine", "cloro granulado"),
    ("poured_ph_increaser", "pH increaser", "incrementador de pH"),
    ("poured_alkalinity_increaser", "alkalinity increaser", "elevador de alcalinidad"),
    (
        "suggest_alkalinity_up",
        "Low total alkalinity: {value} ppm (measured {age}). Add {grams} g of alkalinity increaser (sodium bicarbonate): about +{rise} ppm.",
        "Alcalinidad total baja: {value} ppm (medida {age}). Añade {grams} g de elevador de alcalinidad (bicarbonato sódico): unos +{rise} ppm.",
    ),
    (
        "suggest_alkalinity_up_stopped",
        "Low total alkalinity: {value} ppm (measured {age}). It needs {grams} g of alkalinity increaser (sodium bicarbonate), about +{rise} ppm, but not yet: the pump is stopped. Wait until it is running.",
        "Alcalinidad total baja: {value} ppm (medida {age}). Hacen falta {grams} g de elevador de alcalinidad (bicarbonato sódico), unos +{rise} ppm, pero todavía no: la bomba está parada. Espera a que esté en marcha.",
    ),
    (
        "alkalinity_step_wait_pump",
        "The pump is stopped: wait until it is running (or start a Boost) before adding anything.",
        "La bomba está parada: espera a que esté en marcha (o lanza un Boost) antes de añadir nada.",
    ),
    (
        "alkalinity_step_dissolve",
        "Dissolve the {grams} g in a bucket of pool water.",
        "Disuelve los {grams} g en un cubo con agua de la piscina.",
    ),
    (
        "alkalinity_step_pour",
        "With the pump running, pour it slowly in front of the return jets, never into the skimmer.",
        "Con la bomba en marcha, viértelo despacio delante de las boquillas de impulsión, nunca en el skimmer.",
    ),
    (
        "alkalinity_step_apart",
        "Do not mix it with the acid or the chlorine: add them at least 30 minutes apart and at another point of the pool.",
        "No lo mezcles con el ácido ni con el cloro: añádelos con al menos 30 minutos de diferencia y en otro punto de la piscina.",
    ),
    (
        "alkalinity_step_measure",
        "Log it with poolwise.log_manual_dose (alkalinity_increaser) and measure the alkalinity again after 24 hours.",
        "Anótalo con poolwise.log_manual_dose (alkalinity_increaser) y vuelve a medir la alcalinidad a las 24 horas.",
    ),
    (
        "suggest_measure_alkalinity_no_test",
        "Measure the total alkalinity and log it: there is no test, and no amount of increaser is worked out without one.",
        "Mide la alcalinidad total y anótala: no hay ningún análisis, y sin él no se calcula ninguna cantidad de elevador.",
    ),
    (
        "suggest_measure_alkalinity_test_old",
        "Measure the total alkalinity and log it: the last test is {days} days old.",
        "Mide la alcalinidad total y anótala: el último análisis tiene {days} días.",
    ),
    (
        "suggest_measure_alkalinity_after_increaser",
        "Measure the total alkalinity and log it: 24 hours have passed since the alkalinity increaser was added, and only a new test says where it is now.",
        "Mide la alcalinidad total y anótala: han pasado 24 horas desde que se añadió el elevador de alcalinidad, y solo un análisis nuevo dice dónde está ahora.",
    ),
    (
        "task_raise_alkalinity",
        "Raise the alkalinity: {grams} g of increaser",
        "Sube la alcalinidad: {grams} g de elevador",
    ),
    (
        "task_measure_alkalinity",
        "Measure the total alkalinity",
        "Mide la alcalinidad total",
    ),
    (
        "task_measure_alkalinity_how",
        "Enter it in the Total alkalinity reference number, or with poolwise.log_water_test (total_alkalinity).",
        "Anótala en el número de referencia Alcalinidad total, o con poolwise.log_water_test (total_alkalinity).",
    ),
    (
        "mix_title",
        "PoolWise: the pump while the {product} mixes",
        "PoolWise: la bomba mientras se mezcla el {product}",
    ),
    (
        "mix_pump_stopped",
        "The pump is stopped: the {product} you added is not being mixed. Start a Boost of {minutes} min so it spreads.",
        "La bomba está parada: el {product} que has añadido no se está mezclando. Lanza un Boost de {minutes} min para que se reparta.",
    ),
    (
        "mix_may_stop",
        "The pump may stop before the {product} has mixed: it needs {minutes} min more running. If it is about to stop, start a Boost.",
        "La bomba puede pararse antes de que el {product} se haya mezclado: le faltan {minutes} min en marcha. Si va a pararse, lanza un Boost.",
    ),
    (
        "mix_hold_rejected",
        "SolarSplit did not keep the pump on for the {product} to mix ({reason}): it may stop before the {minutes} min it needs. If it is about to stop, start a Boost.",
        "SolarSplit no ha mantenido la bomba en marcha para mezclar el {product} ({reason}): puede pararse antes de los {minutes} min que necesita. Si va a pararse, lanza un Boost.",
    ),
    (
        "mix_hold_trimmed",
        "SolarSplit keeps the pump on for {granted} min, less than the {minutes} min the {product} needs to mix. If it stops before, start a Boost.",
        "SolarSplit mantiene la bomba en marcha {granted} min, menos de los {minutes} min que necesita el {product} para mezclarse. Si se para antes, lanza un Boost.",
    ),
    (
        "explain_mix_hold",
        "The pump is asked to stay on until {time} while the {product} added by hand mixes.",
        "Se pide que la bomba siga en marcha hasta las {time} mientras se mezcla el {product} añadido a mano.",
    ),
    (
        "request_manual_mix",
        "a product added by hand to mix",
        "mezclar un producto añadido a mano",
    ),
)
_TEXTS_0_8_22 = (
    (
        "orp_curve_drift_title",
        "PoolWise: check the ORP probe in a standard solution",
        "PoolWise: comprueba la sonda de ORP en una solución patrón",
    ),
    (
        "orp_curve_drift",
        "The water tests place the ORP of this pool {drift} mV away from where the first test after the last calibration placed it (zero at {zero} mV, then {reference} mV; tolerance {tolerance} mV). Each test agreed with the one before, so the probe may be drifting little by little: check it in a standard solution. Nothing changes meanwhile.",
        "Los análisis del kit sitúan el ORP de esta piscina a {drift} mV de donde lo situó el primer análisis tras la última calibración (cero en {zero} mV, entonces {reference} mV; tolerancia {tolerance} mV). Cada análisis coincidía con el anterior, así que la sonda puede estar derivando poco a poco: compruébala en una solución patrón. Mientras tanto no cambia nada.",
    ),
    (
        "byhand_source_orp_anchored",
        "estimated from the ORP, adjusted with the test of {date}: between {low} and {high} ppm",
        "estimado por el ORP, ajustado con el análisis del {date}: entre {low} y {high} ppm",
    ),
    (
        "byhand_probe_chlorine_unsure",
        "the estimate from the ORP cannot tell whether the free chlorine is above or below the minimum",
        "la estimación por el ORP no permite saber si el cloro libre está por encima o por debajo del mínimo",
    ),
    (
        "chem_chlorine_cap",
        "{probe} {value}: no {product} is dosed. The free chlorine may already be {free} ppm and nothing is dosed past {cap} ppm, whatever the ORP reads.",
        "{probe} {value}: no se dosifica {product}. El cloro libre puede estar ya en {free} ppm y no se dosifica por encima de {cap} ppm, lea lo que lea el ORP.",
    ),
    (
        "chem_chlorine_cap_no_volume",
        "{probe} {value}: no {product} is dosed. Without the volume of the pool a dose cannot be turned into ppm of free chlorine, so the cap of {cap} ppm cannot be kept: set the volume in the options.",
        "{probe} {value}: no se dosifica {product}. Sin el volumen de la piscina no se puede pasar una dosis a ppm de cloro libre, así que no se puede respetar el tope de {cap} ppm: indica el volumen en las opciones.",
    ),
    (
        "chem_awaiting_chlorine_test",
        "{probe} {value}: no {product} is dosed until the free chlorine is measured. There is no good test of the last {days} days: measure it with the kit and log it.",
        "{probe} {value}: no se dosifica {product} hasta que se mida el cloro libre. No hay ningún análisis válido de los últimos {days} días: mídelo con el kit y anótalo.",
    ),
    (
        "chem_setpoint_above_cap",
        "By the tests of this pool the ORP setpoint of {setpoint} mV stands for about {free} ppm of free chlorine, more than the cap of {cap} ppm: the setpoint is not changed, but it will not be reached by dosing.",
        "Según los análisis de esta piscina, la consigna de ORP de {setpoint} mV equivale a unos {free} ppm de cloro libre, más que el tope de {cap} ppm: la consigna no se cambia, pero no se alcanzará dosificando.",
    ),
    (
        "chem_minimum_above_cap",
        "The stabiliser now asks for at least {minimum} ppm of free chlorine, more than the cap of {cap} ppm: the cap is kept. Raise it in the options or lower the stabiliser.",
        "El estabilizante pide ahora al menos {minimum} ppm de cloro libre, más que el tope de {cap} ppm: se mantiene el tope. Súbelo en las opciones o baja el estabilizante.",
    ),
    (
        "check_why_chlorine_test",
        "No chlorine is dosed by itself: there is no good test of the free chlorine of the last {days} days.",
        "No se dosifica cloro automáticamente: no hay ningún análisis válido de cloro libre de los últimos {days} días.",
    ),
    (
        "suggest_no_trichlor",
        "The pool would take more chlorine, but the pH is {ph}, below its range: no trichlor tablets, which lower it further. Use liquid chlorine, or bring the pH up first.",
        "A la piscina le vendría bien más cloro, pero el pH está en {ph}, por debajo de su banda: nada de pastillas de tricloro, que lo bajan más. Usa cloro líquido o sube antes el pH.",
    ),
    (
        "byhand_no_trichlor",
        "No trichlor tablets: the pH is {ph}, below its range, and they lower it further.",
        "Sin pastillas de tricloro: el pH está en {ph}, por debajo de su banda, y lo bajan más.",
    ),
    (
        "ph_up_step_measure_day",
        "Log it with poolwise.log_manual_dose and measure the pH again a day later: no other batch is suggested before that.",
        "Anótalo con poolwise.log_manual_dose y vuelve a medir el pH un día después: antes no se sugiere otra tanda.",
    ),
)
for _key, _english, _spanish in (
    *_TEXTS_0_8,
    *_TEXTS_0_8_1,
    *_TEXTS_0_8_2,
    *_TEXTS_0_8_4,
    *_TEXTS_0_8_5,
    *_TEXTS_0_8_7,
    *_TEXTS_0_8_8,
    *_TEXTS_0_8_9,
    *_TEXTS_0_8_10,
    *_TEXTS_0_8_11,
    *_TEXTS_0_8_12,
    *_TEXTS_0_8_13,
    *_TEXTS_0_8_14,
    *_TEXTS_0_8_15,
    *_TEXTS_0_8_16,
    *_TEXTS_0_8_17,
    *_TEXTS_0_8_18,
    *_TEXTS_0_8_19,
    *_TEXTS_0_8_22,
):
    MESSAGES["en"][_key] = _english
    MESSAGES["es"][_key] = _spanish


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


def _reason(hass: HomeAssistant, prefix: str, reason: str | None) -> str:
    key = f"{prefix}_{reason}"
    if reason and key in MESSAGES["en"]:
        return text(hass, key)
    return text(hass, f"{prefix}_other", reason=reason or "?")


def refusal_reason(hass: HomeAssistant, reason: str | None) -> str:
    """Why the energy coordinator refused or ended something, in words."""
    return _reason(hass, "refusal", reason)


def request_reason(hass: HomeAssistant, reason: str | None) -> str:
    """What PoolWise asked the energy coordinator for, in words."""
    return _reason(hass, "request", reason)
