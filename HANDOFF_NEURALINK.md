# Hand-over: the brain-implant film (뉴럴링크 뇌 임플란트 이식), branch work/neuralink-run

State on 7 Dec 2026. The topic goes through the official path (`day.py run`), run 8 produced a complete 60 s draft that the draft bar refused on two lines, and the film is
not deliverable. Nothing is rendering. Do not start from the film: start from the parts and the gaps below.

## What exists

| Part | Where |
|---|---|
| Topic entry, film length, owner notes, fixed title form | `anat_kit/factory/topic_signals.json`: `lengths_s` (66 s), `plan_notes` (the owner's rules for this film, 12 numbered), `title_formulas` (question form) |
| The curated needs (subject, instruments, actions) | `anat_kit/warehouse/needs.json`, entry `뉴럴링크 뇌 임플란트 이식`, marked `"curated": true`: `day.write_plan` uses it instead of asking a model (`day.py curated_needs`) |
| Head/skull/cortex set `left_motor_cortex_site` | warehouse manifest asset; built by `warehouse.acquire_subject`; BodyParts3D skin of the head cropped from FJ2810 at z = 1400 mm (`warehouse.py` `CROPS`, `crop_above`), ears (`external ear`), eyebrows, frontal/left parietal/left temporal/occipital bone, seven left gyri. Its view hint (left profile, macro 60 mm, micro 12 mm, `look`: dark room, hard key, mirror trick, drape) is in the need's `view` and in the manifest record's `need.view` |
| Scalp as a 4.5 mm layer from the double-walled skin | `composer/parts.py` `scalp_field`, `SCALP`; Taubin smoothing of skin meshes `save(..., smooth=30)` |
| Cortex folds (contour lines of one smooth noise, subdivided) | `composer/parts.py` `cortex_folds`, `FOLDS`; used in `static()` for slot `brain` |
| `over:A:B` landmark (the scalp over the cortex), `micro` scale | `composer/parts.py` `over`; `composer/pstate.py` `_over`, `place`, `SCALES`, `DRAWN`; view hint `micro_field_mm`, `macro_field_mm` |
| Actions `trephine` (ring cut, then the disc freed) and `thread` (threads with contact pads, hub fan, optional hair) | `warehouse/primitives.py`: `FAMILIES`, `threads`, `thread_mesh`, `hair_mesh`, `disc_mesh`, `field` (trephine branch); composer: `parts.py` `dynamic` (thread and disc branches), `pstate.py` `disc_pose`, `FACING` |
| Bone disc that lifts out | `build_parts.py` ("The disc a trephine frees"), `pstate.disc_pose` |
| Blood: film along the cut edge, runs, pool | `pstate.py` `debris` (specs of kind `bead`, with `edge` and `run`), `build_parts.py` ("blood at a cut edge", `film_last`, `film_low`, pools) |
| Heat (redness of a wound) blended across actions | `pstate.py` `heat` |
| Materials: scalp (pores, stubble), bone with diploe at a cut wall, cortex (folds' shading, vessels, AO, heartbeat), drape, steel bevels | `build_parts.py`: `b_scalp`, `scalp_material`, `wall_mix`, `TISSUE['brain']`, `TISSUE['bone']`, `shade(vessels=, occlusion=, cut=)`, the `Edge bevel`/`Weighted normals` modifiers on instruments, `Sterile drape` |
| Instruments: toothed trephine, robot needle head, implant puck (+ a seated variant), library No. 15 scalpel | `warehouse/instruments.py` (`_trephine`, `_robot_needle_head`, `_implant_puck`, `_seated_implant`, `TIPS`, `RIMS`); the scalpel by `warehouse/library_tool.py` and `warehouse.acquire_instrument` (a catalogue instrument the library can build is exported to a mesh; `has()` no longer counts a mesh-less catalogue entry as on the shelf) |
| Question title form | `channel/experiments.py` `FORMULAS['question']` |
| Source rule (owner, 7 Dec: a source is optional, a figure needs one) | `planner/sources.py` `claim_problems`, `planner/plan.py` (claim handling, number rule, RULES, `write`), `planner/plan.schema.json`; composer `pstate/fstate/state` pmid lines; `day.description` |
| Draft by default for `run` | `anat_kit/factory/day.py` `run(..., draft=True)`; the master is `day.py master DATE` |

## Commands

One run of the official path (draft, 270 x 480, 2 samples; the command of the brief; exit 0 draft passed, 2 not):

    cd /Users/isaac/worktrees/verdict-kr/factory-neuralink
    export PYTHONPATH=/Users/isaac/worktrees/verdict-kr/factory/.astra-work/kit-deps
    /Users/isaac/projects/verdict-kr/work/.venv/bin/python anat_kit/factory/day.py run --date 2026-12-07 --topic "뉴럴링크 뇌 임플란트 이식" --tries 1

Typical duration of run 8 (60 s film, one machine shared with another render): plan 5 min (Sonnet), `parts.py static` 2 min, per-frame meshes (`parts.dynamic`, 4 processes) 36 min,
meshcheck + scene build 15 min (scene.blend is 6.7 GB), probe 13 min, plates 22 min, audio and compose 7 min, bar 2 min: 1 h 43 min in all. A 66 s film is about 10 % more.
The work folder is `.astra-work/factory/DATE_<sha6 of the topic>`; a plan that still passes is kept and reused, so to plan again move the folder away
(`mv .astra-work/factory/2026-12-07_04a56c .astra-work/factory/2026-12-07_04a56c_old`). Run 8's folder is there with its plan, 1800 plates and `draft.mp4`.

One still, or a few, in about a minute (meshes of just those frames, a small scene, a draft-preset render):

    export PYTHONPATH=/Users/isaac/worktrees/verdict-kr/factory/.astra-work/kit-deps:/Users/isaac/projects/verdict-kr/work/episodes/anat_rootcanal/production
    /Users/isaac/projects/verdict-kr/work/.venv/bin/python anat_kit/composer/preview.py .astra-work/factory/2026-12-07_04a56c 330 900 1250 --res 540 --out /tmp/stills

The folder needs `cache/STATIC_DONE` (a run's folder has it). Changing `parts.py`, `primitives.py` or the plan's actions invalidates the per-frame meshes (see below): run
`parts.py static` again in that folder (env `COMPOSER_WORK`, `COMPOSER_PLAN`, `COMPOSER_PLATES=draft`, run from `anat_kit/composer`) before previewing.

## What can be reused, and what invalidates it

`make.make` keeps three stamps in `cache/`: geometry, scene, plates. The subject's meshes (context, heroes) rest on the subject and the set record only (`subject.sha`).
- Per-frame action meshes (`actN_*.npz`) are kept or dropped one action at a time by `parts.static` from a key of (parts.py + primitives.py source, cut, view direction, the action's own dict, the reshapes before it on the same part). Any edit to `parts.py` or `primitives.py` drops all of them (25-40 min to make again). `pstate.py` edits that change an action's dict (`into`, `at`, `draw`, `target`) drop that action's.
- `scene.blend` is rebuilt when `build_parts.py` or the geometry changes; edits to `build_parts.py` alone leave the meshes. `render.py` / `compose.py` / the pose code change only the plates.
- The plan's steps and cameras are part of the geometry stamp: a new plan means new geometry for every action whose dict changed.
- The set record (`need.view`: macro/micro field, `look`) is read at `parts.frame()` (landmarks.json, cached in the work folder) and at the scene build; after changing the view hint delete `cache/landmarks.json`.
- Re-registering an instrument (`W.acquire`) changes files under the shared STORE (`/Users/isaac/projects/verdict-kr/work/anat_kit/warehouse`): do not do it while a render of any worktree is using that instrument.

## Traps met, and how each was solved

1. Title gate: `make.refuse` once had its own regex for the "…할 때/하면 …에서 생기는 일" form only; a clock-form title was refused after the plan had been written (run 1). Upstream has since unified it (`make.refuse` = `plan.problems`, which asks `experiments.title_problem`); the question form was added there. If a plan's title is refused, run `python channel/experiments.py title "TITLE"`.
2. Planner timeout: the Sonnet call can hang for 900 s; `subprocess.TimeoutExpired` used to crash `day.py` with no ledger row. `planner/plan.py sonnet` now turns it into `Refused('claude -p gave no answer in 900 s')` (upstream may not have this line: check). Just run again.
3. Mesh jump check on threads (`meshcheck.py`): it reads each frame mesh's signed volume; an open tube's volume depends on where it lies, so the thread family "jumped" at every new thread (act5, f1001...). Fixed by closing the tube ends (`primitives._tube` end caps), so a thread has a true volume that grows.
4. Fail-closed meshes (upstream `mesh_files.read`): a missing mesh is a failed build. `parts.dynamic` makes no mesh for an instrument-put-in (`insert` with an instrument) or a removal that spares; `build_parts.py` now skips them in the bodies loop. A preview scene without these meshes used to build; now it raises `Required mesh missing: act3_final.npz`.
5. Frames with no `final` run: when an action starts on the frame its predecessor ends, the predecessor's end state had no frame, was never keyed, and stayed on screen for ever (the intact scalp over the opening). `visible(o, final)` is now called even for an empty run.
6. Cuts at a hand-over (run 8, cut_rate 2.0 against 0): the heat (redness) jumped from one action's place to the next at f480; the thread lamp switched on in one frame at f990. `pstate.heat` now blends the spots of every action; the lamp ramps over 24 frames.
7. Sound (run 8): one recording came round every 240 frames. Upstream now owns the mapping in `composer/event_cues.py` (`ACTION_SOUND`, merged windows per event); this branch added `trephine='sizzle'`, `thread='tick'` and per-instrument cues for `insert` (implant: `pop`, needle: `dab`).
8. Probe margins: run 2 stopped at the probe (motion 7.0 against 10.96, busy 0.0146 against 0.0236) because the film was one wide shot of a still head. What fixed it is the picture, not the margins: tighter macro views (60 mm of field), the view set `mid:whole` then `macro:` then `micro:` then `macro:`, and a pulsing cortex and moving instruments. The probe then passed (motion 12.1, busy 0.034). Do not touch `MARGIN`.
9. `part_set` camera is arbitrary for a symmetric set; the head set therefore fixes its view in `need.view` (`parts.frame`). Use `over:A:B` for places that must stack (scalp, skull, cortex) instead of `between:A:B`.
10. A shared `.gitignore` allows only text and code files; `.astra-work/` is untracked on purpose.
11. Test hygiene: `anat_kit/factory/test_hardening.py` and `test_day.py` must not be run in one process (`unittest test_hardening test_day`): `day.LEDGER` is fixed at the first import and a `setUp` truncates the real ledger. `run_tests.py` runs them apart.
12. commitlore: the commit hook wants `X-Claude-Session:` as the trailer key (the unprefixed key is refused) and `commitlore commit -m ...` rather than `git commit`.

## Tests changed by the owner's rule changes (7 Dec 2026)

- `planner/test_plan.py`: the "depicted by no step" refusal is gone (a claim need not be used); added the owner-rule test (a plan with no claims passes; a figure in a caption needs a claim with a note, pmid or locator; a step citing a claim that is not there is still refused; a claim without a pmid names its source) and the question-title test.
- `anat_kit/factory/test_hardening.py` `test_05`: was "claims need cached pmid and translation"; now `test_05_claims_are_checked_against_the_cached_record_when_there_is_one` (no reviewed mapping required, a claimless plan passes, a malformed pmid and a contradicting cached record are refused).
- `anat_kit/composer/test_field.py`: an empty pmid on a step is no longer a refusal; a malformed one (`'12'`) is.
- Gate lines changed: `planner/sources.py claim_problems` (the reviewed-mapping and "at least one verified claim" lines removed), `planner/plan.py` (the unused-claim line, the percentage ban in captions, the PubMed refusals in `write`, RULES), `composer/pstate.py / fstate.py / state.py` ("cites no pmid"), `channel/experiments.py` (`question` formula, `channel/test_experiments.py`).
- `anat_kit/factory/test_day.py`: `Draft` (run defaults to a draft; only `master` renders the master).

## Staged but not rendered

Everything in the table above is in the branch; the last full render (run 8) predates: the toothed trephine, the robot needle head, the implant puck, the library scalpel (all registered after run 8), the machined-steel bevels and mirror world, the blended heat, the lamp ramp, the closed thread tubes, the question title and the 66 s length (a new plan will be written with both). Stills of these (dev scene, frames 0, 230, 330, 600, 900, 1250, 1500) looked clearly better than run 8's; no full film has been rendered with them.

## Gaps in run 8 (what is still wrong)

- Gate: `cut_rate 2.0` against a maximum of 0 hard cuts (f480 and f990: fixed in code, unverified in a film) and one recording recurring every 240 frames (fixed by the event cues, unverified in a film).
- Blood was drawn as a row of red comb teeth hanging from the wound rim all the way round: it reads as stitching. It needs a wet film at the cut edge with a few irregular runs and pooling. The film/run/pool code (`build_parts.py`) is the second attempt; the runs are still straight and thin.
- Thread insertion macro (f992-f1080) was blown out to pink-white: neither needle nor threads could be seen. This is the core scene. The lamp is now 4x weaker and ramped, threads are gold with pads (0.07 mm contacts, drawn 3.2x at macro), but the threads are still sub-pixel at 60 mm of field. A micro step (12 mm) shows them as thin lines; the thread next to the hair for scale is written (`hair` param) and not yet seen in a film.
- Frame 0 is a small nick on a smooth head; nothing to wince at; the first caption is a statement, not the question hook (the plan notes now ask for the question; a new plan has not been written).
- The skull reads as cream paper (diploe shows only at the cut wall); the implant is a chrome blob (the new puck has a seam and port); no dura (no source asset: the 12-05 New York Head CSF layer or a procedural membrane would do), no neurons, no electrode pads reading signals, no on-screen figure beyond "6 per minute" (a number needs a claim with a note, pmid or locator: `planner/plan.py`).
- Realism items needing a new asset, not code: a folded cortex from MRI (the 12-05 work holds the New York Head segmentation, licence allows use with the notice, and a CC BY 4.0 MRI brain; neither is accepted by `warehouse.ACCEPTS`, which is a rights decision); hair/stubble geometry; a scalp flap with a raw underside (`retract_scalp` removes a patch, it does not turn a flap).

## Other worktrees

Not touched: factory, factory-lumbar*, factory-hardening, factory-ready. Run 8's folder and the older tries (`..._try1` ... `_try7`) under `.astra-work/factory/` are mine and can be deleted; the shared STORE additions (`left_motor_cortex_site`, the instruments) are additive.
