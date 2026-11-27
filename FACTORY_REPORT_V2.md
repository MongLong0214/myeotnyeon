# Body Inside factory v2 · 27 November 2026

**The objective gate and the asset library exist and run, and they say no: nothing is certified. A fixed classifier tells our crown-lengthening frames from real photographs 88–91% of the time (pass is ≤ 60%), and the Sonnet-solo trial fails on that gate alone.** No GPT, no cost, no human review. I gave no LLM score.

## What was built
- **`anat_kit/gates/realism.py`** (6 tests). Logistic regression on 29 patch statistics, whole images held out, five fixed-seed splits, every image through the same resize and JPEG round trip. CIEDE2000 on tonal palettes and LPIPS-AlexNet to the nearest photograph; both limits are the 95th percentile of the same distance between real photographs. A real-versus-real control must stay ≤ 60% or the gate refuses.
- **Real corpus**: 375 open-licence Wikimedia Commons photographs, 123 kept by eye (43 gingiva, 59 instrument, 21 tooth). Licence, author and SHA-256 per file are in `library/reference_manifest.json`; images stay outside the repo.
- **`anat_kit/library/`** v0.1.0, a Blender asset library built by `build.py`: No. 15 blade (ground edge, keyed slot) on a No. 3 handle, Adson tissue forceps, straight elevator, 150-pattern extraction forceps, high-speed handpiece with FG bur, Crile-Wood needle holder — flat, turned and forged stock, no swept ellipses — plus the G30 micro-CT tooth (CC BY 4.0, credited). Fixed look-dev scene (AgX, operating softbox, 24-patch chart). `catalog.json` holds provenance, licence and a source for every dimension.
- **Template**: `library_assets.py` seats library instruments in the excision step; `objective.py` builds a case and judges it on gates only; production raises on any uncertified asset, `--measure` builds anyway and can never pass. Sonnet still writes rows and captions only.
- **Draft preset (owner, 11-27)**: `Shots` now defaults to 270 × 480, 4 samples + OIDN, no DOF, no motion blur. Realism is measured on two 540 × 960 stills per step, not a full render.

## Numbers
| Measured | Classifier (≤ 0.60) | Control | ΔE2000 (limit) | LPIPS (limit) |
|---|---|---|---|---|
| Crown lengthening before the library, 24 frames | 0.902 | 0.431 | 6.09 (8.73) | 0.574 (0.605) |
| Rebuilt from the library, 24 frames | 0.912 | 0.431 | 6.09 (8.73) | 0.574 (0.605) |
| **Sonnet solo, draft 1, 8 stills** | **0.884** | 0.431 | 5.91 (8.73) | 0.573 (0.605) |
| Library instruments, look-dev (six assets) | 0.85–0.95 | 0.417 | 7.7–8.1 (13.99) | 0.39–0.43 (0.683) |
| G30 tooth, look-dev | 0.956 | 0.533 | 8.38 (22.66) | 0.465 (0.735) |

Existing gates on the library rebuild and on the Sonnet draft: hard-tissue penetration, scalpel contact, instrument occlusion, continuity and gingival surface all pass with zero errors; audio −14.01 LUFS, −2.77 dBTP, seam and peak pass. Wall time on a shared machine (load 24–72): 576 s for the rebuild (old draft settings), 589 s for the Sonnet trial with the cheap preset; library build with look-dev 155 s.

**Sonnet trial.** Sonnet JSON in 9.3 s, zero fallback rows, one draft. **Fail**: realism classifier 0.884. The loop stopped at draft 1 because no gate failure maps to a recipe field Sonnet can change.

## Remaining gaps
- **Realism is a look problem the library did not move** (0.90 → 0.91). Instruments appear in one step of four; tissue, light and lens decide the score.
- The true-size No. 15 blade passes every gate but fills a quarter of the macro frame face-on, and the Adson leaves sit apart. The incision step was staged for a 1.3 mm blade and needs restaging.
- ΔE and LPIPS pass easily because the web corpus is varied, so their limits are loose. A matched clinical set (C04 crown-lengthening figures) was not collected.
- Only some dimensions were checked against a source (blade thickness and length, Adson length and tip, FG shank, needle-holder length); the rest are marked unverified pattern sizes. Corpus curation was done from thumbnails. M13 optics are published as figures and were not digitised: gingiva and dentin scattering radii are provisional and not wired into the template. G30 carries no absolute scale (set to 21 mm).
- Not obtained: G27 and G28 (Sketchfab login), G08 (NIH files refused anonymous download). FLIP Fluids is paid and absent;  blood is unchanged. The elevator, extraction forceps, handpiece and needle holder are built and measured but not yet seated in any step.
