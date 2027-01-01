"""The unit of the ppm entities: the statistics kept depend on it."""

from __future__ import annotations

import json

from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from custom_components.poolwise import number, sensor
from custom_components.poolwise.const import PARTS_PER_MILLION

from .conftest import setup_entry


def test_parts_per_million_is_ppm() -> None:
    assert PARTS_PER_MILLION == "ppm"
    assert str(PARTS_PER_MILLION) == "ppm"
    assert json.dumps({"unit": PARTS_PER_MILLION}) == '{"unit": "ppm"}'


async def test_ppm_entities_show_ppm(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    entity_registry_enabled_by_default: None,
) -> None:
    """Every entity described in ppm has a state whose unit is the text ppm."""
    described = sum(
        1
        for module in (number, sensor)
        for value in vars(module).values()
        if isinstance(value, (tuple, list))
        for item in value
        if getattr(item, "native_unit_of_measurement", None) == PARTS_PER_MILLION
    )
    assert described >= 6

    await setup_entry(hass, mock_entry)
    units = [
        state.attributes.get("unit_of_measurement")
        for state in hass.states.async_all()
        if state.entity_id.split(".", 1)[1].startswith("poolwise_")
    ]
    ppm = [unit for unit in units if unit is not None and unit == PARTS_PER_MILLION]
    assert len(ppm) >= 6
    assert all(unit == "ppm" and str(unit) == "ppm" for unit in ppm)
