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
