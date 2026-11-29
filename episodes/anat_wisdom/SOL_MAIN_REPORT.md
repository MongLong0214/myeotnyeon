# 사랑니 본편 — draft report

- Final draft [main_draft4.mp4](main_draft4.mp4) and [contact sheet](sheet_main_draft4.png). 34.000 s, 540 × 960, 9:16, 30 fps.
- Astra touches his jaw in the first 60 frames (2.00 s). The picture changes at every two-second mark through 00:32, then the episode ends on a question.
- Korean Sohee narration uses Qwen3-TTS. The [episode spec](main/episode.json) and [build script](main/build.py) are in `main/`.
- C1. Lower third molar immediately behind the second molar — Liu et al., PMID 40604664.
- C2. Four orientations of mandibular third-molar impaction — Safi et al., PMID 38505895.
- C3. A nearby mandibular canal on CBCT — Quirino de Almeida Barros et al., PMID 30448357.
- C4. Pericoronitis observed around partially erupted vertical lower third molars — Hazza’a et al., PMID 19430626.
- C5. Distal caries observed on the second molar beside mesioangular or horizontal impactions — Liu et al., PMID 40604664.
- DBCLS BodyParts3D 4.0 (CC BY 4.0) supplies the whole mandible, lower gingiva, and all seven lower-left permanent teeth up to the second molar.
- Draft34 supplies the cutaway and four details derived from Z-Anatomy, the canal and nerve treatment, six camera views, and the original third molar from `third_molar_v3b.blend`.
- The Astra character uses MakeHuman/MPFB assets (CC0) and a pose adapted from its Mixamo-based rig. The jaw-touch motion is original.
- Full claim scope and asset IDs are in [SOURCES.md](SOURCES.md). Plain-text citations and description credits are in [REFERENCES.txt](REFERENCES.txt) and [description.txt](description.txt).

- Passed local kit video, geometry, facts, audio, narration, description, credit placement and opening checks. Sixteen picture changes, zero flash or freeze flags. [Gate results](main/gates).
- Sohee pace 6.22–6.57 syllables/s. Longest between-line gap 0.148 s. Within-line pauses passed the 0.20 s limit. Final mix −14.0 LUFS with zero pronunciation flags.
- Provenance passed for Astra and verified the nine DBCLS parts. The jaw provenance gate flagged `Mandible`, `GumLayer`, `M2Septum`, `RimOut` and `RimRam` as Z-Anatomy-derived.
- Pending owner rights clearance for the five retained Z-Anatomy-derived objects. The draft is local. High-quality rendering, external Fable review, and publication were outside this draft run.

- Draft 5 [video](main_draft5.mp4) and [contact sheet](sheet_main_draft5.png) run 32.000 s at 540 × 960 and 30 fps. Frame 0 shows the highlighted wisdom tooth in the cutaway, followed by the translucent whole jaw at 00:02.
- Sohee starts at 0.025 s and speaks at 6.22–6.49 syllables/s with a maximum 0.160 s between lines. The final mix measured −14.0 LUFS and the episode ends on the question.
- The close-ups use a thinner, one-sided BodyParts3D gingival margin with subsurface scattering and broader fill on the draft34 jaw cutaway. Claim timecodes, PubMed citations and asset IDs are in [SOURCES.md](SOURCES.md) and [REFERENCES.txt](REFERENCES.txt).
- Video, geometry, facts, audio, narration, description and credit checks passed, with 15 picture changes and zero flashes or freezes. The [wisdom-only opening exemptions](thresholds.json) are logged. Provenance verified nine BodyParts3D parts and flagged five Z-Anatomy-derived objects for owner clearance. Delivery is a local low-res draft.
