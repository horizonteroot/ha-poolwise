"""What the pool costs: the energy of the pump and the products.

Pure Python. Cost never lowers the quality of the water: among the ways of
keeping the water well, the cheapest one is chosen.

- ``hourly_prices`` reads the prices of the day from the attributes of a
  price sensor (``price_00h`` … ``price_23h``).
- ``cheapest_slots`` places the hours still to be bought in the cheapest
  hours before a deadline.
- ``split_energy`` tells which part of the energy of the pump came from the
  grid and which from the solar surplus; ``energy_cost`` values the first at
  the buying price and the second at the price the surplus is paid at (what
  is no longer earned), not at zero.
- ``unit_price`` turns the price of a package into a price per litre,
  kilogram or tablet, and ``cheapest`` marks the cheapest alternative.
- ``Balance`` learns how much chlorine an hour more of filtration saves and
  says whether that hour is worth its energy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import math
import re
from typing import Any

PRICE_ATTRIBUTE = re.compile(r"^price_(\d{2})h$")

# Units the amounts of each product are counted in, and the unit of its
# package: millilitres against litres, grams against kilograms.
PER_PACKAGE_UNIT = {"L": 1000.0, "kg": 1000.0, "tablets": 1.0}

# The balance between hours and chlorine.
BALANCE_MIN_DAYS = 30  # days with data before anything is decided
BALANCE_KEPT_DAYS = 180
BALANCE_MIN_SPREAD = 0.75  # h: the hours must have varied this much
BALANCE_MIN_T = 2.0  # how clear the effect of the hours must be
BALANCE_MAX_EXTRA = 2.0  # h a day added at most
BALANCE_STEP = 0.5  # h
CONFIDENCE_NONE = "none"
CONFIDENCE_LOW = "low"
CONFIDENCE_HIGH = "high"


def hourly_prices(attributes: dict[str, Any]) -> dict[int, float]:
    """The price of every hour of the day a price sensor gives, by hour."""
    prices: dict[int, float] = {}
    for key, value in attributes.items():
        match = PRICE_ATTRIBUTE.match(str(key))
        if match is None:
            continue
        hour = int(match.group(1))
        try:
            price = float(value)
        except TypeError, ValueError:
            continue
        if 0 <= hour <= 23 and math.isfinite(price):
            prices[hour] = price
    return prices


@dataclass(frozen=True)
class Slot:
    """A period the pump is planned to run in, with its price."""

    start: datetime
    end: datetime
    price: float

    @property
    def hours(self) -> float:
        """How long it is."""
        return (self.end - self.start).total_seconds() / 3600.0

    def as_dict(self) -> dict[str, Any]:
        """For the attributes of a sensor."""
        return {
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "price": round(self.price, 5),
        }


def cheapest_slots(
    prices: dict[int, float],
    now: datetime,
    deadline: datetime,
    hours: float,
) -> list[Slot]:
    """The cheapest hours between now and the deadline for the hours missing.

    ``prices`` are those of the local day of ``now``, by hour; ``now`` and
    ``deadline`` are local times. Only hours with a known price are used, so
    past midnight nothing is planned. Whole hours are taken from the
    cheapest up, the hour under way only for what is left of it, and the
    most expensive one chosen only for the part still missing. Neighbouring
    hours come back joined, in order.
    """
    if hours <= 0 or deadline <= now:
        return []
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    candidates: list[tuple[float, datetime, datetime]] = []
    for hour, price in prices.items():
        start = day_start + timedelta(hours=hour)
        end = min(start + timedelta(hours=1), deadline)
        start = max(start, now)
        if end > start:
            candidates.append((price, start, end))
    candidates.sort(key=lambda item: (item[0], item[1]))
    chosen: list[Slot] = []
    missing = hours
    for price, start, end in candidates:
        if missing <= 1e-6:
            break
        length = (end - start).total_seconds() / 3600.0
        if length > missing:
            end = start + timedelta(hours=missing)
            length = missing
        chosen.append(Slot(start, end, price))
        missing -= length
    chosen.sort(key=lambda slot: slot.start)
    return joined(chosen)


def joined(slots: list[Slot]) -> list[Slot]:
    """Neighbouring slots as one, at the mean price of what they cover."""
    result: list[Slot] = []
    for slot in slots:
        if result and result[-1].end == slot.start:
            last = result[-1]
            total = last.hours + slot.hours
            price = (last.price * last.hours + slot.price * slot.hours) / total
            result[-1] = Slot(last.start, slot.end, price)
        else:
            result.append(slot)
    return result


def mean_price(slots: list[Slot]) -> float | None:
    """The mean price of a plan, by the time of each slot."""
    total = sum(slot.hours for slot in slots)
    if total <= 0:
        return None
    return sum(slot.price * slot.hours for slot in slots) / total


def split_energy(
    pump_w: float, grid_w: float | None, solar_hint: bool | None
) -> tuple[float, float]:
    """The power of the pump that comes from the grid and from the sun, in W.

    ``grid_w`` is the power at the meter (positive: bought, negative:
    exported), with the pump already in it. While something is exported the
    whole pump runs on the sun; while less than the pump is bought, the rest
    of the pump does. Without a meter ``solar_hint`` decides (what the energy
    coordinator says), and without it either everything is from the grid.
    """
    if pump_w <= 0:
        return 0.0, 0.0
    if grid_w is not None:
        bought = min(max(grid_w, 0.0), pump_w)
        return bought, pump_w - bought
    if solar_hint:
        return 0.0, pump_w
    return pump_w, 0.0


def energy_cost(
    grid_kwh: float, solar_kwh: float, buy: float | None, sell: float | None
) -> float | None:
    """The cost of some energy; None while what is needed has no price.

    The solar part is worth what its surplus would have been paid.
    """
    cost = 0.0
    if grid_kwh > 0:
        if buy is None:
            return None
        cost += grid_kwh * buy
    if solar_kwh > 0:
        if sell is None:
            return None
        cost += solar_kwh * sell
    return cost


def unit_price(package_price: float | None, package_size: float | None) -> float | None:
    """The price of a litre, a kilogram or a tablet; None while not known."""
    if package_price is None or package_size is None:
        return None
    if package_price < 0 or package_size <= 0:
        return None
    return package_price / package_size


def amount_cost(amount: float, unit: float | None, package_unit: str) -> float | None:
    """The cost of an amount (mL, g or tablets) at a price per L, kg or tablet."""
    if unit is None:
        return None
    return amount / PER_PACKAGE_UNIT[package_unit] * unit


def cheapest(costs: dict[str, float | None]) -> str | None:
    """The cheapest of several alternatives; None unless two can be compared."""
    known = {key: cost for key, cost in costs.items() if cost is not None}
    if len(known) < 2:
        return None
    return min(known, key=lambda key: known[key])


# --- hours of filtration against chlorine -----------------------------------


@dataclass(frozen=True)
class BalanceDay:
    """What a day says about the hours filtered and the chlorine it needed."""

    day: str
    hours: float
    chlorine_ml: float
    water: float
    uv: float

    def as_dict(self) -> dict[str, Any]:
        """For the store."""
        return {
            "day": self.day,
            "hours": round(self.hours, 2),
            "chlorine_ml": round(self.chlorine_ml, 1),
            "water": round(self.water, 1),
            "uv": round(self.uv, 2),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BalanceDay | None:
        """From the store; None for a record that cannot be read."""
        try:
            return cls(
                str(data["day"]),
                float(data["hours"]),
                float(data["chlorine_ml"]),
                float(data["water"]),
                float(data["uv"]),
            )
        except KeyError, TypeError, ValueError:
            return None


@dataclass(frozen=True)
class BalanceFit:
    """What the days say: chlorine an hour more of filtration saves."""

    days: int
    saved_ml_per_hour: float | None = None  # positive: an hour more saves chlorine
    t_value: float | None = None
    spread: float | None = None  # how much the hours varied (standard deviation)
    most_hours: float | None = None  # the most hours seen: nothing is told past it
    confidence: str = CONFIDENCE_NONE
    reason: str = "few_days"

    def as_dict(self) -> dict[str, Any]:
        """For the attributes of a sensor."""
        return {
            "days": self.days,
            "saved_ml_per_hour": (
                None
                if self.saved_ml_per_hour is None
                else round(self.saved_ml_per_hour, 1)
            ),
            "t_value": None if self.t_value is None else round(self.t_value, 2),
            "hours_spread": None if self.spread is None else round(self.spread, 2),
            "confidence": self.confidence,
            "reason": self.reason,
        }


def _solve(matrix: list[list[float]], vector: list[float]) -> list[float] | None:
    """Solve a small linear system by Gauss-Jordan; None when singular."""
    size = len(vector)
    rows = [[*matrix[i], vector[i]] for i in range(size)]
    for col in range(size):
        pivot = max(range(col, size), key=lambda r: abs(rows[r][col]))
        if abs(rows[pivot][col]) < 1e-9:
            return None
        rows[col], rows[pivot] = rows[pivot], rows[col]
        scale = rows[col][col]
        rows[col] = [value / scale for value in rows[col]]
        for other in range(size):
            if other != col and rows[other][col] != 0.0:
                factor = rows[other][col]
                rows[other] = [
                    a - factor * b for a, b in zip(rows[other], rows[col], strict=True)
                ]
    return [rows[i][size] for i in range(size)]


def _inverse(matrix: list[list[float]]) -> list[list[float]] | None:
    size = len(matrix)
    columns = []
    for col in range(size):
        unit = [1.0 if i == col else 0.0 for i in range(size)]
        solved = _solve(matrix, unit)
        if solved is None:
            return None
        columns.append(solved)
    return [[columns[c][r] for c in range(size)] for r in range(size)]


def fit_balance(days: list[BalanceDay]) -> BalanceFit:
    """Chlorine against hours, water temperature and UV, by least squares.

    The chlorine of a day is explained by the hours filtered that day, the
    water temperature and the UV index; the part of the hours is what an
    hour more saves. It is trusted only with enough days, hours that really
    varied and an effect that stands clear of the noise.
    """
    count = len(days)
    if count < BALANCE_MIN_DAYS:
        return BalanceFit(count)
    hours = [day.hours for day in days]
    mean = sum(hours) / count
    spread = math.sqrt(sum((h - mean) ** 2 for h in hours) / count)
    most = max(hours)
    if spread < BALANCE_MIN_SPREAD:
        return BalanceFit(count, spread=spread, most_hours=most, reason="same_hours")
    features = [[1.0, day.hours, day.water, day.uv] for day in days]
    target = [day.chlorine_ml for day in days]
    size = 4
    normal = [
        [sum(row[i] * row[j] for row in features) for j in range(size)]
        for i in range(size)
    ]
    moments = [
        sum(row[i] * y for row, y in zip(features, target, strict=True))
        for i in range(size)
    ]
    inverse = _inverse(normal)
    if inverse is None:
        return BalanceFit(count, spread=spread, most_hours=most, reason="no_fit")
    beta = [sum(inverse[i][j] * moments[j] for j in range(size)) for i in range(size)]
    residual = sum(
        (y - sum(b * x for b, x in zip(beta, row, strict=True))) ** 2
        for row, y in zip(features, target, strict=True)
    )
    freedom = count - size
    variance = residual / freedom if freedom > 0 else 0.0
    error = math.sqrt(max(variance * inverse[1][1], 0.0))
    slope = beta[1]
    t_value = abs(slope) / error if error > 1e-9 else (math.inf if slope else 0.0)
    saved = -slope
    if saved <= 0:
        return BalanceFit(
            count, saved, t_value, spread, most, CONFIDENCE_LOW, "no_saving"
        )
    if t_value < BALANCE_MIN_T:
        return BalanceFit(count, saved, t_value, spread, most, CONFIDENCE_LOW, "noisy")
    return BalanceFit(count, saved, t_value, spread, most, CONFIDENCE_HIGH, "learned")


@dataclass(frozen=True)
class BalanceChoice:
    """Whether more hours of filtration are cheaper than the chlorine they save."""

    extra_hours: float = 0.0
    hour_cost: float | None = None  # of an hour more of the pump
    chlorine_saved: float | None = None  # cost of the chlorine it saves
    reason: str = "no_data"

    def as_dict(self) -> dict[str, Any]:
        """For the attributes of a sensor."""
        return {
            "extra_hours": self.extra_hours,
            "hour_cost": None if self.hour_cost is None else round(self.hour_cost, 4),
            "chlorine_saved_cost": (
                None if self.chlorine_saved is None else round(self.chlorine_saved, 4)
            ),
            "reason": self.reason,
        }


def choose_balance(
    fit: BalanceFit,
    *,
    planned: float,
    maximum: float,
    pump_kw: float | None,
    energy_price: float | None,
    chlorine_per_litre: float | None,
) -> BalanceChoice:
    """More hours when they cost less than the chlorine they save.

    Hours are only ever added, never taken from what the quality asks for,
    and never past the maximum of the day nor past the most hours the days
    learned from had (nothing is known beyond them).
    """
    if fit.confidence != CONFIDENCE_HIGH or fit.saved_ml_per_hour is None:
        return BalanceChoice(reason=fit.reason)
    if pump_kw is None or energy_price is None or chlorine_per_litre is None:
        return BalanceChoice(reason="no_prices")
    hour_cost = pump_kw * energy_price
    saved = fit.saved_ml_per_hour / 1000.0 * chlorine_per_litre
    if saved <= hour_cost:
        return BalanceChoice(0.0, hour_cost, saved, "hours_dearer")
    room = min(maximum, fit.most_hours or planned) - planned
    extra = math.floor(min(room, BALANCE_MAX_EXTRA) / BALANCE_STEP) * BALANCE_STEP
    if extra <= 0:
        return BalanceChoice(0.0, hour_cost, saved, "no_room")
    return BalanceChoice(extra, hour_cost, saved, "hours_cheaper")


@dataclass
class Totals:
    """What a period cost, by part."""

    grid_kwh: float = 0.0
    solar_kwh: float = 0.0
    grid_cost: float = 0.0
    solar_cost: float = 0.0
    products: dict[str, float] = field(default_factory=dict)  # cost of each
    amounts: dict[str, float] = field(default_factory=dict)  # mL, g or tablets
    priced: bool = False  # something in it had a price

    @property
    def electricity(self) -> float:
        """The cost of the energy."""
        return self.grid_cost + self.solar_cost

    @property
    def product(self) -> float:
        """The cost of the products."""
        return sum(self.products.values())

    @property
    def total(self) -> float:
        """The whole cost."""
        return self.electricity + self.product

    @property
    def energy(self) -> float:
        """The energy of the pump, in kWh."""
        return self.grid_kwh + self.solar_kwh

    @property
    def solar_share(self) -> float | None:
        """The part of the energy that came from the sun, in percent."""
        if self.energy <= 0:
            return None
        return self.solar_kwh / self.energy * 100.0

    def add_energy(
        self, grid_kwh: float, solar_kwh: float, buy: float | None, sell: float | None
    ) -> None:
        """Count some energy of the pump, at the prices of its moment."""
        self.grid_kwh += grid_kwh
        self.solar_kwh += solar_kwh
        if grid_kwh > 0 and buy is not None:
            self.grid_cost += grid_kwh * buy
            self.priced = True
        if solar_kwh > 0 and sell is not None:
            self.solar_cost += solar_kwh * sell
            self.priced = True

    def add_product(self, product: str, amount: float, cost: float | None) -> None:
        """Count an amount of a product, with its cost when it has a price."""
        self.amounts[product] = self.amounts.get(product, 0.0) + amount
        if cost is not None:
            self.products[product] = self.products.get(product, 0.0) + cost
            self.priced = True

    def as_dict(self) -> dict[str, Any]:
        """For the store."""
        return {
            "grid_kwh": round(self.grid_kwh, 5),
            "solar_kwh": round(self.solar_kwh, 5),
            "grid_cost": round(self.grid_cost, 5),
            "solar_cost": round(self.solar_cost, 5),
            "products": {k: round(v, 5) for k, v in self.products.items()},
            "amounts": {k: round(v, 2) for k, v in self.amounts.items()},
            "priced": self.priced,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Totals:
        """From the store."""
        data = data or {}
        return cls(
            float(data.get("grid_kwh", 0.0)),
            float(data.get("solar_kwh", 0.0)),
            float(data.get("grid_cost", 0.0)),
            float(data.get("solar_cost", 0.0)),
            {str(k): float(v) for k, v in (data.get("products") or {}).items()},
            {str(k): float(v) for k, v in (data.get("amounts") or {}).items()},
            bool(data.get("priced", False)),
        )
