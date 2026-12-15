"""Geometry and volume of the pool, the suggested acid dose and the learned volume."""

from __future__ import annotations

from datetime import UTC, datetime
import logging
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poolwise.const import (
    CONF_ACID_CONCENTRATION,
    CONF_ACID_TYPE,
    CONF_IRRADIANCE_SENSOR,
    CONF_POOL_DEPTH_MAX,
    CONF_POOL_DEPTH_MIN,
    CONF_POOL_DIAMETER,
    CONF_POOL_LENGTH,
    CONF_POOL_PROFILE,
    CONF_POOL_SHALLOW_PERCENT,
    CONF_POOL_SHAPE,
    CONF_POOL_VOLUME,
    CONF_POOL_WIDTH,
    CONF_PUMP_FLOW,
    CONF_UV_SENSOR,
    CONFIG_ENTRY_MINOR_VERSION,
    DEFAULT_PARAMETERS,
    DOMAIN,
    ISSUE_GEOMETRY,
    ISSUE_LEARNED_VOLUME,
)
from custom_components.poolwise.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.poolwise.model.acid import AcidProduct, dose_for
from custom_components.poolwise.repairs import async_create_fix_flow

from .conftest import (
    POOL,
    SOURCES,
    WATER,
    FakeDoser,
    run,
    set_mode,
    set_sources,
    setup_entry,
)

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _entry(options: dict[str, Any]) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Pool",
        minor_version=CONFIG_ENTRY_MINOR_VERSION,
        data={"name": "Pool"},
        options={**DEFAULT_PARAMETERS, **SOURCES, **options},
    )


async def _options_step(
    hass: HomeAssistant, entry: MockConfigEntry, step: str, **values: Any
) -> dict[str, Any]:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": step}
    )
    assert result["step_id"] == step
    return await hass.config_entries.options.async_configure(result["flow_id"], values)


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_sensors_of_the_example_pool(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on")
    entry = _entry({**POOL, CONF_PUMP_FLOW: 12.0})
    await setup_entry(hass, entry)
    await run(hass, freezer, 2, ph=7.4, orp=700)

    volume = _sensor(hass, "pool_volume")
    assert float(volume.state) == pytest.approx(43.0, abs=2.0)
    assert volume.attributes["unit_of_measurement"] == "m³"
    assert volume.attributes["source"] == "calculated"
    assert volume.attributes["calculated"] == pytest.approx(43.9, abs=0.1)
    assert volume.attributes["manual"] is None
    assert volume.attributes["inputs"]["length"] == 8.0
    assert volume.attributes["inputs"]["steps_radius"] == 1.25
    assert float(_sensor(hass, "water_surface").state) == pytest.approx(34.45)
    assert float(_sensor(hass, "mean_depth").state) == pytest.approx(1.27, abs=0.01)
    # 43.9 m3 at 12 m3/h.
    assert float(_sensor(hass, "turnover_time").state) == pytest.approx(3.66, abs=0.01)
    turnovers = _sensor(hass, "turnovers_today")
    guaranteed = float(_sensor(hass, "guaranteed_hours").state)
    assert float(turnovers.state) == pytest.approx(guaranteed / 3.656, abs=0.01)
    assert turnovers.attributes["pump_flow"] == 12.0
    assert not ir.async_get(hass).issues

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["pool"]["volume_source"] == "calculated"
    assert diagnostics["pool"]["geometry"]["length"] == 8.0
    assert diagnostics["pool"]["learned_volume"]["samples"] == []
    assert diagnostics["environment"]["values"]["air_temperature"]["value"] is None
    assert set(diagnostics["flow_rates"]) == {"acid", "chlorine"}


async def test_without_a_flow_there_are_no_turnover_sensors(
    hass: HomeAssistant,
) -> None:
    set_sources(hass)
    await setup_entry(hass, _entry(POOL))
    assert _sensor(hass, "pool_volume") is not None
    assert _sensor(hass, "turnover_time") is None
    assert _sensor(hass, "turnovers_today") is None


async def test_volume_by_hand_wins(hass: HomeAssistant) -> None:
    set_sources(hass)
    await setup_entry(hass, _entry({**POOL, CONF_POOL_VOLUME: 47.5}))
    volume = _sensor(hass, "pool_volume")
    assert float(volume.state) == 47.5
    assert volume.attributes["source"] == "manual"
    assert volume.attributes["calculated"] == pytest.approx(43.9, abs=0.1)


async def test_entry_of_an_older_version_keeps_working_and_asks_for_the_pool(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, doser: FakeDoser
) -> None:
    """A 0.6 entry: no geometry in its options, and minor version 1."""
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Pool",
        version=1,
        minor_version=1,
        data={"name": "Pool"},
        options=dict(SOURCES),
    )
    await setup_entry(hass, entry)
    assert entry.minor_version == CONFIG_ENTRY_MINOR_VERSION
    await run(hass, freezer, 20, ph=7.9, orp=700)

    # Everything that worked keeps working.
    assert _sensor(hass, "acid_status").state == "would_dose"
    assert float(_sensor(hass, "ph").state) == 7.9
    # The volume is not known, and neither is the dose that needs it.
    assert _sensor(hass, "pool_volume").state == "unknown"
    assert _sensor(hass, "pool_volume").attributes["source"] is None
    suggested = _sensor(hass, "acid_suggested_dose")
    assert suggested.state == "unknown"
    assert suggested.attributes["reason"] == "no_volume"

    # A repair issue leads to the form of the pool.
    issue_id = f"{ISSUE_GEOMETRY}_{entry.entry_id}"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.is_fixable
    flow = await async_create_fix_flow(hass, issue_id, issue.data)
    flow.hass = hass
    result = await flow.async_step_init()
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "pool"
    result = await flow.async_step_pool({CONF_POOL_SHAPE: "round"})
    assert result["errors"] == {
        CONF_POOL_DIAMETER: "pool_measure_required",
        CONF_POOL_DEPTH_MAX: "pool_depth_required",
    }
    result = await flow.async_step_pool(POOL)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    await run(hass, freezer, 2, ph=7.9, orp=700)
    assert float(_sensor(hass, "pool_volume").state) == pytest.approx(43.87, abs=0.01)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


async def test_migration_moves_a_pyranometer_out_of_the_uv_input(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    set_sources(hass)
    hass.states.async_set(
        "sensor.solar_radiation", "640", {"unit_of_measurement": "W/m²"}
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Pool",
        version=1,
        minor_version=1,
        data={"name": "Pool"},
        options={**SOURCES, CONF_UV_SENSOR: "sensor.solar_radiation"},
    )
    with caplog.at_level(logging.WARNING):
        await setup_entry(hass, entry)
    assert entry.options[CONF_IRRADIANCE_SENSOR] == "sensor.solar_radiation"
    assert entry.options[CONF_UV_SENSOR] is None
    assert "sensor.solar_radiation was set as the UV index" in caplog.text
    # Every other option is kept.
    assert {key: entry.options[key] for key in SOURCES} == SOURCES
    irradiance = _sensor(hass, "irradiance")
    assert float(irradiance.state) == 640
    assert irradiance.attributes["source"] == "sensor"


async def test_migration_keeps_a_real_uv_sensor(hass: HomeAssistant) -> None:
    set_sources(hass)
    hass.states.async_set("sensor.uv_index", "7", {"unit_of_measurement": "UV index"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Pool",
        version=1,
        minor_version=1,
        data={"name": "Pool"},
        options={**SOURCES, CONF_UV_SENSOR: "sensor.uv_index"},
    )
    await setup_entry(hass, entry)
    assert entry.options[CONF_UV_SENSOR] == "sensor.uv_index"
    assert not entry.options.get(CONF_IRRADIANCE_SENSOR)


async def test_pool_step_of_the_options_validates_its_ranges(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    set_sources(hass)
    await setup_entry(hass, mock_entry)
    result = await _options_step(
        hass, mock_entry, "pool", **{CONF_POOL_LENGTH: 8, CONF_POOL_WIDTH: 4}
    )
    assert result["errors"] == {CONF_POOL_SHAPE: "pool_shape_required"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_POOL_SHAPE: "rectangular",
            CONF_POOL_LENGTH: 8,
            CONF_POOL_WIDTH: 4,
            CONF_POOL_DEPTH_MIN: 1.05,
            CONF_POOL_DEPTH_MAX: 1.6,
            CONF_POOL_PROFILE: "flat_slope_flat",
        },
    )
    assert result["errors"] == {CONF_POOL_SHALLOW_PERCENT: "pool_percent_required"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_POOL_SHAPE: "rectangular",
            CONF_POOL_LENGTH: 8,
            CONF_POOL_WIDTH: 4,
            CONF_POOL_DEPTH_MIN: 1.05,
            CONF_POOL_DEPTH_MAX: 1.6,
            CONF_POOL_PROFILE: "flat_slope_flat",
            CONF_POOL_SHALLOW_PERCENT: 40,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    # 40 % flat at 1.05 m and a slope down to 1.6 m over the rest.
    expected = 32 * (0.4 * 1.05 + 0.6 * 1.325)
    assert float(_sensor(hass, "pool_volume").state) == pytest.approx(expected, 0.001)


async def test_suggested_acid_dose_of_the_example_pool(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, doser: FakeDoser
) -> None:
    """43 m3 at pH 8.47 and 13 °C: about 0.8 L of hydrochloric acid at 33 %."""
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="8.47", orp="400", water="13.0")
    entry = _entry({CONF_POOL_VOLUME: 43.0, CONF_ACID_CONCENTRATION: 33.0})
    await setup_entry(hass, entry)
    await run(hass, freezer, 20, ph=8.47, orp=400)

    suggested = _sensor(hass, "acid_suggested_dose")
    assert 700 <= float(suggested.state) <= 900
    assert float(suggested.state) == 800
    attributes = suggested.attributes
    assert attributes["unit_of_measurement"] == "mL"
    assert attributes["ph_from"] == 8.47
    assert attributes["ph_target"] == 7.4
    assert attributes["volume_m3"] == 43.0
    assert attributes["volume_source"] == "manual"
    assert attributes["total_alkalinity"] == 100
    assert attributes["total_alkalinity_assumed"] is True
    assert attributes["cyanuric_acid_assumed"] is True
    assert attributes["add_now"] == 400
    assert attributes["reason"] is None
    assert "half" in attributes["safety_note"]
    # It only informs: nothing was dosed.
    assert doser.calls == []

    # A water test with more alkalinity: more acid, and not assumed any more.
    await hass.services.async_call(
        DOMAIN,
        "reference_reading",
        {"total_alkalinity": 120, "cyanuric_acid": 30},
        blocking=True,
    )
    await run(hass, freezer, 1, ph=8.47, orp=400)
    suggested = _sensor(hass, "acid_suggested_dose")
    expected = dose_for(AcidProduct("hydrochloric", 33.0), 43.0, 8.47, 7.4, 120, 13, 30)
    assert float(suggested.state) == round(expected / 10) * 10
    assert float(suggested.state) > 900
    assert suggested.attributes["total_alkalinity"] == 120
    assert suggested.attributes["total_alkalinity_assumed"] is False
    assert suggested.attributes["total_alkalinity_measured_at"] is not None
    assert suggested.attributes["cyanuric_acid"] == 30
    assert (
        float(hass.states.get("number.poolwise_reference_total_alkalinity").state)
        == 120
    )

    # At or below the setpoint there is nothing to add.
    await run(hass, freezer, 20, ph=7.3, orp=400)
    assert float(_sensor(hass, "acid_suggested_dose").state) == 0


async def test_suggested_dose_of_a_dry_acid_is_in_grams(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="8.0", water="25.0")
    entry = _entry({CONF_POOL_VOLUME: 43.0, CONF_ACID_TYPE: "sodium_bisulfate"})
    await setup_entry(hass, entry)
    await run(hass, freezer, 20, ph=8.0, orp=700)
    suggested = _sensor(hass, "acid_suggested_dose")
    assert suggested.attributes["unit_of_measurement"] == "g"
    assert suggested.attributes["acid_type"] == "sodium_bisulfate"
    expected = dose_for(AcidProduct("sodium_bisulfate"), 43.0, 8.0, 7.4, 100, 25.0)
    assert float(suggested.state) == round(expected / 10) * 10


async def test_suggested_dose_is_unknown_without_a_valid_ph(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    # The pump is stopped: the probe is not in moving water.
    set_sources(hass, pump="off", ph="8.4")
    await setup_entry(hass, _entry({CONF_POOL_VOLUME: 43.0}))
    await run(hass, freezer, 5, ph=8.4, orp=700)
    suggested = _sensor(hass, "acid_suggested_dose")
    assert suggested.state == "unknown"
    assert suggested.attributes["reason"] == "no_ph"
    assert suggested.attributes["volume_m3"] == 43.0


async def _acid_dose_with_response(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    after: float,
) -> None:
    """An automatic dose at pH 7.7 that leaves the pH at ``after``.

    With the volume of the pool known the loop sizes it with the carbonate
    model and gives 60 % of it: 209 of the 348 mL of hydrochloric acid that
    take 43 m3 from 7.7 to 7.4.
    """
    await run(hass, freezer, 16, ph=7.7, orp=700)
    assert doser.doses()[-1] == ("acid_dose", {"my_volume": 209.0, "my_duration": 5})
    await run(hass, freezer, 5, ph=7.7, orp=700)
    await doser.finish("acid", 209)
    await run(hass, freezer, 50, ph=after, orp=700)


async def test_learned_volume_from_a_real_dose_needs_a_measured_alkalinity(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, doser: FakeDoser
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.7", water="24.0")
    entry = _entry({CONF_POOL_VOLUME: 43.0})
    await setup_entry(hass, entry)
    await set_mode(hass, "acid", "auto")
    coordinator = entry.runtime_data

    # With an assumed alkalinity the response says nothing about the volume.
    await _acid_dose_with_response(hass, freezer, doser, 7.62)
    assert coordinator.learned_volume.samples == []
    assert _sensor(hass, "learned_volume").state == "unknown"

    await hass.services.async_call(
        DOMAIN, "reference_reading", {"total_alkalinity": 100}, blocking=True
    )
    hass.states.async_set(WATER, "24.0", {"unit_of_measurement": "°C"})
    await run(hass, freezer, 60, ph=7.7, orp=700)
    freezer.move_to(datetime(2026, 7, 2, 8, 0, tzinfo=UTC))
    await _acid_dose_with_response(hass, freezer, doser, 7.62)
    assert len(coordinator.learned_volume.samples) == 1
    learned = _sensor(hass, "learned_volume")
    assert float(learned.state) == pytest.approx(coordinator.learned_volume.value, 0.01)
    assert learned.attributes["confidence"] == "low"
    assert learned.attributes["samples"] == 1
    # The configured volume stays as it was.
    assert float(_sensor(hass, "pool_volume").state) == 43.0
    assert _sensor(hass, "pool_volume").attributes["source"] == "manual"


def _assessment(volume: float, noise: float = 0.0) -> dict[str, Any]:
    """What an effective 150 mL dose leaves behind in a pool of ``volume`` m3."""
    product = AcidProduct()
    before, low, high = 7.7, 6.5, 7.7
    for _ in range(40):
        after = (low + high) / 2
        if dose_for(product, volume, before, after, 100.0, 24.0) > 150.0:
            low = after
        else:
            high = after
    return {
        "result": "effective",
        "before": before,
        "change": before - after + noise,
        "volume_ml": 150.0,
        "temperature": 24.0,
    }


async def test_learned_volume_never_replaces_the_configured_one_by_itself(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on")
    entry = _entry({CONF_POOL_VOLUME: 43.0})
    await setup_entry(hass, entry)
    coordinator = entry.runtime_data
    await hass.services.async_call(
        DOMAIN, "reference_reading", {"total_alkalinity": 100}, blocking=True
    )
    issue_id = f"{ISSUE_LEARNED_VOLUME}_{entry.entry_id}"
    issues = ir.async_get(hass)

    # No response, or the wrong way: nothing is learned.
    coordinator.on_dose_assessed("acid", {**_assessment(60.0), "result": "no_effect"})
    coordinator.on_dose_assessed("acid", {**_assessment(60.0), "change": -0.05})
    coordinator.on_dose_assessed("chlorine", _assessment(60.0))
    assert coordinator.learned_volume.samples == []

    # The pool answers like one of 60 m3, dose after dose.
    for index in range(10):
        coordinator.on_dose_assessed(
            "acid", _assessment(60.0, noise=0.002 * (index % 3 - 1))
        )
        await run(hass, freezer, 1, ph=7.4, orp=700)
        if index < 6:
            assert issues.async_get_issue(DOMAIN, issue_id) is None
    learned = _sensor(hass, "learned_volume")
    assert float(learned.state) == pytest.approx(60.0, rel=0.05)
    assert learned.attributes["confidence"] == "high"
    assert learned.attributes["samples"] == 10
    assert learned.attributes["deviation_percent"] == pytest.approx(40, abs=3)
    assert learned.attributes["accepted"] is False
    # The volume in use has not moved: the user is asked.
    assert float(_sensor(hass, "pool_volume").state) == 43.0
    issue = issues.async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.translation_placeholders["configured"] == "43.0"
    assert float(issue.translation_placeholders["learned"]) == pytest.approx(
        60, rel=0.05
    )

    # Ignored: it stays as it was and the question goes away.
    flow = await async_create_fix_flow(hass, issue_id, issue.data)
    flow.hass = hass
    result = await flow.async_step_init()
    assert result["step_id"] == "choose"
    assert result["description_placeholders"]["configured"] == "43.0"
    result = await flow.async_step_choose({"action": "ignore"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await run(hass, freezer, 1, ph=7.4, orp=700)
    assert issues.async_get_issue(DOMAIN, issue_id) is None
    assert _sensor(hass, "pool_volume").attributes["source"] == "manual"

    # Accepted: the learned volume is the one in use from now on.
    await coordinator.async_accept_learned_volume(True)
    await run(hass, freezer, 1, ph=7.4, orp=700)
    volume = _sensor(hass, "pool_volume")
    assert float(volume.state) == pytest.approx(60.0, rel=0.05)
    assert volume.attributes["source"] == "learned"
    assert volume.attributes["manual"] == 43.0
    assert _sensor(hass, "learned_volume").attributes["accepted"] is True

    # Resetting what was learned resets it too.
    await hass.services.async_call(DOMAIN, "reset_learning", {}, blocking=True)
    await run(hass, freezer, 1, ph=7.4, orp=700)
    assert coordinator.learned_volume.samples == []
    volume = _sensor(hass, "pool_volume")
    assert float(volume.state) == 43.0
    assert volume.attributes["source"] == "manual"
    assert _sensor(hass, "learned_volume").state == "unknown"
