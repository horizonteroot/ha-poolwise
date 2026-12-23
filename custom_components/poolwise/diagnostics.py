"""Diagnostics of PoolWise."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .const import (
    CONF_AEMET_API_KEY,
    CONF_AEMET_ZONE,
    CONF_NOTIFY_SERVICE,
    PRODUCTS,
)
from .coordinator import PoolWiseConfigEntry

# The notify action can carry the name of a person's phone.
# The warning zone tells where the pool is.
REDACTED_KEYS = {CONF_NOTIFY_SERVICE, CONF_AEMET_API_KEY, CONF_AEMET_ZONE}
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
        "flow_rates": {p: coordinator.flow_rates[p].as_dict() for p in PRODUCTS},
        "pool": {
            "geometry": coordinator.geometry.inputs(),
            "water_surface": coordinator.geometry.water_surface,
            "calculated_volume": coordinator.geometry.calculated_volume,
            "volume": coordinator.pool_volume()[0],
            "volume_source": coordinator.pool_volume()[1],
            "learned_volume": {
                **coordinator.learned_volume.as_dict(),
                "value": coordinator.learned_volume.value,
                "confidence": coordinator.learned_volume.confidence,
            },
            "suggested_acid": coordinator.suggested_acid(),
            "suggested_chlorine": coordinator.suggested_chlorine(),
        },
        "dose_learning": {
            **coordinator.learning.as_dict(),
            "acid": coordinator.learning.acid_attributes(),
            "chlorine": coordinator.learning.chlorine_attributes(),
        },
        "environment": {
            "values": {
                name: {
                    "value": resolved.value,
                    "source": resolved.source,
                    "entity": resolved.entity,
                }
                for name, resolved in coordinator.environment.values.items()
            },
            "irradiation_today": coordinator.environment.irradiation_today,
            "forecast": coordinator.environment.forecast,
            "mode": coordinator.smart.environment_mode,
        },
        "boost": coordinator.boost.as_dict(),
        "dosing": {
            **coordinator.dosing.as_dict(),
            "statuses": dict(coordinator.dosing.statuses),
            "proposals": dict(coordinator.dosing.proposals),
            "unconfirmed_stops": dict(coordinator.dosing.unconfirmed),
            "stops_in_progress": dict(coordinator.dosing.stopping),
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
        "hours": {
            **coordinator.hours.as_dict(),
            **coordinator.hours.attributes(),
            "weather_sources": coordinator.environment.sources(),
        },
        "cost": coordinator.cost.diagnostics(),
        "tasks": coordinator.tasks.as_dict(),
        "calibration_assistant": coordinator.calibration.attributes(),
        "weather_episodes": coordinator.episodes.diagnostics(),
        "suction": coordinator.suction.diagnostics(),
        "cleaning": {
            **coordinator.cleaning.attributes(),
            "state": coordinator.cleaning.state,
            "history": list(coordinator.cleaning.history),
        },
        "explanation": coordinator.explanation,
    }
