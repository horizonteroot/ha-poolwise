"""Weather episodes that change what a pool needs, told from a forecast.

Pure Python. From the hours of a forecast, the official warnings and the dust
expected in the air, ``detect`` tells the episodes to come: heavy rain, a
thunderstorm, mud rain (rain that brings down the dust in the air), strong
wind, heat and a frost. Each one has a level, a start and an end, the sources
that tell of it and the figures behind it.

``Learned`` keeps what each episode that happened did to the water and gives,
from the mean by kind and level, how much larger or smaller the adjustments
of the next one should be.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, tzinfo
from typing import Any

KIND_HEAVY_RAIN = "heavy_rain"
KIND_STORM = "storm"
KIND_MUD_RAIN = "mud_rain"
KIND_WIND = "wind"
KIND_HEAT = "heat"
KIND_FROST = "frost"
KINDS = [
    KIND_HEAVY_RAIN,
    KIND_STORM,
    KIND_MUD_RAIN,
    KIND_WIND,
    KIND_HEAT,
    KIND_FROST,
]

LEVEL_NONE = "none"
LEVEL_LOW = "low"
LEVEL_MEDIUM = "medium"
LEVEL_HIGH = "high"
LEVELS = [LEVEL_NONE, LEVEL_LOW, LEVEL_MEDIUM, LEVEL_HIGH]

# Official warnings, as every source is normalised.
ALERT_RAIN = "rain"
ALERT_STORM = "storm"
ALERT_WIND = "wind"
ALERT_HEAT = "heat"
ALERT_COLD = "cold"
ALERT_COASTAL = "coastal"
ALERT_DUST = "dust"
ALERT_OTHER = "other"
ALERT_KINDS = [
    ALERT_RAIN,
    ALERT_STORM,
    ALERT_WIND,
    ALERT_HEAT,
    ALERT_COLD,
    ALERT_COASTAL,
    ALERT_DUST,
    ALERT_OTHER,
]
ALERT_YELLOW = "yellow"
ALERT_ORANGE = "orange"
ALERT_RED = "red"
ALERT_LEVELS = [ALERT_YELLOW, ALERT_ORANGE, ALERT_RED]

ALERT_EPISODE = {
    ALERT_RAIN: KIND_HEAVY_RAIN,
    ALERT_STORM: KIND_STORM,
    ALERT_WIND: KIND_WIND,
    ALERT_HEAT: KIND_HEAT,
    ALERT_COLD: KIND_FROST,
}
ALERT_LEVEL = {
    ALERT_YELLOW: LEVEL_MEDIUM,
    ALERT_ORANGE: LEVEL_HIGH,
    ALERT_RED: LEVEL_HIGH,
}

SOURCE_FORECAST = "forecast"
SOURCE_ALERT = "alert"
SOURCE_DUST = "dust"
SOURCE_STATION = "station"
SOURCE_USER = "user"

STORM_CONDITIONS = {"lightning", "lightning-rainy"}
RAINY_CONDITIONS = {"rainy", "pouring", "lightning-rainy", "snowy-rainy", "hail"}

MERGE_GAP = timedelta(hours=3)  # pieces of a kind this close are one episode
WET_MM = 0.1  # an hour with this much rain is a wet one
WET_LIKELY = 30.0  # % from which a wet hour counts for mud rain
GUST_FACTOR = 1.6  # gusts over the mean wind, when the forecast gives no gusts
HIGH_RATIO = 2.0  # times its threshold from which rain is of a high level
HIGH_GUST = 1.4
HIGH_HEAT = 4.0  # °C over the threshold
HIGH_FROST = 3.0  # °C under the threshold
MUD_MEDIUM = 2.0  # times the dust threshold
MUD_HIGH = 3.5
MUD_AOD = 0.5  # optical depth that makes a low mud rain a medium one

LEVEL_FACTOR = {LEVEL_LOW: 0.5, LEVEL_MEDIUM: 1.0, LEVEL_HIGH: 1.5}
HOURS_STEP = 0.5

# What an episode of the usual size does to the water: the effects measured
# are told against these.
REFERENCE_ORP_DROP = 40.0  # mV
REFERENCE_PH_CHANGE = 0.2
REFERENCE_POWER_DROP = 8.0  # %
FACTOR_MIN = 0.5
FACTOR_MAX = 2.0
MIN_SAMPLES = 2
SAMPLES_KEPT = 10


def level_index(level: str) -> int:
    """Place of a level among the levels (the higher, the worse)."""
    return LEVELS.index(level) if level in LEVELS else 0


def highest(levels: list[str]) -> str:
    """The worst of some levels."""
    return max(levels, key=level_index, default=LEVEL_NONE)


@dataclass(frozen=True)
class Hour:
    """One item of a forecast: an hour, or a whole day."""

    at: datetime
    span: timedelta = timedelta(hours=1)
    rain: float | None = None  # mm in the span
    probability: float | None = None  # % of rain
    wind: float | None = None  # km/h
    gust: float | None = None  # km/h
    temperature: float | None = None  # °C (the highest of a day)
    low: float | None = None  # °C, the lowest of a day
    uv: float | None = None
    condition: str | None = None

    @property
    def end(self) -> datetime:
        """When the item ends."""
        return self.at + self.span


@dataclass(frozen=True)
class Dust:
    """Dust expected in the air at an hour."""

    at: datetime
    dust: float | None = None  # µg/m³
    aod: float | None = None  # aerosol optical depth


@dataclass(frozen=True)
class Alert:
    """An official warning, whatever its source."""

    kind: str
    level: str
    start: datetime
    end: datetime
    source: str = ""
    headline: str = ""
    area: str = ""  # the zone in words, when the source gives it

    def as_dict(self) -> dict[str, Any]:
        """For the entities."""
        return {
            "kind": self.kind,
            "level": self.level,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "source": self.source,
            "headline": self.headline,
            "area": self.area,
        }


@dataclass(frozen=True)
class Settings:
    """Thresholds from which the weather is an episode."""

    rain_hour: float = 8.0  # mm/h
    rain_day: float = 20.0  # mm in a day
    dust: float = 100.0  # µg/m³
    mud_hours: float = 6.0  # h between the dust and the rain
    gust: float = 60.0  # km/h
    heat: float = 35.0  # °C of air
    uv: float = 11.0
    frost: float = 3.0  # °C of air
    likely: float = 40.0  # % of rain under which an episode is only "low"
    horizon_hours: float = 72.0


@dataclass
class Episode:
    """Something the weather is expected to do to the pool."""

    kind: str
    level: str
    start: datetime
    end: datetime
    sources: tuple[str, ...] = ()
    data: dict[str, float] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        """For the entities and the store."""
        return {
            "kind": self.kind,
            "level": self.level,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "sources": list(self.sources),
            "data": {key: round(value, 2) for key, value in self.data.items()},
        }

    def overlaps(self, start: datetime, end: datetime) -> bool:
        """Whether the episode shares time with a window."""
        return self.start < end and start < self.end


@dataclass
class _Piece:
    start: datetime
    end: datetime
    level: str
    source: str
    data: dict[str, float]


def _largest(into: dict[str, float], data: dict[str, float]) -> None:
    for key, value in data.items():
        if key.endswith("_min"):
            into[key] = min(into.get(key, value), value)
        else:
            into[key] = max(into.get(key, value), value)


def _merge(kind: str, pieces: list[_Piece]) -> list[Episode]:
    """Pieces of one kind that touch or nearly touch are one episode."""
    episodes: list[Episode] = []
    for piece in sorted(pieces, key=lambda p: p.start):
        last = episodes[-1] if episodes else None
        if last is not None and piece.start <= last.end + MERGE_GAP:
            last.end = max(last.end, piece.end)
            last.level = highest([last.level, piece.level])
            if piece.source not in last.sources:
                last.sources = (*last.sources, piece.source)
            _largest(last.data, piece.data)
            continue
        episodes.append(
            Episode(
                kind,
                piece.level,
                piece.start,
                piece.end,
                (piece.source,),
                {**piece.data},
            )
        )
    return episodes


def _unlikely(probabilities: list[float | None], settings: Settings) -> bool:
    known = [p for p in probabilities if p is not None]
    return bool(known) and max(known) < settings.likely


def _wet(item: Hour) -> bool:
    """Whether a forecast expects rain in an item, heavy or not."""
    if item.probability is not None and item.probability < WET_LIKELY:
        return False
    if item.rain is not None:
        return item.rain >= WET_MM
    return item.condition in RAINY_CONDITIONS


def _gust(item: Hour) -> float | None:
    if item.gust is not None:
        return item.gust
    return None if item.wind is None else item.wind * GUST_FACTOR


def _rain_pieces(items: list[Hour], settings: Settings, zone: tzinfo) -> list[_Piece]:
    pieces: list[_Piece] = []
    days: dict[Any, list[Hour]] = {}
    for item in items:
        if item.rain is None or item.rain <= 0:
            continue
        hours = item.span.total_seconds() / 3600.0
        rate = item.rain / hours if hours <= 1.0 else 0.0
        days.setdefault(item.at.astimezone(zone).date(), []).append(item)
        if settings.rain_hour > 0 and rate >= settings.rain_hour:
            ratio = rate / settings.rain_hour
            level = LEVEL_HIGH if ratio >= HIGH_RATIO else LEVEL_MEDIUM
            if _unlikely([item.probability], settings):
                level = LEVEL_LOW
            data = {"mm_hour": rate}
            if item.probability is not None:
                data["probability"] = item.probability
            pieces.append(_Piece(item.at, item.end, level, SOURCE_FORECAST, data))
    for wet in days.values():
        total = sum(item.rain or 0.0 for item in wet)
        if settings.rain_day <= 0 or total < settings.rain_day:
            continue
        ratio = total / settings.rain_day
        level = LEVEL_HIGH if ratio >= HIGH_RATIO else LEVEL_MEDIUM
        if _unlikely([item.probability for item in wet], settings):
            level = LEVEL_LOW
        data = {"mm_day": total}
        known = [item.probability for item in wet if item.probability is not None]
        if known:
            data["probability"] = max(known)
        pieces.append(
            _Piece(
                min(item.at for item in wet),
                max(item.end for item in wet),
                level,
                SOURCE_FORECAST,
                data,
            )
        )
    return pieces


def _storm_pieces(items: list[Hour], settings: Settings) -> list[_Piece]:
    pieces = []
    for item in items:
        if item.condition not in STORM_CONDITIONS:
            continue
        level = LEVEL_LOW if _unlikely([item.probability], settings) else LEVEL_MEDIUM
        pieces.append(_Piece(item.at, item.end, level, SOURCE_FORECAST, {}))
    return pieces


def _wind_pieces(items: list[Hour], settings: Settings) -> list[_Piece]:
    pieces = []
    for item in items:
        gust = _gust(item)
        if settings.gust <= 0 or gust is None or gust < settings.gust:
            continue
        level = LEVEL_HIGH if gust >= settings.gust * HIGH_GUST else LEVEL_MEDIUM
        pieces.append(_Piece(item.at, item.end, level, SOURCE_FORECAST, {"gust": gust}))
    return pieces


def _heat_pieces(items: list[Hour], settings: Settings) -> list[_Piece]:
    pieces = []
    for item in items:
        hot = (
            settings.heat > 0
            and item.temperature is not None
            and item.temperature >= settings.heat
        )
        sunny = settings.uv > 0 and item.uv is not None and item.uv >= settings.uv
        if not hot and not sunny:
            continue
        data: dict[str, float] = {}
        if item.temperature is not None:
            data["temperature"] = item.temperature
        if item.uv is not None:
            data["uv"] = item.uv
        very = hot and (item.temperature or 0.0) >= settings.heat + HIGH_HEAT
        level = LEVEL_HIGH if (hot and sunny) or very else LEVEL_MEDIUM
        pieces.append(_Piece(item.at, item.end, level, SOURCE_FORECAST, data))
    return pieces


def _frost_pieces(items: list[Hour], settings: Settings) -> list[_Piece]:
    pieces = []
    for item in items:
        coldest = item.low if item.low is not None else item.temperature
        if item.span > timedelta(hours=1) and item.low is None:
            continue  # the highest of a whole day says nothing about a frost
        if coldest is None or coldest > settings.frost:
            continue
        level = LEVEL_HIGH if coldest <= settings.frost - HIGH_FROST else LEVEL_MEDIUM
        pieces.append(
            _Piece(
                item.at, item.end, level, SOURCE_FORECAST, {"temperature_min": coldest}
            )
        )
    return pieces


def _mud_level(dust: float | None, aod: float | None, settings: Settings) -> str:
    ratio = (dust or 0.0) / settings.dust if settings.dust > 0 else 0.0
    if ratio >= MUD_HIGH:
        return LEVEL_HIGH
    if ratio >= MUD_MEDIUM:
        return LEVEL_MEDIUM
    if aod is not None and aod >= MUD_AOD:
        return LEVEL_MEDIUM
    return LEVEL_LOW


def _mud_pieces(
    items: list[Hour], dust: list[Dust], alerts: list[Alert], settings: Settings
) -> list[_Piece]:
    """Rain within a few hours of dust in the air: it comes down as mud."""
    window = timedelta(hours=settings.mud_hours)
    dusty = [
        entry
        for entry in dust
        if settings.dust > 0 and entry.dust is not None and entry.dust >= settings.dust
    ]
    warned = [alert for alert in alerts if alert.kind == ALERT_DUST]
    pieces: list[_Piece] = []
    for item in items:
        if not _wet(item):
            continue
        near = [
            entry for entry in dusty if item.at - window <= entry.at < item.end + window
        ]
        official = [
            alert
            for alert in warned
            if alert.start < item.end + window and item.at - window < alert.end
        ]
        if not near and not official:
            continue
        data: dict[str, float] = {}
        level, source = LEVEL_LOW, SOURCE_DUST
        if near:
            data["dust"] = max(entry.dust or 0.0 for entry in near)
            depths = [entry.aod for entry in near if entry.aod is not None]
            if depths:
                data["aod"] = max(depths)
            level = _mud_level(data["dust"], data.get("aod"), settings)
        if official:
            level = highest(
                [level, *(ALERT_LEVEL.get(a.level, LEVEL_MEDIUM) for a in official)]
            )
            source = SOURCE_ALERT if not near else SOURCE_DUST
        if item.rain is not None:
            data["mm"] = item.rain
        if item.probability is not None:
            data["probability"] = item.probability
            if item.probability < settings.likely:
                level = LEVEL_LOW
        pieces.append(_Piece(item.at, item.end, level, source, data))
    return pieces


def _alert_pieces(alerts: list[Alert]) -> dict[str, list[_Piece]]:
    pieces: dict[str, list[_Piece]] = {}
    for alert in alerts:
        kind = ALERT_EPISODE.get(alert.kind)
        if kind is None or alert.end <= alert.start:
            continue
        level = ALERT_LEVEL.get(alert.level, LEVEL_MEDIUM)
        pieces.setdefault(kind, []).append(
            _Piece(
                alert.start,
                alert.end,
                level,
                SOURCE_ALERT,
                {"alert": float(ALERT_LEVELS.index(alert.level) + 1)}
                if alert.level in ALERT_LEVELS
                else {},
            )
        )
    return pieces


def detect(
    now: datetime,
    hourly: list[Hour],
    daily: list[Hour],
    dust: list[Dust],
    alerts: list[Alert],
    settings: Settings,
    zone: tzinfo,
) -> list[Episode]:
    """The episodes to come, the soonest first.

    The hours of the hourly forecast are used as far as they go and the
    days of the daily one after them. What is already over, or further than
    the horizon, is left out.
    """
    limit = now + timedelta(hours=settings.horizon_hours)
    covered = max((item.end for item in hourly), default=now)
    items = [item for item in hourly if item.end > now and item.at < limit]
    items += [
        item
        for item in daily
        if item.at >= covered and item.end > now and item.at < limit
    ]
    current = [alert for alert in alerts if alert.end > now and alert.start < limit]
    recent = [entry for entry in dust if entry.at < limit]
    found: dict[str, list[_Piece]] = {
        KIND_HEAVY_RAIN: _rain_pieces(items, settings, zone),
        KIND_STORM: _storm_pieces(items, settings),
        KIND_MUD_RAIN: _mud_pieces(items, recent, current, settings),
        KIND_WIND: _wind_pieces(items, settings),
        KIND_HEAT: _heat_pieces(items, settings),
        KIND_FROST: _frost_pieces(items, settings),
    }
    for kind, pieces in _alert_pieces(current).items():
        found[kind].extend(pieces)
    episodes = [episode for kind in KINDS for episode in _merge(kind, found[kind])]
    return sorted(
        episodes, key=lambda episode: (episode.start, KINDS.index(episode.kind))
    )


def risk(episodes: list[Episode], now: datetime, within: timedelta) -> str:
    """The worst level among the episodes under way or about to start."""
    return highest(
        [
            episode.level
            for episode in episodes
            if episode.end > now and episode.start <= now + within
        ]
    )


def round_hours(hours: float) -> float:
    """Hours rounded to what a plan is made of."""
    return round(hours / HOURS_STEP) * HOURS_STEP


def extra_hours(base: float, level: str, factor: float = 1.0) -> float:
    """Hours of filtration an episode adds, from the hours of a usual one."""
    if base <= 0 or level not in LEVEL_FACTOR:
        return 0.0
    return max(round_hours(base * LEVEL_FACTOR[level] * factor), HOURS_STEP)


def chlorine_share(level: str, factor: float = 1.0) -> float:
    """How far up its range the chlorine goes before an episode (0 to 1)."""
    if level not in LEVEL_FACTOR:
        return 0.0
    return min(max(0.5 * LEVEL_FACTOR[level] * factor, 0.0), 1.0)


def severity(effect: dict[str, Any]) -> float | None:
    """How hard an episode hit the water, against one of the usual size.

    1 is the usual; None when nothing of what it did could be measured.
    """
    parts: list[float] = []
    drop = effect.get("orp_drop")
    if drop is not None:
        parts.append(max(float(drop), 0.0) / REFERENCE_ORP_DROP)
    change = effect.get("ph_change")
    if change is not None:
        parts.append(abs(float(change)) / REFERENCE_PH_CHANGE)
    power = effect.get("power_drop")
    if power is not None:
        parts.append(max(float(power), 0.0) / REFERENCE_POWER_DROP)
    return max(parts) if parts else None


class Learned:
    """What the episodes that happened did, by kind and level."""

    def __init__(self) -> None:
        """Initialise."""
        self.samples: dict[str, list[dict[str, Any]]] = {}

    @staticmethod
    def _key(kind: str, level: str) -> str:
        return f"{kind}_{level}"

    def add(self, kind: str, level: str, effect: dict[str, Any]) -> None:
        """Keep the effect of one episode."""
        samples = self.samples.setdefault(self._key(kind, level), [])
        samples.append(dict(effect))
        del samples[:-SAMPLES_KEPT]

    def mean(self, kind: str, level: str) -> dict[str, float]:
        """Mean of each effect measured in the episodes of a kind and level."""
        samples = self.samples.get(self._key(kind, level), [])
        means: dict[str, float] = {}
        for name in ("orp_drop", "ph_change", "rain_mm", "power_drop", "extra_hours"):
            values = [float(s[name]) for s in samples if s.get(name) is not None]
            if values:
                means[name] = round(sum(values) / len(values), 3)
        return means

    def factor(self, kind: str, level: str) -> float:
        """How much larger (or smaller) than usual the adjustments should be.

        1 until enough episodes of that kind and level have been measured.
        """
        samples = self.samples.get(self._key(kind, level), [])
        known = [s for s in (severity(sample) for sample in samples) if s is not None]
        if len(known) < MIN_SAMPLES:
            return 1.0
        return round(min(max(sum(known) / len(known), FACTOR_MIN), FACTOR_MAX), 2)

    def summary(self) -> dict[str, Any]:
        """Everything learned, for the diagnostics."""
        result: dict[str, Any] = {}
        for key, samples in self.samples.items():
            kind, _, level = key.rpartition("_")
            result[key] = {
                "episodes": len(samples),
                "mean": self.mean(kind, level),
                "factor": self.factor(kind, level),
            }
        return result

    def reset(self) -> None:
        """Forget everything."""
        self.samples = {}

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            key: [dict(s) for s in samples] for key, samples in self.samples.items()
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        self.samples = {
            key: [dict(s) for s in samples] for key, samples in (data or {}).items()
        }
