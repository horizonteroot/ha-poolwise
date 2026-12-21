"""What the pool costs, and the cheapest way of keeping the water well.

``CostManager`` reads the prices of the electricity (bought and paid for the
surplus) and of the products, counts what the pump and every dose cost, and
gives what the rest of PoolWise needs to choose the cheapest among the ways
that keep the water well: the cheapest hours for what the sun does not
cover, the cost of every alternative of a dose by hand, and whether an hour
more of filtration is worth the chlorine it saves.

Cost never lowers the quality: nothing here takes hours from what the water
needs, and without prices everything works as before and the cost sensors
have no value.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import (
    CAPACITY_KEYS,
    CAPACITY_UNIT_KEYS,
    CONF_COST_BALANCE,
    CONF_GRID_POWER_SENSOR,
    CONF_PH_INCREASER_TYPE,
    CONF_PRICE_BUY_FIXED,
    CONF_PRICE_BUY_SENSOR,
    CONF_PRICE_SELL_FIXED,
    CONF_PRICE_SELL_SENSOR,
    CONF_PUMP_NOMINAL_POWER,
    CONF_PUMP_POWER_SENSOR,
    COST_PRODUCTS,
    PRODUCT_ACID,
    PRODUCT_CHLORINE,
    PRODUCT_PRICE_SENSORS,
    PRODUCTS,
    SETTING_PACKAGE,
    SETTING_PRICE,
)
from .inputs import get_state, parse_float
from .model.calibration import increaser_liquid
from .model.cost import (
    BALANCE_KEPT_DAYS,
    BalanceChoice,
    BalanceDay,
    BalanceFit,
    Slot,
    Totals,
    amount_cost,
    cheapest_slots,
    choose_balance,
    fit_balance,
    hourly_prices,
    mean_price,
    split_energy,
    unit_price,
)
from .model.manual_products import MANUAL_TABLETS
from .model.pool import DaySample
from .model.products import UNIT_L, bottle_litres

PH_INCREASER = "ph_increaser"  # sold by the kilogram, or by the litre

if TYPE_CHECKING:
    from .coordinator import PoolWiseCoordinator

BUY = "buy"
SELL = "sell"
PRICE_SENSORS = {BUY: CONF_PRICE_BUY_SENSOR, SELL: CONF_PRICE_SELL_SENSOR}
PRICE_FIXED = {BUY: CONF_PRICE_BUY_FIXED, SELL: CONF_PRICE_SELL_FIXED}

# The longest gap between two looks at the pump that is still counted as
# running: past it (a restart, a stall) the energy in between is not guessed.
MAX_STEP = timedelta(minutes=10)
HISTORY_DAYS = 60
AVERAGE_DAYS = 30
# What the energy coordinator says when the load runs from the grid, or for
# a reason that tells nothing about the sun.
GRID_CAUSES = {"grid_fill", "run_request", "hold", "safety_stop", "manual"}
# A scale tells what left the bottle: less than this is the scale wavering.
SCALE_STEP_ML = 30.0
SOURCE_PRICES = "prices"
SOURCE_COORDINATOR = "energy_coordinator"


def _time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    parsed = dt_util.parse_datetime(value)
    return None if parsed is None else dt_util.as_utc(parsed)


class CostManager:
    """Prices, what was spent and the cheapest plan."""

    def __init__(self, hass: HomeAssistant, coordinator: PoolWiseCoordinator) -> None:
        """Initialise."""
        self._hass = hass
        self._coordinator = coordinator
        self._options = coordinator.options
        self.day: str | None = None  # local date the totals of today belong to
        self.today = Totals()
        self.month = Totals()
        self.year = Totals()
        self.history: list[dict[str, Any]] = []  # the days closed, newest last
        self.balance_days: list[BalanceDay] = []
        self.balance_choice: dict[str, Any] = {}  # of the filtration day
        self._fit: BalanceFit | None = None
        self._last_tick: datetime | None = None
        self._was_running = False
        self._scale: dict[str, float] = {}  # level last counted from, in mL
        self.split: dict[str, Any] = {}  # where the pump takes its energy now

    # --- persistence -------------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        """For the store."""
        return {
            "day": self.day,
            "today": self.today.as_dict(),
            "month": self.month.as_dict(),
            "year": self.year.as_dict(),
            "history": list(self.history),
            "balance_days": [day.as_dict() for day in self.balance_days],
            "balance_choice": dict(self.balance_choice),
            "scale": dict(self._scale),
        }

    def load(self, data: dict[str, Any] | None) -> None:
        """From the store."""
        data = data or {}
        self.day = data.get("day")
        self.today = Totals.from_dict(data.get("today"))
        self.month = Totals.from_dict(data.get("month"))
        self.year = Totals.from_dict(data.get("year"))
        self.history = list(data.get("history") or [])
        self.balance_days = [
            day
            for item in data.get("balance_days") or []
            if (day := BalanceDay.from_dict(item)) is not None
        ]
        self.balance_choice = dict(data.get("balance_choice") or {})
        self._scale = {str(k): float(v) for k, v in (data.get("scale") or {}).items()}
        self._fit = None

    # --- prices of the electricity -----------------------------------------
    def forecast(self, kind: str) -> dict[int, float]:
        """The price of every hour of today, when the sensor gives them."""
        entity_id = self._options.get(PRICE_SENSORS[kind])
        # The hours are in the attributes even while the sensor has no value.
        state = self._hass.states.get(entity_id) if entity_id else None
        return {} if state is None else hourly_prices(dict(state.attributes))

    def price(self, kind: str, now: datetime | None = None) -> float | None:
        """The price now, in currency per kWh; None while there is none.

        The sensor, else the hour of its forecast, else the fixed price.
        """
        entity_id = self._options.get(PRICE_SENSORS[kind])
        if entity_id:
            value = parse_float(get_state(self._hass, entity_id))
            if value is not None:
                return value
            hour = dt_util.as_local(now or dt_util.utcnow()).hour
            forecast = self.forecast(kind)
            if hour in forecast:
                return forecast[hour]
        fixed = self._options.get(PRICE_FIXED[kind])
        return None if fixed is None else float(fixed)

    @property
    def electricity_priced(self) -> bool:
        """Whether a price of the energy bought is known."""
        return self.price(BUY) is not None

    @property
    def currency(self) -> str:
        """The currency of Home Assistant."""
        return self._hass.config.currency

    # --- prices of the products --------------------------------------------
    def package_unit(self, product: str) -> str:
        """What a package of a product is measured in: L, kg or tablets."""
        coordinator = self._coordinator
        if product == PRODUCT_ACID:
            return "kg" if coordinator.acid_product.dry else "L"
        if product == PRODUCT_CHLORINE:
            return "kg" if coordinator.chlorine_product.dry else "L"
        if product == MANUAL_TABLETS:
            return "tablets"
        if product == PH_INCREASER:
            liquid = increaser_liquid(str(self._options[CONF_PH_INCREASER_TYPE]))
            return "L" if liquid else "kg"
        return "kg"

    def default_size(self, product: str) -> float | None:
        """The size of a package nobody has set: that of the bottle in use."""
        if product not in PRODUCTS:
            return None
        capacity = self._options.get(CAPACITY_KEYS[product])
        if not capacity:
            return None
        unit = str(self._options.get(CAPACITY_UNIT_KEYS[product]) or UNIT_L)
        if self.package_unit(product) == "kg":
            return float(capacity)
        return round(
            bottle_litres(float(capacity), unit, self._coordinator.density(product)),
            2,
        )

    def package_size(self, product: str) -> float | None:
        """The size of a package: litres, kilograms or tablets."""
        value = self._coordinator.live.get(SETTING_PACKAGE[product])
        return float(value) if value else self.default_size(product)

    def package_price(self, product: str) -> float | None:
        """The price of a package: the sensor of the user, else the number."""
        entity_id = self._options.get(PRODUCT_PRICE_SENSORS[product])
        if entity_id:
            return parse_float(get_state(self._hass, entity_id))
        value = self._coordinator.live.get(SETTING_PRICE[product])
        return None if value is None else float(value)

    def unit_price(self, product: str) -> float | None:
        """The price of a litre, a kilogram or a tablet of a product."""
        return unit_price(self.package_price(product), self.package_size(product))

    def of(self, product: str, amount: float | None) -> float | None:
        """What an amount of a product costs (mL, g or tablets); None: no price."""
        if amount is None:
            return None
        cost = amount_cost(
            float(amount), self.unit_price(product), self.package_unit(product)
        )
        return None if cost is None else round(cost, 2)

    def price_attributes(self, product: str) -> dict[str, Any]:
        """For the numbers of a product: the price of one unit."""
        unit = self.package_unit(product)
        price = self.unit_price(product)
        return {
            "unit_price": None if price is None else round(price, 4),
            "unit": unit,
            "price_source": (
                "sensor" if self._options.get(PRODUCT_PRICE_SENSORS[product]) else "own"
            ),
        }

    # --- what was spent ----------------------------------------------------
    def _periods(self) -> tuple[Totals, Totals, Totals]:
        return self.today, self.month, self.year

    def _roll(self, local: datetime) -> None:
        """Close the day, the month and the year when the date changes."""
        today = local.date().isoformat()
        if self.day is None:
            self.day = today
            return
        if self.day == today:
            return
        closed = date.fromisoformat(self.day)
        totals = self.today
        self.history.append(
            {
                "day": self.day,
                "total": round(totals.total, 4),
                "electricity": round(totals.electricity, 4),
                "product": round(totals.product, 4),
                "energy_kwh": round(totals.energy, 3),
                "solar_kwh": round(totals.solar_kwh, 3),
                "priced": totals.priced,
            }
        )
        del self.history[:-HISTORY_DAYS]
        self.today = Totals()
        if (closed.year, closed.month) != (local.year, local.month):
            self.month = Totals()
        if closed.year != local.year:
            self.year = Totals()
        self.day = today

    def _pump_power(self) -> float | None:
        """The power of the pump now, in W: the sensor, else the nominal one."""
        state = get_state(self._hass, self._options.get(CONF_PUMP_POWER_SENSOR))
        value = parse_float(state)
        if value is not None and state is not None:
            if state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) == UnitOfPower.KILO_WATT:
                value *= 1000.0
            return max(value, 0.0)
        nominal = self._options.get(CONF_PUMP_NOMINAL_POWER)
        return float(nominal) if nominal else None

    def _grid_power(self) -> float | None:
        """Power at the meter, in W: positive bought, negative exported."""
        state = get_state(self._hass, self._options.get(CONF_GRID_POWER_SENSOR))
        value = parse_float(state)
        if value is None or state is None:
            return None
        if state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) == UnitOfPower.KILO_WATT:
            value *= 1000.0
        return value

    def _solar_hint(self) -> bool | None:
        """What the energy coordinator says the pump runs on; None: nothing."""
        link = self._coordinator.link
        state = link.load_state
        if not link.managed or state is None or not state.get("on"):
            return None
        cause = state.get("cause")
        if not cause:
            return None
        return str(cause) not in GRID_CAUSES

    def evaluate(self, now: datetime) -> None:
        """Count the energy of the pump since the last look."""
        local = dt_util.as_local(now)
        self._roll(local)
        coordinator = self._coordinator
        running = coordinator.pump_running is True
        last, was = self._last_tick, self._was_running
        self._last_tick, self._was_running = now, running
        power = self._pump_power() if running else None
        if running and power:
            grid, hint = self._grid_power(), self._solar_hint()
            from_grid, from_sun = split_energy(power, grid, hint)
            self.split = {
                "pump_power": round(power, 1),
                "grid_power": None if grid is None else round(grid, 1),
                "from_grid": round(from_grid, 1),
                "from_solar": round(from_sun, 1),
                "basis": (
                    "grid_sensor"
                    if grid is not None
                    else ("energy_coordinator" if hint is not None else "none")
                ),
            }
        else:
            self.split = {}
            return
        if last is None or not was or now <= last or now - last > MAX_STEP:
            return
        hours = (now - last).total_seconds() / 3600.0
        buy, sell = self.price(BUY, now), self.price(SELL, now)
        for totals in self._periods():
            totals.add_energy(
                from_grid / 1000.0 * hours, from_sun / 1000.0 * hours, buy, sell
            )

    def on_dose(self, product: str, amount: float, *, weighed: bool = False) -> None:
        """A product went into the water: mL, g or tablets.

        With a scale under its bottle, what the scale saw leave is what
        counts (``weighed``), and the doses counted otherwise are left out.
        """
        if amount <= 0 or product not in COST_PRODUCTS:
            return
        if not weighed and product in self._scale:
            return
        cost = amount_cost(amount, self.unit_price(product), self.package_unit(product))
        for totals in self._periods():
            totals.add_product(product, amount, cost)
        self._coordinator.async_schedule_save()

    def on_scale(self, product: str, remaining_ml: float | None) -> None:
        """What the scale under a bottle reads: what left it since last time."""
        if remaining_ml is None:
            self._scale.pop(product, None)
            return
        level = self._scale.get(product)
        if level is None or remaining_ml > level + SCALE_STEP_ML:
            self._scale[product] = remaining_ml  # the first look, or a new bottle
            return
        if level - remaining_ml >= SCALE_STEP_ML:
            self._scale[product] = remaining_ml
            self.on_dose(product, level - remaining_ml, weighed=True)

    def daily_average(self) -> float | None:
        """Mean cost a day of the last 30 days closed that had prices."""
        days = [day for day in self.history[-AVERAGE_DAYS:] if day.get("priced")]
        if not days:
            return None
        return round(sum(float(day["total"]) for day in days) / len(days), 2)

    def value(self, period: str, part: str = "total") -> float | None:
        """A cost of today, the month or the year; None while nothing has a price."""
        totals: Totals = getattr(self, period)
        if not totals.priced:
            return None
        return round(float(getattr(totals, part)), 2)

    def energy_today(self) -> float | None:
        """Energy of the pump today, in kWh; None while its power is not known."""
        if self._pump_power() is None and self.today.energy <= 0:
            configured = self._options.get(CONF_PUMP_POWER_SENSOR) or self._options.get(
                CONF_PUMP_NOMINAL_POWER
            )
            if not configured:
                return None
        return round(self.today.energy, 3)

    def solar_share(self) -> float | None:
        """Share of the energy of today that came from the sun, in percent."""
        share = self.today.solar_share
        return None if share is None else round(share, 1)

    def attributes(self, period: str = "today") -> dict[str, Any]:
        """The breakdown of a period."""
        totals: Totals = getattr(self, period)
        priced = totals.priced
        return {
            "electricity": round(totals.electricity, 2) if priced else None,
            "electricity_grid": round(totals.grid_cost, 2) if priced else None,
            "electricity_solar": round(totals.solar_cost, 2) if priced else None,
            "product": round(totals.product, 2) if priced else None,
            "products": {k: round(v, 2) for k, v in sorted(totals.products.items())},
            "amounts": {k: round(v, 1) for k, v in sorted(totals.amounts.items())},
            "energy_kwh": round(totals.energy, 3),
            "grid_kwh": round(totals.grid_kwh, 3),
            "solar_kwh": round(totals.solar_kwh, 3),
            "solar_share": (
                None if totals.solar_share is None else round(totals.solar_share, 1)
            ),
            "currency": self.currency,
        }

    def today_attributes(self) -> dict[str, Any]:
        """Today, with the prices of now and where the pump takes its energy."""
        buy, sell = self.price(BUY), self.price(SELL)
        return {
            **self.attributes("today"),
            "buy_price": None if buy is None else round(buy, 5),
            "sell_price": None if sell is None else round(sell, 5),
            "month": self.value("month"),
            "daily_average": self.daily_average(),
            "now": dict(self.split),
            "unit_prices": {
                product: self.price_attributes(product)["unit_price"]
                for product in COST_PRODUCTS
            },
        }

    # --- the cheapest hours ------------------------------------------------
    def _hours_to_buy(self, now: datetime) -> tuple[float, float]:
        """Guaranteed hours still missing, and those the sun is expected to give."""
        coordinator = self._coordinator
        target = coordinator.target
        wanted = (
            target.guaranteed
            if coordinator.link.decision.guarantee_extra
            else target.base
        )
        missing = max(wanted - coordinator.filtered_hours, 0.0)
        solar = 0.0
        plan = coordinator.link.plan() if coordinator.link.managed else None
        for slot in (plan or {}).get("slots") or []:
            start, end = _time(slot.get("start")), _time(slot.get("end"))
            if slot.get("source") != "solar" or start is None or end is None:
                continue
            solar += max((end - max(start, now)).total_seconds(), 0.0) / 3600.0
        return missing, min(solar, missing)

    def _coordinator_slots(self, now: datetime) -> list[Slot] | None:
        """The grid hours the energy coordinator plans, with their prices."""
        link = self._coordinator.link
        plan = link.plan() if link.managed else None
        if plan is None:
            return None
        prices = self.forecast(BUY)
        fallback = self.price(BUY, now)
        slots: list[Slot] = []
        for slot in plan.get("slots") or []:
            start, end = _time(slot.get("start")), _time(slot.get("end"))
            if slot.get("source") != "grid" or start is None or end is None:
                continue
            if end <= now:
                continue
            local = dt_util.as_local(start)
            price = (
                prices.get(local.hour)
                if local.date() == dt_util.as_local(now).date()
                else None
            )
            if price is None:
                price = fallback
            slots.append(Slot(start, end, price if price is not None else 0.0))
        return slots

    def plan(self, now: datetime | None = None) -> dict[str, Any]:
        """Where the hours the sun does not cover go: the cheapest ones.

        While an energy coordinator runs the pump the plan is its own (it
        buys the hours missing in the cheapest hours before the deadline);
        without it PoolWise works the cheapest hours out from the prices of
        the day, for whoever switches the pump.
        """
        now = now or dt_util.utcnow()
        coordinator = self._coordinator
        missing, solar = self._hours_to_buy(now)
        to_buy = max(missing - solar, 0.0)
        deadline = coordinator.deadline
        prices = self.forecast(BUY)
        source: str | None = None
        slots: list[Slot] = []
        theirs = self._coordinator_slots(now)
        if theirs is not None:
            source, slots = SOURCE_COORDINATOR, theirs
        elif prices and deadline is not None and to_buy > 0:
            local = dt_util.as_local(now)
            found = cheapest_slots(prices, local, dt_util.as_local(deadline), to_buy)
            slots = [
                Slot(dt_util.as_utc(s.start), dt_util.as_utc(s.end), s.price)
                for s in found
            ]
            source = SOURCE_PRICES
        elif prices:
            source = SOURCE_PRICES
        mean = mean_price(slots) if prices or self.price(BUY, now) is not None else None
        return {
            "source": source,
            "hours_missing": round(missing, 2),
            "hours_solar_expected": round(solar, 2),
            "hours_to_buy": round(to_buy, 2),
            "deadline": None if deadline is None else deadline.isoformat(),
            "slots": [slot.as_dict() for slot in slots],
            "mean_price": None if mean is None else round(mean, 5),
            "cheap_now": any(slot.start <= now < slot.end for slot in slots),
            "next_start": min(
                (slot.start for slot in slots if slot.end > now), default=None
            ),
            "prices": {f"{hour:02d}": prices[hour] for hour in sorted(prices)},
        }

    def cheap_hour(self, now: datetime | None = None) -> bool | None:
        """Whether now is one of the cheapest hours planned; None: no prices."""
        plan = self.plan(now)
        if plan["source"] is None:
            return None
        return bool(plan["cheap_now"])

    def cheaper_soon(self, now: datetime, within: timedelta) -> bool:
        """Whether an hour clearly cheaper than this one comes within a while.

        For a run of the pump that can wait a little: a tenth cheaper or
        more, in the prices of today.
        """
        prices = self.forecast(BUY)
        local = dt_util.as_local(now)
        current = prices.get(local.hour)
        if current is None:
            return False
        last = dt_util.as_local(now + within)
        hours = [
            hour
            for hour in prices
            if local.hour < hour <= (last.hour if last.date() == local.date() else 23)
        ]
        return any(prices[hour] <= current * 0.9 for hour in hours)

    def describe(self, now: datetime) -> list[str]:
        """Sentences for the explanation: why the hours go where they go."""
        from .messages import number, text  # avoids a cycle at import time

        hass = self._hass
        plan = self.plan(now)
        if plan["source"] is None or not plan["slots"]:
            return []

        def clock(value: str) -> str:
            return dt_util.as_local(datetime.fromisoformat(value)).strftime("%H:%M")

        periods = ", ".join(
            f"{clock(slot['start'])}-{clock(slot['end'])}" for slot in plan["slots"][:4]
        )
        hours = sum(
            (
                datetime.fromisoformat(s["end"]) - datetime.fromisoformat(s["start"])
            ).total_seconds()
            / 3600.0
            for s in plan["slots"]
        )
        key = (
            "explain_cheap_hours_coordinator"
            if plan["source"] == SOURCE_COORDINATOR
            else "explain_cheap_hours"
        )
        if plan["mean_price"] is None or not plan["prices"]:
            key += "_unpriced"
        return [
            text(
                hass,
                key,
                hours=number(hass, hours),
                periods=periods,
                price=number(hass, plan["mean_price"] or 0.0, 3),
                currency=self.currency,
            )
        ]

    # --- hours of filtration against chlorine ------------------------------
    def on_day_closed(self, sample: DaySample) -> None:
        """A filtration day ended: keep what it says about hours and chlorine."""
        if (
            sample.pump_hours is None
            or sample.water is None
            or sample.uv is None
            or sample.external_chlorine
            or sample.trouble
            or sample.away
            or not sample.orp_trusted
        ):
            return
        self.balance_days = [d for d in self.balance_days if d.day != sample.day]
        self.balance_days.append(
            BalanceDay(
                sample.day,
                float(sample.pump_hours),
                float(sample.chlorine_ml),
                float(sample.water),
                float(sample.uv),
            )
        )
        del self.balance_days[:-BALANCE_KEPT_DAYS]
        self._fit = None

    @property
    def fit(self) -> BalanceFit:
        """What the days kept say."""
        if self._fit is None:
            self._fit = fit_balance(self.balance_days)
        return self._fit

    def _marginal_price(self, now: datetime) -> float | None:
        """What an hour more of the pump would be bought at: the cheapest one."""
        prices = self.forecast(BUY)
        if prices:
            return min(prices.values())
        return self.price(BUY, now)

    def extra_hours(
        self, now: datetime, day: date, planned: float, maximum: float
    ) -> float:
        """Hours added today because they cost less than the chlorine they save.

        Decided once a filtration day, from what has been learned and the
        prices of that moment; 0 while there is not enough to decide.
        """
        if not self._options.get(CONF_COST_BALANCE):
            self.balance_choice = {}
            return 0.0
        iso = day.isoformat()
        if self.balance_choice.get("day") == iso:
            return float(self.balance_choice.get("extra_hours") or 0.0)
        power = self._pump_power() or self._nominal_power()
        choice = choose_balance(
            self.fit,
            planned=planned,
            maximum=maximum,
            pump_kw=None if power is None else power / 1000.0,
            energy_price=self._marginal_price(now),
            chlorine_per_litre=self.unit_price(PRODUCT_CHLORINE),
        )
        self.balance_choice = {"day": iso, "planned": planned, **choice.as_dict()}
        return choice.extra_hours

    def _nominal_power(self) -> float | None:
        """The power the pump usually takes: the normalised one, else nominal."""
        monitor = getattr(self._coordinator.care, "monitor", None)
        baseline = getattr(monitor, "baseline", None)
        if isinstance(baseline, (int, float)) and baseline > 0:
            return float(baseline)
        nominal = self._options.get(CONF_PUMP_NOMINAL_POWER)
        return float(nominal) if nominal else None

    def balance_attributes(self) -> dict[str, Any]:
        """What has been learned about hours and chlorine, and what was chosen."""
        choice = self.balance_choice or BalanceChoice(reason=self.fit.reason).as_dict()
        return {
            **self.fit.as_dict(),
            "enabled": bool(self._options.get(CONF_COST_BALANCE)),
            "extra_hours": choice.get("extra_hours", 0.0),
            "hour_cost": choice.get("hour_cost"),
            "chlorine_saved_cost": choice.get("chlorine_saved_cost"),
            "choice": choice.get("reason"),
        }

    # --- diagnostics -------------------------------------------------------
    def diagnostics(self) -> dict[str, Any]:
        """Everything, for the diagnostics."""
        now = dt_util.utcnow()
        return {
            "prices": {
                kind: {
                    "sensor": self._options.get(PRICE_SENSORS[kind]),
                    "fixed": self._options.get(PRICE_FIXED[kind]),
                    "now": self.price(kind, now),
                    "forecast_hours": len(self.forecast(kind)),
                }
                for kind in (BUY, SELL)
            },
            "products": {
                product: {
                    "package_price": self.package_price(product),
                    "package_size": self.package_size(product),
                    **self.price_attributes(product),
                }
                for product in COST_PRODUCTS
            },
            "today": self.today_attributes(),
            "month": self.attributes("month"),
            "year": self.attributes("year"),
            "history": list(self.history),
            "plan": {
                **self.plan(now),
                "next_start": None,
            },
            "balance": {
                **self.balance_attributes(),
                "days_kept": [day.as_dict() for day in self.balance_days[-30:]],
            },
        }


__all__ = ["BUY", "SELL", "CostManager"]
