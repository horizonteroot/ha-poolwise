"""Official weather warnings, from whatever tells them, in one shape.

Pure Python. Two sources are read:

- the attributes of a warning entity of Home Assistant, as the MeteoAlarm
  integration gives them (``awareness_type``, ``awareness_level``, ``onset``,
  ``expires``...), or a list of them under ``alerts``;
- the CAP files of AEMET OpenData (a tar archive with one XML file for each
  warning), filtered by the warning zone.

Both end up as ``Alert``: a kind (rain, storm, wind, heat, cold, coastal,
dust, other), a level (yellow, orange, red), a start and an end.
"""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
import io
import json
import tarfile
from typing import Any
from xml.etree import ElementTree as ET

from .episodes import (
    ALERT_COASTAL,
    ALERT_COLD,
    ALERT_DUST,
    ALERT_HEAT,
    ALERT_LEVELS,
    ALERT_ORANGE,
    ALERT_OTHER,
    ALERT_RAIN,
    ALERT_RED,
    ALERT_STORM,
    ALERT_WIND,
    ALERT_YELLOW,
    Alert,
)

# Awareness types of MeteoAlarm, by their number.
METEOALARM_TYPES = {
    1: ALERT_WIND,
    2: ALERT_COLD,  # snow and ice
    3: ALERT_STORM,
    5: ALERT_HEAT,
    6: ALERT_COLD,
    7: ALERT_COASTAL,
    10: ALERT_RAIN,
    12: ALERT_RAIN,  # flooding
    13: ALERT_RAIN,  # rain and flood
}
METEOALARM_LEVELS = {2: ALERT_YELLOW, 3: ALERT_ORANGE, 4: ALERT_RED}
SEVERITY_LEVELS = {
    "moderate": ALERT_YELLOW,
    "severe": ALERT_ORANGE,
    "extreme": ALERT_RED,
}
# Words that tell the kind when no code does, in English and Spanish.
KIND_WORDS = (
    (ALERT_STORM, ("thunder", "storm", "tormenta", "lightning")),
    (ALERT_DUST, ("dust", "polvo", "calima")),
    (ALERT_RAIN, ("rain", "lluvia", "precipit", "flood", "inundac")),
    (ALERT_WIND, ("wind", "viento", "gust", "racha")),
    (ALERT_HEAT, ("heat", "high temp", "high-temp", "calor", "máxima", "maxima")),
    (
        ALERT_COLD,
        (
            "cold",
            "low temp",
            "low-temp",
            "frost",
            "frío",
            "frio",
            "helada",
            "mínima",
            "minima",
            "snow",
            "nieve",
            "nevada",
            "ice",
            "hielo",
        ),
    ),
    (ALERT_COASTAL, ("coast", "coster")),
)
LEVEL_WORDS = (
    (ALERT_RED, ("red", "rojo", "extreme")),
    (ALERT_ORANGE, ("orange", "naranja", "severe")),
    (ALERT_YELLOW, ("yellow", "amarillo", "moderate")),
)
# Phenomena of the warnings of AEMET, by their code.
AEMET_KINDS = {
    "PR": ALERT_RAIN,
    "TO": ALERT_STORM,
    "VI": ALERT_WIND,
    "TA": ALERT_HEAT,
    "TI": ALERT_COLD,
    "NE": ALERT_COLD,
    "CO": ALERT_COASTAL,
    "PO": ALERT_DUST,
}
AEMET_LEVELS = {
    "amarillo": ALERT_YELLOW,
    "naranja": ALERT_ORANGE,
    "rojo": ALERT_RED,
}
DEFAULT_LENGTH = timedelta(hours=12)  # a warning that does not say when it ends
MAX_CAP_BYTES = 2_000_000  # one warning file is a few kB
MAX_CAP_FILES = 2000


def parse_time(value: Any) -> datetime | None:
    """A time of a warning; one without a zone is taken as UTC."""
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str) and value.strip():
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _number(value: Any) -> int | None:
    """The leading number of ``"2; yellow; Moderate"``."""
    head = str(value or "").split(";")[0].strip()
    return int(head) if head.isdigit() else None


def _by_words(text: str, table: tuple[tuple[str, tuple[str, ...]], ...]) -> str | None:
    lowered = text.lower()
    for found, words in table:
        if any(word in lowered for word in words):
            return found
    return None


def from_attributes(
    attributes: dict[str, Any], source: str, now: datetime
) -> Alert | None:
    """One warning from the attributes of an entity; None: not a warning."""
    words = " ".join(
        str(attributes.get(key) or "")
        for key in ("awareness_type", "event", "headline")
    )
    kind = METEOALARM_TYPES.get(_number(attributes.get("awareness_type")) or 0)
    if kind is None:
        kind = _by_words(words, KIND_WORDS)
    level = METEOALARM_LEVELS.get(_number(attributes.get("awareness_level")) or 0)
    if level is None:
        level = _by_words(str(attributes.get("awareness_level") or ""), LEVEL_WORDS)
    if level is None:
        level = SEVERITY_LEVELS.get(str(attributes.get("severity") or "").lower())
    if level is None:
        level = _by_words(str(attributes.get("level") or ""), LEVEL_WORDS)
    if level is None:
        return None
    start = (
        parse_time(attributes.get("onset"))
        or parse_time(attributes.get("effective"))
        or parse_time(attributes.get("start"))
        or now
    )
    end = (
        parse_time(attributes.get("expires"))
        or parse_time(attributes.get("end"))
        or start + DEFAULT_LENGTH
    )
    if end <= start:
        return None
    headline = str(attributes.get("headline") or attributes.get("event") or "")
    area = str(attributes.get("areaDesc") or attributes.get("area") or "")
    return Alert(
        kind or ALERT_OTHER, level, start, end, source, headline[:200], area[:100]
    )


def from_entity(
    state: str, attributes: dict[str, Any], source: str, now: datetime
) -> list[Alert]:
    """The warnings a warning entity shows now."""
    if state in ("off", "unavailable", "unknown"):
        return []
    found: list[Alert] = []
    listed = attributes.get("alerts")
    if isinstance(listed, list):
        for item in listed:
            if isinstance(item, dict):
                alert = from_attributes(item, source, now)
                if alert is not None:
                    found.append(alert)
    alert = from_attributes(attributes, source, now)
    if alert is not None:
        found.append(alert)
    return found


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _child(node: ET.Element, name: str) -> ET.Element | None:
    return next((child for child in node if _local(child.tag) == name), None)


def _text(node: ET.Element, name: str) -> str:
    child = _child(node, name)
    return (child.text or "").strip() if child is not None else ""


def _named(node: ET.Element, group: str) -> dict[str, str]:
    """The ``valueName``/``value`` pairs of a CAP group (parameter, geocode...)."""
    pairs: dict[str, str] = {}
    for child in node:
        if _local(child.tag) == group:
            pairs[_text(child, "valueName")] = _text(child, "value")
    return pairs


def from_cap(xml: bytes, zone: str | None, source: str = "aemet") -> list[Alert]:
    """The warnings of one CAP file of AEMET for a warning zone.

    ``zone`` is the code of the zone as the warnings give it (six digits);
    None takes every zone of the file.
    """
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return []
    found: list[Alert] = []
    seen: set[tuple[str, str, datetime]] = set()
    for info in root:
        if _local(info.tag) != "info":
            continue
        parameters = _named(info, "parameter")
        level = AEMET_LEVELS.get(
            next(
                (v for k, v in parameters.items() if k.lower().endswith("nivel")), ""
            ).lower()
        )
        if level is None:
            continue  # green: nothing to warn of
        codes = _named(info, "eventCode")
        code = next((v for k, v in codes.items() if k.lower().endswith("fenomeno")), "")
        kind = AEMET_KINDS.get(code.split(";")[0].strip().upper())
        if kind is None:
            kind = _by_words(_text(info, "event"), KIND_WORDS) or ALERT_OTHER
        areas = [area for area in info if _local(area.tag) == "area"]
        zones = {value for area in areas for value in _named(area, "geocode").values()}
        if zone and zone not in zones:
            continue
        # The zone in words: that of the zone asked for, or the first one.
        named = next(
            (
                _text(area, "areaDesc")
                for area in areas
                if not zone or zone in _named(area, "geocode").values()
            ),
            "",
        )
        start = parse_time(_text(info, "onset")) or parse_time(_text(info, "effective"))
        end = parse_time(_text(info, "expires"))
        if start is None or end is None or end <= start:
            continue
        key = (kind, level, start)
        if key in seen:
            continue  # the same warning in another language
        seen.add(key)
        headline = _text(info, "headline") or _text(info, "event")
        found.append(
            Alert(kind, level, start, end, source, headline[:200], named[:100])
        )
    return found


def jwt_expiry(token: Any) -> datetime | None:
    """When a key that is a JWT expires; None when it does not say.

    Only the ``exp`` field of the payload is read, from its base64: the
    signature is not checked and nothing else of the key is kept.
    """
    parts = str(token or "").strip().split(".")
    if len(parts) != 3:
        return None
    try:
        padded = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded))
        return datetime.fromtimestamp(float(payload["exp"]), UTC)
    except ValueError, TypeError, KeyError, OverflowError, OSError:
        return None


def from_cap_archive(data: bytes, zone: str | None) -> list[Alert]:
    """The warnings of a zone in what AEMET OpenData returns.

    A tar archive (compressed or not) with one CAP file for each warning;
    a single CAP file is read too.
    """
    found: list[Alert] = []
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as archive:
            for count, member in enumerate(archive):
                if count >= MAX_CAP_FILES:
                    break
                if not member.isfile() or member.size > MAX_CAP_BYTES:
                    continue
                handle = archive.extractfile(member)
                if handle is not None:
                    found.extend(from_cap(handle.read(), zone))
    except tarfile.TarError:
        found = from_cap(data, zone)
    unique: dict[tuple[str, str, datetime, datetime], Alert] = {}
    for alert in found:
        unique[(alert.kind, alert.level, alert.start, alert.end)] = alert
    return sorted(
        unique.values(),
        key=lambda a: (a.start, ALERT_LEVELS.index(a.level)),
    )
