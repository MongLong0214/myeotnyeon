# Raster pilot (lion): generated raster parts rigged in Remotion

This pilot tests whether generated raster art can replace the hand-written SVG species art (art v3). It covers one species, the lion. It is not used by the film.

## Pipeline

1. `gen.sh <a|b|c|roar> <seeds...>` runs FLUX.1-schnell through mflux on this Mac (4-bit, 4 steps, 1344x768). Output goes to `gen/`, which is gitignored.
   - (a) photoreal, (b) painterly realistic, (c) semi-real with an outline.
   - `roar` is an img2img pass of the chosen sheet, used for the attack-pose head swap.
2. `marks/<sheet>.json` holds the landmarks and cut polygons, placed by hand with `grid.py` (a grid overlay).
3. `split.py <sheet>` builds the layers and writes them to `public/rp/` (gitignored):
   - matte with rembg isnet-general-use
   - layers: body (torso, mane, head and tail as one skinned mesh), near/far fore leg, near/far hind leg
   - occluded regions filled with OpenCV Telea inpaint, from fur pixels only
   - the far hind leg, which the sheet hides, is a shifted, darker copy of the near hind leg
   - near-leg tops fade into the body, so the fur overlaps instead of showing a scissor cut
   - a roar head is composited into `body_roar.png`
   - `split.py <sheet> <label>` writes the raw matted sheet only
4. `Raster.tsx` does CPU linear-blend skinning on a 48x40 grid mesh per layer and draws it with WebGL2. The renderer uses SwiftShader, so output is a pure function of the frame.
   - Skeleton motion comes from `art/skel.ts` `quadRig` (imported, not copied). Leg IK uses `art/core` `ik` with bone lengths measured on the image.
   - Rest pose reproduces the source image exactly.
   - `mode:'rigid'` turns blending off, for comparison.
5. `entry.tsx` and `render.cjs` produce the outputs:
   - CMP: comparison sheet
   - CLIP: 3 s clip, `who` = svg | raster | rigid
   - JOINT: close-up for the frame-by-frame joint audit, with an optional bone overlay

```
sh pilot_raster/gen.sh a 1 2 3 4
~/.venvs/rasterpilot/bin/python pilot_raster/split.py a_seed_1
node pilot_raster/render.cjs still CMP pilot_raster/out/compare.png
node pilot_raster/render.cjs video CLIP pilot_raster/out/clip_raster.mp4 '{"who":"raster"}'
```

Python environment: `uv venv ~/.venvs/rasterpilot` with rembg[cpu], opencv-python-headless, scikit-image, scipy, pillow and numpy.

## Licenses

| Item | License | Notes |
|---|---|---|
| FLUX.1-schnell (black-forest-labs) | Apache-2.0 | Commercial use of outputs allowed. |
| dhairyashil/FLUX.1-schnell-mflux-4bit | Apache-2.0 | 4-bit MLX re-quantisation of schnell. 9.6 GB in the HF cache, not in the repo. |
| mflux (filipstrand/mflux) | MIT | |
| rembg | MIT | |
| isnet-general-use (DIS) | Apache-2.0 | 179 MB, in the rembg model cache. |
| OpenCV | Apache-2.0 | |
| NumPy, SciPy, Pillow, scikit-image | BSD / HPND | |
| Remotion | Remotion License | Already used by the film. A company license applies above the free-tier size. |

Rejected:
- FLUX.1-dev and FLUX.1-Fill-dev: non-commercial license.
- BRIA RMBG-2.0: non-commercial.
- SDXL base 1.0 (CreativeML OpenRAIL++-M): commercial output is allowed but use-restricted. Not needed here.
- Z-Image-Turbo (Apache-2.0) runs in mflux and is a possible alternative. It was not tested.

## Measurements (M4 Pro, 48 GB)

- **First run:** about 15 min, of which about 13 min is the 9.6 GB download.
- **Generation:** about 80 s per 1344x768 image in batches of 4 (model load included), with a peak of 18.9 GB of MLX memory. img2img takes about 50–65 s.
- **Render time:** 1080x1080 at concurrency 1, steady state.

  | Renderer | Time per frame |
  |---|---|
  | Raster (5 layers, about 10k vertices) | about 300 ms |
  | SVG v3 | about 325 ms |

- **Determinism:** two full 90-frame raster renders matched on every frame (0/90 differ). For example, frame 70 has sha256 `50f511f6c6b81b92…` in both.

## Findings

**Readability at phone size**
- (a) and (b) read as a real lion. FLUX schnell barely follows style words: (b) came out close to a photo, and (c) went either flat cartoon (seed 1, with an outline) or lost the outline (seeds 5–6).
- The silhouettes are longer and thinner than v3. At about 200 px wide, the face and expression are almost unreadable.

**Acting across poses**
- This is the weak point. Idle, attack and hurt differ only by small skeleton changes.
- img2img could not produce a real roar while keeping the same lion. At low init strength the colours drift; at high strength the mouth barely opens.
- The attack head swap shows only a slightly open mouth. SVG v3 acts far more clearly.

**Joints at 30 fps, frame by frame**
- Rigid parts produce visible steps where the mane meets the head and where the legs meet the body.
- Mesh skinning fixes the neck and mane completely: no seam, even with the head raised. It also gives smooth elbow and knee bends.
- Problems that remain:
  - a faint edge at the hind thigh front
  - a small horizontal cut at the mane bottom over the far fore leg
  - inpaint smear briefly showing behind a swinging leg
  - the duplicated far hind leg reads as a ghost leg at close range

  At phone size most of these disappear.
- What worked:
  - cutting the whole limb (thigh and upper arm) instead of cutting at the belly line
  - fur-only inpaint
  - feathered cuts with fading leg tops
  - mesh blending
- The per-pose image swap works mechanically with no seam, but it is limited by what img2img can produce.

**Motion**
- The animation is a flat puppet: muscles do not slide and the body does not turn. A photographic texture makes this more noticeable than flat cartoon art does.

## Experiment 2: pose library

This replaces stretching one sheet across all poses.

### Generation

- **`poses.sh`, round 1:** the full identity text followed by the pose. The identity held, but the pose barely changed.
- **img2img from the reference sheet at init strength 0.2:** the identity was perfect and the pose did not change at all.
- **`poses2.sh`, round 2:** the action words first, then the identity. This finally produced the poses: a real crouch, a reared lunge with forelegs up, a cowering hurt pose.
- **Mirroring:** left-facing sheets are mirrored to face right (`*_m.png`).
- **No 3/4 view:** two seeds never produced a 3/4 view.

### Identity, measured by `ident.py` against `a_seed_1`

| Sheet | dE coat, raw | dE mane, raw | dE coat after LAB transfer | dE mane after LAB transfer |
|---|---|---|---|---|
| stalk r2 s3 | 5.6 | 2.1 | 3.0 | 4.7 |
| lunge r2 s3 | 2.0 | 9.2 | 1.8 | 6.6 |
| roar t s2 (mirrored) | 10.7 | 3.3 | 1.6 | 3.8 |
| hurt r2 s4 (mirrored) | 9.2 | 4.5 | 1.9 | 3.6 |

- Raw coat dE across round-1 sheets was 9.5–11.7, which is visible. The LAB transfer in `split.py` (`ref`) brings the coat to 3 or below.
- Mane share of the silhouette ranges from 17% to 34% across sheets against 25% on the reference: the mane shape drifts.
- Lunge sheets have a gold, not black, mane. Colour transfer cannot fix that: it is structural identity drift.
- The landmark ratios (head length and tail length over hip–shoulder distance) are dominated by pose foreshortening, so they are not usable as an identity score across poses.
- Pose sheets are scaled by head length (NB to nose = 286 rig units). Sizes still differ by about 10–20% between poses (roar reads smaller than lunge).

### Rig

- Each pose sheet is one mesh with body, head and tail bones (`split.py` pose mode, `public/rp_<pose>/`).
- Inside a beat, only breathing, head turn and tail move.
- Beats cut on anticipation → strike → impact → recoil.
- Each cut is a 2-frame crossfade plus a 6-copy motion trail behind the new pose (the `smear` field on `Inst`). It reads as fast motion, not a jump cut.
- The impact has a 5-frame screen shake.

### Fixes and results

- **Pale far fore leg:** fixed by LAB mean/std matching to the near legs' fur (`match`). Every inpaint fill is also LAB-matched to the ring of fur around it.
- **Rendering:** about 265 ms/frame at 1080². Two full renders of the 90-frame beat were identical (0/90 frames differ).
- **Expressions:** SDXL-inpaint (CreativeML OpenRAIL++-M) was not run. Its use restrictions (no harmful or illegal use and so on) do not conflict with this channel, so it is acceptable. It was not needed because the action-first pose sheets already carry the roar, snarl and hurt faces. The cost would have been diffusers, torch and about 7 GB of weights.
- **Outputs:**
  - `out/compare_poses.png` (CMP2): SVG v3 vs the pose library
  - `out/beat_raster.mp4` and `out/beat_svg.mp4` (BEAT, BEATSVG): the lunge-and-hit beat
