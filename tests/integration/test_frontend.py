"""The cards: bundle served, Lovelace resource and websocket commands."""

from __future__ import annotations

from http import HTTPStatus
import json
from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import (
    ClientSessionGenerator,
    WebSocketGenerator,
)

from custom_components.poolwise import frontend
from custom_components.poolwise.const import (
    CONF_ACID_COUNTER,
    CONF_ACID_DOSE_ACTION,
    CONF_ACID_PUMP_STATE,
    CONF_ACID_STOP_ACTION,
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_PLAN_SENSOR,
    DOMAIN,
)

from .conftest import (
    ACID_PUMP,
    CHLORINE_PUMP,
    ORP,
    PH,
    PUMP,
    SOURCES,
    WATER,
    set_sources,
    setup_entry,
)

ROOT = Path(__file__).parents[2]
CARD_KEYS = {
    "water_temperature",
    "filtration_status",
    "filtration_deadline",
    "explanation",
    "boost_end",
    "ph",
    "orp",
    "pump_running",
    "guaranteed_hours",
    "maximum_hours",
    "filtered_hours_today",
    "boost",
    "cancel_boost",
    "boost_duration",
    "model_confidence",
    "acid_suggested_dose",
    "acid_dose",
    "chlorine_dose",
    "air_temperature",
    "uv_index",
    *(
        f"{product}_{key}"
        for product in ("acid", "chlorine")
        for key in (
            "status",
            "remaining",
            "remaining_percent",
            "days_remaining",
            "dosed_today",
            "consumed",
        )
    ),
    *(
        f"{probe}_{key}"
        for probe in ("ph", "orp")
        for key in ("confidence", "calibration_due")
    ),
}


def _resources(hass: HomeAssistant) -> list[str]:
    return [item["url"] for item in hass.data["lovelace"].resources.async_items()]


def test_bundle_is_committed_and_defines_both_cards() -> None:
    bundle = frontend.BUNDLE.read_text()
    for element in (
        "poolwise-card",
        "poolwise-chart-card",
        "poolwise-card-editor",
        "poolwise-chart-card-editor",
    ):
        assert f'"{element}"' in bundle
    # Nothing is loaded from elsewhere.
    assert "import(" not in bundle
    assert "cdn" not in bundle.lower()
    assert "unpkg" not in bundle


def test_bundle_parses_on_old_browsers() -> None:
    """No ES2021 operators: Chromium older than 85 rejects the whole file."""
    bundle = frontend.BUNDLE.read_text()
    for operator in ("??=", "||=", "&&="):
        assert operator not in bundle


def test_cards_name_the_states_like_the_integration() -> None:
    """The cards carry the state names for when they speak another language."""
    bundle = frontend.BUNDLE.read_text()
    for language in ("en", "es"):
        path = ROOT / "custom_components" / DOMAIN / "translations"
        texts = json.loads((path / f"{language}.json").read_text())["entity"]["sensor"]
        for key in ("filtration_status", "acid_status", "chlorine_status"):
            for state, name in texts[key]["state"].items():
                assert f'{state}:"{name}"' in bundle, (language, key, state)


def test_cards_have_the_texts_of_a_reading_without_flow() -> None:
    bundle = frontend.BUNDLE.read_text()
    for text in ("no flow", "sin caudal", "valid in {minutes} min", "hace {hours} h"):
        assert text in bundle


def test_frontend_version_follows_the_manifest() -> None:
    manifest = json.loads(
        (ROOT / "custom_components" / DOMAIN / "manifest.json").read_text()
    )
    package = json.loads((ROOT / "frontend" / "package.json").read_text())
    assert package["version"] == manifest["version"]


async def test_bundle_is_served(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
) -> None:
    set_sources(hass)
    await setup_entry(hass, mock_entry)
    client = await hass_client()
    response = await client.get(frontend.CARD_URL)
    assert response.status == HTTPStatus.OK
    assert "javascript" in response.headers["Content-Type"]
    assert "poolwise-card" in await response.text()


async def test_lovelace_resource_is_added_once_and_removed_with_the_entry(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    assert await async_setup_component(hass, "lovelace", {})
    resources = hass.data["lovelace"].resources
    await resources.async_create_item(
        {"res_type": "module", "url": "/local/other-card.js"}
    )
    set_sources(hass)
    await setup_entry(hass, mock_entry)

    urls = _resources(hass)
    assert len(urls) == 2
    ours = next(url for url in urls if url.startswith(frontend.CARD_URL))
    assert ours == hass.data[frontend.DATA_FRONTEND]
    assert ours.startswith("/poolwise/poolwise-card.js?v=")

    # A reload does not add it again.
    assert await hass.config_entries.async_reload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert _resources(hass) == urls

    # A second entry shares the resource, and removing one keeps it.
    second = MockConfigEntry(
        domain=DOMAIN,
        title="Spa",
        data={"name": "Spa"},
        options=dict(mock_entry.options),
    )
    await setup_entry(hass, second)
    assert _resources(hass) == urls
    assert await hass.config_entries.async_remove(second.entry_id)
    await hass.async_block_till_done()
    assert _resources(hass) == urls

    # The last entry takes the resource with it; the others stay.
    assert await hass.config_entries.async_remove(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert _resources(hass) == ["/local/other-card.js"]


async def test_resource_of_an_older_bundle_is_updated(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    assert await async_setup_component(hass, "lovelace", {})
    resources = hass.data["lovelace"].resources
    for tag in ("old1", "old2"):
        await resources.async_create_item(
            {"res_type": "module", "url": f"{frontend.CARD_URL}?v={tag}"}
        )
    set_sources(hass)
    await setup_entry(hass, mock_entry)
    assert _resources(hass) == [hass.data[frontend.DATA_FRONTEND]]


async def test_setup_works_without_lovelace(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    set_sources(hass)
    await setup_entry(hass, mock_entry)
    assert "lovelace" not in hass.data
    assert await hass.config_entries.async_remove(mock_entry.entry_id)


async def test_websocket_entries_and_config(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    entity_registry_enabled_by_default: None,
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Pool",
        data={"name": "Pool"},
        options={
            **SOURCES,
            CONF_AIR_TEMPERATURE_SENSOR: "sensor.outdoor_temperature",
            CONF_PLAN_SENSOR: "sensor.solarsplit_pool_pump_plan",
        },
    )
    set_sources(hass)
    await setup_entry(hass, entry)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "poolwise/entries"})
    assert (await client.receive_json())["result"] == [
        {"entry_id": entry.entry_id, "title": "Pool"}
    ]

    await client.send_json_auto_id({"type": "poolwise/config"})
    config = (await client.receive_json())["result"]
    assert config["entry_id"] == entry.entry_id
    assert config["title"] == "Pool"
    assert config["version"]
    entities = config["entities"]
    # Every entity the cards read is there, under its key.
    assert set(entities) >= CARD_KEYS
    assert entities["ph"] == "sensor.poolwise_ph"
    assert entities["boost"] == "button.poolwise_boost"
    assert entities["pump_running"] == "binary_sensor.poolwise_pump_running"
    assert entities["filtration_mode"] == "select.poolwise_filtration_mode"
    for entity_id in entities.values():
        assert hass.states.get(entity_id) is not None
    assert config["sources"] == {
        "pump": PUMP,
        "pump_running": PUMP,
        "air_temperature": "sensor.outdoor_temperature",
        "plan": "sensor.solarsplit_pool_pump_plan",
        "acid_pump_state": ACID_PUMP,
        "chlorine_pump_state": CHLORINE_PUMP,
        "ph": PH,
        "orp": ORP,
        "water_temperature": WATER,
        "weather": None,
    }
    assert config["settings"]["dosing"] == {
        "acid": {"pump": True, "bottle": True},
        "chlorine": {"pump": True, "bottle": True},
    }
    assert config["settings"]["ph"] == {
        "setpoint": 7.4,
        "band_low": 7.2,
        "band_high": 7.6,
        "alarm_low": 6.8,
        "alarm_high": 8.0,
        "valid_min": 6.0,
        "valid_max": 9.0,
    }
    assert config["settings"]["orp"]["setpoint"] == 700
    assert config["settings"]["orp"]["band_low"] == 650
    assert config["settings"]["day_start"] == "00:00:00"
    assert config["settings"]["deadline"] == "17:00:00"
    assert config["settings"]["min_flow_minutes"] == 15
    assert config["settings"]["temperature_min_run"] == 10

    await client.send_json_auto_id(
        {"type": "poolwise/config", "entry_id": entry.entry_id}
    )
    assert (await client.receive_json())["result"]["entry_id"] == entry.entry_id
    await client.send_json_auto_id({"type": "poolwise/config", "entry_id": "nope"})
    assert (await client.receive_json())["success"] is False

    # A renamed entity is found under its key all the same.

    er.async_get(hass).async_update_entity(
        "sensor.poolwise_ph", new_entity_id="sensor.pool_ph_valid"
    )
    await hass.async_block_till_done()
    await client.send_json_auto_id({"type": "poolwise/config"})
    config = (await client.receive_json())["result"]
    assert config["entities"]["ph"] == "sensor.pool_ph_valid"

    # Nothing loaded: no entries and no config.
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    await client.send_json_auto_id({"type": "poolwise/entries"})
    assert (await client.receive_json())["result"] == []
    await client.send_json_auto_id({"type": "poolwise/config"})
    response = await client.receive_json()
    assert response["success"] is False
    assert response["error"]["code"] == "not_found"


async def test_websocket_doses_and_products_without_a_pump(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """Acid by hand, chlorine with a pump: what the cards are told."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Pool",
        data={"name": "Pool"},
        options={
            **SOURCES,
            CONF_ACID_COUNTER: None,
            CONF_ACID_PUMP_STATE: None,
            CONF_ACID_DOSE_ACTION: None,
            CONF_ACID_STOP_ACTION: None,
        },
    )
    set_sources(hass)
    await setup_entry(hass, entry)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "poolwise/config"})
    config = (await client.receive_json())["result"]
    assert config["settings"]["dosing"] == {
        "acid": {"pump": False, "bottle": False},
        "chlorine": {"pump": True, "bottle": True},
    }
    assert "acid_status" not in config["entities"]
    assert "acid_remaining" not in config["entities"]
    assert "acid_suggested_dose" in config["entities"]
    assert "chlorine_status" in config["entities"]

    await client.send_json_auto_id({"type": "poolwise/doses"})
    assert (await client.receive_json())["result"] == []
    await hass.services.async_call(
        DOMAIN, "log_manual_dose", {"product": "acid", "volume": 600}, blocking=True
    )
    await client.send_json_auto_id({"type": "poolwise/doses"})
    doses = (await client.receive_json())["result"]
    assert len(doses) == 1
    assert doses[0]["product"] == "acid"
    assert doses[0]["volume_ml"] == 600
    assert doses[0]["origin"] == "manual_log"
    # Outside the period asked for there is nothing.
    await client.send_json_auto_id(
        {"type": "poolwise/doses", "end": "2000-01-01T00:00:00+00:00"}
    )
    assert (await client.receive_json())["result"] == []
