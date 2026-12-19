"""Every user-facing text is translated, the same way in the three files."""

from __future__ import annotations

import json
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poolwise.config_flow import FIELDS, OPTIONS_STEPS
from custom_components.poolwise.const import (
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_PUMP_FLOW,
    DOMAIN,
)
from custom_components.poolwise.messages import MESSAGES
from tools.build_translations import CONFIG_STEPS, FILES, FOLDER, build, render

from .conftest import POOL, set_sources, setup_entry


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """A whole installation, so that every entity is created."""
    return {
        **entry_options,
        **POOL,
        CONF_PUMP_FLOW: 12.0,
        CONF_AIR_TEMPERATURE_SENSOR: "sensor.outdoor_temperature",
    }


def _keys(data: Any, prefix: str = "") -> set[str]:
    if not isinstance(data, dict):
        return {prefix}
    keys: set[str] = set()
    for key, value in data.items():
        keys |= _keys(value, f"{prefix}/{key}")
    return keys


def _values(data: Any) -> list[str]:
    if not isinstance(data, dict):
        return [data]
    return [text for value in data.values() for text in _values(value)]


def test_files_are_up_to_date() -> None:
    """Run ``python -m tools.build_translations`` after changing the texts."""
    for path, language in FILES.items():
        assert path.read_text(encoding="utf-8") == render(language), path.name


def test_both_languages_have_the_same_keys() -> None:
    assert _keys(build("en")) == _keys(build("es"))


def test_no_text_is_empty() -> None:
    for language in ("en", "es"):
        assert all(text.strip() for text in _values(build(language)))


def test_every_field_has_a_label_and_a_help() -> None:
    used = {
        key
        for steps in (CONFIG_STEPS, OPTIONS_STEPS)
        for keys in steps.values()
        for key in keys
    }
    assert used == set(FIELDS)
    for language in ("en", "es"):
        texts = build(language)
        for flow, flow_steps in (("config", CONFIG_STEPS), ("options", OPTIONS_STEPS)):
            for step, keys in flow_steps.items():
                data = texts[flow]["step"][step]
                assert set(data["data"]) == set(keys), step
                assert set(data["data_description"]) == set(keys), step


def test_messages_have_the_same_keys_and_placeholders() -> None:
    import string

    def fields(template: str) -> set[str]:
        return {name for _, name, _, _ in string.Formatter().parse(template) if name}

    assert set(MESSAGES["en"]) == set(MESSAGES["es"])
    for key, template in MESSAGES["en"].items():
        assert fields(template) == fields(MESSAGES["es"][key]), key


def test_icons_exist_for_known_entities() -> None:
    icons = json.loads((FOLDER / "icons.json").read_text(encoding="utf-8"))
    names = build("en")["entity"]
    for platform, entities in icons["entity"].items():
        assert set(entities) <= set(names[platform]), platform
    assert set(icons["services"]) == set(build("en")["services"])


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_every_entity_has_a_translated_name(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    set_sources(hass)
    # Entities that only exist with their option set.
    mock_entry = MockConfigEntry(
        domain=mock_entry.domain,
        title=mock_entry.title,
        version=mock_entry.version,
        minor_version=mock_entry.minor_version,
        data=dict(mock_entry.data),
        options={
            **mock_entry.options,
            "pump_power_sensor": "sensor.pool_pump_power",
            "frost_protection": True,
        },
    )
    await setup_entry(hass, mock_entry)
    names = build("en")["entity"]
    registry = er.async_get(hass)
    entries = er.async_entries_for_config_entry(registry, mock_entry.entry_id)
    assert entries
    for entity in entries:
        assert entity.platform == DOMAIN
        assert entity.translation_key in names[entity.domain], entity.entity_id
        assert entity.entity_id == f"{entity.domain}.poolwise_{entity.translation_key}"
        state = hass.states.get(entity.entity_id)
        assert state is not None
        options = state.attributes.get("options")
        if options:
            translated = names[entity.domain][entity.translation_key]["state"]
            assert set(options) == set(translated), entity.entity_id
    created = {(e.domain, e.translation_key) for e in entries}
    declared = {(p, k) for p, keys in names.items() for k in keys}
    assert created == declared
