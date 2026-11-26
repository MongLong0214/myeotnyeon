# Body Inside factory · 27 November 2026

**The Sonnet crown-lengthening retest scored 8.0 with zero P0 after one draft, short of 9.5. The surgery reference stays at 8.5 with a confirmed P0.** All audits are mine (Fable, in session, rubric.md scale); no GPT was used.

## What changed (template level)
- **Pops and returns.** `gates/continuity.py` scans the whole frame of every assembled movie, drafts and terminal, and blocks assembly. It flags all 8 returning tooth-and-forceps frames of the old extraction terminal and none on five surgery editions. The step-code fix was already in place (64a9d8e hides the tooth and forceps in the pose itself).
- **Instruments through tissue.** `templates/operative/occlusion.py` traces each tool's working end against gum on every pose in preflight. The old morphed-margin incision fails with 10 flickering-tip poses, including programme f195; the excised-collar step (6332b33) passes all 120 with a smooth tip path.
- **Materials.** `anterior_surface.py` now gives gingiva sub-millimetre stipple under a saliva film, zonal colour and smooth lip mucosa; enamel gets a cooler incisal third. `gates/surface_look.py` blocks leather-like gum (old trials 0.008–0.0095, new 0.001, limit 0.004).
- Fixtures are recorded measurements of the old output (`gates/fixtures/{continuity,occlusion,surface_look}`; the repo tracks text only); all tests pass (`test_continuity`, `test_surface_look`, `templates/operative/test_factory`).

## Scores
| Movie | Score | P0 | Note |
|---|---|---|---|
| Crown lengthening, Sonnet retest 11-27 | **8.0** (was 7.0, two P0) | 0 | materials 8.0, motion 8.5, labels 9.0 |
| Surgery reference (canal context) | 8.5 | ≥1 | I confirm the f593 root shape change from frames; not re-rendered |

## Sonnet trial
Sonnet JSON in 9.94 s, zero fallback rows, 1 draft. Cold render: 439 s for the 270-wide draft, 1,219 s for the 540-wide measurement copy. The loop stopped at draft 1 because none of my six P1s maps to a recipe field or automatic repair. [Audit](anat_kit/templates/operative/evidence/crown_lengthening_fable_1127.json)

## Remaining gaps
- **9.5 is blocked by modelling, not by Sonnet.** The scalpel and forceps are swept ellipses, the collar shows a seam before the cut, the excision is nearly bloodless, and the gum still carries broad softbox panels.
- The surgery reference was not re-rendered: its two P0s (f593, f665) and its materials are untouched.
- The audit copy was 540 × 960, not native 1080, and sound was checked by gates only. The "steel returning beyond tissue" rule has only a synthetic fixture; the real old output trips the flicker rule instead.
- The surface gate covers intact anterior gingiva only; blood and bone in the surgery field defeat it.
- `trial.py` still needs Astra for the comparator and terminal audit; this run used a harness in `.astra-work/operative/fable1127`. Earlier uncommitted edits by the previous agent (defects.yaml, certify.py and others) were left as they were.
