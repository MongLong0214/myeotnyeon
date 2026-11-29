# Astra: root canal DRAFT 3, fix the three parts that still read as CG

Base: draft2 (production/rootcanal_draft2.blend, rootcanal_draft2.mp4, lookdev/compare_overview.png). NOTE: rootcanal_final.mp4 (13:57) is an OLD draft1-based HQ and is obsolete; ignore it.

The goal stays the same: 100% photoreal (see NEXT_PASS_DECISION.md).
OWNER (11-23 15:5x): "3부분만 고치라고 하지 말고 Astra한테 자유롭게 맡겨." You have FULL CREATIVE FREEDOM. Judge the whole video yourself and change anything — shots, camera, lighting, materials, animation, pacing, hook, sound, captions, structure — whatever makes it the most photoreal and gripping. The notes below are only hints from the CTO, not limits:
1. **Pulp** reads as dark brown rubber tubes. Make it real pulp tissue: wet, translucent pink-red, thin, with fine vessels. When extirpated, it should look like the real broach-extirpated pulp photos (lookdev/references): stringy, wet and bloody.
2. **Bone** reads as a brown sponge pattern, which is the most CG-looking element. Use real cancellous and cortical bone: an ivory cortical rim, trabecular marrow spaces filled with red marrow and fat, wet, with micro-detail. Base it on real bone section photos.
3. **Apical abscess / pus** is a smooth blob. Make it a real periapical lesion: an inflamed granulation-tissue sac with a yellow-white purulent core, a wet uneven surface, and surrounding bone resorption.

Also use the round-2 assets (../../research/assets_round2/TOP20.md):
- G30 OdontoIQ micro-CT tooth for true enamel, dentin and pulp geometry
- M13 measured gum and dentin optics
- C01 root-canal microscope photos for look matching
- I11 and I05 file references

Check each licence row in ASSETS_ROUND2.md before use, and record what you use in SOURCES.md.

Audit with ASTRA only (no Fable, no Claude): score with the anat_kit rubric and list the P0s. Iterate until no P0 and the look matches the photo comparisons.

## Output
- rootcanal_draft3.mp4 (540x960, 30 fps)
- sheet_draft3.png
- updated lookdev/compare_overview_d3.png
- ≤8 lines appended to PROD_REPORT.md, including the Astra score

Rules: nice -n 10, never kill other processes, no upload.
