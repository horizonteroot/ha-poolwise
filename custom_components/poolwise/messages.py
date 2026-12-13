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
    },
}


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
    if decimals and formatted.endswith("0" * decimals):
        formatted = formatted[: -decimals - 1]
    return formatted.replace(".", ",") if language(hass) == "es" else formatted
