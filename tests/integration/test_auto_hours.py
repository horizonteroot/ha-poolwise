"""Filtration modes: automatic hours from the weather and the water, manual."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import logging
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)
import voluptuous as vol

from custom_components.poolwise.const import (
    CONF_AIR_TEMPERATURE_SENSOR,
    CONF_IRRADIANCE_SENSOR,
    CONF_MIN_HOURS,
    CONF_NOTIFY_SERVICE,
    CONF_UV_SENSOR,
    CONF_WEATHER_ENTITY,
    CONF_WEATHER_MAX_INCREASE,
    DOMAIN,
    STORAGE_MINOR_VERSION,
    STORAGE_VERSION,
)

from .conftest import POOL, FakeDoser, run, set_mode, set_sources, setup_entry

START = datetime(2026, 7, 1, 5, 0, tzinfo=UTC)
AIR = "sensor.outdoor_temperature"
SUN = "sensor.solar_radiation"
UV = "sensor.uv_index"
WEATHER = "weather.home"
MODE = "select.poolwise_filtration_mode"
GUARANTEED = "sensor.poolwise_guaranteed_hours"
MAXIMUM = "sensor.poolwise_maximum_hours"


@pytest.fixture(autouse=True)
async def utc(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone("UTC")


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _hours(hass: HomeAssistant) -> float:
    return float(hass.states.get(GUARANTEED).state)


async def _select(hass: HomeAssistant, key: str, option: str) -> None:
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": f"select.poolwise_{key}", "option": option},
        blocking=True,
    )
    await hass.async_block_till_done()


async def _start(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    *,
    water: str = "16.0",
    mode: str | None = "automatic",
    start: datetime = START,
    ph: float = 7.4,
    orp: float = 700,
) -> None:
    """A pool whose water has been read: 16 degC is 8 h by the basic rule."""
    freezer.move_to(start)
    set_sources(hass, pump="on", water=water, ph=str(ph), orp=str(orp))
    await setup_entry(hass, entry)
    if mode is not None:
        await _select(hass, "filtration_mode", mode)
    await run(hass, freezer, 16, ph=ph, orp=orp)


async def _next_day(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, day: int
) -> None:
    freezer.move_to(datetime(2026, 7, day, 0, 2, tzinfo=UTC))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


class TestModes:
    """Automatic (default), automatic in shadow, basic and manual."""

    @pytest.mark.automatic_default
    async def test_automatic_is_the_default(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await _start(hass, mock_entry, freezer, mode=None)
        mode = hass.states.get(MODE)
        assert mode.state == "automatic"
        assert mode.attributes["options"] == [
            "automatic",
            "automatic_shadow",
            "basic",
            "manual",
        ]
        target = hass.states.get(GUARANTEED)
        assert target.attributes["mode"] == "automatic"
        assert target.attributes["reason"] == "automatic"

    async def test_the_four_modes(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        # An ORP under its band: the automatic mode adds an hour for it.
        await _start(hass, mock_entry, freezer, orp=600)
        assert _hours(hass) == 9.0
        assert hass.states.get(GUARANTEED).attributes["reason"] == "automatic"

        # In shadow it works the hours out and tells, but the rule applies.
        await _select(hass, "filtration_mode", "automatic_shadow")
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 8.0
        assert target.attributes["reason"] == "temperature"
        assert target.attributes["automatic_hours"] == 9.0
        text = _sensor(hass, "explanation").attributes["text"]
        assert "Automatic mode in shadow: it would filter 9 h instead of 8 h." in text

        await _select(hass, "filtration_mode", "basic")
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 8.0
        assert target.attributes["reason"] == "temperature"
        text = _sensor(hass, "explanation").attributes["text"]
        assert "Automatic mode in shadow" not in text

        await _select(hass, "filtration_mode", "manual")
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 6.0  # the default of Forced hours
        assert target.attributes["reason"] == "manual"
        assert hass.states.get("sensor.poolwise_filtration_reason").state == "manual"

    @pytest.mark.parametrize(
        ("stored", "mode"),
        [
            ("smart", "automatic"),
            ("smart_shadow", "automatic_shadow"),
            ("basic", "basic"),
        ],
    )
    async def test_the_modes_of_older_versions_are_migrated(
        self,
        hass: HomeAssistant,
        hass_storage: dict[str, Any],
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        stored: str,
        mode: str,
    ) -> None:
        hass_storage[f"{DOMAIN}.{mock_entry.entry_id}"] = {
            "version": STORAGE_VERSION,
            "minor_version": STORAGE_MINOR_VERSION,
            "key": f"{DOMAIN}.{mock_entry.entry_id}",
            "data": {
                "settings": {
                    "filtration_mode": stored,
                    "boost_duration": 3.5,
                    "energy_policy": "saving",
                    "acid_mode": "auto",
                }
            },
        }
        await _start(hass, mock_entry, freezer, mode=None)
        assert hass.states.get(MODE).state == mode
        # Nothing else of the configuration is lost.
        assert float(hass.states.get("number.poolwise_boost_duration").state) == 3.5
        assert hass.states.get("select.poolwise_energy_policy").state == "saving"
        assert hass.states.get("select.poolwise_acid_mode").state == "auto"
        assert _hours(hass) == 8.0


class TestManual:
    """Hours forced by the user, for a while or until changed."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_NOTIFY_SERVICE: "notify.phone"}

    async def _force(self, hass: HomeAssistant, **data: Any) -> None:
        await hass.services.async_call(
            DOMAIN, "set_filtration_hours", data, blocking=True
        )
        await hass.async_block_till_done()

    async def test_today_only_and_back_to_the_mode_before(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        await _start(hass, mock_entry, freezer)
        assert _hours(hass) == 8.0

        await self._force(hass, hours=4, duration="today")
        assert hass.states.get(MODE).state == "manual"
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 4.0
        # The maximum is the forced hours plus the solar extra.
        assert float(hass.states.get(MAXIMUM).state) == 6.0
        attributes = target.attributes
        assert attributes["reason"] == "manual"
        assert attributes["mode"] == "manual"
        assert attributes["forced_hours"] == 4.0
        assert attributes["forced_duration"] == "today"
        assert attributes["forced_until"] == "2026-07-02T00:00:00+00:00"
        assert attributes["previous_mode"] == "automatic"
        assert attributes["summary"] == "4 h forced by hand until 02/07 00:00"
        assert float(hass.states.get("number.poolwise_forced_hours").state) == 4.0
        assert hass.states.get("select.poolwise_forced_duration").state == "today"
        text = _sensor(hass, "explanation").attributes["text"]
        assert "4 h forced by hand until 02/07 00:00." in text
        assert not notifications

        await _next_day(hass, freezer, 2)
        assert hass.states.get(MODE).state == "automatic"
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 8.0
        assert target.attributes["reason"] == "automatic"
        assert target.attributes["forced_hours"] is None
        assert len(notifications) == 1
        assert notifications[0].data["title"] == "PoolWise: forced hours over"
        assert "4 h a day" in notifications[0].data["message"]
        assert "Automatic mode" in notifications[0].data["message"]

    async def test_a_number_of_days(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        await _start(hass, mock_entry, freezer, mode="basic")
        await self._force(hass, hours=10.5, duration="days", days=3)
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 10.5
        assert target.attributes["forced_until"] == "2026-07-04T00:00:00+00:00"
        assert float(hass.states.get("number.poolwise_forced_days").state) == 3

        await _next_day(hass, freezer, 3)  # the third and last day
        assert hass.states.get(MODE).state == "manual"
        assert _hours(hass) == 10.5
        assert float(hass.states.get(MAXIMUM).state) == 12.5
        assert not notifications

        await _next_day(hass, freezer, 4)
        # Back to the mode in use before, whichever it was.
        assert hass.states.get(MODE).state == "basic"
        assert _hours(hass) == 8.0
        assert len(notifications) == 1
        assert "Basic (T/2)" in notifications[0].data["message"]

    async def test_until_changed_from_the_entities(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        notifications = async_mock_service(hass, "notify", "phone")
        await _start(hass, mock_entry, freezer)
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": "number.poolwise_forced_hours", "value": 5},
            blocking=True,
        )
        assert _hours(hass) == 8.0  # nothing is forced yet
        await _select(hass, "filtration_mode", "manual")
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 5.0
        assert target.attributes["forced_until"] is None
        assert target.attributes["forced_duration"] == "until_changed"
        assert target.attributes["summary"] == "5 h forced by hand"

        # A change of the number is taken at once.
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": "number.poolwise_forced_hours", "value": 0},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert _hours(hass) == 0.0
        assert float(hass.states.get(MAXIMUM).state) == 2.0

        await _next_day(hass, freezer, 20)
        assert hass.states.get(MODE).state == "manual"
        assert _hours(hass) == 0.0

        await hass.services.async_call(DOMAIN, "resume_auto", {}, blocking=True)
        await hass.async_block_till_done()
        assert hass.states.get(MODE).state == "automatic"
        assert hass.states.get(GUARANTEED).attributes["reason"] != "manual"
        # Asked for by the user: nothing to tell (the routine check of the
        # probes that comes due over these days is a task of its own).
        assert not [
            n
            for n in notifications
            if n.data["title"]
            not in ("PoolWise: a task for you", "PoolWise: task still open")
        ]

    async def test_the_duration_can_be_changed_while_forced(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await _start(hass, mock_entry, freezer)
        await self._force(hass, hours=4)
        assert hass.states.get(GUARANTEED).attributes["forced_until"] is None
        await _select(hass, "forced_duration", "today")
        target = hass.states.get(GUARANTEED)
        assert target.attributes["forced_until"] == "2026-07-02T00:00:00+00:00"
        await _next_day(hass, freezer, 2)
        assert hass.states.get(MODE).state == "automatic"

    async def test_the_action_checks_its_values(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await _start(hass, mock_entry, freezer)
        for data in ({"hours": 25}, {"hours": 4, "duration": "forever"}, {}):
            with pytest.raises(vol.Invalid):
                await self._force(hass, **data)
        assert hass.states.get(MODE).state == "automatic"


class TestExtrasOverManual:
    """The urgent chemistry over the forced hours, allowed or not."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, **POOL}

    async def _winter(
        self,
        hass: HomeAssistant,
        entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        extras: bool,
    ) -> None:
        """A very high pH in cold water: the acid needs more than two hours."""
        freezer.move_to(datetime(2026, 12, 17, 9, 0, tzinfo=UTC))
        set_sources(hass, pump="on", water="13.4", ph="8.54")
        await setup_entry(hass, entry)
        await set_mode(hass, "acid", "auto")
        if not extras:
            await hass.services.async_call(
                "switch",
                "turn_off",
                {"entity_id": "switch.poolwise_manual_quality_extras"},
                blocking=True,
            )
        await hass.services.async_call(
            DOMAIN, "set_filtration_hours", {"hours": 2}, blocking=True
        )
        await run(hass, freezer, 16, ph=8.54, orp=700)

    async def test_allowed_by_default(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        await self._winter(hass, mock_entry, freezer, extras=True)
        assert hass.states.get("switch.poolwise_manual_quality_extras").state == "on"
        urgency = hass.states.get("binary_sensor.poolwise_urgency")
        assert urgency.attributes["extra_hours_needed"] == 0.5
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 2.5
        assert target.attributes["reason"] == "chemistry"
        assert target.attributes["forced_hours"] == 2.0
        assert target.attributes["quality_extras_in_manual"] is True
        assert float(hass.states.get(MAXIMUM).state) == 4.5

    async def test_not_allowed(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        await self._winter(hass, mock_entry, freezer, extras=False)
        # The water still asks for them, and the urgency says so.
        urgency = hass.states.get("binary_sensor.poolwise_urgency")
        assert urgency.state == "on"
        assert urgency.attributes["extra_hours_needed"] == 0.5
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 2.0
        assert target.attributes["reason"] == "manual"
        assert target.attributes["quality_extras_in_manual"] is False
        assert float(hass.states.get(MAXIMUM).state) == 4.0

    async def test_the_automatic_mode_does_not_count_the_ph_twice(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        freezer.move_to(datetime(2026, 12, 17, 9, 0, tzinfo=UTC))
        set_sources(hass, pump="on", water="13.4", ph="8.54")
        await setup_entry(hass, mock_entry)
        await set_mode(hass, "acid", "auto")
        await _select(hass, "filtration_mode", "automatic")
        await run(hass, freezer, 16, ph=8.54, orp=700)
        # Half an hour for the pH out of range, in which the third dose of
        # acid fits: the chemistry extra has nothing left to add.
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 2.5
        assert target.attributes["quality_adjustment"] == 0.5
        assert target.attributes["quality_reasons"] == ["ph_out_of_range"]
        assert target.attributes["urgency_hours_guaranteed"] == 0
        urgency = hass.states.get("binary_sensor.poolwise_urgency")
        assert urgency.attributes["extra_hours_needed"] == 0


class TestUvIndex:
    """A station with a UV index and an air temperature sensor."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {
            **entry_options,
            CONF_UV_SENSOR: UV,
            CONF_AIR_TEMPERATURE_SENSOR: AIR,
        }

    def _station(self, hass: HomeAssistant, uv: float, air: float) -> None:
        hass.states.async_set(UV, str(uv), {"unit_of_measurement": "UV index"})
        hass.states.async_set(AIR, str(air), {"unit_of_measurement": "°C"})

    @pytest.mark.usefixtures("entity_registry_enabled_by_default")
    async def test_the_factor_and_its_breakdown(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        self._station(hass, 9.0, 34.0)
        await _start(hass, mock_entry, freezer)
        target = hass.states.get(GUARANTEED)
        # 8 h of the water at 16 degC, 30 % more for the UV index and 10 %
        # more for the heat: 11.2 h, to the half hour.
        assert float(target.state) == 11.0
        assert float(hass.states.get(MAXIMUM).state) == 13.0
        attributes = target.attributes
        assert attributes["mode"] == "automatic"
        assert attributes["base_hours"] == 8.0
        assert attributes["base_reason"] == "temperature"
        assert attributes["weather_factor"] == 1.4
        assert attributes["weather_basis"] == "uv"
        assert attributes["weather_level"] == "high"
        assert attributes["weather_available"] is True
        assert attributes["radiation_increase"] == 30.0
        assert attributes["air_increase"] == 10.0
        assert attributes["learned_adjustment"] == 0.0
        assert attributes["uv_max_expected"] == 9.0
        assert attributes["air_max_expected"] == 34.0
        assert attributes["irradiation_expected"] is None
        assert attributes["quality_adjustment"] == 0
        assert attributes["quality_reasons"] == []
        assert attributes["automatic_hours"] == 11.0
        assert attributes["limit"] is None
        assert attributes["forced_hours"] is None
        assert attributes["forced_until"] is None
        assert attributes["summary"] == "11 h: water at 16 °C, UV 9 and 34 °C max"
        text = _sensor(hass, "explanation").attributes["text"]
        assert "11 h: water at 16 °C, UV 9 and 34 °C max." in text

        assert float(_sensor(hass, "uv_max_today").state) == 9.0
        assert float(_sensor(hass, "air_temperature_max_today").state) == 34.0
        source = _sensor(hass, "weather_source")
        assert source.state == "sensor"
        assert source.attributes["uv_index"] == "sensor"
        assert source.attributes["uv_index_entity"] == UV
        assert source.attributes["air_temperature"] == "sensor"
        assert source.attributes["irradiance"] == "none"

    async def test_in_spanish(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        hass.config.language = "es"
        self._station(hass, 9.0, 34.0)
        await _start(hass, mock_entry, freezer)
        summary = hass.states.get(GUARANTEED).attributes["summary"]
        assert summary == "11 h: agua a 16 °C, UV 9 y 34 °C de máxima"

    async def test_a_mild_day_changes_nothing(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        self._station(hass, 3.0, 24.0)
        await _start(hass, mock_entry, freezer)
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 8.0
        assert target.attributes["weather_factor"] == 1.0
        assert target.attributes["weather_level"] == "low"

    async def test_the_day_gets_sunnier_with_time_ahead(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        self._station(hass, 2.0, 22.0)
        await _start(hass, mock_entry, freezer)
        assert _hours(hass) == 8.0
        # 05:16 and the deadline at 17:00: the 10.5 h still fit.
        self._station(hass, 9.0, 22.0)
        await run(hass, freezer, 2, ph=7.4, orp=700)
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 10.5
        assert target.attributes["pending_hours"] == 0
        assert float(hass.states.get(MAXIMUM).state) == 12.5

        # The clouds come back: what was added with time ahead stays.
        self._station(hass, 1.0, 22.0)
        await run(hass, freezer, 30, ph=7.4, orp=700)
        assert _hours(hass) == 10.5

    async def test_the_day_gets_sunnier_too_late(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        self._station(hass, 2.0, 22.0)
        start = datetime(2026, 7, 1, 14, 0, tzinfo=UTC)
        await _start(hass, mock_entry, freezer, start=start)
        assert _hours(hass) == 8.0
        # 14:16, under three hours to the deadline: the 2.5 h more that the
        # sun asks for cannot be promised. They are offered with surplus.
        self._station(hass, 9.0, 22.0)
        await run(hass, freezer, 2, ph=7.4, orp=700)
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 8.0
        assert target.attributes["automatic_hours"] == 10.5
        assert target.attributes["pending_hours"] == 2.5
        assert float(hass.states.get(MAXIMUM).state) == 12.5

    async def test_sensors_that_stop_reporting(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        hass.states.async_set(UV, "unavailable")
        hass.states.async_set(AIR, "unavailable")
        with caplog.at_level(logging.WARNING):
            await _start(hass, mock_entry, freezer)
            await run(hass, freezer, 30, ph=7.4, orp=700)
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 8.0
        assert target.attributes["weather_available"] is False
        warnings = [r for r in caplog.records if "No weather data" in r.message]
        assert len(warnings) == 1
        assert warnings[0].levelno == logging.WARNING


class TestCoefficients:
    """The coefficients of the factor are options."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_UV_SENSOR: UV, CONF_WEATHER_MAX_INCREASE: 50.0}

    async def test_the_sun_adds_what_the_options_say(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        hass.states.async_set(UV, "9.0", {"unit_of_measurement": "UV index"})
        await _start(hass, mock_entry, freezer)
        assert _hours(hass) == 12.0  # 8 h and half as much again
        assert hass.states.get(GUARANTEED).attributes["weather_factor"] == 1.5


class TestIrradiance:
    """A station with a solar radiation sensor: the irradiation of the day."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_IRRADIANCE_SENSOR: SUN}

    async def test_the_irradiation_is_added_up_and_used(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        hass.states.async_set(SUN, "900", {"unit_of_measurement": "W/m²"})
        await _start(hass, mock_entry, freezer)
        environment = mock_entry.runtime_data.environment
        # A quarter of an hour at 900 W/m2.
        assert environment.irradiation_today == pytest.approx(0.24, abs=0.02)
        target = hass.states.get(GUARANTEED)
        assert target.attributes["weather_basis"] == "irradiation"
        assert target.attributes["weather_factor"] == 1.0
        assert float(target.state) == 8.0

        # With no forecast the day is taken to be at least like yesterday.
        environment.yesterday = {"irradiation": 7.4}
        await run(hass, freezer, 2, ph=7.4, orp=700)
        target = hass.states.get(GUARANTEED)
        assert target.attributes["irradiation_expected"] == 7.4
        assert target.attributes["weather_factor"] == 1.3
        assert float(target.state) == 10.5
        assert target.attributes["summary"] == (
            "10.5 h: water at 16 °C and 7.4 kWh/m² of sun"
        )

    async def test_between_the_two_references(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        hass.states.async_set(SUN, "500", {"unit_of_measurement": "W/m²"})
        await _start(hass, mock_entry, freezer)
        mock_entry.runtime_data.environment.yesterday = {"irradiation": 5.5}
        await run(hass, freezer, 2, ph=7.4, orp=700)
        target = hass.states.get(GUARANTEED)
        assert target.attributes["weather_factor"] == 1.15
        assert float(target.state) == 9.0  # 9.2 h to the half hour


class TestWeatherEntityOnly:
    """No station: the weather entity and its forecast."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_WEATHER_ENTITY: WEATHER}

    @pytest.mark.usefixtures("entity_registry_enabled_by_default")
    async def test_now_and_the_forecast_of_the_rest_of_the_day(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        async def _forecasts(call: ServiceCall) -> dict[str, Any]:
            if call.data["type"] != "hourly":
                return {WEATHER: {"forecast": []}}
            items = []
            for hour in range(48):
                at = START + timedelta(hours=hour)
                today = at.day == 1
                items.append(
                    {
                        "datetime": at.isoformat(),
                        "temperature": (35.0 if at.hour == 15 else 24.0)
                        - (0 if today else 4),
                        "uv_index": (9.0 if today else 5.0) if at.hour == 13 else 2.0,
                        "cloud_coverage": 10.0,
                    }
                )
            return {WEATHER: {"forecast": items}}

        hass.services.async_register(
            "weather",
            "get_forecasts",
            _forecasts,
            supports_response=SupportsResponse.ONLY,
        )
        hass.states.async_set(
            WEATHER,
            "sunny",
            {
                "temperature": 22.0,
                "temperature_unit": "°C",
                "uv_index": 1.0,
                "cloud_coverage": 10.0,
            },
        )
        await _start(hass, mock_entry, freezer)
        await hass.async_block_till_done(wait_background_tasks=True)
        await run(hass, freezer, 1, ph=7.4, orp=700)

        target = hass.states.get(GUARANTEED)
        attributes = target.attributes
        # Early in the morning: the day is what the forecast expects of it.
        assert attributes["uv_max_expected"] == 9.0
        assert attributes["air_max_expected"] == 35.0
        assert attributes["weather_basis"] == "uv"
        assert attributes["weather_factor"] == 1.4
        assert float(target.state) == 11.0
        assert attributes["summary"] == "11 h: water at 16 °C, UV 9 and 35 °C max"

        source = _sensor(hass, "weather_source")
        assert source.state == "weather"
        assert source.attributes["air_temperature"] == "weather"
        assert source.attributes["air_temperature_entity"] == WEATHER
        assert source.attributes["uv_index"] == "weather"
        assert source.attributes["forecast"] == "hourly"
        assert float(_sensor(hass, "uv_max_today").state) == 1.0
        assert float(_sensor(hass, "air_temperature_max_today").state) == 22.0
        tomorrow = _sensor(hass, "forecast_tomorrow")
        assert float(tomorrow.state) == 31.0
        assert tomorrow.attributes["uv_max"] == 5.0
        assert tomorrow.attributes["forecast_type"] == "hourly"


class TestNoWeather:
    """Nothing about the weather: the base and the quality of the water."""

    async def test_base_plus_quality_and_one_notice(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        with caplog.at_level(logging.INFO):
            await _start(hass, mock_entry, freezer, orp=600)
            await run(hass, freezer, 30, ph=7.4, orp=600)
        target = hass.states.get(GUARANTEED)
        attributes = target.attributes
        assert attributes["weather_available"] is False
        assert attributes["weather_factor"] == 1.0
        assert attributes["weather_basis"] is None
        assert attributes["quality_adjustment"] == 1.0
        assert attributes["quality_reasons"] == ["orp_low"]
        assert float(target.state) == 9.0
        assert attributes["summary"] == "9 h: water at 16 °C and ORP low"
        notices = [r for r in caplog.records if "No weather data" in r.message]
        assert len(notices) == 1
        # Nothing is set: it is told, not warned about.
        assert notices[0].levelno == logging.INFO
        assert hass.states.get("sensor.poolwise_weather_source") is None


class TestQuality:
    """The water adds hours, and gives some back after stable days."""

    async def test_ph_out_of_range_adds(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await _start(hass, mock_entry, freezer, ph=7.9)
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 8.5
        assert target.attributes["quality_reasons"] == ["ph_out_of_range"]

    async def test_a_falling_orp_adds(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await _start(hass, mock_entry, freezer, orp=740)
        assert _hours(hass) == 8.0
        await run(hass, freezer, 125, ph=7.4, orp=690)
        target = hass.states.get(GUARANTEED)
        # Still inside its band, but 50 mV down in two hours.
        assert target.attributes["quality_reasons"] == ["orp_falling"]
        assert float(target.state) == 8.5

    async def test_stable_days_take_an_hour_away(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await _stable(hass, mock_entry, freezer)
        target = hass.states.get(GUARANTEED)
        assert target.attributes["quality_adjustment"] == -1.0
        assert target.attributes["quality_reasons"] == ["stable"]
        assert target.attributes["stable_days"] == 7
        assert float(target.state) == 7.0
        assert target.attributes["summary"] == (
            "7 h: water at 16 °C and water stable for days"
        )


async def _stable(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """A week of stable water, in range today too, and the day worked out."""
    await _start(hass, entry, freezer, mode="basic")
    entry.runtime_data.hours.stable_days = 7
    await _select(hass, "filtration_mode", "automatic")


class TestMinimum:
    """What the stable days take away stops at the minimum hours."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, CONF_MIN_HOURS: 8.0}

    async def test_never_under_the_minimum_hours(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await _stable(hass, mock_entry, freezer)
        target = hass.states.get(GUARANTEED)
        assert float(target.state) == 8.0
        assert target.attributes["quality_adjustment"] == -1.0
        assert target.attributes["limit"] == "minimum"
        assert "the minimum hours" in target.attributes["summary"]


class TestTurnover:
    """Never under one full turnover of the water."""

    @pytest.fixture
    def entry_options(self, entry_options: dict[str, Any]) -> dict[str, Any]:
        return {**entry_options, **POOL, "pump_flow": 5.0}

    async def test_the_floor_holds_in_the_automatic_mode(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        await _stable(hass, mock_entry, freezer)
        target = hass.states.get(GUARANTEED)
        floor = target.attributes["turnover_floor_hours"]
        assert floor > 7.0
        assert float(target.state) >= floor
        assert target.attributes["limit"] == "turnover"
