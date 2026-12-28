"""The test kit read from a photo: the card flow, the action, the AI task,
what is logged and what is kept."""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
from functools import cache
import math
from pathlib import Path
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.media_source import MediaSourceItem
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
import numpy as np
import pytest
from pytest_homeassistant_custom_component.common import (
    CLIENT_ID,
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.poolwise.const import (
    CONF_KIT_CHLORINE_SCALE,
    CONF_KIT_PH_SCALE,
    CONF_KIT_PHOTO_AI_TASK,
    CONF_KIT_PHOTO_AUTO_LOG,
    CONF_KIT_PHOTO_KEEP_MINUTES,
    CONF_KIT_PROFILE,
    CONF_NOTIFY_SERVICE,
    DOMAIN,
)
from custom_components.poolwise.media_source import PoolWiseMediaSource
from custom_components.poolwise.model.kit_geometry import signature
from tests.kit_images import (
    STRIPS,
    as_jpeg,
    between,
    chart_photo,
    kit_image,
    kit_photo,
    liquid,
    mark_errors,
    positions,
)

from .conftest import POOL, run, set_sources, setup_entry

START = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
AI_ENTITY = "ai_task.reader"
# A kit that reads pH 7.4 and 1.0 ppm of free chlorine.
PHOTO = as_jpeg(kit_image(STRIPS["free_chlorine"][2], between("ph", 1, 0.5)))
REFLECTION = as_jpeg(
    kit_image(STRIPS["free_chlorine"][2], between("ph", 1, 0.5), glare="ph")
)


@pytest.fixture
def entry_options(entry_options: dict[str, Any]) -> dict[str, Any]:
    """A pool with both probes and a way to notify."""
    return {**entry_options, **POOL, CONF_NOTIFY_SERVICE: "notify.phone"}


@pytest.fixture
def with_ai(entry_options: dict[str, Any]) -> dict[str, Any]:
    """The same pool with an AI task to read the photo as well."""
    entry_options[CONF_KIT_PHOTO_AI_TASK] = AI_ENTITY
    return entry_options


@pytest.fixture
def connect(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, hass_admin_user: Any
) -> Any:
    """Open a websocket connection at the time of the test.

    Its token is made when it connects, at the frozen time. A connection
    does not outlive a jump of the clock: connect again after one.
    """

    async def _connect() -> Any:
        refresh = await hass.auth.async_create_refresh_token(hass_admin_user, CLIENT_ID)
        return await hass_ws_client(hass, hass.auth.async_create_access_token(refresh))

    return _connect


async def _start(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    async_mock_service(hass, "notify", "phone")
    set_sources(hass, pump="on", ph="7.4", orp="700")
    await setup_entry(hass, entry)
    await run(hass, freezer, 15, ph=7.4, orp=700)


async def _upload(client: Any, data: bytes = PHOTO) -> dict[str, Any]:
    await client.send_json_auto_id(
        {
            "type": "poolwise/kit_photo/upload",
            "image": base64.b64encode(data).decode(),
        }
    )
    return await client.receive_json()


async def _analyze(client: Any, photo_id: str, **extra: Any) -> dict[str, Any]:
    await client.send_json_auto_id(
        {"type": "poolwise/kit_photo/analyze", "photo_id": photo_id, **extra}
    )
    return await client.receive_json()


def _open(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    tasks = hass.states.get("sensor.poolwise_open_tasks").attributes["tasks"]
    return {task["kind"]: task for task in tasks}


class FakeAI:
    """An AI task entity: answers what it is told, and looks at the photo."""

    def __init__(self, hass: HomeAssistant, answer: dict[str, Any] | None) -> None:
        self.hass = hass
        self.answer = answer
        self.calls: list[dict[str, Any]] = []
        self.files: list[Path] = []
        self.sizes: list[int] = []
        hass.services.async_register(
            "ai_task",
            "generate_data",
            self._handle,
            supports_response=SupportsResponse.ONLY,
        )

    async def _handle(self, call: ServiceCall) -> dict[str, Any]:
        self.calls.append(dict(call.data))
        # The attachment resolves to a local file while the task runs.
        media_id = call.data["attachments"][0]["media_content_id"]
        prefix = f"media-source://{DOMAIN}/"
        assert media_id.startswith(prefix)
        item = MediaSourceItem(self.hass, DOMAIN, media_id.removeprefix(prefix), None)
        media = await PoolWiseMediaSource(self.hass).async_resolve_media(item)
        assert media.mime_type == "image/jpeg"
        self.files.append(media.path)
        self.sizes.append(len(media.path.read_bytes()))
        if self.answer is None:
            raise HomeAssistantError("The model is not available")
        return {"conversation_id": "1", "data": self.answer}


async def test_card_flow_logs_from_the_photo(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """Upload, mark, read, log: the check is kept as a photo and the task closes."""
    await _start(hass, mock_entry, freezer)
    # Long without a reference: PoolWise asks to measure with the kit.
    freezer.tick(timedelta(days=15))
    await run(hass, freezer, 15, ph=7.4, orp=700)
    assert "measure_kit" in _open(hass)
    client = await connect()
    manager = mock_entry.runtime_data.kit_photo

    answer = await _upload(client)
    assert answer["success"], answer
    photo = answer["result"]
    assert (photo["width"], photo["height"]) == (800, 600)
    assert photo["positions"] is None  # the first time: nothing to propose
    assert photo["ai"] is False
    assert photo["profile"]["key"] == "oto_phenol_red"
    assert photo["profile"]["tubes"] == [
        {"key": "free_chlorine", "scale": [0.3, 0.5, 1.0, 1.5, 3.0]},
        {"key": "ph", "scale": [6.8, 7.2, 7.6, 7.8, 8.2]},
    ]
    assert photo["tolerances"] == {"ph": 0.2, "free_chlorine": 0.5}

    answer = await _analyze(client, photo["photo_id"], positions=positions())
    assert answer["success"], answer
    result = answer["result"]
    assert result["verdict"] == "local"
    assert result["can_log"] is True
    assert result["logged"] is False
    assert result["ai"] is None
    assert result["local"]["quality"] == "good"
    assert result["values"]["ph"] == pytest.approx(7.4, abs=0.07)
    assert result["values"]["free_chlorine"] == pytest.approx(1.0, abs=0.1)
    assert result["local"]["tubes"]["ph"]["uncertainty"] >= 0.1

    # Nothing is logged by reading a photo.
    probes = mock_entry.runtime_data.probes
    assert "ph" not in probes.references
    assert manager.pending() == 1
    # The marks are kept as a template and proposed for the next photo.
    assert manager.template["positions"] == positions()
    second = (await _upload(client))["result"]
    assert second["positions"] == positions()
    answer = await _analyze(client, second["photo_id"])  # the proposed marks
    assert answer["result"]["verdict"] == "local"
    await client.send_json_auto_id(
        {"type": "poolwise/kit_photo/discard", "photo_id": second["photo_id"]}
    )
    assert (await client.receive_json())["success"]

    # The user confirms: the card logs it as a photo.
    await hass.services.async_call(
        DOMAIN,
        "log_water_test",
        {**result["values"], "source": "photo"},
        blocking=True,
    )
    await run(hass, freezer, 2, ph=7.4, orp=700)
    for probe in ("ph", "orp"):
        check = probes.lifecycle[probe].checks[-1]
        assert check["source"] == "photo", probe
        assert check["agreed"] is True
    assert probes.lifecycle["ph"].checks[-1]["value"] == result["values"]["ph"]
    assert probes.references["ph"]["source"] == "photo"
    health = hass.states.get("sensor.poolwise_orp_health")
    assert health.attributes["last_checks"][-1]["source"] == "photo"
    assert "measure_kit" not in _open(hass)
    # And the photo is gone.
    assert manager.pending() == 0
    client = await connect()
    answer = await _analyze(client, photo["photo_id"])
    assert answer["error"]["code"] == "kit_photo_not_found"


async def test_read_by_eye_is_still_the_kit(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Without a source the reading comes from the kit, as before."""
    await _start(hass, mock_entry, freezer)
    await hass.services.async_call(DOMAIN, "log_water_test", {"ph": 7.4}, blocking=True)
    probes = mock_entry.runtime_data.probes
    assert probes.lifecycle["ph"].checks[-1]["source"] == "kit"
    with pytest.raises(Exception, match="source"):
        await hass.services.async_call(
            DOMAIN, "log_water_test", {"ph": 7.4, "source": "guess"}, blocking=True
        )


async def test_poor_photo_asks_for_another(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """A reflection: it says what failed, and the AI task is not even asked."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    ai = FakeAI(hass, {"ph": 7.4, "free_chlorine": 1.0})
    photo = (await _upload(client, REFLECTION))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "retake"
    assert result["can_log"] is False
    assert "glare_ph" in result["local"]["issues"]
    assert ai.calls == []
    # What could be read is still offered, to correct and log as doubtful.
    assert result["doubtful"] is True
    assert set(result["values"]) == {"free_chlorine", "ph"}
    assert result["values"]["free_chlorine"] == pytest.approx(1.0, abs=0.1)


async def test_a_doubtful_photo_is_logged_with_its_mark_and_counts_for_less(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """Log is there for a poor photo too: the values are the user's, the
    reading is kept as doubtful and a probe is judged with twice the doubt."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    manager = mock_entry.runtime_data.kit_photo
    photo = (await _upload(client, REFLECTION))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert (result["can_log"], result["doubtful"]) == (False, True)
    probes = mock_entry.runtime_data.probes
    assert "ph" not in probes.references  # nothing is logged by itself
    assert manager.pending() == 1

    # A pH between what a good reading and a doubtful one still agree with.
    probe = probes.health["ph"].settings.reference_tolerance
    usual, wider = math.hypot(probe, 0.2), math.hypot(probe, 0.4)
    ph = round(7.4 + (usual + wider) / 2, 2)
    values = {"ph": ph, "free_chlorine": 1.0, "source": "photo"}
    await hass.services.async_call(
        DOMAIN, "log_water_test", {**values, "doubtful": True}, blocking=True
    )
    await run(hass, freezer, 2, ph=7.4, orp=700)
    assert probes.references["ph"]["value"] == ph
    assert probes.references["ph"]["doubtful"] is True
    assert probes.references["free_chlorine"]["doubtful"] is True
    check = probes.lifecycle["ph"].checks[-1]
    assert (check["source"], check["agreed"]) == ("photo", True)
    assert manager.pending() == 0  # the photo is done with

    # The same values from a good photo: the probe would be off.
    await hass.services.async_call(DOMAIN, "log_water_test", values, blocking=True)
    await run(hass, freezer, 2, ph=7.4, orp=700)
    assert "doubtful" not in probes.references["ph"]
    assert probes.lifecycle["ph"].checks[-1]["agreed"] is False

    # Read by eye there is no photo to doubt.
    await hass.services.async_call(
        DOMAIN, "log_water_test", {"ph": 7.4, "doubtful": True}, blocking=True
    )
    assert "doubtful" not in probes.references["ph"]


async def test_ai_agrees(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """Both methods within the tolerance of the kit: it can be logged."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    ai = FakeAI(
        hass,
        {"ph": 7.3, "free_chlorine": 1.2, "confidence": 0.8, "notes": "Even light."},
    )
    photo = (await _upload(client))["result"]
    assert photo["ai"] is True
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "agree"
    assert result["can_log"] is True
    assert result["logged"] is False  # never without the user
    assert result["ai"] == {
        "ph": 7.3,
        "free_chlorine": 1.2,
        "confidence": 0.8,
        "notes": "Even light.",
        "error": None,
    }
    # The values to log are the measured ones.
    assert result["values"]["ph"] == pytest.approx(7.4, abs=0.07)
    assert "ph" not in mock_entry.runtime_data.probes.references

    (call,) = ai.calls
    assert call["entity_id"] == AI_ENTITY
    assert set(call["structure"]) == {"ph", "free_chlorine", "confidence", "notes"}
    assert call["structure"]["ph"]["required"] is True
    assert "6.8, 7.2, 7.6, 7.8, 8.2" in call["instructions"]
    assert "0.3, 0.5, 1, 1.5, 3" in call["instructions"]
    assert call["attachments"][0]["media_content_type"] == "image/jpeg"
    # The photo was a file only while the task ran.
    assert ai.sizes[0] > 1000
    assert not ai.files[0].exists()


async def test_ai_disagrees(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """The two readings apart: another photo, or a doubtful reading."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    FakeAI(hass, {"ph": 7.8, "free_chlorine": 1.0})
    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "disagree"
    assert result["can_log"] is False
    # Not a reading to trust: logged only as doubtful, from what the colour says.
    assert result["doubtful"] is True
    assert result["values"]["ph"] == pytest.approx(7.4, abs=0.07)
    assert result["ai"]["ph"] == 7.8
    assert result["local"]["quality"] == "good"


async def test_ai_that_fails_leaves_the_local_reading(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """The AI task is optional: without its answer the local reading stands."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    ai = FakeAI(hass, None)
    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "ai_failed"
    assert result["can_log"] is True
    assert "not available" in result["ai"]["error"]
    assert not ai.files[0].exists()


async def test_log_by_itself_only_when_both_agree(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """With the option on, an agreement is logged; anything else is not."""
    with_ai[CONF_KIT_PHOTO_AUTO_LOG] = True
    await _start(hass, mock_entry, freezer)
    client = await connect()
    ai = FakeAI(hass, {"ph": 7.9, "free_chlorine": 1.0})
    probes = mock_entry.runtime_data.probes

    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "disagree"
    assert result["logged"] is False
    assert "ph" not in probes.references

    ai.answer = {"ph": 7.45, "free_chlorine": 0.9}
    # The marks of the last photo, taken as they come: since 0.8.20 that is
    # not enough to log by itself, they may not be where this kit is.
    photo = (await _upload(client))["result"]
    assert photo["source"] == "template"
    result = (await _analyze(client, photo["photo_id"]))["result"]
    assert (result["marks"], result["logged"]) == ("unsure", False)
    assert "ph" not in probes.references
    # The user has seen them on this photo: logged.
    result = (
        await _analyze(client, photo["photo_id"], positions=positions(), confirmed=True)
    )["result"]
    assert result["verdict"] == "agree"
    assert result["marks"] == "confirmed"
    assert result["logged"] is True
    assert probes.references["ph"]["source"] == "photo"
    assert probes.references["ph"]["value"] == result["values"]["ph"]
    assert probes.references["free_chlorine"]["source"] == "photo"
    assert probes.lifecycle["ph"].checks[-1]["source"] == "photo"


async def test_log_by_itself_needs_the_ai(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """One method alone never logs by itself."""
    entry_options[CONF_KIT_PHOTO_AUTO_LOG] = True
    await _start(hass, mock_entry, freezer)
    client = await connect()
    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["verdict"] == "local"
    assert result["logged"] is False
    assert "ph" not in mock_entry.runtime_data.probes.references


async def test_action_from_a_file_and_an_entity(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    tmp_path: Path,
) -> None:
    """The action, for automations: a media file or an image entity."""
    await _start(hass, mock_entry, freezer)
    manager = mock_entry.runtime_data.kit_photo
    file = tmp_path / "kit.jpg"
    file.write_bytes(PHOTO)

    async def _call(**data: Any) -> dict[str, Any]:
        return await hass.services.async_call(
            DOMAIN, "analyze_kit_photo", data, blocking=True, return_response=True
        )

    with pytest.raises(ServiceValidationError) as error:
        await _call()
    assert error.value.translation_key == "kit_photo_no_image"
    # A path Home Assistant may not read.
    with pytest.raises(ServiceValidationError) as error:
        await _call(media=str(file))
    assert error.value.translation_key == "kit_photo_path_not_allowed"
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    # No marks yet: they come from the card, or with the call.
    with pytest.raises(ServiceValidationError) as error:
        await _call(media=str(file))
    assert error.value.translation_key == "kit_photo_no_template"
    assert manager.pending() == 0

    result = await _call(media=str(file), positions=positions())
    assert result["verdict"] == "local"
    assert result["values"]["ph"] == pytest.approx(7.4, abs=0.07)
    assert result["logged"] is False
    assert "ph" not in mock_entry.runtime_data.probes.references
    assert manager.pending() == 0  # nobody is left to confirm it

    # From now on the marks are known.
    class _Image:
        content = PHOTO
        content_type = "image/jpeg"

    async def _get_image(_hass: HomeAssistant, entity_id: str) -> _Image:
        assert entity_id == "image.pool_kit"
        return _Image()

    with patch("homeassistant.components.image.async_get_image", _get_image):
        result = await _call(entity_id="image.pool_kit")
    assert result["verdict"] == "local"
    assert result["values"]["free_chlorine"] == pytest.approx(1.0, abs=0.1)

    with pytest.raises(ServiceValidationError) as error:
        await _call(media=str(tmp_path / "missing.jpg"))
    assert error.value.translation_key == "kit_photo_source"
    not_an_image = tmp_path / "notes.jpg"
    not_an_image.write_bytes(b"not an image at all")
    with pytest.raises(ServiceValidationError) as error:
        await _call(media=str(not_an_image))
    assert error.value.translation_key == "kit_photo_invalid"
    with pytest.raises(ServiceValidationError) as error:
        await _call(media=str(file), positions={"ph": {"tube": [0.5, 0.5]}})
    assert error.value.translation_key == "kit_photo_positions"


async def test_photos_are_not_kept(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """A photo nobody confirms goes away, and none reaches the storage."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    coordinator = mock_entry.runtime_data
    manager = coordinator.kit_photo
    photo = (await _upload(client))["result"]
    await _analyze(client, photo["photo_id"], positions=positions())
    assert manager.pending() == 1
    saved = coordinator._data_to_save()["kit_photo"]
    # The marks of the last photo and, since 0.8.20, what was learned of the
    # geometry of the kit: nothing, these marks were not checked by a user.
    assert saved == {
        "template": {"profile": "oto_phenol_red", "positions": positions()},
        "geometries": {},
    }

    freezer.tick(timedelta(minutes=16))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert manager._photos == {}

    client = await connect()
    answer = await _upload(client, b"this is not a photo")
    assert answer["error"]["code"] == "kit_photo_invalid"
    await client.send_json_auto_id(
        {"type": "poolwise/kit_photo/upload", "image": "%%%"}
    )
    assert (await client.receive_json())["error"]["code"] == "kit_photo_invalid"
    assert manager.pending() == 0

    # Unloading the entry drops what is held.
    await _upload(client)
    assert manager.pending() == 1
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    assert manager._photos == {}


async def test_keep_the_photo_for_some_minutes(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """With the option, a photo stays that long after it is logged."""
    entry_options[CONF_KIT_PHOTO_KEEP_MINUTES] = 30.0
    await _start(hass, mock_entry, freezer)
    client = await connect()
    manager = mock_entry.runtime_data.kit_photo
    photo = (await _upload(client))["result"]
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    await hass.services.async_call(
        DOMAIN, "log_water_test", {**result["values"], "source": "photo"}, blocking=True
    )
    assert manager.pending() == 1
    freezer.tick(timedelta(minutes=20))
    assert manager.pending() == 1
    freezer.tick(timedelta(minutes=11))
    assert manager.pending() == 0


async def test_options_of_the_kit(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """The kind of kit and its scales are set from the options."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    flow = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert "kit_photo" in flow["menu_options"]
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "kit_photo"}
    )
    assert flow["type"] is FlowResultType.FORM
    wrong = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {CONF_KIT_PROFILE: "oto_phenol_red", CONF_KIT_CHLORINE_SCALE: "3 2 1"},
    )
    assert wrong["errors"] == {CONF_KIT_CHLORINE_SCALE: "kit_scale"}
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            CONF_KIT_PROFILE: "dpd_phenol_red",
            CONF_KIT_CHLORINE_SCALE: "0,5 1 2 3 5",
            CONF_KIT_PH_SCALE: "6.8 7.2 7.6 7.8 8.2",
            CONF_KIT_PHOTO_AUTO_LOG: False,
            CONF_KIT_PHOTO_KEEP_MINUTES: 0,
        },
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert mock_entry.options[CONF_KIT_PHOTO_AI_TASK] is None

    photo = (await _upload(client))["result"]
    assert photo["profile"] == {
        "key": "dpd_phenol_red",
        "tubes": [
            {"key": "free_chlorine", "scale": [0.5, 1.0, 2.0, 3.0, 5.0]},
            {"key": "ph", "scale": [6.8, 7.2, 7.6, 7.8, 8.2]},
        ],
    }
    # The same picture read against the scale of the user.
    result = (await _analyze(client, photo["photo_id"], positions=positions()))[
        "result"
    ]
    assert result["local"]["profile"] == "dpd_phenol_red"
    assert result["local"]["tubes"]["ph"]["value"] == pytest.approx(7.4, abs=0.07)


# --- 0.8.20: the kit is found in the photo ----------------------------------
# Chlorine half way from 1.0 to 1.5 ppm; pH 7.1, deeper than the print.
CHLORINE = liquid("free_chlorine", 2, 0.5)
PH = liquid("ph", 0, 0.75, 1.4)


@cache
def _kit(**variant: Any) -> tuple[bytes, dict[str, Any], float]:
    """A photo of the kit as a file, its true marks and its strip width."""
    chlorine = variant.pop("chlorine", CHLORINE)
    image, marks, strip = kit_photo(chlorine, PH, **variant)
    return as_jpeg(image, 95), marks, strip


def _worst(found: dict[str, Any], true: dict[str, Any], strip: float) -> float:
    """The worst error of some marks, in widths of a strip (1200 x 900)."""
    return max(mark_errors(found, true, (1200, 900)).values()) / strip


async def test_upload_finds_the_kit(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """The marks come with the answer to the upload, and may be read as
    they are when the kit was found with a high confidence."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    manager = mock_entry.runtime_data.kit_photo
    data, true, strip = _kit(angle=37.0, scale=0.5)
    photo = (await _upload(client, data))["result"]
    assert photo["source"] == "located"
    assert photo["geometry"] == "factory"
    located = photo["located"]
    assert located["confidence"] == "high"
    assert located["angle"] == pytest.approx(37.0, abs=2.0)
    assert located["strip_px"] == pytest.approx(strip, rel=0.05)
    assert (located["mirrored"], located["reason"]) == (False, None)
    assert located["doubtful"] == []
    assert _worst(photo["positions"], true, strip) <= 0.3

    result = (await _analyze(client, photo["photo_id"]))["result"]
    assert result["marks"] == "located"
    assert (result["verdict"], result["can_log"]) == ("local", True)
    assert result["doubtful"] is False
    assert result["values"]["ph"] == pytest.approx(7.1, abs=0.05)
    assert result["values"]["free_chlorine"] == pytest.approx(1.25, abs=0.25)
    assert result["tubes"] == {
        "free_chlorine": {"doubtful": False, "range": None, "above": None},
        "ph": {"doubtful": False, "range": None, "above": None},
    }
    # Nothing was corrected: nothing is learned, the marks are kept.
    assert manager.geometries == {}
    assert manager.template["positions"] == photo["positions"]

    # No kit in the next photo: nothing is made up; the marks of the last
    # photo are offered, and are not taken as seen by the user.
    other = (await _upload(client, as_jpeg(chart_photo())))["result"]
    assert other["located"]["confidence"] == "low"
    assert other["located"]["reason"] == "no_kit"
    assert other["located"]["angle"] is None
    assert other["source"] == "template"
    assert other["positions"] == photo["positions"]
    result = (await _analyze(client, other["photo_id"]))["result"]
    assert result["marks"] == "unsure"
    assert (result["can_log"], result["doubtful"]) == (False, True)
    assert all(tube["doubtful"] for tube in result["tubes"].values())
    # The marks of the photo before are still the ones kept.
    assert manager.template["positions"] == photo["positions"]

    # Locate again: the same answer for the same photo.
    await client.send_json_auto_id(
        {"type": "poolwise/kit_photo/locate", "photo_id": photo["photo_id"]}
    )
    again = (await client.receive_json())["result"]
    assert again["located"] == located
    assert again["positions"] == photo["positions"]
    await client.send_json_auto_id(
        {"type": "poolwise/kit_photo/locate", "photo_id": "gone"}
    )
    assert (await client.receive_json())["error"]["code"] == "kit_photo_not_found"


@pytest.mark.parametrize(
    ("variant", "reason", "doubtful"),
    [
        ({"mirror": True, "angle": 20.0}, "mirrored", []),
        ({"cover": ("ph:0",)}, "covered", ["ph:0"]),
        ({"scale": 0.31}, None, None),
    ],
    ids=["mirrored", "covered", "small"],
)
async def test_a_kit_to_review_is_not_logged_unseen(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
    variant: dict[str, Any],
    reason: str | None,
    doubtful: list[str] | None,
) -> None:
    """A medium confidence: the marks are put and are to be reviewed. Read
    as they come the reading is doubtful; once seen it is a reading."""
    with_ai[CONF_KIT_PHOTO_AUTO_LOG] = True
    await _start(hass, mock_entry, freezer)
    client = await connect()
    FakeAI(hass, {"ph": 7.1, "free_chlorine": 1.25})
    probes = mock_entry.runtime_data.probes
    data, true, strip = _kit(**variant)
    photo = (await _upload(client, data))["result"]
    assert photo["source"] == "located"
    assert photo["located"]["confidence"] == "medium"
    if doubtful is not None:
        assert photo["located"]["reason"] == reason
        assert photo["located"]["doubtful"] == doubtful
    assert _worst(photo["positions"], true, strip) <= 0.3

    result = (await _analyze(client, photo["photo_id"]))["result"]
    assert result["marks"] == "unsure"
    assert (result["can_log"], result["doubtful"]) == (False, True)
    assert result["logged"] is False
    assert "ph" not in probes.references
    # The same marks, not said to be seen: still not logged by itself.
    result = (await _analyze(client, photo["photo_id"], positions=photo["positions"]))[
        "result"
    ]
    assert result["marks"] == "given"
    assert result["logged"] is False


async def test_action_without_positions_finds_the_kit(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    tmp_path: Path,
) -> None:
    """The action looks for the kit first. Found with a high confidence it
    is a reading like any other; found with less, or with marks given by
    the call, it is not logged by itself."""
    with_ai[CONF_KIT_PHOTO_AUTO_LOG] = True
    await _start(hass, mock_entry, freezer)
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    FakeAI(hass, {"ph": 7.1, "free_chlorine": 1.25})
    probes = mock_entry.runtime_data.probes

    async def _call(data: bytes, **extra: Any) -> dict[str, Any]:
        file = tmp_path / "kit.jpg"
        file.write_bytes(data)
        return await hass.services.async_call(
            DOMAIN,
            "analyze_kit_photo",
            {"media": str(file), **extra},
            blocking=True,
            return_response=True,
        )

    # A kit that is small in the photo: found, but not for sure.
    small, true, _ = _kit(scale=0.31)
    result = await _call(small)
    assert result["marks"] == "unsure"
    assert (result["can_log"], result["doubtful"]) == (False, True)
    assert result["logged"] is False
    # Its marks given by the call: read, and left for someone to confirm.
    result = await _call(small, positions=true)
    assert result["marks"] == "given"
    assert (result["verdict"], result["can_log"]) == ("agree", True)
    assert result["logged"] is False
    assert "ph" not in probes.references

    # No kit at all, and marks from before: doubtful.
    result = await _call(as_jpeg(chart_photo()))
    assert result["marks"] == "unsure"
    assert (result["can_log"], result["doubtful"]) == (False, True)
    assert result["logged"] is False

    result = await _call(_kit(angle=90.0)[0])
    assert result["marks"] == "located"
    assert result["verdict"] == "agree"
    assert result["logged"] is True
    assert probes.references["ph"]["value"] == pytest.approx(7.1, abs=0.05)
    assert "doubtful" not in probes.references["ph"]


async def test_chlorine_as_a_range_and_one_good_value(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """A chlorine deeper than its last strip: no value, "1.5 or more"
    apart, and the pH still a good one. Logged together, only the chlorine the
    user picked is kept as doubtful."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    probes = mock_entry.runtime_data.probes
    data, _, _ = _kit(chlorine=liquid("free_chlorine", 3, 1.0, 1.3))
    photo = (await _upload(client, data))["result"]
    result = (await _analyze(client, photo["photo_id"]))["result"]
    assert result["values"]["free_chlorine"] is None
    assert result["tubes"]["free_chlorine"] == {
        "doubtful": True,
        "range": [1.5, None],
        "above": None,
    }
    assert result["tubes"]["ph"] == {"doubtful": False, "range": None, "above": None}
    assert result["local"]["warnings"] == ["maybe_high_chlorine"]
    assert result["values"]["ph"] == pytest.approx(7.1, abs=0.05)
    assert result["local"]["issues"] == ["range_free_chlorine"]
    assert result["local"]["marks"] == {"range_free_chlorine": ["free_chlorine:-1"]}
    assert result["can_log"] is False  # not the two of them as they are

    # The user picks 3.0 in the comparison: that value is the doubtful one.
    await hass.services.async_call(
        DOMAIN,
        "log_water_test",
        {
            "ph": result["values"]["ph"],
            "free_chlorine": 3.0,
            "source": "photo",
            "doubtful": ["free_chlorine"],
        },
        blocking=True,
    )
    assert probes.references["free_chlorine"]["value"] == 3.0
    assert probes.references["free_chlorine"]["doubtful"] is True
    assert probes.references["ph"]["source"] == "photo"
    assert "doubtful" not in probes.references["ph"]

    # And the other way round; a boolean still means every value.
    await hass.services.async_call(
        DOMAIN,
        "log_water_test",
        {"ph": 7.2, "free_chlorine": 1.0, "source": "photo", "doubtful": ["ph"]},
        blocking=True,
    )
    assert probes.references["ph"]["doubtful"] is True
    assert "doubtful" not in probes.references["free_chlorine"]
    await hass.services.async_call(
        DOMAIN,
        "log_water_test",
        {"ph": 7.2, "free_chlorine": 1.0, "source": "photo", "doubtful": True},
        blocking=True,
    )
    assert probes.references["ph"]["doubtful"] is True
    assert probes.references["free_chlorine"]["doubtful"] is True
    await hass.services.async_call(
        DOMAIN,
        "log_water_test",
        {"ph": 7.2, "free_chlorine": 1.0, "source": "photo", "doubtful": []},
        blocking=True,
    )
    assert "doubtful" not in probes.references["ph"]
    assert "doubtful" not in probes.references["free_chlorine"]
    with pytest.raises(Exception, match="doubtful"):
        await hass.services.async_call(
            DOMAIN,
            "log_water_test",
            {"ph": 7.2, "source": "photo", "doubtful": ["colour"]},
            blocking=True,
        )


async def test_cut_out_from_the_original_file(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """A kit that is small in the photo: the card sends a cut-out around
    it from the file. It takes the place of the photo, and the marks kept
    for the next photo are those of the whole photo."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    manager = mock_entry.runtime_data.kit_photo
    original, true, strip = kit_photo(CHLORINE, PH, size=(2400, 1800), scale=0.28)
    # What the card sends first: the whole photo, at half its size.
    sent = original.reshape(900, 2, 1200, 2, 3).mean(axis=(1, 3)).astype(np.uint8)
    photo = (await _upload(client, as_jpeg(sent, 95)))["result"]
    assert photo["located"]["confidence"] == "medium"
    assert photo["located"]["strip_px"] < 24.0

    frame = [0.3, 0.2, 0.7, 0.8]
    part = original[360:1440, 720:1680]
    await client.send_json_auto_id(
        {
            "type": "poolwise/kit_photo/upload",
            "image": base64.b64encode(as_jpeg(part, 95)).decode(),
            "frame": frame,
            "replaces": photo["photo_id"],
        }
    )
    cut = (await client.receive_json())["result"]
    assert manager.pending() == 1  # it took the place of the photo
    answer = await _analyze(client, photo["photo_id"])
    assert answer["error"]["code"] == "kit_photo_not_found"
    assert (cut["width"], cut["height"]) == (960, 1080)
    assert cut["located"]["confidence"] == "high"
    assert cut["located"]["strip_px"] == pytest.approx(strip, rel=0.05)

    result = (
        await _analyze(
            client, cut["photo_id"], positions=cut["positions"], confirmed=True
        )
    )["result"]
    assert result["can_log"] is True
    assert result["values"]["ph"] == pytest.approx(7.1, abs=0.05)
    # Kept as fractions of the whole photo, not of the cut-out.
    kept = manager.template["positions"]
    errors = mark_errors(kept, true, (2400, 1800))
    assert max(errors.values()) / strip <= 0.3

    # Offered as they are for a whole photo, and moved for a cut-out.
    whole = (await _upload(client, as_jpeg(chart_photo())))["result"]
    assert (whole["source"], whole["positions"]) == ("template", kept)
    await client.send_json_auto_id(
        {
            "type": "poolwise/kit_photo/upload",
            "image": base64.b64encode(as_jpeg(chart_photo())).decode(),
            "frame": frame,
        }
    )
    moved = (await client.receive_json())["result"]
    assert moved["source"] == "template"
    x, y = kept["ph"]["tube"]
    assert moved["positions"]["ph"]["tube"] == pytest.approx(
        [(x - 0.3) / 0.4, (y - 0.2) / 0.6], abs=2e-4
    )
    # A cut-out the marks do not fit in: nothing to offer.
    await client.send_json_auto_id(
        {
            "type": "poolwise/kit_photo/upload",
            "image": base64.b64encode(as_jpeg(chart_photo())).decode(),
            "frame": [0.0, 0.0, 0.3, 0.3],
        }
    )
    outside = (await client.receive_json())["result"]
    assert (outside["source"], outside["positions"]) == (None, None)
    await client.send_json_auto_id(
        {
            "type": "poolwise/kit_photo/upload",
            "image": base64.b64encode(as_jpeg(chart_photo())).decode(),
            "frame": [0.6, 0.0, 0.3, 0.3],
        }
    )
    assert (await client.receive_json())["error"]["code"] == "kit_photo_positions"


async def test_geometry_is_learned_from_checked_marks(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    entry_options: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """A kit with other scales has no known geometry: marked by hand once,
    by a user, it is found by itself from then on, with the colours seen in
    that photo. Changing the scales, or asking for it, forgets it."""
    entry_options[CONF_KIT_CHLORINE_SCALE] = "0.5 1 2 3 5"
    await _start(hass, mock_entry, freezer)
    client = await connect()
    coordinator = mock_entry.runtime_data
    manager = coordinator.kit_photo
    data, true, strip = _kit(angle=37.0)
    photo = (await _upload(client, data))["result"]
    assert photo["geometry"] is None
    assert (photo["located"], photo["positions"], photo["source"]) == (None,) * 3

    # Marks nobody has seen teach nothing.
    await _analyze(client, photo["photo_id"], positions=true)
    assert manager.geometries == {}
    # Marks that cannot be those of a flat kit teach nothing either.
    bent = {key: {**where} for key, where in true.items()}
    bent["ph"] = {
        "tube": true["ph"]["tube"],
        "strips": [
            true["ph"]["strips"][0],
            true["ph"]["strips"][1],
            [true["ph"]["strips"][2][0] + 0.03, true["ph"]["strips"][2][1] - 0.04],
            *true["ph"]["strips"][3:],
        ],
    }
    await _analyze(client, photo["photo_id"], positions=bent, confirmed=True)
    assert manager.geometries == {}
    # Marks on the white of the kit: the reading does not know its strips,
    # nothing is learned.
    shift = np.array(true["ph"]["tube"]) - np.array(true["ph"]["strips"][1])
    off = {
        **true,
        "ph": {
            "tube": true["ph"]["tube"],
            "strips": [
                (np.array(strip) + 0.45 * shift).tolist()
                for strip in true["ph"]["strips"]
            ],
        },
    }
    result = (await _analyze(client, photo["photo_id"], positions=off, confirmed=True))[
        "result"
    ]
    assert "strips_ph" in result["local"]["issues"]
    assert manager.geometries == {}

    result = (
        await _analyze(client, photo["photo_id"], positions=true, confirmed=True)
    )["result"]
    assert result["marks"] == "confirmed"
    key = signature(manager.profile)
    assert list(manager.geometries) == [key]
    stored = manager.geometries[key]
    # Without the turn or the size of that photo: the pH scale lies on x.
    assert [y for _, y in stored["tubes"]["ph"]["strips"]] == pytest.approx(
        [0.0] * 5, abs=0.01
    )
    assert stored["tubes"]["ph"]["strips"][4] == pytest.approx([4.0, 0.0], abs=0.01)
    assert stored["tubes"]["free_chlorine"]["strips"][0][1] > 5.0  # y up
    # The colours seen in the photo, where a strip has a colour to tell.
    assert stored["tubes"]["ph"]["hues"][4] is not None
    assert coordinator._data_to_save()["kit_photo"]["geometries"] == {key: stored}

    # The next photo, turned another way and smaller: found by itself.
    data, true, strip = _kit(angle=200.0, scale=0.6)
    photo = (await _upload(client, data))["result"]
    assert photo["geometry"] == "learned"
    assert photo["source"] == "located"
    assert photo["located"]["confidence"] in ("high", "medium")
    assert _worst(photo["positions"], true, strip) <= 0.3

    # Back to the start, from the card.
    await client.send_json_auto_id(
        {
            "type": "poolwise/kit_photo/locate",
            "photo_id": photo["photo_id"],
            "reset_geometry": True,
        }
    )
    again = (await client.receive_json())["result"]
    assert again["geometry"] is None and again["located"] is None
    assert manager.geometries == {}


async def test_factory_geometry_is_refined_and_restored(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """A mark the user moves refines the geometry of this kit, part of the
    way; what was learned for one kit is not used for another one."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    manager = mock_entry.runtime_data.kit_photo
    data, _, strip = _kit()
    photo = (await _upload(client, data))["result"]
    marks = photo["positions"]
    # Seen and left as they are: nothing to learn.
    await _analyze(client, photo["photo_id"], positions=marks, confirmed=True)
    assert manager.geometries == {}
    # The pH tube marked 0.4 strips further along the tube.
    moved = {key: dict(where) for key, where in marks.items()}
    x, y = marks["ph"]["tube"]
    moved["ph"]["tube"] = [x + 0.4 * strip / 1199, y]
    result = (
        await _analyze(client, photo["photo_id"], positions=moved, confirmed=True)
    )["result"]
    assert result["marks"] == "confirmed"
    key = signature(manager.profile)
    learned = manager.geometries[key]["tubes"]["ph"]["tube"]
    assert 1.21 + 0.05 < learned[0] < 1.21 + 0.3
    assert learned[1] == pytest.approx(1.81, abs=0.1)
    second = (await _upload(client, data))["result"]
    assert second["geometry"] == "learned"
    assert second["located"]["confidence"] == "high"
    assert second["positions"]["ph"]["tube"][0] > x

    # Kept by kit and scales: loading it for another kit uses nothing of it.
    manager.geometries = {"dpd_phenol_red|other": manager.geometries[key]}
    assert manager.geometry_source() == "factory"
    manager.geometries = {key: learned}  # not a geometry at all
    assert manager.geometry_source() == "factory"


async def test_data_kept_by_an_older_version_loads(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    connect: Any,
) -> None:
    """What 0.8.19 stored: a template and nothing else."""
    await _start(hass, mock_entry, freezer)
    client = await connect()
    manager = mock_entry.runtime_data.kit_photo
    for stored in (None, {}, {"template": None}):
        manager.load(stored)
        assert (manager.template, manager.geometries) == (None, {})
    old = {"template": {"profile": "oto_phenol_red", "positions": positions()}}
    manager.load(old)
    assert manager.geometries == {}
    assert manager.as_dict() == {**old, "geometries": {}}
    # Its marks are still offered where the kit is not found.
    photo = (await _upload(client))["result"]
    assert (photo["source"], photo["positions"]) == ("template", positions())
    assert photo["geometry"] == "factory"
    manager.load({**old, "geometries": "nonsense"})
    assert manager.geometries == {}


@pytest.mark.parametrize(
    ("chlorine", "values", "tubes", "issues"),
    [
        (  # amber: OTO above its scale, and a pH that cannot be trusted
            (205, 140, 15),
            {"free_chlorine": None, "ph": pytest.approx(7.1, abs=0.05)},
            {
                "free_chlorine": {"doubtful": True, "range": None, "above": 3.0},
                "ph": {"doubtful": True, "range": None, "above": None},
            },
            ["off_scale_free_chlorine", "high_chlorine_ph"],
        ),
        (  # green: not a colour of the scale, and not its nearest strip
            (60, 170, 90),
            {"free_chlorine": None, "ph": pytest.approx(7.1, abs=0.05)},
            {
                "free_chlorine": {"doubtful": True, "range": None, "above": None},
                "ph": {"doubtful": False, "range": None, "above": None},
            },
            ["no_match_free_chlorine"],
        ),
        (  # deeper than the last strip, in its hue: 1.5 or more
            liquid("free_chlorine", 3, 1.0, 1.3),
            {"free_chlorine": None, "ph": pytest.approx(7.1, abs=0.05)},
            {
                "free_chlorine": {
                    "doubtful": True,
                    "range": [1.5, None],
                    "above": None,
                },
                "ph": {"doubtful": False, "range": None, "above": None},
            },
            ["range_free_chlorine"],
        ),
    ],
)
async def test_chlorine_without_a_value_is_never_logged_by_itself(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    with_ai: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    connect: Any,
    chlorine: tuple[int, int, int],
    values: dict[str, Any],
    tubes: dict[str, Any],
    issues: list[str],
) -> None:
    """Above the scale, off it or open at the top: no chlorine is proposed
    and nothing is logged by itself, whatever an AI task would say."""
    with_ai[CONF_KIT_PHOTO_AUTO_LOG] = True
    await _start(hass, mock_entry, freezer)
    client = await connect()
    ai = FakeAI(hass, {"ph": 7.1, "free_chlorine": 0.5})
    probes = mock_entry.runtime_data.probes
    data, marks, _ = _kit(chlorine=chlorine)
    photo = (await _upload(client, data))["result"]
    result = (
        await _analyze(client, photo["photo_id"], positions=marks, confirmed=True)
    )["result"]
    assert result["values"] == values
    assert result["tubes"] == tubes
    assert result["local"]["issues"] == issues
    assert (result["verdict"], result["can_log"]) == ("retake", False)
    assert result["logged"] is False
    assert ai.calls == []
    assert probes.references == {}
