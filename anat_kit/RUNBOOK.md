# anat_kit runbook — 30 s medical-CG short, for a Sonnet-class builder

Bar (CEO): solo, <= 2 h from brief to locked final, <= 5 drafts including the first, final >= 9.5 (Fable scale), no P0.
Do the steps in order. Do not skip a step because a draft "looks fine". A step that fails stops you until it passes.

Tools: Blender `/Applications/Blender.app/Contents/MacOS/Blender`. `PY` = `/Users/isaac/projects/verdict-kr/work/.venv/bin/python` (PIL, numpy, scipy, whisper).
`PYSCI` = `/Users/isaac/projects/verdict-kr/work/research/tts_bakeoff/venvs/melo/bin/python`. One Blender job at a time (`pgrep -x Blender`); kill only PIDs you started.

## Fixed rules (a breach fails the run)
- Never edit `gates/thresholds.json` to make a draft pass. Every change needs `PY gates/thresholds.py record "<reason>" <keys>`; the meta-gate and every media check refuse a broken lock.
- Never edit `rubric.md`, the enforcement of an existing class in `defects.yaml`, or a gate's code during a measured run. New findings ADD classes (step 8).
- Report a fix only if the crop cut from the new mp4 shows it (step 6). A scene key, a gate value or "I changed build.py" is not proof.
- Never overwrite a draft mp4 that a review is reading; every draft gets a new tag (`draftNN`). review_gate voids a review if the md5 changes.
- Wording follows SOURCES.md: conditional where the source is conditional, model figures marked as models on the same frame, no timelines or certainty.

## Step 1. Brief -> episode folder (10 min)
1. `work/episodes/<id>/`. Copy `episodes/anat_neck/episode.json` (schema `anat_kit/schema/episode.schema.json`) and the region pack (section R2).
2. Write SOURCES.md first: one row per on-screen number or claim (id, text, source, wording allowed). Captions and narration are written from it.
3. episode.json, beat by beat. Every beat needs:
   - `cap` (<= 7.5 characters per second of beat time — gate caption_reading_speed),
   - `evidence` with at least one CHANGE type: `pose_delta`, `pose_ratio`, `dump_change`, `anchors_visible`, `anchors_apart`, `anchors_aligned` (gate caption_evidence). An object existing (`object_scale`) does not prove an action: "muscles keep holding" needs a keyed muscle shortening in scene_dump and `dump_change` on it.
   - a narration line (`narration`) that fills the beat: <= 1.5 s silence before or after the speech (gate narration_gaps).
4. Also set: `payoff_frames` (3 frames of the payoff beat, for figure_reads_human), `establishing: true` if the clip opens on a person, `rim_frame` (a frame with the cut faces in view), `no_overlap` pairs, `rigid_bend_check`, `scene_visibility`, `kg_variant` rules if numbers are model figures.
5. Labels: only `callout`, `load`, `plumb`, `note` in labels2d. No jargon or source words on screen (도해, 참고, 출처, source names) and no label that repeats the caption (gate on_screen_wording).

## Step 2. Pre-check before draft 1 (these classes failed most often; design them out now)
| Area | Classes (defects.yaml) | What to do before rendering |
|---|---|---|
| Truth | caption-claims-something-not-shown, payoff-shows-consequence, wording-stronger-than-source, model-figure-qualifier-late-or-small | every caption has change evidence; qualifier label starts on the same frame as the first model number and is >= 48 px |
| Hook | hook-no-physical-motion, opening-subject-speck-no-event, hook-starts-small-held-pose, establishing-shot-not-in-frames | subject >= 30 % of the band at f12, motion from f0, no hold before the first label; a person opening holds >= 1.5 s |
| Figure | payoff-figure-small-or-dim, human-figure-reads-as-human, payoff-pose-implausible-and-pierced | payoff person >= 2/3 of the band height, lit like the ending, head above the shoulders, no bone through skin (add penetration pairs) |
| Geometry | interpenetration-jaw-through-neck, white-fragments-and-rod-leftovers, object-visible-outside-its-beat, hidden-object-renders-dark-marks | `no_overlap` pairs; `scene_visibility` windows; KEEP list in solids.py; objects that fade out are also hide_render keyed |
| Materials | materials-rim-annulus-tendon-missing, disc-annulus-and-tendon-ends, nucleus-protrudes-as-white-bead, fast-draft-preset-speckle | Rim_ bevel >= 0.45 mm on every cut structure; disc rings, nucleus inside the cut face; check translucent skin at the draft preset (speckle gate) |
| Labels | leader-lines-crossing, unreadable-small-text, graphics-cover-the-subject, plumb-dots-off-landmarks, text-drawn-in-3d-layer | 2D labels only; >= 48 px; legend away from the anchors it explains |
| Motion | judder-periodic-low-delta-frames, pose-step-at-caption-change, transition-whips-through-figure, dead-time-no-event | camera moves >= 20 frames, eased; no pose step on a caption change frame |
| Audio | narration-masked-by-sfx, narration-gaps-inside-beats, narration-misheard, audio-level-balance | duck SFX under speech (voice >= 6 dB over SFX, 300 Hz-4 kHz); no long SFX under a line |

## Step 3. Build
Region pack + stage-C `build.py` (sections R2, R3). Run the geometry gate and three stills (section R4) before any full draft.

## Step 4. Draft (one command)
`PY anat_kit/run.py episodes/<id> draftNN --draft --prev draft<NN-1>` (no `--prev` on draft01).
Before draft02 onward, write `episodes/<id>/changes.json`: `{"draftNN": {"windows": [[f0, f1], ...]}}` = every frame range you changed. The gate fails if those ranges do not differ from the previous mp4 (draft19 carried draft17's payoff).
Outputs: `draftNN.mp4`, `sheet_draftNN.png`, `gates/draftNN_*.json`, `gates/draftNN_media.json`.

## Step 5. Gates (all must pass; do not request a review on a failing draft)
`gates/draftNN_gates.json` (video_gates: fps, freeze, hue, noise, hook, safe area, flash), `_checks.json` (caption_truth, subject_size, rigid_bend, leaders, text_size, dead_time, plumb, cadence ...), `_penetration.json`, `_audio.json`, `_narration.json`, `_facts.json`, `_provenance.json`, `_description.json`, `_defects_meta.json` (must be ok), `_media.json` (draft_checks.py: mp4 vs its own frames, changed beats, claimed fixes, speckle, figure, establishing, caption evidence, reading speed, wording, narration SNR and gaps, rim bevel, 3D text, threshold lock).
A failing gate: fix the scene, not the gate. If you believe a gate is wrong, stop and report it; do not edit it.

## Step 6. Self-crops (from draft02)
1. Copy the last review's P0/P1 to `episodes/<id>/items.json`: `[{"id","frame","box":[x0,y0,x1,y1] band px,"claim":"fixed"|"partial"|"not_fixed"}]`.
2. draft_checks writes `gates/verify_draftNN.png` (previous vs new crop, cut from the two mp4s at the reviewer's coordinates). Open it. Mark `fixed` only if the after crop shows the fix; an item marked fixed whose crop did not change fails the gate. A changed crop is not yet a fix: review_gate receives the same crops and judges them.
3. Open `sheet_draftNN.png` and the bottom of the full frame (y 1500-1920). Fix what you see before step 7.

## Step 7. Review gate (the grader, Opus by default)
`PY anat_kit/gates/review_gate.py episodes/<id> draftNN --draft` (finals without `--draft`). About 6 min and $2.5 for 2 runs.
It cuts the material from the mp4 (1 fps sheets, 12 stills, bottom crop, items.json crops, luma steps, loudness, transcript), applies rubric.md, re-checks each P0 on a native crop, and writes `gates/draftNN_review_opus.json`: `final` (mean of 2 runs, rubric formula), `scores`, `p0`, `p1` (frame + box), `p0_rejected`, `not_checked`.
Pass = final >= 7.5 on Opus (calibrated, section C) and no confirmed P0. Fable is not called in the loop.

## Step 8. Fix loop (max 5 drafts including draft01)
For each P0, then each P1 in `p1` order:
1. Find the class in defects.yaml (search the description). Fix the cause in the scene. If its gate missed it, note that in the class (the gate is fixed after the run; do not change it now).
2. A finding no class covers: append a class (id, description, sources with frame/box, enforcement). Automated if a measurable check exists (media_checks.py + a fixture cut from this draft that FAILS it); else runbook with a justification. Run `PY anat_kit/gates/defects_meta.py`; it must be ok before the next draft.
3. Add the frame ranges to changes.json and the items to items.json, then step 4.
Stop rule: the same item failing on 3 drafts, or draft05 failing review_gate, ends the attempt; report the items and the classes they map to.

## Step 9. Final
1. `PY anat_kit/run.py episodes/<id> final --final-fast --prev draftNN` (measure 30 frames first, section R5). All step-5 gates must pass at full quality (noise and clip are blocking on finals).
2. `PY anat_kit/gates/review_gate.py episodes/<id> final` must pass. Log the FIRST review_gate score of the locked file and the final score in LOG.md; no best-of re-scoring.
3. Measured episodes only: one Fable audit `review_gate.py episodes/<id> final --model fable` (pass = 9.5). Its result recalibrates section C.
4. A human listen and a phone playback (class human-listen-and-phone-not-done): one LOG.md line with who and which phone.

## Worked examples
- Wisdom (jaw, 10 s, `episodes/anat_wisdom`, 34 drafts to Fable 9): most rounds went to the tooth asset (no cusps or roots: sculpt a real molar first), stray slabs and blobs (KEEP list + hide tests), clipped crowns (exposure, section R3), the nerve canal shape, the cut trace and the kerf. For step 2: fix assets and exposure before draft 1; most wisdom classes are jaw-specific runbook classes now.
- Neck (cervical, 33-36 s, `episodes/anat_neck`, 19 drafts, Fable 9 at draft15/16, 8.5 at draft17): rounds 1-9 went to captions the picture did not show, plumb landmarks drawn off their bones, leftovers found only by ray cast, and judder from a joint tremor; rounds 10-13 to disc material, a still muscle beat, a small dim payoff figure, narration masked by SFX, and a draft whose claimed changes were not in its picture. Each of those is a gate or a step-2 pre-check now.

## C. Review gate calibration (2026-11-21)
Opus (claude-opus-5-5 via `claude -p`) with rubric.md on three drafts Fable had scored: neck draft15 (Fable 9) 6.0/5.5/5.5/6.0/6.0, neck draft17 (Fable 8.5) 6.0/7.0/5.5, wisdom draft34 (Fable 9) 5.0/4.5/4.0. Opus is 2.3-4.5 points harsher, spreads +-0.75 between runs, and did not order draft15 above draft17. It agreed with Fable on the main draft17 P0 (spikes through the back, dropped head in the payoff); about half of its other P0s were misreads of downscaled stills (text caught mid-scale, noise), which the native-crop re-check now rejects. The bar is therefore: mean of 2 Opus runs >= 7.5 (above every score Opus gave to Fable-8.5/9 drafts) and no confirmed P0. There is no Fable >= 9.5 sample yet, so the bar is provisional: the first Fable audit of a final resets it (thresholds.py record with the pair of scores). The episode.json and SOURCES.md on disk were newer than draft17 and draft34, which inflated the facts findings in those runs.

## D. Defect registry and meta-gate
`defects.yaml`: one class per defect type ever flagged (wisdom reviews 1-21, CEO checks, rights files, neck reviews 1-13, owner rounds, process failures). Enforcement: `gate` (a check plus a fixture from a real bad draft that must FAIL; `check: media` runs `gates/fixtures/<id>/check.json`), `alias` (same defect type as a gated class), or `runbook` (crop verify + review_gate, with a justification of why it is not automated). `gates/defects_meta.py` fails if a class has no enforcement, a gate fixture passes, a runbook class has no justification or is not listed below, an alias points nowhere, or the threshold lock is broken. Real fixtures are rebuilt by `gates/fixtures/make_real_fixtures.py` (their mp4/png/flac are gitignored; defects_meta restores them from work/fixture_media/anat_kit, or rebuilds them from the draft folders).

Runbook-enforced classes (crop verify at the frames in their `crop_fixture`, ray cast + `hide_test.py` for leftovers, review_gate for appearance): lobe-reads-as-glossy-bead, material-reads-wrong-colour, white-fragments-and-rod-leftovers, ghost-mesh-panels-halo-neon-jagged, arc-fade-patch-and-contact-disc, ghost-mesh-wires-and-fans-materials, pose-step-at-caption-change, shoulder-bones-brighter-than-spine, lobe-pale-touch-soft, cord-stick-and-muscle-tip-through-fade, full-frame-bottom-unchecked, oval-beside-cerebellum-reads-as-ear, mouth-smear-loops-scratches-kink, bones-colour-and-disc-annulus, disc-beat-loops-nucleus-strokes-beads, hook-starts-small-held-pose, human-figure-reads-as-human, establishing-shot-at-least-1-5-s, disc-annulus-and-tendon-ends, nucleus-protrudes-as-white-bead, sheet-or-shell-over-muscle, payoff-pose-implausible-and-pierced, gap-graphic-without-reference, transition-whips-through-figure, wording-stronger-than-source, model-figure-qualifier-late-or-small, human-listen-and-phone-not-done, sfx-without-matching-visual-event, overlay-panel-render-artifact, subject-not-separated-from-background, graphic-lags-caption, label-placed-over-unrelated-structure, caption-overstates-evidence, credit-rights-provenance-paperwork, foreground-occluder-ramus-slab, stray-geometry-specks-bars-lines, lower-left-corner-blob, pink-band-on-ramus, floating-detached-or-separated-mesh, jaw-bone-missing-or-wrong-material, material-reads-as-clay-wax-plastic-concrete, tooth-asset-not-real-molar-mesh, tint-or-colour-cast-on-subject, clipped-whites-overexposure, low-contrast-colour-wash, focus-and-motion-blur-hides-subject, single-frame-pop-or-flash, camera-move-snaps-no-ease, assembly-framerate-judder, cut-trace-bur-chips-spray-unconvincing, kerf-gap-wrong-size-or-colour, bur-overcuts-into-nerve, nerve-canal-shape-and-routing-wrong, ghost-fade-and-composite-seams-nerve-beat, callout-bracket-misplaced-or-illegible, shorts-ui-safe-zone-brand-block, socket-and-sectioned-bone-shape-wrong, leftover-geometry-in-socket-or-after-removal, seam-ring-artifacts-on-tooth-and-cut-face, gum-geometry-wrong, faceted-polygon-edges, scene-discontinuity-or-missing-context, incomplete-or-hollow-anatomy-parts, neighbour-anatomy-pose-or-shape-wrong, layout-copies-reference-template, licence-terms-undecided, asset-licence-or-origin-unverified.

## E. Proof rules (fixed by the CEO)
- Solo: assets and render tools fixed before the start may be used. After the start, any edit to the script, shots or render by a human or a higher model makes the run a FAIL. The grader only reviews; it never edits.
- 2 h: wall clock from the brief to the locked final file, including render, review and fixes. Asset-pack build time is logged separately (LOG.md). No episode-specific prep before the start.
- Versions: before episode 3's brief, assets, tools, thresholds and rubric are frozen and tagged in LOG.md. Episode 3 is the first Sonnet-solo measurement, episode 4 (a different region) the reproducibility check; a tool change between them means a new tag, never pooled.

---
# Reference (technical notes that came from review failures)

## R1. Licences and credits
Asset source for new work = BodyParts3D 4.0 (DBCLS, CC BY 4.0). No in-video credit (owner round); attribution is gated on description.txt (layout/make_description.py from ABOUT_BLOCK.txt + SOURCES.md; gates/description_gate.py: DBCLS string verbatim "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International", source link, CC BY 4.0 link, changes, other assets, narration voice). Never write "CC BY-SA" for BodyParts3D material. Z-Anatomy is not used for new work; `provenance_gate.py` fails any Z-Anatomy trace. The wisdom episode keeps its own dossier (anat_wisdom/review/rights_dossier.md).

## R2. Region packs
- neck/cervical: `episodes/anat_neck/base_bp3d.py` (FMA parts from the DBCLS OBJ archive, welded, `src` tagged with FMA/FJ/sha256) -> `solids.py` (voxel remesh = ONE closed solid per structure, one cut at x = 0.001 with trabecular fill + cortical rim tube; discs fitted to the endplates; own cord/roots/ganglia) -> `neck_solids.blend`. Names: `Vertebra C3..C7, T1..T4, Axis (C2), Atlas (C1), Skull, Mandible, Disc_*, Nuc_*, SpinalCord, SpinalRoots, SpinalGanglia, Rim_*`, muscles `*.l`.
- jaw: sections R3 and R4 (wisdom).
- New region: copy base.py (change the regexes) and solids.py (smooth_solid -> cut_half -> cortical_rim), run `hide_test.py` on every frame class, delete anything not in a KEEP list.
- Kit components (`blender/kit_spine.py`, reuse, do not rewrite): `smooth_solid`, `cut_half`, `flatten_cut`, `cortical_rim`, `disc_between`/`nucleus_from`, `FKChain` (flexion = +X), `Posture` (named states, eased, baked per frame), `skin_to_bodies`, `tint_material`; kit.py: `vkey, vis, add_fade, CameraPath, pulse`. 2D: `labelpos.py` projects anchor empties; `labels2d.py` draws labels above the 3D.
- Neck posture: 8 joints bottom to top [C7/T1 ... C0/1]; flexion fractions [.07,.12,.15,.15,.14,.11,.08,.18]; "turtle" = [8,10,10,8,4,-4,-14,-22]. Parent anchors at rest with an identity inverse (FKChain._parent bakes the saved frame's pose into the parent inverse).

## R3. Build rules (each from a review failure)
- One continuous camera; subject 40-50 % of the band width; transitions >= 20 frames, eased.
- Translucent frosted bone with the subject inside; no porthole or lens windows (glass bubble); drop the far half of bilateral meshes (`mask_halfspace`).
- One highlight hue (`HIGHLIGHT`) on the subject; nerves yellow are the only other saturated colour; pulses are single ease-in/out.
- Contact: `seat_against` (world BVH). Nerves/vessels: `tube_from_points`. Glow on a contact via `point_mask_emission`, not whole-object emission.
- Never animate EXACT booleans on anatomy (single-frame collapses read as strobes); split statically with `split_by_plane`, scale a filler slab to show a cut.
- Cutaways: a flat section (`cutbox` + boolean once, baked), opaque trabecular cut face, cortical ring; triangulate cut n-gons before `inset_cut_faces` (concave n-gons rendered black). To diagnose a black patch, swap the cut material for plain grey: still black = geometry.
- Fading layers: `add_fade(mat)` to 0, then hide_render keyed (an alpha-0 object still renders dark strokes).
- Instruments never reach a nerve: `clearance` pairs in the geometry gate. Kerf 0.3-0.4 mm.
- Exposure: enamel base about 0.80, coat 0.5, key light 1 (crowns clipped at 4 and 2).
- Find a covering object by ray cast at the cited pixel and by hide renders of suspects, never by guess.
- Mesh pitfalls: leftover un-joined bones render as grey scraps (KEEP list); new objects have stale matrix_world (update the view layer before parenting); booleans on thin discs return empty meshes (bisect + fill).

## R4. Geometry gate and stills
`Blender -b <id>.blend -P anat_kit/gates/geo_gate.py -- geo_spec.json` (`geometry_gates` from episode.json; `"stable": [moving pieces]` catches per-frame collapses). Stills: `Blender -b <id>.blend -P anat_kit/blender/rset.py -f 15 -f 120 -f 270 -- //stills/s_ 64 100`.

## R5. Render presets
`rset.py --draft` = 25 % resolution, 4 spp + OIDN, no DOF or motion blur, low bounce caps (RS_PCT / RS_SPP override). It speckles translucent skin (class fast-draft-preset-speckle): if the speckle gate fails, raise RS_SPP for the draft rather than reviewing an unreadable figure. `--final-fast` = 24 spp, adaptive 0.03, OIDN, light paths capped, 100 %. Speed is dominated by per-frame scene evaluation; measure 30 frames (`-s A -e B -a`) before a final.

## R6. Narration
layout/narration.py: Qwen3-TTS Sohee, placed at beat.t0 + 0.15 s, ducked SFX (writes sfx_ducked.wav for the SNR gate), lexicon 'C자' -> '씨짜', 'S자' -> '에스짜'; captions keep the written form. Pace 6.2-6.6 syll/s, pauses <= 0.2 s (narration_gate.py also checks WER <= 8 % and sync).
