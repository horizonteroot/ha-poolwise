"""Sun and weather arithmetic: irradiance estimates and evaporation.

Pure functions, used when there is no irradiance sensor:

- ``clear_sky_irradiance``: global horizontal irradiance under a clear sky
  from the elevation of the sun (Haurwitz, 1945);
- ``cloud_factor``: what clouds leave of it (Kasten and Czeplak, 1980);
- ``lux_to_irradiance``: a rough conversion for sensors that report lux;
- ``evaporation``: water a pool surface loses to the air.
"""

from __future__ import annotations

import math

# Sunlight carries roughly 126 lux per W/m2 (it varies with the sky).
LUX_PER_WATT = 126.0


def clear_sky_irradiance(elevation: float | None) -> float | None:
    """Global horizontal irradiance under a clear sky, W/m2 (Haurwitz).

    ``elevation`` is the angle of the sun over the horizon in degrees.
    """
    if elevation is None:
        return None
    cos_zenith = math.sin(math.radians(elevation))
    if cos_zenith <= 0.0:
        return 0.0
    return 1098.0 * cos_zenith * math.exp(-0.057 / cos_zenith)


def cloud_factor(cloud_coverage: float | None) -> float:
    """Share of the clear-sky irradiance that gets through the clouds.

    ``cloud_coverage`` is in percent (Kasten and Czeplak: 1 - 0.75 (N/8)^3.4).
    """
    if cloud_coverage is None:
        return 1.0
    cover = min(max(cloud_coverage, 0.0), 100.0) / 100.0
    return 1.0 - 0.75 * cover**3.4


def estimated_irradiance(
    elevation: float | None, cloud_coverage: float | None
) -> float | None:
    """Irradiance estimated from the sun and the clouds, W/m2."""
    clear = clear_sky_irradiance(elevation)
    if clear is None:
        return None
    return clear * cloud_factor(cloud_coverage)


def lux_to_irradiance(lux: float) -> float:
    """Approximate irradiance of sunlight from an illuminance in lux."""
    return max(lux, 0.0) / LUX_PER_WATT


def saturation_pressure(temperature: float) -> float:
    """Saturation vapour pressure of water, kPa (Magnus-Tetens)."""
    return 0.6108 * math.exp(17.27 * temperature / (temperature + 237.3))


def evaporation(
    surface: float,
    water: float,
    air: float,
    humidity: float | None = None,
    wind: float | None = None,
) -> float:
    """Water a pool loses by evaporation, litres per day.

    The classic pool formula (Carrier / ASHRAE): the rate grows with the
    difference between the vapour pressure at the water surface and that of
    the air, and with the wind over it. ``humidity`` is in percent (60 when
    not known) and ``wind`` in m/s at the surface (a light 1 m/s by default).
    """
    relative = 60.0 if humidity is None else min(max(humidity, 0.0), 100.0)
    speed = 1.0 if wind is None else max(wind, 0.0)
    gap = saturation_pressure(water) - relative / 100.0 * saturation_pressure(air)
    if gap <= 0.0 or surface <= 0.0:
        return 0.0
    latent = 2450.0  # kJ/kg
    # W = A (0.089 + 0.0782 v) (Pw - Pa) / Y, in kg/s with pressures in kPa.
    rate = surface * (0.089 + 0.0782 * speed) * gap / latent
    return rate * 86400.0


def solar_heating(irradiation: float, mean_depth: float) -> float:
    """Warming (°C) of the pool by a day's sun if all of it were absorbed.

    ``irradiation`` is the energy over the day in kWh/m2: 3.6 MJ per kWh
    spread over a column of water ``mean_depth`` metres deep.
    """
    if mean_depth <= 0.0:
        return 0.0
    return irradiation * 3.6e6 / (4.186e6 * mean_depth)


def surface_exchange(air_minus_water: float, mean_depth: float) -> float:
    """Change (°C/day) by heat exchange with the air at 20 W/m2 per °C."""
    if mean_depth <= 0.0:
        return 0.0
    return 20.0 * 86400.0 * air_minus_water / (4.186e6 * mean_depth)
