"""The key of AEMET OpenData: hidden, told before it expires, never leaked."""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
import json
import logging
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.poolwise.const import (
    CONF_AEMET_API_KEY,
    CONF_AEMET_KEY_NOTICE_DAYS,
    CONF_AEMET_REMOVE_KEY,
    CONF_AEMET_ZONE,
    CONF_NOTIFY_SERVICE,
    CONF_WEATHER_ALERT_ENTITIES,
    CONF_WEATHER_DUST,
    CONFIG_ENTRY_MINOR_VERSION,
    CONFIG_ENTRY_VERSION,
    DOMAIN,
)
from custom_components.poolwise.weather_sources import AEMET_URL

from ..model.test_episodes import CAP
from .conftest import run, set_sources, setup_entry

START = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
AREA = f"{AEMET_URL}/72"
DATA = "https://opendata.aemet.es/opendata/sh/example"
SECRET = "c2VjcmV0LXNpZ25hdHVyZQ"
MAIL = "someone@example.com"


def _key(expires: datetime, signature: str = SECRET) -> str:
    """A key shaped like those of AEMET OpenData: a JWT with its ``exp``."""

    def part(data: dict[str, Any]) -> str:
        raw = json.dumps(data).encode()
        return base64.urlsafe_b64encode(raw).decode().rstrip("=")

    header = part({"alg": "HS256"})
    payload = part({"sub": MAIL, "exp": int(expires.timestamp())})
    return f"{header}.{payload}.{signature}"


@pytest.fixture
def key() -> str:
    """The key of the test; 120 days left unless a test says otherwise."""
    return _key(START + timedelta(days=120))


@pytest.fixture
def entry_options(entry_options: dict[str, Any], key: str) -> dict[str, Any]:
    return {
        **entry_options,
        CONF_NOTIFY_SERVICE: "notify.phone",
        CONF_WEATHER_DUST: False,
        CONF_AEMET_API_KEY: key,
        CONF_AEMET_ZONE: "722802",
    }


def _entry(options: dict[str, Any]) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="PoolWise",
        version=CONFIG_ENTRY_VERSION,
        minor_version=CONFIG_ENTRY_MINOR_VERSION,
        data={"name": "PoolWise"},
        options=options,
    )


def _sensor(hass: HomeAssistant, name: str) -> Any:
    state = hass.states.get(f"sensor.poolwise_{name}")
    assert state is not None, name
    return state


def _risk(hass: HomeAssistant) -> dict[str, Any]:
    return _sensor(hass, "weather_risk").attributes


def _task(hass: HomeAssistant) -> dict[str, Any] | None:
    tasks = _sensor(hass, "open_tasks").attributes["tasks"]
    return next((t for t in tasks if t["kind"] == "renew_aemet_key"), None)


def _issues(hass: HomeAssistant) -> list[str]:
    registry = ir.async_get(hass)
    return sorted(
        issue.translation_key or ""
        for issue in registry.issues.values()
        if issue.domain == DOMAIN and "aemet" in issue.issue_id
    )


def _asked(mock: AiohttpClientMocker) -> int:
    return len([c for c in mock.mock_calls if "avisos_cap" in str(c[1])])


def _warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno >= logging.WARNING
        and record.name.endswith("weather_sources")
        and "aemet" in record.getMessage()
    ]


async def _start(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> list[Any]:
    freezer.move_to(START)
    notifications = async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on")
    await setup_entry(hass, entry)
    await _settle(hass, freezer)
    return notifications


async def _settle(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    await run(hass, freezer, 1, ph=7.4, orp=700)
    await hass.async_block_till_done(wait_background_tasks=True)
    await run(hass, freezer, 1, ph=7.4, orp=700)


def _renewals(notifications: list[Any]) -> list[Any]:
    return [n for n in notifications if "Renew the AEMET key" in str(n.data)]


async def test_a_key_far_from_expiring_says_nothing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    aioclient_mock.get(AREA, json={"estado": 200, "datos": DATA})
    aioclient_mock.get(DATA, content=CAP)
    notifications = await _start(hass, mock_entry, freezer)
    assert _asked(aioclient_mock) == 1
    assert _task(hass) is None
    assert _issues(hass) == []
    assert _renewals(notifications) == []
    risk = _risk(hass)
    assert risk["sources_ok"] is True
    assert risk["sources_failing"] == []
    assert risk["aemet_key_notice"] is False
    expires = datetime.fromisoformat(risk["aemet_key_expires"])
    assert expires == START + timedelta(days=120)


@pytest.mark.parametrize("key", [_key(START + timedelta(days=10))], ids=["soon"])
async def test_ten_days_before_a_task_and_one_notification(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    aioclient_mock.get(AREA, json={"estado": 200, "datos": DATA})
    aioclient_mock.get(DATA, content=CAP)
    notifications = await _start(hass, mock_entry, freezer)
    task = _task(hass)
    assert task is not None
    assert task["title"] == "Renew the AEMET key"
    assert "expires in 10 d" in task["description"]
    assert "opendata.aemet.es" in task["description"]
    assert "Options → Weather episodes" in task["description"]
    assert len(_renewals(notifications)) == 1
    # AEMET still answers and nothing is to be repaired yet.
    assert _asked(aioclient_mock) == 1
    assert _issues(hass) == []
    assert _risk(hass)["aemet_key_notice"] is True
    assert _risk(hass)["sources_ok"] is True

    # Hours later it is still one task and one notification.
    await run(hass, freezer, 180, ph=7.4, orp=700)
    assert _task(hass) is not None
    assert len(_renewals(notifications)) == 1


@pytest.mark.parametrize("key", [_key(START + timedelta(days=10))], ids=["soon"])
async def test_no_notice_ahead_when_it_is_turned_off(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    aioclient_mock.get(AREA, json={"estado": 200, "datos": DATA})
    aioclient_mock.get(DATA, content=CAP)
    entry = _entry({**entry_options, CONF_AEMET_KEY_NOTICE_DAYS: 0})
    notifications = await _start(hass, entry, freezer)
    assert _task(hass) is None
    assert _renewals(notifications) == []


@pytest.mark.parametrize("key", [_key(START - timedelta(days=1))], ids=["past"])
async def test_an_expired_key_is_repaired_and_aemet_left_alone(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    caplog: pytest.LogCaptureFixture,
) -> None:
    aioclient_mock.get(AREA, json={"estado": 200, "datos": DATA})
    aioclient_mock.get(DATA, content=CAP)
    notifications = await _start(hass, mock_entry, freezer)
    assert _issues(hass) == ["aemet_key_expired"]
    task = _task(hass)
    assert task is not None
    assert "has expired" in task["description"]
    assert len(_renewals(notifications)) == 1
    risk = _risk(hass)
    assert risk["sources_ok"] is False
    assert risk["sources_failing"] == [{"source": "aemet", "reason": "key_expired"}]
    assert risk["sources"]["aemet"]["error"] == "key expired"
    assert risk["active_alerts"] == []

    # Two days on: never asked, and one line in the log.
    await run(hass, freezer, 60 * 49, ph=7.4, orp=700)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _asked(aioclient_mock) == 0
    assert len(_warnings(caplog)) == 1
    assert "key expired" in _warnings(caplog)[0]
    assert len(_renewals(notifications)) == 1


@pytest.mark.parametrize("status", [401, 403])
async def test_a_refused_key_is_repaired_and_tried_once_a_day(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    caplog: pytest.LogCaptureFixture,
    status: int,
) -> None:
    aioclient_mock.get(AREA, status=status)
    notifications = await _start(hass, mock_entry, freezer)
    assert _issues(hass) == ["aemet_key_rejected"]
    task = _task(hass)
    assert task is not None
    assert "refuses the key" in task["description"]
    assert _risk(hass)["sources_failing"] == [
        {"source": "aemet", "reason": "key_rejected"}
    ]
    assert _asked(aioclient_mock) == 1

    # No retries after 30 s, 2 min and 10 min, and none for the rest of the day.
    await run(hass, freezer, 60 * 20, ph=7.4, orp=700)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _asked(aioclient_mock) == 1
    # One look a day, in case it works again.
    await run(hass, freezer, 60 * 5, ph=7.4, orp=700)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _asked(aioclient_mock) == 2
    assert len(_warnings(caplog)) == 1
    assert len(_renewals(notifications)) == 1


async def test_aemet_also_refuses_inside_an_answer_that_looks_fine(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    aioclient_mock.get(AREA, json={"estado": 401, "descripcion": "API key invalido"})
    await _start(hass, mock_entry, freezer)
    assert _issues(hass) == ["aemet_key_rejected"]


async def test_a_new_key_closes_the_task_and_the_repair(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    aioclient_mock.get(AREA, status=401)
    await _start(hass, mock_entry, freezer)
    assert _issues(hass) == ["aemet_key_rejected"]
    assert _task(hass) is not None

    # The new key through the options: the entry reloads with it.
    aioclient_mock.clear_requests()
    aioclient_mock.get(AREA, json={"estado": 200, "datos": DATA})
    aioclient_mock.get(DATA, content=CAP)
    new = _key(START + timedelta(days=100), "bmV3LXNpZ25hdHVyZQ")
    flow = await hass.config_entries.options.async_init(mock_entry.entry_id)
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "weather"}
    )
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"], {CONF_AEMET_API_KEY: new, CONF_AEMET_ZONE: "722802"}
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    await _settle(hass, freezer)
    assert mock_entry.options[CONF_AEMET_API_KEY] == new
    assert _asked(aioclient_mock) == 1
    assert _issues(hass) == []
    assert _task(hass) is None
    risk = _risk(hass)
    assert risk["sources_ok"] is True
    assert [a["level"] for a in risk["alerts"]] == ["orange"]


@pytest.mark.parametrize("key", [_key(START + timedelta(days=10))], ids=["soon"])
async def test_the_key_stays_out_of_the_log_the_states_and_the_diagnostics(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    key: str,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from custom_components.poolwise.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    caplog.set_level(logging.DEBUG)
    aioclient_mock.get(AREA, status=401)
    await _start(hass, mock_entry, freezer)
    await run(hass, freezer, 30, ph=7.4, orp=700)
    report = str(await async_get_config_entry_diagnostics(hass, mock_entry))
    states = " ".join(
        f"{state.state} {dict(state.attributes)}" for state in hass.states.async_all()
    )
    issues = str([issue.to_json() for issue in ir.async_get(hass).issues.values()])
    _, payload, signature = key.split(".")
    for secret in (key, payload, signature, MAIL):
        assert secret not in caplog.text
        assert secret not in states
        assert secret not in report
        assert secret not in issues
    # The date it expires is all that is told, and the zone stays out too.
    assert "aemet_key_expires" in report
    assert "722802" not in report
    assert "Example zone" not in report


async def test_the_key_is_a_password_kept_when_left_empty(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    key: str,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    aioclient_mock.get(AREA, json={"estado": 200, "datos": DATA})
    aioclient_mock.get(DATA, content=CAP)
    await _start(hass, mock_entry, freezer)

    async def form() -> dict[str, Any]:
        flow = await hass.config_entries.options.async_init(mock_entry.entry_id)
        return await hass.config_entries.options.async_configure(
            flow["flow_id"], {"next_step_id": "weather"}
        )

    flow = await form()
    fields = {str(marker): marker for marker in flow["data_schema"].schema}
    selector = flow["data_schema"].schema[fields[CONF_AEMET_API_KEY]]
    assert selector.config["type"] == "password"
    # The stored key is not sent to the form, only that there is one.
    assert fields[CONF_AEMET_API_KEY].description is None
    assert key not in str(flow)
    assert "valid until 2026-10-29" in flow["description_placeholders"]["aemet_key"]
    assert fields[CONF_AEMET_KEY_NOTICE_DAYS].description == {"suggested_value": 14}
    assert CONF_AEMET_REMOVE_KEY in fields

    # Other options saved with the key left empty: the key stays.
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {CONF_AEMET_ZONE: "722802", CONF_AEMET_KEY_NOTICE_DAYS: 30},
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert mock_entry.options[CONF_AEMET_API_KEY] == key
    assert mock_entry.options[CONF_AEMET_KEY_NOTICE_DAYS] == 30
    assert CONF_AEMET_REMOVE_KEY not in mock_entry.options

    # Its box takes the key away.
    flow = await form()
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"], {CONF_AEMET_ZONE: "722802", CONF_AEMET_REMOVE_KEY: True}
    )
    await hass.async_block_till_done()
    assert mock_entry.options[CONF_AEMET_API_KEY] is None
    assert CONF_AEMET_REMOVE_KEY not in mock_entry.options
    # With no key there is nothing to remove.
    flow = await form()
    assert CONF_AEMET_REMOVE_KEY not in {str(m) for m in flow["data_schema"].schema}
    assert "no key stored" in flow["description_placeholders"]["aemet_key"]


async def test_the_official_warning_at_a_glance(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """The warning of the CAP file runs from 10:00 to 21:59 UTC."""
    aioclient_mock.get(AREA, json={"estado": 200, "datos": DATA})
    aioclient_mock.get(DATA, content=CAP)
    await _start(hass, mock_entry, freezer)
    alert = hass.states.get("binary_sensor.poolwise_weather_alert")
    assert alert.state == "off"  # announced, not yet in force
    assert alert.attributes["max_level"] is None
    risk = _risk(hass)
    assert risk["active_alerts"] == []
    coming = risk["next_episode"]
    assert (coming["kind"], coming["level"]) == ("heavy_rain", "high")
    assert datetime.fromisoformat(coming["start"]) == START + timedelta(hours=2)
    assert "orange warning" in coming["reason"]
    assert coming["adjusts"] is True
    assert coming["extra_hours"] > 0

    await run(hass, freezer, 150, ph=7.4, orp=700)
    await hass.async_block_till_done(wait_background_tasks=True)
    alert = hass.states.get("binary_sensor.poolwise_weather_alert")
    assert alert.state == "on"
    assert alert.attributes["max_level"] == "orange"
    (active,) = _risk(hass)["active_alerts"]
    assert (active["kind"], active["level"]) == ("rain", "orange")
    assert active["area"] == "Example zone"
    assert datetime.fromisoformat(active["end"]) > START + timedelta(hours=13)
    assert alert.attributes["alerts"] == [active]
    assert _risk(hass)["next_episode"]["phase"] == "during"


async def test_no_source_of_warnings_no_state(
    hass: HomeAssistant,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    entry = _entry(
        {**entry_options, CONF_AEMET_API_KEY: None, CONF_WEATHER_ALERT_ENTITIES: []}
    )
    await _start(hass, entry, freezer)
    assert hass.states.get("binary_sensor.poolwise_weather_alert").state == "unknown"
    risk = _risk(hass)
    assert risk["next_episode"] is None
    assert risk["active_alerts"] == []
    assert risk["sources_ok"] is True
    assert risk["aemet_key_expires"] is None
