"""The care of the pool: probes, frost, water balance, filter, chlorine by hand."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.poolwise.const import (
    CONF_ACID_SCALE,
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_CHLORINE_COUNTER,
    CONF_CHLORINE_DOSE_ACTION,
    CONF_CHLORINE_PUMP_STATE,
    CONF_CHLORINE_STOP_ACTION,
    CONF_COOPERATIVE,
    CONF_FROST_PROTECTION,
    CONF_NOTIFY_SERVICE,
    CONF_POOL_VOLUME,
    CONF_PUMP_FLOW,
    CONF_PUMP_POWER_SENSOR,
    CONF_TABLET_TYPE,
    CONFIG_ENTRY_MINOR_VERSION,
    CONFIG_ENTRY_VERSION,
    DOMAIN,
)

from .conftest import (
    MANAGE,
    PUMP,
    FakeDoser,
    advance,
    call_dose,
    run,
    set_mode,
    set_sources,
    setup_entry,
)
from .solarsplit import FakeSolarSplit

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
SCALE = "sensor.acid_bottle_weight"
AIR = "sensor.outdoor_temperature"
POWER = "sensor.pool_pump_power"


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """Warnings through a notify action, and a pool of a known volume."""
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_POOL_VOLUME: 43.0,
    }


def _cooperative_entry(options: dict[str, Any]) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        version=CONFIG_ENTRY_VERSION,
        minor_version=CONFIG_ENTRY_MINOR_VERSION,
        data={"name": "PoolWise"},
        options={**options, CONF_COOPERATIVE: True},
    )


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _binary(hass: HomeAssistant, key: str):
    return hass.states.get(f"binary_sensor.poolwise_{key}")


def _text(hass: HomeAssistant) -> str:
    return _sensor(hass, "explanation").attributes["text"]


def _air(hass: HomeAssistant, value: float) -> None:
    hass.states.async_set(AIR, str(value), {"unit_of_measurement": "°C"})


def _power(hass: HomeAssistant, value: float) -> None:
    hass.states.async_set(POWER, str(value), {"unit_of_measurement": "W"})


async def _press(hass: HomeAssistant, button: str) -> None:
    await hass.services.async_call(
        "button", "press", {"entity_id": f"button.poolwise_{button}"}, blocking=True
    )
    await hass.async_block_till_done()


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


def _other(notifications: list[ServiceCall]) -> list[ServiceCall]:
    """Notifications that are not the suggestion to add a product by hand."""
    return [
        call
        for call in notifications
        if "by hand" not in call.data["title"]
        and "what was suggested" not in call.data["title"]
    ]


def _messages(notifications: list[ServiceCall]) -> str:
    return " | ".join(
        f"{call.data.get('title')}: {call.data['message']}" for call in notifications
    )


# --- the scale confirms the dose ------------------------------------------


class TestScale:
    """A dose the scale does not confirm is stopped and not counted."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_ACID_SCALE: SCALE, CONF_COOPERATIVE: True}

    async def test_an_automatic_dose_the_scale_does_not_confirm(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="on", ph="7.8", orp="700")
        hass.states.async_set(SCALE, "21.40", {"unit_of_measurement": "kg"})
        peer = FakeSolarSplit(hass)
        await setup_entry(hass, mock_entry)
        await set_mode(hass, "acid", "auto")
        await run(hass, freezer, 16, ph=7.7, orp=700)
        assert len(doser.doses()) == 1
        volume = doser.doses()[0][1]["my_volume"]
        assert volume >= 150
        assert peer.last("hold")["action"] == "start"

        # The scale keeps reporting and the bottle weighs the same.
        for _ in range(4):
            hass.states.async_set(
                SCALE, "21.40", {"unit_of_measurement": "kg"}, force_update=True
            )
            await run(hass, freezer, 1, ph=7.7, orp=700)
        assert "acid_stop" in doser.names()
        # The controller counted it; PoolWise does not.
        await doser.finish("acid", volume)
        await run(hass, freezer, 2, ph=7.7, orp=700)

        coordinator = mock_entry.runtime_data
        assert coordinator.dosing.controller.states["acid"].dosed_today == 0
        assert coordinator.bottles["acid"].consumed_ml == 0
        assert _sensor(hass, "acid_status").state == "scale_unconfirmed"
        assert _binary(hass, "acid_blocked").state == "on"
        assert peer.last("hold") == {"id": "dose_acid", "action": "release"}
        assert "air in the line or an empty bottle" in _messages(notifications)
        assert "did not leave the bottle" in _text(hass)

        # Nothing more is dosed until it is acknowledged.
        await run(hass, freezer, 120, ph=7.7, orp=700)
        assert len(doser.doses()) == 1
        with pytest.raises(ServiceValidationError) as error:
            task = await call_dose(hass, product="acid", volume=100)
            await task
        assert error.value.translation_key == "dose_blocked"
        await _press(hass, "acid_resume")
        assert _sensor(hass, "acid_status").state != "scale_unconfirmed"

    async def test_a_dose_the_scale_confirms(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", ph="7.8", orp="700")
        hass.states.async_set(SCALE, "21.40", {"unit_of_measurement": "kg"})
        FakeSolarSplit(hass)
        await setup_entry(hass, mock_entry)
        await set_mode(hass, "acid", "auto")
        await run(hass, freezer, 16, ph=7.7, orp=700)
        volume = doser.doses()[0][1]["my_volume"]
        weight = 21.40
        for _ in range(3):
            weight -= volume * 1.15 / 3 / 1000.0
            hass.states.async_set(SCALE, f"{weight:.3f}", {"unit_of_measurement": "kg"})
            await run(hass, freezer, 1, ph=7.7, orp=700)
        await doser.finish("acid", volume)
        await run(hass, freezer, 2, ph=7.7, orp=700)
        assert "acid_stop" not in doser.names()
        coordinator = mock_entry.runtime_data
        assert coordinator.dosing.controller.states["acid"].dosed_today == volume
        assert _sensor(hass, "acid_status").state == "mixing"


# --- probes ----------------------------------------------------------------


async def test_a_decalibrated_probe_stops_its_product_until_calibrated(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.7", orp="620")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30, ph=7.7, orp=620)
    assert _binary(hass, "ph_probe_decalibrated").state == "off"

    # The kit says 7.3 and the probe 7.7.
    await _call(hass, "log_water_test", ph=7.3)
    await run(hass, freezer, 1, ph=7.7, orp=620)
    probe = _binary(hass, "ph_probe_decalibrated")
    assert probe.state == "on"
    assert probe.attributes["reasons"] == ["reference"]
    assert _binary(hass, "orp_probe_decalibrated").state == "off"
    assert len(_other(notifications)) == 1
    first = _other(notifications)[0].data["message"]
    assert "pH probe" in first
    assert "reference reading" in first

    # Acid stops; chlorine, of the other probe, goes on (pH first allowing).
    await set_mode(hass, "acid", "auto")
    await run(hass, freezer, 60, ph=7.7, orp=620)
    assert doser.doses() == []
    assert _sensor(hass, "acid_status").state == "low_confidence"
    assert len(_other(notifications)) == 1  # once per incident

    def _about_ph() -> list[ServiceCall]:
        return [call for call in notifications if "pH probe" in call.data["title"]]

    # The reminder comes a day later, and says what to do.
    for minute in range(24 * 60):  # a live probe: its reading moves
        wobble = minute % 3
        await run(hass, freezer, 1, ph=7.7 + wobble / 50, orp=620 + wobble)
    assert len(_about_ph()) == 2
    reminder = _about_ph()[1].data["message"]
    assert "pH probe" in reminder
    assert "acid" in reminder
    assert "alibrate" in reminder

    # Acknowledged: no more reminders, but nothing is dosed on its readings.
    await _press(hass, "ph_acknowledge_probe")
    await run(hass, freezer, 20, ph=7.7, orp=620)
    # The probe is still not trusted: the sensor says so, acknowledged.
    probe = _binary(hass, "ph_probe_decalibrated")
    assert probe.state == "on"
    assert probe.attributes["acknowledged"] is True
    assert doser.doses() == []
    assert _sensor(hass, "acid_status").state == "low_confidence"

    # Calibrated: the acid is dosed again.
    await _call(hass, "log_calibration", probe="ph", kind="mid")
    await run(hass, freezer, 20, ph=7.7, orp=620)
    assert _binary(hass, "ph_probe_decalibrated").state == "off"
    assert [name for name, _ in doser.doses()] == ["acid_dose"]
    await run(hass, freezer, 6 * 60, ph=7.7, orp=700)
    assert len(_about_ph()) == 2


# --- frost -----------------------------------------------------------------


class TestFrost:
    """Below 3 °C the pump runs, whatever the plan says."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            CONF_FROST_PROTECTION: True,
            CONF_AIR_TEMPERATURE_SENSOR: AIR,
        }

    async def test_without_the_protocol_poolwise_runs_the_pump(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        freezer.move_to(datetime(2026, 1, 10, 3, 0, tzinfo=UTC))
        set_sources(hass, pump="off", manage="on", water="8.0")
        _air(hass, 6.0)
        await setup_entry(hass, mock_entry)
        await advance(hass, freezer, minutes=3)
        assert _binary(hass, "frost_protection").state == "off"
        assert switch_calls == []

        _air(hass, 2.5)
        await advance(hass, freezer, minutes=3)
        assert _binary(hass, "frost_protection").state == "on"
        assert hass.states.get(PUMP).state == "on"
        assert ("turn_on", PUMP) in [
            (c.service, c.data["entity_id"]) for c in switch_calls
        ]
        # Hysteresis: 3.5 °C is not over yet, and the pump keeps running.
        _air(hass, 3.5)
        await advance(hass, freezer, minutes=45)
        assert _binary(hass, "frost_protection").state == "on"
        assert hass.states.get(PUMP).state == "on"

        _air(hass, 4.5)
        await advance(hass, freezer, minutes=3)
        assert _binary(hass, "frost_protection").state == "off"
        assert hass.states.get(PUMP).state == "off"
        assert hass.states.get(MANAGE).state == "on"

    async def test_with_the_protocol_it_is_a_run_request(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        freezer.move_to(datetime(2026, 1, 10, 3, 0, tzinfo=UTC))
        set_sources(hass, pump="off", manage="on", water="8.0")
        _air(hass, 6.0)
        peer = FakeSolarSplit(hass)
        entry = _cooperative_entry(entry_options)
        await setup_entry(hass, entry)
        await advance(hass, freezer, minutes=3)
        assert not peer.of("run_request")

        _air(hass, 2.5)
        await advance(hass, freezer, minutes=3)
        request = peer.last("run_request")
        assert request["id"] == "frost"
        assert request["reason"] == "frost"
        assert request["action"] == "start"
        urgency = peer.last("urgency")
        assert urgency["kind"] == "frost"
        assert urgency["level"] == "critical"
        assert switch_calls == []
        assert hass.states.get(PUMP).state == "on"

        # Renewed while it freezes.
        await advance(hass, freezer, minutes=40)
        starts = [r for r in peer.of("run_request") if r["action"] == "start"]
        assert len(starts) >= 2

        _air(hass, 4.5)
        await advance(hass, freezer, minutes=3)
        assert peer.last("run_request") == {"id": "frost", "action": "cancel"}
        assert switch_calls == []


# --- water balance, CYA and safe to swim -----------------------------------


async def test_water_test_langelier_and_cya(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="700")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 30, ph=7.4, orp=700)
    assert _sensor(hass, "langelier_index").state == "unknown"
    assert float(_sensor(hass, "min_free_chlorine").state) == 1.0

    with pytest.raises(ServiceValidationError):
        await _call(hass, "log_water_test")
    await _call(
        hass,
        "log_water_test",
        ph=7.4,
        free_chlorine=1.5,
        total_alkalinity=100,
        calcium_hardness=250,
        cyanuric_acid=40,
    )
    await run(hass, freezer, 2, ph=7.4, orp=700)
    index = _sensor(hass, "langelier_index")
    assert float(index.state) == pytest.approx(-0.26, abs=0.02)
    assert index.attributes["state"] == "balanced"
    assert index.attributes["total_alkalinity"] == 100
    assert index.attributes["total_alkalinity_measured_at"] == (
        (START + timedelta(minutes=30)).isoformat()
    )
    for key, value in (("total_alkalinity", 100), ("calcium_hardness", 250)):
        number = hass.states.get(f"number.poolwise_reference_{key}")
        assert float(number.state) == value
        assert number.attributes["measured_at"] is not None
    # 7.5 % of the stabiliser.
    assert float(_sensor(hass, "min_free_chlorine").state) == 3.0
    # Only the chlorine the kit found short of that minimum is spoken of.
    assert _other(notifications) == []

    # Soft, acid water: corrosive, and it says so once.
    await _call(hass, "log_water_test", total_alkalinity=40, calcium_hardness=80)
    await run(hass, freezer, 2, ph=7.0, orp=700)
    index = _sensor(hass, "langelier_index")
    assert float(index.state) < -0.5
    assert index.attributes["state"] == "corrosive"
    assert "corrosive" in _messages(notifications)
    count = len(notifications)
    await run(hass, freezer, 30, ph=7.0, orp=700)
    assert len(notifications) == count

    # Too much stabiliser: a warning, and a higher minimum of chlorine.
    await _call(hass, "log_water_test", cyanuric_acid=80)
    await run(hass, freezer, 2, ph=7.0, orp=700)
    chlorine = _sensor(hass, "min_free_chlorine")
    assert float(chlorine.state) == 6.0
    assert chlorine.attributes["high"] is True
    assert "stabiliser" in _messages(notifications[count:])


async def test_the_water_test_is_asked_for_every_two_weeks(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="700")
    await setup_entry(hass, mock_entry)
    await _call(hass, "log_water_test", total_alkalinity=100, calcium_hardness=250)
    await advance(hass, freezer, minutes=5)
    assert notifications == []
    freezer.move_to(START + timedelta(days=14, minutes=10))
    await advance(hass, freezer, minutes=3)
    assert "water test" in _messages(notifications).lower()
    count = len(notifications)
    await advance(hass, freezer, minutes=30)
    assert len(notifications) == count


async def test_safe_to_swim(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="700")
    await setup_entry(hass, mock_entry)
    await run(hass, freezer, 20, ph=7.4, orp=700)
    swim = _binary(hass, "safe_to_swim")
    assert swim.state == "on"
    assert swim.attributes["reasons"] == []

    # The pH out of range.
    await run(hass, freezer, 3, ph=8.1, orp=700)
    swim = _binary(hass, "safe_to_swim")
    assert swim.state == "off"
    assert swim.attributes["reasons"] == ["ph_out_of_range"]
    await run(hass, freezer, 3, ph=7.4, orp=700)
    assert _binary(hass, "safe_to_swim").state == "on"

    # A dose: not until it has mixed.
    task = await call_dose(hass, product="acid", volume=100, duration_min=2)
    await run(hass, freezer, 1, ph=7.4, orp=700)
    assert _binary(hass, "safe_to_swim").state == "off"
    assert "recent_dose" in _binary(hass, "safe_to_swim").attributes["reasons"]
    await run(hass, freezer, 1, ph=7.4, orp=700)
    await doser.finish("acid", 100)
    await run(hass, freezer, 1, ph=7.4, orp=700)
    await task
    await run(hass, freezer, 20, ph=7.4, orp=700)
    assert _binary(hass, "safe_to_swim").state == "off"
    await run(hass, freezer, 15, ph=7.4, orp=700)
    assert _binary(hass, "safe_to_swim").state == "on"

    # A shock: not while it lasts.
    await _call(hass, "log_manual_dose", product="granular", amount=700)
    await run(hass, freezer, 40, ph=7.4, orp=790)
    swim = _binary(hass, "safe_to_swim")
    assert swim.state == "off"
    assert "shock" in swim.attributes["reasons"]


# --- chlorine by hand ------------------------------------------------------


NO_CHLORINE_PUMP = {
    CONF_CHLORINE_COUNTER: None,
    CONF_CHLORINE_PUMP_STATE: None,
    CONF_CHLORINE_DOSE_ACTION: None,
    CONF_CHLORINE_STOP_ACTION: None,
}


class TestGranular:
    """Granules, for a pool with no chlorine pump to count on."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, **NO_CHLORINE_PUMP}

    async def test_granules_are_suggested_and_logged(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="on", ph="7.4", orp="560")
        await setup_entry(hass, mock_entry)
        await _call(hass, "log_water_test", free_chlorine=0.0)
        await run(hass, freezer, 30, ph=7.4, orp=560)

        suggestion = _sensor(hass, "manual_suggestion")
        assert suggestion.state == "liquid"
        by_kind = {s["kind"]: s for s in suggestion.attributes["suggestions"]}
        # 2 ppm (the target) in 43 m3: 86 g of available chlorine, which is
        # 550 mL of hypochlorite at 13 % or 150 g of dichlor at 56 %.
        assert by_kind["liquid"]["amount"] == 550
        assert by_kind["liquid"]["reason"] == "no_pump"
        granular = by_kind["granular"]
        assert granular["product_type"] == "dichlor"
        assert granular["amount"] == 150
        assert granular["unit"] == "g"
        assert "150 g" in granular["text"]
        assert "150 g" in _text(hass)
        assert "150 g" in _messages(notifications)
        count = len(notifications)
        await run(hass, freezer, 30, ph=7.4, orp=560)
        assert len(notifications) == count  # said once

        with pytest.raises(ServiceValidationError) as error:
            await _call(hass, "log_manual_dose", product="granular")
        assert error.value.translation_key == "manual_amount_required"
        await _call(hass, "log_manual_dose", product="granular", amount=154)
        await run(hass, freezer, 2, ph=7.4, orp=560)
        # Logged: the suggestion is answered.
        assert _sensor(hass, "manual_suggestion").state == "none"
        # Dichlor leaves stabiliser behind: about 0.9 ppm per ppm of chlorine.
        chlorine = _sensor(hass, "min_free_chlorine")
        assert chlorine.attributes["estimated_added"] == pytest.approx(1.8, abs=0.2)

    async def test_no_stabilised_chlorine_with_too_much_stabiliser(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", ph="7.4", orp="560")
        await setup_entry(hass, mock_entry)
        await _call(hass, "log_water_test", cyanuric_acid=70, free_chlorine=0.0)
        await run(hass, freezer, 30, ph=7.4, orp=560)
        suggestion = _sensor(hass, "manual_suggestion")
        kinds = [s["kind"] for s in suggestion.attributes["suggestions"]]
        # Dichlor granules and tablets would add stabiliser: liquid only.
        assert kinds == ["liquid"]
        assert any("cyanuric" in step for step in suggestion.attributes["steps"])


class TestTablets:
    """Tablets in a floater: logged, counted down and replenished."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_TABLET_TYPE: "trichlor"}

    async def test_tablets(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="on", ph="7.4", orp="700")
        await setup_entry(hass, mock_entry)
        await _call(hass, "log_manual_dose", product="tablets", amount=2)
        await run(hass, freezer, 2, ph=7.4, orp=700)
        tablets = _sensor(hass, "tablets")
        assert float(tablets.state) == pytest.approx(2, abs=0.01)
        assert tablets.attributes["product_type"] == "trichlor"
        assert tablets.attributes["days_left"] == pytest.approx(7, abs=0.1)
        assert tablets.attributes["chlorine_ppm_per_day"] > 0

        # Half gone after half the time; the stabiliser builds up.
        freezer.move_to(START + timedelta(days=3, hours=12))
        await run(hass, freezer, 2, ph=7.4, orp=700)
        tablets = _sensor(hass, "tablets")
        assert float(tablets.state) == 2
        assert tablets.attributes["days_left"] == pytest.approx(3.5, abs=0.1)
        added = _sensor(hass, "min_free_chlorine").attributes["estimated_added"]
        assert added > 0

        # A day before they run out, a notice to put more in.
        freezer.move_to(START + timedelta(days=6, hours=6))
        await run(hass, freezer, 2, ph=7.4, orp=700)
        assert "tablets" in _messages(notifications).lower()
        count = len(notifications)
        await run(hass, freezer, 30, ph=7.4, orp=700)
        assert len(notifications) == count

        await _press(hass, "tablets_removed")
        assert float(_sensor(hass, "tablets").state) == 0

    async def test_tablets_are_suggested_in_a_heat_wave_unless_stabilised(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", water="31.0", ph="7.4", orp="700")
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 30, ph=7.4, orp=700)
        first = _sensor(hass, "manual_suggestion").attributes["suggestions"][0]
        assert first["kind"] == "tablets"
        assert first["reason"] == "heat"
        assert first["product_type"] == "trichlor"
        assert first["amount"] >= 1

        # Trichlor adds stabiliser: with 70 ppm of it, no more tablets.
        await _call(hass, "log_water_test", cyanuric_acid=70)
        await run(hass, freezer, 2, ph=7.4, orp=700)
        first = _sensor(hass, "manual_suggestion").attributes["suggestions"][0]
        assert first["kind"] == "liquid"
        assert first["amount"] is None
        assert "70" in first["text"]


# --- shock -----------------------------------------------------------------


async def test_a_shock_by_hand_waits_for_the_ph_and_the_night(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    doser: FakeDoser,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="640")
    hass.states.async_set("sun.sun", "above_horizon")
    await setup_entry(hass, mock_entry)
    await set_mode(hass, "chlorine", "auto")
    await run(hass, freezer, 20, ph=7.4, orp=640)

    await _press(hass, "shock")
    shock = _sensor(hass, "shock")
    assert shock.state == "pending"
    assert shock.attributes["cause"] == "action"
    await run(hass, freezer, 30, ph=7.4, orp=640)
    assert _sensor(hass, "shock").state == "pending"  # the sun is up

    await _press(hass, "cancel_shock")
    assert _sensor(hass, "shock").state == "idle"

    # Now: it does not wait for the night.
    await _call(hass, "shock", now=True)
    await run(hass, freezer, 5, ph=7.4, orp=640)
    shock = _sensor(hass, "shock")
    assert shock.state in ("dosing", "active")
    assert shock.attributes["total_ml"] > 0
    assert any(name == "chlorine_dose" for name, _ in doser.doses())
    assert _binary(hass, "safe_to_swim").state == "off"


# --- the filter ------------------------------------------------------------


async def test_filter_hours_and_filter_cleaned(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    notifications = async_mock_service(hass, "notify", "phone")
    freezer.move_to(START)
    set_sources(hass, pump="on", ph="7.4", orp="700")
    await setup_entry(hass, mock_entry)
    await advance(hass, freezer, hours=39)
    assert _binary(hass, "filter_needs_cleaning").state == "off"
    await advance(hass, freezer, hours=1, minutes=5)
    assert _binary(hass, "filter_needs_cleaning").state == "on"
    assert float(_sensor(hass, "filter_hours").state) == pytest.approx(40, abs=0.2)
    assert _sensor(hass, "filter_state").state == "clogged"
    assert "filter" in _messages(notifications).lower()
    count = len(notifications)
    await advance(hass, freezer, hours=1)
    assert len(notifications) == count

    await _press(hass, "filter_cleaned")
    assert _binary(hass, "filter_needs_cleaning").state == "off"
    assert float(_sensor(hass, "filter_hours").state) == 0
    await advance(hass, freezer, hours=24)
    assert float(_sensor(hass, "filter_days_since_cleaning").state) == pytest.approx(
        1.0, abs=0.01
    )


class TestPumpPower:
    """The power of the pump says whether water is moving."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_PUMP_POWER_SENSOR: POWER}

    async def _baseline(
        self, hass: HomeAssistant, freezer: FrozenDateTimeFactory
    ) -> None:
        """Three runs after a cleaning give the baseline."""
        await _press(hass, "filter_cleaned")
        for _ in range(3):
            hass.states.async_set(PUMP, "on")
            _power(hass, 750)
            await run(hass, freezer, 30, ph=7.4, orp=700)
            hass.states.async_set(PUMP, "off")
            _power(hass, 0)
            await run(hass, freezer, 5, ph=7.4, orp=700)

    async def test_no_flow_stops_everything(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
        switch_calls: list[ServiceCall],
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="off", ph="7.4", orp="700")
        _power(hass, 0)
        await setup_entry(hass, mock_entry)
        await self._baseline(hass, freezer)
        assert float(_sensor(hass, "pump_power_baseline").state) == pytest.approx(
            750, abs=5
        )
        assert _sensor(hass, "filter_state").state == "ok"

        hass.states.async_set(PUMP, "on")
        _power(hass, 750)
        await run(hass, freezer, 20, ph=7.9, orp=700)
        task = await call_dose(hass, product="acid", volume=200, duration_min=5)
        await run(hass, freezer, 1, ph=7.9, orp=700)
        assert len(doser.doses()) == 1
        stops = doser.names().count("acid_stop")

        # The pump is on and draws 30 W: it moves no water.
        _power(hass, 30)
        await run(hass, freezer, 3, ph=7.9, orp=700)
        assert doser.names().count("acid_stop") > stops
        stop = _binary(hass, "safety_stop")
        assert stop.state == "on"
        assert stop.attributes["reason"] == "no_flow"
        assert hass.states.get(PUMP).state == "off"
        assert ("turn_off", PUMP) in [
            (c.service, c.data["entity_id"]) for c in switch_calls
        ]
        assert _sensor(hass, "filter_state").state == "no_flow"
        assert _binary(hass, "safe_to_swim").state == "off"
        assert "30 W" in _messages(notifications)
        with pytest.raises(HomeAssistantError):
            await task

        # Nothing is dosed, and Boost does not start the pump.
        with pytest.raises(HomeAssistantError) as error:
            task = await call_dose(hass, product="acid", volume=100)
            await task
        assert error.value.translation_key == "dose_safety_stop"

        await _press(hass, "acknowledge_safety_stop")
        assert _binary(hass, "safety_stop").state == "off"

    async def test_switched_on_with_no_power_is_told_and_clears_by_itself(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
        switch_calls: list[ServiceCall],
    ) -> None:
        """The relay is switched on with the pump's own switch off: 0 W.

        One warning that says so, the relay goes off whenever it is switched
        on until the stop is acknowledged, and once the pump starts and
        draws as usual the warning goes by itself."""
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="off", ph="7.4", orp="700")
        _power(hass, 0)
        await setup_entry(hass, mock_entry)
        await self._baseline(hass, freezer)
        care = mock_entry.runtime_data.care
        assert _binary(hass, "safety_stop").attributes["detail"] is None

        hass.states.async_set(PUMP, "on")
        _power(hass, 0)
        await run(hass, freezer, 6, ph=7.4, orp=700)

        stop = _binary(hass, "safety_stop")
        assert stop.state == "on"
        assert stop.attributes["reason"] == "no_flow"
        assert stop.attributes["detail"] == "no_power"
        assert stop.attributes["power"] == 0
        assert stop.attributes["watching"] is False
        assert hass.states.get(PUMP).state == "off"
        assert "switched on and drew no power" in _text(hass)
        told = [
            call
            for call in notifications
            if call.data.get("title")
            == "PoolWise: the pump was switched on and drew no power"
        ]
        assert len(told) == 1
        assert "manual switch and the circuit breaker" in told[0].data["message"]

        # Switched on again and again: off each time, and not a word more.
        count = len(notifications)
        for _ in range(3):
            hass.states.async_set(PUMP, "on")
            await run(hass, freezer, 2, ph=7.4, orp=700)
            assert hass.states.get(PUMP).state == "off"
        assert len(notifications) == count
        assert _binary(hass, "safety_stop").attributes["detail"] == "no_power"

        # Acknowledged: the pump may run, and PoolWise watches its start.
        await _press(hass, "acknowledge_safety_stop")
        stop = _binary(hass, "safety_stop")
        assert stop.state == "off"
        assert stop.attributes["detail"] == "no_power"
        assert stop.attributes["watching"] is True
        assert care.stop_notice is not None

        # It starts and draws what it always did: the alarm is over.
        hass.states.async_set(PUMP, "on")
        _power(hass, 750)
        await run(hass, freezer, 5, ph=7.4, orp=700)
        stop = _binary(hass, "safety_stop")
        assert stop.state == "off"
        assert stop.attributes["detail"] is None
        assert stop.attributes["watching"] is False
        assert care.stop_notice is None
        assert hass.states.get(PUMP).state == "on"
        assert len(notifications) == count

    async def test_acknowledged_and_still_no_power_stops_again(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
        switch_calls: list[ServiceCall],
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="off", ph="7.4", orp="700")
        _power(hass, 0)
        await setup_entry(hass, mock_entry)
        await self._baseline(hass, freezer)

        hass.states.async_set(PUMP, "on")
        await run(hass, freezer, 6, ph=7.4, orp=700)
        assert _binary(hass, "safety_stop").state == "on"
        await _press(hass, "acknowledge_safety_stop")
        count = len(notifications)

        # The manual switch is still off: a new stop, told again.
        hass.states.async_set(PUMP, "on")
        await run(hass, freezer, 6, ph=7.4, orp=700)
        stop = _binary(hass, "safety_stop")
        assert stop.state == "on"
        assert stop.attributes["detail"] == "no_power"
        assert stop.attributes["watching"] is False
        assert len(notifications) == count + 1

    async def test_no_flow_is_a_safety_stop_for_solarsplit(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
        switch_calls: list[ServiceCall],
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="off", ph="7.4", orp="700")
        _power(hass, 0)
        peer = FakeSolarSplit(hass)
        entry = _cooperative_entry(entry_options)
        await setup_entry(hass, entry)
        await self._baseline(hass, freezer)

        hass.states.async_set(PUMP, "on")
        _power(hass, 750)
        await run(hass, freezer, 10, ph=7.4, orp=700)
        _power(hass, 30)
        await run(hass, freezer, 3, ph=7.4, orp=700)
        assert peer.last("safety_stop") == {"action": "stop", "reason": "no_flow"}
        stop = _binary(hass, "safety_stop")
        assert stop.state == "on"
        assert stop.attributes["stopped_by"] == "solarsplit"
        # SolarSplit stopped it: PoolWise does not switch anything.
        assert switch_calls == []
        assert hass.states.get(PUMP).state == "off"

        await _press(hass, "acknowledge_safety_stop")
        assert peer.last("safety_stop") == {"action": "release"}
        assert _binary(hass, "safety_stop").state == "off"

    async def test_a_slow_drop_is_a_clogged_filter(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        freezer.move_to(START)
        set_sources(hass, pump="off", ph="7.4", orp="700")
        _power(hass, 0)
        await setup_entry(hass, mock_entry)
        await self._baseline(hass, freezer)
        count = len(notifications)

        # Noise of 3 %: nothing. (A run more than 4 % over the one before
        # would ask whether the filter was cleaned: see test_by_hand.)
        for watts in (772, 743, 765, 730):
            hass.states.async_set(PUMP, "on")
            _power(hass, watts)
            await run(hass, freezer, 30, ph=7.4, orp=700)
            hass.states.async_set(PUMP, "off")
            _power(hass, 0)
            await run(hass, freezer, 5, ph=7.4, orp=700)
        assert _sensor(hass, "filter_state").state == "ok"
        assert len(notifications) == count

        # 10 % less, run after run: the filter is clogging up.
        for _ in range(4):
            hass.states.async_set(PUMP, "on")
            _power(hass, 675)
            await run(hass, freezer, 30, ph=7.4, orp=700)
            hass.states.async_set(PUMP, "off")
            _power(hass, 0)
            await run(hass, freezer, 5, ph=7.4, orp=700)
        assert _sensor(hass, "filter_state").state == "clogged"
        assert _binary(hass, "filter_needs_cleaning").state == "on"
        assert float(_sensor(hass, "pump_power_deviation").state) == pytest.approx(
            -10, abs=1.5
        )
        assert len(notifications) == count + 1
        assert _binary(hass, "safety_stop").state == "off"


# --- minimum recirculation -------------------------------------------------


class TestTurnover:
    """The guaranteed hours never go under one turnover a day."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        # 43 m3 at 5 m3/h: 8.6 h a turnover.
        return {**entry_options, CONF_PUMP_FLOW: 5.0}

    async def test_the_floor_in_winter(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(datetime(2026, 1, 10, 8, 0, tzinfo=UTC))
        set_sources(hass, pump="on", water="10.0")
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 30, ph=7.4, orp=700)
        assert float(_sensor(hass, "turnover_time").state) == pytest.approx(8.6)
        target = _sensor(hass, "guaranteed_hours")
        assert float(target.state) == 9.0  # 8.6 h, rounded up to half an hour
        assert target.attributes["reason"] == "turnover"
        turnovers = _sensor(hass, "turnovers_today")
        assert float(turnovers.state) >= 1.0
