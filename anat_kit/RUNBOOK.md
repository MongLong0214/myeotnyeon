# Build a 30–36 second anatomy short

One Sonnet builds. Opus grades. Start the wall clock with the topic. Count every distinct draft movie, including a movie that fails a machine check. Stop on a passing draft awaiting owner confirmation, after draft five, or at the two-hour deadline. Continue fixing and measuring until one of those conditions holds, even when only a still preflight can fit. At the deadline record the last completed step and any work in progress. The target is a locked final with an EBS-reference score of at least 9.5 and zero P0s.

1. **Initialize a new episode directory.** Set the absolute paths below. The neck example uses the prepared DBCLS solids listed in its episode.json. The wisdom example builds the lower dental arch directly from DBCLS, with an Astra opening and a dot on the gingiva behind the second molar. Its sectioning/ directory contains the extraction shot plan from the historical ten-second edit, retimed to 32 seconds. The DBCLS file list contains no third molar. Use the runnable eruption-site example until a rights-verified extraction asset and its measured contacts are available. Keep all new scripts, audio, frames, logs and movies inside the new episode directory.

   ```sh
   export PYTHONDONTWRITEBYTECODE=1
   export ANAT_KIT="$(git rev-parse --show-toplevel)/anat_kit"
   export PY=/Users/isaac/projects/verdict-kr/work/.venv/bin/python
   export ANAT_EPISODE="$PWD/episode"
   export TMPDIR="$ANAT_EPISODE/.tmp"
   export TMP="$TMPDIR" TEMP="$TMPDIR" CLAUDE_CODE_TMPDIR="$TMPDIR"
   mkdir -p "$TMPDIR"
   # Set REGION=wisdom for a lower-jaw episode.
   REGION=neck
   cp "$ANAT_KIT"/templates/"$REGION"/*.{json,md,txt} "$ANAT_EPISODE/"
   if [ "$REGION" = neck ]; then
       cp "$ANAT_KIT/packs/neck/build.py" "$ANAT_EPISODE/build.py"
   else
       cp "$ANAT_KIT/templates/wisdom/build.py" "$ANAT_EPISODE/build.py"
   fi
   ```

2. **Write the source rows first.** Use the sample SOURCES.md format. Give each factual caption, label and spoken claim a row ID. Use conditional verbs in captions and narration. Omit blanket disclaimer sentences such as “모두에게 생기는 건 아니에요”. Use DBCLS BodyParts3D 4.0 (CC BY 4.0), the approved-source list, the asset hashes and the attribution in ABOUT_BLOCK.txt. The compositor emits attribution in description.txt only. Exclude Z-Anatomy. Use Sohee for all narration. Spell C자 on screen, pronounced 씨짜. Model-estimate qualifications belong in the spoken line. Omit kg numbers, 추정, 컴퓨터 모델 추정, 도해, extra tag chips, redundant labels and credit text from every picture.

3. **Adapt the example to the topic.** Set episode.json duration, 30 fps, base_blend, scene, shot bounds, beat times, captions, narrated lines, SFX and claim IDs. Each shot owns a half-open frame range. Start with exactly 60 frames of an opaque person followed by a dissolve. Carry an identifiable subject through every dissolve. During each opaque-person shot key hide_render on the skull, mandible, teeth and their rims. For an ear-over-shoulder payoff, label the camera-side skin or shirt while the person is visible. When the skeleton takes over, use the registered temporal surface and scapular acromion in the neck pack. For each jaw callout, set surface to the exact mesh name. Add any neighbouring landmark needed for the claim to context_surfaces so the camera-ray check verifies both. Hold the camera during the straighten. Every beat supplies a measured change in pose, highlight, size or anchor position and a distinct visible action. Tie sound to that action. Match every evidence frame to its beat. Render every evidence frame named in the beats. Keep the aspect ratio and the phone-safe layout of the example. Use the neck pack for DBCLS anatomy, the Astra rig for the person and 2D labels over the rendered band. Set `payoff_frames` and `neutral_frame` for a posture demonstration. For a different mechanism use its own contacts and measured evidence. Save the built scene at `$ANAT_EPISODE/<scene>` and its pose and scene measurements next to it.

4. **Run still preflight before making a movie.** The command builds the scene, projects labels, renders the shot endpoints, beat midpoints, hook and dissolve samples at draft resolution, composites text, runs machine checks and sends the stills to Opus. Inspect `gates/preflight.json`, the named failing check files and `gates/pf01_review_opus.json`. For each P0 then P1, implement the specified repair at its cited frame. Fix every failed check for that cut in the same revision. A still-screen score is diagnostic. All applicable visual classes and measured gates must clear, with zero P0s. The soundtrack and continuous-motion checks run on the finished movie. Use a fresh preflight tag for each attempt. Continue only when preflight passes for the current inputs.

   ```sh
   "$PY" "$ANAT_KIT/run.py" "$ANAT_EPISODE" pf01 --preflight
   ```

5. **Render and submit draft01.** The runner records the actual render seconds in `gates/draft01_render.json`, marks a submission over 300 seconds as failed, assembles at the source cadence, applies the media, scene, audio, narration, rights and registry checks and invokes the read-only Opus reviewer. Use the submission JSON as the result. Each movie gets a fresh tag. A crash before assembly can resume with `--from STAGE`. Keep the movie immutable during review.

   ```sh
   "$PY" "$ANAT_KIT/run.py" "$ANAT_EPISODE" draft01 --draft
   ```

6. **Fix the complete review.** Read `gates/draft01_review_opus.json`. The full-movie review combines two independent scores, close views, a crop-based severity pass on P1s and a frame-by-frame flash detector. Work through `findings` in order, resolve every recurrence in `class_failures`, then every failed machine check. Write `changes.json` as `{"draft02":{"windows":[[first_frame,last_frame]]}}`. Write `items.json` as an array of reviewed `id`, `frame`, `box` (1080-wide band coordinates), and `claim` (`fixed`, `partial`, or `not_fixed`). Run a fresh still preflight and then the next numbered draft with `--prev draft01`. Check the before/after crop sheet. Log actual elapsed time, draft scores, P0s and any unchecked evidence. If a new defect type escapes, record it for the kit maintainer before another submission. Freeze tools, thresholds and rubric for the entire measured episode. Threshold changes require a reason entry through `gates/thresholds.py record`.

7. **Lock only after owner confirmation.** A passing draft has a passing submission JSON, Opus overall ≥9.5 and zero P0s. Present that immutable draft to the owner. Save playback.json with the listener’s name in `listener`, the device in `phone`, `listened` set to true and the `movie_sha256` from the passing submission. After explicit confirmation run `"$PY" "$ANAT_KIT/run.py" "$ANAT_EPISODE" final --final-fast --confirmed draftNN`. The assembler copies the confirmed draft’s AAC track into the final. Run the same checks at full resolution. Fable may audit an occasional locked final. Keep the final and description local. No distribution is part of this procedure.

For the stability measurement, record the kit revision and separate shared pack preparation from episode time in LOG.md. Repeat with a different region on the same revision. Keep results from different revisions separate.
