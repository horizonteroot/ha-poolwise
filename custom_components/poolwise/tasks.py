"""Tasks for the user: everything PoolWise needs a person to do, in one list.

PoolWise looks after the pool by itself as far as it can. What it cannot do
(add a product by hand, measure with the kit, check or calibrate a probe,
clean the filter, change a bottle...) becomes a task with a short title and
a description that says what to do, how much, why and how.

The tasks are worked out again at every evaluation from what the pool needs
now, so there is one source and no duplicates: a task whose amount changes is
updated, and one that is no longer needed is completed on its own (the dose
was logged, the probe calibrated, the filter cleaned...). A task marked as
done by the user logs what it can (the suggested amount of a product, a
clean filter); a check marked as done without a reading comes back later,
and says so.

Each new task is notified once, unless the matter already has a notice of
its own, and is reminded while it stays open.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .care import (
    ADVICE_ALKALINITY_UP,
    FILTER_ANSWER_NO,
    FILTER_ANSWER_WASHED,
    GATE_NO_TEST,
    MANUAL_ALKALINITY_INCREASER,
    MANUAL_PH_INCREASER,
    REASON_ALKALINITY_LOW,
    increaser_text,
)
from .const import (
    CONF_CHLORINE_TEST_DAYS,
    CONF_TASK_REMINDER_HOURS,
    DOMAIN,
    PROBE_ORP,
    PROBE_PH,
    PROBE_SENSOR_KEYS,
    PROBES,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCTS,
)
from .episodes import (
    TASK_CONFIRM_MUD,
    TASK_COVER_POOL,
    TASK_EMPTY_BASKETS,
    TASK_EPISODE_CHECK,
    TASK_PREPARE_FILTER,
    TASK_RENEW_AEMET_KEY,
)
from .messages import number, text
from .model.chemistry import MODE_AUTO
from .model.manual_products import (
    ADVICE_ACID,
    ADVICE_ACID_THEN_CHLORINE,
    ADVICE_GRANULAR,
    ADVICE_LIQUID,
    ADVICE_TABLETS,
    MANUAL_GRANULAR,
    MANUAL_TABLETS,
)
from .model.probes import CALIBRATION_CLEAR
from .model.water_balance import ALKALINITY_MEASURE
from .suction import TASK_CHECK_CLEANER, TASK_CLEANER_AIR, TASK_LEAF_WIND

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

STATUS_OPEN = "needs_action"
STATUS_DONE = "completed"

BY_POOLWISE = "poolwise"  # no longer needed: PoolWise saw it done
BY_USER = "user"
BY_DISMISS = "dismissed"

KIND_ADD_ACID = "add_acid"
KIND_ADD_CHLORINE = "add_chlorine"
KIND_ADD_TABLETS = "add_tablets"
KIND_ADD_GRANULAR = "add_granular"
KIND_RAISE_PH = "raise_ph"
KIND_REMOVE_TABLET = "remove_tablet"
KIND_RAISE_ALKALINITY = "raise_alkalinity"
KIND_MEASURE_ALKALINITY = "measure_alkalinity"  # no test to work from
KIND_CHECK_STANDARD = "check_standard"  # the pH probe in a pH 7 solution
KIND_MEASURE_KIT = "measure_kit"
KIND_CALIBRATE = "calibrate"
KIND_CALIBRATE_NEW = "calibrate_new"
KIND_REPLACE_PROBE = "replace_probe"
KIND_CLEAN_FILTER = "clean_filter"
KIND_NEW_BOTTLE = "new_bottle"
KIND_CHECK_PUMP = "check_pump"
KIND_PREPARE_FILTER = "prepare_filter"  # before rain or mud
KIND_COVER_POOL = "cover_pool"
KIND_EMPTY_BASKETS = "empty_baskets"  # after rain, mud or wind
KIND_CONFIRM_MUD = "confirm_mud"  # did it rain mud?
KIND_VACUUM = "vacuum"
KIND_BACKWASH = "backwash"
KIND_RENEW_AEMET_KEY = "renew_aemet_key"  # the key of the warnings expires
KIND_CHECK_CLEANER = "check_cleaner"  # stuck, or its mouth blocked
KIND_CLEANER_AIR = "cleaner_air"  # the hose is taking air
KIND_LEAF_WIND = "leaf_wind"  # baskets and cleaner after wind with leaves
KIND_FILTER_QUESTION = "filter_question"  # the power came back up: cleaned?
KINDS = [
    KIND_ADD_ACID,
    KIND_ADD_CHLORINE,
    KIND_ADD_TABLETS,
    KIND_ADD_GRANULAR,
    KIND_RAISE_PH,
    KIND_REMOVE_TABLET,
    KIND_RAISE_ALKALINITY,
    KIND_MEASURE_ALKALINITY,
    KIND_CHECK_STANDARD,
    KIND_MEASURE_KIT,
    KIND_CALIBRATE,
    KIND_CALIBRATE_NEW,
    KIND_REPLACE_PROBE,
    KIND_CLEAN_FILTER,
    KIND_NEW_BOTTLE,
    KIND_CHECK_PUMP,
    KIND_PREPARE_FILTER,
    KIND_COVER_POOL,
    KIND_EMPTY_BASKETS,
    KIND_CONFIRM_MUD,
    KIND_VACUUM,
    KIND_BACKWASH,
    KIND_RENEW_AEMET_KEY,
    KIND_CHECK_CLEANER,
    KIND_CLEANER_AIR,
    KIND_LEAF_WIND,
    KIND_FILTER_QUESTION,
]
# Matters that already have a notice of their own: their task is not
# notified again (one notice per matter).
OWN_NOTICE = {
    KIND_ADD_ACID,
    KIND_ADD_CHLORINE,
    KIND_ADD_TABLETS,
    KIND_ADD_GRANULAR,
    KIND_RAISE_PH,
    KIND_REMOVE_TABLET,
    KIND_RAISE_ALKALINITY,
    # Never notified as a task: whoever has logged an alkalinity before is
    # told once by the suggestion, and nobody else is told at all.
    KIND_MEASURE_ALKALINITY,
    KIND_CALIBRATE,
    KIND_CLEAN_FILTER,
    KIND_NEW_BOTTLE,
    KIND_CHECK_PUMP,
    # Told with the notice of the episode, or by the cleaning under way.
    KIND_PREPARE_FILTER,
    KIND_COVER_POOL,
    KIND_BACKWASH,
    # Told when the power or the camera saw it, and not again while open.
    KIND_CHECK_CLEANER,
    KIND_CLEANER_AIR,
    # Asked with a notice of its own when the power came back up.
    KIND_FILTER_QUESTION,
}
# Told once and never reminded: the task and its repair stay in sight.
TOLD_ONCE = {KIND_RENEW_AEMET_KEY}
# The tasks of a weather episode, by the name the episodes give them.
EPISODE_KINDS = {
    TASK_PREPARE_FILTER: KIND_PREPARE_FILTER,
    TASK_COVER_POOL: KIND_COVER_POOL,
    TASK_EMPTY_BASKETS: KIND_EMPTY_BASKETS,
    TASK_CONFIRM_MUD: KIND_CONFIRM_MUD,
    TASK_EPISODE_CHECK: KIND_MEASURE_KIT,
    TASK_RENEW_AEMET_KEY: KIND_RENEW_AEMET_KEY,
}
# The tasks of the suction: the pool cleaner and the wind with leaves.
SUCTION_KINDS = {
    TASK_CHECK_CLEANER: KIND_CHECK_CLEANER,
    TASK_CLEANER_AIR: KIND_CLEANER_AIR,
    TASK_LEAF_WIND: KIND_LEAF_WIND,
}
# Checks whose cause is already told by a notice of the probe or the dose.
QUIET_CHECK_REASONS = {"anomaly", "unreliable"}
DONE_KEPT = timedelta(days=2)  # a completed task stays visible this long
# No test of the free chlorine for too long: the chlorine is not dosed.
TASK_CHLORINE_TEST = "chlorine_test"
DISMISSED = timedelta(hours=12)  # a dismissed task comes back after this

DOSE_KINDS = (
    KIND_ADD_ACID,
    KIND_ADD_CHLORINE,
    KIND_ADD_GRANULAR,
    KIND_ADD_TABLETS,
    KIND_RAISE_PH,
    KIND_RAISE_ALKALINITY,
)
CHECK_KIND = {PROBE_PH: KIND_CHECK_STANDARD, PROBE_ORP: KIND_MEASURE_KIT}


@dataclass
class Wanted:
    """A task as the pool asks for it now."""

    key: str
    kind: str
    title: str
    description: str
    product: str | None = None  # what a "done" logs
    amount: float | None = None
    unit: str | None = None
    probe: str | None = None
    reason: str | None = None


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _when(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


class TaskManager:
    """The list of tasks for the user."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.items: dict[str, dict[str, Any]] = {}  # key -> task
        self.dismissed: dict[str, str] = {}  # key -> until

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "items": {key: dict(item) for key, item in self.items.items()},
            "dismissed": dict(self.dismissed),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        data = data or {}
        self.items = {k: dict(v) for k, v in (data.get("items") or {}).items()}
        self.dismissed = dict(data.get("dismissed") or {})

    # --- list --------------------------------------------------------------
    def open_items(self) -> list[dict[str, Any]]:
        """Tasks still to do, the oldest first."""
        return sorted(
            (item for item in self.items.values() if item["status"] == STATUS_OPEN),
            key=lambda item: item["created"],
        )

    def ordered(self) -> list[dict[str, Any]]:
        """Every task: the open ones first, then the completed ones."""
        done = sorted(
            (item for item in self.items.values() if item["status"] == STATUS_DONE),
            key=lambda item: item.get("completed_at") or "",
            reverse=True,
        )
        return [*self.open_items(), *done]

    def by_uid(self, uid: str) -> dict[str, Any] | None:
        """A task by its unique id."""
        return next((i for i in self.items.values() if i["uid"] == uid), None)

    def attributes(self) -> dict[str, Any]:
        """The open tasks, for the attributes of the count sensor and the card."""
        return {
            "tasks": [
                {
                    "uid": item["uid"],
                    "kind": item["kind"],
                    "title": item["title"],
                    "description": item["description"],
                    "amount": item.get("amount"),
                    "unit": item.get("unit"),
                    "probe": item.get("probe"),
                    "reason": item.get("reason"),
                    "since": item["created"],
                }
                for item in self.open_items()
            ]
        }

    # --- evaluation --------------------------------------------------------
    def evaluate(self, now: datetime, today: date) -> None:
        """Bring the list in line with what the pool needs now."""
        wanted = {w.key: w for w in self._wanted(now, today)}
        for key, until in list(self.dismissed.items()):
            if key not in wanted or now >= datetime.fromisoformat(until):
                self.dismissed.pop(key)
        for key, item in list(self.items.items()):
            if item["status"] == STATUS_DONE:
                done = _when(item.get("completed_at"))
                if done is None or now - done > DONE_KEPT:
                    self.items.pop(key)
                continue
            if key not in wanted:
                self._complete(item, now, BY_POOLWISE)
        for key, want in wanted.items():
            if key in self.dismissed:
                continue
            item = self.items.get(key)
            if item is None or item["status"] == STATUS_DONE:
                item = self.items[key] = {
                    "uid": uuid4().hex,
                    "key": key,
                    "created": now.isoformat(),
                    "status": STATUS_OPEN,
                    "notified_at": None,
                }
                self._fill(item, want, now)
                self._notify(item, now, first=True)
                continue
            if self._fill(item, want, now):
                item["updated"] = now.isoformat()
            self._remind(item, now)

    def _fill(self, item: dict[str, Any], want: Wanted, now: datetime) -> bool:
        """Copy what is wanted into a task; True when something changed."""
        values = {
            "kind": want.kind,
            "title": want.title,
            "description": want.description,
            "product": want.product,
            "amount": want.amount,
            "unit": want.unit,
            "probe": want.probe,
            "reason": want.reason,
        }
        changed = any(item.get(k) != v for k, v in values.items())
        item.update(values)
        item.setdefault("updated", now.isoformat())
        return changed

    def _complete(self, item: dict[str, Any], now: datetime, by: str) -> None:
        item["status"] = STATUS_DONE
        item["completed_at"] = now.isoformat()
        item["completed_by"] = by

    @staticmethod
    def _quiet(item: dict[str, Any]) -> bool:
        """Whether the matter of a task is already told by another notice."""
        if item["kind"] in OWN_NOTICE:
            return True
        return (
            item["kind"] in CHECK_KIND.values()
            and item.get("reason") in QUIET_CHECK_REASONS
        )

    def notice_stands(self, key: str) -> bool | None:
        """Whether the notice of a task is still true; None: not one of them.

        Asked before a notice that waited is sent: the task may have been
        closed by then.
        """
        if not key.startswith("task_") or key.startswith("task_unlogged_"):
            return None
        item = self.items.get(key[len("task_") :])
        return item is not None and item["status"] == STATUS_OPEN

    def _notify(self, item: dict[str, Any], now: datetime, first: bool) -> None:
        if self._quiet(item):
            return
        hass = self._hass
        title = text(hass, "task_title" if first else "task_reminder_title")
        item["notified_at"] = now.isoformat()
        hass.async_create_task(
            self._coordinator.notifier.async_send(
                f"task_{item['key']}",
                title,
                f"{item['title']}\n{item['description']}",
            )
        )

    def _remind(self, item: dict[str, Any], now: datetime) -> None:
        if item["kind"] in TOLD_ONCE:
            return
        hours = float(self._options[CONF_TASK_REMINDER_HOURS])
        if hours <= 0 or self._quiet(item):
            return
        last = _when(item.get("notified_at")) or _when(item["created"])
        if last is not None and now - last >= timedelta(hours=hours):
            self._notify(item, now, first=False)

    # --- what the pool needs -----------------------------------------------
    def _wanted(self, now: datetime, today: date) -> list[Wanted]:
        found: list[Wanted] = []
        found.extend(self._from_suggestions())
        found.extend(self._from_alkalinity(now))
        found.extend(self._from_probes(now, today))
        found.extend(self._from_chlorine_gate(found))
        found.extend(self._from_equipment(today))
        found.extend(self._from_episodes(now))
        found.extend(self._from_cleaning(now))
        found.extend(self._from_suction(now))
        return found

    def _from_chlorine_gate(self, found: list[Wanted]) -> list[Wanted]:
        """A test of the free chlorine, when the chlorine is not dosed by
        itself for want of one.

        Only with the chlorine in automatic (the shadow shows the status
        and asks for nothing), and never a second task to measure with the
        kit when one is already open for something else.
        """
        dosing = self._coordinator.dosing
        gate = dosing.chlorine_gate
        if (
            gate is None
            or gate["reason"] != GATE_NO_TEST
            or not dosing.master
            or dosing.mode(PRODUCT_CHLORINE) != MODE_AUTO
            or not dosing.configured(PRODUCT_CHLORINE)
            or any(item.kind == KIND_MEASURE_KIT for item in found)
        ):
            return []
        hass = self._hass
        days = number(
            hass, float(self._coordinator.options[CONF_CHLORINE_TEST_DAYS]), 0
        )
        return [
            Wanted(
                key=TASK_CHLORINE_TEST,
                kind=KIND_MEASURE_KIT,
                title=text(hass, f"task_{KIND_MEASURE_KIT}"),
                description="\n".join(
                    (
                        text(hass, "check_why_chlorine_test", days=days),
                        text(
                            hass,
                            f"task_{KIND_MEASURE_KIT}_how",
                            probe=text(hass, f"probe_{PROBE_ORP}"),
                        ),
                    )
                ),
                reason=TASK_CHLORINE_TEST,
            )
        ]

    def _from_alkalinity(self, now: datetime) -> list[Wanted]:
        """A test of the alkalinity, when there is none that still counts."""
        hass = self._hass
        status = self._coordinator.care.alkalinity_status(now)
        if status["state"] != ALKALINITY_MEASURE:
            return []
        reason = str(status["reason"])
        why = text(
            hass,
            f"suggest_measure_alkalinity_{reason}",
            days=number(hass, float(status["test_age_days"] or 0.0), 0),
        )
        return [
            Wanted(
                key=KIND_MEASURE_ALKALINITY,
                kind=KIND_MEASURE_ALKALINITY,
                title=text(hass, "task_measure_alkalinity"),
                description="\n".join((why, text(hass, "task_measure_alkalinity_how"))),
                reason=reason,
            )
        ]

    def _from_suction(self, now: datetime) -> list[Wanted]:
        """The pool cleaner to look at, and the baskets after the wind."""
        return [
            Wanted(
                key=task["key"],
                kind=SUCTION_KINDS[task["key"]],
                title=task["title"],
                description=task["description"],
                reason=task.get("reason"),
            )
            for task in self._coordinator.suction.tasks(now)
        ]

    def _from_episodes(self, now: datetime) -> list[Wanted]:
        """What a weather episode asks of the user, before and after it."""
        return [
            Wanted(
                key=task["key"],
                kind=EPISODE_KINDS[task["key"]],
                title=task["title"],
                description=task["description"],
                reason=task.get("reason"),
            )
            for task in self._coordinator.episodes.tasks(now)
        ]

    def _from_cleaning(self, now: datetime) -> list[Wanted]:
        """The floor to vacuum and the filter to backwash."""
        hass = self._hass
        cleaning = self._coordinator.cleaning
        found: list[Wanted] = []
        vacuum = cleaning.vacuum_task(now)
        if vacuum is not None:
            # A cleaner that is always on the suction does the vacuuming:
            # what is left to a person is to see that it does.
            fixed = "_cleaner" if self._coordinator.suction.on_cleaner else ""
            found.append(
                Wanted(
                    key=KIND_VACUUM,
                    kind=KIND_VACUUM,
                    title=text(hass, f"task_vacuum{fixed}"),
                    description="\n".join(
                        (
                            text(hass, f"task_vacuum_why_{vacuum['reason']}"),
                            text(hass, f"task_vacuum_how{fixed}"),
                        )
                    ),
                    reason=vacuum["reason"],
                )
            )
        if cleaning.backwash_task():
            found.append(
                Wanted(
                    key=KIND_BACKWASH,
                    kind=KIND_BACKWASH,
                    title=text(hass, "task_backwash"),
                    description=text(hass, "task_backwash_how"),
                    reason="power_drop",
                )
            )
        return found

    def _from_suggestions(self) -> list[Wanted]:
        """Products to add by hand, from the suggestions of the care manager."""
        care = self._coordinator.care
        hass = self._hass
        found: list[Wanted] = []
        advice = care.advice
        state = advice.get("state") if advice else None
        steps = "\n".join(
            f"{i}. {step}" for i, step in enumerate(advice.get("steps", []), 1)
        )
        for suggestion in care.suggestions:
            kind = suggestion["kind"]
            product = suggestion.get("product")
            amount, unit = suggestion.get("amount"), suggestion.get("unit")
            if kind == ADVICE_ACID and state in (
                ADVICE_ACID,
                ADVICE_ACID_THEN_CHLORINE,
            ):
                found.append(
                    Wanted(
                        key=KIND_ADD_ACID,
                        kind=KIND_ADD_ACID,
                        title=text(
                            hass,
                            "task_add_acid",
                            amount=number(hass, float(amount or 0), 0),
                            unit=unit or "",
                        ),
                        description=steps or suggestion["text"],
                        product=PRODUCT_ACID,
                        amount=amount,
                        unit=unit,
                        reason=suggestion.get("reason"),
                    )
                )
            elif (
                product == PRODUCT_CHLORINE
                and kind in (ADVICE_LIQUID, ADVICE_GRANULAR)
                and state is not None
            ):
                found.append(
                    Wanted(
                        key=KIND_ADD_CHLORINE,
                        kind=KIND_ADD_CHLORINE,
                        title=advice.get("headline") or suggestion["text"],
                        description=steps or suggestion["text"],
                        product=MANUAL_GRANULAR
                        if kind == ADVICE_GRANULAR
                        else PRODUCT_CHLORINE,
                        amount=amount,
                        unit=unit,
                        reason=suggestion.get("reason"),
                    )
                )
            elif suggestion.get("reason") == "shock" and kind == ADVICE_GRANULAR:
                found.append(
                    Wanted(
                        key=KIND_ADD_GRANULAR,
                        kind=KIND_ADD_GRANULAR,
                        title=suggestion["text"],
                        description=suggestion["text"],
                        product=MANUAL_GRANULAR,
                        amount=amount,
                        unit=unit,
                        reason="shock",
                    )
                )
            elif kind == ADVICE_TABLETS and product == MANUAL_TABLETS and state is None:
                found.append(
                    Wanted(
                        key=KIND_ADD_TABLETS,
                        kind=KIND_ADD_TABLETS,
                        title=suggestion["text"],
                        description=suggestion["text"],
                        product=MANUAL_TABLETS,
                        amount=amount,
                        unit=unit,
                        reason=suggestion.get("reason"),
                    )
                )
            elif kind == "ph_up":
                found.append(
                    Wanted(
                        key=KIND_RAISE_PH,
                        kind=KIND_RAISE_PH,
                        title=text(
                            hass,
                            "task_raise_ph",
                            amount=increaser_text(
                                hass, float(amount or 0), str(unit or "g")
                            ),
                        ),
                        description="\n".join(
                            [suggestion["text"], *suggestion.get("steps", [])]
                        ),
                        product=MANUAL_PH_INCREASER,
                        amount=amount,
                        unit=str(unit or "g"),
                        reason="ph_low",
                    )
                )
            elif kind == ADVICE_ALKALINITY_UP:
                found.append(
                    Wanted(
                        key=KIND_RAISE_ALKALINITY,
                        kind=KIND_RAISE_ALKALINITY,
                        title=text(
                            hass,
                            "task_raise_alkalinity",
                            grams=number(hass, float(amount or 0), 0),
                        ),
                        description="\n".join(
                            [suggestion["text"], *suggestion.get("steps", [])]
                        ),
                        product=MANUAL_ALKALINITY_INCREASER,
                        amount=amount,
                        unit="g",
                        reason=REASON_ALKALINITY_LOW,
                    )
                )
            elif kind == "remove_tablet":
                found.append(
                    Wanted(
                        key=KIND_REMOVE_TABLET,
                        kind=KIND_REMOVE_TABLET,
                        title=text(hass, "task_remove_tablet"),
                        description=suggestion["text"],
                        reason="ph_low",
                    )
                )
        return found

    def _from_probes(self, now: datetime, today: date) -> list[Wanted]:
        """Checks, calibrations and replacements of the probes."""
        coordinator = self._coordinator
        probes = coordinator.probes
        hass = self._hass
        found: list[Wanted] = []
        for probe in PROBES:
            if not self._options.get(PROBE_SENSOR_KEYS[probe]):
                continue
            name = text(hass, f"probe_{probe}")
            health = probes.health[probe]
            lifecycle = probes.lifecycle[probe]
            if coordinator.calibration.active(probe):
                continue
            calibrated = any(
                c["kind"] != CALIBRATION_CLEAR for c in health.calibrations
            )
            if lifecycle.validating and not calibrated:
                found.append(
                    Wanted(
                        key=f"{KIND_CALIBRATE_NEW}_{probe}",
                        kind=KIND_CALIBRATE_NEW,
                        title=text(hass, "task_calibrate_new", probe=name),
                        description=text(
                            hass, f"task_calibrate_how_{probe}", probe=name
                        ),
                        probe=probe,
                    )
                )
            else:
                due = health.calibration_due_days(today)
                if (due is not None and due <= 0) or health.cleared:
                    found.append(
                        Wanted(
                            key=f"{KIND_CALIBRATE}_{probe}",
                            kind=KIND_CALIBRATE,
                            title=text(hass, "task_calibrate", probe=name),
                            description=text(
                                hass, f"task_calibrate_how_{probe}", probe=name
                            ),
                            probe=probe,
                        )
                    )
            left = health.life_days_left(today)
            worn = lifecycle.worn(health)
            if worn or (left is not None and left < 0):
                found.append(
                    Wanted(
                        key=f"{KIND_REPLACE_PROBE}_{probe}",
                        kind=KIND_REPLACE_PROBE,
                        title=text(hass, "task_replace_probe", probe=name),
                        description=text(
                            hass,
                            "task_replace_why_worn" if worn else "task_replace_why_age",
                            probe=name,
                        ),
                        probe=probe,
                        reason="worn" if worn else "age",
                    )
                )
            reason = probes.check_reason(probe, now)
            if reason is not None:
                kind = CHECK_KIND[probe]
                found.append(
                    Wanted(
                        key=f"check_{probe}",
                        kind=kind,
                        title=text(hass, f"task_{kind}", probe=name),
                        description="\n".join(
                            (
                                text(hass, f"check_why_{reason}", probe=name),
                                text(hass, f"task_{kind}_how", probe=name),
                            )
                        ),
                        probe=probe,
                        reason=reason,
                    )
                )
        return found

    def _from_equipment(self, today: date) -> list[Wanted]:
        """The filter, the bottles and the dosing pumps."""
        coordinator = self._coordinator
        hass = self._hass
        found: list[Wanted] = []
        if coordinator.care.filter_state() == "clogged":
            found.append(
                Wanted(
                    key=KIND_CLEAN_FILTER,
                    kind=KIND_CLEAN_FILTER,
                    title=text(hass, "task_clean_filter"),
                    description=text(hass, "task_clean_filter_how"),
                )
            )
        question = coordinator.care.filter_question
        if question is not None:
            found.append(
                Wanted(
                    key=KIND_FILTER_QUESTION,
                    kind=KIND_FILTER_QUESTION,
                    title=text(hass, "task_filter_question"),
                    description=text(
                        hass,
                        "task_filter_question_how",
                        percent=number(hass, float(question["percent"]), 0),
                    ),
                    reason="power_up",
                )
            )
        dosing = coordinator.dosing
        for product in PRODUCTS:
            name = text(hass, f"product_{product}")
            if dosing.has_bottle(product) and (
                coordinator.bottles[product].empty
                or coordinator.bottle_low(product, today)
            ):
                found.append(
                    Wanted(
                        key=f"{KIND_NEW_BOTTLE}_{product}",
                        kind=KIND_NEW_BOTTLE,
                        title=text(hass, "task_new_bottle", product=name),
                        description=text(hass, "task_new_bottle_how", product=name),
                        product=product,
                    )
                )
            if not dosing.configured(product):
                continue
            blocked = dosing.controller.states[product].blocked
            if blocked is not None:
                found.append(
                    Wanted(
                        key=f"{KIND_CHECK_PUMP}_{product}",
                        kind=KIND_CHECK_PUMP,
                        title=text(hass, "task_check_pump", product=name),
                        description=text(hass, "task_check_pump_how", product=name),
                        product=product,
                        reason=blocked,
                    )
                )
        return found

    # --- answers of the user -----------------------------------------------
    async def async_complete(self, uid: str) -> None:
        """The user marked a task as done: log what can be logged."""
        item = self.by_uid(uid)
        if item is None or item["status"] == STATUS_DONE:
            return
        coordinator = self._coordinator
        kind, now = item["kind"], dt_util.utcnow()
        unlogged = False
        product, amount, unit = (
            item.get("product"),
            item.get("amount"),
            item.get("unit"),
        )
        if kind in DOSE_KINDS and product and amount:
            # Only the dose that stands now is logged: never one PoolWise
            # has withdrawn, nor an amount that is no longer the one asked.
            coordinator.care.refresh_suggestions(now)
            live = next(
                (w for w in self._from_suggestions() if w.key == item["key"]), None
            )
            if live is None:
                self._complete(item, now, BY_POOLWISE)
                await coordinator.async_save_now()
                coordinator.async_evaluate()
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="task_dose_withdrawn"
                )
            if (live.product, live.amount, live.unit) != (product, amount, unit):
                self._fill(item, live, now)
                item["updated"] = now.isoformat()
                await coordinator.async_save_now()
                coordinator.async_evaluate()
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="task_dose_changed",
                    translation_placeholders={"task": live.title},
                )
            volume = float(amount)
            if unit == "L":
                volume *= 1000.0
            await coordinator.async_log_manual_dose(product, volume)
        elif kind == KIND_FILTER_QUESTION:
            # Done is the first of its three answers: the filter was washed.
            if coordinator.care.filter_question is not None:
                coordinator.cleaning.backwash_due = False
                await coordinator.care.async_answer_filter_question(
                    FILTER_ANSWER_WASHED
                )
        elif kind in (KIND_CLEAN_FILTER, KIND_PREPARE_FILTER, KIND_BACKWASH):
            coordinator.cleaning.backwash_due = False
            coordinator.episodes.task_done(TASK_PREPARE_FILTER, now)
            await coordinator.care.async_filter_cleaned()
        elif kind == KIND_VACUUM:
            # Done means the floor is clean: it is not asked for again.
            await coordinator.cleaning.async_floor_clean()
        elif kind == KIND_CONFIRM_MUD:
            await coordinator.episodes.async_report_mud(True)
        elif item["key"] in EPISODE_KINDS:
            coordinator.episodes.task_done(item["key"], now)
        elif item["key"] in SUCTION_KINDS:
            coordinator.suction.task_done(item["key"])
        elif kind == KIND_NEW_BOTTLE and product:
            await coordinator.async_new_bottle(product)
        elif item["key"] == TASK_CHLORINE_TEST:
            # Done without a test logged: asked again later, and said so.
            self.dismissed[item["key"]] = (now + DISMISSED).isoformat()
            unlogged = True
        elif kind in (KIND_CHECK_STANDARD, KIND_MEASURE_KIT) and item.get("probe"):
            # Done without a reading: asked again later if still needed. A
            # reading that was logged would have closed the task by itself,
            # so the user is told that nothing was.
            coordinator.probes.lifecycle[item["probe"]].snooze(
                item.get("reason") or "", now
            )
            self.dismissed[item["key"]] = (now + DISMISSED).isoformat()
            unlogged = True
        elif (
            kind == KIND_REPLACE_PROBE
            and item.get("probe")
            and item.get("reason") == "worn"
        ):
            # Seen: the probe stays for now, and it is not asked again
            # unless a later check confirms that it is worn.
            coordinator.probes.acknowledge_worn(item["probe"])
        else:
            self.dismissed[item["key"]] = (now + DISMISSED).isoformat()
        self._complete(item, now, BY_USER)
        await coordinator.async_save_now()
        coordinator.async_evaluate()
        if unlogged:
            hours = number(self._hass, DISMISSED.total_seconds() / 3600.0, 0)
            self._hass.async_create_task(
                coordinator.notifier.async_send(
                    f"task_unlogged_{item['key']}",
                    text(self._hass, "task_unlogged_title"),
                    text(self._hass, "task_unlogged", hours=hours),
                )
            )
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="task_measure_not_logged",
                translation_placeholders={"hours": hours},
            )

    async def async_dismiss(self, uid: str) -> None:
        """The user removed a task: it comes back later if still needed."""
        item = self.by_uid(uid)
        if item is None:
            return
        now = dt_util.utcnow()
        if item["status"] == STATUS_OPEN and item["kind"] == KIND_CONFIRM_MUD:
            # Removed means it did not rain mud: the episode is dropped.
            self.items.pop(item["key"], None)
            await self._coordinator.episodes.async_report_mud(False)
            return
        if item["status"] == STATUS_OPEN and item["kind"] == KIND_FILTER_QUESTION:
            # Removed means nothing was cleaned: nothing changes.
            self.items.pop(item["key"], None)
            if self._coordinator.care.filter_question is not None:
                await self._coordinator.care.async_answer_filter_question(
                    FILTER_ANSWER_NO
                )
            return
        if item["status"] == STATUS_OPEN:
            self.dismissed[item["key"]] = (now + DISMISSED).isoformat()
            if item.get("probe") and item["kind"] in CHECK_KIND.values():
                self._coordinator.probes.lifecycle[item["probe"]].snooze(
                    item.get("reason") or "", now
                )
        self.items.pop(item["key"], None)
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()
