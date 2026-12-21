"""Maintenance calendar of the pool: what is coming and when.

Calibrations, the end of life of each probe, the next cleaning of the
filter, bottles and tablets that run out, the checks against a reference
already planned, the days a new probe is validated and the weather
episodes expected (heavy rain, a storm, mud rain, wind, heat, a frost). All of them are
worked out from what PoolWise knows now, so they move when it learns more.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
import math

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import (
    CONF_FILTER_HOURS,
    CONF_VALIDATION_DAYS,
    PROBE_SENSOR_KEYS,
    PROBES,
    PRODUCTS,
)
from .coordinator import PoolWiseConfigEntry, PoolWiseCoordinator
from .entity import PoolWiseEntity
from .messages import text

PARALLEL_UPDATES = 0
HORIZON_DAYS = 3 * 365


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolWiseConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the maintenance calendar."""
    async_add_entities([PoolWiseCalendar(entry.runtime_data)])


def _day(today: date, days: float | None) -> date | None:
    if days is None or math.isnan(days) or days > HORIZON_DAYS:
        return None
    return today + timedelta(days=max(math.ceil(days), 0))


def maintenance_events(coordinator: PoolWiseCoordinator) -> list[CalendarEvent]:
    """Every event of maintenance known now, in date order."""
    hass = coordinator.hass
    now = dt_util.utcnow()
    today = dt_util.now().date()
    events: list[tuple[date, str, str, str]] = []  # day, uid, summary, description
    probes = coordinator.probes
    for probe in PROBES:
        if not coordinator.options.get(PROBE_SENSOR_KEYS[probe]):
            continue
        name = text(hass, f"probe_{probe}")
        health = probes.health[probe]
        lifecycle = probes.lifecycle[probe]
        due = _day(today, health.calibration_due_days(today))
        if due is not None:
            events.append(
                (
                    due,
                    f"calibration_{probe}",
                    text(hass, "event_calibration", probe=name),
                    text(
                        hass,
                        "event_calibration_why",
                        reason=text(
                            hass,
                            f"interval_{probes.interval_reasons.get(probe, 'type')}",
                        ),
                    ),
                )
            )
        end = _day(today, health.life_days_left(today))
        if end is not None:
            events.append(
                (
                    end,
                    f"life_{probe}",
                    text(hass, "event_life_end", probe=name),
                    text(hass, "event_life_end_why", probe=name),
                )
            )
        planned = lifecycle.next_check(now)
        if planned is not None:
            events.append(
                (
                    max(dt_util.as_local(planned).date(), today),
                    f"check_{probe}",
                    text(hass, "event_check", probe=name),
                    text(hass, "event_check_why"),
                )
            )
        if lifecycle.validation is not None:
            since = datetime.fromisoformat(lifecycle.validation["since"])
            days = float(coordinator.options[CONF_VALIDATION_DAYS])
            first = dt_util.as_local(since).date()
            last = first + timedelta(days=max(math.ceil(days), 1))
            day = max(first, today)
            while day <= last:
                events.append(
                    (
                        day,
                        f"validation_{probe}_{day.isoformat()}",
                        text(hass, "event_validation", probe=name),
                        text(hass, "event_validation_why", probe=name),
                    )
                )
                day += timedelta(days=1)
    care = coordinator.care
    limit = float(coordinator.options[CONF_FILTER_HOURS])
    per_day = coordinator.target.guaranteed or coordinator.target.base
    if limit > 0 and per_day > 0:
        left = max(limit - care.filter_hours, 0.0)
        day = _day(today, left / per_day)
        if day is not None:
            events.append(
                (
                    day,
                    "filter",
                    text(hass, "event_filter"),
                    text(hass, "event_filter_why"),
                )
            )
    for product in PRODUCTS:
        if not coordinator.dosing.has_bottle(product):
            continue
        day = _day(today, coordinator.bottles[product].days_remaining(today))
        if day is not None:
            events.append(
                (
                    day,
                    f"bottle_{product}",
                    text(
                        hass, "event_bottle", product=text(hass, f"product_{product}")
                    ),
                    text(hass, "event_bottle_why"),
                )
            )
    day = _day(today, care.floater.days_left(now))
    if day is not None:
        events.append(
            (
                day,
                "tablets",
                text(hass, "event_tablets"),
                text(hass, "event_tablets_why"),
            )
        )
    events.extend(coordinator.episodes.calendar(now))
    events.sort(key=lambda event: (event[0], event[1]))
    return [
        CalendarEvent(
            start=day,
            end=day + timedelta(days=1),
            summary=summary,
            description=description,
            uid=f"{coordinator.config_entry.entry_id}_{uid}",
        )
        for day, uid, summary, description in events
    ]


class PoolWiseCalendar(PoolWiseEntity, CalendarEntity):
    """What the pool will need, day by day."""

    _platform = "calendar"

    def __init__(self, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        super().__init__(coordinator, "maintenance")

    @property
    def event(self) -> CalendarEvent | None:
        """The next event (or the one of today)."""
        today = dt_util.now().date()
        for event in maintenance_events(self.coordinator):
            if event.end > today:
                return event
        return None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """The events between two moments."""
        start = dt_util.as_local(start_date).date()
        end = dt_util.as_local(end_date).date()
        return [
            event
            for event in maintenance_events(self.coordinator)
            if event.end > start and event.start <= end
        ]
