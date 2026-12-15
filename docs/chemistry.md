# Volume, acid demand and irradiance: the formulas

PoolWise works out three things from first principles instead of from rules
of thumb: the volume of the pool, the acid that takes the water from its pH
to the setpoint, and the solar irradiance when no sensor measures it. This
page gives the formulas, where they come from and how far to trust them.

The example used throughout is a rectangular pool of 8 × 4 m with Roman steps
at the shallow end, 1.05 m deep at one end and 1.6 m at the other on a
continuous slope.

## Volume of the pool

The volume is the surface of the water times its mean depth, plus what steps
and other extensions add (`model/geometry.py`).

**Surface of the main basin**

| Shape | Surface |
| --- | --- |
| Rectangular | length × width |
| Oval | π / 4 × length × width |
| Round | π / 4 × diameter² |
| L-shaped, freeform | entered by hand, in m² |

**Mean depth of the main basin**, from the floor profile, with `d_min` and
`d_max` the depths at the two ends:

| Profile | Mean depth |
| --- | --- |
| Continuous slope | (d_min + d_max) / 2 |
| Flat – slope – flat | s · d_min + p · d_max + (1 − s − p) · (d_min + d_max) / 2, with `s` and `p` the shares of the length that are flat at the shallow and at the deep end |
| Uniform | (d_min + d_max) / 2 (enter the same depth twice for a flat floor) |

For a rectangle this is exact. For an oval or round pool that slopes along
its long axis the continuous slope is exact too, because the shape is
symmetric; the profile with two flats is an approximation there.

**Extras**

- Roman (omega) steps add a half circle: π r² / 2, or a surface entered by
  hand. The water over them has its own mean depth; when it is left empty,
  half the shallowest depth is used (the steps fill about half of their bay).
- Any other extension adds its surface at the mean depth of the basin.

**Volume** = basin surface × mean depth + steps surface × steps depth +
extra surface × mean depth.

A volume entered by hand always wins over the calculation, and a learned
volume is only used after you accept it (see below). The sensor
`sensor.poolwise_pool_volume` says which one is in use in its `source`
attribute: `calculated`, `manual` or `learned`.

**The example.** Basin: 8 × 4 = 32 m², mean depth (1.05 + 1.6) / 2 = 1.325 m,
so 42.4 m³. Steps of 1.25 m radius: π × 1.25² / 2 = 2.45 m², over
1.05 / 2 = 0.525 m of water, so 1.3 m³. Total: **43.7 m³**, with a water
surface of 34.5 m² and a mean depth of 1.27 m.

With the real flow of the pump (m³/h), the turnover time is volume / flow, and
the turnovers expected today are the guaranteed hours over that time.

## Acid demand

The pH of pool water is held by its carbonate buffer: bicarbonate and
carbonate, measured together as total alkalinity (TA). Lowering the pH means
neutralising part of that alkalinity, so the acid needed depends on the TA far
more than on the pH itself (`model/acid.py`).

**Model.** With `h = 10^-pH` and the dissociation constants `K1` and `K2` of
carbonic acid, each mole of dissolved inorganic carbon carries

```
f(pH) = (K1·h + 2·K1·K2) / (h² + K1·h + K1·K2)
```

equivalents of alkalinity. Cyanuric acid (CYA) is a second, weaker buffer:
the share `1 / (1 + 10^(6.88 − pH))` of it is cyanurate and counts as
alkalinity. Water itself contributes `Kw / h − h`.

1. The TA measured at the starting pH is turned into equivalents per litre
   (`TA / 50 043`, in ppm as CaCO₃) and the parts of the cyanurate and of the
   water are taken out. What is left is the carbonate alkalinity.
2. The total inorganic carbon is `C = carbonate alkalinity / f(pH_start)`.
   Adding acid in a closed system does not change it.
3. At the target pH the alkalinity is
   `C · f(pH_target) + cyanurate(pH_target) + water(pH_target)`.
4. The acid demand, in equivalents per litre, is the alkalinity at the start
   minus the alkalinity at the target.

**Constants.** `K1` and `K2` follow the water temperature with the fits of
Plummer and Busenberg (1982), which give pK1 = 6.35 and pK2 = 10.33 at 25 °C;
`Kw` follows Harned and Owen (pKw = 14.0 at 25 °C); the first pK of cyanuric
acid is 6.88. Activity corrections for the ionic strength are not applied:
in pool water they move the result by a few percent, well under the
uncertainty of a TA test.

**From equivalents to a dose.** One mL of a liquid acid holds
`concentration / 100 × density × n / M` equivalents; one gram of a dry acid
holds `concentration / 100 × n / M`:

| Product | M (g/mol) | n | Usual strength | Density |
| --- | --- | --- | --- | --- |
| Hydrochloric (muriatic) acid | 36.46 | 1 | 33 % | 1.16 g/mL |
| Sulfuric acid | 98.08 | 2 | 38 % | 1.29 g/mL |
| Sodium bisulfate (dry acid) | 120.06 | 1 | 93 % | dosed in grams |

The density is taken from the concentration (tables of the CRC Handbook of
Chemistry and Physics, 20 °C) unless you enter one.

```
dose = demand (eq/L) × volume (L) / equivalents per mL (or per gram)
```

**Checked against known figures**

- Hydrochloric acid at 31.45 % comes out at 10.0 mol/L, its catalogue
  molarity.
- The figure every pool calculator uses, *25.6 fl oz (757 mL) of 31.45 %
  muriatic acid lower the TA of 10 000 US gallons (37.85 m³) by 10 ppm*,
  follows from the same numbers: 757 mL × 9.97 eq/L over 37 850 L is
  0.2 meq/L, which is 10 ppm as CaCO₃.
- From pH 7.8 to 7.2 at TA 100 and 25 °C the model consumes 9.5 ppm of TA,
  in line with the acid/alkalinity tables of pool calculators based on the
  same carbonate equilibrium.

These checks are part of the test suite (`tests/model/test_acid.py`).

**The example.** 43 m³ at pH 8.47 and 13 °C, to a setpoint of 7.4, with
hydrochloric acid at 33 %:

| TA (ppm) | CYA (ppm) | Dose |
| --- | --- | --- |
| 80 | 0 | 0.64 L |
| 100 (assumed when not measured) | 0 | **0.80 L** |
| 120 | 0 | 0.96 L |
| 100 | 50 | 0.98 L |

At a pH as high as 8.47 a good part of the alkalinity is carbonate, and cold
water shifts the equilibrium, which is why the temperature matters: the same
correction at 25 °C needs 0.72 L. If your experience says the pool takes more
than this, the usual reasons are a higher TA than assumed, cyanuric acid or
borates in the water, or a larger volume: measure the TA and enter it with
`poolwise.reference_reading`.

**How to use the figure.** The sensor only informs; it never doses. Always
add half, let it mix with the pump running and measure again: a pH probe at
8.5 is near the end of its range, the TA is rarely exact and the model
ignores aeration, which raises the pH back over the following days.

## Learned volume

Every acid dose whose response could be measured gives one estimate of the
volume: the volume for which the model above explains the pH change that was
observed, with the measured TA.

```
volume = dose × equivalents per mL / demand(pH_before → pH_after, TA, T, CYA)
```

- Only doses with an *effective* response count: no response, or a response
  the wrong way, says nothing and is discarded.
- Nothing is learned while the TA is only assumed: the estimate is
  proportional to it.
- The learned volume is the median of the last 30 estimates. Its confidence
  is *high* with at least 8 estimates whose relative scatter (median absolute
  deviation over the median) is under 20 %, *medium* with 4 and 35 %, and
  *low* otherwise.
- It never replaces the configured volume by itself. When the confidence is
  high and it differs by more than 25 %, a repair issue shows both figures and
  lets you accept the learned one (the source of the volume becomes
  `learned`) or ignore it.

The pH before and after are the plateaus of the readings (the median of the
last five minutes with flow), and the mixing time only counts minutes with
the pump running, so the dead time of an injection chamber upstream of the
probes and the jumps of the probe when the pump starts or stops do not enter
the estimate.

## Solar irradiance

When no sensor measures it, the global horizontal irradiance is estimated
from the elevation of the sun (`sun.sun`, so from the location of Home
Assistant) and the cloud cover (`model/solar.py`).

**Clear sky**, Haurwitz (1945), with `z` the zenith angle of the sun:

```
G_clear = 1098 · cos z · exp(−0.057 / cos z)   W/m²
```

**Clouds**, Kasten and Czeplak (1980), with `N` the cloud cover from 0 to 1:

```
G = G_clear · (1 − 0.75 · N^3.4)
```

A sensor in lux is converted with 126 lux per W/m², a usual figure for
daylight; it is an approximation and is logged once.

The irradiation of the day (kWh/m²) is the integral of the irradiance in use,
minute by minute. The forecast of the next 24 hours applies the same two
formulas to the hourly cloud cover of the weather entity.

**What it feeds.** Two estimates built on these figures are shown and, like
everything PoolWise learns, start in shadow:

- *Water temperature tomorrow by energy balance.* The sun expected on the
  surface warms a column of water as deep as the mean depth,
  `ΔT = 0.6 · H · 3.6 MJ / (4.186 MJ/m³·K · depth)` with `H` in kWh/m², and
  the surface exchanges 20 W/m² per degree with the air. It is scored every
  day against the learned thermal model and only replaces it, in the
  *Weather forecast* mode *active*, once it has proved to be the better of
  the two.
- *Evaporation*, with the pool formula of Carrier used by ASHRAE:
  `W = A · (0.089 + 0.0782 · v) · (P_w − P_a) / 2450` kg/s, with the vapour
  pressures in kPa (Magnus–Tetens) and `v` the wind at the surface in m/s.

## References

- L. N. Plummer and E. Busenberg, *The solubilities of calcite, aragonite and
  vaterite in CO₂–H₂O solutions between 0 and 90 °C*, Geochimica et
  Cosmochimica Acta 46 (1982).
- H. S. Harned and B. B. Owen, *The Physical Chemistry of Electrolytic
  Solutions* (1958).
- J. E. O'Brien, J. C. Morris and J. N. Butler, *Equilibria in aqueous
  solutions of chlorinated isocyanurate* (1974), for the pK of cyanuric acid.
- W. Stumm and J. J. Morgan, *Aquatic Chemistry* (1996), for the carbonate
  system and alkalinity.
- CRC Handbook of Chemistry and Physics, concentrative properties of aqueous
  solutions.
- B. Haurwitz, *Insolation in relation to cloudiness and cloud density*,
  Journal of Meteorology 2 (1945).
- F. Kasten and G. Czeplak, *Solar and terrestrial radiation dependent on the
  amount and type of cloud*, Solar Energy 24 (1980).
- ASHRAE Handbook, HVAC Applications, chapter on natatoriums (evaporation
  from a pool surface).
