"""The learned dose ratio: how much product this pool really needs.

The arithmetic is in ``model/response.py``; here it is fed with what Home
Assistant sees. Three things are learned for the acid, all in shadow until
the user lets them act:

- the *effectiveness* of the pH-minus product: the share of the acid dosed,
  taken at its configured strength, that the pH change accounts for. It
  bundles the real volume of the pool, its alkalinity and the real strength
  of the product, which cannot be told apart from a dose;
- the natural drift of the pH, from the days without acid;
- the alkaline push of the chlorine, from the days with chlorine and no acid.

For the chlorine the response of the ORP per mL is learned always, and the
free chlorine a mL really adds when there are reference readings of free
chlorine around a dose.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BATHERS_ENTITY,
    CONF_CHLORINE_PH_EFFECT,
    CONF_PH_NATURAL_DRIFT,
    CONF_RESPONSE_MAX_DEVIATION,
    CONF_RESPONSE_MEMORY_DAYS,
    DOMAIN,
    DOSE_FACTOR_KEYS,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCTS,
    SETTING_DOSE_LEARNING_MODE,
)
from .inputs import read_bool
from .messages import number, text
from .model.acid import (
    DEFAULT_CYANURIC_ACID,
    DEFAULT_TOTAL_ALKALINITY,
    RULE_TEMPERATURE,
    AcidProduct,
    acid_demand,
    dose_for,
)
from .model.chemistry import (
    ASSESSMENT_EFFECTIVE,
    PLATEAU_TOLERANCE,
    Sizing,
    chlorine_factor,
)
from .model.products import ChlorineProduct
from .model.response import (
    MODE_OFF,
    MODE_SHADOW,
    SOURCE_DAY,
    SOURCE_DOSE,
    Estimate,
    RatioInUse,
    deviation,
    ratio_in_use,
    sample_weight,
)

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

_LOGGER = logging.getLogger(__name__)

RELATIVE_PRIOR = 0.30  # how far the configured strength is trusted
RELATIVE_NOISE = 0.30  # error expected of one sample
DRIFT_SIGMA = 0.05  # pH per day
CHLORINE_PH_SIGMA = 0.03  # pH per litre
BALANCE_MIN = timedelta(hours=23)  # a balance compares the same time of day
BALANCE_MAX = timedelta(hours=27)
MIN_EFFECTIVENESS = 0.05  # samples outside are mistakes, not chemistry
MAX_EFFECTIVENESS = 20.0
MIN_CHLORINE_LITRES = 0.05  # less chlorine than this tells nothing of its push
FREE_CHLORINE_PAIR = timedelta(hours=12)  # two readings this close make a sample
MIN_FREE_CHLORINE_RISE = 0.1  # ppm
MIN_FREE_CHLORINE_DOSE = 10.0  # mL
ACCEPT_WINDOW = timedelta(seconds=60)  # the second press confirms
IGNORED_MOVE = 0.15  # an ignored ratio asks again when it moves this much

REFERENCE_TOTAL_ALKALINITY = "total_alkalinity"
REFERENCE_CYANURIC_ACID = "cyanuric_acid"


# A dose is checked, and its sample dated, up to this long after it starts.
DISCARD_MARGIN = timedelta(hours=24)


def _rounded(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


class DoseLearning:
    """What the doses of one pool teach about its products."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        options = coordinator.options
        memory = float(options[CONF_RESPONSE_MEMORY_DAYS])
        self.factors = {
            product: float(options[DOSE_FACTOR_KEYS[product]] or 1.0)
            for product in PRODUCTS
        }
        acid, chlorine = self.factors[PRODUCT_ACID], self.factors[PRODUCT_CHLORINE]
        # Effectiveness of the acid, around the configured one.
        self.acid = Estimate(
            prior=acid,
            prior_sigma=RELATIVE_PRIOR * acid,
            noise=RELATIVE_NOISE * acid,
            memory_days=memory,
        )
        # mV of ORP per mL of chlorine at the reference pH: nothing in the
        # configuration tells it.
        self.chlorine_orp = Estimate(prior=None, noise=0.0, memory_days=memory)
        # Free chlorine a mL really adds, relative to what its label says.
        self.chlorine_ppm = Estimate(
            prior=chlorine,
            prior_sigma=RELATIVE_PRIOR * chlorine,
            noise=RELATIVE_NOISE * chlorine,
            memory_days=memory,
        )
        drift = float(options[CONF_PH_NATURAL_DRIFT] or 0.0)
        self.drift = Estimate(
            prior=drift, prior_sigma=DRIFT_SIGMA, noise=DRIFT_SIGMA, memory_days=memory
        )
        effect = float(options[CONF_CHLORINE_PH_EFFECT] or 0.0)
        self.chlorine_ph = Estimate(
            prior=effect,
            prior_sigma=CHLORINE_PH_SIGMA,
            noise=CHLORINE_PH_SIGMA,
            memory_days=memory,
        )
        self.max_deviation = float(options[CONF_RESPONSE_MAX_DEVIATION]) / 100.0
        self.anchor: dict[str, Any] | None = None  # where the day balance starts
        self.last_rain: datetime | None = None
        self.last_bathers: datetime | None = None
        self.free_chlorine: dict[str, Any] | None = None  # last reference reading
        self.shift_notified: dict[str, bool] = dict.fromkeys(PRODUCTS, False)
        self.ignored: dict[str, float | None] = dict.fromkeys(PRODUCTS)
        self._armed: dict[str, datetime] = {}

    # --- persistence -------------------------------------------------------
    def _estimates(self) -> dict[str, Estimate]:
        return {
            "acid": self.acid,
            "chlorine_orp": self.chlorine_orp,
            "chlorine_ppm": self.chlorine_ppm,
            "drift": self.drift,
            "chlorine_ph": self.chlorine_ph,
        }

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            **{name: est.as_dict() for name, est in self._estimates().items()},
            "anchor": self.anchor,
            "last_rain": self.last_rain.isoformat() if self.last_rain else None,
            "last_bathers": (
                self.last_bathers.isoformat() if self.last_bathers else None
            ),
            "free_chlorine": self.free_chlorine,
            "shift_notified": dict(self.shift_notified),
            "ignored": dict(self.ignored),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        for name, estimate in self._estimates().items():
            estimate.load(data.get(name))
        self.anchor = data.get("anchor")
        rain, bathers = data.get("last_rain"), data.get("last_bathers")
        self.last_rain = datetime.fromisoformat(rain) if rain else None
        self.last_bathers = datetime.fromisoformat(bathers) if bathers else None
        self.free_chlorine = data.get("free_chlorine")
        self.shift_notified.update(data.get("shift_notified", {}))
        self.ignored.update(data.get("ignored", {}))

    def reset(self, products: Iterable[str] | None = None, drift: bool = True) -> None:
        """Forget what was learned (the accepted factors are options).

        Everything by default; else the response of some products and, with
        ``drift``, the natural drift of the pH.
        """
        if products is None:
            for estimate in self._estimates().values():
                estimate.reset()
            self.anchor = None
            self.free_chlorine = None
            self.shift_notified = dict.fromkeys(PRODUCTS, False)
            self.ignored = dict.fromkeys(PRODUCTS)
            return
        for product in products:
            for estimate in self._product_estimates(product):
                estimate.reset()
            self.shift_notified[product] = False
            self.ignored[product] = None
            if product == PRODUCT_CHLORINE:
                self.free_chlorine = None
        if drift:
            self.drift.reset()
            self.anchor = None

    def _product_estimates(self, product: str) -> tuple[Estimate, ...]:
        if product == PRODUCT_ACID:
            return (self.acid,)
        return (self.chlorine_orp, self.chlorine_ppm, self.chlorine_ph)

    def discard(self, product: str, start: datetime | None, end: datetime) -> int:
        """Forget what the doses of a period taught; returns the samples dropped.

        A sample is dated when its dose was checked, some hours after it was
        given: the period is stretched by that much.
        """
        until = end + DISCARD_MARGIN
        dropped = 0
        for estimate in self._product_estimates(product):
            kept = []
            for sample in estimate.samples:
                at = datetime.fromisoformat(sample["at"])
                if (start is None or at >= start) and at <= until:
                    dropped += 1
                else:
                    kept.append(sample)
            estimate.samples[:] = kept
        return dropped

    # --- context -----------------------------------------------------------
    @property
    def mode(self) -> str:
        """Off, shadow (learn and show) or active (use what was learned)."""
        return str(
            self._coordinator.live.get(SETTING_DOSE_LEARNING_MODE) or MODE_SHADOW
        )

    def _water(self) -> tuple[float, float]:
        coordinator = self._coordinator
        alkalinity, _, _ = coordinator.water_test(
            REFERENCE_TOTAL_ALKALINITY, DEFAULT_TOTAL_ALKALINITY
        )
        cyanuric, _, _ = coordinator.water_test(
            REFERENCE_CYANURIC_ACID, DEFAULT_CYANURIC_ACID
        )
        return alkalinity, cyanuric

    def _dosed(self, product: str, start: datetime, end: datetime) -> float:
        """Volume of a product whose doses ended between two moments."""
        total = 0.0
        for dose in self._coordinator.dosing.controller.doses:
            if dose["product"] != product:
                continue
            ended = datetime.fromisoformat(dose["ended_at"])
            if dose.get("discarded"):
                continue  # counted, but it never reached the water
            if start < ended <= end:
                total += float(dose["volume_ml"] or 0.0)
        return total

    def _disturbed(self, since: datetime) -> tuple[bool, bool]:
        """Whether it rained or there were bathers since a moment."""
        rain = self.last_rain is not None and self.last_rain >= since
        bathers = self.last_bathers is not None and self.last_bathers >= since
        return rain, bathers

    def natural_drift(self, now: datetime) -> float:
        """Natural drift of the pH, in pH per day."""
        value, _ = self.drift.posterior(now)
        return value or 0.0

    def chlorine_ph_effect(self, now: datetime) -> float:
        """What a litre of chlorine raises the pH."""
        value, _ = self.chlorine_ph.posterior(now)
        return value or 0.0

    # --- the ratio in use ---------------------------------------------------
    def ratio(self, product: str, now: datetime | None = None) -> RatioInUse:
        """Effectiveness a product is taken with, learned or configured."""
        estimate = self.acid if product == PRODUCT_ACID else self.chlorine_ppm
        return ratio_in_use(
            estimate, now or dt_util.utcnow(), self.mode, self.max_deviation, True
        )

    def acid_product(self, now: datetime | None = None) -> AcidProduct:
        """The pH-minus product with the effectiveness in use."""
        ratio = self.ratio(PRODUCT_ACID, now)
        product = self._coordinator.acid_product
        return replace(product, factor=ratio.value or product.factor)

    def chlorine_product(self, now: datetime | None = None) -> ChlorineProduct:
        """The chlorine product with the effectiveness in use."""
        ratio = self.ratio(PRODUCT_CHLORINE, now)
        product = self._coordinator.chlorine_product
        return replace(product, factor=ratio.value or product.factor)

    def sizer(
        self,
        product: str,
        value: float,
        _ph: float | None,
        temperature: float | None,
    ) -> Sizing | None:
        """Size an acid correction from the carbonate model and the ratio.

        None leaves the loop with the response per mL it learned itself: a
        pool with no volume configured, a dry product, or the chlorine,
        whose ORP response nothing in the configuration predicts.
        """
        if product != PRODUCT_ACID:
            return None
        coordinator = self._coordinator
        volume, _ = coordinator.pool_volume()
        acid = self.acid_product()
        if volume is None or acid.dry:
            return None
        settings = coordinator.dosing.controller.settings[PRODUCT_ACID]
        if value <= settings.setpoint:
            return None
        alkalinity, cyanuric = self._water()
        to_setpoint = dose_for(
            acid, volume, value, settings.setpoint, alkalinity, temperature, cyanuric
        )
        to_band = dose_for(
            acid, volume, value, settings.band_low, alkalinity, temperature, cyanuric
        )
        return Sizing(to_setpoint, to_band, self.ratio(PRODUCT_ACID).uncertainty)

    # --- learning ----------------------------------------------------------
    def _effectiveness(
        self,
        ph_before: float,
        ph_after: float,
        volume_ml: float,
        temperature: float | None,
    ) -> float | None:
        """Share of the nominal acid that a pH change accounts for."""
        volume, _ = self._coordinator.pool_volume()
        product = self._coordinator.acid_product
        if volume is None or volume_ml <= 0 or ph_after >= ph_before:
            return None
        if self._coordinator.care.alkalinity_known()["estimated"]:
            # Increaser was added after the last test: the alkalinity is an
            # estimate, and the response is only learned from a measured one.
            return None
        alkalinity, cyanuric = self._water()
        demand = acid_demand(ph_before, ph_after, alkalinity, temperature, cyanuric)
        nominal = volume_ml * product.nominal_equivalents
        if demand <= 0 or nominal <= 0:
            return None
        value = demand * volume * 1000.0 / nominal
        if not MIN_EFFECTIVENESS <= value <= MAX_EFFECTIVENESS:
            return None
        return value

    @callback
    def on_assessment(self, product: str, event: dict[str, Any]) -> None:
        """A dose was checked between two plateaus: learn from it."""
        if self.mode == MODE_OFF or event.get("result") != ASSESSMENT_EFFECTIVE:
            return  # a dose without effect teaches nothing about the ratio
        before, after = event.get("before"), event.get("after")
        volume_ml = float(event.get("volume_ml") or 0.0)
        if before is None or after is None or volume_ml <= 0:
            return
        now = datetime.fromisoformat(event["at"])
        started = datetime.fromisoformat(event["started_at"])
        rain, bathers = self._disturbed(started)
        weight = sample_weight(SOURCE_DOSE, rain=rain, bathers=bathers)
        if product == PRODUCT_CHLORINE:
            change = float(event.get("change") or 0.0)
            factor = float(event.get("factor") or 1.0)
            self.chlorine_orp.add(now, change / volume_ml / factor, weight)
            return
        # What moved the pH by itself while the dose mixed is taken out.
        days = (now - started).total_seconds() / 86400.0
        chlorine_l = self._dosed(PRODUCT_CHLORINE, started, now) / 1000.0
        corrected = (
            float(before)
            + self.natural_drift(now) * days
            + self.chlorine_ph_effect(now) * chlorine_l
        )
        value = self._effectiveness(
            corrected, float(after), volume_ml, event.get("temperature")
        )
        if value is not None and self.acid.add(now, value, weight, SOURCE_DOSE):
            self._check_shift(PRODUCT_ACID, self.acid)

    @callback
    def evaluate(self, now: datetime) -> None:
        """Follow the rain and the bathers, and close the balance of the day."""
        coordinator = self._coordinator
        if coordinator.environment.raining():
            self.last_rain = now
        if read_bool(self._hass, coordinator.options.get(CONF_BATHERS_ENTITY)):
            self.last_bathers = now
        if self.mode == MODE_OFF:
            return
        controller = coordinator.dosing.controller
        state = controller.states[PRODUCT_ACID]
        if state.active is not None or state.pending is not None:
            return  # a dose is on its way: no plateau to compare
        ph, spread = controller.plateau(PRODUCT_ACID, now)
        tolerance = PLATEAU_TOLERANCE * controller.settings[PRODUCT_ACID].min_effect
        if ph is None or spread is None or spread > tolerance:
            return
        if not coordinator.probes.trusted("ph"):
            self.anchor = None
            return
        if self.anchor is None:
            self.anchor = {"at": now.isoformat(), "ph": ph}
            return
        age = now - datetime.fromisoformat(self.anchor["at"])
        if age < BALANCE_MIN:
            return
        if age <= BALANCE_MAX:
            self._balance(self.anchor, now, ph)
        self.anchor = {"at": now.isoformat(), "ph": ph}

    def _balance(self, anchor: dict[str, Any], now: datetime, ph: float) -> None:
        """A day between two plateaus at the same time: all its acid at once."""
        start = datetime.fromisoformat(anchor["at"])
        days = (now - start).total_seconds() / 86400.0
        acid_ml = self._dosed(PRODUCT_ACID, start, now)
        chlorine_l = self._dosed(PRODUCT_CHLORINE, start, now) / 1000.0
        change = ph - float(anchor["ph"])
        rain, bathers = self._disturbed(start)
        weight = sample_weight(SOURCE_DAY, rain=rain, bathers=bathers)
        drift = self.natural_drift(now)
        effect = self.chlorine_ph_effect(now)
        if acid_ml < 1.0:
            # A day is the only thing these two are learned from: it counts
            # whole, where for the acid it is the noisier of two sources.
            whole = sample_weight(SOURCE_DOSE, rain=rain, bathers=bathers)
            if chlorine_l < MIN_CHLORINE_LITRES:
                # Nothing was dosed: the pH moved by itself.
                self.drift.add(now, change / days, whole, SOURCE_DAY)
            else:
                self.chlorine_ph.add(
                    now, (change - drift * days) / chlorine_l, whole, SOURCE_DAY
                )
            return
        corrected = float(anchor["ph"]) + drift * days + effect * chlorine_l
        min_effect = self._coordinator.dosing.controller.settings[
            PRODUCT_ACID
        ].min_effect
        if corrected - ph < min_effect:
            return  # a day whose acid did nothing teaches nothing
        value = self._effectiveness(
            corrected, ph, acid_ml, self._coordinator.water.value
        )
        if value is not None and self.acid.add(now, value, weight, SOURCE_DAY):
            self._check_shift(PRODUCT_ACID, self.acid)

    @callback
    def on_reference(self, kind: str, value: float, now: datetime) -> None:
        """A reference reading of free chlorine: pair it with the one before."""
        if kind != "free_chlorine":
            return
        previous, self.free_chlorine = (
            self.free_chlorine,
            {"at": now.isoformat(), "value": value},
        )
        if previous is None or self.mode == MODE_OFF:
            return
        start = datetime.fromisoformat(previous["at"])
        gap = now - start
        volume, _ = self._coordinator.pool_volume()
        dosed = self._dosed(PRODUCT_CHLORINE, start, now)
        rise = value - float(previous["value"])
        if (
            volume is None
            or gap > FREE_CHLORINE_PAIR
            or dosed < MIN_FREE_CHLORINE_DOSE
            or rise < MIN_FREE_CHLORINE_RISE
        ):
            return
        nominal = replace(self._coordinator.chlorine_product, factor=1.0)
        expected = dosed * nominal.ppm_per_unit(
            volume, self._coordinator.chlorine_ageing()
        )
        if expected <= 0:
            return
        ratio = rise / expected
        if not MIN_EFFECTIVENESS <= ratio <= MAX_EFFECTIVENESS:
            return
        # The chlorine spent between the two readings is not known: the
        # further apart they are, the less the pair is worth.
        rain, bathers = self._disturbed(start)
        share = max(0.3, 1.0 - gap / FREE_CHLORINE_PAIR)
        weight = sample_weight(SOURCE_DOSE, rain=rain, bathers=bathers, share=share)
        if self.chlorine_ppm.add(now, ratio, weight):
            self._check_shift(PRODUCT_CHLORINE, self.chlorine_ppm)

    @callback
    def on_new_bottle(self, product: str) -> None:
        """A new bottle may hold another product: trust what was learned less."""
        estimates = (
            (self.acid,)
            if product == PRODUCT_ACID
            else (self.chlorine_orp, self.chlorine_ppm)
        )
        for estimate in estimates:
            estimate.soften()

    def _check_shift(self, product: str, estimate: Estimate) -> None:
        """Warn once when the ratio jumps and stays there."""
        shift = estimate.shift()
        if shift is None:
            self.shift_notified[product] = False
            return
        if self.shift_notified[product]:
            return
        self.shift_notified[product] = True
        hass = self._hass
        name = text(hass, f"product_{product}")
        # The effectiveness went one way: the product needed, the other.
        needed = 1.0 / (1.0 + shift) - 1.0
        _LOGGER.warning(
            "The dose ratio of the %s changed suddenly: %+.0f %% product needed",
            product,
            needed * 100.0,
        )
        hass.async_create_task(
            self._coordinator.notifier.async_send(
                f"ratio_shift_{product}",
                text(hass, "ratio_shift_title", product=name),
                text(
                    hass,
                    "ratio_shift_more" if needed > 0 else "ratio_shift_less",
                    product=name,
                    percent=number(hass, abs(shift) * 100.0, 0),
                ),
            )
        )

    # --- what the entities show ---------------------------------------------
    def _ml_per_tenth(
        self, factor: float | None, ph: float, temperature: float
    ) -> float | None:
        """mL (or g) of acid that lower the pH by 0.1 from ``ph``."""
        volume, _ = self._coordinator.pool_volume()
        if volume is None or not factor or factor <= 0:
            return None
        alkalinity, cyanuric = self._water()
        product = replace(self._coordinator.acid_product, factor=factor)
        return dose_for(
            product, volume, ph, ph - 0.1, alkalinity, temperature, cyanuric
        )

    def _source_mean(self, estimate: Estimate, source: str) -> float | None:
        values = [
            (float(s["value"]), float(s["weight"]))
            for s in estimate.samples
            if s.get("source") == source
        ]
        weight = sum(w for _, w in values)
        return sum(v * w for v, w in values) / weight if weight > 0 else None

    def differs(self, product: str, now: datetime) -> float | None:
        """How far the product needed is from the configured, when it matters.

        The relative difference when it is learned with a high confidence
        and beyond what the user allows; else None.
        """
        estimate = self.acid if product == PRODUCT_ACID else self.chlorine_ppm
        far = deviation(estimate, now, True)
        if far is None or estimate.confidence(now) != "high":
            return None
        if abs(far) <= self.max_deviation:
            return None
        learned, _ = estimate.posterior(now)
        ignored = self.ignored.get(product)
        if (
            ignored
            and learned
            and abs(learned - ignored) / abs(ignored) <= IGNORED_MOVE
        ):
            return None
        return far

    def acid_attributes(self, now: datetime | None = None) -> dict[str, Any]:
        """The learned acid ratio against the configured one."""
        now = now or dt_util.utcnow()
        coordinator = self._coordinator
        estimate = self.acid
        settings = coordinator.dosing.controller.settings[PRODUCT_ACID]
        learned, sigma = estimate.posterior(now)
        has_samples = bool(estimate.samples)
        reference_ph = settings.setpoint + 0.1
        ph = coordinator.dosing.values.get(PRODUCT_ACID)
        if ph is None and (last := coordinator.dosing.last_valid.get(PRODUCT_ACID)):
            ph = last[0]
        temperature = coordinator.water.value
        ratio = self.ratio(PRODUCT_ACID, now)
        far = deviation(estimate, now, True)
        volume, _ = coordinator.pool_volume()
        alkalinity, _ = self._water()
        product = coordinator.acid_product
        implied = learned if has_samples and learned else None
        legacy = coordinator.dosing.controller.states[PRODUCT_ACID]
        attributes: dict[str, Any] = {
            "ml_per_tenth": _rounded(
                self._ml_per_tenth(implied, reference_ph, RULE_TEMPERATURE), 0
            ),
            "configured_ml_per_tenth": _rounded(
                self._ml_per_tenth(estimate.prior, reference_ph, RULE_TEMPERATURE), 0
            ),
            "ml_per_tenth_now": (
                None
                if ph is None
                else _rounded(
                    self._ml_per_tenth(
                        ratio.value,
                        ph,
                        RULE_TEMPERATURE if temperature is None else temperature,
                    ),
                    0,
                )
            ),
            "at_ph": ph,
            "at_temperature": temperature,
            "effectiveness": _rounded(implied, 3),
            "configured_effectiveness": estimate.prior,
            "uncertainty_percent": (
                None if not implied or sigma is None else round(100 * sigma / implied)
            ),
            "confidence": estimate.confidence(now),
            "samples": len(estimate.samples) or len(legacy.responses),
            "effective_samples": round(estimate.effective(now), 1),
            "deviation_percent": None if far is None else round(far * 100),
            "max_deviation_percent": round(self.max_deviation * 100),
            "in_use": "learned" if ratio.learned else "configured",
            "reason": ratio.reason,
            "learning_mode": self.mode,
            "per_dose_effectiveness": _rounded(
                self._source_mean(estimate, SOURCE_DOSE), 3
            ),
            "daily_effectiveness": _rounded(self._source_mean(estimate, SOURCE_DAY), 3),
            "natural_drift": round(self.natural_drift(now), 3),
            "natural_drift_samples": len(self.drift.samples),
            "chlorine_ph_effect": round(self.chlorine_ph_effect(now), 4),
            "chlorine_ph_effect_samples": len(self.chlorine_ph.samples),
            "sudden_change": estimate.shift() is not None,
            # Diagnostics only: what each of the three would be if the other
            # two were exactly as configured.
            "implied_volume": (
                None if not implied or volume is None else round(volume / implied, 1)
            ),
            "implied_total_alkalinity": (
                None if not implied else round(alkalinity / implied)
            ),
            "implied_strength": (
                None if not implied else round(product.nominal_equivalents * implied, 2)
            ),
        }
        return attributes

    def acid_response(self, now: datetime | None = None) -> float | None:
        """Learned pH per 100 mL at the reference conditions."""
        attributes = self.acid_attributes(now)
        per_tenth = attributes["ml_per_tenth"]
        if per_tenth:
            return round(10.0 / per_tenth, 4)
        legacy = self._coordinator.dosing.controller.states[PRODUCT_ACID].response
        return None if legacy is None else round(legacy * 100.0, 4)

    def chlorine_response(self, now: datetime | None = None) -> float | None:
        """Learned mV of ORP per 100 mL at the reference pH."""
        learned = self.chlorine_orp.learned(now or dt_util.utcnow())
        if learned is None:
            learned = self._coordinator.dosing.controller.states[
                PRODUCT_CHLORINE
            ].response
        return None if learned is None else round(learned * 100.0, 2)

    def chlorine_attributes(self, now: datetime | None = None) -> dict[str, Any]:
        """The learned chlorine responses: ORP per mL, and ppm per mL."""
        now = now or dt_util.utcnow()
        coordinator = self._coordinator
        orp, ppm = self.chlorine_orp, self.chlorine_ppm
        legacy = coordinator.dosing.controller.states[PRODUCT_CHLORINE]
        per_ml = orp.learned(now)
        if per_ml is None:
            per_ml = legacy.response
        ph = coordinator.dosing.values.get(PRODUCT_ACID)
        factor = chlorine_factor(ph, coordinator.water.value)
        volume, _ = coordinator.pool_volume()
        nominal = replace(coordinator.chlorine_product, factor=1.0)
        learned, _ = ppm.posterior(now)
        has_ppm = bool(ppm.samples)
        per_unit = (
            None
            if volume is None
            else nominal.ppm_per_unit(volume, coordinator.chlorine_ageing())
        )
        ratio = self.ratio(PRODUCT_CHLORINE, now)
        far = deviation(ppm, now, True)

        def _ppm(effectiveness: float | None) -> float | None:
            if per_unit is None or not effectiveness:
                return None
            return round(per_unit * effectiveness * 100.0, 3)

        return {
            "ml_per_10mv": (
                None if not per_ml or per_ml <= 0 else round(10.0 / (per_ml * factor))
            ),
            "configured_ml_per_10mv": None,  # nothing configured predicts the ORP
            "at_ph": ph,
            "confidence": orp.confidence(now),
            "samples": len(orp.samples) or len(legacy.responses),
            "effective_samples": round(orp.effective(now), 1),
            "sudden_change": orp.shift() is not None,
            "ppm_per_100ml": _ppm(learned if has_ppm else None),
            "configured_ppm_per_100ml": _ppm(ppm.prior),
            "ppm_confidence": ppm.confidence(now),
            "ppm_samples": len(ppm.samples),
            "deviation_percent": None if far is None else round(far * 100),
            "in_use": "learned" if ratio.learned else "configured",
            "reason": ratio.reason,
            "learning_mode": self.mode,
        }

    # --- accepting the learned ratio ----------------------------------------
    def _learned_factor(self, product: str, now: datetime) -> float | None:
        estimate = self.acid if product == PRODUCT_ACID else self.chlorine_ppm
        if not estimate.samples:
            return None
        value, _ = estimate.posterior(now)
        return None if value is None or value <= 0 else round(value, 3)

    async def async_press_accept(self, product: str) -> None:
        """The button: the first press asks, the second within a minute does."""
        now = dt_util.utcnow()
        factor = self._learned_factor(product, now)
        if factor is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="accept_ratio_nothing"
            )
        armed = self._armed.pop(product, None)
        if armed is not None and now - armed <= ACCEPT_WINDOW:
            await self.async_accept(product)
            return
        self._armed[product] = now
        configured = self.factors[product]
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="accept_ratio_confirm",
            translation_placeholders={
                # Product needed, relative to what the configuration says.
                "percent": f"{(configured / factor - 1.0) * 100.0:+.0f}",
            },
        )

    async def async_accept(self, product: str) -> bool:
        """Write the learned ratio to the options as the configured one."""
        now = dt_util.utcnow()
        factor = self._learned_factor(product, now)
        if factor is None:
            return False
        coordinator = self._coordinator
        entry = coordinator.config_entry
        previous = self.factors[product]
        _LOGGER.warning(
            "Learned %s dose ratio accepted: strength factor %.3f -> %.3f "
            "(%+.0f %% product per correction)",
            product,
            previous,
            factor,
            (previous / factor - 1.0) * 100.0,
        )
        coordinator.dosing.controller.log_decision(
            now, product, "ratio_accepted", previous=previous, factor=factor
        )
        self.ignored[product] = None
        await coordinator.async_save_now()
        self._hass.config_entries.async_update_entry(
            entry, options={**entry.options, DOSE_FACTOR_KEYS[product]: factor}
        )
        self._hass.config_entries.async_schedule_reload(entry.entry_id)
        return True

    async def async_ignore(self, product: str) -> None:
        """Keep the configured ratio; ask again only if the learned one moves."""
        estimate = self.acid if product == PRODUCT_ACID else self.chlorine_ppm
        value, _ = estimate.posterior(dt_util.utcnow())
        self.ignored[product] = value
        await self._coordinator.async_save_now()
        self._coordinator.async_evaluate()
