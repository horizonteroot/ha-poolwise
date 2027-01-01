# Actions

| Action | Description |
|--------|-------------|
| `poolwise.boost` | Start a boost (`duration` in hours, optional) |
| `poolwise.cancel_boost` | End the boost in progress |
| `poolwise.set_filtration_hours` | Force the filtration hours: the manual mode (`hours`, optional `duration`: `until_changed`, `today` or `days`, optional `days`) |
| `poolwise.resume_auto` | Leave the manual mode for the mode in use before it |
| `poolwise.new_bottle` | A new bottle was fitted (`product`, optional `consumed` with its `unit`: `ml`, `l` or `kg`, optional `manufactured` date) |
| `poolwise.dose` | Safe manual dose (`product`; `volume` in mL or `use_suggested`, optional `half` and `duration_min`): starts a boost if the pump is stopped, waits for flow, respects the limits |
| `poolwise.log_manual_dose` | Log a dose poured by hand (`product`: `acid` or `chlorine` with `volume`, `tablets`, `granular`, `ph_increaser` or `alkalinity_increaser` with `amount`, which for the pH increaser is grams of a powder or millilitres of the liquid one and for the alkalinity increaser grams; optional `time`) |
| `poolwise.log_water_test` | A test of the water (`ph`, `free_chlorine`, `total_alkalinity`, `calcium_hardness`, `cyanuric_acid`, `tds`; all optional; `source`: `kit`, the default, or `photo`; `doubtful`: the photo was not a good one); returns, when asked, whether each reading could check its probe (`comparisons`, `notes`) |
| `poolwise.analyze_kit_photo` | Read the pH and the free chlorine from a photo of the test kit (`entity_id` of an image or camera, or `media`; optional `positions`); returns the reading |
| `poolwise.shock` | Plan a shock chlorination (optional `now`, and `confirm` to go over the daily limit) |
| `poolwise.tablets_removed`, `poolwise.filter_cleaned` | The floater was emptied; the filter was cleaned (optional `at`: when, if not now) |
| `poolwise.answer_filter_question` | Answer *Have you cleaned the filter or the basket?* (`answer`: `filter_washed`, `basket_only` or `no`) |
| `poolwise.adjust_bottle` | Correct what a bottle holds (`product`, `consumed` or `remaining` with its `unit`: `ml`, `l` or `kg`; `wasted`: millilitres thrown away, taken off the bottle and off nothing else; `unconfirmed`: `refund` or `keep` the doses counted without effect) |
| `poolwise.prime`, `poolwise.cancel_prime` | Prime a peristaltic pump with its outlet in a container (`product`, optional `volume`, `confirm`); stop it |
| `poolwise.reference_reading` | Readings of a test kit or photometer (`ph`, `orp`, `free_chlorine`, `total_alkalinity`, `cyanuric_acid`) |
| `poolwise.log_calibration` | A probe was calibrated (`probe`, optional `kind`: `single`, `mid`, `low`, `high`, `two_point`, `three_point`, `manual` or `clear`) |
| `poolwise.new_probe` | A new probe was fitted (`probe`, optional `probe_type` and `model`). Administrators only |
| `poolwise.calibrate_probe` | Start the calibration assistant (`probe`, optional `mode`: `calibrate` or `check`, optional `points`) |
| `poolwise.calibration_next`, `poolwise.calibration_wait`, `poolwise.calibration_cancel` | Next step of the assistant (the probe is in the solution, or set the point anyway on a reading that still drifts); keep waiting for that reading; stop it |
| `poolwise.reassess_probe` | Work the health of a probe out again from its last calibration (`probe`), or set it by hand (`health` and `reason`) |
| `poolwise.set_flow_offset` | How a probe is corrected for the pump (`probe`, optional `mode`: `off`, `auto` or `manual`, `value` for manual, `relearn` to drop the samples and learn again from the history); returns the model when a response is asked for. Administrators only |
| `poolwise.set_probe_info` | Write down what is known of a probe without resetting it (`probe`, optional `model`, `lot`, `manufactured`, `notes`) |
| `poolwise.start_cleaning` | Start the cleaning mode (`mode`: `vacuum`, the default, `vacuum_to_waste` or `backwash`) |
| `poolwise.cleaning_next`, `poolwise.stop_cleaning` | The step is done (or more time to vacuum); end the cleaning (optional `floor_clean`) |
| `poolwise.set_suction` | Say where the pump takes its water from after moving the valves (`position`: `skimmers`, `main_drain`, `cleaner` or `mixed`) |
| `poolwise.report_mud_rain` | Confirm or discard a mud rain (`happened`, yes by default) |
| `poolwise.reset_learning` | Forget what was learned (optional `models`: `thermal`, `ph`, `chlorine`, `filtration`, `acid_response`, `chlorine_response`, all of them when empty; optional `import_history`) |
| `poolwise.discard_doses` | Mark the doses of a period as never given (`product`, optional `start` and `end`; `include_manual` for the ones logged by hand too): out of the statistics and of the learning, not of the bottle |

## Administrators only

`poolwise.new_probe` and `poolwise.set_flow_offset` save into the
configuration of PoolWise and load it again, so only an administrator can
call them. A user who is not an administrator gets an error, also from a
button of a dashboard or from a script that they start. Automations are
not affected: they run with no user.
