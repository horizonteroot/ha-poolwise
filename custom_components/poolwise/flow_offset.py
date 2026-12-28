"""Readings corrected by what the probes read more with the pump running.

``FlowOffsetManager`` keeps one ``FlowOffset`` model per probe. Every step of
the loop it takes the raw reading of each probe and the state of the pump,
and gives the loop the reading it works with: the raw one less the offset
while water flows. It also keeps the reading at rest once it has settled
(the reference), tells the model about the doses, seeds the offset from the
history of the recorder and warns when the offset cannot be trusted.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.util import dt as dt_util

from .care import MANUAL_ALKALINITY_INCREASER, MANUAL_PH_INCREASER
from .const import (
    CONF_FLOW_OFFSET_HISTORY_DAYS,
    CONF_FLOW_OFFSET_SAMPLES,
    CONF_MIN_FLOW_MINUTES,
    CONF_PUMP_POWER_THRESHOLD,
    CONF_PUMP_SWITCH,
    CONF_READING_MAX_AGE,
    CONF_REST_SETTLE_MAX_MINUTES,
    CONF_REST_SETTLE_MINUTES,
    CONF_START_SETTLE_MAX_MINUTES,
    CONF_START_SETTLE_MINUTES,
    COUNTER_KEYS,
    FLOW_OFFSET_MANUAL_KEYS,
    FLOW_OFFSET_MAX_KEYS,
    FLOW_OFFSET_MODE_KEYS,
    FLOW_OFFSET_SPREAD_KEYS,
    PROBE_ORP,
    PROBE_PH,
    PROBE_PRODUCT,
    PROBE_SENSOR_KEYS,
    PROBES,
    PRODUCT_ACID,
    PRODUCT_PROBE,
    START_SETTLE_KEYS,
    VALID_MAX_KEYS,
    VALID_MIN_KEYS,
)
from .inputs import INVALID_STATES, parse_float
from .messages import number, text
from .model.chemistry import Reading
from .model.flow_offset import (
    LOG_RESEEDED,
    MODE_AUTO,
    MODE_MANUAL,
    MODE_OFF,
    PHASE_RESTING_SETTLED,
    RULES,
    Estimate,
    FlowOffset,
    FlowOffsetSettings,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

# Tests in a row that must disagree with the corrected value before the
# offset is questioned: one reading of test strips is not enough.
KIT_MISSES = 2
# The history is read in pieces of this length.
HISTORY_CHUNK = timedelta(days=1)
DECIMALS = {"ph": 2, "orp": 0}
# A pH further than this from the band of a pool is not one of its water,
# whatever the valid range of the probe allows: a standard, or the air.
PH_WATER_RANGE = (6.0, 8.5)


def flow_offset_settings(options: dict[str, Any], probe: str) -> FlowOffsetSettings:
    """Settings of the model of one probe, from the options."""
    return FlowOffsetSettings(
        mode=str(options[FLOW_OFFSET_MODE_KEYS[probe]]),
        manual=float(options[FLOW_OFFSET_MANUAL_KEYS[probe]]),
        max_offset=float(options[FLOW_OFFSET_MAX_KEYS[probe]]),
        max_spread=float(options[FLOW_OFFSET_SPREAD_KEYS[probe]]),
        samples=max(int(options[CONF_FLOW_OFFSET_SAMPLES]), 1),
        window_minutes=float(options[CONF_START_SETTLE_MINUTES]),
        tolerance=float(options[START_SETTLE_KEYS[probe]]),
        run_min_minutes=float(options[CONF_MIN_FLOW_MINUTES]),
        run_max_minutes=float(options[CONF_START_SETTLE_MAX_MINUTES]),
        rest_min_minutes=float(options[CONF_REST_SETTLE_MINUTES]),
        rest_max_minutes=float(options[CONF_REST_SETTLE_MAX_MINUTES]),
        valid_min=_valid(options, probe, VALID_MIN_KEYS, max, 0),
        valid_max=_valid(options, probe, VALID_MAX_KEYS, min, 1),
    )


def _valid(
    options: dict[str, Any], probe: str, keys: dict[str, str], pick: Any, side: int
) -> float | None:
    """One end of what a sample may read: the valid range of the probe,
    and for the pH no further than a pool ever is."""
    value = options.get(keys[probe])
    if probe != PROBE_PH:
        return None if value is None else float(value)
    limit = PH_WATER_RANGE[side]
    return limit if value is None else pick(float(value), limit)


def running_from_state(
    state: State, power_threshold: float, switch: bool = False
) -> bool | None:
    """Whether a recorded state of the pump source says it ran."""
    if state.state == STATE_ON:
        return True
    if state.state == STATE_OFF:
        return False
    if switch or state.state in INVALID_STATES:
        return None
    try:
        return float(state.state) >= power_threshold
    except ValueError:
        return None


def _number(state: State) -> float | None:
    """The number a recorded state stands for, if it is one."""
    if state.state in INVALID_STATES:
        return None
    return parse_float(state)


class FlowOffsetManager:
    """Flow offset of the probes of one config entry."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.models: dict[str, FlowOffset] = {
            probe: FlowOffset(flow_offset_settings(self._options, probe))
            for probe in PROBES
        }
        # The reading at rest, once settled: the reference, and when.
        self.resting: dict[str, tuple[float, datetime]] = {}
        self._dose_marks: dict[str, datetime] = {}
        self._warned: dict[str, str | None] = dict.fromkeys(PROBES)
        self._seeding: set[str] = set()

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "models": {probe: model.as_dict() for probe, model in self.models.items()},
            "resting": {
                probe: {"value": value, "at": at.isoformat()}
                for probe, (value, at) in self.resting.items()
            },
            "warned": dict(self._warned),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        for probe, model in self.models.items():
            model.load((data.get("models") or {}).get(probe))
        self.resting = {
            probe: (float(item["value"]), datetime.fromisoformat(item["at"]))
            for probe, item in (data.get("resting") or {}).items()
            if probe in self.models
        }
        self._warned = {
            probe: (data.get("warned") or {}).get(probe) for probe in PROBES
        }

    # --- configuration -----------------------------------------------------
    def fitted(self, probe: str) -> bool:
        """Whether the probe has a sensor."""
        return bool(self._options.get(PROBE_SENSOR_KEYS[probe]))

    def active(self, probe: str) -> bool:
        """Whether the readings of a probe are corrected."""
        return self.fitted(probe) and self.models[probe].active

    def problem(self, probe: str) -> str | None:
        """Why the learned offset of a probe cannot be applied; None: it can."""
        if not self.active(probe):
            return None
        return self.models[probe].problem

    # --- the loop ----------------------------------------------------------
    def _usable(self, product: str, reading: Reading, now: datetime) -> float | None:
        """The raw reading, if it is one the loop would take."""
        if reading.value is None or reading.at is None:
            return None
        max_age = timedelta(minutes=float(self._options[CONF_READING_MAX_AGE]))
        if now - reading.at > max_age:
            return None
        settings = self._coordinator.dosing.controller.settings[product]
        if not settings.valid_min <= reading.value <= settings.valid_max:
            return None
        return reading.value

    def _note_doses(self, probe: str, now: datetime) -> None:
        """Tell the model what was added to the water since the last step."""
        coordinator = self._coordinator
        model = self.models[probe]
        products = [PROBE_PRODUCT[probe]]
        if probe == PROBE_ORP:
            products.append(PRODUCT_ACID)  # the pH moves the ORP too
        latest: datetime | None = None
        for product in products:
            state = coordinator.dosing.controller.states[product]
            if state.active is not None:
                latest = now
            for at in (state.last_end, coordinator.care.logged_at(product)):
                if at is not None and (latest is None or at > latest):
                    latest = at
        if probe == PROBE_PH:
            # A pH increaser moves it as much as the acid does, and the
            # alkalinity increaser raises it a little too.
            for product in (MANUAL_PH_INCREASER, MANUAL_ALKALINITY_INCREASER):
                at = coordinator.care.logged_at(product)
                if at is not None and (latest is None or at > latest):
                    latest = at
        mark = self._dose_marks.get(probe)
        if latest is not None and (mark is None or latest > mark):
            self._dose_marks[probe] = latest
            model.dosed(latest)

    def correct(
        self, product: str, reading: Reading, now: datetime, running: bool | None
    ) -> Reading:
        """One step for the probe of a product: the reading the loop uses.

        With water flowing it is the raw reading less the offset; the loop
        still decides by itself when that reading is valid.
        """
        probe = PRODUCT_PROBE[product]
        if not self.active(probe):
            return reading
        model = self.models[probe]
        model.water_since = self._coordinator.probes.water_since(probe)
        self._note_doses(probe, now)
        raw = self._usable(product, reading, now)
        if self._coordinator.probes.verifying(probe):
            # Out of the water in a standard: nothing of this is the pool.
            model.disturb(now)
            raw = None
        before = len(model.samples)
        estimate = model.observe(now, raw, running)
        reference = model.rest_reference
        if estimate.phase == PHASE_RESTING_SETTLED and reference is not None:
            # Dated when it was read: later the water in the pipe is not
            # the one of the pool any more.
            self.resting[probe] = reference
        if len(model.samples) != before:
            self._coordinator.async_schedule_save()
        self._warn(probe)
        if running is True and reading.value is not None and estimate.offset:
            return Reading(reading.value - estimate.offset, reading.at)
        return reading

    def estimate(self, probe: str) -> Estimate | None:
        """What the last step made of a probe; None: it is not corrected."""
        if not self.active(probe):
            return None
        return self.models[probe].last

    def rest(self, product: str) -> tuple[float, datetime] | None:
        """The settled reading at rest of the probe of a product, and when."""
        probe = PRODUCT_PROBE[product]
        if not self.active(probe):
            return None
        return self.resting.get(probe)

    # --- warnings ----------------------------------------------------------
    def _warn(self, probe: str) -> None:
        """Tell the user, once, that the learned offset is not applied."""
        status = self.models[probe].status()
        problem = status["problem"]
        if problem == self._warned.get(probe):
            return
        self._warned[probe] = problem
        if problem is None:
            return
        hass = self._hass
        decimals = DECIMALS[probe]
        learned = status["learned"] if status["samples"] >= 3 else status["seed"]
        self._hass.async_create_task(
            self._coordinator.notifier.async_send(
                f"flow_offset_{probe}_{problem}",
                text(hass, "flow_offset_title", probe=text(hass, f"probe_{probe}")),
                text(
                    hass,
                    f"flow_offset_{problem}",
                    probe=text(hass, f"probe_{probe}"),
                    product=text(hass, f"product_{PROBE_PRODUCT[probe]}"),
                    offset=self._signed(learned, decimals),
                    spread=number(hass, float(status["spread"] or 0.0), decimals),
                    limit=number(
                        hass,
                        float(
                            self.models[probe].settings.max_offset
                            if problem == "too_large"
                            else self.models[probe].settings.max_spread
                        ),
                        decimals,
                    ),
                    unit=self.unit(probe),
                ),
            )
        )

    def _signed(self, value: float | None, decimals: int) -> str:
        if value is None:
            return "?"
        shown = number(self._hass, abs(value), decimals)
        return f"{'-' if value < 0 else '+'}{shown}"

    @staticmethod
    def unit(probe: str) -> str:
        """Unit of the readings of a probe, as written in a sentence."""
        return "mV" if probe == PROBE_ORP else "pH"

    @callback
    def on_kit(self, probe: str, agreed: bool, kit: float, corrected: float) -> None:
        """A test was compared with the corrected value of a probe.

        Two tests in a row that disagree ask the user to review the offset.
        What a test says the offset is, is another matter: see
        ``kit_sample``.
        """
        if not self.active(probe):
            return
        model = self.models[probe]
        if agreed:
            model.kit_misses = 0
            return
        model.kit_misses += 1
        if model.kit_misses < KIT_MISSES or not model.offset:
            return
        hass = self._hass
        decimals = DECIMALS[probe]
        self._hass.async_create_task(
            self._coordinator.notifier.async_send(
                f"flow_offset_{probe}_kit",
                text(hass, "flow_offset_title", probe=text(hass, f"probe_{probe}")),
                text(
                    hass,
                    "flow_offset_kit",
                    probe=text(hass, f"probe_{probe}"),
                    kit=number(hass, kit, decimals),
                    corrected=number(hass, corrected, decimals),
                    offset=self._signed(model.offset, decimals),
                    unit=self.unit(probe),
                ),
            )
        )

    @callback
    def kit_sample(self, probe: str, kit: float, now: datetime) -> float | None:
        """A water test that is not doubtful: what it says the offset is.

        The settled reading with flow less the test, kept one a day. Tests
        of two days that agree set the offset of a probe that learns it,
        before what the starts and stops of the pump say; with a fixed
        offset they are only shown. Nothing is dosed because of it: the
        loop keeps every condition it has.
        """
        if not self.active(probe):
            return None
        model = self.models[probe]
        model.water_since = self._coordinator.probes.water_since(probe)
        self._note_doses(probe, now)
        day = dt_util.as_local(now).date().isoformat()
        offset = model.add_kit(now, day, kit)
        if offset is not None:
            self._coordinator.async_schedule_save()
        return offset

    def rest_trusted(self, probe: str) -> bool:
        """Whether a reading at rest of a probe stands for the water."""
        if not self.active(probe):
            return True
        return bool(self.models[probe].status()["rest_trusted"])

    # --- what the entities show --------------------------------------------
    def attributes(self, probe: str) -> dict[str, Any]:
        """Attributes of the reading sensor of a probe."""
        model = self.models[probe]
        decimals = DECIMALS[probe] + 1
        if not self.active(probe):
            return {
                "raw": self._raw(probe),
                "flow_offset": 0.0,
                "offset_mode": MODE_OFF,
                "offset_samples": 0,
                "offset_spread": None,
                "offset_learned_at": None,
                "phase": None,
                "estimated": False,
                "estimated_reason": None,
            }
        status = model.status()
        estimate = model.last
        until = model.until()
        return {
            "raw": self._raw(probe),
            "flow_offset": round(float(status["offset"]), decimals),
            "offset_mode": status["mode"],
            "offset_source": status["source"],
            "offset_problem": status["problem"],
            "offset_samples": status["samples"],
            "offset_spread": (
                None if status["spread"] is None else round(status["spread"], decimals)
            ),
            "offset_learned_at": status["learned_at"],
            "offset_learned": (
                None
                if status["learned"] is None
                else round(status["learned"], decimals)
            ),
            "offset_kit": (
                None
                if status["kit_offset"] is None
                else round(status["kit_offset"], decimals)
            ),
            "offset_kit_days": status["kit_days"],
            "rest_correction": (
                None
                if status["rest_shift"] is None
                else round(status["rest_shift"], decimals)
            ),
            "phase": estimate.phase if estimate else None,
            "estimated": bool(estimate.estimated) if estimate else False,
            "estimated_reason": estimate.reason if estimate else None,
            "settled_by": until.isoformat() if until else None,
        }

    def _raw(self, probe: str) -> float | None:
        state = self._hass.states.get(self._options.get(PROBE_SENSOR_KEYS[probe]) or "")
        if state is None or state.state in INVALID_STATES:
            return None
        return parse_float(state)

    def state(self, probe: str) -> dict[str, Any]:
        """The whole model of a probe, for the action and the diagnostics."""
        model = self.models[probe]
        status = model.status()
        estimate = model.last
        return {
            "probe": probe,
            **status,
            "active": self.active(probe),
            "manual": model.settings.manual,
            "max_offset": model.settings.max_offset,
            "max_spread": model.settings.max_spread,
            "seeded_at": model.seeded_at.isoformat() if model.seeded_at else None,
            "kit_misses": model.kit_misses,
            "kit_history": list(model.kit_samples),
            "water_since": (
                model.water_since.isoformat() if model.water_since else None
            ),
            "log": list(model.log),
            "phase": estimate.phase if estimate else None,
            "estimated": bool(estimate.estimated) if estimate else None,
            "raw": estimate.raw if estimate else None,
            "corrected": estimate.value if estimate else None,
            "history": list(model.samples),
        }

    # --- changes asked for by the user -------------------------------------
    def configure(self, probe: str, mode: str | None, value: float | None) -> None:
        """Use another mode or manual value at once (the options follow)."""
        model = self.models[probe]
        settings = model.settings
        if mode is not None:
            settings = replace(settings, mode=mode)
        if value is not None:
            settings = replace(settings, manual=value)
        model.settings = settings

    def forget(self, probe: str) -> None:
        """Drop what was learned about a probe."""
        self.models[probe].forget()
        self._warned[probe] = None

    @callback
    def on_calibrated(self, probe: str, now: datetime) -> None:
        """A probe was calibrated or changed: it reads anew from now on."""
        model = self.models[probe]
        model.calibrated(now)
        self.resting.pop(probe, None)
        self._warned[probe] = None

    # --- history -----------------------------------------------------------
    @callback
    def async_seed_missing(self) -> None:
        """Seed from the history the probes that learn and never were."""
        now = dt_util.utcnow()
        for probe, model in self.models.items():
            if not self.fitted(probe) or probe in self._seeding:
                continue
            model.water_since = self._coordinator.probes.water_since(probe)
            reason: str | None = None
            if model.settings.mode == MODE_OFF:
                pass
            elif model.rules < RULES and (model.samples or model.seeded_at):
                # Learned by rules that took in what was not the water: a
                # probe in a standard, the probe fitted before this one.
                reason = "rules"
            elif model.prune(now):
                reason = "samples"
            model.rules = RULES
            if reason is not None:
                _LOGGER.info(
                    "Flow offset of the %s probe is learned again from the "
                    "history (%s)",
                    probe,
                    reason,
                )
                model.note(now, LOG_RESEEDED, reason=reason)
            elif model.settings.mode != MODE_AUTO or model.seeded_at is not None:
                continue
            self._coordinator.config_entry.async_create_background_task(
                self._hass, self.async_seed(probe), f"poolwise_flow_offset_{probe}"
            )

    async def async_seed(self, probe: str) -> int:
        """Learn the offset of a probe from the history of the recorder.

        Returns how many samples the history gave. The samples learned live
        are replaced: the history holds them too.
        """
        if probe in self._seeding:
            return 0
        self._seeding.add(probe)
        try:
            samples = await self._async_history_samples(probe)
        except Exception:  # the recorder may not be ready, or have no data
            _LOGGER.exception("Could not read the history for the flow offset")
            samples = None
        finally:
            self._seeding.discard(probe)
        model = self.models[probe]
        if samples is None:
            # No history to learn from: what is kept is at least cleaned.
            if model.prune(dt_util.utcnow()):
                await self._coordinator.async_save_now()
            return 0
        model.seed_from(samples, dt_util.utcnow())
        offset, spread, count = model.learned()
        _LOGGER.info(
            "Flow offset of the %s probe from the history: %s samples, offset %s, "
            "spread %s",
            probe,
            count,
            offset,
            spread,
        )
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()
        return len(samples)

    async def _async_history_samples(self, probe: str) -> list[dict[str, Any]] | None:
        hass = self._hass
        if "recorder" not in hass.config.components:
            return None
        from homeassistant.components.recorder import get_instance, history

        coordinator = self._coordinator
        options = self._options
        sensor = options.get(PROBE_SENSOR_KEYS[probe])
        running_entity = coordinator.pump_running_entity
        switch = options.get(CONF_PUMP_SWITCH)
        if not sensor or not running_entity:
            return None
        products = [PROBE_PRODUCT[probe]]
        if probe == PROBE_ORP:
            products.append(PRODUCT_ACID)
        counters = [options.get(COUNTER_KEYS[product]) for product in products]
        entities = {sensor, running_entity, switch, *counters}
        entities.discard(None)
        end = dt_util.utcnow()
        start = end - timedelta(days=float(options[CONF_FLOW_OFFSET_HISTORY_DAYS]))
        model = self.models[probe]
        model.water_since = coordinator.probes.water_since(probe)
        if model.water_since is not None:
            # What the probe before this one read says nothing about it,
            # and neither does what this one read before it was calibrated.
            start = max(start, model.water_since)

        settings = coordinator.dosing.controller.settings[PROBE_PRODUCT[probe]]
        threshold = float(options[CONF_PUMP_POWER_THRESHOLD])

        def _reading(state: State) -> float | None:
            value = _number(state)
            if value is None or not settings.valid_min <= value <= settings.valid_max:
                return None
            return value

        reducers: dict[str, Any] = dict.fromkeys(counters, _number)
        reducers.pop(None, None)
        if switch:
            reducers[switch] = lambda state: running_from_state(state, 0.0, True)
        reducers[running_entity] = lambda state: running_from_state(state, threshold)
        reducers[sensor] = _reading

        def _read() -> dict[str, list[tuple[datetime, Any]]]:
            """Each entity as (time, value), only where the value changes.

            Read a day at a time: a probe that reports every few seconds
            and a power sensor are many rows, and only what they come down
            to is kept.
            """
            found: dict[str, list[tuple[datetime, Any]]] = {}
            for entity_id, reduce in reducers.items():
                rows = found[entity_id] = []
                since = start
                while since < end:
                    until = min(since + HISTORY_CHUNK, end)
                    states = history.state_changes_during_period(
                        hass,
                        since,
                        until,
                        entity_id,
                        no_attributes=True,
                        include_start_time_state=since == start,
                    ).get(entity_id, [])
                    for state in states:
                        value = reduce(state)
                        if not rows or rows[-1][1] != value:
                            rows.append((state.last_updated, value))
                    since = until
            return found

        rows = await get_instance(hass).async_add_executor_job(_read)
        pump = self._pump_history(
            rows[running_entity],
            rows.get(switch or "", []) if switch != running_entity else [],
        )
        doses: list[datetime] = []
        for counter in counters:
            previous: float | None = None
            for at, value in rows.get(counter or "", []):
                if value is None:
                    continue
                if previous is not None and value > previous:
                    doses.append(at)
                previous = value
        for dose in coordinator.dosing.controller.doses:
            if dose.get("product") in products and dose.get("started_at"):
                doses.append(datetime.fromisoformat(dose["started_at"]))
                if dose.get("ended_at"):
                    doses.append(datetime.fromisoformat(dose["ended_at"]))
        by_hand = (MANUAL_PH_INCREASER, MANUAL_ALKALINITY_INCREASER)
        for product in (*products, *by_hand):
            # By hand too: only the last time of each is known.
            if product in by_hand and probe != PROBE_PH:
                continue
            logged = coordinator.care.logged_at(product)
            if logged is not None:
                doses.append(logged)
        return await hass.async_add_executor_job(
            model.replay, rows[sensor], pump, doses, end
        )

    @staticmethod
    def _pump_history(
        running: list[tuple[datetime, bool | None]],
        switch: list[tuple[datetime, bool | None]],
    ) -> list[tuple[datetime, bool | None]]:
        """Whether the pump ran, over time: the source, and a switch that
        can only say no (as ``read_pump_running`` does live)."""
        events = [(at, 0, value) for at, value in running]
        events += [(at, 1, value) for at, value in switch]
        events.sort(key=lambda event: (event[0], event[1]))
        source: bool | None = None
        switched: bool | None = None
        result: list[tuple[datetime, bool | None]] = []
        for at, which, value in events:
            if which == 0:
                source = value
            else:
                switched = value
            now_running = False if switched is False else source
            if not result or result[-1][1] != now_running:
                result.append((at, now_running))
        return result


__all__ = [
    "MODE_AUTO",
    "MODE_MANUAL",
    "MODE_OFF",
    "FlowOffsetManager",
    "flow_offset_settings",
]
