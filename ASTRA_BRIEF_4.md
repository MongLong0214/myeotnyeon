# Astra brief 4: the factory must GUARANTEE Sonnet reaches 9.5 within 5 drafts

Owner (11-23): "공장 시스템은 소넷도 5차 안에 9.5 퀄리티 보장되도록 설계해야 돼."
Read ASTRA_FACTORY_REPORT.md and ASTRA_SELFIMPROVE_REPORT.md (your earlier runs).

## The measured bottleneck
Sonnet failed (0 movies, best 7.5) because the remaining defects were outside its fields: framing, camera, materials, transitions, fluids. A guarantee therefore cannot come from Sonnet's skill. It has to come from a template that is ALREADY at 9.5, plus an edit space small enough that Sonnet cannot drop below it.

## Design: the operative template (certified)
1. **Certify the template.** Take the shipped surgery episode (../../projects/verdict-kr/work/episodes/anat_wisdom: astra_surgery/draft5 scene, final_surgery_v3.mp4, sfx_real, captions, loop and mini-hooks), plus the root-canal episode when it lands (../../projects/verdict-kr/work/episodes/anat_rootcanal). Generalise them into an **operative template**: a fixed shot grammar with these pieces:
   - cold-open shock
   - step shots with badges and leaders
   - instrument-contact animation with the penetration gate
   - fluid presets (blood, irrigation, suction)
   - a macro camera rig
   - a loop join
   - the real-recording SFX library with its licence audit
   - a continuous BGM bed

   Run ONE Fable audit on the surgery final: `claude -p --model fable` with rubric.md and frame crops. Record the score as the template's certification baseline, and fix template-level defects until it scores ≥9.5.
2. **Sonnet's edit space is data only.** The topic is an ordered list of procedure steps, each picked from a step library: incise, drill, section, elevate, file canal, irrigate, fill, suture, place implant, and so on. Each step has its tool, tissue target, caption text, source PMID and a thumbnail candidate. Sonnet writes only this JSON. The template turns it into shots, animation, sims, captions and sound deterministically.
   - Anything Sonnet cannot express falls back to the certified default, never to "freeform".
   - New steps or assets get added to the library by Astra, once, and certified, not per episode.
3. **Per-draft guarantee loop.** Order: preflight on stills (geometry, penetration, captions, facts, licences) → render the changed ranges only → an Opus comparator against the certified template reference (pairwise, "worse than reference on axis X?") → an automatic fix mapped from each finding class to a template parameter → the next draft.
   - Any finding without a mapping becomes a template ticket for Astra and goes into findings.jsonl. It is not left to Sonnet.
   - The self-improve loop already exists. Wire it in.
4. **Measure the guarantee.** Use the step library to define 2 new procedure topics:
   - topic #3 from the owner's queue: "잇몸 깎아 이 드러내기 (crown lengthening)"
   - a simple extraction variant

   Run Sonnet solo (`claude -p --model sonnet`) end to end on each. Record drafts to pass, the Opus comparator verdicts, time, and one final Fable audit per topic. The target is ≤5 drafts and Fable ≥9.5 on both. Report the true numbers.

## Rules
- Do not weaken gates.
- Owner and CEO rules stay in force: no narration; real recordings first; continuous BGM; loop; breathless edit; no comment-bait; no on-screen disclaimer chips; scoped facts; the thumbnail impactful with mostly no blood unless the owner directs otherwise.
- 30 fps.
- Render low-res for drafts. Run Blender under `nice -n 15`. Another Astra job is producing the root-canal episode on this machine, so share politely and never kill processes you didn't start.
- No upload.
- Commit on branch `anat-kit-pipeline`.
- Write ASTRA_GUARANTEE_REPORT.md in 30 lines or fewer, covering: certification score, template contents, the step library, the Sonnet trial numbers, and the remaining gaps.

## OWNER OVERRIDE (11-23 14:2x): NO FABLE
"토큰 없어서 Fable 더 이상 쓰면 안 돼. Astra로 대체해."
- Never call `claude -p --model fable` again.
- Every audit, certification and 9.5 judgement is now done by GPT-6.2 Astra: `codex exec -m gpt-6.2-astra -s read-only --skip-git-repo-check -C <dir> "<rubric + crops/frames + ask>" < /dev/null`. Use the same rubric.md scale.
- Calibrate: run Astra on the shipped surgery v3 and record its score next to the earlier Fable 7.5 audit, so the scales can be compared.
- If possible, replace the Opus comparator with Astra or sol too, to save Claude tokens.
- Then CONTINUE: raise the operative template to ≥9.5 (Astra-audited) by fixing the Fable-found P0s:
  - the detached cortical slab
  - stray geometry
  - the wrong enamel leader
  - jaw provenance: replace the Z-Anatomy jaw with CT-derived assets from ../../projects/verdict-kr/work/research/assets_round2/TOP20.md
  
  After that, rerun the Sonnet trials.
