# The test kit read from a photo

Telling by eye which strip a tube of a comparator kit matches is hard.
PoolWise reads it from a photo: press *Analyse kit photo* on the status card
(next to the task that asks to measure, and with the probes), take the photo
with the phone and PoolWise tells the pH and the free chlorine, each with its
doubt. *Log* records them, as `poolwise.log_water_test` does, with the source
`photo`, which closes the task *Measure the water with the kit*. Nothing is
logged until you confirm it, and the card says so both ways: *Logged: free
chlorine 1.0 ppm, pH 7.40. Task closed.* once it is, and *The test has not
been saved* if the panel is closed with a reading on it.

*Log* is always there, with the free chlorine and the pH in two fields
filled with what was read, to correct before they are logged. A reading that
is not good says what failed and what to do about it (get closer, a blurred
photo, a reflection on a tube, a shadow on one scale or across the kit,
little light, a colour far from every strip, a reagent that is not mixed),
the marks it is about are highlighted on the photo, and *Log* then asks once
more. What is logged that way is kept as `doubtful` and counts for less when
a probe is judged: the doubt of the kit is taken as twice as large, and it
never places the curve of the ORP.

**Each value by itself.** A reflection on the pH tube does not make the
chlorine doubtful, nor the other way round: only the value at fault is
logged as doubtful (`doubtful: [free_chlorine]` in `poolwise.log_water_test`;
`doubtful: true` still means every value of the call).

**Compare by eye.** Under each reading a row shows the colour measured in the
liquid over the colour measured on each strip, with its value and the
closest one outlined. Touching a strip, or the gap between two, puts that
value in the field.

<img src="images/card-kit-photo-doubtful.png" alt="A doubtful photo: what failed, the values to correct and the extra confirmation" width="320">

| | |
| --- | --- |
| <img src="images/card-kit-photo-marks.png" alt="The kit found in the photo and framed upright, with its marks to check" width="320"> | <img src="images/card-kit-photo.png" alt="The reading of the photo, by colour and by an AI task, with the comparison by eye" width="320"> |

For a photo that can be read: daylight without direct sun, a white
background, no shadows or reflections on the tubes, each tube in front of
its strips, and the camera straight on with the kit filling the photo.

**The camera, or a photo already taken.** *Take photo* opens the camera of
the phone; *Choose photo* lets the system offer the photo library and the
files, in the Companion app for iOS and Android as in a mobile or a desktop
browser (where both open the file dialog). Either way the photo is drawn
upright, as its EXIF data says the phone was held (a browser that does not
do it by itself gets it turned by the card), and made smaller before it is
sent: 1600 pixels on its longest side, as a JPEG that fits in one message
to Home Assistant.

**Where the tubes and the strips are.** PoolWise looks for the kit in the
photo as soon as it arrives, whatever its angle, and answers with the place
of each tube and each strip, the angle of the kit, the width of a strip in
pixels and how sure it is:

- **High confidence**: the marks are put and you only check them and press
  *Analyse*.
- **Medium**: the marks are put and you are asked to review them; the
  doubtful ones are highlighted. This is also what a kit seen in a mirror
  (a front camera), one with a strip under a finger or one whose strips are
  narrower than 24 pixels gets.
- **Low**: nothing is made up. The card says why (no kit in the photo, the
  kit cut by the edge, a hand over the scales) and offers the marks of the
  last photo, which are not analysed until you press *The marks are right*,
  or marking by hand.

*Locate again* looks for the kit once more. The place of a kit is known from
the start only for the OTO and phenol red comparator with its default
scales (two scales of five strips with the tubes lying between them). A kit
of another kind, or one whose scales you have changed, is marked by hand the
first time: touch the centre of each tube and of the first and the last
strip of its scale, the strips in between are placed evenly. From marks you
have checked PoolWise learns the geometry of that kit, without the turn, the
size or the perspective of the photo, together with the colours of its
strips, and finds it by itself from then on. A correction that cannot be
that of a flat kit teaches nothing, what is learned is kept for that kind of
kit and those scales only, and *Forget what was learned* goes back to the
start.

**Zoom, pan and turn.** Pinch or double tap to zoom (up to 8 times), drag to
move the photo, or use the mouse wheel; the buttons `−`, `+`, *Rotate 90°*,
*Fit*, the arrows and the *Fine rotation* slider (±45°) do the same without
a gesture or a mouse, and from the keyboard. Any mark can be dragged, with a
magnifier beside the finger, moved with the arrow keys, or placed by
touching its name and then its place; moving one never moves the others. The
marks keep their size on screen and the outline of the zone that will be
read is drawn at its real size. Not zoomed, a finger outside a mark still
scrolls the page. All of it is a view: the photo is not drawn again or
compressed, and the marks are kept and sent as fractions of the photo as it
was taken.

Once the kit is found the view turns and zooms to it: upright, the caps of
the tubes up, the chlorine on the left and the pH on the right, the lowest
value of each scale at the bottom, whatever the angle of the photo. *View
whole photo* undoes it and *Frame the kit* brings it back; the result is
shown with the same framing. When the kit is small in what was sent (a strip
under 24 pixels) and the file of the phone has more pixels, the card cuts
the kit out of the original file and sends that instead; the marks kept for
the next photo are still fractions of the whole photo.

**How it is read**, with nothing but Pillow and numpy, inside Home Assistant:

1. the light is balanced with the white of the kit and its background (a
   photo with no white around is read as it is, and says so);
2. each zone follows its marks: a square on each strip and a rectangle along
   the tube, turned and sized as the scale is on the photo, so a kit lying
   on its side or far away is read like one held straight. Each zone gives
   one colour: that of its pixels close to their median in CIELAB, without
   the dark ones (printed numbers, edges) and the burnt ones (reflections);
3. the value is interpolated between two strips. Phenol red is read by its
   hue: a liquid deeper or paler than the print, of the same hue, is the
   same pH, while a hue off the scale or a colour too dull to have one is
   still rejected. OTO is read by its yellow (b*) and DPD by its red (a*);
   when the liquid is deeper than the last strip and its hue cannot tell the
   last two strips apart, the answer is *1.5 ppm or more* with no value (the
   last strip is not a cap: the chlorine may be above the scale too), and
   the field is left empty for you to pick by eye. The doubt is never less
   than 0.1 and grows with the step of the scale and with how far the tube
   is from the line between its two strips;
4. the photo is judged: a strip narrower than 22 pixels (get closer) or
   edges wider than a fifth of a strip (blurred) are never a good reading;
   too dark or burnt, a shadow on one scale or across the kit, a reflection
   on a zone, strips that cannot be told apart (marks out of place), a tube
   that matches no part of its scale or is past its ends. Each tube is
   judged by itself.

**A chlorine tube never gets a value it cannot stand for.**

- **Above the scale.** With much more chlorine than its scale has, OTO
  turns from yellow to amber, to orange and to brown. A tube whose hue has
  left the hue of every strip towards orange by more than 10°, or that is
  well past the last strip along the scale, reads *more than 3.0 ppm* (the
  last strip of your scale): no value, the field empty, the chlorine
  doubtful, and the pH doubtful too, because phenol red reads false with
  that much chlorine. The card says what to do: add no chlorine, and repeat
  the measurement with the sample diluted by half with chlorine-free water,
  multiplying the chlorine you read by two.
- **Not a colour of the scale.** A chlorine tube that matches no part of
  its scale has no value: the strip that looks most like it is never
  proposed.
- **Deeper than the last strip, in its hue.** *1.5 ppm or more*, as said
  above, with a warning that a very high chlorine makes the pH read false.
  The pH is not doubted for it.

None of the three is ever logged by itself.

<img src="images/card-kit-photo-above.png" alt="A chlorine tube turned orange: more than 3.0 ppm, no value proposed, a doubtful pH and the advice to dilute the sample" width="320">

Three warnings: a chlorine reading at the top of its scale or above it
(phenol red reads false with much chlorine, from about 3 ppm), a chlorine
that may be above its scale, and a chlorine tube whose colour changes along
its length (the reagent is not mixed: shake it).

**With an AI task as well (optional).** With an `ai_task` entity that takes
images set in the options, the photo is also sent to it with
`ai_task.generate_data`, asking for `ph`, `free_chlorine`, `confidence` and
`notes`, and both readings are shown. If they agree within the doubt of the
kit (0.2 pH and 0.5 ppm by default) the reading by colour is a good one; if
they do not, it is doubtful, and another photo is asked for. If the AI task
gives no answer the reading by colour stands. Without the entity the photo never
leaves Home Assistant.

**The photo is not kept.** It lives in memory until it is logged or
discarded (15 minutes at most) and is never written to the configuration
folder; it is a temporary file only while the AI task reads it.

`poolwise.analyze_kit_photo` does the same from an automation, with the photo
of an `image` or `camera` entity (`entity_id`) or of a media file (`media`: a
media source id of a local file, or a path Home Assistant may read), and
returns the reading. Without `positions` it looks for the kit first: found
with high confidence, the reading is as good as the photo is; otherwise
(found with less, or only the marks of the last photo to go by) it comes
back with `doubtful: true` and `can_log: false`. `marks` says where the
marks came from (`located`, `given`, `unsure`) and `tubes` gives each value
its own `doubtful`, with a null value and `range` (`[1.5, null]`: 1.5 or
more) or `above` (`3.0`: more than the last strip) when the chlorine has no
value to give.

| Option (Test kit: reading it from a photo) | Default | |
| --- | --- | --- |
| Kind of kit | OTO and phenol red | Or DPD and phenol red |
| Chlorine scale | empty: 0.3 0.5 1.0 1.5 3.0 (OTO), 0.5 1.0 1.5 2.0 3.0 (DPD) | The values printed on the strips of your kit, the lowest first |
| pH scale | empty: 6.8 7.2 7.6 7.8 8.2 | Likewise |
| AI task to read the photo as well | none | An `ai_task` entity that takes images |
| Log by itself when both methods agree | off | With an AI task: a good photo on which both agree is logged without asking, when the kit was found with high confidence or you saw the marks on the card; never with marks given to the action |
| Keep the photo for | 0 min | Minutes in memory after it is logged or discarded |

A kit of another kind is one more entry in `PROFILES`
(`custom_components/poolwise/model/kit_photo.py`): its tubes, the scale
printed on it and what changes along each scale.
