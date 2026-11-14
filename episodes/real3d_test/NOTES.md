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

# Round 2 (원일: "안돼 더깎아") — src/scene_v2.py, src/retarget.py, src/composite_v2.sh

Build: `blender -b --python src/scene_v2.py -- --video` then `src/composite_v2.sh` -> out/test_v2.mp4, out/sheet_v2.jpg.
Licences of the mocap data: LICENSES.md (CMU: free for research and commercial use; acknowledgment text recorded).

## What changed
- **Mocap:** CMU BVH (cgspeed conversion, GitHub mirror una-dinosauria/cmu-mocap) retargeted by world-direction matching
  (retarget.py: each MPFB bone aimed along its CMU bone; yaw from the hip line; hips from CMU root; per-frame foot re-grounding).
  - 08_11 slow walk drives the walk-in.
  - 22_18 "stares down, leans with hands on a high stool" is played backwards, so he leans into the counter with real weight shift.
  - 76_11 "quick large steps backwards" drives the employee's startle.
  - Hands are blended onto the door, the counter top and a defensive guard with a two-bone solve on top of the mocap.
- **Faces:** MakeHuman expression unit targets (brow down, eye slit, nose elevation, mouth compression/depression for the
  man; inner-brow up, eyes opened, mouth open/retraction for the employee) loaded under ARKit container names so MPFB
  carries them to brows/lashes, and keyframed.
- **Skin and eyes:** pore micro-bump and roughness variation on the SSS skin; glossy coated eyes.
- **Hair:** particle strand hair was tried and dropped. On the deforming MPFB hair proxy the strand tips landed metres
  away and blacked out frames. Instead the card texture is kept, darkened, with a light coat.
- **Set:** about 240 labelled bottles with necks and caps, mirror, glow strips, whisky tumblers with ice and coasters, ice
  bucket, ashtray, beer taps, stools, foot rail, "BAR 24" neon + blue tube, door with window. Noise roughness/bump on all big surfaces.
- **Camera:**
  - 35 mm follow (shot 1), 50 mm low push-in with a slam jolt (2a), 85 mm face (2b), 85 mm over the shoulder with rack focus (3).
  - Handheld noise on the camera and target, motion blur, AgX, beam haze (light volume factor 3–4).
  - Post: chromatic aberration, vignette, grain, 재연 label.

## Cost
EEVEE (64 samples, raytracing, high shadows, volumetrics, motion blur): **5.78 s/frame, 28.9 min per 10 s** (v1: 3.83).
Retarget/pose ~70 s. A 30 s short is about 1.5 h. Cycles was not rerun (v1: 239 s/frame for a marginal gain).

## Honest verdict (self-review at 100%)
- **Before (v1):** stiff keyed poses, robot walk, NPC faces, empty set.
- **After (v2):**
  - The body now moves like a person: the walk, the shoulder sway and the lean with weight shift come from real capture.
  - The bar reads as a real place: clutter, reflections, labelled bottles, beams.
  - Shot 1 and the over-the-shoulder rack-focus shot are the strongest.
- **Still not live-action. The biggest gap is the face.**
  - The MPFB head is a low-detail game face.
  - Expression units move the brows and mouth, but the result reads as an odd grimace, not menace. The employee's "fear" reads closer to a laugh (f230).
  - The hair is still a card helmet.
- **Other gaps:**
  - The slamming hand rises partly out of the 50 mm frame and the impact is weak.
  - Twist is not retargeted, so wrists and palms can look off.
  - The 50 mm push-in shows the man too low behind the counter because the CMU lean was captured over a stool, not a bar.

## Biggest remaining gap and what would close it
- **Faces and hair.** The options:
  - Scanned-quality heads with facial rigs and strand groom (MetaHuman in Unreal, or a paid Character Creator / scanned head).
  - Or keep faces out of close-up: silhouette, back, hands, eyes in shadow.
- **A real slam:** a dedicated mocap or keyed hand-acting pass framed for it, roughly half a day.

# Round 3 (원일 위임 "너가 알아서 해" → CTO 결정: 얼굴 없는 연출) — src/scene_v3.py, src/composite_v3.sh

Build: `blender -b --python src/scene_v3.py -- --video` then `src/composite_v3.sh` -> out/test_v3.mp4 (1080x1920, 20 s),
out/test_v3_small.mp4 (720p, ~3.4 MB), out/sheet_v3.jpg (one mid frame per shot).
MetaHuman was not used: it needs an Epic account login that only 원일 can do.

## What changed from v2
- **Rule: no readable face in any frame.** Same set, CMU mocap and film look as v2; 20 s, 8 shots:
  1. 35 mm back follow through the door (kept from v2). 2. 24 mm floor: shoes and shadow.
  3. 50 mm high over his left shoulder, back of the cap. 4. 24 mm high corner top-down: the employee's back, the man's cap brim.
  5. 50 mm high over his right shoulder: the right hand rises fully in frame and slams (camera jolt, glasses rattle).
  6. 50 mm on his back after the slam. 7. 28 mm floor behind the bar: the employee's feet stumble back.
  8. 40 mm slow push on his silhouette against the back-bar glow.
- **Framing is computed, not eyeballed.** Each camera is keyed every 2 frames from the stored root/head positions.
  - `below()` lowers the look point until the frame's top edge passes under every chin (head bone base minus a margin).
  - `behind()` puts the camera on the employee→man line, low enough that the ray over his head clears the employee's head top. His back hides the employee in shots 6 and 8.
- **Cap on the man** so the card hair never reads as a helmet.
  - Bone parenting drifted in background renders (the cap ended up at the floor), so the cap is keyed to the head-bone matrix every frame instead.
  - Its size is taken from the evaluated body mesh; the raw mesh includes MakeHuman helper geometry.
- Expression units were removed, since faces are never on screen. The mirror is rough (0.38), so reflections are soft.
- Timeline is stretched to 600 frames: the slam moves 160→330 and the employee's startle moves 225→395.
- Dropped during iteration:
  - A low side insert at counter height for the slam: the man leans so low that his face came into profile.
  - A bar-top insert along the counter: chin clearance forced the camera into the counter.
  - A chest-down 135 mm on the employee: it was too dark and mushy.

## Cost
EEVEE 720x1280, 32 TAA samples, 64 volumetric samples, raytracing, motion blur: **1.64 s/frame, 986.6 s (16.4 min) for 600 frames**
(v2: 5.78 s/frame at 1080x1920 with 64 samples). Posing takes 142 s. Composite (lanczos upscale to 1080x1920 + grain) is about 1 min.
**A 20 s short takes about 20 min end to end**; a 30 s one about 30 min.

## Verdict (2 fps sheet out/qa_v3_2fps.jpg plus 1080p crops of shots 1 and 4)
- **No readable face in any sampled frame.**
  - The employee in the shot 1 background is a defocused blur.
  - Shot 4 shows only the cap from above.
  - Shot 7 cuts at the waist and chest.
- **Strongest shots:** 1 (door), 5 (the slam reads), 8 (silhouette push).
- **Remaining defects:**
  - Shot 4 holds about 3.7 s with little motion.
  - Seen from behind, the cap dome reads as a smooth bald head: it is too light and has no seam or logo detail.
  - Shot 3 does not show the palms landing; the body covers them.
  - The shot 2 floor shot is dark.
  - Wrist twist is still not retargeted.
