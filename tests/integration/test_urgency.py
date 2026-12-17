"""Urgency: a correction that does not fit in the filtration hours of the day."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.poolwise.const import (
    CONF_ACID_DAILY_LIMIT,
    CONF_ACID_MAX_DOSE,
    CONF_CHEMISTRY_URGENCY_GRID,
    CONF_CHEMISTRY_URGENCY_MAX_HOURS,
    DOMAIN,
)

from .conftest import (
    ACID_PUMP,
    POOL,
    FakeDoser,
    run,
    set_mode,
    set_sources,
    setup_entry,
)

# A winter morning: cold water, two hours of filtration a day.
START = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)
URGENCY = "binary_sensor.poolwise_urgency"
GUARANTEED = "sensor.poolwise_guaranteed_hours"
MAXIMUM = "sensor.poolwise_maximum_hours"
EXPLANATION = "sensor.poolwise_explanation"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """A pool whose volume is known: the acid corrections can be sized."""
    return {**entry_options, **POOL}


async def _winter(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    *,
    ph: float,
    mode: str = "auto",
    start: datetime = START,
) -> None:
    """The pump has run long enough for a valid reading of the cold water."""
    freezer.move_to(start)
    set_sources(hass, pump="on", water="13.4", ph=str(ph))
    await setup_entry(hass, entry)
    await set_mode(hass, "acid", mode)
    await run(hass, freezer, 16, ph=ph, orp=700)


async def test_a_very_high_ph_in_winter_asks_for_extra_hours(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _winter(hass, mock_entry, freezer, ph=8.54)
    urgency = hass.states.get(URGENCY)
    assert urgency.state == "on"
    assert "acid_capacity" in urgency.attributes["reasons"]
    correction = urgency.attributes["corrections"]["acid"]
    # 840 mL of acid are missing: three doses of 300 mL, and only two fit in
    # the two winter hours (a reading after 15 min, then 55 min per dose).
    assert correction["needed_ml"] == pytest.approx(840, abs=5)
    assert correction["doses_left_today"] == 3
    assert correction["capacity_ml"] == 600
    assert urgency.attributes["extra_hours_needed"] == 0.5
    assert urgency.attributes["extra_hours"] == 0.5
    assert urgency.attributes["extra_hours_maximum"] == 2.0
    assert urgency.attributes["extra_hours_from_grid"] is True
    # The hours are asked for now and guaranteed: SolarSplit can plan them.
    guaranteed = hass.states.get(GUARANTEED)
    assert float(guaranteed.state) == 2.5
    assert guaranteed.attributes["reason"] == "chemistry"
    assert float(hass.states.get(MAXIMUM).state) == 4.5
    # Early in the day they all fit before the deadline, and the sensor says
    # where each part comes from.
    assert guaranteed.attributes["rule_hours"] == 2.0
    assert guaranteed.attributes["rule_reason"] == "winter"
    assert guaranteed.attributes["urgency_hours_guaranteed"] == 0.5
    assert guaranteed.attributes["urgency_hours_to_maximum"] == 0
    assert urgency.attributes["extra_hours_guaranteed"] == 0.5
    # A day is enough at this rate: no manual dose is suggested.
    assert correction["slow"] is False
    assert "manual dose" not in hass.states.get(EXPLANATION).attributes["text"]


class TestSlowCorrection:
    """Small doses and a low daily limit: the correction would take days."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            CONF_ACID_MAX_DOSE: 100.0,
            CONF_ACID_DAILY_LIMIT: 200.0,
        }

    async def test_the_explanation_suggests_a_manual_dose(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        await _winter(hass, mock_entry, freezer, ph=8.54)
        correction = hass.states.get(URGENCY).attributes["corrections"]["acid"]
        # 200 mL a day against some 37 mL of drift: about five days.
        assert correction["daily_ml"] == 200
        assert correction["days"] == pytest.approx(5.2, abs=0.3)
        assert correction["slow"] is True
        assert correction["manual_dose_ml"] == pytest.approx(420, abs=10)
        explanation = hass.states.get(EXPLANATION).attributes["text"]
        assert "will take about 5 days to reach 7.4" in explanation
        assert "consider a manual dose of 4" in explanation

    async def test_a_large_external_dose_counts_and_stops_the_suggestion(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        """A dose started from the controller, with no target, is a dose too."""
        await _winter(hass, mock_entry, freezer, ph=8.54)
        before = hass.states.get(URGENCY).attributes["corrections"]["acid"]
        assert (before["today_ml"], before["doses_today"]) == (0, 0)
        assert before["manual_dose_ml"] == pytest.approx(420, abs=10)

        hass.states.async_set(ACID_PUMP, "on")
        await run(hass, freezer, 2, ph=8.54, orp=700)
        await doser.finish("acid", 400)
        await run(hass, freezer, 5, ph=8.5, orp=700)

        correction = hass.states.get(URGENCY).attributes["corrections"]["acid"]
        assert correction["today_ml"] == 400
        assert correction["doses_today"] == 1
        assert correction["mixing_ml"] == 400
        assert correction["waiting_for_reading"] is True
        # What the dose is expected to do is taken out of what is missing,
        # from the reading it started with: the reading of now is on its way.
        assert correction["reading_ml"] > correction["needed_ml"]
        assert correction["needed_ml"] == pytest.approx(
            before["needed_ml"] - 400, abs=5
        )
        assert correction["manual_dose_ml"] == 0
        explanation = hass.states.get(EXPLANATION).attributes["text"]
        assert "400 mL of acid have already been dosed today" in explanation
        assert "wait for the reading after the mix" in explanation
        assert "consider a manual dose" not in explanation

        # Mixed and measured: the suggestion comes back, from the new reading.
        await run(hass, freezer, 60, ph=8.2, orp=700)
        correction = hass.states.get(URGENCY).attributes["corrections"]["acid"]
        assert correction["mixing_ml"] == 0
        assert correction["waiting_for_reading"] is False
        assert correction["today_ml"] == 400
        assert correction["needed_ml"] == correction["reading_ml"]
        assert 0 < correction["manual_dose_ml"] < before["manual_dose_ml"]
        assert (
            "wait for the reading"
            not in hass.states.get(EXPLANATION).attributes["text"]
        )

    async def test_a_dose_logged_by_hand_counts_too(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        await _winter(hass, mock_entry, freezer, ph=8.54)
        before = hass.states.get(URGENCY).attributes["corrections"]["acid"]
        await hass.services.async_call(
            DOMAIN,
            "log_manual_dose",
            {"product": "acid", "volume": 1000},
            blocking=True,
        )
        await run(hass, freezer, 5, ph=8.5, orp=700)
        correction = hass.states.get(URGENCY).attributes["corrections"]["acid"]
        assert correction["today_ml"] == 1000
        assert correction["doses_today"] == 1
        assert correction["mixing_ml"] == 1000
        # More than was missing: nothing is left to dose until it is measured.
        assert before["needed_ml"] < 1000
        assert correction["needed_ml"] == 0
        assert correction["manual_dose_ml"] == 0
        assert correction["slow"] is False
        assert hass.states.get(URGENCY).attributes["extra_hours_needed"] == 0
        explanation = hass.states.get(EXPLANATION).attributes["text"]
        assert "1000 mL of acid have already been dosed today" in explanation
        assert "consider a manual dose" not in explanation


async def test_a_ph_within_its_band_asks_for_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _winter(hass, mock_entry, freezer, ph=7.45)
    urgency = hass.states.get(URGENCY)
    assert urgency.state == "off"
    assert urgency.attributes["extra_hours_needed"] == 0
    assert urgency.attributes["corrections"] == {}
    assert float(hass.states.get(GUARANTEED).state) == 2.0
    assert "manual dose" not in hass.states.get(EXPLANATION).attributes["text"]


async def test_a_small_correction_fits_in_the_hours_of_the_day(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _winter(hass, mock_entry, freezer, ph=7.56)
    urgency = hass.states.get(URGENCY)
    assert "acid_capacity" not in urgency.attributes["reasons"]
    assert urgency.attributes["extra_hours_needed"] == 0
    assert float(hass.states.get(GUARANTEED).state) == 2.0


async def test_a_product_in_shadow_asks_for_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    await _winter(hass, mock_entry, freezer, ph=8.54, mode="shadow")
    urgency = hass.states.get(URGENCY)
    assert urgency.state == "off"
    assert urgency.attributes["corrections"] == {}
    assert float(hass.states.get(GUARANTEED).state) == 2.0
    assert doser.calls == []


class TestOnlyWithSurplus:
    """The extra hours are offered with surplus, not guaranteed."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_CHEMISTRY_URGENCY_GRID: False}

    async def test_the_guaranteed_hours_stay(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        await _winter(hass, mock_entry, freezer, ph=8.54)
        urgency = hass.states.get(URGENCY)
        assert urgency.state == "on"
        assert urgency.attributes["extra_hours_from_grid"] is False
        extra = urgency.attributes["extra_hours"]
        assert extra > 0
        assert float(hass.states.get(GUARANTEED).state) == 2.0
        assert float(hass.states.get(MAXIMUM).state) == 4.0 + extra


class TestAllowance:
    """The most hours a day chemistry may add is an option."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_CHEMISTRY_URGENCY_MAX_HOURS: 0.0}

    async def test_never_over_the_allowance(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        await _winter(hass, mock_entry, freezer, ph=8.54)
        urgency = hass.states.get(URGENCY)
        # Still urgent, with what it would take, but no hours are added.
        assert urgency.state == "on"
        assert urgency.attributes["extra_hours_needed"] == 0.5
        assert urgency.attributes["extra_hours"] == 0
        assert float(hass.states.get(GUARANTEED).state) == 2.0


class TestDeadline:
    """Extra hours that do not fit before the deadline are not guaranteed.

    The deadline is 17:00 local time. On a real 17 December the urgency came
    at 15:37 and raised the guaranteed hours by more than the time left: the
    day could not be met any more.
    """

    async def test_late_urgency_does_not_raise_what_cannot_be_done(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        local = datetime(2026, 12, 17, 15, 21, tzinfo=dt_util.DEFAULT_TIME_ZONE)
        await _winter(hass, mock_entry, freezer, ph=8.54, start=local)
        # 15:37, a quarter of an hour filtered and 1.4 h left: the two hours
        # of the rule do not even fit, so nothing is added to them.
        urgency = hass.states.get(URGENCY)
        assert urgency.state == "on"
        extra = urgency.attributes["extra_hours"]
        assert extra > 0
        assert urgency.attributes["extra_hours_guaranteed"] == 0
        assert urgency.attributes["extra_hours_to_maximum"] == extra
        guaranteed = hass.states.get(GUARANTEED)
        assert float(guaranteed.state) == 2.0
        assert guaranteed.attributes["reason"] == "winter"
        assert guaranteed.attributes["urgency_hours_guaranteed"] == 0
        assert guaranteed.attributes["urgency_hours_to_maximum"] == extra
        # The hours are still offered, with sun.
        assert float(hass.states.get(MAXIMUM).state) == 4.0 + extra

    async def test_urgency_after_the_deadline_only_raises_the_maximum(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        local = datetime(2026, 12, 17, 17, 30, tzinfo=dt_util.DEFAULT_TIME_ZONE)
        await _winter(hass, mock_entry, freezer, ph=8.54, start=local)
        urgency = hass.states.get(URGENCY)
        assert urgency.state == "on"
        extra = urgency.attributes["extra_hours"]
        assert extra > 0
        assert float(hass.states.get(GUARANTEED).state) == 2.0
        assert float(hass.states.get(MAXIMUM).state) == 4.0 + extra
