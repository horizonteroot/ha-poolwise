"""Diagnostics of PoolWise."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .const import CONF_NOTIFY_SERVICE, PRODUCTS
from .coordinator import PoolWiseConfigEntry

# The notify action can carry the name of a person's phone.
REDACTED_KEYS = {CONF_NOTIFY_SERVICE}
REDACTED = "**REDACTED**"


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: PoolWiseConfigEntry
) -> dict[str, Any]:
    """Return the configuration and the state of the models."""
    coordinator = entry.runtime_data
    options = {
        key: (REDACTED if key in REDACTED_KEYS and value else value)
        for key, value in coordinator.options.items()
    }
    return {
        "version": coordinator.sw_version,
        "options": options,
        "settings": dict(coordinator.live),
        "pump": {
            "running": coordinator.pump_running,
            "running_since": (
                coordinator.pump_running_since.isoformat()
                if coordinator.pump_running_since
                else None
            ),
        },
        "water": coordinator.water.as_dict(),
        "target": coordinator.target.as_dict(),
        "runtime": coordinator.runtime.as_dict(),
        "bottles": {p: coordinator.bottles[p].as_dict() for p in PRODUCTS},
        "boost": coordinator.boost.as_dict(),
        "dosing": {
            **coordinator.dosing.as_dict(),
            "statuses": dict(coordinator.dosing.statuses),
            "proposals": dict(coordinator.dosing.proposals),
            "unconfirmed_stops": dict(coordinator.dosing.unconfirmed),
        },
        "urgency": list(coordinator.urgency_reasons),
        "probes": {
            **coordinator.probes.as_dict(),
            "confidence": coordinator.probes.confidences(),
        },
        "smart": {
            **coordinator.smart.as_dict(),
            "mode": coordinator.smart.mode,
            "levels": coordinator.smart.model.levels(),
            "water_forecast": coordinator.smart.water_forecast(),
        },
        "explanation": coordinator.explanation,
    }
