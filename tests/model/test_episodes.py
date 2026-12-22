# ruff: noqa: E501
"""Weather episodes: what is detected from a forecast, and what is learned."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import io
import tarfile

from custom_components.poolwise.model.episodes import (
    ALERT_ORANGE,
    ALERT_RAIN,
    ALERT_RED,
    ALERT_STORM,
    ALERT_WIND,
    ALERT_YELLOW,
    KIND_FROST,
    KIND_HEAT,
    KIND_HEAVY_RAIN,
    KIND_MUD_RAIN,
    KIND_STORM,
    KIND_WIND,
    LEVEL_HIGH,
    LEVEL_LOW,
    LEVEL_MEDIUM,
    LEVEL_NONE,
    SOURCE_ALERT,
    SOURCE_DUST,
    SOURCE_FORECAST,
    Alert,
    Dust,
    Episode,
    Hour,
    Learned,
    Settings,
    chlorine_share,
    detect,
    extra_hours,
    risk,
)
from custom_components.poolwise.model.warnings import (
    from_cap,
    from_cap_archive,
    from_entity,
)

NOW = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)
SETTINGS = Settings()


def _hours(count: int = 48, **special: dict) -> list[Hour]:
    """A quiet forecast, with the hours given by their offset changed."""
    items = []
    for offset in range(count):
        values = {"rain": 0.0, "probability": 0.0, "wind": 10.0, "temperature": 24.0}
        values.update(special.get(f"h{offset}", {}))
        items.append(Hour(at=NOW + timedelta(hours=offset), **values))
    return items


def _dust(count: int = 48, **special: float) -> list[Dust]:
    return [
        Dust(at=NOW + timedelta(hours=offset), dust=special.get(f"h{offset}", 10.0))
        for offset in range(count)
    ]


def _detect(hourly=None, daily=None, dust=None, alerts=None) -> list[Episode]:
    return detect(
        NOW, hourly or [], daily or [], dust or [], alerts or [], SETTINGS, UTC
    )


def _kinds(episodes: list[Episode]) -> list[str]:
    return [episode.kind for episode in episodes]


def test_a_quiet_forecast_has_no_episodes() -> None:
    assert _detect(_hours(), dust=_dust()) == []


def test_heavy_rain_by_the_hour() -> None:
    wet = {"rain": 12.0, "probability": 90.0, "condition": "pouring"}
    episodes = _detect(_hours(h20=wet, h21=wet))
    assert _kinds(episodes) == [KIND_HEAVY_RAIN]
    episode = episodes[0]
    assert episode.start == NOW + timedelta(hours=20)
    assert episode.end == NOW + timedelta(hours=22)
    assert episode.level == LEVEL_MEDIUM
    assert episode.data["mm_hour"] == 12.0
    assert SOURCE_FORECAST in episode.sources


def test_heavy_rain_by_the_day_and_its_level() -> None:
    drizzle = {"rain": 3.0, "probability": 80.0}
    day = {f"h{offset}": drizzle for offset in range(16, 24)}
    episodes = _detect(_hours(**day))
    assert _kinds(episodes) == [KIND_HEAVY_RAIN]
    assert episodes[0].data["mm_day"] == 24.0
    assert episodes[0].level == LEVEL_MEDIUM

    downpour = {"rain": 20.0, "probability": 95.0}
    assert _detect(_hours(h5=downpour))[0].level == LEVEL_HIGH


def test_rain_that_is_unlikely_is_only_a_low_episode() -> None:
    maybe = {"rain": 10.0, "probability": 20.0}
    episodes = _detect(_hours(h10=maybe))
    assert _kinds(episodes) == [KIND_HEAVY_RAIN]
    assert episodes[0].level == LEVEL_LOW


def test_heavy_rain_from_a_daily_forecast() -> None:
    daily = [
        Hour(at=NOW + timedelta(days=day), span=timedelta(days=1), rain=rain)
        for day, rain in enumerate((0.0, 35.0, 2.0))
    ]
    episodes = _detect(daily=daily)
    assert _kinds(episodes) == [KIND_HEAVY_RAIN]
    assert episodes[0].start == NOW + timedelta(days=1)


def test_thunderstorm_from_the_condition_of_the_forecast() -> None:
    episodes = _detect(_hours(h6={"condition": "lightning-rainy", "rain": 2.0}))
    assert _kinds(episodes) == [KIND_STORM]


def test_thunderstorm_from_an_official_warning() -> None:
    alert = Alert(
        ALERT_STORM,
        ALERT_ORANGE,
        NOW + timedelta(hours=3),
        NOW + timedelta(hours=9),
        "binary_sensor.meteoalarm",
    )
    episodes = _detect(_hours(), alerts=[alert])
    assert _kinds(episodes) == [KIND_STORM]
    assert episodes[0].level == LEVEL_HIGH  # yellow is medium; orange and red, high
    assert episodes[0].sources == (SOURCE_ALERT,)
    assert episodes[0].data["alert"] == 2


def test_a_red_rain_warning_is_a_high_heavy_rain() -> None:
    alert = Alert(ALERT_RAIN, ALERT_RED, NOW, NOW + timedelta(hours=6))
    episodes = _detect(alerts=[alert])
    assert _kinds(episodes) == [KIND_HEAVY_RAIN]
    assert episodes[0].level == LEVEL_HIGH


def test_mud_rain_is_dust_together_with_rain() -> None:
    wet = {"rain": 1.5, "probability": 70.0, "condition": "rainy"}
    dusty = {f"h{offset}": 180.0 for offset in range(24, 34)}
    episodes = _detect(_hours(h30=wet), dust=_dust(**dusty))
    assert _kinds(episodes) == [KIND_MUD_RAIN]
    episode = episodes[0]
    assert episode.level == LEVEL_LOW
    assert episode.data["dust"] == 180.0
    assert episode.sources == (SOURCE_DUST,)
    assert episode.start <= NOW + timedelta(hours=30) < episode.end


def test_mud_rain_within_a_few_hours_of_the_dust() -> None:
    wet = {"rain": 1.0, "probability": 70.0}
    dusty = {f"h{offset}": 250.0 for offset in range(20, 26)}
    # Rain four hours after the dust still brings it down...
    assert _kinds(_detect(_hours(h29=wet), dust=_dust(**dusty))) == [KIND_MUD_RAIN]
    # ... and rain a whole day later does not.
    assert _detect(_hours(h47=wet), dust=_dust(**dusty)) == []


def test_the_level_of_mud_rain_follows_the_dust() -> None:
    wet = {"rain": 2.0, "probability": 80.0}
    levels = []
    for dust in (150.0, 250.0, 400.0):
        dusty = {f"h{offset}": dust for offset in range(8, 14)}
        levels.append(_detect(_hours(h10=wet), dust=_dust(**dusty))[0].level)
    assert levels == [LEVEL_LOW, LEVEL_MEDIUM, LEVEL_HIGH]


def test_dust_without_rain_is_not_mud_rain() -> None:
    dusty = {f"h{offset}": 400.0 for offset in range(0, 48)}
    assert _detect(_hours(), dust=_dust(**dusty)) == []


def test_rain_without_dust_is_not_mud_rain() -> None:
    wet = {"rain": 2.0, "probability": 80.0}
    assert _detect(_hours(h10=wet), dust=_dust()) == []


def test_strong_wind_from_the_gusts() -> None:
    episodes = _detect(_hours(h12={"wind": 40.0, "gust": 75.0}))
    assert _kinds(episodes) == [KIND_WIND]
    assert episodes[0].data["gust"] == 75.0
    assert episodes[0].level == LEVEL_MEDIUM
    assert _detect(_hours(h12={"gust": 95.0}))[0].level == LEVEL_HIGH


def test_strong_wind_from_the_mean_wind_when_there_are_no_gusts() -> None:
    assert _kinds(_detect(_hours(h12={"wind": 45.0}))) == [KIND_WIND]
    assert _detect(_hours(h12={"wind": 30.0})) == []


def test_heat_and_high_uv() -> None:
    hot = {f"h{offset}": {"temperature": 37.0} for offset in range(5, 9)}
    episodes = _detect(_hours(**hot))
    assert _kinds(episodes) == [KIND_HEAT]
    assert episodes[0].data["temperature"] == 37.0
    assert _kinds(_detect(_hours(h5={"uv": 11.5}))) == [KIND_HEAT]
    assert _detect(_hours(h5={"temperature": 40.0}))[0].level == LEVEL_HIGH


def test_frost_from_the_forecast() -> None:
    cold = {f"h{offset}": {"temperature": 1.0} for offset in range(20, 24)}
    episodes = _detect(_hours(**cold))
    assert _kinds(episodes) == [KIND_FROST]
    assert episodes[0].data["temperature_min"] == 1.0
    assert _detect(_hours(h20={"temperature": -2.0}))[0].level == LEVEL_HIGH


def test_what_is_over_or_too_far_is_left_out() -> None:
    wet = {"rain": 15.0, "probability": 90.0}
    past = [Hour(at=NOW - timedelta(hours=3), **wet)]
    far = [Hour(at=NOW + timedelta(hours=100), **wet)]
    assert _detect(past) == []
    assert _detect(far) == []


def test_the_risk_is_the_worst_episode_close_by() -> None:
    soon = Episode(
        KIND_WIND, LEVEL_LOW, NOW + timedelta(hours=2), NOW + timedelta(hours=5)
    )
    later = Episode(
        KIND_HEAVY_RAIN,
        LEVEL_HIGH,
        NOW + timedelta(hours=40),
        NOW + timedelta(hours=44),
    )
    assert risk([], NOW, timedelta(hours=24)) == LEVEL_NONE
    assert risk([soon, later], NOW, timedelta(hours=24)) == LEVEL_LOW
    assert risk([soon, later], NOW, timedelta(hours=48)) == LEVEL_HIGH


def test_the_adjustments_follow_the_level() -> None:
    assert extra_hours(1.0, LEVEL_LOW) == 0.5
    assert extra_hours(1.0, LEVEL_MEDIUM) == 1.0
    assert extra_hours(1.0, LEVEL_HIGH) == 1.5
    assert extra_hours(0.0, LEVEL_HIGH) == 0.0
    assert (
        chlorine_share(LEVEL_LOW)
        < chlorine_share(LEVEL_MEDIUM)
        < chlorine_share(LEVEL_HIGH)
    )
    assert chlorine_share(LEVEL_HIGH, 2.0) == 1.0


def test_learning_changes_the_adjustment_after_several_episodes() -> None:
    learned = Learned()
    assert learned.factor(KIND_HEAVY_RAIN, LEVEL_MEDIUM) == 1.0
    # One episode alone changes nothing.
    learned.add(KIND_HEAVY_RAIN, LEVEL_MEDIUM, {"orp_drop": 80.0, "rain_mm": 30.0})
    assert learned.factor(KIND_HEAVY_RAIN, LEVEL_MEDIUM) == 1.0
    # Episodes that hit twice as hard as usual: twice the adjustment.
    learned.add(KIND_HEAVY_RAIN, LEVEL_MEDIUM, {"orp_drop": 80.0, "ph_change": 0.1})
    assert learned.factor(KIND_HEAVY_RAIN, LEVEL_MEDIUM) == 2.0
    assert extra_hours(1.0, LEVEL_MEDIUM, 2.0) == 2.0
    assert learned.mean(KIND_HEAVY_RAIN, LEVEL_MEDIUM)["orp_drop"] == 80.0
    # Other kinds and levels are not touched.
    assert learned.factor(KIND_HEAVY_RAIN, LEVEL_HIGH) == 1.0
    assert learned.factor(KIND_MUD_RAIN, LEVEL_MEDIUM) == 1.0

    mild = Learned()
    for _ in range(3):
        mild.add(KIND_WIND, LEVEL_MEDIUM, {"power_drop": 2.0})
    assert mild.factor(KIND_WIND, LEVEL_MEDIUM) == 0.5
    assert extra_hours(1.0, LEVEL_MEDIUM, 0.5) == 0.5

    restored = Learned()
    restored.load(learned.as_dict())
    assert restored.factor(KIND_HEAVY_RAIN, LEVEL_MEDIUM) == 2.0
    restored.reset()
    assert restored.summary() == {}


def test_an_episode_nobody_could_measure_teaches_nothing() -> None:
    learned = Learned()
    for _ in range(4):
        learned.add(KIND_STORM, LEVEL_MEDIUM, {"rain_mm": 12.0})
    assert learned.factor(KIND_STORM, LEVEL_MEDIUM) == 1.0


# --- official warnings -------------------------------------------------------
def test_a_meteoalarm_entity_gives_its_warning() -> None:
    attributes = {
        "awareness_type": "10; rain",
        "awareness_level": "3; orange; Severe",
        "onset": "2026-07-01T12:00:00+00:00",
        "expires": "2026-07-01T20:00:00+00:00",
        "headline": "Orange rain warning",
    }
    alerts = from_entity("on", attributes, "binary_sensor.meteoalarm", NOW)
    assert len(alerts) == 1
    alert = alerts[0]
    assert (alert.kind, alert.level) == (ALERT_RAIN, ALERT_ORANGE)
    assert alert.start == datetime(2026, 7, 1, 12, tzinfo=UTC)
    assert alert.end == datetime(2026, 7, 1, 20, tzinfo=UTC)
    assert from_entity("off", attributes, "binary_sensor.meteoalarm", NOW) == []


def test_an_entity_with_a_list_of_warnings() -> None:
    attributes = {
        "alerts": [
            {"event": "Thunderstorm warning", "severity": "Moderate"},
            {"event": "Wind warning", "level": "red", "end": "2026-07-02T00:00:00Z"},
            {"event": "Nothing to see"},
        ]
    }
    alerts = from_entity("2", attributes, "sensor.warnings", NOW)
    assert [(alert.kind, alert.level) for alert in alerts] == [
        (ALERT_STORM, ALERT_YELLOW),
        (ALERT_WIND, ALERT_RED),
    ]


CAP = b"""<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>example</identifier>
  <info>
    <language>es-ES</language>
    <event>Aviso de lluvias de nivel naranja</event>
    <severity>Severe</severity>
    <eventCode><valueName>AEMET-Meteoalerta fenomeno</valueName><value>PR;Lluvias</value></eventCode>
    <onset>2026-07-01T12:00:00+02:00</onset>
    <expires>2026-07-01T23:59:59+02:00</expires>
    <headline>Aviso de lluvias de nivel naranja</headline>
    <parameter><valueName>AEMET-Meteoalerta nivel</valueName><value>naranja</value></parameter>
    <area>
      <areaDesc>Example zone</areaDesc>
      <geocode><valueName>AEMET-Meteoalerta zona</valueName><value>722802</value></geocode>
    </area>
  </info>
  <info>
    <language>en-GB</language>
    <event>Orange rain warning</event>
    <eventCode><valueName>AEMET-Meteoalerta fenomeno</valueName><value>PR;Rain</value></eventCode>
    <onset>2026-07-01T12:00:00+02:00</onset>
    <expires>2026-07-01T23:59:59+02:00</expires>
    <parameter><valueName>AEMET-Meteoalerta nivel</valueName><value>naranja</value></parameter>
    <area>
      <geocode><valueName>AEMET-Meteoalerta zona</valueName><value>722802</value></geocode>
    </area>
  </info>
</alert>
"""


def test_a_cap_file_of_aemet_for_a_zone() -> None:
    alerts = from_cap(CAP, "722802")
    assert len(alerts) == 1  # the same warning in two languages is one
    assert (alerts[0].kind, alerts[0].level) == (ALERT_RAIN, ALERT_ORANGE)
    assert alerts[0].start == datetime(2026, 7, 1, 10, tzinfo=UTC)
    assert from_cap(CAP, "722801") == []
    assert len(from_cap(CAP, None)) == 1
    assert from_cap(b"not xml at all", "722802") == []


def test_the_archive_aemet_returns() -> None:
    green = CAP.replace(b"naranja", b"verde")
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        for name, content in (("a.xml", CAP), ("b.xml", green), ("c.xml", CAP)):
            info = tarfile.TarInfo(name)
            info.size = len(content)
            archive.addfile(info, io.BytesIO(content))
    alerts = from_cap_archive(data.getvalue(), "722802")
    assert len(alerts) == 1
    # A single CAP file, not an archive, is read too.
    assert len(from_cap_archive(CAP, "722802")) == 1
    assert from_cap_archive(b"", "722802") == []


def test_the_zone_of_a_warning_in_words() -> None:
    (alert,) = from_cap(CAP, "722802")
    assert alert.area == "Example zone"
    assert alert.as_dict()["area"] == "Example zone"


def test_when_a_key_expires_is_read_from_the_key_itself() -> None:
    import base64
    import json

    from custom_components.poolwise.model.warnings import jwt_expiry

    def part(data: object) -> str:
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")

    expires = datetime(2027, 3, 31, 12, tzinfo=UTC)
    token = ".".join(
        (part({"alg": "HS256"}), part({"exp": int(expires.timestamp())}), "signature")
    )
    assert jwt_expiry(token) == expires
    assert jwt_expiry(f"  {token}\n") == expires
    # Not a JWT, no date in it, or nonsense: nothing is known, nothing breaks.
    assert jwt_expiry("example-key") is None
    assert jwt_expiry(None) is None
    assert jwt_expiry("a.b.c") is None
    assert jwt_expiry(".".join((part({}), part({"sub": "x"}), "s"))) is None
    assert jwt_expiry(".".join((part({}), part(["exp"]), "s"))) is None
    assert jwt_expiry(".".join((part({}), part({"exp": "soon"}), "s"))) is None
