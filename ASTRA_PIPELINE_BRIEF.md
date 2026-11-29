# Astra brief: final pipeline fix for the anatomy-shorts factory

## Owner goal
The owner's words: "소넷 구현, opus 검수 시스템으로 5회차 안에 안정적으로 9.5 이상 달성할 수 있게 파이프라인 최종 수정."

The pass bar for this pipeline:
- **Builder:** Claude Sonnet working alone (`claude -p --model sonnet`), following RUNBOOK.md.
- **Scorer:** Claude Opus via `gates/review_gate.py`, running `claude -p --model opus` with `rubric.md`. Fable audits only an occasional final.
- **Episode bar:** draft count ≤5 from first submission to final, final ≥9.5 on the EBS-ref = 7 scale, no P0, about 2 hours or less.
- **Stability:** this bar has to hold every time, not once.

## Where things are
- **Your worktree (write here only):** `/Users/isaac/worktrees/verdict-kr/anat-kit-pipeline`, branch `anat-kit-pipeline`. It starts from 5c21c57, which has the Opus review gate, locked thresholds, the defects.yaml registry (126 classes) and the Sonnet runbook.
- **Live kit, read-only:** `/Users/isaac/projects/verdict-kr/work/anat_kit`. A neck-episode builder is using it right now, so do not modify anything there. It holds newer uncommitted work that has to be folded into your branch: Astra human integration (`blender/kit_astra.py`, `astra_human/`), `kit_human.py`, `kit_spine.py`, `labelpos.py`, `mocap_retarget.py`, `rset.py --draft`/final-fast presets, `video_gates.py`, `assemble.py`, `compose.py`, `LOG.md` (owner directives), `approved_sources.json`, `ASSETS_RIGHTS.md` and `assets/`.
  - Copy or merge these into your worktree.
  - Do not copy large binary assets. Reference them by path instead: `assets/`, `astra_human/*.blend`, and the mocap files.
- **Also merge** branch `anat-kit-neck` (b9bc0e8).
- **Reference episodes:**
  - `/Users/isaac/projects/verdict-kr/work/episodes/anat_neck`: 21 drafts; Fable reviews 1–14 are in `review/`, and `fable_review14.md` is the latest.
  - `/Users/isaac/projects/verdict-kr/work/episodes/anat_wisdom`: 34 drafts, Fable reviews 1–21.
  - Every defect the owner or Fable ever raised is in those review files and in `LOG.md`.

## What to deliver
1. **Merge** everything above into one kit on your branch, with no lost owner directives.
2. **Close the recurrence gap.** Every defect class seen in neck reviews 1–14 and wisdom reviews 1–21 must be caught by a machine gate or a fixture that fails before a draft is submitted. That includes review14's three P0s:
   - skull showing through the skin or face before a dissolve
   - a degenerate transition (a shrinking skeleton or a stray cord alone on black)
   - a label dot on the wrong landmark when the view changes

   The `defects_meta` gate must fail when a class has no enforcement.
3. **Calibrate the Opus scorer.**
   - Use the existing Fable-scored drafts as labelled data: neck drafts 10–21 and wisdom drafts with known Fable scores.
   - Make `review_gate.py` and `rubric.md` predict the Fable score to within ±0.5, and catch every Fable P0.
   - Report the measured agreement. If the error stays above ±0.5, report the number honestly.
4. **Shorten the loop so ≤5 drafts is realistic.**
   - Before the first draft, run a pre-flight on stills: keyframe stills at draft resolution, the gates, and Opus on the stills.
   - Use episode templates: neck and wisdom as worked examples, with shot grammar in `episode.json`.
   - Rank Opus findings by severity, so that each draft fixes toward 9.5 and not toward the next step.
   - The draft render must take ≤5 minutes.
5. **Write RUNBOOK.md for Sonnet** as a mechanical step list. No judgement calls are left to the builder.
6. **Run a dry-run measurement:**
   - Run Sonnet (`claude -p --model sonnet`) on a new 30–36 s topic using the runbook, with Opus scoring.
   - Record the draft count, the Opus score per draft, the elapsed time and any P0.
   - If time or budget does not allow a full run, run as far as possible and say exactly where it stopped.

## Rules
- Keep these owner directives: no in-video credit (attribution goes in `description.txt` text only); no "(도해)" or other unnecessary captions; no "추정" caption and no "컴퓨터 모델 추정" chip, so kg numbers stay off-screen (the qualifier stays in narration only); "C자" is read "씨짜"; Sohee narration; low-res drafts, with high resolution only after final confirmation; the opening person shot lasts 2 s.
- Use DBCLS BodyParts3D (CC BY 4.0). Do not use Z-Anatomy.
- Do not weaken any gate threshold to make something pass. Threshold changes go through `thresholds.json` with a reason entry.
- Do not push, upload or touch YouTube. Commit to your branch only.
- At the end, write `ASTRA_PIPELINE_REPORT.md` in the worktree containing:
  - what changed
  - the gate coverage numbers
  - the Opus-vs-Fable agreement
  - the dry-run results
  - the remaining gaps
