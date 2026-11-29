# Task: a realistic human character for a 3D medical short (Blender, CLI)

You own ONLY the human character. Work inside this folder (anat_kit/astra_human) and write outputs here.

## Context
- Short: "거북목이 계속되면 목뼈에 생기는 일" (forward-head posture), 9:16, 1080x1920, channel Body Inside.
- Blender CLI: /Applications/Blender.app/Contents/MacOS/Blender (5.2). MPFB2 (MakeHuman, CC0 output) is installed as a Blender extension.
- Existing attempt (the owner REJECTED it as mannequin-like and amateurish): ../assets/mpfb/human_mpfb_mocap.blend, scripts ../blender/mpfb_make.py, mpfb_mocap.py, mocap_retarget.py, kit_human.py, proofs in /Users/isaac/projects/verdict-kr/work/episodes/anat_neck/proof_payoff2.png and proof_payoff3.png. Learn from them, do better.
- Mocap (licensed for commercial renders; see ../assets/mocap/USAGE.md): ../assets/mocap/{Texting While Standing,Looking Down,Standing Idle,Neck Stretching}.fbx and Rokoko_Free_Mocap_FBX_263.zip.
- Allowed sources only (no attribution burden preferred): MPFB2 assets (CC0), Blender Human Base Meshes (CC0), Poly Haven / ambientCG textures (CC0), the mocap above. Record every asset's source + licence in SOURCES.md here.

## What the owner wants
1. A convincing, natural-looking everyday adult (Korean office-worker vibe ok): believable face with eyes, natural skin shading (subsurface ok in final; in drafts it must stay clean — no speckle at 25% res / 4–16 spp), real hair (not a helmet), clean casual clothes (T-shirt/hoodie + trousers, no ragged edges), hands that hold a phone with a lit screen.
2. Two shots, side view, framed for a 9:16 band of 1080x880 px:
   a) OPENING (≥3 s at 30 fps): the person stands looking at the phone and slumps into forward-head posture (from "Texting While Standing"/"Looking Down" mocap, retargeted cleanly; fingers too if possible).
   b) PAYOFF: severe, almost grotesque forward-head posture but anatomically possible: ear 12–15 cm in front of the shoulder, chin poked forward, rounded upper back hump, shoulders rolled forward, eyes down to the phone; then straightens in place to neutral (ear over shoulder) over ~1 s.
3. A skeleton must fit inside later: provide the head bone and neck bone world matrices per frame (export JSON: head_center, skull orientation, C1–C7 approximate positions along the neck chain) so the existing BodyParts3D skull/vertebrae can be aligned. Skull fit error ≤3 cm.

## Deliverables (in this folder)
- human_final.blend (character + both actions baked), make_human.py (reproducible build), render_proofs.py
- proof_open.png (mid-slump), proof_payoff.png (peak), proof_neutral.png (end of straighten) — 1080x880, Cycles 32 spp + denoise, dark background, key+rim light
- anchors.json (per-frame head/neck anchors), SOURCES.md
- NOTES.md: what you did, what's still weak

Look at your proof PNGs yourself and iterate until a viewer would call it a real person, not a mannequin. Do not modify anything outside this folder. Do not kill processes you did not start.

## UPDATE from the owner (overrides above)
- OPENING length: 2 s (60 frames at 30 fps), not ≥3 s. The slump must complete within those 2 s.
