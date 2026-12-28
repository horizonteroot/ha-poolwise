"""How much chlorine to add by hand, and the free chlorine behind an ORP.

Pure Python. One ppm of free chlorine in one cubic metre of water is one
gram of available chlorine, so the dose is the rise wanted times the volume
of the pool.

The free chlorine comes from a test kit when there is a recent one. Without
it, it is estimated from the ORP and the pH: the probe answers to the
hypochlorous acid, which is the share of the free chlorine that the pH leaves
undissociated, and its reading grows with the logarithm of it. The default
curve is a cautious one (it reads little chlorine in a low ORP) and only
stands while the pool has no test at all.

A test of the free chlorine entered while the probes read places the curve
on what this pool does, stabiliser included, from the first one: the
**anchor**. While the last test is recent its own zero is the curve; later
the median of the zeros of the last tests is, one a day at most. Either way
the estimate comes with a lowest and a highest value: a kit is only good to
half a ppm or so, and the zeros of different days do not agree to the
millivolt.

The first zero after a calibration is kept as a **reference**: a probe that
drifts slowly would otherwise drag its own curve along, each test agreeing
with the one before, and nobody would notice.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import math
from statistics import median
from typing import Any

HOCL_PKA = 7.54  # hypochlorous acid at 25 °C
DEFAULT_ORP_ZERO = 684.0  # mV read with 1 ppm of hypochlorous acid
ORP_SLOPE = 120.0  # mV for each tenfold of hypochlorous acid
ORP_ZERO_LIMITS = (500.0, 900.0)
ESTIMATE_MAX = 5.0  # ppm; an ORP tells nothing above it
DEFAULT_PH = 7.5  # assumed while the pH is not known
CURVE_MIN_SAMPLES = 3  # tests before the learned curve is used
CURVE_MEMORY = 5.0  # tests the learned curve averages over
CURVE_MIN_FREE_CHLORINE = 0.1  # ppm; a test below it does not place the curve
LOW_FREE_CHLORINE = 0.5  # ppm; below it a low ORP is what is expected
MIN_RISE = 0.5  # ppm suggested at least while the ORP is below its range
ANCHOR_ZEROS = 5  # zeros of the last tests the curve is the median of
ZEROS_KEPT = 10
DEFAULT_ANCHOR_AGE = timedelta(hours=72)  # the last test alone is the curve

SOURCE_KIT = "reference"
SOURCE_PROBE = "probe"
SOURCE_ORP_LEARNED = "orp_learned"
SOURCE_ORP_DEFAULT = "orp_default"
SOURCE_ORP_VERY_LOW = "orp_very_low"
SOURCE_ORP_ANCHORED = "orp_anchored"  # placed by the tests of this pool
ESTIMATED_SOURCES = (
    SOURCE_ORP_LEARNED,
    SOURCE_ORP_DEFAULT,
    SOURCE_ORP_VERY_LOW,
    SOURCE_ORP_ANCHORED,
)

# What to do by hand with an estimate that has a lowest and a highest value.
VERDICT_ENOUGH = "enough"  # even its lowest value reaches the minimum
VERDICT_SHORT = "short"  # even its highest value does not
VERDICT_MEASURE = "measure"  # the minimum lies in between: measure first


def hocl_fraction(ph: float) -> float:
    """Share of the free chlorine that is hypochlorous acid at a pH."""
    return 1.0 / (1.0 + 10.0 ** (ph - HOCL_PKA))


def estimate_free_chlorine(
    orp: float, ph: float | None, zero: float = DEFAULT_ORP_ZERO
) -> float:
    """Free chlorine (ppm) an ORP stands for at a pH, between 0 and 5."""
    ph = DEFAULT_PH if ph is None else ph
    hocl = 10.0 ** ((orp - zero) / ORP_SLOPE)
    return min(hocl / hocl_fraction(ph), ESTIMATE_MAX)


def expected_orp(
    free_chlorine: float, ph: float | None, zero: float = DEFAULT_ORP_ZERO
) -> float | None:
    """ORP (mV) a free chlorine stands for at a pH; None with next to none."""
    if free_chlorine < CURVE_MIN_FREE_CHLORINE:
        return None
    ph = DEFAULT_PH if ph is None else ph
    return zero + ORP_SLOPE * math.log10(free_chlorine * hocl_fraction(ph))


def orp_error(
    orp: float, free_chlorine: float, ph: float | None, zero: float = DEFAULT_ORP_ZERO
) -> float | None:
    """How far an ORP reads from what a tested free chlorine stands for, in mV.

    None when the test cannot judge the probe: without chlorine the ORP falls
    much faster than the curve says, so with little of it a low reading is
    what is expected and only a high one can be told apart.
    """
    if free_chlorine < LOW_FREE_CHLORINE:
        expected = expected_orp(LOW_FREE_CHLORINE, ph, zero)
        if expected is None or orp <= expected:
            return None
        return orp - expected
    expected = expected_orp(free_chlorine, ph, zero)
    return None if expected is None else orp - expected


def zero_of(orp: float, ph: float | None, free_chlorine: float) -> float:
    """The ORP this pool would read with 1 ppm of hypochlorous acid, from a
    test of its free chlorine taken while the probes read."""
    ph = DEFAULT_PH if ph is None else ph
    hocl = free_chlorine * hocl_fraction(ph)
    low, high = ORP_ZERO_LIMITS
    return min(max(orp - ORP_SLOPE * math.log10(hocl), low), high)


@dataclass(frozen=True)
class ChlorineEstimate:
    """The free chlorine an ORP stands for, with how sure it is."""

    value: float
    low: float
    high: float
    source: str
    anchored_at: datetime | None = None  # the test the curve was placed by
    zero: float = DEFAULT_ORP_ZERO

    def verdict(self, minimum: float) -> str:
        """What its range says against the least free chlorine wanted."""
        if self.low >= minimum:
            return VERDICT_ENOUGH
        if self.high < minimum:
            return VERDICT_SHORT
        return VERDICT_MEASURE


class OrpCurve:
    """The ORP of this pool against its free chlorine, from its own tests."""

    def __init__(self) -> None:
        """Initialise."""
        # What a version before the anchor had learned, with no dates: used
        # only while no test places the curve.
        self.zero = DEFAULT_ORP_ZERO
        self.samples = 0
        # The zero of each test, one a day at most (the latest of the day).
        self.zeros: list[dict[str, Any]] = []
        # The first zero since the probe was last calibrated or changed.
        self.reference: dict[str, Any] | None = None
        self.drift_told = False

    @property
    def learned(self) -> bool:
        """Whether enough tests of an older version place the curve."""
        return self.samples >= CURVE_MIN_SAMPLES

    @property
    def anchored(self) -> bool:
        """Whether a test of this pool places the curve."""
        return bool(self.zeros)

    def as_dict(self) -> dict[str, Any]:
        """Serialise."""
        return {
            "zero": round(self.zero, 1),
            "samples": self.samples,
            "zeros": [dict(item) for item in self.zeros],
            "reference": dict(self.reference) if self.reference else None,
            "drift_told": self.drift_told,
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore."""
        if not data:
            return
        self.zero = float(data.get("zero") or DEFAULT_ORP_ZERO)
        self.samples = int(data.get("samples") or 0)
        self.zeros = [dict(item) for item in data.get("zeros") or []]
        reference = data.get("reference")
        self.reference = dict(reference) if reference else None
        self.drift_told = bool(data.get("drift_told"))

    def reset(self) -> None:
        """Forget what was learned."""
        self.zero = DEFAULT_ORP_ZERO
        self.samples = 0
        self.zeros = []
        self.reference = None
        self.drift_told = False

    def recalibrated(self) -> None:
        """The probe was calibrated or changed: its next test is the new
        reference, and the zeros of the probe as it was no longer count."""
        self.zeros = []
        self.reference = None
        self.drift_told = False
        self.zero = DEFAULT_ORP_ZERO
        self.samples = 0

    def add(
        self,
        orp: float,
        ph: float | None,
        free_chlorine: float,
        at: datetime | None = None,
        day: str | None = None,
    ) -> bool:
        """A test of the free chlorine taken while the probes read this.

        ``day`` is the local day of the test: two tests of the same day are
        one, the later of them.
        """
        if free_chlorine < CURVE_MIN_FREE_CHLORINE:
            return False
        zero = zero_of(orp, ph, free_chlorine)
        if at is None:
            # A test with no date: the average an older version kept.
            self.samples += 1
            self.zero += (zero - self.zero) / min(float(self.samples), CURVE_MEMORY)
            return True
        entry = {
            "at": at.isoformat(),
            "day": day or at.date().isoformat(),
            "zero": round(zero, 1),
            "free_chlorine": round(free_chlorine, 2),
        }
        self.zeros = [item for item in self.zeros if item["day"] != entry["day"]]
        self.zeros.append(entry)
        self.zeros.sort(key=lambda item: item["at"])
        del self.zeros[:-ZEROS_KEPT]
        if self.reference is None:
            self.reference = {"at": entry["at"], "zero": entry["zero"]}
        return True

    def last_at(self) -> datetime | None:
        """When the test that last placed the curve was taken."""
        if not self.zeros:
            return None
        return datetime.fromisoformat(self.zeros[-1]["at"])

    def days(self) -> int:
        """Days with a test that places the curve."""
        return len(self.zeros)

    def _in_use(
        self, now: datetime | None, anchor_age: timedelta
    ) -> list[dict[str, Any]]:
        """The zeros the curve is made of now: the last one alone while it
        is recent, the last few after that."""
        if not self.zeros:
            return []
        last = self.zeros[-1]
        if now is None or now - datetime.fromisoformat(last["at"]) < anchor_age:
            return [last]
        return self.zeros[-ANCHOR_ZEROS:]

    def zero_now(
        self, now: datetime | None = None, anchor_age: timedelta = DEFAULT_ANCHOR_AGE
    ) -> float:
        """The zero of the curve in use."""
        used = self._in_use(now, anchor_age)
        if used:
            return float(median(item["zero"] for item in used))
        return self.zero if self.learned else DEFAULT_ORP_ZERO

    def drift(
        self, now: datetime | None = None, anchor_age: timedelta = DEFAULT_ANCHOR_AGE
    ) -> float | None:
        """How far the curve has moved from its reference, in mV."""
        if self.reference is None or not self.zeros:
            return None
        return self.zero_now(now, anchor_age) - float(self.reference["zero"])

    def error(
        self,
        orp: float,
        ph: float | None,
        free_chlorine: float,
        now: datetime | None = None,
        anchor_age: timedelta = DEFAULT_ANCHOR_AGE,
    ) -> float | None:
        """How far an ORP reads from what a test of the free chlorine says."""
        return orp_error(orp, free_chlorine, ph, self.zero_now(now, anchor_age))

    def estimate(
        self,
        orp: float,
        ph: float | None,
        now: datetime | None = None,
        kit_doubt: float = 0.0,
        anchor_age: timedelta = DEFAULT_ANCHOR_AGE,
    ) -> ChlorineEstimate:
        """Free chlorine an ORP stands for, its range and which curve said it.

        The range of an anchored curve is the doubt of the kit that placed
        it (``kit_doubt``, in ppm of that test) and, once it is the median
        of several tests, how far their zeros are from each other.
        """
        used = self._in_use(now, anchor_age)
        if not used:
            zero = self.zero if self.learned else DEFAULT_ORP_ZERO
            value = estimate_free_chlorine(orp, ph, zero)
            source = SOURCE_ORP_LEARNED if self.learned else SOURCE_ORP_DEFAULT
            return ChlorineEstimate(value, value, value, source, None, zero)
        zero = float(median(item["zero"] for item in used))
        highest, lowest = zero, zero  # zeros: a high one reads little chlorine
        for item in used:
            tested = float(item.get("free_chlorine") or 0.0)
            shifts = [0.0]
            if kit_doubt > 0 and tested > 0:
                less = max(tested - kit_doubt, CURVE_MIN_FREE_CHLORINE)
                shifts = [
                    -ORP_SLOPE * math.log10(less / tested),
                    -ORP_SLOPE * math.log10((tested + kit_doubt) / tested),
                ]
            for shift in shifts:
                highest = max(highest, float(item["zero"]) + shift)
                lowest = min(lowest, float(item["zero"]) + shift)
        value = estimate_free_chlorine(orp, ph, zero)
        return ChlorineEstimate(
            value,
            min(estimate_free_chlorine(orp, ph, highest), value),
            max(estimate_free_chlorine(orp, ph, lowest), value),
            SOURCE_ORP_ANCHORED,
            datetime.fromisoformat(self.zeros[-1]["at"]),
            zero,
        )

    def free_chlorine_at(
        self,
        orp: float,
        ph: float | None,
        now: datetime | None = None,
        anchor_age: timedelta = DEFAULT_ANCHOR_AGE,
    ) -> float | None:
        """Free chlorine an ORP stands for by the tests of this pool, with
        no ceiling; None while no test places the curve."""
        if not self.zeros:
            return None
        ph = DEFAULT_PH if ph is None else ph
        zero = self.zero_now(now, anchor_age)
        return 10.0 ** ((orp - zero) / ORP_SLOPE) / hocl_fraction(ph)


@dataclass(frozen=True)
class ChlorineNeed:
    """What the pool is short of."""

    target: float  # ppm
    current: float  # ppm
    source: str
    rise: float  # ppm
    grams: float  # of available chlorine

    @property
    def estimated(self) -> bool:
        """Whether the free chlorine is a guess from the ORP."""
        return self.source in ESTIMATED_SOURCES


def chlorine_need(
    volume_m3: float,
    target: float,
    current: float,
    source: str,
    orp_low: bool = False,
) -> ChlorineNeed:
    """Rise of the free chlorine wanted and the available chlorine it takes.

    With the ORP below its range and the free chlorine only guessed from it,
    at least a small rise is asked for: the guess may be wrong, the ORP is not.
    """
    rise = max(target - current, 0.0)
    if orp_low and source in ESTIMATED_SOURCES:
        rise = max(rise, MIN_RISE)
    return ChlorineNeed(
        target=target,
        current=current,
        source=source,
        rise=rise,
        grams=rise * max(volume_m3, 0.0),
    )


def measure(amount: float, step: float = 10.0) -> float:
    """An amount rounded to what can be measured out (never to nothing)."""
    if amount <= 0:
        return 0.0
    return max(round(amount / step) * step, step)
