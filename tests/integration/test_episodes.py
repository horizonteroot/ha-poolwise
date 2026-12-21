"""Weather episodes: the sources, what is detected and what the plan does."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import itertools
import logging
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.poolwise.const import (
    CONF_AEMET_API_KEY,
    CONF_AEMET_ZONE,
    CONF_BACKWASH_SECONDS,
    CONF_CLEANING_HOLD_HOURS,
    CONF_COOPERATIVE,
    CONF_FROST_PROTECTION,
    CONF_POOL_COVER,
    CONF_RAIN_SENSOR,
    CONF_RINSE_SECONDS,
    CONF_WEATHER_ALERT_ENTITIES,
    CONF_WEATHER_DUST,
    CONF_WEATHER_DUST_THRESHOLD,
    CONF_WEATHER_ENTITY,
    CONF_WEATHER_GUST,
    CONF_WEATHER_RAIN_HOUR,
    CONF_WEATHER_STORM_STOP,
    CONFIG_ENTRY_MINOR_VERSION,
    CONFIG_ENTRY_VERSION,
    DOMAIN,
)
from custom_components.poolwise.weather_sources import AEMET_URL, DUST_URL

from ..model.test_episodes import CAP
from .conftest import (
    PUMP,
    FakeDoser,
    advance,
    run,
    set_mode,
    set_sources,
    setup_entry,
)
from .solarsplit import FakeSolarSplit

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
WEATHER = "weather.home"
RAIN = "sensor.rain_rate"
ALERT = "binary_sensor.meteoalarm"

Special = dict[int, dict[str, Any]]


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """A weather entity and a rain gauge."""
    return {**entry_options, CONF_WEATHER_ENTITY: WEATHER, CONF_RAIN_SENSOR: RAIN}


def _forecast(hass: HomeAssistant, special: Special | None = None) -> list[ServiceCall]:
    """A weather entity with a quiet forecast, but for the hours given."""
    calls: list[ServiceCall] = []
    special = special or {}

    async def _forecasts(call: ServiceCall) -> dict[str, Any]:
        calls.append(call)
        if call.data["type"] != "hourly":
            return {WEATHER: {"forecast": []}}
        items = []
        for offset in range(72):
            item = {
                "datetime": (START + timedelta(hours=offset)).isoformat(),
                "temperature": 24.0,
                "precipitation": 0.0,
                "precipitation_probability": 0,
                "wind_speed": 10.0,
                "condition": "sunny",
            }
            item.update(special.get(offset, {}))
            items.append(item)
        return {WEATHER: {"forecast": items}}

    hass.services.async_register(
        "weather", "get_forecasts", _forecasts, supports_response=SupportsResponse.ONLY
    )
    _sky(hass, "sunny")
    _rain(hass, 0.0)
    return calls


def _sky(hass: HomeAssistant, condition: str) -> None:
    hass.states.async_set(
        WEATHER,
        condition,
        {
            "temperature": 24.0,
            "temperature_unit": "°C",
            "wind_speed_unit": "km/h",
            "precipitation_unit": "mm",
        },
    )


def _rain(hass: HomeAssistant, rate: float) -> None:
    hass.states.async_set(RAIN, str(rate), {"unit_of_measurement": "mm/h"})


def _dust_payload(special: dict[int, float]) -> dict[str, Any]:
    times = [int((START + timedelta(hours=h)).timestamp()) for h in range(96)]
    return {
        "hourly": {
            "time": times,
            "dust": [special.get(h, 12.0) for h in range(96)],
            "aerosol_optical_depth": [0.2 for _ in range(96)],
        }
    }


def _sensor(hass: HomeAssistant, key: str):
    return hass.states.get(f"sensor.poolwise_{key}")


def _risk(hass: HomeAssistant):
    return _sensor(hass, "weather_risk")


def _episodes(hass: HomeAssistant) -> list[dict[str, Any]]:
    return _risk(hass).attributes["episodes"]


def _tasks(hass: HomeAssistant) -> list[dict[str, Any]]:
    return _sensor(hass, "open_tasks").attributes["tasks"]


async def _settle(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Let the sources answer and the plan follow."""
    await run(hass, freezer, 1, ph=7.4, orp=700)
    await hass.async_block_till_done(wait_background_tasks=True)
    await run(hass, freezer, 1, ph=7.4, orp=700)


POURING = {
    "precipitation": 14.0,
    "precipitation_probability": 90,
    "condition": "pouring",
}


# --- the sources -------------------------------------------------------------
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
class TestSources:
    """Every source is optional, and one that fails breaks nothing."""

    async def test_nothing_configured_is_no_risk(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        options = {k: v for k, v in entry_options.items() if k != CONF_WEATHER_ENTITY}
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="PoolWise",
            version=CONFIG_ENTRY_VERSION,
            minor_version=CONFIG_ENTRY_MINOR_VERSION,
            data={"name": "PoolWise"},
            options=options,
        )
        await setup_entry(hass, entry)
        await _settle(hass, freezer)
        assert _risk(hass).state == "none"
        assert _episodes(hass) == []
        assert _risk(hass).attributes["summary"] is None

    async def test_heavy_rain_from_the_forecast(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _forecast(hass, {10: POURING, 11: POURING})
        await setup_entry(hass, mock_entry)
        await _settle(hass, freezer)

        assert _risk(hass).state == "medium"
        (episode,) = _episodes(hass)
        assert episode["kind"] == "heavy_rain"
        assert episode["phase"] == "before"
        assert episode["reason"].startswith("Heavy rain today: ")
        assert "up to 14 mm/h" in episode["reason"]
        assert any(
            "Nothing is dosed while it rains" in line for line in episode["plan"]
        )
        assert _risk(hass).attributes["summary"] == "Plan adjusted: heavy rain today"
        assert (
            "Plan adjusted: heavy rain today."
            in (_sensor(hass, "explanation").attributes["text"])
        )
        sources = _risk(hass).attributes["sources"]
        assert sources["forecast"]["ok"] is True

    async def test_mud_rain_from_the_dust_forecast(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
        aioclient_mock: AiohttpClientMocker,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _forecast(
            hass,
            {30: {"precipitation": 1.2, "precipitation_probability": 70}},
        )
        aioclient_mock.get(
            DUST_URL, json=_dust_payload({h: 260.0 for h in range(24, 36)})
        )
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="PoolWise",
            version=CONFIG_ENTRY_VERSION,
            minor_version=CONFIG_ENTRY_MINOR_VERSION,
            data={"name": "PoolWise"},
            options={**entry_options, CONF_WEATHER_DUST: True},
        )
        await setup_entry(hass, entry)
        await _settle(hass, freezer)

        kinds = {episode["kind"]: episode for episode in _episodes(hass)}
        assert set(kinds) == {"mud_rain"}
        assert kinds["mud_rain"]["level"] == "medium"
        assert "dust at 260 µg/m³" in kinds["mud_rain"]["reason"]
        assert kinds["mud_rain"]["reason"].startswith("Mud rain tomorrow")
        # The location is sent rounded, and nothing else about the house.
        ((_, url, _, _),) = [
            call for call in aioclient_mock.mock_calls if "open-meteo" in str(call[1])
        ]
        assert len(url.query["latitude"].split(".")[-1]) <= 2
        assert len(url.query["longitude"].split(".")[-1]) <= 2
        assert set(url.query) == {
            "latitude",
            "longitude",
            "hourly",
            "forecast_days",
            "timeformat",
            "timezone",
        }
        # Asked every three hours at most.
        await advance(hass, freezer, minutes=170)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert aioclient_mock.call_count == 1
        await advance(hass, freezer, minutes=15)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert aioclient_mock.call_count == 2

    async def test_a_source_that_fails_is_left_out_and_logged_once(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
        aioclient_mock: AiohttpClientMocker,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _forecast(hass, {10: POURING})
        aioclient_mock.get(DUST_URL, status=503)
        aioclient_mock.get(f"{AEMET_URL}/72", exc=TimeoutError())
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="PoolWise",
            version=CONFIG_ENTRY_VERSION,
            minor_version=CONFIG_ENTRY_MINOR_VERSION,
            data={"name": "PoolWise"},
            options={
                **entry_options,
                CONF_WEATHER_DUST: True,
                CONF_AEMET_API_KEY: "example-key",
                CONF_AEMET_ZONE: "722802",
            },
        )
        with caplog.at_level(logging.INFO):
            await setup_entry(hass, entry)
            await _settle(hass, freezer)
            # The forecast still gives its episode.
            assert [e["kind"] for e in _episodes(hass)] == ["heavy_rain"]
            sources = _risk(hass).attributes["sources"]
            assert sources["forecast"]["ok"] is True
            assert sources["dust"]["ok"] is False
            assert sources["aemet"]["ok"] is False
            assert sources["dust"]["error"]

            # Asked again many times, still failing: nothing more in the log.
            await advance(hass, freezer, hours=7)
            await hass.async_block_till_done(wait_background_tasks=True)
            assert aioclient_mock.call_count >= 6
            failed = [r for r in caplog.records if "failed" in r.getMessage()]
            assert sorted(r.args[0] for r in failed) == ["aemet", "dust"]
            assert all(r.levelno == logging.WARNING for r in failed)
            assert not [r for r in caplog.records if r.levelno >= logging.ERROR]
            assert "example-key" not in caplog.text

            # It works again: said once, and used.
            aioclient_mock.clear_requests()
            aioclient_mock.get(DUST_URL, json=_dust_payload({}))
            aioclient_mock.get(f"{AEMET_URL}/72", exc=TimeoutError())
            await advance(hass, freezer, hours=3, minutes=5)
            await hass.async_block_till_done(wait_background_tasks=True)
            assert _risk(hass).attributes["sources"]["dust"]["ok"] is True
            again = [
                r
                for r in caplog.records
                if r.levelno == logging.INFO and "works again" in r.getMessage()
            ]
            assert [r.args[0] for r in again] == ["dust"]

    async def test_official_warnings_from_an_entity_and_from_aemet(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
        aioclient_mock: AiohttpClientMocker,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _forecast(hass)
        hass.states.async_set(
            ALERT,
            "on",
            {
                "awareness_type": "1; wind",
                "awareness_level": "2; yellow; Moderate",
                "onset": (START + timedelta(hours=30)).isoformat(),
                "expires": (START + timedelta(hours=40)).isoformat(),
                "headline": "Yellow wind warning",
            },
        )
        data_url = "https://opendata.aemet.es/opendata/sh/example"
        aioclient_mock.get(f"{AEMET_URL}/72", json={"estado": 200, "datos": data_url})
        aioclient_mock.get(data_url, content=CAP)
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="PoolWise",
            version=CONFIG_ENTRY_VERSION,
            minor_version=CONFIG_ENTRY_MINOR_VERSION,
            data={"name": "PoolWise"},
            options={
                **entry_options,
                CONF_WEATHER_ALERT_ENTITIES: [ALERT],
                CONF_AEMET_API_KEY: "example-key",
                CONF_AEMET_ZONE: "722802",
            },
        )
        await setup_entry(hass, entry)
        await _settle(hass, freezer)

        kinds = {episode["kind"]: episode for episode in _episodes(hass)}
        assert set(kinds) == {"heavy_rain", "wind"}
        assert kinds["heavy_rain"]["level"] == "high"  # orange, from AEMET
        assert kinds["heavy_rain"]["sources"] == ["alert"]
        assert "orange warning" in kinds["heavy_rain"]["reason"]
        assert kinds["wind"]["level"] == "medium"  # yellow, from the entity
        alerts = _risk(hass).attributes["alerts"]
        assert {alert["source"] for alert in alerts} == {"aemet", ALERT}
        # The key travels in a header, never in the address.
        aemet = [c for c in aioclient_mock.mock_calls if "avisos_cap" in str(c[1])]
        assert aemet and "example-key" not in str(aemet[0][1])
        assert aemet[0][3]["api_key"] == "example-key"

    async def test_the_episodes_are_in_the_calendar(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _forecast(hass, {30: POURING})
        await setup_entry(hass, mock_entry)
        await _settle(hass, freezer)
        response = await hass.services.async_call(
            "calendar",
            "get_events",
            {
                "entity_id": "calendar.poolwise_maintenance",
                "start_date_time": START.isoformat(),
                "end_date_time": (START + timedelta(days=3)).isoformat(),
            },
            blocking=True,
            return_response=True,
        )
        events = response["calendar.poolwise_maintenance"]["events"]
        rain = [event for event in events if "eavy rain" in event["summary"]]
        assert len(rain) == 1
        assert rain[0]["summary"] == "Heavy rain (medium risk)"
        assert "Nothing is dosed while it rains" in rain[0]["description"]


# --- the plan ----------------------------------------------------------------
class TestPlan:
    """What changes before, during and after an episode."""

    async def test_before_the_rain_the_chlorine_goes_up_within_its_range(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _forecast(hass, {10: POURING, 11: POURING})
        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        await _settle(hass, freezer)

        # Half way up from its setpoint (700 mV) to the top of its range.
        raised = coordinator.dosing.controller.settings["chlorine"]
        assert raised.setpoint == 725.0
        assert raised.band_high == 750.0
        adjustments = _risk(hass).attributes["adjustments"]
        assert adjustments["chlorine_setpoint"] == 725.0
        assert adjustments["dosing_paused"] is False

        # Once the rain is over the setpoint is the one of the options again.
        _sky(hass, "pouring")
        _rain(hass, 14.0)
        await advance(hass, freezer, hours=10, minutes=30)
        assert coordinator.dosing.controller.settings["chlorine"].setpoint == 700.0
        assert _risk(hass).attributes["adjustments"]["chlorine_setpoint"] is None

    async def test_no_dosing_while_it_rains_and_more_hours_after(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", orp="730")
        _forecast(hass, {1: POURING, 2: POURING})
        await setup_entry(hass, mock_entry)
        await set_mode(hass, "acid", "auto")
        await set_mode(hass, "chlorine", "auto")
        await run(hass, freezer, 1, ph=7.4, orp=730)
        await hass.async_block_till_done(wait_background_tasks=True)
        await run(hass, freezer, 1, ph=7.4, orp=730)
        hours_before = float(_sensor(hass, "guaranteed_hours").state)

        # It pours: the ORP sinks and the pH moves, and nothing is dosed.
        await run(hass, freezer, 58, ph=7.4, orp=730)
        _sky(hass, "pouring")
        _rain(hass, 14.0)
        await run(hass, freezer, 2, ph=7.4, orp=730)
        await run(hass, freezer, 28, ph=7.4, orp=600)
        assert _sensor(hass, "chlorine_status").state == "rain_pause"
        await run(hass, freezer, 30, ph=7.8, orp=730)
        assert _sensor(hass, "acid_status").state == "rain_pause"
        assert doser.doses() == []
        assert _risk(hass).attributes["adjustments"]["readings_transient"] is True
        (episode,) = _episodes(hass)
        assert episode["phase"] == "during"
        assert (
            "Nothing is dosed while it rains"
            in (_sensor(hass, "explanation").attributes["text"])
        )

        # The rain stops and the episode ends: dosing is back, with a task to
        # empty the baskets and more hours of filtration.
        await run(hass, freezer, 60, ph=7.4, orp=600)
        _sky(hass, "cloudy")
        _rain(hass, 0.0)
        await run(hass, freezer, 45, ph=7.4, orp=600)
        assert _sensor(hass, "chlorine_status").state != "rain_pause"
        assert [name for name, _ in doser.doses()] == ["chlorine_dose"]
        (episode,) = _episodes(hass)
        assert episode["status"] == "occurred"
        assert episode["phase"] == "after"
        assert episode["rain_mm"] >= 20
        assert _risk(hass).attributes["summary"] == (
            "Plan adjusted: recovering from the heavy rain"
        )
        titles = [task["title"] for task in _tasks(hass)]
        assert "Empty the skimmer baskets" in titles
        hours_after = float(_sensor(hass, "guaranteed_hours").state)
        assert hours_after > hours_before

    async def test_rain_that_was_forecast_and_does_not_fall_stops_nothing(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        doser: FakeDoser,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", orp="600")
        _forecast(hass, {0: POURING, 1: POURING})
        await setup_entry(hass, mock_entry)
        await set_mode(hass, "chlorine", "auto")
        await run(hass, freezer, 30, ph=7.4, orp=600)
        await hass.async_block_till_done(wait_background_tasks=True)
        # The gauge says it is dry: the forecast alone does not stop the dose.
        assert _sensor(hass, "chlorine_status").state != "rain_pause"
        assert [name for name, _ in doser.doses()] == ["chlorine_dose"]
        # And when its time is over, it did not happen: no tasks, no hours.
        await run(hass, freezer, 150, ph=7.4, orp=700)
        assert _episodes(hass) == []
        assert mock_entry.runtime_data.episodes.history[-1]["status"] == "missed"
        assert "Empty the skimmer baskets" not in [t["title"] for t in _tasks(hass)]


def _storm(start: int, hours: int) -> Special:
    return {
        offset: {"condition": "lightning-rainy", "precipitation": 2.0}
        for offset in range(start, start + hours)
    }


class TestStorm:
    """A thunderstorm stops the pump and the dosing, and they resume after."""

    async def test_the_pump_stops_and_resumes(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
        doser: FakeDoser,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", orp="600")
        _forecast(hass, _storm(1, 1))
        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        await _settle(hass, freezer)
        assert coordinator.link.safety is None
        assert hass.states.get(PUMP).state == "on"

        await run(hass, freezer, 60, ph=7.4, orp=700)
        assert coordinator.link.safety == "storm"
        assert hass.states.get(PUMP).state == "off"
        assert _risk(hass).attributes["adjustments"]["storm_stop"] is True
        text = _sensor(hass, "explanation").attributes["text"]
        assert "stopped while the thunderstorm lasts" in text
        # Nothing is dosed with the pump stopped, however low the chlorine.
        await set_mode(hass, "chlorine", "auto")
        await run(hass, freezer, 20, ph=7.4, orp=600)
        assert doser.doses() == []

        await run(hass, freezer, 45, ph=7.4, orp=700)
        assert coordinator.link.safety is None
        assert _risk(hass).attributes["adjustments"]["storm_stop"] is False
        await run(hass, freezer, 5, ph=7.4, orp=700)
        assert hass.states.get(PUMP).state == "on"

    async def test_the_option_off_leaves_the_pump_alone(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _forecast(hass, _storm(0, 2))
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="PoolWise",
            version=CONFIG_ENTRY_VERSION,
            minor_version=CONFIG_ENTRY_MINOR_VERSION,
            data={"name": "PoolWise"},
            options={**entry_options, CONF_WEATHER_STORM_STOP: False},
        )
        await setup_entry(hass, entry)
        await _settle(hass, freezer)
        await run(hass, freezer, 10, ph=7.4, orp=700)
        assert entry.runtime_data.link.safety is None
        assert hass.states.get(PUMP).state == "on"

    async def test_another_stop_is_never_replaced_nor_cleared(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
        switch_calls: list[ServiceCall],
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _forecast(hass, _storm(1, 1))
        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        await _settle(hass, freezer)
        coordinator.link.set_safety("no_flow")
        await run(hass, freezer, 70, ph=7.4, orp=700)
        assert coordinator.link.safety == "no_flow"
        await run(hass, freezer, 60, ph=7.4, orp=700)
        # The storm is over and the stop of the other reason is still there.
        assert coordinator.link.safety == "no_flow"

    async def test_solarsplit_gets_a_safety_stop(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on")
        _forecast(hass, _storm(1, 1))
        peer = FakeSolarSplit(hass)
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="PoolWise",
            version=CONFIG_ENTRY_VERSION,
            minor_version=CONFIG_ENTRY_MINOR_VERSION,
            data={"name": "PoolWise"},
            options={**entry_options, CONF_COOPERATIVE: True},
        )
        await setup_entry(hass, entry)
        await _settle(hass, freezer)
        assert not peer.of("safety_stop")
        await run(hass, freezer, 60, ph=7.4, orp=700)
        assert peer.last("safety_stop") == {"action": "stop", "reason": "storm"}
        assert hass.states.get(PUMP).state == "off"
        await run(hass, freezer, 65, ph=7.4, orp=700)
        assert peer.last("safety_stop") == {"action": "release"}


class TestExtraHours:
    """More filtration after an episode, bought as the energy policy says."""

    async def test_the_hours_go_into_the_day_not_into_a_forced_run(
        self,
        hass: HomeAssistant,
        entry_options: dict[str, Any],
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="off")
        _forecast(hass, {1: {"wind_speed": 50.0, "wind_gust_speed": 75.0}})
        peer = FakeSolarSplit(hass)
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="PoolWise",
            version=CONFIG_ENTRY_VERSION,
            minor_version=CONFIG_ENTRY_MINOR_VERSION,
            data={"name": "PoolWise"},
            options={**entry_options, CONF_COOPERATIVE: True},
        )
        await setup_entry(hass, entry)
        await _settle(hass, freezer)
        before = float(_sensor(hass, "guaranteed_hours").state)
        policy = peer.last("load_need")["policy"]
        assert peer.last("load_need")["guaranteed_h"] == before
        (episode,) = _episodes(hass)
        assert episode["kind"] == "wind"
        assert "About 1 h more of filtration afterwards." in episode["plan"]

        await run(hass, freezer, 125, ph=7.4, orp=700)
        (episode,) = _episodes(hass)
        assert episode["status"] == "occurred"
        target = _sensor(hass, "guaranteed_hours")
        assert float(target.state) == before + 1.0
        assert target.attributes["reason"] == "weather"
        assert (
            "More hours today because of the weather."
            in (_sensor(hass, "explanation").attributes["text"])
        )
        assert "Empty the skimmer baskets" in [t["title"] for t in _tasks(hass)]
        # Nothing is forced: no run asked for, no urgency, no boost. The
        # hours are part of the day, and SolarSplit buys them with its policy.
        assert not peer.of("run_request")
        assert hass.states.get("binary_sensor.poolwise_boost_active").state == "off"
        assert hass.states.get("binary_sensor.poolwise_urgency").state == "off"
        need = peer.last("load_need")
        assert need["guaranteed_h"] == before + 1.0
        assert need["policy"] == policy


class TestLearning:
    """What the episodes did sizes the adjustments of the next ones."""

    async def test_the_adjustment_changes_after_several_episodes(
        self,
        hass: HomeAssistant,
        mock_entry: MockConfigEntry,
        freezer: FrozenDateTimeFactory,
    ) -> None:
        freezer.move_to(START)
        set_sources(hass, pump="on", orp="730")
        rainy = {hour: POURING for hour in (1, 2, 30, 31, 68, 69)}
        _forecast(hass, rainy)
        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        await run(hass, freezer, 1, ph=7.4, orp=730)
        await hass.async_block_till_done(wait_background_tasks=True)
        await run(hass, freezer, 1, ph=7.4, orp=730)
        first = _episodes(hass)[0]
        assert "About 1 h more of filtration afterwards." in first["plan"]

        # Two rains that sink the ORP far more than a usual one.
        elapsed = 2
        for start in (60, 30 * 60):
            await run(hass, freezer, start - elapsed, ph=7.4, orp=730)
            _sky(hass, "pouring")
            _rain(hass, 14.0)
            await run(hass, freezer, 120, ph=7.5, orp=650)
            _sky(hass, "cloudy")
            _rain(hass, 0.0)
            elapsed = start + 120
        # A day after the second one, both have been measured.
        await run(hass, freezer, 25 * 60, ph=7.4, orp=730)

        history = coordinator.episodes.history
        assert [item["status"] for item in history] == ["occurred", "occurred"]
        assert [item["effect"]["orp_drop"] for item in history] == [80.0, 80.0]
        assert all(item["effect"]["rain_mm"] >= 20 for item in history)
        assert all(item["effect"]["extra_hours"] == 1.0 for item in history)
        learned = coordinator.episodes.learned.summary()["heavy_rain_medium"]
        assert learned["episodes"] == 2
        assert learned["factor"] == 2.0
        assert learned["mean"]["orp_drop"] == 80.0

        # The third rain, of the same size, gets twice the hours.
        coming = next(e for e in _episodes(hass) if e["status"] == "forecast")
        assert coming["kind"] == "heavy_rain"
        assert coming["level"] == "medium"
        assert "About 2 h more of filtration afterwards." in coming["plan"]

        # All of it is in the diagnostics, and a reset forgets it.
        from custom_components.poolwise.diagnostics import (
            async_get_config_entry_diagnostics,
        )

        report = await async_get_config_entry_diagnostics(hass, mock_entry)
        episodes = report["weather_episodes"]
        assert len(episodes["history"]) == 2
        assert episodes["learned"]["heavy_rain_medium"]["factor"] == 2.0
        coordinator.episodes.reset_learning()
        assert coordinator.episodes.learned.summary() == {}


async def test_the_key_and_the_zone_stay_out_of_the_diagnostics(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    from custom_components.poolwise.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    freezer.move_to(START)
    set_sources(hass, pump="on")
    _forecast(hass)
    aioclient_mock.get(f"{AEMET_URL}/72", status=401)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        version=CONFIG_ENTRY_VERSION,
        minor_version=CONFIG_ENTRY_MINOR_VERSION,
        data={"name": "PoolWise"},
        options={
            **entry_options,
            CONF_AEMET_API_KEY: "example-key",
            CONF_AEMET_ZONE: "722802",
        },
    )
    await setup_entry(hass, entry)
    await _settle(hass, freezer)
    report = await async_get_config_entry_diagnostics(hass, entry)
    assert report["weather_episodes"]["sources"]["aemet"]["ok"] is False
    dumped = str(report)
    assert "example-key" not in dumped
    assert "722802" not in dumped


async def test_a_forecast_frost_arms_the_frost_protection(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    switch_calls: list[ServiceCall],
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="off", water="8.0")
    _forecast(hass, {hour: {"temperature": 1.0} for hour in (2, 3)})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        version=CONFIG_ENTRY_VERSION,
        minor_version=CONFIG_ENTRY_MINOR_VERSION,
        data={"name": "PoolWise"},
        options={**entry_options, CONF_FROST_PROTECTION: True},
    )
    await setup_entry(hass, entry)
    await _settle(hass, freezer)
    frost = "binary_sensor.poolwise_frost_protection"
    (episode,) = _episodes(hass)
    assert episode["kind"] == "frost"
    assert "Frost protection is armed from the forecast." in episode["plan"]
    # No air sensor says it is cold yet, and the frost is two hours away.
    assert hass.states.get(frost).state == "off"
    assert hass.states.get(PUMP).state == "off"

    # From one hour before the forecast frost, the pump runs.
    await run(hass, freezer, 62, ph=7.4, orp=700)
    assert hass.states.get(frost).state == "on"
    assert hass.states.get(PUMP).state == "on"

    await run(hass, freezer, 190, ph=7.4, orp=700)
    assert hass.states.get(frost).state == "off"


async def test_the_options_of_the_weather_and_of_the_cleaning(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """Every threshold and every source is set from the options."""
    aioclient_mock.get(f"{AEMET_URL}/72", status=401)
    freezer.move_to(START)
    set_sources(hass, pump="on")
    await setup_entry(hass, mock_entry)
    hass.states.async_set(ALERT, "off")

    flow = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert {"weather", "cleaning"} <= set(flow["menu_options"])
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "weather"}
    )
    assert flow["type"] is FlowResultType.FORM
    values = {
        CONF_WEATHER_ALERT_ENTITIES: [ALERT],
        CONF_AEMET_API_KEY: "example-key",
        CONF_WEATHER_DUST: False,
        CONF_WEATHER_STORM_STOP: False,
        CONF_WEATHER_DUST_THRESHOLD: 150.0,
        CONF_POOL_COVER: True,
    }
    wrong = await hass.config_entries.options.async_configure(
        flow["flow_id"], {**values, CONF_AEMET_ZONE: "Example zone"}
    )
    assert wrong["errors"] == {CONF_AEMET_ZONE: "aemet_zone"}
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"], {**values, CONF_AEMET_ZONE: "722802"}
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    options = mock_entry.options
    assert options[CONF_WEATHER_ALERT_ENTITIES] == [ALERT]
    assert options[CONF_AEMET_ZONE] == "722802"
    assert options[CONF_WEATHER_DUST] is False
    assert options[CONF_WEATHER_STORM_STOP] is False
    assert options[CONF_WEATHER_DUST_THRESHOLD] == 150.0
    assert options[CONF_POOL_COVER] is True
    # What was left alone keeps its default.
    assert options[CONF_WEATHER_RAIN_HOUR] == 8.0
    assert options[CONF_WEATHER_GUST] == 60.0

    flow = await hass.config_entries.options.async_init(mock_entry.entry_id)
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "cleaning"}
    )
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            CONF_CLEANING_HOLD_HOURS: 2.0,
            CONF_BACKWASH_SECONDS: 90.0,
            CONF_RINSE_SECONDS: 20.0,
        },
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert mock_entry.options[CONF_CLEANING_HOLD_HOURS] == 2.0
    assert mock_entry.options[CONF_BACKWASH_SECONDS] == 90.0
    assert mock_entry.options[CONF_RINSE_SECONDS] == 20.0


async def test_with_a_cover_the_pool_is_asked_to_be_covered(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on")
    _forecast(hass, {10: POURING, 11: POURING})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        version=CONFIG_ENTRY_VERSION,
        minor_version=CONFIG_ENTRY_MINOR_VERSION,
        data={"name": "PoolWise"},
        options={**entry_options, CONF_POOL_COVER: True},
    )
    await setup_entry(hass, entry)
    await _settle(hass, freezer)
    assert "Cover the pool: heavy rain is coming" in [t["title"] for t in _tasks(hass)]


async def test_without_a_cover_nobody_asks_to_cover_the_pool(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    set_sources(hass, pump="on")
    _forecast(hass, {10: POURING, 11: POURING})
    await setup_entry(hass, mock_entry)
    await _settle(hass, freezer)
    assert not [t for t in _tasks(hass) if t["title"].startswith("Cover the pool")]


# --- the forecast right after a start ----------------------------------------


async def test_the_first_forecast_waits_for_the_weather_entity(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The weather entity loads a little after PoolWise: asked once it exists."""
    freezer.move_to(START)
    calls = _forecast(hass, {5: {"precipitation": 12.0, "condition": "pouring"}})
    hass.states.async_remove(WEATHER)  # not loaded yet
    set_sources(hass, pump="on")
    with caplog.at_level(logging.DEBUG, logger="custom_components.poolwise"):
        await setup_entry(hass, mock_entry)
        await run(hass, freezer, 2)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert calls == []  # nothing asked of an entity that is not there

        _sky(hass, "sunny")  # it appears a few seconds later
        await run(hass, freezer, 1)
        await hass.async_block_till_done(wait_background_tasks=True)
    assert {call.data["type"] for call in calls} == {"hourly", "daily"}
    sources = mock_entry.runtime_data.episodes.sources
    assert sources.status["forecast"]["ok"] is True
    assert sources.forecast(dt_util.utcnow())[0]
    assert not [
        r
        for r in caplog.records
        if r.name.startswith("custom_components") and "failed" in r.getMessage()
    ]


async def test_a_forecast_that_fails_at_the_start_is_asked_again_soon(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Not an hour later: after 30 s, 2 min and 10 min, and quietly."""
    freezer.move_to(START)
    asked: list[datetime] = []
    working = False

    async def _forecasts(call: ServiceCall) -> dict[str, Any]:
        # The environment asks for its own forecast too, at the same minute.
        if call.data["type"] == "hourly" and dt_util.utcnow() not in asked:
            asked.append(dt_util.utcnow())
        if not working:
            raise ServiceValidationError("did not match any entities")
        return {
            WEATHER: {
                "forecast": [
                    {
                        "datetime": (START + timedelta(hours=offset)).isoformat(),
                        "temperature": 24.0,
                        "precipitation": 0.0,
                        "wind_speed": 10.0,
                        "condition": "sunny",
                    }
                    for offset in range(48)
                ]
            }
        }

    hass.services.async_register(
        "weather", "get_forecasts", _forecasts, supports_response=SupportsResponse.ONLY
    )
    _sky(hass, "sunny")
    _rain(hass, 0.0)
    set_sources(hass, pump="on")
    with caplog.at_level(logging.DEBUG, logger="custom_components.poolwise"):
        await setup_entry(hass, mock_entry)
        await hass.async_block_till_done(wait_background_tasks=True)
        for _ in range(16):
            await run(hass, freezer, 1)
            await hass.async_block_till_done(wait_background_tasks=True)
        # The first try and three more: about 30 s, 2 min and 10 min later.
        gaps = [(b - a).total_seconds() for a, b in itertools.pairwise(asked)]
        assert len(asked) == 4, asked
        assert gaps[0] <= 90 and 100 <= gaps[1] <= 190 and 590 <= gaps[2] <= 680
        warnings = [
            r
            for r in caplog.records
            if "failed" in r.getMessage() and r.levelno >= logging.WARNING
        ]
        # Quiet while it is retried; told once, when the last retry fails too.
        assert len(warnings) == 1
        assert warnings[0].created >= asked[-1].timestamp()

        working = True
        freezer.tick(timedelta(minutes=61))
        await run(hass, freezer, 1)
        await hass.async_block_till_done(wait_background_tasks=True)
    sources = mock_entry.runtime_data.episodes.sources
    assert sources.status["forecast"]["ok"] is True
