# Astra: surgery episode pass 3, COMPLETELY photoreal, plus captions

The owner on draft2: "수술장면 더 완전 사실적으로. 그리고 자막도 넣어줘." (The narration voice is being replaced separately; leave the audio narration track as it is for now.)

## Realism, what still reads as CG in draft2 (fix each)
- **Blood and fluids** are mesh-animated. Replace them with real fluid simulation: Mantaflow liquid or FLIP, with viscous dark blood, thin pink irrigation water, a meniscus, wet films that stretch and break, droplets. Bake at a resolution that reads at 1080w.
- **Soft tissue:** gingiva and mucosa need micro-detail (stippling, capillaries, a wet specular layer, SSS depth), cut edges that are ragged and wet, and periosteum fibres on the flap underside.
- **Bone:** a cut-bone texture with trabecular detail and the bur's tool marks. Bone dust mixed into the slurry.
- **Tooth:** real enamel translucency and dentin colour on the fracture surfaces, plus craze lines.
- **Instruments:** brushed and scratched surgical steel, accurate scale, wet with blood and water where they touch.
- **Lighting and camera:** an operating-light key with a hard specular, a macro lens with shallow DOF, slight handheld micro-motion, and endoscope-like closeness. Correct motion blur on the bur.
- Match or beat the EBS refs (anat_kit/refs).
- Use every applicable asset from the public survey and earshot, as in ASTRA_BRIEF_SURGERY.md.

## Captions (자막)
- Burn in Korean captions synced to the narration lines from episode.json, using the kit caption style.
- Rules: big and readable, highlight the key word, inside the safe area, at most 2 lines.
- No disclaimer tags (추정, 도해, 비교 그림). No in-video credits.
- Keep the caption timing data separate, so it can be re-timed when the new narration voice arrives.

## Output
- astra_surgery_draft3.mp4 at 540x960, low samples plus denoise, under 25 MB.
- shot before/after stills for draft2 → draft3.
- 10 lines or fewer appended to ASTRA_SURGERY_REPORT.md.
- Rules: nice -n 15, one Blender process at a time, never kill other processes, no upload.
