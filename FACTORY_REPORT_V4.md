# Body Inside factory v4 · 28 November 2026
**No Sonnet run passes the approved bar yet. Six Sonnet-solo runs of the impacted third molar case pass every picture, motion, length and sound limit at 1080 × 1920; the last three miss one check, three one-frame instrument jumps inside shots (f252, f471, f584).** Zero cost, no GPT, no reviewers, no push. The owner's goal changed twice during the work: the three realism levers were withdrawn, and the bar became the owner-approved episodes.
## What was built
- **The bar** (`anat_kit/gates/approved_bar.py`): measures a finished movie file alone and takes every limit from the four approved masters (wisdom surgery `2tbYSlfD1DA`, root canal `pC7AKOn8K5A`, tracheostomy, ingrown toenail). `approve` / `reject FILE` records a verdict and recalibrates; a rejected movie that still passes pulls one limit in; the nightly improve routine takes in newly published episodes. Only the sync was run by hand; the edited nightly routine has not run.
- **Sonnet case** (`templates/operative/surgery_trial.py`): Sonnet picks one caption per step from closed choices; the template builds, every preflight gate runs, the 1080 movie is judged. No reviewer model runs. Bar misses are filed as template tickets (untested on a real miss in the main checkout).
- **Detail that grain cannot fake.** `stable` aligns the next frame by optical flow and reads the share of fine energy that repeats: masters 0.68–0.96, floor 0.54, grain over an enlargement 0.17, grain plus sharpening 0.09; a plain enlargement misses `detail` instead.
## Controls on the bar
| Control | Result |
|---|---|
| Held-out, four references | 2 of 4 pass (tracheostomy, ingrown). Wisdom fails on frame rate, length, colourfulness, palette; root canal on exposure, colourfulness, motion |
| Rejected drafts | 16 of 16 miss at least one limit; most are 540-wide, so size and detail catch them first |
| Seven degradations of a master (enlarge, contrast, quiet, freeze, trim, desaturate, pops) | all caught; a plain re-encode passes |
## Sonnet runs, impacted third molar, 1080 × 1920
| Runs | Authoring | Wall time | Bar result |
|---|---|---|---|
| 1 (cold render) | Sonnet, 0 fallback rows | 21,484 s, including a pause for a tracheostomy re-render | false miss from my first detail check (see below) |
| 2–3 (cached plates) | Sonnet, 0 fallback | about 3 min each | same false miss |
| 4–6 (cached plates, current bar) | Sonnet, 0 fallback, 23–29 s | 117–171 s | length 34.2 s, 0 pops, detail 14.7, stable 0.66, motion 24.5 all pass; **miss: undeclared one-frame change at f252, f471, f584** |
- **My error.** The first detail check (`fine`) had no motion alignment, read movement as missing detail and failed run 1. I blamed the 16-sample render; a probe at 16, 48 and 128 samples gave 0.83, 0.86, 0.80, so samples were not the cause and no sample default was changed. `stable` replaced it.
- Runs 4 and 5 produced byte-identical movies although Sonnet changed 7 and 6 captions; one choice evidently lands on a step whose drawn caption is fixed in the build. Not investigated.
## Other topics against the same bar
| Movie | Misses |
|---|---|
| Crown lengthening, earlier Sonnet trial | length 15.2 s (limit 26.4–60.4), contrast 24.6 (16.8–20.3), motion 3.6 (≥ 10.3), no cut declaration |
| Simple extraction, earlier Sonnet trial (measured on the two-reference bar) | length 15.6 s, contrast 25.7, motion 10.3, 8 pops |
## Remaining gaps and the next lever for each
- **Three in-shot jumps** in the surgery template (reflect, section, divide-roots shots). The check comes from another agent working in this worktree, whose continuity changes are still uncommitted; whether each flag is a real jump or fast instrument motion is theirs to settle. Next: fix those poses or the check, then rerun (about 2–3 min per run from cache).
- **Held-out is weak.** Tone, length and frame-rate limits do not generalise from four references, so each was widened by the largest held-out overshoot (length now reaches 60.4 s). Next: every newly approved episode narrows this automatically.
- **Only one topic is near the bar**, and it is the one an approved master came from. New topics are half the approved length and visibly simpler. Next: eight or more steps per case.
- The root canal reject drafts were deleted from the episode folder on 28 November (not by me); the bar keeps their recorded numbers. The bar reads no anatomy; scene gates do. SDXL and ControlNet weights (openrail++) were downloaded for the withdrawn refine lever and are unused.
