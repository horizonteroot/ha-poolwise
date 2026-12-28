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

## Commercial pH reducers

A liquid sold as «pH minus» or «pH reducer» is a diluted acid (often sulfuric
acid, sometimes a blend) whose label does not give a concentration. It gives
a dosing rule: *X litres lower the pH by Y in Z m³ of water*. PoolWise takes
the rule and turns it into the same figure it uses for any acid, the
equivalents of acid per mL (`model/acid.py`, `rule_equivalents`).

A rule cannot be exact: the acid that lowers the pH by 0.2 depends on the
alkalinity of the water and on where the pH starts, and the label says
neither. So the rule is read at a **reference water**:

- total alkalinity **100 ppm**: the middle of the 80–120 ppm that every
  pool guide recommends, and so the water a manufacturer has in mind when it
  writes one rule for every pool; it is also what PoolWise assumes until a
  TA is entered;
- the pH change ending at **7.4** (from 7.4 + Y), where a dose normally
  ends;
- **25 °C** and no cyanuric acid.

```
equivalents per mL = demand(7.4 + Y → 7.4, TA 100, 25 °C) (eq/L) × Z (L) / X (mL)
```

For the typical rule *3.25 L lower the pH by 0.2 in 100 m³*, the demand is
0.062 meq/L, 6.2 eq in 100 m³, and the product holds **1.91 meq/mL**:
hydrochloric acid at 33 % holds 10.5, about 5.5 times more. From there the
dose follows the carbonate model as for any acid, so it changes with the
starting pH, the temperature and the measured TA as it should, while near
the setpoint and at the reference water it gives back the rule of the label
(0.70 L per 0.1 pH in 43 m³).

| 43 m³, TA 100, setpoint 7.4 | Hydrochloric acid 33 % | pH reducer, typical rule |
| --- | --- | --- |
| from pH 7.6, 25 °C | 0.25 L | 1.40 L |
| from pH 8.47, 13 °C | 0.80 L | 4.4 L |

The reference alkalinity is the weak point of this figure: had the
manufacturer written the rule for water at 80 ppm, the product would be
20 % weaker than estimated, and 20 % stronger at 120 ppm. That is why the
rule is only the starting point of the [learned dose ratio](#learned-dose-ratio),
which replaces it once the pool has shown what it needs. The density of the
product is not used for its strength, only to convert a bottle sold by
weight into litres.

## Learned dose ratio

What a pool answers to a dose depends on three things that the answer cannot
tell apart: the real strength of the product, the real volume of the pool
and its alkalinity. PoolWise does not try to separate them. It learns one
composite figure, the **effectiveness** `k` (`model/response.py`,
`dose_learning.py`):

```
k = demand(pH before → pH after) (eq/L) × volume (L) / (mL dosed × configured eq/mL)
```

that is, the share of the acid dosed, taken at its configured strength, that
the observed pH change accounts for. The demand comes from the carbonate
model above at the measured or assumed TA and at the temperature of the
water, so `k` does not change with the starting pH or with the temperature:
the model already gives that shape. With `k = 0.8` the pool needs
`1 / 0.8 = 1.25` times the product the configuration says. What the sensor
shows is the same figure in practical units, the **mL that lower the pH by
0.1** from 0.1 above the setpoint at 25 °C, learned and configured.

**Two sources.**

- *Each dose.* The pH before is the stable plateau before the dose and the
  pH after the plateau once the water has mixed, as measured for the block
  rule. Weight 1.
- *The balance of a day.* Between two stable plateaus 23 to 27 hours apart,
  all the acid dosed in between against the pH change. It sees what single
  doses miss (several small doses, slow mixing) and is noisier. Weight 0.5.

**Corrections before learning.** The starting pH is moved by what would have
happened without the acid:

```
pH before, corrected = pH before + drift × days + chlorine effect × litres of chlorine
```

- *Natural drift* (pH per day): carbon dioxide leaves the water and the pH
  rises. It starts at the configured value (0.05) and is learned from the
  day balances with neither acid nor chlorine: `drift = ΔpH / days`.
- *Alkaline effect of the chlorine* (pH per litre): sodium hypochlorite
  carries sodium hydroxide. It starts at the configured value (0.02) and is
  learned from the day balances with chlorine and no acid:
  `effect = (ΔpH − drift × days) / litres`.

A dose assessed as without effect is not a sample (it says something about
the suction, not about the ratio). Rain since the dose and bathers each
multiply the weight of a sample by 0.4. No day balance is made while the pH
probe is not trusted. There is no input for refilled water: a large refill
shows up as a sudden change, below.

**The estimate.** Every learned figure is a prior corrected by weighted
samples:

```
weight of a sample  w = source weight × disturbances × exp(−age / memory)
estimate            = (prior / σp² + Σ w·x / σ²) / (1 / σp² + Σ w / σ²)
uncertainty (1 σ)   = 1 / sqrt(1 / σp² + Σ w / σ²)
```

- The prior is the configured ratio (`k = 1`, or the accepted factor) with
  `σp` = 30 % of it; `σ`, the error of one sample, is 30 % or the observed
  scatter when that is larger.
- The memory is 14 days by default: a sample that old weighs 1/e, about a
  third. The TA falls as acid is added and products change, so old doses
  must fade.
- Samples are clipped at three robust scatters (1.4826 × the weighted
  median absolute deviation) around the weighted median, so one bad reading
  cannot drag the estimate.
- Confidence: *high* with an effective weight (`Σ w`) of at least 6 and a
  relative scatter of at most 25 %; *medium* from 3 and 40 %; *low*
  otherwise.

So the estimate moves away from the configured ratio only as far as the
samples justify, and it is **used** only in active mode, with a high
confidence, and while the product needed (`1 / k`) is not further from the
configured one than the limit (50 % by default). Beyond it a repair asks to
accept or ignore it; accepting writes `k` to the options as the *accepted
strength factor*, which becomes the new prior.

**In the loop.** With a pool volume, an automatic acid correction is

```
dose = share × dose(pH → setpoint, at the ratio in use)        share: 60 % by default
dose ≤ dose(pH → low end of the ideal band) / (1 + uncertainty)
```

then clamped between the minimum and the maximum dose and by the daily
limit, as before. The second line is what keeps a wrong ratio from pushing
the pH below the band: the dose that would reach the low end is cut by the
uncertainty of the ratio.

**Sudden changes.** When the last three samples all sit more than 35 % on
the same side of the median of the ones before them (at least five), the
ratio has changed and stays changed: a warning lists the likely causes (a
new bottle of another product, the suction or the priming of the bottle,
the alkalinity, a refill). *New bottle* halves the weight of what was
learned, so the new bottle is believed sooner.

**Chlorine.** The ORP answers to chlorine in a way no label predicts, so the
mV per mL (normalised to the reference pH, as the loop does) are learned
with the same estimate and no prior. The free chlorine a mL adds does have a
nominal value (below); two reference readings of free chlorine at most 12
hours apart with a dose in between give a sample of
`rise measured / rise expected`, weighted less the further apart they are,
since the chlorine spent in between is not known.

## Chlorine dose

One mL of a liquid chlorine product holds
`available chlorine / 100 × density` grams of chlorine (one gram of a dry
product, `available chlorine / 100`), and one gram in one m³ is 1 ppm
(`model/products.py`):

```
dose = (target − free chlorine) (ppm) × volume (m³) / grams of chlorine per mL (or per gram)
```

The percentage is taken as available chlorine by weight, as European labels
give it. Sodium hypochlorite at 13 % and 1.20 g/mL holds 0.156 g/mL: taking
43 m³ from 0.5 to 2 ppm needs 64.5 g, **413 mL** (the sensor rounds to
10 mL: 410).

| Product | Typical available chlorine | Density |
| --- | --- | --- |
| Sodium hypochlorite (liquid) | 13 % | 1.20 g/mL |
| Calcium hypochlorite | 65 % | dosed in grams |
| Trichlor | 90 % | dosed in grams |
| Dichlor | 56 % | dosed in grams |

**Ageing.** Sodium hypochlorite decomposes in the bottle, faster the more
concentrated and the warmer it is. When the date of manufacture is given,
the strength is corrected with a second-order decay:

```
1 / C(t) = 1 / C0 + k(T) × t        k(T) = k25 × 3.5^((T − 25) / 10)
```

with `k25` set so that a 13 % solution halves in 180 days at 25 °C, and `T`
the air temperature (20 °C when it is not known). A 13 % bottle is at about
9.6 % after 120 days at 20 °C. This is an approximation of the right order
of magnitude, not a measurement: light, the pH of the product and metal
traces change it, and the air temperature now is not the temperature the
bottle had all along. A drop test of the product, or the learned ppm per
mL, is better when available.

**Free chlorine from the ORP.** The ORP follows the hypochlorous acid, the
share of the free chlorine the pH leaves active (pKa 7.54), with about
120 mV for each tenfold (`model/manual_chlorine.py`):

```
ORP = zero + 120 × log10(free chlorine × HOCl share(pH))
HOCl share = 1 / (1 + 10^(pH − 7.54))
```

The `zero` (the ORP with 1 ppm of hypochlorous acid) is what differs from
pool to pool. The default table has it at 684 mV; a test gives the one of
the pool, `zero = ORP − 120 × log10(test × HOCl share)`. With 2.5 ppm at
607 mV and pH 7.01 it is 576 mV, 108 mV under the table: the table read
those 607 mV as 0.3 ppm. For 72 hours the zero of the last test is used
alone; after that the median of the last five, one a day. The range of the
estimate comes from the same formula with the test moved by the doubt of
the kit (2.0 and 3.0 ppm for a test of 2.5 ± 0.5) and, with several tests,
with the highest and the lowest of their zeros. At 540 mV that pool reads
0.69 ppm, between 0.55 and 0.83; four days later, with zeros of 617, 627
and 576 mV, 607 mV may be 0.6 ppm or 3.1, and a test is asked for.

**The cap of the automatic dosing.** Before a dose the free chlorine the
water may have is taken on the high side, and the dose is cut so that

```
possible free chlorine + dose (mL) × grams of chlorine per mL / volume (m³) ≤ cap
```

With 43.7 m³ and hypochlorite at 13 % (0.156 g/mL) one ppm is 280 mL: a
test of 2.5 ppm under a cap of 3 leaves room for 140 mL, and nothing after
that until a new test. The consumption of the pool is not taken off on
purpose: the sum is a ceiling, not an estimate.

## pH increaser

The label of a pH increaser gives the amount per 10 m³ that raises the pH
by 0.2 (`model/calibration.py`):

```
amount = label × volume (m³) / 10 × rise / 0.2        rise = min(lower edge of the range − pH, 0.15)
```

With 120 g per 10 m³ and 43.7 m³, a pH of 7.01 under a range from 7.2 is
raised by 0.15: 393 g, shown as 390 g. The response of the pH to a base
depends on the alkalinity and on the dissolved carbon dioxide, which the
label cannot know, so a batch is small and is followed by a measure a day
later before another one.

## Alkalinity increaser and the estimated alkalinity

Sodium bicarbonate adds one equivalent of alkalinity per mole: 84 g of
NaHCO₃ are worth 50 g of calcium carbonate. In 10 m³, 10 ppm as CaCO₃ are
100 g of CaCO₃, so 168 g of pure bicarbonate. That is the default *dose of
the label*; a commercial product that says another figure (200 g per 10 m³
for +10 ppm, for example) is set there.

```
rise (ppm)   = grams × 100 / (label × volume)
batch (g)    = label × (volume / 10) × (rise / 10)      rounded to 10 g
estimate     = last test + Σ rise of what was logged after that test
```

with `label` in g per 10 m³ for +10 ppm and the volume in m³. 1,300 g with a
label of 200 in 43.7 m³ give 1,300 × 100 / (200 × 43.7) ≈ 15 ppm, and
raising 70 ppm by 15 ppm asks for 200 × 4.37 × 1.5 ≈ 1,310 g.

The assumptions, and what follows from them:

- The label is taken at its word and the product as fully dissolved and
  mixed; the volume is the one PoolWise works with at the time of logging.
  The result is an estimate and is always shown as one, next to the test it
  starts from and what was added.
- Nothing else is counted: the alkalinity the acid takes away, the top-up
  water and the pH increaser are left out. That is why a batch is followed
  by a test after 24 hours, and why no second batch is worked out from an
  estimate.
- A new test replaces the estimate. What was logged with a time before that
  test is already in it and is not added.
- The estimate feeds the suggested acid dose and the Langelier index. It is
  not used to learn the volume or the response to the acid (a dose checked
  against an estimated alkalinity gives no sample), and the automatic acid
  dose is sized with the measured alkalinity alone.
- Bicarbonate raises the pH only a little (it pulls the water towards
  pH 8.3) and by an amount that depends on the dissolved carbon dioxide, so
  no pH change is predicted. The pH is simply treated as disturbed: older
  tests of the pH stop being used, the readings that follow are kept out of
  the probe offset like those after a pH increaser, and the pH increaser
  waits for what is measured a day later (below 6.9, 4 hours and a new
  settled reading).

## Bottles by weight

`litres = kg / density (g/mL)`: 23 kg are 19.2 L at 1.20 g/mL, 20.9 L at
1.10 and 19.8 L at 1.16.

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
