"""Sun, clouds and what they do to the water."""

from __future__ import annotations

import pytest

from custom_components.poolwise.model.solar import (
    clear_sky_irradiance,
    cloud_factor,
    estimated_irradiance,
    evaporation,
    lux_to_irradiance,
    solar_heating,
    surface_exchange,
)


def test_clear_sky_irradiance_of_haurwitz() -> None:
    assert clear_sky_irradiance(None) is None
    assert clear_sky_irradiance(-5) == 0.0
    assert clear_sky_irradiance(0) == 0.0
    # 1098 cos(z) exp(-0.057 / cos(z)).
    assert clear_sky_irradiance(90) == pytest.approx(1037, abs=1)
    assert clear_sky_irradiance(30) == pytest.approx(490, abs=2)
    assert clear_sky_irradiance(10) < clear_sky_irradiance(30)


def test_clouds_of_kasten_and_czeplak() -> None:
    assert cloud_factor(None) == 1.0
    assert cloud_factor(0) == 1.0
    assert cloud_factor(100) == pytest.approx(0.25)
    assert cloud_factor(50) == pytest.approx(1 - 0.75 * 0.5**3.4)
    assert cloud_factor(150) == pytest.approx(0.25)
    assert estimated_irradiance(90, 100) == pytest.approx(1037 * 0.25, abs=1)
    assert estimated_irradiance(None, 0) is None
    assert estimated_irradiance(-10, 50) == 0.0


def test_lux_to_irradiance() -> None:
    assert lux_to_irradiance(100000) == pytest.approx(794, abs=1)
    assert lux_to_irradiance(-3) == 0.0


def test_evaporation_grows_with_warm_water_and_dry_air() -> None:
    usual = evaporation(34.5, 26.0, 28.0, 50.0)
    assert 100 < usual < 400  # litres a day, a few millimetres of level
    assert evaporation(34.5, 30.0, 28.0, 50.0) > usual
    assert evaporation(34.5, 26.0, 28.0, 90.0) < usual
    assert evaporation(34.5, 26.0, 28.0, 50.0, wind=4.0) > usual
    # Cold water under warm damp air does not evaporate.
    assert evaporation(34.5, 10.0, 30.0, 95.0) == 0.0
    assert evaporation(0.0, 26.0, 28.0) == 0.0


def test_heat_of_the_sun_and_of_the_air() -> None:
    # 6 kWh/m2 on water 1.3 m deep: about 4 °C if all of it stayed.
    assert solar_heating(6.0, 1.3) == pytest.approx(3.97, abs=0.05)
    assert solar_heating(6.0, 0.0) == 0.0
    assert surface_exchange(5.0, 1.3) == pytest.approx(1.59, abs=0.05)
    assert surface_exchange(-5.0, 1.3) == -surface_exchange(5.0, 1.3)
    assert surface_exchange(5.0, 0.0) == 0.0
