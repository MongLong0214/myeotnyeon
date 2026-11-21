# anat_kit LOG

Version tags are written here when assets, tools and rubric are frozen (see RUNBOOK "Proof rules"). Same-version evidence is never pooled across tags.

## Time accounting for episode 2 (anat_neck) — development case
Wall-clock timestamps from file mtimes (local time, 2026-11-21). Approximate; the shared build and the episode build are logged separately on purpose.

| What | Kind | Time |
|---|---|---|
| Reading RUNBOOK/kit, fact research (agent, parallel) | setup | ~0:25 |
| Region pack "neck": base.py (Z-Anatomy import), kit_spine.py (materials, smooth_solid, cut_half, cortical_rim, disc_between, FKChain, Posture, skin_to_bodies, tint_material), solids.py (stage B, 25-70 s to run) | SHARED ASSET PACK | ~1:00 (09:29 -> ~10:30, includes four debugging loops: O(n^2) probe loop, material-slot bug, disc boolean failing, stray face plates) |
| Render tools: run.py, labelpos.py, labels2d.py, schema, fable_gate.py, rubric.md, flash gate composite fix | SHARED TOOLS | ~0:35 |
| Episode build: episode.json, build.py (stage C), SOURCES.md, draft01 | EPISODE | ~0:30 so far |
| Draft render (990 frames, half res, 16 spp) | measured | 9m40s (draft01). Target <= 5 min: see "render presets" in RUNBOOK |

Rule for the proof runs: asset-pack and tool time is logged here and NOT counted against the 2 h; episode-specific prep before the brief is forbidden.

## Findings that became code (episode 2)
- Stray geometry: leftover face plates (ethmoid, vomer, concha, lacrimal, nasal, palatine) survived the skull join and rendered as grey scraps. solids.py now deletes every mesh outside a KEEP list; the per-object hide test (hide_test.py) found them.
- Newly created objects have a stale identity matrix_world: FKChain._parent now updates the view layer first (anchors projected to y = 5.2 before the fix).
- video_gates flash gate converted straight-alpha RGBA to luma without compositing, so a layer fading in from alpha 0 looked like a 40-level flash. The gate now composites on the dark background first (measurement fix, thresholds unchanged).
- run.py waited for any process whose command line contained the Blender path, including other agents' wait loops; it now matches the executable name (`pgrep -x Blender`).

## Render speed measurements (neck, 990 frames, 1080x800 band, Apple Metal, machine shared with other renders: load average 15-18)
| Setting | Result |
|---|---|
| --draft (16 spp, 50 %, OIDN) full run | 9m40s (draft01, machine quiet), 13m (draft02), ~15m (draft03, shared load) = 0.55-0.9 s/frame |
| 30 frames, spp 1 / 10 % | 8.6 s total (~0.22 s/frame incl. ~2 s start): the scene-evaluation floor |
| 30 frames, spp 16 / 8 / 4 at 50 % | 16.7 s / 16.0 s / 18.6 s (noise from shared load: spp barely matters) |
| hide Skull / Vertebrae / cord+discs (spp 1) | 6.9 / 7.1 / 7.6 s vs 7.4 s unhidden: geometry share is small |
Reading: the draft is dominated by per-frame overhead (deforming meshes, BVH rebuild, denoise), not by samples, and by contention with other jobs. The <= 5 min draft target is NOT met (best 9m40s). Untested levers: lower voxel density for drafts (skull 0.3M verts), render every 2nd frame for pose checks, EEVEE for cut-face shots, draft at 30 % with upscale. `--final-fast` exists in rset.py (24 spp, OIDN, capped bounces, 100 %) but is UNVALIDATED: no final has been rendered yet.

## Asset-pack switch (2026-11-21)
Rebuild from Z-Anatomy to BodyParts3D 4.0 (CEO rights decision): base_bp3d.py + solids.py changes + own cord/roots: about 1 h wall clock including three debugging loops (OBJ axis import, unwelded triangles -> voxel remesh returned empty, disc probe start offset). Logged as SHARED ASSET PACK time.
