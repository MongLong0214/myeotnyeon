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
