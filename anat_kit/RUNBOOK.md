# anat_kit runbook — 10 s medical-CG short

Everything runs locally. Blender: `/Applications/Blender.app/Contents/MacOS/Blender`. Python with PIL/whisper: `/Users/isaac/projects/verdict-kr/work/.venv/bin/python`.
Python with numpy/scipy/soundfile: `/Users/isaac/projects/verdict-kr/work/research/tts_bakeoff/venvs/melo/bin/python`.
Before any GPU render, run `pgrep -f render.cjs`; if it prints a PID, wait. Kill only PIDs you started.

## 1. Episode folder
`work/episodes/<id>/` with `episode.json` (copy `episodes/anat_wisdom/episode.json` and edit: title, brand, beats with t0/t1/tag/cap, sfx events, geometry_gates, highlight).

## 2. Anatomy
Names: run `Blender -b --factory-startup -P anat_kit/blender/zinspect.py -- anat_kit/assets/zanatomy/<FBX> "<regex>"` (prints names and world bboxes in metres).
Files: SkeletalSystem100, MuscularSystem100, NervousSystem100, VisceralSystem100, CardioVascular41 (not downloaded yet), Regions of human body100 (skin patches).
Z-Anatomy and BodyParts3D have no third molars (checked the BodyParts3D parts list). TRELLIS.2 needs Linux + a 24 GB NVIDIA GPU, so it does not run on this Mac. Make one with `sculpt_molar(copy of a first molar)`: real cusps, fissures, converging roots. Re-pose a source tooth with `upright_mesh(obj, deg)`, then `seat_against` its neighbour. Teeth/meshes are posed as in the source; level a tilted plane with `CameraPath(roll_deg=…)`.

## 3. Build
Copy `anat_kit/blender/build_template.py` to the episode as `build.py`; fill anatomy, actions, camera. Rules that came from review failures:
- One continuous camera; no cut to a different-looking scene. Subject structures fill 40–50 % of the band width.
- Translucent frosted bone (`frosted_bone`, ghost 0.8) with the subject inside; no porthole; drop the far half of bilateral meshes (`mask_halfspace`).
- Exactly one highlight hue (`HIGHLIGHT`) on the subject; nerves yellow (`NERVE_YELLOW`) are the only other saturated colour. Pulses are single ease-in/out (`pulse`).
- Contact between structures: `seat_against` (world-space BVH). Nerves/vessels: `tube_from_points` (round, no branches).
- Instruments: show the working tip only (no dark handpiece heads in frame).
- Never animate EXACT booleans on anatomy. They collapse on single frames (the root went to 6 verts on f135/138/149, which read as strobe flashes). Split statically with `split_by_plane`. Show a cut progressing by scaling a filler slab, and key visibility once.
- Cutaways are a flat section (`cutbox` + boolean once, baked). Use opaque `Trabecular` on the cut face and `inset_cut_faces` for a cortical ring. No sphere/lens windows: they read as a glass bubble.
- Nerves are one `tube_from_points`. Where the section plane crosses the nerve, put the nerve in a canal groove (the tube mesh is also a cutter). Remove stray islands with `drop_small_parts` (they render as grey ovals).
- Glow on a contact goes through `point_mask_emission(mat, node, point, r)`, not whole-object emission.
- Gum or periosteum over a crest: `drape_sheet` on a world BVH of the bone with `gum_material`, opaque. Reflect it as a flap before the instrument enters.
- Fading layers (skull or context): `add_fade(mat)` to 0, then hide. Never pop.
- Warnings (nerve gaps): show them while the structure that makes the gap is still in place, with a dark bracket and a 3D label (`COPY_ROTATION` to camera).
- Instruments must never reach a nerve. Add `"clearance": [["BurHead","Nerve2",0.001,f0,f1]]` to the geometry gate, which checks every frame. The bur stops at about 55 % of the depth and the rest cracks.
- Kerf: 0.3–0.4 mm (10–15 px in close-up) with dentin cut faces. `split_by_plane` marks cap faces by planarity, because triangle_fill does not return them (they rendered as glassy plates).
- Callouts: white emission text on a dark bevelled pill, at least 48 px at full resolution. Fade in and out by scale. Point the bracket at the anatomy the caption names (root apex for "뿌리 밑").
- Cutaway clip box: the full buccal depth (a shallow box leaves a translucent bone veil over the section, which read as "beige on beige"), and the y range ends at the ramus (a box into the ramus cuts a gap in it).
- Camera transitions between beats take at least 20 frames, never a whip from standstill.
- Exposure: enamel base around 0.80, coat 0.5, key light energy 1 (reviews 3 and 4 found the second molar clipped at 4 and 2).

## 4. Gates (must pass before the full render)
- Geometry: `Blender -b <id>.blend -P anat_kit/gates/geo_gate.py -- geo_spec.json` (write `geometry_gates` from episode.json to geo_spec.json). `pass: true` required. Add `"stable": [moving pieces]` to catch meshes that collapse per frame.
- Stills: render 0.5 s, 4 s, 9 s: `Blender -b <id>.blend -P anat_kit/blender/rset.py -f 15 -f 120 -f 270 -- //stills/s_ 64 100`. Look at them against the refs; iterate.

## 4b. Draft loop
`Blender -b <id>.blend -P anat_kit/blender/rset.py -a -- //frames_draft/f_ --draft` (about 7 min). Assemble to draftNN.mp4, make sheet_draftNN.png, and run video_gates with `--draft`. The `flash` gate checks every band frame and must pass. Do not trust a single-frame check.

## 4c. Verifying a review round (required before reporting)
- For every P0/P1 the review cites, write `{"id","frame","box"}` (band px) to items.json and run `anat_kit/gates/verify_sheet.py BEFORE_FRAMES AFTER_FRAMES items.json verifyNN.png`. Report an item as done only if its after-crop visibly shows the fix. List the rest as NOT DONE. A scene key or a gate value is not proof (draft13 reported a nudge, a spray and a pulse that were invisible).
- Effects (spray, mist): render the cited frames again with `rset.py ... --hide=Chip,Mist`, then `anat_kit/gates/ab_gate.py ON OFF roi min frames…`. Speck counts on single frames are invalid, because camera and bur motion add as many specks as the spray does.
- Leftover geometry: list every object visible at the cited frame (print names), then hide candidates one at a time and render that frame. The socket "shell" was the translucent lingual bone seen through the socket; a small lingual clip_box around the socket removes it.
- Third molar: `anat_kit/assets/third_molar_l.blend` (`make_third_molar.py`). Seams between split halves are hidden by showing the whole tooth until the bur arrives.

## 4d. One-mandible cutaway (draft18 recipe)
1. holes_fill the Z-Anatomy jaw, union a bevelled bone fill over the tooth region (Z-Anatomy leaves a hollow crypt), then voxel-remesh (0.3 mm) into one closed solid.
2. Boolean the socket cutter (voxel-remeshed tooth x1.04, trimmed by an INTERSECT box 1.5 mm short of the lingual cortex) and the canal tube first, and the bevelled section box last. Use `boolean_apply` (EXACT, hole_tolerant).
3. **Triangulate the n-gons on the cut** before `inset_cut_faces`. The large concave cut n-gons covered the socket opening and rendered as an opaque black patch. To diagnose this kind of fault, swap the cut-face material for a plain grey BSDF: if the patch stays black, the cause is geometry, not the shader.
4. `video_gates` `black_checks` (near-black pixels in the socket region) catches it.

## 5. Render, assemble, gate the video
1. `Blender -b <id>.blend -P anat_kit/blender/rset.py -a -- //frames/f_ 64 100` (about 25 s/frame at 1080x800).
2. `PY anat_kit/layout/compose.py <ep>`; `PYSCI anat_kit/layout/sfx.py <ep>`; `PY anat_kit/layout/assemble.py <ep> <ep>/frames/f_%04d.png <ep>/final10.mp4`.
3. `cd <ep> && PY anat_kit/gates/video_gates.py final10.mp4 frames anat_kit/gates/layout_default.json` must exit 0 (fps cadence, no freeze ≥ 0.5 s, highlight clusters, noise/fireflies, hook at 0.5 s, text safe area, flash frames: luma delta > 3x local median).
4. Sheet: `ffmpeg -i final10.mp4 -vf "fps=1,scale=270:480,tile=10x1" -frames:v 1 sheet.png`.

## 6. Licences
Z-Anatomy CC BY-SA 4.0 / BodyParts3D CC BY-SA 2.1 JP — attribution text in the episode SOURCES.md and in every upload description. Poly Haven HDRI CC0. Fonts OFL. SFX procedural.

---
# FACTORY (v2) — for a Sonnet-class builder. Read this first; sections 1-6 above are the wisdom (jaw) worked example.

## F0. What you do
One episode = `episodes/<id>/` with `episode.json`, a region pack, a stage-C `build.py`, then ONE command per draft:
`python anat_kit/run.py episodes/<id> draftNN --draft` (build -> render -> label positions -> 2D labels -> layout -> SFX -> assemble -> sheet -> gates).
Final: `--final-fast` (preset in rset.py). Then `python anat_kit/gates/fable_gate.py episodes/<id> final` (score >= 9 and no P0).

## F1. Region packs (pre-validated, you only pick from them)
- neck/cervical (BodyParts3D Release 4.0, CC BY 4.0 -- the asset source for all new episodes): `episodes/anat_neck/base_bp3d.py` (imports FMA parts from the DBCLS OBJ archive, welds, tags `src` with FMA/FJ/sha256) -> `solids.py` (voxel remesh = ONE closed solid per structure, one cut at x = 0.001 with trabecular fill + cortical rim tube; discs fitted to the real endplates; own spinal cord / roots / ganglia) -> `neck_solids.blend` (about 1 min). Names: `Vertebra C3..C7, Vertebra T1..T4, Axis (C2), Atlas (C1), Skull, Mandible, Disc_C5C6, Nuc_C5C6, SpinalCord, SpinalRoots, SpinalGanglia, Rim_*`, muscles `*.l`. Z-Anatomy is NOT used for new work (CC BY-SA, 'White matter' origin unclear); `provenance_gate.py` fails any Z-Anatomy trace. Record of the download: anat_kit/ASSETS_RIGHTS.md.
- jaw: see sections 2-4 (wisdom).
- New region: copy base.py (change the regexes), solids.py (smooth_solid -> cut_half -> cortical_rim), run `hide_test.py` on every frame class; delete anything that is not in a KEEP list.

## F2. Kit components (anat_kit/blender/kit_spine.py) — reuse, do not rewrite
`smooth_solid` (subsurf + voxel remesh = ONE closed solid), `cut_half` (one EXACT boolean, cut face = trabecular), `flatten_cut`, `cortical_rim`, `disc_between`/`nucleus_from` (bisect + fill to cut), `FKChain` (rigid joints; flexion = +X rotation), `Posture` (named states, eased, baked per frame, linear), `skin_to_bodies` (hook skinning for cord/roots/muscles/line), `tint_material` (keyed amber tint), plus kit.py: `vkey, vis, add_fade, CameraPath, pulse`.
2D: `labelpos.py` projects anchor empties; `labels2d.py` draws `load` (arrow + kg), `callout`, `note` above the 3D. Labels live ONLY in the 2D layer.

## F3. episode.json (schema: anat_kit/schema/episode.schema.json)
Required: id, fps 30, duration 30-35, title (2 lines, no fixed timelines or inevitability), brand (default "Body Inside"), layout, render, beats[t0,t1,tag,camera,cap], labels[id,kind,text,f0,f1,anchor,claim], claims[id,text,source]. Every on-screen number/claim carries a `claim` id that has a row in SOURCES.md. Fades are >= 10 frames (labels2d does this).

## F4. Gates — all must pass without moving a threshold (`gates/<tag>_gates.json`)
fps cadence; no frozen stretch >= 0.5 s (keep the camera drifting through holds); single highlight hue; noise/fireflies (blocking on finals); hook at 0.5 s (a saturated subject >= 1 % of the band: the amber-tinted C-curve); text safe area; flash (composited luma delta, all frames); events/clip/black ROI checks. Stray geometry: `hide_test.py` per suspicious object (render with it hidden, diff). Layering: labels exist only in labels2d. Facts: `facts_gate.py` (every label `claim` id has a SOURCES.md row; no '10년' / inevitability wording). Rights: `provenance_gate.py` (every mesh = DBCLS file hash or `own`) and the credit gates: in-video credit "3D: BodyParts3D · 상세 출처: 채널 소개" in the last >= 1 s (6-frame fade-in), OCR check in video_gates, `credit_ui_check.py` (not covered by a Shorts UI mock, >= 28 px; if it cannot be read in 1 s, report, never shrink). Each episode ships an ABOUT_BLOCK.txt with the DBCLS string verbatim, source link, CC BY 4.0 link, the actual changes and distributor notices.

## F5. Verify, do not assume
Each draft gets `sheet_draftNN.png` and a `verifyNN.png` (verify_sheet.py before/after crops at the cited frames). Claim only what the crop shows.

## F6. Proof rules (fixed by the CEO)
- Solo: assets and render tools fixed before the start may be used. After the start, any edit to the script, shots or render by a human or a higher model makes the run a FAIL. Fable only reviews; it never edits.
- 2 h: wall clock from the brief to the locked final file, including render, review and fixes. Asset-pack build time is logged separately (LOG.md). No episode-specific prep before the start.
- >= 9: fixed rubric (anat_kit/rubric.md) on the locked final. Any P0 (medical error, unverified rights) fails even at 9. Log the first-submission score and the final score; no best-of re-scoring.
- Versions: before episode 3's brief, assets, tools and rubric are frozen and given a version tag in LOG.md. Episode 2 is the pipeline-development case, episode 3 is the first Sonnet-solo measurement, episode 4 (a different region) is the reproducibility check. If episode 3 forces tool changes, episode 4 runs on a NEW tagged version; the two are never pooled as same-version evidence.

## F7. Worked example: neck (episode 2)
Beats: neutral C-curve (amber tint hook) -> head load 5/12/18/27 kg (Hansraj 2014, "컴퓨터 모델 추정") -> curve straightens / reverses -> disc bulge toward the nerve root (oblique camera into the cut canal) -> posterior muscles fade in -> return to neutral. Posture = `Posture([(frame, [deg per joint])])`, 8 joints bottom to top [C7/T1 ... C0/1]; flexion fractions [.07,.12,.15,.15,.14,.11,.08,.18]; "turtle" = [8,10,10,8,4,-4,-14,-22] (head level, curve reversed). Wording rule from the sources: conditional ("휠 수 있다", "누를 수도"), never "10 years", never a certain outcome.

## F8. Pitfalls found in episode 2 (each is now code or a gate)
Leftover un-joined bones render as grey scraps -> KEEP list in solids.py. New objects have stale matrix_world -> update the view layer before parenting. Straight-alpha PNG RGB of faint layers fakes a flash -> composite before measuring. Booleans on thin generated discs return empty meshes -> bisect + fill. The first `pgrep -f` match was another agent's wait loop -> `pgrep -x Blender`.

## F9. Render presets (measured on the neck scene; details in LOG.md)
`rset.py --draft` = 16 spp, 50 %, OIDN (0.55-0.9 s/frame; a 990-frame draft is 10-15 min, NOT the 5 min target). `--final-fast` = 24 spp, adaptive 0.03, OIDN, light paths capped (transparent 16, total 6, transmission 4), 100 %; env `RS_SPP`/`RS_PCT` override. Speed is dominated by per-frame scene evaluation (deforming meshes + BVH), not samples. Not yet measured at full resolution; measure 30 frames first (`-s A -e B -a`) and extrapolate before committing to a final. Never run two Blender renders at once; `run.py` waits on `pgrep -x Blender`.

## F10. Credits, About block, provenance (rights closed per CEO, 2026-11-21)
Asset source = BodyParts3D 4.0 (DBCLS, CC BY 4.0). In-video credit, last >= 1 s (`episode.json credits`): "3D: BodyParts3D · 상세 출처: 채널 소개". Channel About block per episode (ABOUT_BLOCK.txt): DBCLS string verbatim "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International", source link, CC BY 4.0 link https://creativecommons.org/licenses/by/4.0/, the changes actually made, distributor notices. Never write "CC BY-SA" or "이 영상 CC ..." for BodyParts3D material. The Z-Anatomy wisdom episode keeps its own dossier (anat_wisdom/review/rights_dossier.md).

## F11. Defect registry (anat_kit/defects.yaml) -- a defect flagged once must never recur
- Every defect class ever flagged (wisdom reviews 1-21, CEO checks, neck review 1 ...) is one entry: id, description, sources (review + frame), enforcement, regression fixture. Enforcement is (a) a gate (preferred), (b) a schema constraint in episode.schema.json, or (c) a mandatory runbook check with a crop-based verify step.
- Automated checks live in `gates/checks.py` (caption_truth, subject_size, rigid_bend, leaders_cross, text_size, dead_time) and `gates/penetration_gate.py` (BVH overlap of named pairs). Episode declarations: each beat carries `evidence` (pose_delta / object_scale / anchors_visible), `rigid_bend_check`, `no_overlap`. build.py writes `pose_dump.json` and `scene_dump.json`; labelpos writes `label_pos.json`.
- Meta-gate `gates/defects_meta.py` (run by run.py, and run it before editing the registry): fails if a class has no enforcement, if its fixture does not FAIL its check (fixtures: `gates/fixtures/`, regenerate with make_fixtures.py), or if a runbook-class is not mapped here.
- PROCESS RULE: after every Fable review, before the next draft renders, each new P0/P1 either maps to an existing class (and that class's check is fixed, because it missed it) or creates a new class with its enforcement and fixture. Closing a finding without updating defects.yaml is not allowed.

Runbook-enforced defect classes (crop verify at the cited frames, hide_test.py for leftovers): lobe-reads-as-glossy-bead, material-reads-wrong-colour, white-fragments-and-rod-leftovers. Their ids are listed here so the meta-gate can map them.

Runbook-enforced (review 4): ghost-mesh-panels-halo-neon-jagged, audio-level-balance.

Runbook-enforced (review 5): arc-fade-patch-and-contact-disc. Plumb ending is gated by projected pixels (plumb_projected), not by assertion.

Runbook-enforced (review 6): ghost-mesh-wires-and-fans-materials. Landmarks are gated by what is DRAWN (`plumb_drawn`: plumb_draw.json from labels2d + label_pos `_plumb` from labelpos.py), not by anchors. Lessons that cost three rounds: (1) `FKChain._parent` bakes the pose of the frame the file was saved on into the parent-inverse, so every anchor parented after keyframing sits off the rig by that pose (A_Ear was 1 cm off the ghost's ear) -- parent anchors at rest with an identity inverse; (2) the plumb dots must be drawn at their true projected positions (the old layer put the shoulder dot at the ear's x); (3) find a covering object by ray cast at the cited pixel and by `hide` renders of the suspects, never by guess (the "pale disc" was a 14-triangle cap island of SpinalRoots).

Runbook-enforced (review 7): pose-step-at-caption-change, shoulder-bones-brighter-than-spine, lobe-pale-touch-soft, materials-rim-annulus-tendon-missing, cord-stick-and-muscle-tip-through-fade, full-frame-bottom-unchecked. Ear position is gated (ear-not-over-jaw-joint, via plumb_drawn).

Runbook-enforced (review 8): oval-beside-cerebellum-reads-as-ear, mouth-smear-loops-scratches-kink, bones-colour-and-disc-annulus, muscle-beat-held-pose.

Runbook-enforced (review 9): disc-beat-loops-nucleus-strokes-beads, hook-starts-small-held-pose. Gate: judder-periodic-low-delta-frames (frame_cadence).

Runbook-enforced (owner round): on-screen-jargon-and-duplicate-text. Gates: payoff-shows-consequence, narration-misheard, narration-out-of-sync-or-wrong-pace. Narration stage: layout/narration.py (Qwen3-TTS Sohee, ducked under SFX), gate gates/narration_gate.py.

Owner round: no in-video credit. Attribution is gated on description.txt (layout/make_description.py from ABOUT_BLOCK.txt + SOURCES.md; gates/description_gate.py: DBCLS string verbatim, source link, CC BY 4.0 link, changes, other assets, narration voice). episode.json has no 'credits'; credit_ui_check skips.

Gate-enforced (owner round 3; was runbook/OPEN in round 2): human-figure-reads-as-human (gates/human_gate.py + checks.human_reads_as_human), establishing-shot-at-least-1-5-s (checks.establishing_person; opening_event is now the person at f12). The person is an MPFB2 human (CC0) with Mixamo mocap retargeted by bone-name mapping (blender/mpfb_make.py, mpfb_mocap.py, mocap_retarget.py, kit_human.py); the skeleton is solved to follow its head and upper back. Draft preset: stochastic alpha needs samples, so rset.py --draft raises spp to 16 only on the frames listed in scene['spp_boost']. Fast draft preset (owner): rset.py --draft = 25 % resolution, 4 spp + OIDN, no DOF / motion blur, low bounce caps, persistent data; override with RS_PCT / RS_SPP; finals unchanged.

Narration lexicon (layout/narration.py LEXICON): 'C자' is spoken as '씨짜' (owner), 'S자' as '에스짜'; captions keep the written form. Variant flag episode.json kg_variant: A = kg numbers plus a 컴퓨터 모델 예시 note; B = episode_variantB.json without on-screen kg numbers (CEO condition).

Final-mix listen flags (2026-11-22): narration_gate.py EPISODE final.mp4 transcribes each narration window of the final mix at Whisper temperature 0 and 0.4 and lists lexicon targets (episode.json lexicon_heard) not heard: defect id lexicon-target-not-heard-in-final-mix. A flag means a human listens to an A/B clip; do not loop re-synthesis until the recogniser agrees.
