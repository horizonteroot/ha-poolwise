# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.9.2] - 2027-01-02

Two fixes in the cards. Nothing changes in how the pool is run.

> **After updating.** Restart Home Assistant and reload the dashboard (on
> a phone or a tablet, close the app and open it again) so that the new
> cards are loaded. Nothing needs to be configured.

### Fixed

- **The chart card could freeze the whole dashboard.** With a range of 7
  days or longer, a curve whose values were all the same but for rounding
  noise made the card work out tick values for ever: the page stopped
  answering and ran out of memory, and the phone app reloaded it again and
  again. It happened on the first day of a learned dose response, whose
  statistics had a mean of 385.8999999999999 mV/100 mL next to others of
  385.9, and it could happen to the temperature chart too. Such a range
  is now drawn as the flat line it is, and the tick values of every chart
  are counted and capped, so they end whatever the data are.
- **Text over the water that could not be read on a light theme.** With
  `theme: auto` and a light theme of Home Assistant, "Water" and the line
  of the air temperature under the large temperature were dark text over
  the dark water. They are now light text on a dark backing, with a
  contrast of at least 4.5:1 whatever the colour of the water, and so are
  the notes and warnings next to them; the detail of a dose got a darker
  backing for the same reason. The glass theme and dark themes are as they
  were.

## [0.9.1] - 2027-01-01

Two actions that change the configuration are now for administrators only.

> **After updating.** Restart Home Assistant. A user who is not an
> administrator can no longer call `poolwise.new_probe` or
> `poolwise.set_flow_offset`, not even from a button of a dashboard or from
> a script that they start: Home Assistant answers with an error.
> Automations keep working as before.

### Security

- **`poolwise.new_probe` and `poolwise.set_flow_offset` need an
  administrator.** Both save into the options of PoolWise and load it
  again, and the flow offset is taken off the readings the automatic dosing
  works from; until now any user could call them. A call with no user,
  as an automation makes, still goes through, and
  `poolwise.set_flow_offset` still returns the model when a response is
  asked for. See [actions](docs/actions.md#administrators-only).

## [0.9.0] - 2027-01-01

PoolWise gets ready for the Marketplace of Home Assistant and for Home
Assistant 2027.1. Nothing changes in how the pool is run.

> **After updating.** PoolWise now needs **Home Assistant 2026.11 or
> later**. No mode, setpoint or option is changed by the update, and acid
> and chlorine stay in the mode they were in. Restart Home Assistant after
> updating.

### Added

- **A category for the Marketplace.** The manifest declares
  `water.pools_spas`, so PoolWise is found under *Pools & spas*.
- **Installation from the Marketplace** in the README: a button that opens
  the repository in the Marketplace, *Add from link* by hand, and a button
  that starts the set up.
- **Documentation by topic.** The reference that was in the README is in
  `docs/`: [configuration](docs/configuration.md),
  [filtration](docs/filtration.md), [dosing](docs/dosing.md),
  [pool care and tasks](docs/care.md), [the test kit read from a
  photo](docs/kit-photo.md), [cards](docs/cards.md),
  [entities](docs/entities.md) and [actions](docs/actions.md). The text is
  the same.
- **Tests on three versions of Home Assistant**: the minimum (2026.11.0),
  the latest release and the latest beta, which is shown and does not fail
  the run. A test checks every internal link, anchor and image of the
  documentation.

### Changed

- **Home Assistant 2026.11 is the minimum**, the first version with the
  Marketplace. The code kept for older versions is gone: the ppm unit and
  the position of the sun are read the one way those versions have. The
  ppm entities show the same unit and their statistics carry on.
- **The cards no longer depend on the previous `hass`.** From Home
  Assistant 2027.1 `hass.states` can be a live view, and a card placed in a
  container that hands it over as such compared the new states with
  themselves and stood still. Each card now remembers the states it drew
  and compares with those. It redraws as often as before.
- **The README is a front page**: what PoolWise does, what it needs,
  installation, set up, first steps, cards, safety and where to read more.
- The tests use `pytest-homeassistant`, the test package of Home Assistant,
  in place of `pytest-homeassistant-custom-component`.
- The validation job is named *Marketplace*.

## [0.8.22] - 2026-12-28

The automatic chlorine has a ceiling of free chlorine, the last water test
places the ORP of the pool, the pH increaser is suggested with care, and a
notice that waited is checked before it is sent.

> **After updating.** PoolWise no longer doses chlorine by itself (nor
> shows a dose in shadow mode) without a good free chlorine test of the
> last 14 days: the status is *Waiting for a check* and, in automatic mode,
> one task asks you to measure. Log a test to open it again. No mode,
> setpoint or band is changed by the update.

### Added

- **A cap of free chlorine for the automatic dosing.** The loop only knows
  the ORP, and a pool at 607 mV with 2.5 ppm of free chlorine, whose
  setpoint of 700 mV stood for more than 5 ppm, would be dosed for ever.
  Before each automatic dose the free chlorine the water may have is taken
  on the high side: the last good test plus everything added since (by the
  pump, by hand, granules, tablets) while there are tests of fewer than
  three days; with three or more, the highest value of the estimate from
  the ORP and, for a day after a test, that sum as well. A dose that would
  go past *Highest free chlorine to dose to* (new option, 3 ppm, 1 to 5) is
  cut, and not given below the minimum dose: status `chlorine_cap`, *At the
  chlorine cap*. The same in shadow mode. Held by the cap, a low ORP is no
  urgency and asks for no extra hours of pump. `poolwise.dose` and the
  shock are not capped.
- **No test, no automatic chlorine.** With no good test in *Days a free
  chlorine test allows dosing for* (new option, 14) the status is
  `awaiting_check` and, in automatic mode only, one task asks to measure.
  A doubtful test and a free chlorine probe can close the way but not open
  it; the probe counts once it has agreed with a good test in those days.
  Without the volume of the pool nothing is dosed either.
- The cap cannot be set below the free chlorine target nor below the
  minimum the stabiliser asks for, and the target not above the cap. When
  the stabiliser later asks for more than the cap, or the ORP setpoint
  stands for more chlorine than the cap by the tests of the pool, the
  explanation says so (`orp_setpoint_above_cap`); neither is changed.
- **The last test places the ORP curve.** A free chlorine test that is not
  doubtful, compared with a trusted ORP probe, places the curve from the
  first one, instead of after three. For *Hours the last test alone places
  the ORP* (new option, 72) its zero is used alone; after that the median
  of the last five days with a test. The estimate has a lowest and a
  highest value (`free_chlorine_low`, `free_chlorine_high`) from the doubt
  of the kit and from how far apart the tests are, and the source reads
  *estimated from the ORP, adjusted with the test of 28/12* (`orp_anchored`).
  The default table is only used with no test at all.
- By hand, with a placed curve: nothing is asked for when even the lowest
  value reaches the minimum free chlorine; the amount is worked out from
  the highest value when even that one is short; with the minimum in
  between a test is asked for and no amount is given.
- The first test after a calibration or a new probe is kept as the
  reference of the curve. When the curve has moved from it by more than
  the ORP tolerance against the kit, one notice asks to check the probe in
  a standard solution; nothing else changes.
- **The pH offset checked against the kit.** A pH test that is not
  doubtful, taken with the pump running or up to 30 minutes after it
  stopped, with nothing added in between and after the last calibration,
  gives a sample: the settled reading with flow less the kit. With samples
  of two different days within 0.15, a probe in automatic mode takes their
  median as its offset, and the reading at rest is corrected by the
  difference between the jump of the pump and that offset. Without a valid
  jump the reading at rest is left as it is and is not used to suggest a pH
  increaser. A manual offset is not changed: `offset_kit` and the card show
  what the tests would give. New attributes of `sensor.poolwise_ph`:
  `offset_kit`, `offset_kit_days`, `offset_learned`, `rest_correction`.
- Options *Margin before raising the pH* (0.1) and *Most pH raised in one
  batch* (0.15), under *Manual products*.

### Changed

- **The pH increaser by hand is suggested with care.** Not until the pH is
  below its range by more than the margin, and seen there by a good test
  of the last 24 hours or by settled readings of two different days (one
  below 6.9). A batch goes to the lower edge of the range and never past
  +0.15, instead of +0.3 towards the setpoint: 390 g where 790 g were asked
  for. After a batch of pH increaser or of alkalinity increaser, another
  one is only suggested from what is measured at least 24 hours later
  (below 6.9, a settled reading after the 4 hours of mixing). The check of
  a large correction no longer applies to it.
- **No trichlor tablets with the pH below its range**, not even to keep the
  chlorine up; the suggestion says why. Dichlor is not affected.
- **A suggested amount no longer flickers** between two values with a
  reading that moves by a hair: it stays until it changes by 10 % or what
  it is for changes.
- The status `awaiting_check` reads *Waiting for a check*: it is also the
  chlorine waiting for a free chlorine test.

### Fixed

- **Notices held back for more than a day.** The quiet time after a start
  only began to count when the first notice arrived: a notifier created
  while Home Assistant was starting, with nothing to say until it had
  started, never heard the start, so its quiet time never began and never
  ended, and every notice that was not critical stayed held as `grace`
  until the next restart. The start is now listened for from the first
  moment, and the quiet time also begins by itself once Home Assistant is
  running.
- **A notice that waited is checked before it is sent**, alone or in the
  summary: a probe trusted again, a calibration no longer due, a task
  closed. It is logged as `gone`. A probe that stops being of low
  confidence also takes back its pending notice.
- **A chlorine test no longer brings the ORP calibration forward.** The
  difference between a test and an approximate curve was taken for the
  drift of the probe: one test moved the next calibration from 361 days to
  10. Only a check in a standard solution, or the health of the probe,
  shortens the interval of the ORP probe now; it is worked out again on
  the update.

### Migration

- The last stored free chlorine test becomes the test the cap looks at
  and, when it was compared with a trusted probe and is not doubtful,
  places the curve. Older tests are not rebuilt.

## [0.8.21] - 2026-12-28

A chlorine tube read from a photo never gets a value it cannot stand for.

### Fixed

- **Chlorine above the scale was read low.** With much more chlorine than
  its scale has, OTO turns from yellow to amber, to orange and to brown. An
  amber tube came back as *between 1.5 and 3.0 ppm* with no warning, and an
  orange one as the strip most like it (0.5 ppm), with a pH given as good:
  an invitation to add chlorine to a pool that had too much. The reader now
  looks at the hue: a tube more than 10° past the hue of every strip
  towards orange is above the scale, even when the hues of the last two
  strips cannot tell them apart. The same goes for a tube well past the
  last strip along the scale, which used to be given the last strip as its
  value.
- **Above the scale** there is no value: *more than 3.0 ppm* (the last
  strip of the scale), an empty field, the chlorine doubtful, the warnings
  `above_scale` and `high_chlorine`, and the pH doubtful with its reason
  (`high_chlorine_ph`), because phenol red reads false with that much
  chlorine. The card says to add no chlorine and to repeat the measurement
  with the sample diluted by half with chlorine-free water, multiplying the
  chlorine by two.
- **A colour that is not on the chlorine scale has no value.** With
  `no_match` the value is null and the field empty: the strip most like the
  tube is never proposed.
- **A range was read as a cap.** A tube deeper than its last strip, in the
  hue of the scale, may be between the last two strips or above them: it is
  now *1.5 ppm or more* (`range: [1.5, null]`), not *between 1.5 and 3.0*,
  with a warning that a very high chlorine makes the pH read false. The pH
  is not doubted for it.

### Changed

- `tubes` in the answer of `poolwise/kit_photo/analyze` and of
  `poolwise.analyze_kit_photo` has `above` next to `range`, and an open
  `range` has a null upper end.
- Nothing changes for a chlorine inside its scale, nor in how the kit is
  found, in the dosing, its caps and interlocks, or in what a kit reading
  counts for. None of the three cases above is ever logged by itself.

## [0.8.20] - 2026-12-28

The test kit is found in the photo, at any angle and size, and read the same
however it was taken.

### Added

- **The kit is located in the photo.** `poolwise/kit_photo/upload` now
  answers with the place of every tube and strip, the angle of the kit, the
  width of a strip and a confidence. High: the marks are put and only need a
  look. Medium (also a mirrored photo, a covered strip, or strips under
  24 pixels): the marks are put, to be reviewed, the doubtful ones
  highlighted. Low: nothing is made up; the card says why (no kit, cut by
  the edge, a hand over the scales) and offers the marks of the last photo,
  to be confirmed expressly, or marking by hand. *Locate again* repeats the
  search. Pillow and numpy only.
- **The geometry of the kit** is part of its profile: known from the start
  for the OTO and phenol red comparator with its default scales, learned for
  any other kit or scales from marks the user has checked (without the turn,
  the size or the perspective of the photo, with the colours seen in it),
  kept by kind of kit and scales, and forgotten on request.
- **Zoom, pan and rotation on the card**: pinch, double tap, drag, wheel,
  and buttons for everything (`−`, `+`, *Rotate 90°*, *Fit*, arrows, a fine
  rotation of ±45°), up to 8 times. Marks can be dragged, with a magnifier
  beside the finger, or moved with the arrow keys; they keep their size on
  screen and the zone that will be read is outlined at its real size. It is
  only a view: marks are still fractions of the photo as it was taken.
- **Framed upright by itself.** Once the kit is found the view turns and
  zooms to it (caps up, chlorine left, pH right, lowest values at the
  bottom); *View whole photo* undoes it and the result keeps the framing.
  A kit that is small in what was sent is cut out from the original file
  and sent again in the place of the photo.
- **Comparison by eye**: the measured colour of the liquid next to each
  strip of its scale; touching a strip or the gap between two fills the
  field.
- **Concrete advice** instead of "take another photo": get closer, blurred,
  a shadow on one scale, a reflection on one tube, with the marks at fault
  highlighted.

### Changed

- **Zones follow the marks.** The zone of a tube runs along the tube and
  every zone is sized from the spacing of the strips, not from the photo, so
  a kit lying on its side or far away reads the same. The unmixed-reagent
  warning is measured along the tube.
- **Too small or blurred is never a good reading**: strips under 22 pixels
  or edges wider than a fifth of a strip make the reading doubtful, with the
  advice to get closer or hold still.
- **Phenol red by its hue.** A liquid deeper or paler than the printed
  strips, of the same hue, is no longer a tube that matches nothing. A hue
  off the scale and a colour too dull for a hue are still rejected, and the
  doubt is not made smaller.
- **OTO deeper than its last strip is a range.** When the depth says "the
  last strip or more" and the hue cannot confirm it, the reading is
  *between 1.5 and 3.0 ppm* with no value, and the field is left empty.
- **Each value is doubtful by itself.** `doubtful` of
  `poolwise.log_water_test` takes a list of values (`[free_chlorine]`) as
  well as a boolean, which still means all of them.
- **`poolwise.analyze_kit_photo` without `positions`** looks for the kit
  first. When it is not found with high confidence the reading comes back
  with `doubtful: true` and `can_log: false`. The response adds `marks`
  (where they came from) and `tubes` (each value's `doubtful` and `range`).
- **Logging by itself** additionally needs the kit found with high
  confidence or marks the user saw on the card. Marks given to the action,
  or taken from the last photo, never log by themselves.

### Fixed

- A photo with the tubes lying on their side read the chlorine across the
  glass of the tube and warned to shake it; the same photo turned or at half
  its size gave other values, one of them as a good reading.

## [0.8.19] - 2026-12-27

The alkalinity increaser, and the pump kept on while a product added by hand
mixes.

### Added

- **Alkalinity increaser as a product of its own.**
  `poolwise.log_manual_dose` takes `product: alkalinity_increaser` with
  `amount` in grams and an optional `time`, apart from the pH increaser.
  Its label dose (grams per 10 m³ for +10 ppm, 168 by default), its price
  and its package are set like those of the other products, and its cost is
  counted.
- **Estimated alkalinity.** The new `sensor.poolwise_total_alkalinity` is
  the last test plus what the increaser logged after it has added, and
  always says whether it is measured or estimated, with the date of the test
  and what was added. A new test replaces the estimate.
  `number.poolwise_reference_total_alkalinity` keeps only what was measured.
- **A suggestion to raise the alkalinity** (`alkalinity_up` in
  `sensor.poolwise_manual_suggestion`, a task and the card): below 80 ppm,
  towards 100 ppm, at most 15 ppm in one batch, only from a test of the last
  30 days, with its steps. With no recent test PoolWise asks you to measure
  (`measure_alkalinity`) and gives no amount. After a batch nothing more is
  suggested until a test made at least 24 hours later. Above 120 ppm it only
  informs.
- **The pump while a product added by hand mixes.** A poured product logged
  with the pump running asks that it stays on for 60 minutes from the time
  it was added (*Keep the pump on after adding by hand*; 0 turns it off). In
  cooperative mode that is a hold of its own (`manual_mix`), within the
  longest hold for a dose; otherwise a single notice says the pump may stop
  first and offers Boost. It never starts the pump, a safety stop comes
  first, and the hold is released at the end.
- The status card shows the alkalinity, measured or estimated, and logs the
  increaser with the suggested amount filled in.

### Changed

- The suggested acid dose and the Langelier index use the estimated
  alkalinity and say so. The automatic acid dose and what is learned (the
  volume, the response to the acid) keep using the measured alkalinity
  alone.
- The alkalinity increaser counts like the pH increaser for the pH: it ends
  the use of an older pH test, its readings are left out of the probe
  offset, and the pH increaser is not suggested for the 4 hours after it.
- With the alkalinity and the pH both low, the alkalinity goes first and the
  pH increaser waits for the new test, unless the pH is below 6.8 from a
  test or a trusted probe.
- A pool with no recent test of the alkalinity gets a task to measure it.

## [0.8.18] - 2026-12-25

A notice every 30 seconds after an update; notices that are said once.

### Fixed

- **A suggestion withdrawn and made again at every update.** After the
  update to 0.8.17 a notify action got a notice every 25 to 30 seconds for
  five minutes, two in turn: *add chlorine by hand* and *do not add what was
  suggested*. The free chlorine of that suggestion was guessed from the ORP
  and the pH of the probe, a new one still being validated. 0.8.17 reads
  such a probe for the suggestions, but the check that withdraws a
  suggestion still took a probe being validated for one no longer trusted.
  So each update withdrew the suggestion (and said so) and the next one
  made it again (and said so). A suggestion is now withdrawn only when a
  probe it came from is really of low confidence.
- **A large correction by hand no longer swings** between its amount and
  *measure with the kit first* when the amount wavers around the threshold:
  once decided, it holds until the amount is 10 % past it.
- **While a probe settles** after a start or a stop, the suggestions that
  were published stand instead of being worked out again from the value
  held from before, until a test, something added, a calibration, a mode or
  the pump changes.

### Changed

- **Notices are said once.** Each has a stable key and is sent again only
  when what it says really changes (another reason, or an amount more than
  20 % away) or once its reminder is due (12 h). What was sent is kept
  across restarts.
- **A suggestion waits 10 minutes** before it is sent; one that is gone
  before says nothing. A withdrawal is sent only for a suggestion with an
  amount that was sent, once, after the same wait, and not if the same
  suggestion is back by then.
- **At most 4 notices an hour** that are not critical; the rest go together
  in a summary at the end of the hour.
- **Quiet for 15 minutes after a start** for notices that are not critical.
- **Critical notices** (safety stop, interlock, pH or ORP alarm, empty
  bottle, a dosing pump that failed) skip the wait, the limit and the quiet
  time. Each is sent once for an incident; a new incident is always sent.
- **Notices held back survive a restart**: they are sent once the quiet time
  is over, if they still stand.
- **A suggestion that is gone before the summary** is left out of it.

### Added

- Diagnostic sensor `sensor.poolwise_notices`: the last notices sent and
  those held back or not sent, and why.

### Options

In *Environment and notifications*:

- *Reminder of a notice that has not changed*: 12 h.
- *Time a suggestion must stand before it is sent*: 10 min.
- *Most notices an hour that are not critical*: 4.
- *Quiet time after a start*: 15 min.

## [0.8.17] - 2026-12-25

One pH to work with, and offset samples that are of the water.

### Changed

- **Which pH, and which free chlorine, things are worked out from.** A
  water test used to come before the probe for a whole day in some cases
  (a new probe still being validated): a test of 7.1 of 22 hours earlier
  was used with 800 g of pH increaser added since and the probe, corrected
  and settled, at 6.85. One choice is now made for the suggestions by hand,
  the suggested doses, the pH that holds the chlorine back and the texts:
  1. a water test of the last hours (*Priority of a water test*, 3 h by
     default), with nothing added since that changes what it measured;
  2. the probe, corrected and settled (with flow, or at rest), unless its
     confidence is low;
  3. an older test, up to a day, only for a probe with no valid reading or
     of low confidence.

  Anything added after a test (acid or pH increaser for the pH, chlorine
  for the free chlorine; by a pump or by hand) ends its use, whatever its
  age. The free chlorine follows the same order, with the guess from the
  ORP in the place of the probe. The doses PoolWise gives by itself still
  come only from a reading of the probe settled with flow: a test never
  starts one.
- **A new probe being validated is read.** Its confidence is not low: its
  corrected reading is the pH suggestions are worked out from. Nothing is
  dosed from it by PoolWise until it is validated, as before.
- **Suggestions say where the pH comes from and how old it is**: "Low pH:
  6.85 (probe, corrected, 5 min ago)", "7.1 (test kit, 2 h ago)". The
  suggested acid dose has the attribute `ph_working_source`
  (`probe_corrected`, `probe_resting`, `estimated` or `kit`).

### Fixed

- **Offset samples that were not of the water.** The first reading of the
  history took in samples of the probe fitted before (the day it was
  fitted is only a date) and one that ended with the new probe standing in
  a calibration standard. Nothing read before the last calibration of a
  probe, or before a new probe was logged, makes a sample now, to the
  second; a sample tells when its readings began, so one that started
  before a calibration is dropped too. A sample with a reading outside the
  valid range of the probe, or for the pH outside 6.0 to 8.5, is dropped.
- **A calibration starts the learning again**: the samples of before it are
  dropped, and so is the reading at rest that was the reference.
- **A pH increaser added by hand** discards the sample it falls in, as a
  dose of acid does.
- **Learned again when updating.** What 0.8.16 learned is read again from
  the history once, by the new rules, and at any later start if a sample
  kept breaks them. The diagnostic sensor *Offset with the pump* keeps a
  `log` of it and says since when the probe counts (`water_since`).

### Options

- *Priority of a water test* (Chemistry: common rules): 3 h. 0: the probe
  always comes first when it has a valid reading.

## [0.8.16] - 2026-12-25

Probes that read more with the pump running than at rest.

### Added

- **Readings corrected for the pump (flow offset).** A probe in the pipe
  may read differently with water flowing past it: 7.33 with the pump
  running, 6.77 an hour after it stopped, with a test kit at 7.0 to 7.1.
  The reading at rest, once settled, is now the reference, and what the
  probe reads more with flow is taken off the readings with flow.
  `sensor.poolwise_ph` and `sensor.poolwise_orp` are the corrected value,
  and so is everything worked out from them: the doses of acid and
  chlorine, the pH that stops the chlorine, alarms, urgency, extra hours,
  suggestions by hand, the free chlorine estimated from the ORP, the
  comparison with the test kit and the health of the probe.
- **Phases and held values.** `running_settling`, `running_settled`,
  `resting_settling` and `resting_settled`. After a start or a stop the
  last corrected value is held and marked as an estimate until the reading
  settles (at rest: at least 60 minutes and no more drift, or 240 minutes).
  Doses are only worked out from a reading settled with flow; a suggestion
  by hand may use the reading at rest and says so. The reading at rest is
  followed up to the longest wait and kept afterwards: the water left in
  the pipe wanders by itself over the hours.
- **Learned by itself.** One sample for each stop, and for each start after
  a short pause, from settled readings on both sides with nothing dosed in
  between; the offset is the median of the last 7, with their spread. It is
  seeded from the history of the recorder (14 days, since the probe was
  fitted) the first time. An offset above its limit (1.0 pH, 100 mV) or too
  scattered (0.15 pH, 20 mV) is not applied: the probe counts as of low
  confidence and you are told.
- **Per probe: automatic, manual or off**, in the options (*Probes*) and
  with the new action `poolwise.set_flow_offset` (`probe`, `mode`, `value`,
  `relearn`), which returns the model. Automatic is the default, also on
  installations that update; *off* is the behaviour of 0.8.15.
- New attributes on the reading sensors (`raw`, `flow_offset`,
  `offset_mode`, `offset_samples`, `offset_spread`, `offset_learned_at`,
  `phase`, `estimated`) and a diagnostic sensor *Offset with the pump* for
  each probe.
- **Card.** The large figure is the corrected value; under it, in small,
  *probe 7.38 · correction −0.52*, or *estimated* and why (pump just
  started, pump just stopped). The detail of each probe shows the mode, the
  offset, the samples, their spread and the last one.

### Changed

- A pH test is compared with the corrected value. Two tests in a row that
  disagree with it ask to review the offset; a test never changes it.

## [0.8.15] - 2026-12-24

Readings taken while a probe was still coming back from a pump start, and
a photo of the kit that could only come from the camera.

### Fixed

- **A reading that still drifted after a pump start counted as valid.** A
  probe that jumps when the water starts to move (7.17 stopped, 8.02 five
  seconds after the start, an hour to settle at 7.40) was read at the 15
  minutes of flow as a pH of 7.6 to 8.4: acid, urgency and extra hours of
  circulation (*the chemistry needs a correction*) for a pH that was never
  in the water. Besides the minutes of flow, the reading now has to have
  stopped drifting: over 10 minutes, the median of the second half within
  0.02 pH (5 mV) of the first. A reading that never moved is valid as
  before; the wait ends at 90 minutes of flow at most.
- **"The probe is not trusted" for a probe that was only new.** The
  explanation now says *ORP 620: the probe is new and still has to be
  validated with the test kit; chlorine is not dosed until then*.
- **A test that checked nothing was dropped in silence**
  (`free_chlorine_comparison: skipped_no_ph`). The card and a notification
  now say *The free chlorine is only compared with the ORP probe if you
  also log the pH*, and the same goes for a test left out because product
  was added first or because no valid reading followed it.
- **The photo of the kit could only be taken with the camera.** *Choose
  photo* takes one from the photo library or the files, in the Companion
  apps and in mobile and desktop browsers.

### Added

- New status *Reading settling* (`reading_settling`), and
  the attributes `waiting_reason` and `settling` of `sensor.poolwise_ph`
  and `sensor.poolwise_orp`: why the reading does not count now, the drift
  measured and the one allowed. The gauge of the card says *still settling*.
- Options under *Chemistry: common rules*: *After a pump start: settled
  over* (10 min; 0 switches it off), *pH settled within* (0.02), *ORP
  settled within* (5 mV) and *longest wait* (90 min).
- `poolwise.log_water_test` returns, when asked, what became of each check
  (`comparisons`) and what to do when one checked nothing (`notes`).
- A photo of the kit is drawn upright from its EXIF data also by browsers
  that do not do it themselves, and a large one is made smaller before it
  is sent.

## [0.8.14] - 2026-12-24

A new probe judged worn by its first calibration, and a pump primed against
the interlock: what a day of maintenance showed.

### Fixed

- **A new probe came out worn (slope 42 %) from a good calibration.** The
  slope was worked out from the reading in pH 7 *before* that point was set
  and the readings of the other points taken *after* it, so the offset the
  midpoint corrected counted as a lack of slope. It is now measured from
  what the midpoint reads once set, each side by itself, and the lower one
  counts.
- **A reading that still drifted passed for a settled one.** Settled meant
  two samples within 0.02 pH over 30 s; a probe climbing 0.02 every 10 s got
  through. It now means 60 s within 0.01 pH (2 mV) from the lowest to the
  highest, over at least 3 new reports of the sensor. The saved defaults
  are migrated; values you chose are kept.
- **The reading after a point was taken too soon**, 10 s after the button,
  before the controller had published one. The assistant now waits for two
  new reports of the sensor.
- **A calibration of three points was logged as `high`** (its last point).
  It is one entry with its real kind: `two_point`, `three_point`.
- **New probe** did not keep the probe it retired when that one had no
  date of installation.
- **Discarding doses took the ones logged by hand with them.**
  `poolwise.discard_doses` now keeps the doses of `poolwise.log_manual_dose`
  unless called with `include_manual`.

### Added

- **The assistant asks, and never calibrates on a drifting reading.** After
  the longest wait it stops: *Keep waiting* (`poolwise.calibration_wait`,
  `button.poolwise_calibration_wait`), *Calibrate anyway* or *Cancel*.
- **A point that did not take is told.** Once set, the probe must read its
  solution within 0.1 pH (10 mV); the wait is tried once more and then the
  point is `failed`, not kept as calibrated.
- **Doubtful points never lower the health**: one set anyway, one that
  failed and one set by hand say nothing of the probe.
- **The first calibration of a new probe** clears the calibration of the
  controller first when it has a *clear calibration* button among the
  calibration buttons; without one, no slope is worked out from readings
  that still carry the calibration of the old probe. The slow first point
  of a probe out of its storage solution is not held against it.
- **Calibration buttons pressed by hand** during the assistant, or up to
  30 minutes after it, are seen: the point and the health are worked out
  again.
- **`poolwise.reassess_probe`**: the health and the recalibration interval
  worked out again from the last calibration, or set by hand with a reason
  that stays in the history.
- **A worn probe you keep**: mark *Replace the probe* as done and the card
  stops asking, until a later check confirms it.
- **`poolwise.set_probe_info`**: model, lot, date of manufacture and notes
  of the probe in use, without resetting it. The probe retired by *New
  probe* keeps its dates, type, details, last calibration and health.
- **Guided priming.** `poolwise.prime` and *Prime* on each bottle of the
  card: with the outlet confirmed to be in a container, the interlock lets
  that pump alone run with the filtration pump stopped, for 50 mL and
  3 minutes at most, and covers it again when the run ends or is stopped
  (`poolwise.cancel_prime`). The primed volume is not a dose: no
  statistics, no learning, no bottle. `poolwise.adjust_bottle` takes
  `wasted` for what was thrown away.
- **A safety stop that says why.** A pump switched on that draws nothing
  (its manual switch off, a tripped breaker) is told as such, once for each
  stop, with a visible warning and its *Acknowledge* button on the card;
  after acknowledging, the warning goes by itself when the pump starts and
  draws as usual.

### Changed

- New options, under *Probes: calibration, checks and tasks*: *New readings
  of the sensor* (3), *pH: point set within* (0.1), *ORP: point set within*
  (10 mV); *Settled for* is 60 s and *pH: settled within* 0.01 by default.
  Under *Chemistry*: *Priming: volume of a run* (50 mL) and *Priming:
  longest run* (3 min).

### After updating

- A probe judged worn by a calibration of an earlier version: call
  `poolwise.reassess_probe` with its `probe`.
- To have the first calibration of a new probe start from a cleared
  controller, add its *clear calibration* button to the calibration buttons
  of the probe.

## [0.8.13] - 2026-12-23

What is done by hand and was not written down: a test that was read and
never logged, a task ticked with nothing behind it, a filter washed without
telling.

### Added

- **A test read from a photo can always be logged.** After the analysis the
  free chlorine and the pH are in two fields, filled with what was read, to
  correct before *Log*. A photo that is not good says what failed and how
  to fix it (a reflection, little light, a shadow on part of the kit, a
  colour far from every strip, a reagent that is not mixed, a tube that was
  not found), and *Log* asks once more: *The photo is doubtful: log these
  values all the same?*
- **A doubtful reading is kept as such**
  (`poolwise.log_water_test` with `doubtful`) and counts for less when a
  probe is judged: the doubt of the kit is taken as twice as large, and it
  never places the curve of the ORP.
- **A shadow across the kit** is told apart from a dark photo and from a
  reflection.
- **Said in so many words.** *Logged: free chlorine 1.0 ppm, pH 7.40. Task
  closed.* after logging, and *The test has not been saved* when the panel
  is closed with a reading that was not logged.
- **Log by hand**, a button on the task that asks to measure and next to
  the probes: the free chlorine and the pH read on the kit, with no photo.
- **Have you cleaned the filter or the basket?** When the pump starts after
  a stop and draws more than *Cleaned filter: rise of the power that asks*
  (4 %; 0 to switch it off) over the end of the run before, with the same
  suction, PoolWise asks with a notification and a task with three answers:
  *Filter washed* (`poolwise.filter_cleaned` at the time the pump started),
  *Only the basket* (noted apart: the filter keeps its hours, the trend
  starts again) and *No*. With no answer in 24 hours it closes and nothing
  changes. The `poolwise.answer_filter_question` action answers it too.
- **`poolwise.filter_cleaned` takes a time** (`at`): the hours of pump
  since count, and what the power read since is taken as the clean filter.

### Changed

- **A task to measure marked as done with no test logged says so**: *No
  test has been logged: the task will come back in 12 h. Log it with the
  photo or by hand.* It was put off for 12 hours without a word.
- The photo analysis no longer refuses to log: `can_log` of its result now
  means a good reading, `doubtful` one that asks for the extra
  confirmation, and `values` is always given.

### Fixed

- A photo with a poor verdict showed the diagnosis and no way to log it, so
  a test that had been done was lost without a warning.

## [0.8.12] - 2026-12-23

The suction of the pump, the pool cleaner that hangs from it and the leaves
the wind brings. The chemistry, the interlock, the protocol with SolarSplit,
the safety rules of the suggestions and the thresholds of the weather
episodes are unchanged.

### Added

- **`select.poolwise_suction`** (*Suction*: skimmers, main drain, pool
  cleaner or mixed), to change when the valves are moved; also a small chip
  next to the pump on the status card and the `poolwise.set_suction`
  action. *Usual suction* in the options is where it starts, and it is
  remembered across restarts.
- **One clean-filter power for each position of the suction.** A change of
  position is never a dirty filter; a position with no baseline yet says
  `learning` until the first stable minutes of its first run. A position
  first used with a filter that is already dirty takes what the filter had
  lost into account.
- **`sensor.poolwise_filter_saturation_hours`** (*Filter: hours until
  saturated*): hours of filtration left until the dirty-filter threshold at
  the pace of now; unknown with no trend. The trend of the filter sensor is
  now `trend_percent_per_hour`, per hour of filtration.
- **A blocked or stuck pool cleaner.** With the suction on the cleaner (or
  mixed), a fall of the pump power of more than *Blocked cleaner: fall of
  the power* (5 %) within minutes that lasts *how long it has to last*
  (5 min) raises a notice and the task *Check the pool cleaner: it looks
  stuck or its mouth is blocked*, which closes by itself when the power is
  back. The slow fall of a filter that loads up is not a step.
- **A cleaner taking air.** Swings of the power of *Air in the line: swing
  of the power* (10 %) within *window* (5 min) raise a notice and the task
  *The pool cleaner is taking air*.
- **Check with a camera that the cleaner moves** (off by default): two
  images *Minutes between the two images* (10) apart every *Look at the
  cleaner every* (2 h of pump) and an AI task that says whether the cleaner
  changed its place; two answers of no in a row raise the task of checking
  the cleaner. No image is kept beyond its check. Without a camera or an AI
  task the option cannot be switched on.
- **`sensor.poolwise_pool_cleaner`**: fine, stuck or blocked, taking air,
  or not watched.
- **Wind with leaves.** *Measured gusts sensor* (empty by default) and
  *Wind with leaves: gusts* (35 km/h), apart from the strong wind threshold
  of the episodes. Measured gusts over it raise the task *Check the baskets
  and the pool cleaner* once the wind is over, once a day at most, and with
  the suction on the cleaner the filter is watched closer for 12 hours.
  PoolWise learns how much faster the filter loads up after windy days and
  uses it for the hours until saturated when the forecast brings such
  gusts; the history is in the diagnostics.
- **A line in the weather of the card** for forecast gusts over the leaves
  threshold, at a low level: *Wind with leaves tomorrow: check the pool
  cleaner afterwards*, and the `leaf_wind` attribute of
  `sensor.poolwise_weather_risk`.

### Changed

- **Cleaning mode with the cleaner always on the suction.** The vacuum
  steps ask for no valves, and the task after mud rain is *Check that the
  pool cleaner covers the floor*. The guided backwash is unchanged.
- **A finished backwash, or *Filter cleaned***, starts the baseline of the
  position of now again and marks the others to be learned at their next
  run.
- None of the notices about the cleaner stops the pump or the dosing, and
  none is repeated while its task is open.

### Fixed

- **The clean-filter power came out too low.** It was the mean of the
  first three whole runs after a cleaning, so runs in which the filter was
  already loading up pulled it down; and a run that was open when the
  filter was cleaned (the guided backwash, or *Filter cleaned* with the
  pump running) carried what it had measured with the dirty filter into the
  first run of the new baseline. A pump that drew 531 W and 518 W just
  cleaned ended with a baseline of 501 W. The baseline is now the first ten
  stable minutes of the first runs, a run that starts more than 2 % lower
  no longer counts as clean, and nothing measured before the cleaning is
  kept.
- **Deviation `unknown` and no trend for days.** The deviation waited for
  three finished runs after the cleaning plus one more, and the trend for
  four, counted against calendar days: a pool that runs once a day in
  winter showed nothing for most of a week. Both are now worked out as soon
  as the position of now has data: the deviation from the first stable
  minutes on, the trend after an hour and a half of filtration.

### Upgrade notes

- The baseline kept by an older version had no position and is learned
  again from the next run. If the filter is not clean then, the deviation
  is measured against how it is now until the next cleaning: press *Filter
  cleaned* after it.
- Set *Suction* to where your valves are before that run. The default is
  the skimmers.

## [0.8.11] - 2026-12-22

The weather at a glance, and an AEMET key that is hidden and told before it
expires. The detection of the episodes, their thresholds and what the plan
does about each one are unchanged.

### Added

- **Weather section on the status card.** One compact line with an official
  warning in force or the next episode within 48 hours, its icon and the
  colour of its level: *Mud rain: tomorrow 14:00–20:00 · plan adjusted
  (+1 h of filtration)*, *Orange warning for rain: today until 18:00*.
  Touching it opens every warning and episode, what PoolWise does about
  each one and the state of the sources. A source that fails or an AEMET
  key close to its date adds a discreet line. A long line is cut short with
  an ellipsis on a narrow card and read whole in the detail.
- **`binary_sensor.poolwise_weather_alert`** (*Official weather warning*):
  on while an official warning is in force for the zone, with the highest
  level and the list in its attributes.
- **Attributes of `sensor.poolwise_weather_risk`** for cards and
  automations: `next_episode`, `active_alerts`, `sources_ok`,
  `sources_failing`, `aemet_key_expires` and `aemet_key_notice`. Every
  episode also carries `actions` and `extra_hours`, and every warning its
  `area` when the source names it.
- **The AEMET key expires, and PoolWise says so.** The date is read from
  the key itself. *Warn before the AEMET key expires* (14 days by default,
  0 for no notice ahead) brings the task *Renew the AEMET key* and one
  notification. Once the key has expired, or AEMET answers 401 or 403,
  there is a repair, the source shows `key expired` or `key rejected` in
  the diagnostics, the log gets one line and AEMET is not asked again until
  the key changes, but for one look a day at a key that was refused. The
  other sources go on. A new key closes the task and the repair.

### Changed

- **The AEMET key is a password field** and the stored key is never sent
  back to the form: the description says only whether one is stored and
  until when. An empty field keeps the key; *Remove the AEMET key* deletes
  it.
- **`show_weather` of the status card** is now `auto` (the default),
  `always` or `off`. `true` and `false` still work, as `auto` and `off`.
  The line of the change of plan that stood with the tasks is now the
  *Weather* section.
- **The dose of the pH increaser shows its unit before saving.** Changing
  between a powder and the liquid no longer saves at once: the form comes
  back with the unit of the new product (g or mL per 10 m³) and its typical
  dose, to be replaced by that of the label. With the type left alone it
  saves in one step, as before.
- The address asked is no longer kept in the error of a weather source (the
  one of the dust forecast carries the rounded location), and the name of
  the warning zone stays out of the diagnostics.

## [0.8.10] - 2026-12-22

A liquid pH increaser, which must not be handled as a powder.

### Added

- **Liquid alkaline pH increaser** (*Options → Manual products → pH
  increaser*), next to the three powders. It is a caustic solution (sodium
  hydroxide, typically), so everything about it is different:
  - The label dose is in **mL per 10 m³ for +0.2** (350 mL by default, the
    usual 3.5 L per 100 m³); the powders stay in grams. The field shows the
    unit of the type chosen.
  - The suggestion and the task *Raise the pH* give millilitres, to the
    nearest 50 mL and in litres from 1 L, at most 0.3 pH at a time as
    before.
  - The steps: never dissolved or diluted; with the pump running, poured
    slowly in front of the return jets, away from the skimmers; gloves and
    goggles; never mixed with the acid or the chlorine nor added at the
    same time (at least 30 minutes apart and at different points); measure
    again after a few hours of filtration.
  - `poolwise.log_manual_dose` with `ph_increaser` takes its `amount` in
    millilitres, and a task marked as done logs millilitres.
  - Cost: the package is in litres and the price per litre. A size already
    set keeps its number.

### Changed

- Grams are not millilitres: when the pH increaser changes between a powder
  and the liquid and the label dose is left as it was, that dose is dropped
  and the typical one of the new product is used until you enter the label.

### Fixed

- Spanish texts of the cost options: the article now agrees with the
  package (*una garrafa*, *un envase*).

## [0.8.9] - 2026-12-21

What the pool costs, and the cheapest way of keeping the water well. Cost
never lowers quality: safety, hot water and the quality of the water still
come first, and among the ways of keeping the water well PoolWise chooses
the cheapest. With no prices nothing changes. The whole story is in
[Cost](docs/cost.md).

### Added

- **Electricity prices** (*Options → Cost*): a sensor, or a fixed price,
  for what you pay and for what your surplus is paid at. Sensors with the
  attributes `price_00h` … `price_23h` give the prices of the whole day.
  The solar energy the pump uses is valued at the surplus price, not at
  zero. The split between grid and sun comes from an optional grid power
  sensor, or from what SolarSplit says about the pump.
- **Product prices**: a price and a package size number for the acid, the
  liquid chlorine, the granular chlorine, the tablets and the pH increaser,
  with the price per unit in their attributes; or an entity of yours with
  the price.
- **Cost sensors** with long-term statistics: cost today, this month and
  this year, electricity and product of today, energy of the pump and its
  solar share, and the mean daily cost of the last 30 days. Every dose of a
  dosing pump, every product logged by hand and every task marked as done
  is counted. The diagnostics carry the breakdown.
- **Cheapest hours**: the guaranteed hours the sun does not cover go in the
  cheapest hours before the deadline, and the explanation says which. With
  SolarSplit the protocol is unchanged: SolarSplit places them and PoolWise
  prices and explains its plan. Without it,
  `sensor.poolwise_cheapest_hours` and `binary_sensor.poolwise_cheap_hour`
  give the plan to whoever runs the pump.
- **The cheapest alternative by hand**: liquid and granular chlorine for
  the same rise carry their cost (`cost_eur`) and the cheapest is marked.
  The estimated cost of a shock is in its explanation.
- **Hours against chlorine**: PoolWise records hours, chlorine, temperature
  and UV every day and, once it can tell how much chlorine an hour more
  saves, adds hours when they are cheaper than that chlorine. It only adds,
  within the maximum (`sensor.poolwise_hours_chlorine_balance`).
- **Status card**: a cost line (today and this month, electricity and
  product, solar share; `show_cost`) and the cheapest alternative in the
  block of what to add by hand.

### Changed

- A pump run asked for only to dose waits for a cheaper hour when one comes
  within three hours and the reading is not far out of range.

### Fixed

- **The forecast at startup.** After a restart the weather forecast was
  asked for before the weather entity was loaded, and not again until an
  hour later. PoolWise now waits for Home Assistant to start and for the
  entity to exist, and a query that fails is tried again after 30 seconds,
  2 minutes and 10 minutes, with a single warning in the log.

## [0.8.8] - 2026-12-21

Two fixes: long tasks no longer run past the status card, and a large dose
by hand is never suggested from a probe that nothing has confirmed.

### Changed

- **A large dose by hand waits for a reference.** A suggestion to add
  chlorine (liquid, granular or tablets), acid or pH increaser by hand that
  is worked out from a probe alone, and is larger than the share of the
  daily limit that makes a correction a large one (*Large correction from*,
  50 % by default), now becomes "measure with the kit", with no amount,
  unless that probe has a reference of the last 24 hours (a kit reading or
  a check that agreed). The task is the check of the probe, and it says
  why. With a recent reference, or for a small dose, the amount is given as
  before; an amount worked out from the kit itself never waits. Automatic
  corrections already waited since 0.8.5; suggestions by hand did not, so
  an ORP probe that read low with the chlorine in range could ask for a
  large dose once the last kit reading was more than a day old. The pH
  increaser has no daily limit: the same share of the most that is
  suggested at once (0.3 pH) is used. Setting *Large correction from* to 0
  turns this off, as for the automatic corrections.
- **Done only logs the dose that stands.** Marking a task to add a product
  as done works the suggestion out again first. If PoolWise no longer asks
  for that dose, nothing is logged and the task is closed; if the amount
  has changed, nothing is logged, the task shows the new amount and you
  are asked to mark it again. Both say so in the error shown by Home
  Assistant. What you did add can always be logged with
  `poolwise.log_manual_dose`.

### Fixed

- **Tasks on the status card.** The title of a task was drawn inside a chip
  that could not wrap, so a long one ran past the right edge of the card,
  on a phone and on a desktop. The title is now plain text that wraps, with
  a coloured mark on its left and the description under it. A first line of
  the description that repeats the title is left out. The other rows with
  text that can be long (weather plan, calibration, cleaning mode, pool
  care, by hand) break long words, and no chip is wider than the card.

## [0.8.7] - 2026-12-21

Weather episodes and a cleaning mode: PoolWise sees heavy rain, storms, mud
rain, wind, heat and frost coming, changes its plan before, during and after
them, and guides you through the vacuum and the backwash.

### When updating

- With a weather entity already set, the episodes work at once with the
  default thresholds. The dust forecast (Open-Meteo, no key) is on by
  default and sends the location of Home Assistant rounded to about one
  kilometre; turn it off in *Options → Weather episodes* if you prefer.
- **A thunderstorm stops the pump and the dosing** while it lasts (option
  *Stop during a thunderstorm*, on by default).
- Official warnings need an entity (for example MeteoAlarm) or your own
  AEMET OpenData key and warning zone: set them in *Options → Weather
  episodes*.
- Without a cover you are never asked to cover the pool. If you have one,
  turn on *I have a cover*.
- Set *Time to vacuum*, *Backwash time* and *Rinse time* for your filter in
  *Options → Cleaning mode* (3 h, 120 s and 30 s by default).

### Added

- **Weather episodes**: heavy rain, thunderstorm, mud rain, strong wind,
  heat and frost, each with a level, a start, an end, its sources and a
  reason to read. `sensor.poolwise_weather_risk` lists them, the maintenance
  calendar shows them and the status card says *Plan adjusted: …*.
- **Sources**, all optional: the hourly and daily forecast of the weather
  entity, official warnings from entities and from AEMET OpenData, and dust
  and aerosol optical depth from Open-Meteo Air Quality (CAMS). A source
  that fails is left out, shown in the diagnostics and logged once.
- **Mud rain**: dust above a threshold (100 µg/m³) within a few hours of
  rain. Dust alone is not mud rain. One that could not be measured is asked
  about with one touch.
- **The plan around an episode**: chlorine towards the top of its range
  before rain or heat, no dosing while it rains, the pump and the dosing
  stopped during a thunderstorm, more filtration hours afterwards inside the
  energy policy, and frost protection from the forecast.
- **Tasks**: clean the filter before, empty the skimmer baskets and check
  the water after, vacuum the pool after mud rain, backwash the filter, and
  cover the pool for those who have a cover.
- **Cleaning mode**: guided vacuuming (through the filter or to waste) with
  the pump held running and no dosing, and a guided backwash and rinse in
  which the pump is stopped before every move of the multiport valve.
  `sensor.poolwise_cleaning_assistant`, seven buttons and the actions
  `poolwise.start_cleaning`, `poolwise.cleaning_next`,
  `poolwise.stop_cleaning` and `poolwise.report_mud_rain`.
- **Learning per episode**: the fall of the ORP, the change of the pH, the
  rain, the drop of the pump power and the extra hours of each episode are
  kept, and their mean by kind and level sizes the next adjustments.
- Status card: the line with the change of plan, the step of the cleaning
  mode with its buttons, and buttons on the tasks to start the cleaning mode
  or a guided backwash.
- Options *Weather episodes* and *Cleaning mode*.
- [Weather episodes and the cleaning mode](docs/weather.md), with the state
  of each source today.

### Changed

- After mud rain the pH is watched for three days: a rise of 0.15 asks for a
  check with the kit.
- The task to clean the filter points to the guided backwash.

## [0.8.6] - 2026-12-21

The test kit read from a photo: take a photo of the comparator kit from the
card and PoolWise tells the pH and the free chlorine, with their doubt, and
logs them when you say so.

### When updating

- Nothing changes until you use it. The status card shows a new button,
  *Analyse kit photo*, next to the task that asks to measure and with the
  probes.
- The first photo asks where the tubes and the strips are; the next ones
  propose those marks.
- The scales are the ones of the usual comparator (chlorine 0.3 0.5 1.0 1.5
  3.0 with OTO, pH 6.8 7.2 7.6 7.8 8.2 with phenol red). If your kit prints
  other values, set them in *Options → Test kit: reading it from a photo*.

### Added

- **Analyse kit photo** on the status card: opens the camera of the phone,
  sends the photo to PoolWise through the authenticated websocket of Home
  Assistant, lets you mark the tubes and the strips, shows the reading and
  logs it with one touch. Tips for the photo are shown before taking it.
- **Colorimetry inside Home Assistant**, with Pillow and numpy only: white
  balance with the white of the kit, the median colour of each zone in
  CIELAB without printed text and reflections, CIEDE2000 against every
  strip and interpolation between the two neighbours (hue for phenol red,
  b* for OTO, a* for DPD), with the doubt of the reading.
- **Quality control**: a photo too dark or burnt, with a reflection on a
  zone, with strips that cannot be told apart or with a tube that matches
  nothing on its scale asks for another photo and cannot be logged.
- **Warnings**: much chlorine (phenol red reads false from about 3 ppm) and
  a chlorine tube that is not mixed (*shake it*).
- **An AI task as a second reading** (optional): the photo is sent with
  `ai_task.generate_data` and both readings are shown; the reading can be
  logged only when they agree within the doubt of the kit.
- **Kit profiles**: OTO and phenol red (default) or DPD and phenol red, with
  editable scales.
- Action `poolwise.analyze_kit_photo`, for automations: the photo of an
  image or camera entity or of a media file; returns the reading.
- `poolwise.log_water_test` takes `source` (`kit`, the default, or
  `photo`), kept with the check in the history of the probe
  (`last_checks` of the health sensors).
- Options *Test kit: reading it from a photo*: kind of kit, chlorine and pH
  scales, AI task, log by itself when both methods agree (off), minutes to
  keep the photo (0).

### Privacy

- A photo is held in memory until it is logged or discarded, 15 minutes at
  most, and is never written to the configuration folder. Without an AI
  task it never leaves Home Assistant.

## [0.8.5] - 2026-12-21

PoolWise as an expert that looks after the pool by itself and asks you only
for what it cannot do: a calibration assistant that also tells how worn a
probe is, the history of each probe, the validation of a new one, checks
against a reference only when there is a reason, one list of tasks for you
and a maintenance calendar.

### When updating

- **The fixed kit reminders are gone** (option *Kit check reminder*). A
  check against a reference is asked for only when there is a reason: a new
  or recalibrated probe, something that does not add up, a large correction,
  or a long time without a reference (14 days at first, doubling every time
  the probe agrees, up to 60 days for a laboratory probe and 30 for any
  other).
- **A large correction waits for a check.** An automatic correction larger
  than half the daily limit of its product waits, with the status
  `awaiting_check`, until the probe has been checked in the last 24 hours
  (the kit or a standard solution). Set *Large correction from* to 0 to turn
  it off.
- **A new probe is validated before it doses.** After *New probe* nothing
  is dosed from it until it is calibrated and has agreed twice with a
  reference over at least 3 days; the mode it had comes back by itself.
- **A calibration logged by a button or by hand asks for a check to
  confirm it.** The assistant reads the probe after each point and does not.
- **The comparison with the kit allows for its own doubt** (0.2 pH and
  0.5 ppm by default): a pH reading 0.25 away from the kit is no longer
  decalibrated, one 0.4 away still is.
- **A pH below its range now asks for a pH increaser by hand**, with the
  grams, from a trusted probe or a recent test. Before, a pH of 7.0 with the
  range at 7.2–7.6 asked for nothing.
- New options: *Configure → Probes: calibration, checks and tasks*, and the
  pH increaser in *Manual products*.

### Added

- **Calibration assistant** (`poolwise.calibrate_probe`, buttons
  *Calibrate probe*, *Check in pH 7*, *Calibration: next step* and
  *Calibration: cancel*, sensor `calibration_assistant`). It tells each
  step, waits for a stable reading in each solution (pH 7 first, then 4, and
  10 if asked; the ORP solution of the options), presses the calibration
  button of the controller and reads the probe again. A reading that does
  not settle within 10 minutes is reported as a slow probe: go on with it or
  cancel. Meanwhile the product is not dosed and the pump is kept stopped
  (a safety stop `probe_maintenance`, told to SolarSplit in a cooperative
  session), released at the end or on cancel. The check mode compares the
  reading in a standard solution with its value, a better reference than any
  kit.
- **Health of each probe** (`sensor.poolwise_<probe>_health`: good, fair or
  worn) from the readings before each point: the offset at the midpoint, the
  slope between two points and the response time. A worn probe lowers the
  confidence to medium, is calibrated twice as often and gets the task
  *Replace the probe*.
- **History of each probe** in the attributes of its health sensor and in
  the diagnostics: probes fitted and retired, every calibration with its
  readings, every check against a reference.
- **Recalibration interval that follows the probe**: shorter when the checks
  show a drift, up to half again the usual one when the probe stays put,
  shorter when it is fair or worn (`interval_days` and `interval_reason` on
  the days-until-recalibration sensor).
- **Tasks for you**: `todo.poolwise_tasks` and `sensor.poolwise_open_tasks`.
  Everything PoolWise needs from you becomes a task that says what, how much,
  why and how: add acid, chlorine, tablets or a pH increaser by hand, take a
  tablet out, check or measure, calibrate or replace a probe, clean the
  filter, change a bottle, look at a dosing pump that does not inject. The
  tasks close by themselves when PoolWise sees them done; marking one as done
  logs the suggested amount. A new task is notified once (unless its matter
  already has a notice) and reminded every 24 hours while open.
- **Maintenance calendar** (`calendar.poolwise_maintenance`): calibrations,
  end of life of each probe, the next cleaning of the filter, bottles and
  tablets that run out, planned checks and the days of a validation.
- **pH increaser** as a manual product (sodium carbonate, sesquicarbonate
  or bicarbonate, with the dose of the label), loggable with
  `poolwise.log_manual_dose`. With trichlor tablets in the floater the
  suggestion also asks to take one out.
- `poolwise.new_probe` takes the `probe_type` and the `model` of the new
  probe.
- The status card shows the tasks with a *Done* button, the step of the
  calibration assistant with its buttons, and the health of each probe.

## [0.8.4] - 2026-12-20

A safety fix: a decalibrated pH probe that read 8.28 in water at pH 7.0 made
PoolWise suggest more than four litres of acid by hand.

### When updating

- **No dose is worked out from a probe that is not trusted any more**: one
  of low confidence, decalibrated or not, or one whose calibration is
  overdue. Its product is not dosed by PoolWise, the *Dose suggested* button
  refuses and no amount is suggested by hand, until the probe is calibrated,
  checked in a standard solution or replaced.
- **A probe whose calibration is overdue now stops its product.** Before it
  only lowered the confidence to medium. Calibrate it and log it with
  `poolwise.log_calibration`, or check the date and the interval in
  *Configure → Probes*.
- **Acknowledging a probe no longer doses its product again.** The button
  stops the reminders and lets you give a dose of a volume of your own with
  `poolwise.dose`; nothing is worked out from the probe.
- **The option *With a probe that is not trusted* is gone**: *minimum doses
  only* dosed on a reading that could not be trusted. A saved value is
  ignored.
- **A free chlorine test within its range closes the chlorine suggestion**,
  however low the ORP reads. Before, a low ORP still asked for the rise up
  to the target.
- `poolwise.log_water_test` and `poolwise.reference_reading` no longer fail
  with the pump stopped.

### Fixed

- **Suggestions by hand from a decalibrated probe.** A test of the last 24
  hours stands in for a probe that is not trusted: the pH of the kit for the
  acid, its free chlorine for the chlorine. With the kit in range nothing is
  suggested. With no recent test the suggestion is `measure`: measure with
  the kit and log it, and recalibrate the probe, with no amount.
- **An open suggestion is closed as soon as its probe stops being trusted.**
  If it had been notified, a notice says not to add what was suggested.
- **No automatic shock on the low ORP of a probe that is not trusted.**

### Added

- **The free chlorine of the kit checks the ORP probe.** With a pH that can
  be trusted PoolWise works out the ORP that chlorine stands for, with the
  default curve or the one learned from your tests. A reading further than
  *ORP deviation from the free chlorine of the kit* (150 mV, in *Configure →
  Probes*) from it marks the ORP probe as decalibrated, with the usual
  notice. With less than 0.5 ppm only a reading that is too high counts. A
  test that fails the probe does not move the learned curve.
- **Tests entered without flow.** They are kept with their time and used at
  once for the suggestions and the Langelier index. The comparison with the
  probe waits for the next valid reading with flow, for up to 3 hours and
  only if nothing was dosed in between; the attributes
  `reference_comparison` and `free_chlorine_comparison` of the confidence
  sensors say what happened.
- `sensor.poolwise_manual_suggestion` has the state `measure`; the card
  shows it with its steps and no amount.
- Attributes `unreliable` in the confidence sensors, `ph_source` in
  `sensor.poolwise_acid_suggested_dose` and `probe_unreliable` with the
  reason `probe_not_trusted` in both suggested dose sensors.

## [0.8.3] - 2026-12-20

### Fixed

- **A notice raised while Home Assistant was starting could be lost.** With
  a script or a phone as the notify action, PoolWise could send the notice
  before that action was loaded: the log said *Notify action … does not
  exist* and the notice was marked as sent, so nothing arrived until the
  reminder 12 hours later. Now every notice waits until Home Assistant has
  started. A notify action that does not exist yet or that fails is tried
  again after 30 seconds, 2 minutes and 10 minutes; only then the notice is
  shown as a persistent notification, with one warning in the log.
- **`notified_at` of `sensor.poolwise_manual_suggestion` is set only once
  the notice has been delivered.** After a notice that ended as a persistent
  notification it stays empty, and the next try is the reminder.

### Changed

- The notify action is called and waited for, so an error inside it (a
  script that fails) also counts as a failed delivery.
- The suggestion to add chlorine by hand has its own persistent notification
  instead of sharing one with the tablets and shock suggestions.

## [0.8.2] - 2026-12-20

Whenever the water needs chlorine and PoolWise is not going to dose it by
itself, it now says how much to add by hand, in which order and how.

### When updating

- **You may get a notice to add chlorine by hand** where there was none: with
  the ORP under its range, or a free chlorine test under the recommended
  minimum, and the chlorine in *off* or *shadow* mode, blocked, with an empty
  bottle, out of service or out of its limit for the day. It is said once and
  reminded every 12 hours; logging the dose with `poolwise.log_manual_dose`
  closes it.
- **`sensor.poolwise_chlorine_suggested_dose` is no longer unknown without a
  free chlorine test**: the free chlorine is then estimated from the ORP and
  the pH, and the attribute `free_chlorine_source` says so. The *Dose
  suggested* button of the chlorine is not affected.
- **The default free chlorine target is 2 ppm** (it was 1.5). A value you
  saved in *Configure → Dose ratio and learning* is kept.
- **The option *Suggest granules below* is gone.** Granules are now one of
  the three forms of every suggestion. Its place is taken by *No chlorine
  below* (450 mV), the ORP under which the water is taken to have no free
  chlorine.
- `sensor.poolwise_manual_suggestion` has the new states `acid` and
  `acid_then_chlorine`, and `liquid` now means liquid chlorine with its
  amount. Each suggestion carries `product` and `steps`.
- With too much stabiliser the granules suggested are no longer swapped for
  calcium hypochlorite: stabilised granules and tablets are left out.

### Added

- **A dosing pump out of service**: `switch.poolwise_acid_out_of_service`
  and `switch.poolwise_chlorine_out_of_service`. While one is on that product
  is never dosed automatically and counts as not available for the
  suggestions; turned off, the mode it had comes back. It survives a restart.
- **Chlorine by hand whenever it is needed**: the amount as liquid chlorine
  (mL, with the concentration and density configured), as granules (g) and as
  tablets for the floater, with the pH first when it is above its range, the
  safety steps and a notice with a reminder every 12 hours.
- **Free chlorine estimated from the ORP and the pH** when there is no test
  of the last 24 hours: a cautious default table, moved to what the pool
  does by the free chlorine tests logged while the probes read. Under *No
  chlorine below* the water is taken to have none.
- New attributes on `sensor.poolwise_chlorine_suggested_dose` (target,
  free chlorine and its source, grams of available chlorine, the same in
  granules and tablets, pH, steps) and on the status sensors of both
  products (`out_of_service`, `available`, `unavailable_reason`).
- The status card shows the suggestion by hand with the amount standing out
  and the steps in order.

### Changed

- A pump whose doses had no effect, whose last dose the scale did not
  confirm or whose bottle is empty counts as not available for the
  suggestions, like one in *off* or *shadow* mode.
- `CONCENTRATION_PARTS_PER_MILLION` and `get_astral_location`, which Home
  Assistant removes in 2027.8 and 2027.7, are replaced by
  `UnitOfRatio.PARTS_PER_MILLION` and `get_astral_observer`, with a fallback
  for the Home Assistant versions that do not have them yet.

## [0.8.1] - 2026-12-20

PoolWise now works out by itself the hours the pool needs from the quality
of the water and the weather of the day, explains them in one line, and lets
you force other hours for as long as you want.

### When updating

- **The filtration mode keeps what you had, under a new name.** *Smart*
  becomes *Automatic*, *Smart (shadow)* becomes *Automatic (shadow)* and
  *Basic* stays *Basic (T/2)*. Nothing else of the configuration changes.
  Automations that set `select.poolwise_filtration_mode` to `smart` or
  `smart_shadow` have to use `automatic` or `automatic_shadow`.
- **New installations start in Automatic.** An installation that was in
  *Smart (shadow)*, the old default, stays in shadow: the automatic hours
  are shown (attribute `automatic_hours` of
  `sensor.poolwise_guaranteed_hours` and a sentence in the explanation) and
  the basic rule is applied. Set the mode to *Automatic* when you want them
  applied.
- **In Automatic the hours can be higher than the basic rule** on sunny or
  hot days and when the water asks for it, and up to one hour lower after
  several stable days. They stay between the minimum and maximum hours.
  The coefficients are in *Configure → Automatic hours*.
- **For the weather factor** set the sensors of your station (air
  temperature, irradiance in W/m², UV index) or a weather entity in
  *Configure → Environment*. Without any, the automatic hours are the base
  plus the quality adjustment.
- The reason of the hours is `automatic` in the Automatic mode and `manual`
  in the manual one; the reason of the base is in the new attribute
  `base_reason`.
- `sensor.poolwise_irradiation_today` now resets when the filtration day
  starts (midnight by default) instead of at midnight.

### Added

- **Filtration modes**: Automatic (default), Automatic (shadow), Basic (T/2)
  and Manual, in `select.poolwise_filtration_mode`.
- **Automatic hours**: base × weather factor + quality adjustment, between
  the minimum and maximum hours and never under one full turnover nor the
  winter hours.
  - The weather factor grows with the sun (the irradiation of the day in
    kWh/m² with an irradiance sensor, else the highest and mean UV index)
    and with the highest and mean air temperature, from what was measured
    today and the forecast for the rest of the day. Its coefficients are
    options, and the model adjusts it for each kind of day with the hours
    that kept the pH and the ORP stable.
  - The quality adjustment adds hours with a low or falling ORP, a pH out of
    range, bathers, recent rain or high cyanuric acid, and takes up to one
    hour away after several stable days. A chemical correction that already
    fits in those hours adds nothing more.
  - During the day the hours rise only as far as they still fit before the
    deadline; the rest goes to the maximum hours. What was guaranteed with
    time ahead is not taken back.
- **Manual mode**: `number.poolwise_forced_hours`,
  `select.poolwise_forced_duration` (until changed, today only or a number
  of days) and `number.poolwise_forced_days`. The forced hours replace the
  guaranteed ones and the maximum is them plus the solar extra; when they
  end PoolWise goes back to the mode in use before and notifies.
  `switch.poolwise_manual_quality_extras` (on by default) lets the urgent
  chemistry add hours over them.
- Actions `poolwise.set_filtration_hours` and `poolwise.resume_auto`.
- **The breakdown of the hours** in the attributes of
  `sensor.poolwise_guaranteed_hours`: mode, base, weather factor and what it
  was worked out from, quality adjustment and its reasons, limit applied,
  forced hours and until when, and a one-line summary.
- **Weather**: the forecast of the weather entity is used for the rest of
  the day and for tomorrow. New sensors `sensor.poolwise_uv_max_today`,
  `sensor.poolwise_air_temperature_max_today`,
  `sensor.poolwise_forecast_tomorrow` and `sensor.poolwise_weather_source`
  (the source in use of each variable).
- Options section *Automatic hours* with the coefficients of the weather
  factor and the limits of the quality adjustment.
- The status card tells in one line why today has its hours, and shows the
  manual mode and until when.

### Changed

- `sensor.poolwise_tomorrow_hours` follows the filtration mode: the
  automatic hours with tomorrow's forecast, or the forced hours.
- `sensor.poolwise_smart_hours` is now named *Learned base hours*.
- The help of the Environment options says which source is used for each
  variable: your own station first, the weather entity as backup and
  forecast.

## [0.8.0] - 2026-12-20

PoolWise can now talk to SolarSplit through its coordination protocol and
ask for the pump when a dose, a reading or the frost cannot wait, and it
takes care of more of the pool: water balance, probes that drift, the
filter, frost, shock chlorination and chlorine added by hand.

### When updating

- **Nothing changes until you turn something on.** Cooperative mode, frost
  protection and the automatic shock are off by default, and without them
  PoolWise works with SolarSplit through its entities exactly as in 0.7.5.
- **To use cooperative mode** you need SolarSplit 0.13.0 or later: turn on
  *Cooperative mode* in SolarSplit, and here in *Configure → Energy
  coordination (SolarSplit)*. Keep the entities of the pump's load set in
  SolarSplit: they are used whenever the session is not cooperative.
- **With a pump flow set**, the guaranteed hours can rise: they no longer go
  below one full turnover of the water a day (reason `turnover`). Set
  *Minimum turnovers a day* to 0 in *Configure → Good practice* to keep the
  hours of the rule alone.
- **With a scale under a bottle**, a dose that does not leave the bottle is
  now stopped, not counted, and the product is blocked until *Resume* is
  pressed. Raise *Scale tolerance* if your scale is slow or coarse.
- The status card gets a *Pool care* block; `show_care: false` hides it.
- New entities appear on the device. Those that need an optional source
  (pump power, air temperature, a chlorine pump) only exist with it.

### Added

- **Cooperative mode with SolarSplit** (off by default), as a participant
  of the SolarSplit coordination protocol with the profile of a relay load:
  hello, heartbeat and bye, the states `independent`, `proposed`,
  `cooperative` and `degraded`, a repair notice when it is available and
  one when no protocol version is shared, and `sensor.poolwise_coordination`.
  [docs/coordination-protocol.md](docs/coordination-protocol.md) is the same
  file as in SolarSplit and TankWise.
- In a cooperative session PoolWise sends the need of the day and its
  urgency (kind `water_quality` or `frost`) as messages, and asks for the
  pump with a reason: Boost, a dose by hand with the pump stopped, a fresh
  reading after 12 hours without one, a shock and frost. It never touches
  the pump nor the *Manage* switch; cancelling Boost cancels its request.
- **Holds for the doses**: when a dose starts PoolWise asks SolarSplit not
  to stop the pump for the dose, its mixing wait and the check reading, up
  to *Longest hold for a dose* (60 min). A dose that could not end before an
  announced stop is not started. A request refused or a hold broken means no
  dose, and the reason is in the explanation, in the `refusal` attribute of
  `sensor.poolwise_<product>_dose` and on the card.
- **Chlorine at dusk** (cooperative mode, on by default): the automatic
  chlorine waits for the sun to go down, and asks for a pump run then if
  none is planned.
- **Energy policy** (`select.poolwise_energy_policy`): *Automatic*, *Quality
  first* or *Saving*, with the thresholds of "very bad water" (pH above 7.8
  or ORP below the range, by default).
- **A scale confirms each dose** (optional): weight against volume ×
  density, with a tolerance; and what is left in the bottle from the weight,
  with the empty weight of the bottle set.
- **Probes that are not trusted**: a binary sensor per probe, a notice that
  says which probe, why and what to do, a reminder every 24 hours, an
  *Acknowledge* button to dose anyway, and a weekly reminder to compare with
  a test kit.
- **Minimum recirculation**: with a pump flow, at least one turnover a day.
- **Frost protection** (off by default): the pump runs below 3 °C of air,
  with hysteresis; a run request with the reason `frost` in cooperative
  mode, its own switch otherwise.
- **Water test and balance**: `poolwise.log_water_test`, the Langelier index
  (target −0.3 to +0.3, a warning outside ±0.5), the free chlorine the
  stabiliser asks for and a warning above 50 ppm of cyanuric acid, numbers
  for calcium hardness and dissolved solids, and a reminder to test every
  14 days.
- **Shock chlorination**: `poolwise.shock`, its buttons and sensor, and an
  optional automatic mode after heavy rain, many bathers, a heat wave or a
  low ORP that lasts; with the pH in range first, at night, and never over
  the daily limit unless confirmed.
- **Safe to swim** binary sensor, with its reasons.
- **Heavy rain**: more hours that day and a fresh pH and ORP reading.
- **The filter**: hours since it was cleaned, a *Filter cleaned* button, a
  reminder every 40 hours of pump or by pressure; and, with a power sensor
  on the pump, the clogging of the filter (a drop of 8 % against the
  clean-filter power), a mechanical problem (a rise of 12 %) and **a pump
  that moves no water** (under 40 % or 50 W), which stops the peristaltic
  pumps and the pump at once until it is acknowledged.
- **Chlorine added by hand**: tablets and granules in
  `poolwise.log_manual_dose`, the tablets in the floater and when to
  replenish them, suggestions with the amount, no stabilised chlorine above
  the cyanuric acid limit, and their effect on the stabiliser and the
  hardness in the model.
- `sensor.poolwise_<product>_best_time`: the part of the day in which the
  doses of each product work best, from the doses checked.
- The status card shows all of it in a *Pool care* block.

### Changed

- `binary_sensor.poolwise_<product>_blocked` is also on, with the reason
  `scale_unconfirmed`, while a dose the scale did not confirm waits for
  *Resume*.
- A dose by hand that is cut because the pump was stopped for safety ends
  with an error that says so.
- The days with chlorine added by hand are left out of the learned chlorine
  demand.

## [0.7.5] - 2026-12-17

The chemistry urgency no longer asks for guaranteed hours that cannot be
done before the deadline, and every boost says why it started and ended.

### When updating

- Nothing to configure, and no new option.
- If SolarSplit runs the pump, nothing changes in its configuration: the
  guaranteed hours it reads simply stop rising late in the day above what
  is possible.

### Fixed

- **Guaranteed hours raised in mid-afternoon above what could be done.** A
  correction that did not fit in the hours of the day added its extra hours
  to the guaranteed hours whatever the time. On a winter day with a rule of
  2 hours and the deadline at 17:00, an urgency at 15:37 raised them to
  3.5 h with 1 h 23 min left: the pump ran all that time and the day still
  ended unmet, with 3.38 h. Now only the part of the extra that still fits
  before the deadline is guaranteed (the hours already filtered plus the
  time left, less a quarter of an hour of margin, rounded down to the half
  hour): 3 h in that case. What does not fit, and everything asked after
  the deadline, goes to the maximum hours only, to run on surplus. The
  guaranteed hours never go below the rule of the day, and what was added
  to them earlier in the day stays. `binary_sensor.poolwise_urgency` itself
  works as before.

### Added

- `sensor.poolwise_guaranteed_hours` explains where its hours come from:
  `rule_hours`, `rule_reason`, `urgency_hours_guaranteed` and
  `urgency_hours_to_maximum`. `binary_sensor.poolwise_urgency` has
  `extra_hours_guaranteed` and `extra_hours_to_maximum` too.
- **Every boost says why it started and why it ended.**
  `binary_sensor.poolwise_boost_active` has `start_cause` (`button`,
  `action` or `manual_dose`) and, for the last boost, `last_started_at`,
  `last_ended_at`, `last_start_cause` and `last_end_cause` (`ended`,
  `cancelled_button`, `cancelled_action` or `ended_while_stopped`). The
  same is logged at `info` level, with a line of its own for a boost
  resumed after a restart.

### Changed

- At start-up, the saved times of a boost that was not running are dropped
  when they are read, so that only a boost saved as running, with its end
  still ahead, can ever be resumed. This was already what happened (a
  cancelled or finished boost was never started again); it is now explicit
  and covered by tests.

## [0.7.4] - 2026-12-17

The dose animation no longer freezes on a tablet that can draw it, and the
correction behind the urgency counts every dose of the day.

### When updating

- Nothing to configure, and no new option.
- In the `corrections` attribute of `binary_sensor.poolwise_urgency`,
  `today_ml` and `doses_today` are now what was dosed today. What they held
  before (the part of the correction the daily limit still allows, and its
  doses) is in `allowed_today_ml` and `doses_left_today`.
- Clear the cache of the browser or of the kiosk app to get the new card.
  If a tablet still stills its bubbles, `force_animation: true` on the card
  (*Always animate at this level* in the visual editor) keeps them moving,
  and the attributes `data-animation-*` of the card say what it measured.

### Fixed

- **Bubbles frozen a few seconds into a dose on a tablet.** The card took
  one two-second sample of frames as soon as a dose was animated, three
  seconds after it appeared: on a dashboard still drawing its charts that
  sample was slow on a tablet that moves seven bubbles without effort, and
  one slow sample stilled the bubbles for good, on every card and every
  later dose. A device with four cores or fewer was stilled without being
  measured at all. Now nothing is measured for the first five seconds of
  the animation, two samples in a row must be under about 30 frames a
  second, and the animation then goes down one step at a time (`full` →
  `simple` → four slower bubbles → still), measuring again at each step.
  Every dose starts from the level asked for.
- **The correction ignored the doses already given.** In the `corrections`
  of the urgency sensor, `today_ml` and `doses_today` were the room left
  under the daily limit, so they read 0 on a day with 2300 mL dosed from the
  controller; and `needed_ml` came from the last reading alone, so a large
  dose still mixing changed nothing and the same manual dose was suggested
  again. All the doses of the day count now (the loop, the controller on
  its own, `poolwise.log_manual_dose`), and what a dose under way or mixing
  is expected to do is taken out of `needed_ml`, from the reading the dose
  started with, until the reading after the mix.

### Added

- `data-animation-requested`, `data-animation-applied`,
  `data-animation-reason` and `data-animation-fps` on the status card, and
  one line in the console of the browser when the card measures or steps
  down.
- `reading_ml`, `mixing_ml`, `waiting_for_reading`, `allowed_today_ml` and
  `doses_left_today` in each entry of `corrections`. `manual_dose_ml` is 0
  while a dose waits for its reading.
- The explanation says so: *2300 mL of acid have already been dosed today
  and 2300 mL are still to be measured: wait for the reading after the mix
  before another manual dose.*
- `npm run animation`: the steps of the animation checked in a real browser
  (slow frames only while loading, CPU slowed down 4 and 6 times, a device
  that is really slow, a forced level).

### Changed

- The option of the card editor is now *Always animate at this level (no
  slow-device check)*; its YAML key is still `force_animation`.

## [0.7.3] - 2026-12-17

A broken dose animation, a clearer text while a dose mixes, an urgency that
looks ahead, and a way to take back doses that never reached the water.

### When updating

- Two new options in *Configure → Filtration*, both with a default that
  needs no action: *Maximum extra hours for a chemical correction* (2 h) and
  *Chemical correction hours from the grid* (on). With the second one off,
  the extra hours are only added to the maximum hours, so SolarSplit gives
  them on surplus alone.
- `binary_sensor.poolwise_urgency` can now turn on earlier in the day: as
  soon as the correction pending does not fit in the hours of today, not
  only once those hours are done. Its new reason is `acid_capacity` or
  `chlorine_capacity`.
- The hours of today are worked out once more after the update, because the
  filtration settings gained two fields.
- Clear the cache of the browser or of the companion app if the dose
  animation still looks as before: the card is one cached file.
- If a dosing pump counted doses that never reached the water, see
  `poolwise.discard_doses` below.

### Fixed

- **The bubbles of a dose rose in one clump.** Since 0.7.0 the rule that
  switches the animation on (`.dosing.flow .bubble`) used the `animation`
  shorthand, which also resets `animation-delay`; being more specific than
  the rules that stagger the bubbles, it left all of them with no delay, so
  they left the injector together, as one blob, and the return looked like a
  couple of short strokes with nothing coming out. The drops of the `full`
  level had the same fault. The staggering is back and a test in a real
  browser checks that every bubble and every drop has its own delay. The
  animation never depended on the target, the time left or the flow rate of
  the dose: an external dose with no target animates like any other.
- **Still bubbles on an iPhone or an iPad.** WebKit never reports more than
  a few cores, so the card took every iPhone for a slow device and kept the
  bubbles still. The number of cores is no longer used on iOS and iPadOS.
- **A slow page load judged as a slow device.** The frames that decide it
  are now sampled once the card has settled, and the median frame counts,
  not the mean, so one long frame does not switch the animation off.
- **"0 mL" in the pill of a dose with no volume yet.** A dose whose volume
  the controller has not reported shows the product and the time only.
- **Warnings at start-up with the controller offline.** A stop request that
  failed because the controller was not connected logged a warning even with
  no peristaltic pump running. It is now retried in silence, and warned once
  if it still fails after two minutes; with a pump dosing or a stop under
  way the warning is immediate, as before.

### Added

- **The dose that is mixing, and how long is left.** The status of a product
  that waits for its dose to mix now names it: *Acid: waiting for the 12:19
  dose to mix · ~50 min left*, in the pill over the water, under the gauge
  and in `sensor.poolwise_explanation`. With the pump stopped it says that
  *the mixing goes on when the pump starts*, because mixing time only counts
  with flow. It works for doses started outside PoolWise too.
  `sensor.poolwise_<product>_status` has the new attributes `mixing_dose`,
  `mixing_minutes_left` and `mixing_paused`.
- **Urgency when the correction does not fit in the day.** With a product in
  automatic mode out of its band, PoolWise works out how many pump hours the
  correction needs (one dose and its mixing time per cycle, the natural
  drift on top, up to the daily limit) and compares them with the guaranteed
  hours left. If they do not fit, the urgency turns on and the extra hours
  are added to the day, up to the new maximum. The attributes of
  `binary_sensor.poolwise_urgency` say how many: `extra_hours_needed`,
  `extra_hours`, `extra_hours_maximum`, `extra_hours_from_grid` and
  `corrections`, with the plan of each product.
- **A hint when the loop alone would take days.** When the correction would
  take more than three days at what fits in a day, the explanation says so
  and suggests a manual dose: *At this rate the pH will take about 12 days
  to reach 7.4 (1000 mL of acid a day fit in the filtration hours): consider
  a manual dose of 2290 mL.*
- **`poolwise.discard_doses`** (`product`, optional `start` and `end`):
  marks the doses of a period as never given. They leave the dosed today
  counter, the average consumption and the days left, the responses learned
  from them are dropped and the pH or chlorine model is learned again from
  the history without them. The bottle is not touched: use
  `poolwise.adjust_bottle` for that. The action answers with what it did.
- **`models` in `poolwise.reset_learning`**: `thermal`, `ph`, `chlorine`,
  `filtration`, `acid_response`, `chlorine_response`. Empty resets
  everything, as before.
- **Possibly unprimed pump.** Doses in a row that do not move the reading at
  all, with no scale saying that product left the bottle, are taken for a
  peristaltic pump that lost its prime: the status gets the attribute
  `possibly_unprimed`, the doses stay unconfirmed in the bottle and they
  leave the consumption statistics and the model by themselves. They still
  count against the daily limit.

### Changed

- The extra hour the chemistry could ask for once the guaranteed hours were
  done is under the same maximum as the new extra hours.
- The chart card does not draw discarded doses.

## [0.7.2] - 2026-12-17

Three findings of a real test with the chlorine pump, two of them about the
interlock.

### When updating

- Nothing to configure, and no new option.
- `binary_sensor.poolwise_interlock_alarm` now turns on at every trip and
  stays on until the peristaltic pump is seen stopped (a few seconds in a
  normal trip). An automation that took "on" for "the pump does not stop"
  should look at the new attribute `unconfirmed` instead.
- `binary_sensor.poolwise_pump_running` is off as soon as the pump switch is
  off, also when a power sensor is the *pump running* source.
- After a boost, *Manage* comes back 15 to 20 seconds after the pump stops,
  as before: that wait is on purpose (see *How a boost hands the control
  back* in the README).

### Fixed

- **The interlock waited for the power sensor.** With a power sensor as the
  *pump running* source, a pump switched off (the end or the cancellation of
  a boost, its manager, a person) was only "stopped" for the interlock when
  the meter reported it: 3.7 seconds later in the real test, and never if
  the meter froze on its last value. The pump switch going off now means no
  flow at once, and the interlock listens to it. The interlock, the loop and
  the *Pump running* sensor read the same source.
- **A stop on its way was invisible.** The alarm only turned on after three
  stop requests without confirmation (15 seconds), so a trip that was
  confirmed in 7 seconds never showed. It is now on from the trip until the
  controller reports the peristaltic pump stopped, and it clears at that
  very state change.
- **No end to the retries, and no clear message.** After twelve requests
  (one minute) a second notification says the pump is still running without
  flow and to check the controller; the alarm stays on and the stop is asked
  again every 30 seconds until the pump is seen stopped or the water flows.
- **Stop actions that do not exist yet at start-up.** When Home Assistant
  starts before the dosing controller is connected, its actions are not
  registered: every attempt logged `Action ... not found` and, once the
  retries were over, nothing called them again. PoolWise now waits for the
  actions to be registered and calls them the moment they appear, retries a
  failed call with a growing wait, and evaluates the interlock again then.
  The log warns once per start, and only if a pump is seen dosing without
  flow or the actions are still missing after two minutes.
- **The precautionary stop was called at every reading of a stopped pump.**
  With a power sensor, each new reading below the threshold called both stop
  actions again. They are now called once per stop of the pump.
- **A boost started right after *Manage* was restored** could keep it on:
  it is turned off again for the new boost.

### Added

- A backup check every 30 seconds for "peristaltic pump on, pump off",
  whatever the events said (trip reason `periodic_check`).
- Attributes `stopping` and `unconfirmed` in
  `binary_sensor.poolwise_interlock_alarm`: the products being stopped and
  the ones that did not stop after every quick retry.
- **The hand-back of a boost is checked.** After *Manage* is turned back on
  PoolWise checks it is really on; if not it asks again (5, 10, 30, 60, 120
  seconds, then every 5 minutes), notifies after the third attempt and keeps
  the hand-back pending across restarts. New phase `restoring` in
  `handback_phase`.

## [0.7.1] - 2026-12-15

Products are described by their own data instead of by values fixed in the
code, bottles are sized in kilograms, the pool teaches how much product it
really needs, and the card gets a pump button and a cheap mode for slow
tablets.

### When updating

- **Confirm your pH-minus product.** Nobody's product is changed by the
  update. If yours was still the default (hydrochloric acid at 33 %) and you
  never touched it, a repair asks you to confirm it or to choose the real
  one: a commercial pH reducer is five to six times weaker, and the
  suggested doses are wrong by that much with the wrong product.
- **Check the size of your bottles.** Existing installations keep their
  size in litres. New ones default to 23 kg. If your carboys are labelled in
  kilograms, set the size and the unit in *Products and bottles*, with the
  density of the data sheet.
- The dose ratio learning starts in shadow: it shows what it learns and
  changes no dose until you set `select.poolwise_dose_learning_mode` to
  *Active*.
- In automatic mode, with a pool volume configured, an acid correction now
  gives 60 % of the dose worked out from the chemistry of the water (still
  within the minimum, the maximum and the daily limit) instead of a dose
  sized from the last responses.

### Added

- **Commercial pH reducer** as a type of pH-minus product, described by the
  dosing rule of its label (*X L lower the pH by Y in Z m³*) and its
  density. The rule is turned into equivalents of acid per mL at a reference
  water (TA 100 ppm, down to pH 7.4, 25 °C): 1.91 meq/mL for the typical
  rule of 3.25 L per 0.2 pH in 100 m³. See `docs/chemistry.md`.
- **Chlorine product**: type (liquid sodium hypochlorite, calcium
  hypochlorite, trichlor, dichlor), available chlorine and density.
- **Suggested chlorine dose**, `sensor.poolwise_chlorine_suggested_dose`:
  from the volume of the pool, the free chlorine target (1.5 ppm by default)
  and a recent free chlorine reading; unknown, with its reason, without
  one. Optional correction for the age of the bottle when the date of
  manufacture is given with *New bottle*.
- **Bottles in kilograms**: the size of a bottle in kg or L, converted with
  the density of the product; the weight in the attributes of the bottle
  sensors and on the card; `poolwise.new_bottle` and
  `poolwise.adjust_bottle` take mL, L or kg (`unit`).
- **Unconfirmed doses**: the volume of the doses counted without effect is
  kept apart in the bottle, and `poolwise.adjust_bottle` can give it back
  (`unconfirmed: refund`) or keep it counted.
- **Learned dose ratio**: `sensor.poolwise_acid_response` now learns how
  many mL lower the pH by 0.1, from each dose and from the balance of each
  day, after taking out the natural drift of the pH and the alkaline effect
  of the chlorine (both learned too), with forgetting, outlier clipping, a
  confidence and the detection of sudden changes.
  `select.poolwise_dose_learning_mode` (off, shadow, active),
  `button.poolwise_<product>_accept_ratio`, a repair when the learned ratio
  is far from the configured one, and a new *Dose ratio and learning*
  section in the options. `sensor.poolwise_chlorine_response` learns the mV
  of ORP per mL and, with reference readings of free chlorine, the ppm per
  mL.
- **Pump button on the status card**: the pump pill starts a boost, cancels
  the one under way or explains why the pump runs, always after a
  confirmation. Option `show_pump_button`.
- **Background effects** on both cards, option `background_effects`
  (`auto`, `full`, `light`, `off`), for devices that draw without a GPU.
- The chart card shows how the learned response has evolved
  (`show_ratio`).

### Changed

- No datum of a product is fixed in the code any more: choosing a type fills
  its fields with typical values, all of them editable, and values edited by
  hand are not replaced without a confirmation.
- The default size of a bottle is 23 kg (it was 20 L); existing
  installations keep theirs.
- Two doses in a row without effect now block the automatic dosing of the
  product whoever gave them: doses given by hand or by another automation
  count too. The warning says the volume counted and points at the suction
  tube and the priming of the bottle.
- With a scale under the bottle, one dose is enough to block when the
  weight says nothing left the bottle, and the warning does not blame the
  suction when the weight says the liquid did leave.
- An automatic acid dose is sized from the carbonate model and the dose
  ratio, gives a share of it (60 % by default) and never aims below the low
  end of the ideal band.
- *New bottle* lowers the confidence in the learned ratio.

### Fixed

- Acid counted by the dosing pump while the suction tube took no liquid
  (about 1.3 L in three doses that moved the pH from 8.47 to 8.43) is no
  longer taken off the bottle for good, nor repeated without limit.
- The waves and the blur of the status card kept a browser without a GPU
  near 100 % CPU: on a slow device or an old Android WebView the card now
  picks the light effects by itself.

## [0.7.0] - 2026-12-15

The pool gets a shape and a volume, the acid a dose worked out from the
chemistry of the water, the weather its own inputs with a fallback, and the
manual doses a safe path. Pools with one dosing pump, or none, are supported.

### Added

- **Pool geometry and volume.** A new *Pool* step in the configuration and in
  the options: shape (rectangular, oval, round, L-shaped, freeform), measures,
  shallowest and deepest depth, floor profile (continuous slope, flat – slope –
  flat, uniform), Roman steps and other extensions, an optional volume by hand
  (it wins over the calculation) and the flow of the pump. New sensors: water
  surface, volume (attribute `source`: `calculated`, `manual` or `learned`),
  mean depth and, with a pump flow, turnover time and turnovers expected
  today. An 8 × 4 m pool from 1.05 to 1.6 m with Roman steps comes out at
  43.7 m³.
- **Suggested acid dose.** `sensor.poolwise_acid_suggested_dose` gives the
  pH-minus product that takes the pool from its valid pH to the setpoint, from
  the carbonate equilibrium of the water (total alkalinity, temperature,
  cyanuric acid). The product is configurable (hydrochloric acid, sulfuric
  acid or dry sodium bisulfate, with its concentration and density). It only
  informs and suggests adding half first. The formulas and their references
  are in `docs/chemistry.md`.
- Total alkalinity and cyanuric acid in `poolwise.reference_reading`
  (`total_alkalinity`, `cyanuric_acid`) and as number entities; until they
  are measured 100 ppm and 0 ppm are assumed and flagged as such.
- **Learned volume.** With a measured alkalinity, every acid dose with a
  measurable response gives an estimate of the volume.
  `sensor.poolwise_learned_volume` holds their median with a confidence and
  the number of samples. It never replaces the configured volume by itself:
  at a high confidence and more than 25 % away, a repair issue lets you
  accept it or ignore it.
- **Environment.** Separate optional sensors for air temperature, solar
  irradiance (W/m², lux converted), UV index, cloud cover and rain, and a
  weather entity as fallback. Each variable uses its own sensor while it is
  valid and recent (30 minutes, configurable), then the weather entity; the
  irradiance is estimated from the elevation of the sun and the cloud cover
  when nothing measures it. New sensors for the air temperature, irradiance
  and UV index in use (with their `source`), the irradiation of the day, the
  forecast of the next 24 hours and the estimated evaporation.
- A second forecast of tomorrow's water temperature, from an energy balance
  with the forecast sun, scored in shadow against the learned model
  (`select.poolwise_environment_mode`: off, shadow, active).
- **Safe manual dose.** `poolwise.dose` takes `use_suggested` (half of the
  suggestion by default, `half: false` for all of it) and `duration_min`.
  With the pump stopped it starts a boost that covers the dose, the mixing
  time and a valid reading, and waits for 2 minutes of flow (configurable)
  before dosing. Buttons *Dose suggested acid* and *Dose suggested
  chlorine*. A manual dose that does not move the reading raises a warning
  that asks whether liquid is coming out, using a scale under the bottle when
  there is one.
- **Pools without dosing pumps.** Each product is optional: one without a
  counter, a pump state or a dose action gets no meaningless entities and no
  warnings. `poolwise.log_manual_dose` logs what was poured by hand, which
  counts for the day, shows in the charts and is assessed like any dose.
- **The dose in progress.** `sensor.poolwise_acid_dose` and
  `sensor.poolwise_chlorine_dose` follow the real state of each peristaltic
  pump (idle, dosing, no flow) with the volume, the target, the start, the
  origin and the last dose. The status card shows a progress pill
  (*Acid 120/300 mL · 6 min*), the last dose with its response for 30 minutes,
  a red *Dosing without flow* pill, the suggested dose and a button to log a
  manual one; the chart card marks every dose with its origin.
- Card options `dosing_animation` (`off`, `simple`, `full`; default
  `simple`), `force_animation` and `show_weather`, all in the visual editor.
  The animations only move `transform` and `opacity`, stop when the card is
  off screen and step down by themselves on slow devices.
- Theme variables `--poolwise-ph-color` and `--poolwise-chlorine-color`.
- `poolwise.adjust_bottle` corrects what a bottle holds without touching the
  statistics or what was learned.
- The real flow rate of each peristaltic pump is learned from its doses.
- Options: *Interlock for any dose*, *Flow before a manual dose*, *Highest
  flow* of each pump, *History before warning by days*, bottle scales and
  *Longest age of a weather reading*.

### Changed

- **The interlock stops any dose.** When the filtration pump stops, or is
  unavailable or unknown, the stop action of both peristaltic pumps is called
  at once, whoever started the dose and whatever the mode; so is it when a
  peristaltic pump starts without flow. Each trip records the product, the
  origin and the mode. The new option (on by default) limits it to the doses
  of PoolWise. It replaces an external automation doing the same.
- **Colours.** pH and acid are red, ORP and chlorine yellow, in the cards and
  in the icons of the entities. Alarms keep their own icon and blink.
- **The response to a dose is measured between plateaus.** The reading before
  a dose and the one after the mixing time are the median of the last five
  minutes of valid readings, and the mixing time only counts minutes with
  flow, so a slow response through an injection chamber is measured whole.
  The default mixing time for new installations is 45 minutes.
- `poolwise.dose` now ends when the dose ends, and fails if the dose was
  stopped or did not start.
- The low-bottle warning by days needs 7 days of history (configurable), its
  average leaves out manual doses and clips unusual days, and the sensor and
  the notification say why (percentage or days left).
- The environment step no longer has a single "UV index or irradiance"
  input.

### Fixed

- **Bottle consumption inflated when the counter dropped without going back
  to zero.** A doser moved its cumulative counter from 800.0 to 729.65 mL at
  the start of a dose in another mode; PoolWise took it for a restart and
  added the 729.65 mL (1787 mL counted for about 1060 mL dosed). A drop is
  now a restart only if the new value could have been dosed since the last
  reading; otherwise it becomes the new base. The volume counted is also
  capped by the time the peristaltic pump ran. Every jump is logged and kept
  in the attribute `counter_jumps`.

### When updating

- **Enter the measures of the pool**: Options → *Pool: shape and volume* (a
  repair issue takes you there). Until then the volume and the suggested acid
  dose are unknown; everything else works as before.
- Enter your total alkalinity (and cyanuric acid) with
  `poolwise.reference_reading` or their number entities: the suggested dose
  assumes 100 ppm otherwise, and the volume is only learned with a measured
  one.
- Check the acid product in Options → *Bottles* (hydrochloric acid at 33 % by
  default).
- A solar radiation sensor (W/m² or lux) that was set as the UV index is
  moved to the irradiance input by itself, and it is logged. Review
  Options → *Environment* and add a weather entity for the forecast and the
  UV index.
- Existing installations keep their mixing time (60 minutes if it was never
  changed). With the probes upstream of the injectors, 45 minutes of flow is
  a good value.
- If an automation of yours stops the dosing when the pump stops, check that
  PoolWise does it (stop the pump during a dose) and delete it.
- If a bottle shows too much consumed because of the counter bug, correct it
  with `poolwise.adjust_bottle`.
- The cards are updated with the integration; reload the browser if the old
  one stays in its cache.

## [0.6.2] - 2026-12-14

A clean hand-back of the pump to its manager at the end of a boost.

### Fixed

- **The end of a boost could make the surplus manager give up the pump for
  the day.** The boost switched the pump off and turned the *Manage* switch
  back on in the same instant, so the manager saw its load stop while already
  in charge again and could take it for a manual switch-off: in a real case,
  after a 30 minute boost the pool got 0 of its 2 guaranteed hours the next
  day. The hand-back is now staged: the pump is switched off, PoolWise waits
  until the pump switch (and the *pump running* entity, if one is configured)
  reports it off, then a 15 second settling margin, and only then restores
  *Manage*. If the pump does not confirm within 30 seconds, *Manage* is
  restored anyway and a warning is logged. Cancelling a boost by hand follows
  the same path.
- A hand-back in progress is saved: after a restart of Home Assistant it is
  resumed, so *Manage* is never left off.
- A new boost started during the hand-back cancels it; *Manage* stays off and
  is restored when that boost ends.

### Added

- Attributes `handback_pending`, `handback_phase` and `handback_since` on
  `binary_sensor.poolwise_boost_active`, and `handback_pending` on
  `sensor.poolwise_filtration_status`. The hand-back is logged at `info`
  level.

## [0.6.1] - 2026-12-13

The cards on old browsers, their language and what they show without flow.

### Fixed

- **The cards did not appear on old browsers**, such as the Android WebView
  of a wall tablet running Fully Kiosk Browser. The bundle carried ES2021
  syntax from Lit (the `??=` operator, Chromium 85 and later), so an older
  browser rejected the whole file and no card was defined. The bundle is now
  plain ES2019, Lit included, and loads from **Chromium 80**.
- The cards no longer depend on recent CSS: without `color-mix()` they use
  fixed colours, without container queries they measure their own width, and
  without `backdrop-filter` the glass is more opaque. `inset` is written out
  and `gap` in flex rows has a margin fallback. On current browsers they look
  exactly as before.
- A card that cannot be drawn shows the error inside the card and in the
  browser console instead of an empty space.
- The names of the cards in the card picker are translated.

### Added

- Option **`language`** in both cards and their visual editors: `auto` (the
  default: the language of the user profile, then the one of the server,
  then English), `es` or `en`.
- **Readings without flow** in the status card. While pH, ORP or the water
  temperature have no validated reading, the card shows what the source
  probe reads, in grey, labelled *no flow*, with the ideal band not coloured
  and the needle dimmed, instead of dashes. With the pump running it says how
  long is left (*valid in 6 min*), and a validated reading older than 24
  hours says its age (*30 h ago*).
- The `poolwise/config` websocket command also returns the source probes
  (`sources.ph`, `sources.orp`, `sources.water_temperature`) and the minutes
  of pump a reading needs (`settings.min_flow_minutes`,
  `settings.temperature_min_run`). Nothing was removed.
- The `Frontend` workflow checks that the bundle is valid ES2019 and loads
  the cards in the current Chrome and in Chromium 80.

### When updating

- Restart Home Assistant and **reload the browser**: the address of the
  bundle changes with its content, so a normal reload is enough on a
  computer or in the mobile app (*Settings → Companion app → Debugging →
  Reset frontend cache* if it is not).
- **Fully Kiosk Browser**: clear its cache once and load the start URL
  again: turn on *Settings → Advanced Web Settings → Clear Cache on Reload*
  and reload, or press *Clear Cache* in its Remote Admin page. Keep *Android
  System WebView* updated on the tablet when you can.
- Nothing to configure: `language` is `auto` unless you set it.

## [0.6.0] - 2026-12-13

Documentation, the boost blueprint and the migration guide (phase 6 of 6).

### Added

- **Documentation**: [design](docs/design.md) (architecture and pool model),
  [SolarSplit](docs/solarsplit.md) (the fields of the load, living with
  TankWise, using PoolWise without SolarSplit),
  [probes](docs/probes.md) (life, calibration and confidence) and the
  [migration guide](docs/migration.md) from automations and helpers.
- **Blueprint** *PoolWise boost from a push button*: start, cancel or toggle
  a boost from any trigger.
- Option **Smart mode lower limit** (*Configure → Filtration*, 50 % by
  default): the share of the basic rule the learned hours never go below.
- README: screenshots of the cards, a dashboard view, every entity, action
  and option.

### Fixed

- The hours of the day are worked out again at once when the filtration
  options change, instead of on the next day.

### When updating

- Nothing to do. The lower limit of the smart mode keeps its previous value
  (half the basic rule).

## [0.5.0] - 2026-12-13

The Lovelace cards (phase 5 of 6).

### Added

- **`poolwise-card`**, the status card: an animated pool (waves that follow
  the pump, colour by temperature, bubbles while dosing), arc gauges of pH and
  ORP with band, setpoint and trend, temperatures, pump and boost button, the
  filtration of the day on a 24 hour line with the SolarSplit plan, bottles,
  probe and model health, the explanation and 24 hour sparklines. Dark glass
  theme by default, or the theme of Home Assistant.
- **`poolwise-chart-card`**, the charts: pH and ORP over their bands with the
  doses and the pump, water against air temperature, product dosed and hours
  filtered a day, over 24 hours, 7 days, 30 days or a year.
- Both have a visual editor and choose the PoolWise entry to show. English
  and Spanish.
- **The integration serves the cards and registers them** as a dashboard
  resource by itself, and removes the resource with the last entry. No
  external requests.
- Websocket commands `poolwise/entries` and `poolwise/config` for the cards.
- Sources in `frontend/` (TypeScript and Lit) with the compiled bundle
  committed; a workflow checks that the bundle matches its sources.

### When updating

- Restart Home Assistant and reload the browser (or the companion app) once:
  the cards then appear in *Add card* as *PoolWise* and *PoolWise charts*.
- With dashboard resources kept in YAML, add `/poolwise/poolwise-card.js` as
  a module yourself.
- To see the SolarSplit plan on the filtration line, set its plan sensor in
  *Configure → Filtration pump*.

## [0.4.0] - 2026-12-13

Smart mode and the pool model (phase 4 of 6).

### Added

- **`select.poolwise_filtration_mode`**: basic, smart (shadow) or smart.
  Smart (shadow) is the default: the basic hours are applied while the model
  learns and shows what it would do.
- **A pool model learned from one sample a day**: thermal (water against
  air, UV and hours of pump), pH drift, chlorine demand (with UV, bathers and
  rain) and the fewest filtration hours that keep the chemistry stable at each
  water temperature. Robust estimators with forgetting, no dependencies.
  Days with a probe that is not trusted are dropped.
- When the smart mode acts: learned guaranteed hours, the natural drift taken
  out of the response of each dose, the mixing time measured on the pool, and
  an urgency when an alarm is expected before the pending hours are filtered.
- **Hard limits the model cannot cross**: hours between the configured
  minimum and maximum and never below half the basic rule; winter, away and
  fallback hours are not learned; every prediction is clamped.
- Sensors `smart_hours`, `model_confidence` (with every learned parameter),
  `water_temperature_forecast`, `tomorrow_hours`, `ph_drift` and
  `chlorine_demand`.
- **Forecast of tomorrow** from the weather entity, if there is one.
- **Optional import of the recorder history** (up to a year of long-term
  statistics) to start the model with data.
- *Reset learning* button and `poolwise.reset_learning`.
- The diagnostics include the whole model.

### When updating

- The filtration mode starts in **smart (shadow)**: the hours do not change.
  Compare `sensor.poolwise_smart_hours` with
  `sensor.poolwise_guaranteed_hours` for some weeks before choosing *Smart*.
- The history is imported once at the first start after updating. Turn
  *Import the history* off in *Configure → Environment* before updating if
  you do not want it.
- Set the air temperature, UV index, rain, bathers and weather entities in
  *Configure → Environment*: the model learns more with them.

## [0.3.0] - 2026-12-13

Probes: life, calibrations and confidence (phase 3 of 6).

### Added

- **A device for each probe** (pH and ORP) with its confidence (`high`,
  `medium`, `low`), estimated deviation, age, life remaining and days until
  the next recalibration, and a *New probe* button.
- **Life and recalibration by probe type** (Atlas Scientific consumer, lab
  and industrial, or other), both configurable. Warnings before a
  recalibration is due and before the life ends.
- **Calibrations are logged by themselves** when the calibration buttons of
  the controller are pressed (low, mid, high, single point and clear), or
  with `poolwise.log_calibration`.
- **Five tests of each probe**: a manual reference reading
  (`number.poolwise_reference_ph`, `number.poolwise_reference_orp`,
  `number.poolwise_reference_free_chlorine` or `poolwise.reference_reading`),
  a sustained difference with a secondary probe, coherence with the doses
  and the trends, signal health (flat, noisy or slow to settle) and a
  **guided check in a standard solution** from the options.
- With a **low confidence** a warning is sent and the product of that probe
  is not dosed on its readings, or only with minimum doses (option). Nothing
  is learned from a probe that is not trusted.
- `poolwise.new_probe`.
- Options section *Probes*. The explanation sensor says when a probe is under
  watch or not trusted.

### When updating

- Set the installation date of each probe in *Configure → Probes* (or press
  *New probe* if they are new): without it the age, the life and the
  recalibration are unknown.
- The ORP probe of the consumer range is recalibrated every 3 months: expect
  that warning first.

## [0.2.0] - 2026-12-13

Closed-loop chemistry and the pump interlock (phase 2 of 6).

### Added

- **Closed-loop dosing of acid and chlorine.** Each product has a mode (off,
  shadow or automatic; shadow by default) and there is a master switch,
  *Automatic management*. pH goes first; chlorine is only dosed with the pH
  below 7.8. After each dose PoolWise waits for the water to mix, measures
  again and learns the real response of the pool (pH per mL of acid, mV per mL
  of chlorine, normalised by pH and temperature); the next dose is sized from
  it, between the minimum and the maximum dose and within the daily limit.
  The response is also learned in shadow mode, from the doses of others.
- **Valid readings only with flow**: the pump running for 15 minutes, a
  reading reported in the last 10 minutes and inside its credible range.
  `sensor.poolwise_ph` and `sensor.poolwise_orp` hold the last valid readings.
- **Pump interlock**, with the highest priority and in every mode: no dose is
  asked for without flow; when the pump stops, becomes unknown or unavailable
  the peristaltic pumps are stopped at once (state listener, not polling) and
  the stop is retried until the controller confirms; every dose has a bounded
  duration; a peristaltic pump found running without flow when Home Assistant
  starts is stopped. See [docs/safety.md](docs/safety.md), which also
  recommends a local interlock in the firmware of the controller.
- A product is **blocked** after two doses in a row without effect or with the
  opposite effect, or three that never started. *Resume* buttons.
- **Warnings**, sent once each: pH and ORP out of their alarm ranges (after a
  delay), daily limit reached, product blocked, dose stopped by the interlock
  and peristaltic pump that does not stop.
- `poolwise.dose`: a manual dose within the interlock and the limits.
- The urgency sensor is on while a correction in automatic mode needs
  circulation, and the guaranteed hours grow (up to the maximum) while it
  does.
- Options sections *Chemistry: common rules*, *pH and acid* and *ORP and
  chlorine*.
- The explanation sensor adds a sentence for each product.

### When updating

- Both products start in **shadow** mode: nothing is dosed. Watch
  `sensor.poolwise_acid_status` and `sensor.poolwise_chlorine_status` for some
  days, read [docs/safety.md](docs/safety.md) and then set
  `select.poolwise_acid_mode` and `select.poolwise_chlorine_mode` to
  automatic.
- The interlock is active from the first moment, also in shadow mode: it
  calls the stop actions of the controller when a peristaltic pump runs with
  the filtration pump stopped.
- Check the flow rate of your peristaltic pumps in the options: it bounds the
  duration of each dose.

## [0.1.0] - 2026-12-13

First version: the core (phase 1 of 6).

### Added

- Config flow in four steps (filtration pump, dosing controller, environment
  and bottles) and options by section, with help in English and Spanish. The
  usual entities and actions of an ESPHome dosing controller are suggested
  when they exist.
- **Valid water temperature**: the probe is only trusted when the pump has
  been running for 10 minutes. The last valid reading is kept across restarts
  and goes stale after 48 hours.
- **Filtration hours, basic mode**: guaranteed hours = temperature / 2,
  rounded to half an hour, between 2 and 12 hours; winter hours below 15 °C;
  fallback hours without a valid temperature; away hours while the house is
  not occupied. The hours are frozen when the filtration day starts and only
  recalculated when the temperature moves 2 °C.
- **Sensors for SolarSplit**: guaranteed hours, maximum hours, deadline,
  hours filtered today (own count, boost included) and urgency.
- **Boost**: button, duration number, cancel button and the `poolwise.boost`
  and `poolwise.cancel_boost` actions. The SolarSplit *Manage* switch is
  turned off for the boost and restored afterwards. It survives a restart.
- **Bottles**: remaining volume and level, average daily consumption, days
  remaining and a *Bottle low* sensor for each product, from the increments
  of the cumulative counters of the controller (a counter that goes back to
  zero does no harm). Warnings when a bottle gets low and when it is empty,
  sent once. *New bottle* button and `poolwise.new_bottle` action.
- Status and explanation sensors: what PoolWise is doing and why, in the
  language of Home Assistant.
- Diagnostics with the configuration and the state of the models.

### When updating

- New installation: add the integration from **Settings → Devices &
  services**. In the bottles step, enter what has already been used of the
  bottles fitted now.
- To let SolarSplit run the pump with these hours, set the daily objective of
  its load to the PoolWise sensors (see the README).
