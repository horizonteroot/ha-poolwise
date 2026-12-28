"""Websocket commands for the PoolWise cards.

- ``poolwise/entries``: the loaded entries, for the entry selector of the
  card editors;
- ``poolwise/config``: what a card needs to draw one pool: its entities by
  key, the source entities worth showing (the raw probes among them, which
  the card shows greyed out while there is no validated reading), the bands of
  pH and ORP and how long the pump must run before a reading is valid;
- ``poolwise/doses``: the doses of a period (volume, origin, response), for
  the marks of the chart card;
- ``poolwise/kit_photo/upload``, ``.../locate``, ``.../analyze`` and
  ``.../discard``: a photo
  of the test kit taken with the card, read where the user marks the tubes
  and the strips, and deleted when it is logged or discarded.
"""

from __future__ import annotations

import base64
import binascii
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .const import (
    CONF_ACID_PUMP_STATE,
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_CHLORINE_PUMP_STATE,
    CONF_MIN_FLOW_MINUTES,
    CONF_ORP_ALARM_HIGH,
    CONF_ORP_ALARM_LOW,
    CONF_ORP_BAND_HIGH,
    CONF_ORP_BAND_LOW,
    CONF_ORP_SENSOR,
    CONF_ORP_SETPOINT,
    CONF_ORP_VALID_MAX,
    CONF_ORP_VALID_MIN,
    CONF_PH_ALARM_HIGH,
    CONF_PH_ALARM_LOW,
    CONF_PH_BAND_HIGH,
    CONF_PH_BAND_LOW,
    CONF_PH_SENSOR,
    CONF_PH_SETPOINT,
    CONF_PH_VALID_MAX,
    CONF_PH_VALID_MIN,
    CONF_PLAN_SENSOR,
    CONF_PRIME_MAX_MINUTES,
    CONF_PRIME_VOLUME,
    CONF_PUMP_SWITCH,
    CONF_TEMPERATURE_MIN_RUN,
    CONF_WATER_TEMPERATURE_SENSOR,
    CONF_WEATHER_ENTITY,
    DOMAIN,
    PRODUCTS,
)
from .coordinator import PoolWiseConfigEntry

PROBE_SETTINGS = {
    "ph": {
        "setpoint": CONF_PH_SETPOINT,
        "band_low": CONF_PH_BAND_LOW,
        "band_high": CONF_PH_BAND_HIGH,
        "alarm_low": CONF_PH_ALARM_LOW,
        "alarm_high": CONF_PH_ALARM_HIGH,
        "valid_min": CONF_PH_VALID_MIN,
        "valid_max": CONF_PH_VALID_MAX,
    },
    "orp": {
        "setpoint": CONF_ORP_SETPOINT,
        "band_low": CONF_ORP_BAND_LOW,
        "band_high": CONF_ORP_BAND_HIGH,
        "alarm_low": CONF_ORP_ALARM_LOW,
        "alarm_high": CONF_ORP_ALARM_HIGH,
        "valid_min": CONF_ORP_VALID_MIN,
        "valid_max": CONF_ORP_VALID_MAX,
    },
}


def _loaded_entries(hass: HomeAssistant) -> list[PoolWiseConfigEntry]:
    return [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ]


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """Register the commands."""
    websocket_api.async_register_command(hass, ws_entries)
    websocket_api.async_register_command(hass, ws_config)
    websocket_api.async_register_command(hass, ws_doses)
    websocket_api.async_register_command(hass, ws_kit_photo_upload)
    websocket_api.async_register_command(hass, ws_kit_photo_analyze)
    websocket_api.async_register_command(hass, ws_kit_photo_locate)
    websocket_api.async_register_command(hass, ws_kit_photo_discard)


@websocket_api.websocket_command({vol.Required("type"): "poolwise/entries"})
@callback
def ws_entries(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """List the loaded entries."""
    connection.send_result(
        msg["id"],
        [
            {"entry_id": entry.entry_id, "title": entry.title}
            for entry in _loaded_entries(hass)
        ],
    )


def entry_config(hass: HomeAssistant, entry: PoolWiseConfigEntry) -> dict[str, Any]:
    """What a card needs to know about one pool."""
    coordinator = entry.runtime_data
    options = coordinator.options
    prefix = f"{entry.entry_id}_"
    registry = er.async_get(hass)
    entities = {
        item.unique_id.removeprefix(prefix): item.entity_id
        for item in er.async_entries_for_config_entry(registry, entry.entry_id)
        if item.unique_id.startswith(prefix) and item.disabled_by is None
    }
    return {
        "entry_id": entry.entry_id,
        "title": entry.title,
        "version": coordinator.sw_version,
        "entities": entities,
        "sources": {
            "pump": options.get(CONF_PUMP_SWITCH),
            "pump_running": coordinator.pump_running_entity,
            "air_temperature": options.get(CONF_AIR_TEMPERATURE_SENSOR),
            "plan": options.get(CONF_PLAN_SENSOR),
            "acid_pump_state": options.get(CONF_ACID_PUMP_STATE),
            "chlorine_pump_state": options.get(CONF_CHLORINE_PUMP_STATE),
            # The raw probes, before PoolWise validates them.
            "ph": options.get(CONF_PH_SENSOR),
            "orp": options.get(CONF_ORP_SENSOR),
            "water_temperature": options.get(CONF_WATER_TEMPERATURE_SENSOR),
            "weather": options.get(CONF_WEATHER_ENTITY),
        },
        "settings": {
            **{
                probe: {name: float(options[key]) for name, key in keys.items()}
                for probe, keys in PROBE_SETTINGS.items()
            },
            "day_start": coordinator.day_start.isoformat(),
            "deadline": coordinator.deadline_time.isoformat(),
            # Minutes of pump before a reading counts as valid.
            "min_flow_minutes": float(options[CONF_MIN_FLOW_MINUTES]),
            "temperature_min_run": float(options[CONF_TEMPERATURE_MIN_RUN]),
            # What each product has: a dosing pump, a bottle that is followed.
            "dosing": {
                product: {
                    "pump": coordinator.dosing.has_pump(product),
                    "bottle": coordinator.dosing.has_bottle(product),
                }
                for product in PRODUCTS
            },
            # Priming a peristaltic pump: what a run moves, and for how long.
            "prime": {
                "volume_ml": float(options[CONF_PRIME_VOLUME]),
                "max_minutes": float(options[CONF_PRIME_MAX_MINUTES]),
            },
        },
        # The test kit can be read from a photo, and with an AI task as well.
        "kit_photo": {"ai": coordinator.kit_photo.ai_entity is not None},
    }


@websocket_api.websocket_command(
    {vol.Required("type"): "poolwise/config", vol.Optional("entry_id"): str}
)
@callback
def ws_config(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Entities and settings of one entry (the first one by default)."""
    entries = _loaded_entries(hass)
    entry_id = msg.get("entry_id")
    entry = next(
        (e for e in entries if entry_id in (None, e.entry_id)),
        None,
    )
    if entry is None:
        connection.send_error(
            msg["id"], websocket_api.ERR_NOT_FOUND, "PoolWise entry not found"
        )
        return
    connection.send_result(msg["id"], entry_config(hass, entry))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "poolwise/doses",
        vol.Optional("entry_id"): str,
        vol.Optional("start"): str,
        vol.Optional("end"): str,
    }
)
@callback
def ws_doses(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Doses that started in a period, the oldest first."""
    entries = _loaded_entries(hass)
    entry_id = msg.get("entry_id")
    entry = next((e for e in entries if entry_id in (None, e.entry_id)), None)
    if entry is None:
        connection.send_error(
            msg["id"], websocket_api.ERR_NOT_FOUND, "PoolWise entry not found"
        )
        return
    start = dt_util.parse_datetime(msg.get("start") or "")
    end = dt_util.parse_datetime(msg.get("end") or "")
    doses = []
    for dose in entry.runtime_data.dosing.controller.doses:
        started = dt_util.parse_datetime(dose["started_at"])
        if started is None:
            continue
        if (start and started < start) or (end and started > end):
            continue
        doses.append(dose)
    connection.send_result(msg["id"], sorted(doses, key=lambda d: d["started_at"]))


def _entry(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> PoolWiseConfigEntry | None:
    """The entry a command is for (the first one by default); None: answered."""
    entry_id = msg.get("entry_id")
    entry = next(
        (e for e in _loaded_entries(hass) if entry_id in (None, e.entry_id)), None
    )
    if entry is None:
        connection.send_error(
            msg["id"], websocket_api.ERR_NOT_FOUND, "PoolWise entry not found"
        )
    return entry


def _send_failure(
    connection: websocket_api.ActiveConnection, msg: dict[str, Any], err: Exception
) -> None:
    """Answer with what went wrong, as a key the card has a text for."""
    code = getattr(err, "translation_key", None) or websocket_api.ERR_UNKNOWN_ERROR
    connection.send_error(msg["id"], code, str(err) or code)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "poolwise/kit_photo/upload",
        vol.Optional("entry_id"): str,
        # The image file in base64 (a data URL is fine too).
        vol.Required("image"): str,
        # A cut-out around the kit, from the file the photo before came
        # from: the part of the whole photo it is (left, top, right and
        # bottom, as fractions) and the photo it takes the place of.
        vol.Optional("frame"): vol.All([vol.Coerce(float)], vol.Length(min=4, max=4)),
        vol.Optional("replaces"): str,
    }
)
@websocket_api.async_response
async def ws_kit_photo_upload(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Take a photo of the kit in; answers with the kit and the marks to propose."""
    entry = _entry(hass, connection, msg)
    if entry is None:
        return
    encoded = msg["image"]
    if encoded.startswith("data:"):
        encoded = encoded.partition(",")[2]
    try:
        data = base64.b64decode(encoded, validate=True)
    except binascii.Error, ValueError:
        connection.send_error(msg["id"], "kit_photo_invalid", "Not a base64 image")
        return
    manager = entry.runtime_data.kit_photo
    try:
        photo = await manager.async_add(data, msg.get("frame"), msg.get("replaces"))
    except HomeAssistantError as err:
        _send_failure(connection, msg, err)
        return
    connection.send_result(msg["id"], manager.describe(photo))


POINT = vol.All([vol.Coerce(float)], vol.Length(min=2, max=2))
POSITIONS = {str: {vol.Required("tube"): POINT, vol.Required("strips"): [POINT]}}


@websocket_api.websocket_command(
    {
        vol.Required("type"): "poolwise/kit_photo/analyze",
        vol.Optional("entry_id"): str,
        vol.Required("photo_id"): str,
        # Centre of each tube and of each of its strips, as fractions of
        # the photo; left out, the marks of the last photo.
        vol.Optional("positions"): POSITIONS,
        # The user has checked these marks on this photo.
        vol.Optional("confirmed", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_kit_photo_analyze(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Read a photo of the kit where the marks are."""
    entry = _entry(hass, connection, msg)
    if entry is None:
        return
    try:
        result = await entry.runtime_data.kit_photo.async_analyze(
            msg["photo_id"], msg.get("positions"), msg["confirmed"]
        )
    except HomeAssistantError as err:
        _send_failure(connection, msg, err)
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "poolwise/kit_photo/locate",
        vol.Optional("entry_id"): str,
        vol.Required("photo_id"): str,
        # Forget first what was learned about this kit.
        vol.Optional("reset_geometry", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_kit_photo_locate(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Look for the kit in a photo again; answers as the upload does."""
    entry = _entry(hass, connection, msg)
    if entry is None:
        return
    manager = entry.runtime_data.kit_photo
    try:
        if msg["reset_geometry"]:
            manager.async_reset_geometry()
        photo = await manager.async_locate(msg["photo_id"])
    except HomeAssistantError as err:
        _send_failure(connection, msg, err)
        return
    connection.send_result(msg["id"], manager.describe(photo))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "poolwise/kit_photo/discard",
        vol.Optional("entry_id"): str,
        vol.Required("photo_id"): str,
    }
)
@callback
def ws_kit_photo_discard(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """A photo is done with (logged or not): it is deleted."""
    entry = _entry(hass, connection, msg)
    if entry is None:
        return
    entry.runtime_data.kit_photo.async_finish(msg["photo_id"])
    connection.send_result(msg["id"], None)
