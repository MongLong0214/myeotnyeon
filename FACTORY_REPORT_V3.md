# Body Inside factory v3 · 27 November 2026
**Nothing reaches 0.60, so nothing is certified. The template plateaus at 0.77–0.80, and the cause is measured: the classifier separates any one-source set from a many-source corpus. Real photographs by a single author score 0.64–0.87 against the rest (median 0.83, five authors, none ≤ 0.60).** Zero cost, no GPT, no reviewers. I did not change the 0.60 limit.
## What was built
- **Gate and corpus.** `realism.py` now judges an equal number of set-aside real photographs the same way (`floor`) and refuses above 0.60; `source_floor()` gives the single-author control. The tracheostomy figures (0.72–0.80) were six tiles of one still against 14 photographs; a real photograph measured that way scores 0.71–0.98 (0 of 10 pass), so they were not verdicts. 181 body photographs added (109 surgery, 50 exterior, 22 section; tracheostomy set merged) with licence, author and SHA-256 per file; real-vs-real control 0.51–0.57, floor 0.47–0.53.
- **Look recipe** `anat_kit/look/`: `recipe.json` (hard key, exposure, deep focus, relief, dark pooled blood, wet film, tissue radii, camera finish), `shading.py`, `finish.py`, `experiment.py` (one variable per run, logged), `diagnose.py`. M13 prints a table, so no figure was digitised: gum radius 3.25 / 1.64 / 1.13 mm, dentin 19.6 / 15.8 / 9.0 mm (R/G/B), now in the catalogue (library v0.2.0) and the recipe.
- **Body template** `templates/body/`: prepared skin, incision, open wound, forceps on the edge, cutaway, with the library scalpel and Adson seated. `certify_shots.py` binds each shot type's verdict to a digest of look and scene; `trial.py` is the Sonnet-solo loop.
## Experiments: 20 stills (4 cases × 5 shot types) against 110 surgery photographs, floor 0.47; start 0.865 with the tracheostomy winners at exposure 0
| One variable | Score | Δ | | One variable | Score | Δ |
|---|---|---|---|---|---|---|
| **Exposure +1.0 EV** (new base) | **0.786** | **−0.079** | | Soft key 290 mm (hard 40 mm) | 0.808 | +0.022 |
| Exposure +1.8 EV | 0.773 | −0.013 | | Denoiser off | 0.812 | +0.027 |
| Supersample 2× | 0.769 | −0.014 | | On-camera flash | 0.805 | +0.022 |
| Luminance-only grain / camera differs per case | 0.778 / 0.781 | −0.008 / −0.005 | | Cases differ widely (framing, exposure, flash) | 0.813 | +0.031 |
| Grain off / sharpening off | 0.785 / 0.789 | 0 | | Micro detail off / macro blur f/2.8 | 0.793 / 0.793 | +0.008 / +0.007 |
| Brighter blood, swab, drape folds or opening, wet glint, AgX look off, contrast off, saturation 0.85 | 0.781–0.789 | 0 | | Sharpening ×2, ×3.3 / heavy grain / saturation 0.7 | 0.813, 0.875 / 0.971 / 0.813 | +0.027, +0.089 / +0.185 / +0.028 |
- Exposure was the one large lever (renders were 1.1 SD darker than the photographs). Hard key, deep focus, denoising, light grain and no extra sharpening repeat the tracheostomy directions at smaller size. Adopted: exposure +1.5, luminance grain.
## Per shot type: 8 cases each, final recipe. All fail, none certified; all 40 stills against 181 photographs score 0.791 (floor 0.50)
| Shot type | Photographs | Classifier | Floor | ΔE2000 (limit) | LPIPS (limit) |
|---|---|---|---|---|---|
| Exterior tissue | 50 exterior | 0.919 | 0.48 | 11.03 (11.64) | 0.573 (0.655) |
| Incision | 109 surgery | 0.810 | 0.51 | 6.36 (12.66) | 0.557 (0.680) |
| Cut tissue | 109 surgery | 0.816 | 0.51 | 8.41 (12.66) | 0.614 (0.680) |
| Instrument contact | 109 surgery | 0.808 | 0.51 | 6.22 (12.66) | 0.640 (0.680) |
| Cutaway section | 22 section | 0.845 | 0.49 | 11.35 (11.57) | 0.730 (0.622), fails |
- **Library v0.2.0** under the new look: six instruments 0.86–0.90 (v0.1: 0.85–0.95), G30 tooth 0.953; all stay `candidate`. Dental stills from v2, finish only: 0.884 → 0.843, and 0.805 with a camera per still.
- **Sonnet trial** (`skin_incision`, non-dental, `claude -p --model sonnet`): recipe in 10.1 s, 0 fallback rows, 1 draft of 5, 134 frames, 432 s. Contact pass (blade gap 0.00 mm, 2.57 mm inside its 9.9 mm cut; forceps gap 0.15 mm, 0.20 mm into tissue, limit 0.5); continuity pass (0 pops); realism **fail 0.799** (floor 0.53, ΔE 8.11 / 12.65, LPIPS 0.625 / 0.680); five shot types and both assets uncertified. Stopped at draft 1: no failing gate maps to a choice Sonnet can make.
## Remaining gaps
- **The limit and the control disagree.** One real source scores 0.64–0.87; the template scores 0.79. Keeping 0.60 means nothing from one template can be certified; judging against the single-source range is a rule change for the owner, not made here.
- The scene is schematic: no gloved hands, retractors or sutures, and the cutaway reads as a diagram. To the eye the stills are still plainly CG; the gate number is not the only shortfall.
- The dental operative template does not use `look/` yet (only library look-dev and the body template do). The body template lays no sound, so audio was not measured. Experiments ran against 110 photographs; one GFDL-only file was then removed (109) and scores moved by ≤ 0.012. Exposure +1.5 and case spread 2 were not run as single rows. M13 samples were excised and blood-poor; skin radius is a textbook value.
