"""Bottles on a running Home Assistant."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import logging
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_ACID_INITIAL_CONSUMED,
    CONF_ACID_MAX_FLOW_RATE,
    CONF_ACID_PUMP_STATE,
    CONF_BOTTLE_LOW_MIN_HISTORY,
    CONF_CHLORINE_INITIAL_CONSUMED,
    CONF_CHLORINE_PUMP_STATE,
    CONF_NOTIFY_SERVICE,
    DOMAIN,
)

from .conftest import (
    ACID_COUNTER,
    ACID_PUMP,
    CHLORINE_COUNTER,
    FakeDoser,
    run,
    set_mode,
    set_sources,
    setup_entry,
)

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)

ML = {"unit_of_measurement": "mL"}


async def test_consumption_and_counter_restart(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    set_sources(hass, acid_counter="1000")
    await setup_entry(hass, mock_entry)
    assert float(hass.states.get("sensor.poolwise_acid_remaining").state) == 20000

    hass.states.async_set(ACID_COUNTER, "1150", ML)
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.poolwise_acid_remaining").state) == 19850
    assert float(hass.states.get("sensor.poolwise_acid_consumed").state) == 150

    # The controller restarts: unavailable, zero, then it doses again.
    for value in ("unavailable", "0", "200"):
        hass.states.async_set(ACID_COUNTER, value, ML)
        await hass.async_block_till_done()
    assert float(hass.states.get("sensor.poolwise_acid_remaining").state) == 19650
    assert hass.states.get("binary_sensor.poolwise_acid_bottle_low").state == "off"

    # The consumption survives a restart of Home Assistant.
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.poolwise_acid_remaining").state) == 19650


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """Chlorine bottle almost used up, with a notify action.

    The controller does not tell when the chlorine pump runs, so the counter
    is not bounded by the time of the pump.
    """
    return {
        **entry_options,
        CONF_CHLORINE_PUMP_STATE: None,
        CONF_CHLORINE_INITIAL_CONSUMED: 17900,
        CONF_NOTIFY_SERVICE: "notify.phone",
    }


async def test_low_and_empty_warnings_are_sent_once(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, chlorine_counter="3000")
    await setup_entry(hass, mock_entry)
    assert hass.states.get("binary_sensor.poolwise_chlorine_bottle_low").state == "off"
    assert not notifications

    hass.states.async_set(CHLORINE_COUNTER, "3200", ML)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.poolwise_chlorine_bottle_low").state == "on"
    assert len(notifications) == 1
    assert "chlorine bottle low" in notifications[0].data["title"]
    assert "10 %" in notifications[0].data["message"]

    for counter in ("3300", "3400", "3500"):
        hass.states.async_set(CHLORINE_COUNTER, counter, ML)
        await hass.async_block_till_done()
    assert len(notifications) == 1

    hass.states.async_set(CHLORINE_COUNTER, "5200", ML)
    await hass.async_block_till_done()
    assert len(notifications) == 2
    assert "empty" in notifications[1].data["title"]
    assert float(hass.states.get("sensor.poolwise_chlorine_remaining").state) == 0
    hass.states.async_set(CHLORINE_COUNTER, "5300", ML)
    await hass.async_block_till_done()
    assert len(notifications) == 2

    # A new bottle clears the warnings, by button or by action.
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.poolwise_chlorine_new_bottle"},
        blocking=True,
    )
    assert float(hass.states.get("sensor.poolwise_chlorine_remaining").state) == 20000
    assert hass.states.get("binary_sensor.poolwise_chlorine_bottle_low").state == "off"
    await hass.services.async_call(
        DOMAIN, "new_bottle", {"product": "chlorine", "consumed": 18100}, blocking=True
    )
    await hass.async_block_till_done()
    assert len(notifications) == 3
    assert "low" in notifications[2].data["title"]


def _float(hass: HomeAssistant, key: str) -> float:
    return float(hass.states.get(f"sensor.poolwise_{key}").state)


async def _counter(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, value: float, seconds: int = 10
) -> None:
    """The counter of the acid pump reports a value some seconds later."""
    freezer.tick(timedelta(seconds=seconds))
    hass.states.async_set(ACID_COUNTER, f"{value:.2f}", ML)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_counter_that_drops_without_going_back_to_zero(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A dose in volume mode on a real doser: 800.0, then 729.65 and growing.

    The counter went on by 14.3 mL every 10 s up to 1787 mL: about 1060 mL
    were dosed, not the 1787 mL the counter shows.
    """
    freezer.move_to(START)
    set_sources(hass, pump="on", acid_counter="800.0")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 5, ph=7.4, orp=700)
    assert _float(hass, "acid_consumed") == 0

    # Someone starts a dose by volume on the controller.
    hass.states.async_set(ACID_PUMP, "on")
    await hass.async_block_till_done()
    with caplog.at_level(logging.WARNING):
        await _counter(hass, freezer, 729.65)
    assert _float(hass, "acid_consumed") == 0
    assert "acid counter jumped from 800.0 to 729.65 mL: rebase, 0.0 mL" in caplog.text
    counter = 729.65
    for _ in range(74):
        counter += 14.3
        await _counter(hass, freezer, counter)
    hass.states.async_set(ACID_PUMP, "off")
    await hass.async_block_till_done()
    await run(hass, freezer, 2, ph=7.4, orp=700)

    assert counter == pytest.approx(1787.85)
    assert _float(hass, "acid_consumed") == pytest.approx(74 * 14.3, abs=0.5)
    assert _float(hass, "acid_dosed_today") == pytest.approx(1058.2, abs=0.5)
    assert _float(hass, "acid_remaining") == pytest.approx(20000 - 1058.2, abs=0.5)
    # The jump is kept for diagnosis, and the dose was not the loop's.
    remaining = hass.states.get("sensor.poolwise_acid_remaining")
    jumps = remaining.attributes["counter_jumps"]
    assert len(jumps) == 1
    assert jumps[0]["previous"] == 800.0
    assert jumps[0]["new"] == 729.65
    assert jumps[0]["decision"] == "rebase"
    assert jumps[0]["counted"] == 0.0
    daily = hass.states.get("sensor.poolwise_acid_daily_consumption")
    assert daily.attributes["manual_today"] == pytest.approx(1058.2, abs=0.5)


async def test_restart_of_the_controller_still_counts(
    hass: HomeAssistant, mock_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", acid_counter="800.0")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 2, ph=7.4, orp=700)
    hass.states.async_set(ACID_COUNTER, "unavailable", ML)
    await run(hass, freezer, 1, ph=7.4, orp=700)
    await _counter(hass, freezer, 0.0)
    hass.states.async_set(ACID_PUMP, "on")
    await hass.async_block_till_done()
    await _counter(hass, freezer, 14.3)
    await _counter(hass, freezer, 28.6)
    hass.states.async_set(ACID_PUMP, "off")
    await hass.async_block_till_done()
    assert _float(hass, "acid_consumed") == pytest.approx(28.6)
    jumps = hass.states.get("sensor.poolwise_acid_remaining").attributes[
        "counter_jumps"
    ]
    assert [jump["decision"] for jump in jumps] == ["restart"]


class TestSlowPump:
    """A pump that cannot dose more than 30 mL/min."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_ACID_MAX_FLOW_RATE: 30.0}

    async def test_the_total_is_capped_by_the_time_the_pump_ran(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", acid_counter="1000")
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 2, ph=7.4, orp=700)
        hass.states.async_set(ACID_PUMP, "on")
        await hass.async_block_till_done()
        # One minute of pump and a counter that says 900 mL more.
        with caplog.at_level(logging.WARNING):
            await _counter(hass, freezer, 1900.0, seconds=60)
        hass.states.async_set(ACID_PUMP, "off")
        await hass.async_block_till_done()
        # At most 30 mL/min for the minute and its slack of two, with margin.
        assert _float(hass, "acid_consumed") == pytest.approx(30 * 3 * 1.2)
        assert "capped, 108.0 mL counted" in caplog.text
        jumps = hass.states.get("sensor.poolwise_acid_remaining").attributes[
            "counter_jumps"
        ]
        assert jumps[-1]["decision"] == "capped"


async def test_flow_rate_is_learned_from_the_doses(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 16, ph=7.9, orp=700)
    assert doser.names() == ["acid_dose"]
    await run(hass, freezer, 3, ph=7.9, orp=700)
    await doser.finish("acid", 150)
    await run(hass, freezer, 50, ph=7.7, orp=700)
    remaining = hass.states.get("sensor.poolwise_acid_remaining")
    # 150 mL in the three to four minutes the pump was seen running.
    assert 35 <= remaining.attributes["flow_rate"] <= 55
    assert remaining.attributes["flow_rate_max"] is None  # one dose is not enough
    daily = hass.states.get("sensor.poolwise_acid_daily_consumption")
    assert daily.attributes["manual_today"] == 0


async def test_adjust_bottle_keeps_statistics_and_learning(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, acid_counter="1000")
    await setup_entry(hass, mock_entry)
    hass.states.async_set(ACID_COUNTER, "1200", ML)
    await hass.async_block_till_done()
    coordinator = mock_entry.runtime_data
    bottle = coordinator.bottles["acid"]
    model = coordinator.smart.model.as_dict()
    assert bottle.consumed_ml == 200
    total, daily = bottle.total_ml, dict(bottle.daily)

    await hass.services.async_call(
        DOMAIN, "adjust_bottle", {"product": "acid", "consumed": 80}, blocking=True
    )
    await hass.async_block_till_done()
    assert _float(hass, "acid_remaining") == 20000 - 80
    assert (bottle.total_ml, bottle.daily) == (total, daily)
    assert coordinator.smart.model.as_dict() == model
    assert bottle.replaced_on is None

    await hass.services.async_call(
        DOMAIN, "adjust_bottle", {"product": "acid", "remaining": 15500}, blocking=True
    )
    await hass.async_block_till_done()
    assert _float(hass, "acid_remaining") == 15500
    # One of the two figures is needed, and only one.
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "adjust_bottle", {"product": "acid"}, blocking=True
        )
    with pytest.raises(Exception):  # noqa: B017 - refused by the schema
        await hass.services.async_call(
            DOMAIN,
            "adjust_bottle",
            {"product": "acid", "consumed": 1, "remaining": 2},
            blocking=True,
        )


class TestDaysLeft:
    """The warning by days left needs history behind it."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            CONF_ACID_INITIAL_CONSUMED: 14000,
            CONF_ACID_PUMP_STATE: None,
            CONF_NOTIFY_SERVICE: "notify.phone",
        }

    async def _days(
        self,
        hass: HomeAssistant,
        freezer: FrozenDateTimeFactory,
        days: int,
        counter: float,
    ) -> float:
        """Some days in which the loop doses 400 mL a day."""
        for _ in range(days):
            freezer.tick(timedelta(days=1))
            async_fire_time_changed(hass)
            await hass.async_block_till_done()
            counter += 400
            hass.states.async_set(ACID_COUNTER, str(counter), ML)
            await hass.async_block_till_done()
        return counter

    async def test_no_warning_by_days_in_the_first_week(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, acid_counter="1000")
        await setup_entry(hass, mock_entry)
        # The controller doses by itself: that is the usual consumption.
        low = "binary_sensor.poolwise_acid_bottle_low"

        counter = await self._days(hass, freezer, 4, 1000.0)
        # 4400 mL left at 400 mL a day is eleven days... and 22 % of the bottle.
        assert hass.states.get(low).state == "off"
        assert not notifications
        assert hass.states.get(low).attributes["reason"] is None

        counter = await self._days(hass, freezer, 5, counter)
        # Ten days of history now, and 2400 mL left: under seven days at this rate.
        state = hass.states.get(low)
        assert state.state == "on"
        assert state.attributes["reason"] == "days"
        assert state.attributes["threshold"] == 7
        assert state.attributes["value"] == pytest.approx(6.7, abs=0.1)
        assert len(notifications) == 1
        assert "days left at the current rate" in notifications[0].data["message"]
        daily = hass.states.get("sensor.poolwise_acid_daily_consumption")
        assert daily.attributes["history_days"] == 10


class TestDaysLeftWithLittleHistory:
    """Two days of a heavy start must not raise the warning by days."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            CONF_ACID_INITIAL_CONSUMED: 12000,
            CONF_BOTTLE_LOW_MIN_HISTORY: 7,
        }

    async def test_heavy_first_days_do_not_warn(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, acid_counter="1000")
        await setup_entry(hass, mock_entry)
        bottle = mock_entry.runtime_data.bottles["acid"]
        for day in range(2):
            bottle.add(1500.0, (START + timedelta(days=day)).date())
        freezer.tick(timedelta(days=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        # 5000 mL left at 1500 mL a day would be under four days.
        assert bottle.days_remaining((START + timedelta(days=1)).date()) < 7
        state = hass.states.get("binary_sensor.poolwise_acid_bottle_low")
        assert state.state == "off"
        assert state.attributes["reason"] is None
