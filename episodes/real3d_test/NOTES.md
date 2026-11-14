# Realistic 3D test — Ulsan bar revenge case (2026-11-14/15)

10 s vertical test, 1080x1920, 30 fps. This is a test, not an episode. Nothing is uploaded and there is no CEO packet.
Built with Blender 5.2 headless and MPFB generic humans: young Asian male in a dark jacket, young male employee. The scene is a
procedural bar interior with no downloaded assets. Poses are keyframed by script (world-space aim and two-bone arm solve), with no motion capture.

- Build: `blender -b --python src/scene.py -- --video` (frames to out/frames), then `src/composite.sh` (out/test.mp4 with
  the 재연 label, plus out/sheet.jpg). Stills: `-- --still 170`. Cycles comparison: `CYC_FRAME=170 blender -b --python src/scene.py -- --still 170`.
- Note: Blender reads `--cycles*` style flags itself, so the Cycles switch is an environment variable.

## Cost (M4 Pro, 48 GB)
| step | time |
|---|---|
| build scene + pose 300 frames (keyed every 3rd) | ~30 s |
| EEVEE, 48 TAA samples, raytracing, volumetrics | **3.83 s/frame, 19.2 min for 10 s** |
| Cycles, 256 samples, Metal, denoised (shot 2, one frame) | **239 s/frame** (≈20 h for 10 s) |

A 30 s short in EEVEE is about 1 hour of rendering, which a 2-a-day schedule can carry. Cycles cannot: it is about 60 h per short.
Cycles is only slightly better here (softer bounce light on the face, hair), so it is not worth 60x the time.

## What reads as real
- **Lighting and lens:** low-key light, practical pendant bulbs, neon spill, glowing back bar, shallow depth of field, rack focus. The bar reads as a real, moody place.
- **Shot 1:** the man is a silhouette entering against the lit bar. This is the most film-like shot because nothing human is examined.
- **Shot 3:** the over-the-shoulder rack focus to the frightened employee lit from above works as a film grammar.
- **Skin and clothes:** MPFB skin (SSS) and the jacket read as plausible at mid distance.

## What does not
- **Faces are the weak point.**
  - At medium close-up the MPFB face reads as a game NPC. Hair is a helmet-like card mesh, and there are no pores or micro-detail.
  - Expression is neutral. Without a face rig and expressions, "menacing" comes only from light and angle, and it is weak (shot 2).
- **Body motion is stiff.**
  - Scripted poses give a slow walk, a door push and a lean, but no weight shift or secondary motion.
  - Walking legs read as robotic when visible. Shot 1 hides this only because of the silhouette.
- **No physical interaction:** the hand only approaches the door, it does not grip it. There is no prop contact (glasses, bottles) and no cloth simulation.
- **Haze:** EEVEE volumetrics band and crawl on dark surfaces at higher density. It had to be cut to a faint level (density 0.0025).
- **Overall verdict:** "near live-action" is **not** reached. The ceiling of this route is a moody game cinematic, convincing in silhouettes, wides and
  shallow-focus inserts, unconvincing in face close-ups.

## Next levers (cost)
1. **Motion capture:** use free BVH from the CMU mocap library (no account; MPFB ships a `cmu_mb` rig and pose set), retargeted to the MPFB rig.
   - Fixes walking and body weight.
   - About a day to wire a retarget step; afterwards it is cheap per shot.
   - Mixamo needs an Adobe login.
2. **Face:**
   - MPFB face rig with expression presets (`data/expressions`) on the `default` rig, giving brows down and a jaw set. About half a day; small gain.
   - A real fix needs scanned-quality heads (MetaHuman/Unreal is not installed here; Character Creator is paid, about $200+), plus strand hair.
3. **Hair:** curve/strand hair in Blender (Hair Curves). Better silhouette, but heavier render, about +1–2 s/frame in EEVEE.
4. **Set dressing:** BlenderKit free assets (bar stools, bottles with labels, signage).
   - Needs the BlenderKit login in the GUI; not used in this test.
   - About 1–2 h per set, reusable.
5. **Directing around the weakness:** keep faces small, in silhouette or in shadow, and use hands, objects, doors and reaction inserts.
   - This is what makes this route usable for the channel without faking photoreal faces.
6. **AI video generation (out of this test):** text/image-to-video models reach near-photoreal faces and motion.
   - They need a paid API.
   - They carry a high risk of looking like real footage of a real case, so labels and a CEO policy decision come first.
