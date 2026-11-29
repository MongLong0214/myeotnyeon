# Astra brief 2: finish the factory

Read ASTRA_PIPELINE_REPORT.md (your last run) first. The goal has not changed:
- Sonnet builds the episode and Opus scores it.
- Fable ≥9.5 with no P0 in at most 5 drafts.
- About 2 hours or less per episode.
- It has to hold every time, not once.

## Work here
- Worktree: this one, branch `anat-kit-pipeline`. Commit here only.
- The live kit at /Users/isaac/projects/verdict-kr/work/anat_kit is read-only. It has newer uncommitted fixes; fold them in:
  - `gates/narration_gate.py`: final-mix lexicon listen flags
  - `gates/checks.py`: `visibility_windows` takes its frame count from the dump; test `gates/test_visibility_windows.py`
  - `gates/human_gate.py`: frames taken from the episode
  - `layout/assemble.py`: peak limiting before loudness normalisation
  - `layout/make_description.py`: uses REFERENCES.txt; no SOURCES table rows
  - `gates/description_gate.py`: blocks internal markup
  - `blender/kit_astra.py`: strip scaling
  - `thresholds.json`: per-episode overrides
- Worked example of the final format: /Users/isaac/projects/verdict-kr/work/episodes/anat_neck_v3. Its CEO medical rulings are binding for every future episode:
  - Only claims a cited study actually showed, and only in the condition it studied.
  - No implied long-term change or causal chain unless it is sourced.
  - No magnitude graphics the source doesn't give. Mark positions only.
  - Qualifiers go in narration. On-screen disclaimer tags are banned by the owner.
  Encode these as rubric items and gates (claim → source → condition checks), not as prose.

## Fix the three measured bottlenecks
1. **Sonnet starting from nothing.** Make episodes template-first. A new topic is a parameter change on a solved template (neck v3 / wisdom): the shot list, person, transitions, plumb or label system, and load-arrow system are reused. Sonnet edits only episode.json fields that the schema and preflight validate. Build the template so that a neighbour topic (e.g. 라운드숄더, 일자목 자가진단) needs no new 3D authoring.
2. **Opus agreement was 37%.** Calibrate the scorer with anchored examples:
   - Give Opus a rubric with per-axis anchors, taken from Fable-scored drafts with their crops (neck reviews 1–19 and the v3 reviews; wisdom reviews 1–21).
   - Score per axis, then combine.
   - Measure on held-out drafts and report agreement within ±0.5 plus P0 recall. Target ≥80% agreement and 100% P0 recall on the held-out set. If it falls short, report the true numbers and the best lever left.
3. **Draft render was 8m23s.**
   - Render only changed frame ranges by default.
   - Draft with EEVEE where it matches Cycles' composition, or with lower samples.
   - Target ≤5 min per draft. Measure it.

## Then measure
- Run Sonnet solo (`claude -p --model sonnet`) on one neighbour topic, with Opus scoring through the new pipeline.
- Record the draft count, Opus score per draft, elapsed time and any P0.
- Have Fable (`claude -p --model fable`, or whatever model id resolves) audit only the final once.

## Machine rules
- A high-quality render for another episode is running now.
- Run every Blender process you start under `nice -n 15`, one at a time.
- Never kill or stop processes you didn't start.

## Rules
- Do not weaken a gate to pass. Threshold changes go in thresholds.json with a reason.
- Do not push, upload or touch YouTube.
- Owner directives in LOG.md stay enforced.

## Deliver
- Commit on the branch.
- Write ASTRA_FACTORY_REPORT.md, 40 lines or fewer, with: what changed, Opus-vs-Fable agreement, P0 recall, draft render time, the Sonnet dry-run results (drafts, scores, time), and the remaining gaps.
