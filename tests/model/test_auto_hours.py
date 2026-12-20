"""Automatic hours: weather factor, quality adjustment, limits, manual mode."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from custom_components.poolwise.environment import outlook, trim_forecast
from custom_components.poolwise.model.auto_hours import (
    BASIS_IRRADIATION,
    BASIS_UV,
    DURATION_DAYS,
    DURATION_TODAY,
    DURATION_UNTIL_CHANGED,
    LEVEL_HIGH,
    LEVEL_LOW,
    LEVEL_MEDIUM,
    LIMIT_MAXIMUM,
    LIMIT_MINIMUM,
    LIMIT_TURNOVER,
    LIMIT_WINTER,
    DayWeather,
    QualityInputs,
    QualitySettings,
    WeatherLearning,
    WeatherSettings,
    automatic_hours,
    forced_days,
    quality_adjustment,
    weather_factor,
)
from custom_components.poolwise.model.filtration import (
    REASON_AUTOMATIC,
    REASON_CHEMISTRY,
    REASON_MANUAL,
    DailyTarget,
    FiltrationSettings,
)

WEATHER = WeatherSettings()
QUALITY = QualitySettings()
SETTINGS = FiltrationSettings()
DAY = date(2026, 7, 1)


class TestWeatherFactor:
    """More sun and more heat, more hours; a dull day takes none away."""

    @pytest.mark.parametrize(
        ("uv", "factor"),
        [(0.0, 1.0), (3.0, 1.0), (5.5, 1.15), (8.0, 1.30), (11.0, 1.30)],
    )
    def test_uv_index(self, uv: float, factor: float) -> None:
        result = weather_factor(DayWeather(uv_max=uv), WEATHER)
        assert result.factor == pytest.approx(factor)
        assert result.basis == BASIS_UV
        assert result.air == 0

    @pytest.mark.parametrize(
        ("irradiation", "factor"),
        [(2.0, 1.0), (4.0, 1.0), (5.5, 1.15), (7.0, 1.30), (8.6, 1.30)],
    )
    def test_irradiation_of_the_day(self, irradiation: float, factor: float) -> None:
        result = weather_factor(DayWeather(irradiation=irradiation), WEATHER)
        assert result.factor == pytest.approx(factor)
        assert result.basis == BASIS_IRRADIATION

    def test_the_irradiation_goes_before_the_uv_index(self) -> None:
        weather = DayWeather(irradiation=4.0, uv_max=9.0)
        assert weather_factor(weather, WEATHER).factor == 1.0
        # An irradiation that is only an estimate comes after a real UV index.
        estimated = weather_factor(weather, WEATHER, prefer_uv=True)
        assert estimated.basis == BASIS_UV
        assert estimated.factor == pytest.approx(1.30)

    def test_a_short_peak_of_uv_counts_less_than_a_clear_day(self) -> None:
        clear = weather_factor(DayWeather(uv_max=8.0, uv_mean=4.5), WEATHER)
        peak = weather_factor(DayWeather(uv_max=8.0, uv_mean=1.5), WEATHER)
        assert clear.factor == pytest.approx(1.30)
        assert peak.factor == pytest.approx(1.15)

    @pytest.mark.parametrize(
        ("air", "increase"), [(25.0, 0.0), (28.0, 0.0), (31.0, 0.06), (38.0, 0.10)]
    )
    def test_air_temperature_over_the_threshold(
        self, air: float, increase: float
    ) -> None:
        result = weather_factor(DayWeather(air_max=air), WEATHER)
        assert result.air == pytest.approx(increase)
        assert result.factor == pytest.approx(1.0 + increase)
        assert result.basis is None

    def test_a_warm_night_counts_as_a_hotter_day(self) -> None:
        cool_night = weather_factor(DayWeather(air_max=32.0, air_mean=24.0), WEATHER)
        warm_night = weather_factor(DayWeather(air_max=32.0, air_mean=30.0), WEATHER)
        assert cool_night.air < warm_night.air

    def test_sun_and_heat_add_up(self) -> None:
        result = weather_factor(DayWeather(uv_max=9.0, air_max=34.0), WEATHER)
        assert result.radiation == pytest.approx(0.30)
        assert result.air == pytest.approx(0.10)
        assert result.factor == pytest.approx(1.40)
        assert result.level == LEVEL_HIGH

    def test_no_data_is_no_adjustment(self) -> None:
        weather = DayWeather()
        assert not weather.available
        result = weather_factor(weather, WEATHER, learned={LEVEL_LOW: 0.2})
        assert result.factor == 1.0
        assert result.basis is None
        assert result.level == LEVEL_LOW

    def test_configurable_coefficients(self) -> None:
        settings = WeatherSettings(uv_low=5.0, uv_high=10.0, max_increase=0.5)
        assert weather_factor(DayWeather(uv_max=5.0), settings).factor == 1.0
        assert weather_factor(DayWeather(uv_max=10.0), settings).factor == 1.5
        off = WeatherSettings(max_increase=0.0, air_increase=0.0)
        assert weather_factor(DayWeather(uv_max=11.0, air_max=40.0), off).factor == 1.0

    def test_what_the_model_learned_moves_the_factor(self) -> None:
        weather = DayWeather(uv_max=6.0)  # +18 %: a medium day
        learned = {LEVEL_MEDIUM: 0.10, LEVEL_HIGH: -0.10}
        result = weather_factor(weather, WEATHER, learned=learned)
        assert result.level == LEVEL_MEDIUM
        assert result.learned == pytest.approx(0.10)
        assert result.factor == pytest.approx(1.28)
        # Never under 1, whatever was learned.
        low = weather_factor(DayWeather(uv_max=2.0), WEATHER, {LEVEL_LOW: -0.10})
        assert low.factor == 1.0


class TestWeatherLearning:
    def test_an_unstable_day_at_its_hours_asks_for_more(self) -> None:
        learning = WeatherLearning()
        assert learning.learn(LEVEL_HIGH, stable=False, at_proposal=True)
        assert learning.deltas[LEVEL_HIGH] == pytest.approx(0.05)
        # With more hours than asked for it proves nothing.
        learning.learn(LEVEL_HIGH, stable=False, at_proposal=False)
        assert learning.deltas[LEVEL_HIGH] == pytest.approx(0.05)

    def test_stable_days_in_a_row_allow_a_little_less(self) -> None:
        learning = WeatherLearning()
        for _ in range(2):
            learning.learn(LEVEL_MEDIUM, stable=True, at_proposal=True)
        assert learning.deltas[LEVEL_MEDIUM] == 0
        learning.learn(LEVEL_MEDIUM, stable=True, at_proposal=True)
        assert learning.deltas[LEVEL_MEDIUM] == pytest.approx(-0.025)

    def test_within_limits_and_restored(self) -> None:
        learning = WeatherLearning()
        for _ in range(20):
            learning.learn(LEVEL_HIGH, stable=False, at_proposal=True)
        assert learning.deltas[LEVEL_HIGH] == pytest.approx(0.20)
        assert not learning.learn(LEVEL_HIGH, stable=None, at_proposal=True)
        restored = WeatherLearning()
        restored.load(learning.as_dict())
        assert restored == learning
        restored.reset()
        assert restored.deltas == {}


class TestQuality:
    def test_nothing_to_say(self) -> None:
        result = quality_adjustment(QualityInputs(in_range=True), QUALITY)
        assert result.hours == 0
        assert result.reasons == ()

    @pytest.mark.parametrize(
        ("inputs", "hours", "reasons"),
        [
            (QualityInputs(orp_low=True), 1.0, ("orp_low",)),
            (QualityInputs(orp_falling=True), 0.5, ("orp_falling",)),
            # Low and falling is one problem, not two.
            (QualityInputs(orp_low=True, orp_falling=True), 1.0, ("orp_low",)),
            (QualityInputs(ph_out=True), 0.5, ("ph_out_of_range",)),
            (QualityInputs(bather_hours=0.1), 0.0, ()),
            (QualityInputs(bather_hours=1.0), 0.5, ("bathers",)),
            (QualityInputs(bather_hours=3.0), 1.0, ("bathers",)),
            (QualityInputs(rain=True), 1.0, ("rain",)),
            (QualityInputs(cya_high=True), 0.5, ("cyanuric_acid_high",)),
            (
                QualityInputs(orp_falling=True, ph_out=True),
                1.0,
                ("orp_falling", "ph_out_of_range"),
            ),
        ],
    )
    def test_what_adds_hours(
        self, inputs: QualityInputs, hours: float, reasons: tuple[str, ...]
    ) -> None:
        result = quality_adjustment(inputs, QUALITY)
        assert result.hours == hours
        assert result.reasons == reasons

    def test_the_sum_is_capped(self) -> None:
        inputs = QualityInputs(
            orp_low=True, ph_out=True, bather_hours=3.0, rain=True, cya_high=True
        )
        assert quality_adjustment(inputs, QUALITY).hours == 2.0
        none = QualitySettings(max_extra=0.0)
        assert quality_adjustment(inputs, none).hours == 0.0

    def test_stable_days_take_hours_away_up_to_the_cap(self) -> None:
        def reduction(days: int, **settings: float) -> float:
            inputs = QualityInputs(stable_days=days, in_range=True)
            return quality_adjustment(inputs, QualitySettings(**settings)).hours

        assert reduction(2) == 0
        assert reduction(3) == -0.5
        assert reduction(6) == -1.0
        assert reduction(30) == -1.0  # the cap, 1 h by default
        assert reduction(30, max_reduction=2.0) == -2.0
        assert reduction(30, max_reduction=0.0) == 0
        result = quality_adjustment(
            QualityInputs(stable_days=3, in_range=True), QUALITY
        )
        assert result.reasons == ("stable",)

    def test_nothing_is_taken_away_from_water_that_asks_for_more(self) -> None:
        out_of_range = QualityInputs(stable_days=10, in_range=False)
        assert quality_adjustment(out_of_range, QUALITY).hours == 0
        bathers = QualityInputs(stable_days=10, in_range=True, bather_hours=1.0)
        assert quality_adjustment(bathers, QUALITY).hours == 0.5


class TestLimits:
    def test_base_times_factor_plus_quality(self) -> None:
        result = automatic_hours(8.0, 1.3, 0.5, min_hours=2.0, max_hours=12.0)
        assert result.hours == 11.0  # 10.9 to the half hour
        assert result.raw == pytest.approx(10.9)
        assert result.limit is None

    def test_between_the_minimum_and_the_maximum(self) -> None:
        high = automatic_hours(11.0, 1.4, 2.0, min_hours=2.0, max_hours=12.0)
        assert (high.hours, high.limit) == (12.0, LIMIT_MAXIMUM)
        low = automatic_hours(3.0, 1.0, -1.0, min_hours=3.0, max_hours=12.0)
        assert (low.hours, low.limit) == (3.0, LIMIT_MINIMUM)

    def test_never_under_one_turnover(self) -> None:
        result = automatic_hours(
            6.0, 1.0, -1.0, min_hours=2.0, max_hours=12.0, floor=5.6
        )
        assert (result.hours, result.limit) == (6.0, LIMIT_TURNOVER)

    def test_never_under_the_winter_hours(self) -> None:
        # Winter: the winter hours are the base and the lower limit, even
        # when the minimum hours of the summer rule are higher.
        result = automatic_hours(
            2.0, 1.0, -1.0, min_hours=4.0, max_hours=12.0, winter_hours=2.0
        )
        assert (result.hours, result.limit) == (2.0, LIMIT_WINTER)
        sunny = automatic_hours(
            2.0, 1.3, 0.0, min_hours=2.0, max_hours=12.0, winter_hours=2.0
        )
        assert sunny.hours == 2.5


class TestDailyTarget:
    """The hours of the automatic and manual modes in the target of the day."""

    def _automatic(self, planned: float) -> DailyTarget:
        target = DailyTarget()
        target.freeze(DAY, 26.0, False, SETTINGS, planned=planned)
        return target

    def test_the_day_starts_with_the_automatic_hours(self) -> None:
        target = self._automatic(7.5)
        assert target.automatic
        assert target.guaranteed == 7.5
        assert target.maximum == 9.5
        assert target.reason == REASON_AUTOMATIC

    def test_away_and_no_temperature_keep_their_own_rules(self) -> None:
        target = DailyTarget()
        target.freeze(DAY, 26.0, True, SETTINGS, planned=7.5)
        assert not target.automatic
        assert target.guaranteed == SETTINGS.away_hours
        target.freeze(DAY, None, False, SETTINGS, planned=None)
        assert target.guaranteed == SETTINGS.fallback_hours

    def test_a_rise_that_fits_before_the_deadline_is_guaranteed(self) -> None:
        target = self._automatic(6.0)
        # 3 h done, 5 h to the deadline: 7.5 h can still be reached.
        assert target.replan(7.5, SETTINGS, filtered=3.0, hours_left=5.0)
        assert target.guaranteed == 7.5
        assert target.pending == 0
        assert target.maximum == 9.5

    def test_a_rise_that_does_not_fit_only_raises_the_maximum(self) -> None:
        target = self._automatic(6.0)
        # 5 h done and 1 h left: only 5.5 h are reachable, less than the
        # 6 h already guaranteed. Nothing more can be promised.
        assert not target.replan(8.0, SETTINGS, filtered=5.0, hours_left=1.0)
        assert target.guaranteed == 6.0
        assert target.pending == 2.0
        assert target.maximum == 10.0

    def test_a_rise_that_fits_in_part(self) -> None:
        target = self._automatic(6.0)
        # 5 h done, 2.3 h left: 7 h are reachable with the margin.
        assert target.replan(8.0, SETTINGS, filtered=5.0, hours_left=2.3)
        assert target.guaranteed == 7.0
        assert target.pending == 1.0
        assert target.maximum == 10.0

    def test_after_the_deadline_nothing_more_is_guaranteed(self) -> None:
        target = self._automatic(6.0)
        assert not target.replan(8.0, SETTINGS, filtered=6.0, hours_left=-0.5)
        assert target.guaranteed == 6.0
        assert target.maximum == 10.0

    def test_what_was_guaranteed_is_not_taken_back(self) -> None:
        target = self._automatic(6.0)
        target.replan(7.5, SETTINGS, filtered=1.0, hours_left=8.0)
        # The afternoon turns out cloudy: 6.5 h would do now.
        assert not target.replan(6.5, SETTINGS, filtered=4.0, hours_left=3.0)
        assert target.guaranteed == 7.5
        assert target.maximum == 9.5

    def test_only_what_was_not_planned_goes_down(self) -> None:
        target = self._automatic(6.0)
        target.replan(8.0, SETTINGS, filtered=5.0, hours_left=1.0)
        assert target.pending == 2.0
        target.replan(6.5, SETTINGS, filtered=5.2, hours_left=0.8)
        assert target.guaranteed == 6.0
        assert target.pending == 0.5
        assert target.maximum == 8.5

    def test_the_basic_rule_is_not_replanned(self) -> None:
        target = DailyTarget()
        target.freeze(DAY, 20.0, False, SETTINGS)
        assert not target.replan(12.0, SETTINGS, filtered=0.0, hours_left=9.0)
        assert target.guaranteed == 10.0

    def test_forced_hours_replace_the_guaranteed_ones(self) -> None:
        target = self._automatic(9.0)
        target.force(DAY, 4.0, SETTINGS, extras=True)
        assert target.manual
        assert not target.automatic
        assert target.guaranteed == 4.0
        assert target.maximum == 4.0 + SETTINGS.solar_extra_hours
        assert target.reason == REASON_MANUAL
        target.force(DAY, 0.0, SETTINGS, extras=True)
        assert (target.guaranteed, target.maximum) == (0.0, 2.0)

    def test_urgent_chemistry_adds_over_the_forced_hours(self) -> None:
        target = DailyTarget()
        target.force(DAY, 4.0, SETTINGS, extras=True)
        assert target.request_chemistry(1.0, SETTINGS, filtered=1.0, hours_left=8.0)
        assert target.guaranteed == 5.0
        assert target.reason == REASON_CHEMISTRY
        # Forcing the same hours again keeps what the chemistry added today.
        target.force(DAY, 4.0, SETTINGS, extras=True)
        assert target.guaranteed == 5.0

    def test_without_extras_the_forced_hours_stand_alone(self) -> None:
        target = DailyTarget()
        target.force(DAY, 4.0, SETTINGS, extras=True)
        target.request_chemistry(1.0, SETTINGS, filtered=1.0, hours_left=8.0)
        target.force(DAY, 4.0, SETTINGS, extras=False)
        assert target.guaranteed == 4.0
        assert target.maximum == 6.0
        assert target.chemistry_extra == 0

    def test_saved_and_restored(self) -> None:
        target = self._automatic(6.0)
        target.replan(8.0, SETTINGS, filtered=5.0, hours_left=1.0)
        restored = DailyTarget.from_dict(target.as_dict())
        assert restored == target
        manual = DailyTarget()
        manual.force(DAY, 3.5, SETTINGS, extras=True)
        assert DailyTarget.from_dict(manual.as_dict()).manual


def test_how_long_the_forced_hours_last() -> None:
    assert forced_days(DURATION_UNTIL_CHANGED, 5) is None
    assert forced_days(DURATION_TODAY, 5) == 1
    assert forced_days(DURATION_DAYS, 5) == 5
    assert forced_days(DURATION_DAYS, 0) == 1


class TestOutlook:
    """What a forecast says about a stretch of time."""

    NOW = datetime(2026, 7, 1, 8, 0, tzinfo=UTC)

    def _hourly(self) -> list[dict]:
        return trim_forecast(
            [
                {
                    "datetime": (self.NOW + timedelta(hours=hour)).isoformat(),
                    "temperature": 20.0 + hour if hour < 10 else 18.0,
                    "uv_index": 9.0 if hour == 5 else 4.0,
                    "cloud_coverage": 0.0,
                }
                for hour in range(48)
            ],
            True,
        )

    def test_the_rest_of_the_day_from_an_hourly_forecast(self) -> None:
        end = self.NOW + timedelta(hours=16)
        result = outlook(self._hourly(), True, self.NOW, end, lambda at: 45.0)
        assert result["max_temperature"] == 29.0
        assert result["uv_max"] == 9.0
        # 16 hours of a sun held at 45 degrees, to tell the sum is right.
        assert result["irradiation"] == pytest.approx(16 * 0.716, rel=0.01)
        late = outlook(self._hourly(), True, self.NOW + timedelta(hours=6), end)
        assert late["uv_max"] == 4.0
        assert late["irradiation"] is None

    def test_tomorrow_from_a_daily_forecast(self) -> None:
        items = trim_forecast(
            [
                {"datetime": "2026-07-01T00:00:00+00:00", "temperature": 31.0},
                {
                    "datetime": "2026-07-02T00:00:00+00:00",
                    "temperature": 35.0,
                    "uv_index": 10.0,
                },
            ],
            False,
        )
        midnight = datetime(2026, 7, 2, 0, 0, tzinfo=UTC)
        today = outlook(items, False, self.NOW, midnight)
        assert today["max_temperature"] == 31.0
        assert today["uv_max"] is None
        tomorrow = outlook(items, False, midnight, midnight + timedelta(days=1))
        assert tomorrow["max_temperature"] == 35.0
        assert tomorrow["uv_max"] == 10.0

    def test_a_forecast_that_does_not_reach(self) -> None:
        start = self.NOW + timedelta(days=5)
        assert outlook(self._hourly(), True, start, start + timedelta(hours=3)) is None
        assert outlook([], True, self.NOW, self.NOW + timedelta(hours=3)) is None
