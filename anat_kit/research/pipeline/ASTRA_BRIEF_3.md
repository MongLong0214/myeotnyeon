# Astra brief 3: a factory that improves itself through use

The owner said: "처음부터 완벽할 수 없으니 사용할수록 자가개선하는 시스템을 넣어 견고하게." Build the smallest loop that makes every episode leave the factory stronger. Do not build governance machinery: one log, one promotion step, one nightly job.

## The loop
1. **Capture.** Every finding becomes one JSON line in `factory/findings.jsonl`. A finding is any of these:
   - an owner or CEO remark (the CTO pastes it in)
   - a Fable or Opus review item
   - a gate failure
   - a post-publish metric

   Each line records the episode, the frames or time, the source, a free-text description and a severity.
2. **Classify.** A script maps each finding to a defects.yaml class. When nothing matches, it drafts a new class entry, plus a failing fixture cut from that episode's actual frames or audio, and marks the class `unenforced`. The existing meta gate already fails on unenforced classes, so a new class cannot be ignored.
3. **Escalate on recurrence.** Count how often each class appears across episodes.
   - Second occurrence: escalate from rubric text to an automatic still or preflight check.
   - Third occurrence: escalate to a template fix, so the shot itself cannot produce the defect.
   - Record the escalation in the class entry.
4. **Promote to the template with a regression check.** A fix enters the template as a new template version only after these all pass:
   - every certified episode (neck v3, wisdom main, and any later ones) re-runs its gates and still passes;
   - the Opus comparator does not rank the re-render below the certified reference.

   A promotion that fails is rejected and logged.
5. **Grow the calibration set.** Every Fable-audited final joins the Opus anchor and comparator set automatically. Track rolling Opus-vs-Fable agreement. When it drops below the current level, flag it for recalibration.
6. **Learn from the audience.** The 48 h metrics per published episode (swipe-through, average view %, subscriber conversion) are joined to the template version and the hook type, from channel/analytics/api_pull.py outputs. The playbook suggests the next experiment, changing one variable at a time. It never auto-changes medical or owner rules.
7. **Nightly job.** One launchd job runs classify, then recurrence escalation, then the calibration update. It writes a 10-line summary to `factory/IMPROVE_LOG.md`.

## Guardrails
- Never auto-loosen a threshold. Threshold changes only through thresholds.json with a reason and a human-approved flag.
- Medical claim rules and owner directives are not auto-editable.
- Keep it small. When a piece needs its own tests, it must earn them.

## Work location and machine rules
- Worktree: this one, branch `anat-kit-pipeline`. Commit here.
- Another HQ render may be running. Run Blender only under `nice -n 15`, one process at a time, and never touch processes you didn't start.

## Deliver
- Commit the work.
- Seed findings.jsonl with every finding from the neck reviews (1–19 and v3), the wisdom reviews and LOG.md owner directives.
- Show one full loop on a real recurring defect: the cord rod, or labels popping.
- Write ASTRA_SELFIMPROVE_REPORT.md, 25 lines or fewer: what runs, where, what one loop changed, and what is not yet automatic.
