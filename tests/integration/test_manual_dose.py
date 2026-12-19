"""The safe manual dose, the dose in progress and pools without dosing pumps."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_ACID_COUNTER,
    CONF_ACID_DOSE_ACTION,
    CONF_ACID_PUMP_STATE,
    CONF_ACID_SCALE,
    CONF_ACID_STOP_ACTION,
    CONF_CHLORINE_COUNTER,
    CONF_CHLORINE_DOSE_ACTION,
    CONF_CHLORINE_PUMP_STATE,
    CONF_CHLORINE_STOP_ACTION,
    CONF_INTERLOCK_ALL_DOSES,
    CONF_NOTIFY_SERVICE,
    CONF_POOL_VOLUME,
    DOMAIN,
)

from .conftest import (
    ACID_PUMP,
    CHLORINE_PUMP,
    MANAGE,
    PUMP,
    FakeDoser,
    call_dose,
    run,
    set_mode,
    set_sources,
    setup_entry,
)

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
SCALE = "sensor.acid_bottle_weight"
NO_ACID_PUMP = {
    CONF_ACID_COUNTER: None,
    CONF_ACID_PUMP_STATE: None,
    CONF_ACID_DOSE_ACTION: None,
    CONF_ACID_STOP_ACTION: None,
}
NO_CHLORINE_PUMP = {
    CONF_CHLORINE_COUNTER: None,
    CONF_CHLORINE_PUMP_STATE: None,
    CONF_CHLORINE_DOSE_ACTION: None,
    CONF_CHLORINE_STOP_ACTION: None,
}


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """Warnings through a notify action, and a pool of a known volume."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.0,
    }


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _order(calls: list[ServiceCall]) -> list[tuple[str, str]]:
    return [(call.service, call.data["entity_id"]) for call in calls]


async def test_dose_at_once_with_the_pump_running(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    switch_calls: list[ServiceCall],
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=7.9, orp=700)
    idle = _sensor(hass, "acid_dose")
    assert idle.state == "idle"
    assert idle.attributes["target_ml"] is None
    assert idle.attributes["last_dose"] is None

    task = await call_dose(hass, product="acid", volume=200, duration_min=5)
    # No boost: the water was already flowing.
    assert switch_calls == []
    assert doser.calls == [("acid_dose", {"my_volume": 200.0, "my_duration": 5})]
    await run(hass, freezer, 1, ph=7.9, orp=700)
    dose = _sensor(hass, "acid_dose")
    assert dose.state == "dosing"
    assert dose.attributes["target_ml"] == 200
    assert dose.attributes["origin"] == "poolwise_manual"
    assert dose.attributes["started_at"] == (START + timedelta(minutes=20)).isoformat()
    assert dose.attributes["remaining_minutes"] == pytest.approx(4.0)
    assert _sensor(hass, "chlorine_dose").state == "idle"
    assert not task.done()

    await run(hass, freezer, 4, ph=7.9, orp=700)
    await doser.finish("acid", 200)
    await run(hass, freezer, 1, ph=7.9, orp=700)
    await task  # the action ends with the dose
    dose = _sensor(hass, "acid_dose")
    assert dose.state == "idle"
    assert dose.attributes["volume_ml"] is None
    last = dose.attributes["last_dose"]
    assert last["volume_ml"] == 200
    assert last["origin"] == "poolwise_manual"
    assert float(_sensor(hass, "acid_dosed_today").state) == 200

    # After the mixing time the response is measured and learned from.
    await run(hass, freezer, 50, ph=7.7, orp=700)
    assessment = _sensor(hass, "acid_status").attributes["last_assessment"]
    assert assessment["result"] == "effective"
    assert assessment["origin"] == "poolwise_manual"
    assert assessment["change"] == pytest.approx(0.2)
    assert _sensor(hass, "acid_dose").attributes["warning"] is None
    assert not notifications


async def test_pump_stopped_a_boost_then_the_flow_wait_then_the_dose(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", ph="7.9")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 5, ph=7.9, orp=700)

    task = await call_dose(hass, product="acid", volume=200)
    # The pump is taken from its manager and started, and nothing is dosed yet.
    assert _order(switch_calls) == [("turn_off", MANAGE), ("turn_on", PUMP)]
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "on"
    assert doser.calls == []
    # The boost covers the wait, the dose, the mixing time and a valid reading.
    boost_end = datetime.fromisoformat(_sensor(hass, "boost_end").state)
    minutes = (boost_end - (START + timedelta(minutes=5))).total_seconds() / 60
    assert minutes == pytest.approx(2 + 4 + 45 + 15 + 10, abs=1)

    await run(hass, freezer, 1, ph=7.9, orp=700)
    assert doser.calls == []  # one minute of flow is not enough
    await run(hass, freezer, 2, ph=7.9, orp=700)
    assert doser.calls == [("acid_dose", {"my_volume": 200.0, "my_duration": 4})]
    assert _sensor(hass, "acid_dose").state == "dosing"
    await run(hass, freezer, 4, ph=7.9, orp=700)
    await doser.finish("acid", 200)
    await run(hass, freezer, 1, ph=7.9, orp=700)
    await task
    # The boost keeps the water moving while the product mixes.
    assert hass.states.get("binary_sensor.poolwise_boost_active").state == "on"
    assert hass.states.get(PUMP).state == "on"


async def test_interlock_ends_the_action_with_an_error(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.9")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=7.9, orp=700)
    task = await call_dose(hass, product="acid", volume=200)
    await run(hass, freezer, 1, ph=7.9, orp=700)
    assert hass.states.get(ACID_PUMP).state == "on"

    # The filtration pump stops halfway: both peristaltic pumps are stopped.
    hass.states.async_set(PUMP, "off")
    await hass.async_block_till_done()
    assert sorted(doser.names()[1:]) == ["acid_stop", "chlorine_stop"]
    assert hass.states.get(ACID_PUMP).state == "off"
    freezer.tick(timedelta(seconds=10))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError) as error:
        await task
    assert error.value.translation_key == "dose_interrupted"
    trip = hass.states.get("binary_sensor.poolwise_interlock_alarm").attributes
    assert trip["trips"] == 1
    assert trip["last_trip"]["product"] == "acid"
    assert trip["last_trip"]["origin"] == "poolwise_manual"
    assert trip["all_doses"] is True
    assert len(notifications) == 1
    assert "acid dosing stopped" in notifications[0].data["title"]


class TestNoResponse:
    """A dose that does not move the reading: is liquid coming out?"""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_ACID_SCALE: SCALE}

    async def _dose(
        self,
        hass: HomeAssistant,
        entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
        *,
        weight_after: str | None,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", ph="7.9")
        if weight_after is not None:
            hass.states.async_set(SCALE, "21.40", {"unit_of_measurement": "kg"})
        await setup_entry(hass, entry)
        await run(hass, freezer, 20, ph=7.9, orp=700)
        task = await call_dose(hass, product="acid", volume=200)
        await run(hass, freezer, 4, ph=7.9, orp=700)
        if weight_after is not None:
            hass.states.async_set(SCALE, weight_after, {"unit_of_measurement": "kg"})
        await doser.finish("acid", 200)
        await run(hass, freezer, 1, ph=7.9, orp=700)
        await task
        # The mixing time passes and the pH is where it was.
        await run(hass, freezer, 50, ph=7.9, orp=700)

    async def test_warning_without_a_scale(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        await self._dose(hass, mock_entry, freezer, doser, weight_after=None)
        assessment = _sensor(hass, "acid_status").attributes["last_assessment"]
        assert assessment["result"] == "no_effect"
        warning = _sensor(hass, "acid_dose").attributes["warning"]
        assert warning["kind"] == "no_response"
        assert warning["volume_ml"] == 200
        assert warning["left_the_bottle"] is None
        assert len(notifications) == 1
        assert "the acid dose did nothing" in notifications[0].data["title"]
        assert "Is the pump primed?" in notifications[0].data["message"]

    async def test_the_scale_says_nothing_left_the_bottle(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        # The scale reports during the dose and the bottle weighs the same:
        # the dose is stopped, not counted, and the product is blocked.
        with pytest.raises(HomeAssistantError, match="did not leave the bottle"):
            await self._dose(hass, mock_entry, freezer, doser, weight_after="21.40")
        coordinator = mock_entry.runtime_data
        assert "acid" in coordinator.care.unconfirmed_scale
        assert coordinator.dosing.controller.states["acid"].dosed_today == 0
        assert coordinator.bottles["acid"].consumed_ml == 0
        assert "air in the line" in notifications[0].data["message"]
        with pytest.raises(ServiceValidationError):
            await coordinator.dosing.async_manual_dose("acid", 100)
        await coordinator.async_resume("acid")
        assert "acid" not in coordinator.care.unconfirmed_scale

    async def test_the_scale_says_the_liquid_left(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        await self._dose(hass, mock_entry, freezer, doser, weight_after="21.17")
        assert _sensor(hass, "acid_dose").attributes["warning"]["left_the_bottle"] is (
            True
        )
        assert "check for a leak" in notifications[0].data["message"]


async def test_suggested_dose_gives_half_within_the_limits(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.6", water="25.0")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=7.6, orp=700)
    suggested = float(_sensor(hass, "acid_suggested_dose").state)
    assert 200 < suggested < 300

    # Half of what is suggested, and never more than one dose may be.
    task = await call_dose(hass, product="acid", use_suggested=True)
    volume = doser.calls[0][1]["my_volume"]
    assert volume == pytest.approx(suggested / 2, abs=1)
    await run(hass, freezer, 4, ph=7.6, orp=700)
    await doser.finish("acid", volume)
    await run(hass, freezer, 1, ph=7.6, orp=700)
    await task

    # The whole of it when asked for.
    await run(hass, freezer, 60, ph=7.5, orp=700)
    suggested = float(_sensor(hass, "acid_suggested_dose").state)
    task = await call_dose(hass, product="acid", use_suggested=True, half=False)
    assert doser.calls[1][1]["my_volume"] == pytest.approx(suggested, abs=1)
    await run(hass, freezer, 4, ph=7.5, orp=700)
    await doser.finish("acid", suggested)
    await run(hass, freezer, 1, ph=7.5, orp=700)
    await task

    # Nothing to suggest with the pH in place.
    await run(hass, freezer, 60, ph=7.4, orp=700)
    with pytest.raises(ServiceValidationError) as error:
        await call_dose(hass, product="acid", use_suggested=True)
    assert error.value.translation_key == "dose_no_suggestion"
    with pytest.raises(ServiceValidationError) as error:
        await call_dose(hass, product="acid")
    assert error.value.translation_key == "dose_volume_required"


async def test_suggested_dose_far_from_the_setpoint_is_cut_to_the_maximum(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="8.47", water="13.0")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=8.47, orp=700)
    assert float(_sensor(hass, "acid_suggested_dose").state) == 800
    await call_dose(hass, product="acid", use_suggested=True)
    # Half would be 400 mL: one dose is at most 300 mL.
    assert doser.calls == [("acid_dose", {"my_volume": 300.0, "my_duration": 6})]


async def test_buttons_give_the_suggested_dose(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.6", orp="700", water="25.0")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=7.6, orp=700)
    # The press returns at once: the dose goes on in the background.
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.poolwise_acid_dose_suggested"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert [name for name, _ in doser.calls] == ["acid_dose"]
    # The chlorine is where it should be: nothing to give.
    with pytest.raises(ServiceValidationError) as error:
        await hass.services.async_call(
            "button",
            "press",
            {"entity_id": "button.poolwise_chlorine_dose_suggested"},
            blocking=True,
        )
    assert error.value.translation_key == "dose_no_suggestion"


class TestInterlockDisabled:
    """With the option off only the doses of PoolWise are stopped."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_INTERLOCK_ALL_DOSES: False}

    async def test_a_dose_of_something_else_is_left_alone(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="on", ph="7.4")
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 20, ph=7.4, orp=700)

        # Something else doses and the pump stops: PoolWise does not step in.
        hass.states.async_set(CHLORINE_PUMP, "on")
        await hass.async_block_till_done()
        hass.states.async_set(PUMP, "off")
        await hass.async_block_till_done()
        await run(hass, freezer, 2, ph=7.4, orp=700)
        assert doser.calls == []
        assert hass.states.get(CHLORINE_PUMP).state == "on"
        # It is still shown for what it is.
        assert _sensor(hass, "chlorine_dose").state == "no_flow"
        assert _sensor(hass, "chlorine_dose").attributes["origin"] == "external"
        alarm = hass.states.get("binary_sensor.poolwise_interlock_alarm")
        assert alarm.attributes["trips"] == 0
        assert alarm.attributes["all_doses"] is False
        assert not notifications

        # A pump that starts with the filtration stopped is left alone too.
        hass.states.async_set(ACID_PUMP, "on")
        await hass.async_block_till_done()
        assert doser.calls == []

    async def test_its_own_doses_are_still_stopped(
        self,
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
        hass.states.async_set(PUMP, "off")
        await hass.async_block_till_done()
        assert doser.names() == ["acid_dose", "acid_stop"]
        assert hass.states.get(ACID_PUMP).state == "off"


class TestWithoutDosingPumps:
    """A pool that is dosed by hand: readings, alarms and a log of the doses."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, **NO_ACID_PUMP, **NO_CHLORINE_PUMP}

    @pytest.mark.usefixtures("entity_registry_enabled_by_default")
    async def test_no_entities_without_meaning_and_no_warnings(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="on", ph="8.1", orp="700", water="25.0")
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 60, ph=8.1, orp=700)

        registry = er.async_get(hass)
        keys = {
            entity.translation_key
            for entity in er.async_entries_for_config_entry(
                registry, mock_entry.entry_id
            )
        }
        for product in ("acid", "chlorine"):
            for suffix in (
                "status",
                "proposed_dose",
                "dose",
                "blocked",
                "resume",
                "mode",
                "dose_suggested",
                "remaining",
                "remaining_percent",
                "consumed",
                "daily_consumption",
                "days_remaining",
                "bottle_low",
                "new_bottle",
            ):
                assert f"{product}_{suffix}" not in keys
        assert "interlock_alarm" not in keys
        # What does not need a pump is all there.
        assert {"ph", "orp", "ph_alarm", "orp_alarm", "acid_suggested_dose"} <= keys
        assert float(_sensor(hass, "ph").state) == 8.1
        assert hass.states.get("binary_sensor.poolwise_ph_alarm").state == "on"
        assert float(_sensor(hass, "acid_suggested_dose").state) > 300
        assert not [
            record
            for record in caplog.records
            if record.name.startswith("custom_components")
            and record.levelname in ("WARNING", "ERROR")
        ]

        # The automatic dose cannot be asked for.
        with pytest.raises(ServiceValidationError) as error:
            await call_dose(hass, product="acid", volume=100)
        assert error.value.translation_key == "dose_not_configured"

    async def test_a_dose_poured_by_hand_is_logged_and_assessed(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", ph="8.1", orp="700")
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 30, ph=8.1, orp=700)
        await hass.services.async_call(
            DOMAIN, "log_manual_dose", {"product": "acid", "volume": 600}, blocking=True
        )
        await run(hass, freezer, 1, ph=8.1, orp=700)
        assert float(_sensor(hass, "acid_dosed_today").state) == 600
        controller = mock_entry.runtime_data.dosing.controller
        assert controller.states["acid"].last_dose["origin"] == "manual_log"
        assert controller.states["acid"].last_dose["volume_ml"] == 600

        # It is kept with the doses the chart draws.
        assert [
            (dose["product"], dose["volume_ml"], dose["origin"])
            for dose in controller.doses
        ] == [("acid", 600, "manual_log")]

        # Its response is measured after the mixing time, like any other dose.
        await run(hass, freezer, 60, ph=7.6, orp=700)
        assessment = controller.states["acid"].last_assessment
        assert assessment["result"] == "effective"
        assert assessment["change"] == pytest.approx(0.5)

        # A dose poured a while ago, with its time.
        await hass.services.async_call(
            DOMAIN,
            "log_manual_dose",
            {
                "product": "chlorine",
                "volume": 1000,
                "time": (START + timedelta(minutes=10)).isoformat(),
            },
            blocking=True,
        )
        await run(hass, freezer, 1, ph=7.6, orp=700)
        assert float(_sensor(hass, "chlorine_dosed_today").state) == 1000


class TestOneDosingPump:
    """Acid by hand, chlorine with a peristaltic pump."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, **NO_ACID_PUMP}

    async def test_each_product_works_its_own_way(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", ph="7.6", orp="600")
        await setup_entry(hass, mock_entry)
        assert _sensor(hass, "acid_status") is None
        assert hass.states.get("select.poolwise_acid_mode") is None
        assert _sensor(hass, "chlorine_status") is not None
        assert hass.states.get("binary_sensor.poolwise_interlock_alarm") is not None
        dosing = mock_entry.runtime_data.dosing
        assert not dosing.has_pump("acid")
        assert dosing.has_pump("chlorine") and dosing.has_bottle("chlorine")

        # The chlorine is dosed by the loop, the acid is poured and logged.
        await set_mode(hass, "chlorine", "auto")
        await run(hass, freezer, 20, ph=7.6, orp=600)
        assert doser.names() == ["chlorine_dose"]
        await hass.services.async_call(
            DOMAIN, "log_manual_dose", {"product": "acid", "volume": 300}, blocking=True
        )
        await run(hass, freezer, 1, ph=7.6, orp=600)
        assert float(_sensor(hass, "acid_dosed_today").state) == 300

        # The interlock still watches the pump there is.
        hass.states.async_set(PUMP, "off")
        await hass.async_block_till_done()
        assert doser.names() == ["chlorine_dose", "chlorine_stop"]
