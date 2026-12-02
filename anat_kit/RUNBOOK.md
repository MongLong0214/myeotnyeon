# Build a 30–36 second anatomy short

Start the episode clock at topic assignment. Sonnet authors the title, captions, narration and dental label positions in episode.json. The kit owns the shots, character, transitions, projected landmarks, medical evidence, audio production and review. Stop after a passing movie, five numbered movies, two hours, or an identified blocking defect that the available parameters cannot repair.

## Start a topic

Use the production Python environment with its existing imaging, scientific and audio dependencies and the jsonschema package (4.18 or later). The Mac needs Blender with Cycles/Metal, ffmpeg, the authenticated Claude CLI, the installed DBCLS and Astra assets, MPFB with the original character assets, and the local Sohee and Whisper models. ANAT_EPISODES points to the installed episode archive. The default is /Users/isaac/projects/verdict-kr/work/episodes. The neck template pins the v3 source geometry and two comparison cameras by SHA-256. For neighbours it drives the skin, handset and anatomical landmarks from the same standing-phone capture in the opening and payoff. It trims the displayed cord at T1 in all three scenes. It reconstructs the same actor’s skin beneath the shirt for the closing shoulder projection and keeps the original armature and blink. The wisdom template builds its lower arch from the registered DBCLS surfaces.

```sh
export PY=/Users/isaac/projects/verdict-kr/work/.venv/bin/python
# Install once in this worktree if the production environment lacks jsonschema.
export PYTHONPATH="$PWD/.astra-work/kit-deps${PYTHONPATH:+:$PYTHONPATH}"
"$PY" -c 'import jsonschema' || uv pip install --python "$PY" --target "$PWD/.astra-work/kit-deps" 'jsonschema>=4.18,<5'
export ANAT_KIT="$(git rev-parse --show-toplevel)/anat_kit"
export ANAT_FRAME_CACHE="$PWD/.astra-work/frame-cache"
# Prime the shared template once before assigning a topic.
"$PY" "$ANAT_KIT/episode_template.py" neck_v3 "$PWD/.astra-work/neck-prime" --prime
"$PY" "$ANAT_KIT/solo.py" neck_v3 "$PWD/.astra-work/ear-position" '문자 입력 중 귀와 어깨는 어디에 보일까?'
```

Use a new episode directory each time. Choose wisdom for neighbouring molar-landmark topics. The two templates span posture comparison and orientation in the lower arch. A different mechanism needs its own supported claims and verified shots before it enters the catalog. The DBCLS archive has no third molar for an extraction simulation. The existing sectioning plan remains a development reference.

The solo command sends Sonnet the topic, frozen episode, source records and subsequent failures. It applies Sonnet's JSON response, runs the ordinary production commands and writes the resolved builder model, each preflight and submission result, wall time and stopping reason locally. A structural block belongs to the template maintainer. Every distinct movie counts towards the five-draft limit. A still score describes only the sampled pictures.

## Run the same stages individually

```sh
"$PY" "$ANAT_KIT/episode_template.py" wisdom "$PWD/episode"
# Edit episode/episode.json within the template's authored fields.
"$PY" "$ANAT_KIT/run.py" "$PWD/episode" pf01 --preflight
"$PY" "$ANAT_KIT/run.py" "$PWD/episode" draft01 --draft
```

Preflight validates the schema, attribution, claim bindings and source conditions. Opus grades the actual title, captions, speech and labels against the source records. Its clinical result includes separate decisions for the cited outcome, study conditions, time or causality, spoken qualification and graphics. Keep estimate qualifications in narration. In the texting comparison, show only the positions studied. The title and all beats must stay within the evidence. Keep source credits, disclaimer tags and kg figures out of the picture. Sohee pronounces C자 as 씨짜. Final-mix pronunciation flags go to the human listener.

The runner measures the camera, visible geometry and projected labels, renders the evidence frames and grades the composited stills. Inspect gates/preflight.json, the failing check files and the Opus findings. Any blocking class or P0 prevents a movie. Use a new preflight tag after editing. Previous drafts and their receipts remain local evidence.

Drafts use Cycles at 25% linear resolution with denoising and extra samples on translucent frames. The cache checks Blender and its build, the scene, external files, preset, sampling overrides, and individual PNG digests. It renders missing ranges per scene in serial batches, then rebuilds the split-view comparison and crossfades. Title, caption, label and narration edits reuse the same raw images. A changed scene conservatively invalidates its own ranges. Each receipt distinguishes reused and newly rendered frames and includes cache checks and compositing in the wall time. The cold cost belongs in shared template preparation only if actually paid before topic assignment. The 300-second draft limit still applies.

## Review and confirmation

The movie passes only with a passing submission receipt, the required Opus score and zero P0s. Opus reads six independent Fable picture-axis examples before those scores are combined. Its two original movie judgements, diagnostic floor, close-crop inspection, severity check, frame-pop detector and all machine checks still apply. The public references come from REFERENCES.txt. Keep the final audio and every numbered movie immutable.

After a failed movie, record its item boxes and claimed repairs in items.json and the revised frame windows in changes.json. Run fresh preflight, then draft02 --draft --prev draft01, continuing in sequence through draft05. Each movie gets a fresh tag. Run a matching --from stage only with verified render and assembly receipts.

After a passing draft and explicit owner confirmation, save playback.json with listener, phone, listened=true and the confirmed movie_sha256. Run final --final-fast --confirmed draftNN. The assembler preserves the approved audio packets. Audit the locked final once with Fable. Keep every artifact local. Threshold changes require an entry and reason in the threshold lock. The signed-off 11 cm floor belongs only to anat_neck_v3.

Use `episode_template.py wisdom NEW_FOLDER --prime` (or `neck_v3`) to prepare a shared template before topic assignment, using the same ANAT_FRAME_CACHE for production. The command records the preparation time, rendered ranges and noise result in prime.json. The final runner requests one independent Fable reading only after the confirmed full-resolution cut passes its other checks. gates/final_fable_audit.json binds the first outcome to the movie.

For calibration, run gates/anchors/catalog.py ARCHIVE OUTPUT to index all 43 reports and recover their crops. gates/replay_anchors.py ARCHIVE OUTPUT grades the pre-existing held-out split, blinded to historical answers. Run gates/match_anchors.py OUTPUT BASE_EVIDENCE after the replay completes. BASE_EVIDENCE is the original digest-matched blind review directory from the earlier calibration. The post-score matcher checks the combined P0 list against each numbered historical finding.

## Capture a finding and test a template fix

The runner records review items and failed gates in `factory/findings.jsonl`. Paste an owner or CEO remark with `improve.py capture EPISODE SOURCE LOCATION SEVERITY "remark"`. Use a stable episode ID across drafts. Add `--media PATH` for the reviewed cut or still, `--audio` for a sound defect, and `--directive` for an instruction that must stay under human control.

```sh
"$PY" "$ANAT_KIT/improve.py" nightly              # --offline skips the analytics pull and does everything else
"$PY" "$ANAT_KIT/promote.py" neck_v3 "$PWD/.astra-work/next-label-replay" --class-id label-pops-at-handoff
```

Use a new output directory for each promotion. Inspect its gates and the blind Opus vote in the promotion finding. A successful decision pins the new version on subsequent episodes. The two legacy masters use their original compositors. Wisdom draft 4 needs its frozen source bundle in `.astra-work/certified/081d063d4f03c28569d50d9b555e97db11be6301624ce3f4195bd2b03d1db0ef` or `ANAT_WISDOM_CERTIFIED_INPUTS`. It contains the original scripts, scenes, sidecars, audio and numbered band frames. Every later certified final uses its own submission, audit and render receipts.

Run `"$PY" "$ANAT_KIT/improve.py" install` to install this worktree’s LaunchAgent. Nightly runs restore missing fixture media from the local factory archive or extract the checksum-matched cut identified in the findings log. The installed `kr.verdict.anatomy-improve` LaunchAgent runs at 02:15 local time and writes `factory/IMPROVE_LOG.md`. It joins the anatomy channel's first two Pacific reporting days with published template and hook metadata. The channel's Studio collector can supply exact `first_48h` swipe-through, average view percentage and net subscriber conversion. Each value retains its source. A threshold edit requires the same reason in `thresholds.json` and the reason log, plus `_change.human_approved = true` and the recorder's `--human-approved` flag.

## Operative shorts

Run from the repository root using the anatomy production Python environment (Pillow, NumPy, SciPy, PyYAML and SoundFile). The renderer uses the kit's nice-15 Blender launcher. FFmpeg, ffprobe and the authenticated Codex and Claude CLIs must be on the path.

```sh
python anat_kit/templates/operative/certify.py --work .astra-work/operative --edition surgery_ct_securing_throw --ct-jaw --socket-wash --tracked-closure --swept-section --wound-surfaces --trim-stitch --blend-cortex --secured-knot --wet-detail --intact-mucosa --matched-surfaces --visible-pull --fixed-cortex --clinical-detail --swaged-needle --clinical-surfaces --posterior-field --clinical-finish
python anat_kit/templates/operative/trial.py crown_lengthening --work .astra-work/operative --retest
python anat_kit/templates/operative/trial.py simple_extraction --work .astra-work/operative --retest
```

A delivery-size surgery reference uses the same certification command with a new edition name and `--delivery`. Blender renders the underlying 3-D scenes at 1080 × 1920. Reopening a submitted edition verifies and uses its original movie and verdict.

Use the same work directory after an interruption. Each topic has its own recipe, geometry evidence, composited stills, numbered movies, comparator receipts and terminal GPT-6.2 Astra measurement. The operative reviewer runs through the authenticated Codex CLI in a read-only evidence directory. Sonnet authors the bounded JSON. Existing historical comparisons and audits retain their original reviewer. The cache is shared across both cases. `ANAT_SHARED_WORK` locates the source project. `ANAT_OPERATIVE_MUSIC` can point to the SHA-256-pinned surgery score. The persistent default is `$ANAT_SHARED_WORK/assets/anatomy/operative/music.wav`; a missing file fails with restoration instructions. Temporary paths are refused.

The surgery source, CT mandible, Alembic presets, recordings, licence audit and direct BodyParts3D meshes are pinned in `templates/operative/library.json`. The operative site is marked on the G21 lower-jaw segmentation listed in the Round 2 catalogue. The 39-pose orientation shows the extracted CT surface. The following 36 poses traverse the paired CBCT and canal annotation in DentVoxel case 0008. The factory caches the two source volumes from the public deposit and reconstructs the verified posterior crop. A fresh checkout restores the local render asset from the pinned public source using the installed Python packages or uv. For a manual reproduction, run `prepare_mandible.py all.npy FJ3289.obj ct_mandible.npz` with NumPy, SciPy and scikit-image. Both input digests are checked. The atlas supplies an illustrative scale because the deposit omits voxel spacing. Import a delivered endodontic edit using `catalog.py MOVIE OUTPUT.json`. Its steps enter as candidates and carry the source cut, contact proof and captions. Use `catalog.py MOVIE OUTPUT.json --step file_canal --clip FILE.mp4` to extract a registered step with its original synchronized sound.

For production use `trial.py CASE --recipe episode.json`. The input is an object with a `steps` array. Each row has `step`, `tool`, `target`, `caption`, `pmid` and `thumbnail`. The lookup returns a verified movie or reports that the case has no certified default. Use the original work directory to resume a historical trial. After certification, --retest starts one fresh Sonnet trial per topic under the certified movie digest and shares the range cache. The terminal audit alone does not authorize publication.

## Draft preset (owner, 27 November 2026)

Operative drafts and trials render with `PRESETS['draft']` in `templates/operative/render.py`: 270 × 480, 4 samples with OIDN, no depth of field, no motion blur. This is the default of `Shots`. The realism gate never uses a full-length render: `objective.py` renders two `still` frames per step (540 × 960, 32 samples) and measures those. Only the delivery copy uses `final`.

## Look recipe and the body template (27 November 2026)

`look/recipe.json` is the one place a look value lives: light rig, exposure, deep focus, surface relief, blood, wet film, tissue radii (M13 table) and the camera finish. `look/shading.py` builds it inside Blender, `look/finish.py` applies the camera finish to every frame. Test one value at a time and log it:

```bash
"$PY" anat_kit/look/experiment.py NAME --set rig.exposure=1.8 --seeds 0,1,2,3 --label surgery   # appends to look/experiments.jsonl
"$PY" anat_kit/look/diagnose.py surgery STILL...                                                # which patch statistics give a set away
```

`templates/body/field.py` is the non-dental field (prepared skin, incision, open wound, forceps on the edge, cutaway). Certify its shot types under the current look, rebuild and certify the library, then run a Sonnet-solo trial:

```bash
"$PY" anat_kit/templates/body/certify_shots.py --seeds 8          # writes templates/body/certification.json, bound to the look and scene digest
anat_kit/blender/launch.py -b --factory-startup -P anat_kit/library/build.py -- "$ANAT_SHARED_WORK/anat_kit/library/v0.2.0" --lookdev
"$PY" anat_kit/library/certify.py "$ANAT_SHARED_WORK/anat_kit/library/v0.2.0"
"$PY" anat_kit/templates/body/trial.py skin_incision --work .astra-work/body/NAME --measure
```

The realism gate needs at least six distinct stills per verdict and reports a matched real control (`floor`); tiles of one still, or a corpus of a dozen photographs, cannot be judged. Photographs for body topics are the `surgery`, `exterior` and `section` classes of `library/reference_manifest.json`.

## The approved bar (27 November 2026)

The bar is the movies the owner approved, listed in `gates/approved.json`: four on 28 November, two published and two approved for publication. `gates/approved_bar.py` measures a finished movie file alone and takes every limit from those files, so a master, a rejected draft and a new movie are judged the same way. It reads size, length, pops, detail, tone, motion, sound and distance to the published frames. It does not read anatomy: the scene gates in preflight do that.

```bash
"$PY" anat_kit/gates/approved_bar.py calibrate            # after a new episode is published and added to approved.json
"$PY" anat_kit/gates/approved_bar.py judge MOVIE.mp4      # exit 1 and one line per missed limit
"$PY" anat_kit/gates/approved_bar.py status               # references, rejected control, held-out failures, missing movies; measures nothing
cd anat_kit/templates/operative
"$PY" surgery_trial.py --work "$WORK" --edition NAME      # Sonnet picks captions; 1080 x 1920 render; bar verdict in NAME/bar.json
"$PY" surgery_trial.py --work "$WORK" --edition NAME --draft   # 360 x 640 from cache in about two minutes; misses size and detail only
"$PY" bar_trial.py crown_lengthening --work NEW_DIR       # same for the two short cases; they miss length, contrast and motion today
```

The bar reads pacing two ways: hard cuts per minute (a step that changes at least half the picture) and picture replacements per minute (half the picture no longer matches a frame taken half a second after the last replacement, whether by a cut, a dissolve or a move). By the owner's ruling of 28 November both limits come from the tracheostomy and ingrown-toenail masters only (`pacing_reference` in `approved.json`): no hard cuts, at most 42.5 replacements per minute. The judge also fails a movie whose picture changes between two frames away from a declared cut. The operative template writes `MOVIE.cuts.json` from its assembly ranges; a movie with no declaration fails. The approved masters' own changes are listed in `gates/approved_cuts.json` as observed. A rejected draft whose file is gone stays in the control with its stored measurements.

Use a new edition name per run and the same `--work` so the render cache is shared. Run from a checkout without uncommitted template edits; a changed scene file re-renders its shots. A movie that misses the bar is not published; fix the template, never the limits. Add a published episode to `approved.json` and recalibrate to widen the bar.

## Restorative shorts (29 November 2026)

`templates/restorative` is the occlusal-cavity case the owner approved as `anat_cavity/cavity_draft7.mp4`: the sectioned lower first molar of the root-canal episode, a rotten open crater, the cavity the bur sweeps (with coolant, slurry and pieces breaking out), etchant, adhesive, two composite increments, blue light, finishing and the restored exterior. Sonnet picks one caption per step from `restorative_case.json`; everything else is fixed.

```bash
cd anat_kit/templates/restorative
"$PY" trial.py --work "$WORK" --edition NAME            # 1080 x 1920; verdict in NAME/bar.json
"$PY" trial.py --work "$WORK" --edition NAME --draft    # 270 x 480 plates in about 20 minutes; misses size and detail only
"$PY" -m unittest test_restorative
```

Meshes, scene, plates and sound go to `$WORK/cache` and are made once; an edition only composites and is judged. Plates take about 100 minutes on the GPU at full size. Sources come from `ANAT_SHARED_WORK` (root-canal meshes and score, BodyParts3D, the recordings in `episodes/anat_cavity/sfx_real/recordings`).

What "too static, not provocative" (owner, 29 November) left behind: the bar's `busy` check, the share of the picture that changes between two frames inside a shot, with its floor taken from the two pacing masters; and in this template `test_restorative.py`, which holds the opening to 12 mm and every instrument frame to 15 mm of field height and requires the debris and coolant. `busy` does not separate the rejected draft from every approved master (the root-canal master is calmer than it), which is why its floor rests on the pacing masters only.

A different tooth procedure needs its own geometry, scene steps and case file; this template only re-captions the cavity.

## Caption and label holds (29 November 2026)

Owner, on a label that came back for under a second: "이런건 절대 허용하면안돼". `layout/operative_captions.py` now refuses, before a frame is painted, any caption or label that holds less than 1.5 s at full opacity and any label text shown more than once (`refuse_schedule`; `CaptionTrack`, the operative assembler and the restorative compositor all call it). The maker writes the schedule into `MOVIE.cuts.json`; `gates/approved_bar.py judge` fails a movie without one or with a miss in it. The four approved masters predate the rule and do not meet it (label holds of 0.57-1.43 s; `치근` twice in the wisdom-tooth cut); the limit stays at 1.5 s and applies to every new movie.

## A new topic (29 November 2026)

Check the topic first: `"$PY" anat_kit/topics.py 'TOPIC'` prints the template that makes it and the command, or exits 1 with the supported list. `solo.py` runs the same check before its first model call. A topic no template makes needs geometry, shots, sources and a case file of its own, and a row in `templates/topics.json` once it is certified; `templates/restorative` is the smallest worked example.

Meshes are BodyParts3D Release 4.0 (CC BY 4.0) in `$ANAT_SHARED_WORK/research/anatomy3d/bodyparts3d_4.0/obj/isa_BP3D_4.0_obj_99/FJ<id>.obj`, millimetres, body coordinates; `isa_element_parts.txt` beside it maps every FMA name to its FJ ids (2,905 names; `grep -i 'name' isa_element_parts.txt`). Organs that are one mesh:

| Organ | FJ | Organ | FJ | Organ | FJ |
|---|---|---|---|---|---|
| esophagus | 2563 | stomach | 2564 | duodenum | 2573 |
| ascending colon | 2566 | transverse colon | 2572 | descending colon | 2567 |
| rectum | 2571 | gallbladder | 2817 | pancreas | 1895 |
| spleen | 2561 | right / left kidney | 3147 / 3145 | right / left ureter | 3146 / 3144 |
| urinary bladder | 3149 | urethra | 3148 | prostate | 3139 |
| trachea | 2541 | left main bronchus | 2450 | epiglottis | 2770 |
| diaphragm | 3131 | tongue | 2761 | mandible | 3289 |
| hyoid bone | 2772, 3201 | skin | 2810 | lower first molar | 1254 |

Heart, lungs, liver, brain, larynx, pharynx, small intestine and uterus have no single mesh: they are split into named parts (grep the organ name) or absent, so check before choosing a topic that needs them.

## Drafts are ultra-low and fast (owner, 29 November 2026)

Every draft is 270 × 480, 2 samples with OpenImageDenoise, no motion blur, three bounces, no subsurface (`composer/render.py --fast`; `composer/make.py --draft` uses it). `approved_bar.py judge --draft MOVIE` (and `judge(movie, draft=True)`) leaves out `width`, `height`, `detail` and `stable` and lists them under `skipped`; cuts, replacement rate, holds and labels, motion, busy, contrast, loudness and undeclared changes are judged as on a master. The four skipped checks are judged on the master only. The upload title is checked by `make.py` before anything is built.

## Operative field: the approved ingrown-toenail master as parts (30 November 2026)

Three generic drafts (스케일링, 통풍, 요로결석) had no skin texture, no instrument presence and no tissue opening; the approved 내성발톱 master has all three. Its own code now lives in `warehouse/fieldkit/`, unchanged except for a unit switch: `geo.py` (the nail unit), `shading.py` (prepared skin, nail, section, drape, cotton, steel), `meshes.py` (toe with shape keys and attribute layers, nail plate and strip, section with the BodyParts3D phalanx, drape), `tools.py` (elevator, hemostat, nail splitter, syringe, applicator, each a rig with its tip at the origin), `rig.py` (the theatre light rig), `timeline.py` and `operate.py` (the master's clock and what happens on a frame: the skin's press, tent and wheal keys, the strip lifted, cut and rolled out, every tool posed with its tip on the tissue).

`composer/make.py` runs a plan whose subject is `{"kind": "operative_field", "field": "great_toe_nail_unit"}` (example: `composer/plans/ingrown_toenail.json`). Each step names a `mode` (ext, sect, surg, sect2), a `camera` path from `plan.cameras`, and a `procedure` (hook_press, section_pulse, inject, free_edge, split_plate, extract_strip, swab, after); `fstate.FieldState` maps the step onto the procedure's window of the master's clock, so a step of any length runs the whole procedure. `build_field.py` builds the scene, `render_field.py` poses it (dispatched from `render.py`). Not measured for this kind: blood share (it is a shader value of the skin, not a tagged body) and mesh jumps (one mesh with shape keys).

The generic part-set scene (`build_parts.py`) wears the same skin (slot `skin`) and the library's satin steel on its instruments.

```bash
"$PY" anat_kit/composer/make.py anat_kit/composer/plans/ingrown_toenail.json --work .astra-work/composer/ingrown --draft --force
"$PY" anat_kit/composer/compare_sheet.py MASTER.mp4 FRAMES_DIR OUT.png      # master row over draft row, same frames
"$PY" anat_kit/run_tests.py                                                  # every test file under anat_kit
```

The nightly's `day.py run` is paused while `factory/DAY_RUN_PAUSED.txt` exists (its first line is the reason); the rest of the nightly, including the audit, runs. Delete the file when the generic path has reproduced the master.


Factory hardening preflight (no upload or render):

```sh
/Users/isaac/projects/verdict-kr/work/.venv/bin/python anat_kit/factory/preflight.py
```

This checks the production plans through the shared planner/composer/day contract,
source mappings, caption visibility, event sound, persistent assets and licences,
then judges the latest local master-quality review draft and runs the full test
suite (including planner/channel tests). `--movie PATH` selects a current local
review draft. Exit 0 / READY requires every gate and no owner pause; missing media
or sources produce NOT READY with reasons. It never removes `DAY_RUN_PAUSED.txt`.
`day.py run` now renders review drafts with the full master preset and full bar.
New Korean claims must be mapped to verified sentences in `planner/pubmed_sources.json`;
unknown PMIDs, mismatched translations and missing mappings fail before rendering.

Recorded effects excluded from Git live in `$ANAT_SHARED_WORK/anat_kit/assets/sfx_cc0/`, with each numbered MP3 beside its CC0 HTML receipt. Preflight reports any missing recording before production.
