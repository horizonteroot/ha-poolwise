"""Reading the test kit from a photo.

The user takes a photo of the comparator kit (two tubes, each next to the
strips of its scale) and PoolWise tells the pH and the free chlorine:

* locally, by colorimetry (``model/kit_photo.py``), where the user says
  the tubes and the strips are. The marks are kept as a template, as
  fractions of the photo, and proposed for the next one;
* optionally with an AI task entity as well, which is sent the photo and
  asked for the same two values.

Nothing is logged without the user: the result says whether the reading
is a good one (a good photo and, when both methods ran, both agreeing
within the tolerance of the kit) and the card logs it with
``poolwise.log_water_test`` and the source ``photo``. A reading that is
not good can still be logged, with the values the user corrects and after
one more confirmation: it is kept as ``doubtful`` and counts for less when
a probe is judged. Only with the option to log by itself, and only when
both methods agree, is it logged at once.

A photo lives in memory, never in the configuration folder: until it is
logged or discarded, for a quarter of an hour at most, or for as long as
the option says. It touches the disk only as a temporary file while the AI
task reads it.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import contextlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import io
import logging
import os
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util
import numpy as np
from PIL import Image, ImageCms, ImageOps, UnidentifiedImageError

from .const import (
    CONF_KIT_CHLORINE_SCALE,
    CONF_KIT_CHLORINE_UNCERTAINTY,
    CONF_KIT_PH_SCALE,
    CONF_KIT_PH_UNCERTAINTY,
    CONF_KIT_PHOTO_AI_TASK,
    CONF_KIT_PHOTO_AUTO_LOG,
    CONF_KIT_PHOTO_KEEP_MINUTES,
    CONF_KIT_PROFILE,
    DOMAIN,
)
from .lifecycle import CHECK_PHOTO
from .messages import language
from .model.kit_photo import (
    QUALITY_GOOD,
    TUBE_FREE_CHLORINE,
    TUBE_PH,
    Profile,
    agreement,
    analyze,
    kit_profile,
    parse_scale,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

MAX_BYTES = 20 * 1024 * 1024
MAX_SIDE = 1600  # px: more adds nothing to the colour of a zone
PENDING = timedelta(minutes=15)  # a photo waiting to be logged or discarded
JPEG_TYPE = "image/jpeg"

VERDICT_LOCAL = "local"  # only the local method ran, and the photo is good
VERDICT_AGREE = "agree"  # both methods ran and agree
VERDICT_DISAGREE = "disagree"  # both ran and do not agree: another photo
VERDICT_AI_FAILED = "ai_failed"  # the AI task gave nothing: local only
VERDICT_RETAKE = "retake"  # the photo is not good enough

AI_DOMAIN = "ai_task"
AI_SERVICE = "generate_data"
AI_TASK_NAME = "PoolWise test kit photo"


@dataclass
class Photo:
    """A photo being read."""

    photo_id: str
    image: np.ndarray
    jpeg: bytes
    expires: datetime
    result: dict[str, Any] | None = None
    unsub: Callable[[], None] | None = field(default=None, repr=False)


def decode(data: bytes) -> tuple[np.ndarray, bytes]:
    """An image file as sRGB pixels, upright, and as a JPEG of that.

    Raises ValueError when the bytes are not an image.
    """
    try:
        with Image.open(io.BytesIO(data)) as raw:
            raw.load()
            image = ImageOps.exif_transpose(raw)
            profile = image.info.get("icc_profile")
            if image.mode != "RGB":
                image = image.convert("RGB")
            if profile:
                # A phone may shoot in a wider gamut than sRGB.
                with contextlib.suppress(ImageCms.PyCMSError, OSError, ValueError):
                    image = ImageCms.profileToProfile(
                        image,
                        ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                        ImageCms.createProfile("sRGB"),
                        outputMode="RGB",
                    )
            image.thumbnail((MAX_SIDE, MAX_SIDE))
            pixels = np.asarray(image, dtype=np.uint8).copy()
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=92)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as err:
        raise ValueError(str(err)) from err
    if pixels.ndim != 3 or pixels.shape[0] < 16 or pixels.shape[1] < 16:
        raise ValueError("the image is too small")
    return pixels, buffer.getvalue()


def options_profile(options: dict[str, Any]) -> Profile:
    """The kit of the options: its kind, with the scales of the user."""
    scales: list[tuple[float, ...] | None] = []
    for key in (CONF_KIT_CHLORINE_SCALE, CONF_KIT_PH_SCALE):
        try:
            scales.append(parse_scale(options.get(key)))
        except ValueError:
            scales.append(None)
    return kit_profile(options.get(CONF_KIT_PROFILE), scales[0], scales[1])


def clean_positions(profile: Profile, positions: Any) -> dict[str, Any]:
    """The marks of a photo, checked against the kit; ValueError if wrong."""

    def _point(value: Any) -> list[float]:
        x, y = (float(item) for item in value)
        if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
            raise ValueError("a mark is outside the photo")
        return [round(x, 4), round(y, 4)]

    if not isinstance(positions, dict):
        raise ValueError("no marks")
    cleaned: dict[str, Any] = {}
    try:
        for tube in profile.tubes:
            where = positions[tube.key]
            strips = [_point(strip) for strip in where["strips"]]
            if len(strips) != len(tube.scale):
                raise ValueError("one mark for each strip of the scale")
            cleaned[tube.key] = {"tube": _point(where["tube"]), "strips": strips}
    except (KeyError, TypeError) as err:
        raise ValueError("marks missing") from err
    return cleaned


def _number(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


class KitPhotoManager:
    """Photos of the test kit of one config entry."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.profile = options_profile(self._options)
        self.template: dict[str, Any] | None = None
        self._photos: dict[str, Photo] = {}
        self._files: dict[str, Path] = {}

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise: only the template, never a photo."""
        return {"template": self.template}

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        self.template = (data or {}).get("template") or None

    # --- what the card needs -----------------------------------------------
    @property
    def ai_entity(self) -> str | None:
        """The AI task entity to ask as well, if any."""
        return self._options.get(CONF_KIT_PHOTO_AI_TASK) or None

    def proposed(self) -> dict[str, Any] | None:
        """The marks of the last photo, when they still fit the kit."""
        template = self.template
        if not template or template.get("profile") != self.profile.key:
            return None
        try:
            return clean_positions(self.profile, template.get("positions"))
        except ValueError:
            return None

    def tolerances(self) -> dict[str, float]:
        """How far two readings of the kit may be apart and still agree."""
        return {
            TUBE_PH: float(self._options[CONF_KIT_PH_UNCERTAINTY]),
            TUBE_FREE_CHLORINE: float(self._options[CONF_KIT_CHLORINE_UNCERTAINTY]),
        }

    def describe(self, photo: Photo) -> dict[str, Any]:
        """A photo taken in, for the card to mark."""
        return {
            "photo_id": photo.photo_id,
            "width": int(photo.image.shape[1]),
            "height": int(photo.image.shape[0]),
            "profile": self.profile.as_dict(),
            "positions": self.proposed(),
            "ai": self.ai_entity is not None,
            "tolerances": self.tolerances(),
        }

    # --- photos ------------------------------------------------------------
    async def async_add(self, data: bytes) -> Photo:
        """Take a photo in: it waits here to be read, logged or discarded."""
        if len(data) > MAX_BYTES:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="kit_photo_too_large"
            )
        try:
            image, jpeg = await self._hass.async_add_executor_job(decode, data)
        except ValueError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="kit_photo_invalid"
            ) from err
        self._purge()
        photo = Photo(uuid4().hex, image, jpeg, dt_util.utcnow() + PENDING)
        self._photos[photo.photo_id] = photo
        self._expire_later(photo)
        return photo

    def get(self, photo_id: str) -> Photo:
        """A photo that is still here."""
        self._purge()
        photo = self._photos.get(photo_id)
        if photo is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="kit_photo_not_found"
            )
        return photo

    def _expire_later(self, photo: Photo) -> None:
        if photo.unsub is not None:
            photo.unsub()
        delay = max((photo.expires - dt_util.utcnow()).total_seconds(), 0) + 1

        @callback
        def _expired(_now: datetime) -> None:
            photo.unsub = None
            self._purge()

        photo.unsub = async_call_later(self._hass, delay, _expired)

    def _drop(self, photo_id: str) -> None:
        photo = self._photos.pop(photo_id, None)
        if photo is not None and photo.unsub is not None:
            photo.unsub()
            photo.unsub = None

    def _purge(self) -> None:
        now = dt_util.utcnow()
        for photo_id, photo in list(self._photos.items()):
            if now >= photo.expires:
                self._drop(photo_id)

    @callback
    def async_finish(self, photo_id: str | None = None) -> None:
        """A photo was logged or discarded (None: every one that was read).

        It is deleted, unless the options keep it for some minutes.
        """
        keep = float(self._options.get(CONF_KIT_PHOTO_KEEP_MINUTES) or 0)
        for key, photo in list(self._photos.items()):
            if photo_id is None and photo.result is None:
                continue
            if photo_id is not None and key != photo_id:
                continue
            if keep <= 0:
                self._drop(key)
            else:
                photo.expires = dt_util.utcnow() + timedelta(minutes=keep)
                self._expire_later(photo)

    @callback
    def async_shutdown(self) -> None:
        """The entry unloads: nothing is kept."""
        for photo_id in list(self._photos):
            self._drop(photo_id)

    def pending(self) -> int:
        """How many photos are held now."""
        self._purge()
        return len(self._photos)

    def file_of(self, photo_id: str) -> Path | None:
        """The temporary file of a photo the AI task is reading."""
        return self._files.get(photo_id)

    # --- reading -----------------------------------------------------------
    async def async_analyze(
        self, photo_id: str, positions: Any | None = None
    ) -> dict[str, Any]:
        """Read a photo: locally, and with the AI task when there is one."""
        photo = self.get(photo_id)
        if positions is None:
            positions = self.proposed()
            if positions is None:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="kit_photo_no_template"
                )
        try:
            marks = clean_positions(self.profile, positions)
        except ValueError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="kit_photo_positions"
            ) from err
        if self.template != {"profile": self.profile.key, "positions": marks}:
            self.template = {"profile": self.profile.key, "positions": marks}
            self._coordinator.async_schedule_save()
        local = await self._hass.async_add_executor_job(
            analyze, photo.image, self.profile, marks
        )
        tolerances = self.tolerances()
        result: dict[str, Any] = {
            "photo_id": photo_id,
            "local": local,
            "ai": None,
            "tolerances": tolerances,
            "values": None,
            "can_log": False,
            "doubtful": False,
            "logged": False,
        }
        if local["quality"] != QUALITY_GOOD:
            result["verdict"] = VERDICT_RETAKE
        elif self.ai_entity is None:
            result["verdict"] = VERDICT_LOCAL
        else:
            second = await self._async_ai(photo)
            result["ai"] = second
            if second.get("error") is not None:
                result["verdict"] = VERDICT_AI_FAILED
            elif agreement(local, second, tolerances):
                result["verdict"] = VERDICT_AGREE
            else:
                result["verdict"] = VERDICT_DISAGREE
        result["can_log"] = result["verdict"] in (
            VERDICT_LOCAL,
            VERDICT_AGREE,
            VERDICT_AI_FAILED,
        )
        # What was read is always offered, for the user to correct and log:
        # by colour, else what the AI task read. A reading that is not good
        # is logged as doubtful.
        result["doubtful"] = not result["can_log"]
        other = result["ai"] if result["ai"] and not result["ai"].get("error") else {}
        result["values"] = {
            key: reading["value"] if reading["value"] is not None else other.get(key)
            for key, reading in local["tubes"].items()
        }
        photo.result = result
        if result["verdict"] == VERDICT_AGREE and self._options.get(
            CONF_KIT_PHOTO_AUTO_LOG
        ):
            await self._coordinator.async_reference(
                {key: float(value) for key, value in result["values"].items()},
                CHECK_PHOTO,
            )
            result["logged"] = True
            self.async_finish(photo_id)
        return result

    async def _async_ai(self, photo: Photo) -> dict[str, Any]:
        """Ask the AI task for the two values of the photo."""
        hass = self._hass
        entity_id = self.ai_entity
        path = await hass.async_add_executor_job(_write_temporary, photo.jpeg)
        self._files[photo.photo_id] = path
        try:
            response = await hass.services.async_call(
                AI_DOMAIN,
                AI_SERVICE,
                {
                    "task_name": AI_TASK_NAME,
                    "entity_id": entity_id,
                    "instructions": self._instructions(),
                    "structure": AI_STRUCTURE,
                    "attachments": [
                        {
                            "media_content_id": media_id(
                                self._coordinator.config_entry.entry_id, photo.photo_id
                            ),
                            "media_content_type": JPEG_TYPE,
                        }
                    ],
                },
                blocking=True,
                return_response=True,
            )
        except asyncio.CancelledError:
            raise
        except Exception as err:  # whatever the AI task raises
            _LOGGER.warning("The AI task %s could not read the kit: %s", entity_id, err)
            return {"error": str(err) or type(err).__name__}
        finally:
            self._files.pop(photo.photo_id, None)
            await hass.async_add_executor_job(_remove, path)
        data = (response or {}).get("data")
        if not isinstance(data, dict):
            return {"error": "no data"}
        return {
            TUBE_PH: _number(data.get("ph")),
            TUBE_FREE_CHLORINE: _number(data.get("free_chlorine")),
            "confidence": _number(data.get("confidence")),
            "notes": str(data.get("notes") or "") or None,
            "error": None,
        }

    def _instructions(self) -> str:
        scales = {
            tube.key: ", ".join(f"{value:g}" for value in tube.scale)
            for tube in self.profile.tubes
        }
        reagent = "DPD (pink)" if "dpd" in self.profile.key else "OTO (yellow)"
        answer_in = "Spanish" if language(self._hass) == "es" else "English"
        return (
            "The attached photo shows a pool water comparator test kit with two "
            "tubes of water. Next to each tube are the printed reference colour "
            "strips of its scale, each with its value. One tube measures free "
            f"chlorine with {reagent}; the values of its strips are "
            f"{scales[TUBE_FREE_CHLORINE]} ppm. The other tube measures pH with "
            "phenol red (yellow to magenta); the values of its strips are "
            f"{scales[TUBE_PH]}. For each tube, compare the colour of the liquid "
            "with its own strips in the same photo, find the two strips it lies "
            "between and estimate the value between them. Ignore reflections and "
            "printed text. Give the pH with two decimals at most and the free "
            "chlorine in ppm. Give your confidence from 0 to 1, lower if the "
            "light is uneven, there are reflections or a tube is off its scale. "
            f"Write the notes in {answer_in}, in one short sentence."
        )


AI_STRUCTURE: dict[str, Any] = {
    "ph": {
        "description": "pH of the water read from the phenol red tube",
        "required": True,
        "selector": {"number": {"min": 0, "max": 14, "step": 0.01, "mode": "box"}},
    },
    "free_chlorine": {
        "description": "Free chlorine in ppm read from the chlorine tube",
        "required": True,
        "selector": {"number": {"min": 0, "max": 50, "step": 0.01, "mode": "box"}},
    },
    "confidence": {
        "description": "Confidence in the reading, from 0 to 1",
        "selector": {"number": {"min": 0, "max": 1, "step": 0.01, "mode": "box"}},
    },
    "notes": {
        "description": "One short sentence on the quality of the photo",
        "selector": {"text": {}},
    },
}


def media_id(entry_id: str, photo_id: str) -> str:
    """Media source id of a photo held by PoolWise."""
    return f"media-source://{DOMAIN}/{entry_id}/{photo_id}"


def _write_temporary(data: bytes) -> Path:
    handle, name = tempfile.mkstemp(prefix="poolwise_kit_", suffix=".jpg")
    with os.fdopen(handle, "wb") as file:
        file.write(data)
    return Path(name)


def _remove(path: Path) -> None:
    path.unlink(missing_ok=True)


def _read_file(path: str) -> bytes:
    with open(path, "rb") as file:
        return file.read(MAX_BYTES + 1)


async def async_fetch_image(
    hass: HomeAssistant, entity_id: str | None, media: str | None
) -> bytes:
    """The bytes of a photo from an image or camera entity, or from media.

    ``media`` is a media source id that resolves to a local file, or a path
    Home Assistant is allowed to read.
    """
    if entity_id is not None:
        domain = entity_id.split(".", 1)[0]
        try:
            if domain == "camera":
                from homeassistant.components import camera

                return (await camera.async_get_image(hass, entity_id)).content
            from homeassistant.components import image

            return (await image.async_get_image(hass, entity_id)).content
        except (HomeAssistantError, KeyError) as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="kit_photo_source",
                translation_placeholders={"source": entity_id},
            ) from err
    assert media is not None
    path: str | None = media
    if media.startswith("media-source://"):
        from homeassistant.components import media_source

        try:
            resolved = await media_source.async_resolve_media(hass, media, None)
        except (HomeAssistantError, KeyError) as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="kit_photo_source",
                translation_placeholders={"source": media},
            ) from err
        path = str(resolved.path) if resolved.path is not None else None
    elif not hass.config.is_allowed_path(media):
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="kit_photo_path_not_allowed",
            translation_placeholders={"source": media},
        )
    if path is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="kit_photo_source",
            translation_placeholders={"source": media},
        )
    try:
        return await hass.async_add_executor_job(_read_file, path)
    except OSError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="kit_photo_source",
            translation_placeholders={"source": media},
        ) from err
