# Astra: root canal FINAL master (CEO request, 11-27)

Base: the latest candidate, draft 3 (production/rootcanal_draft3.blend, rootcanal_draft3.mp4). Astra scored it 8.5 with zero P0.
1. Fix the remaining issue IN THE SOURCE SCENE: at 3.13 s (about frame 94), the pulp-chamber margin is too uniform compared with the photographed tooth. Make it irregular and organic, matching lookdev/references. Then do a cut comparison: render that shot before and after next to the reference photo (lookdev/compare_fix_f094.png), and run an Astra re-audit of that cut.
2. Export the HQ final at 1080x1920, 30 fps, final quality (Cycles with enough samples and denoise, no fireflies), as a NEW file: rootcanal_master_v1.mp4.
   - Preserve all drafts and the old rootcanal_final.mp4 (13:57, draft1-based). Do not overwrite them. No duplicate renders: reuse cached plates where the content is unchanged.
3. Post-processing and checks:
   - captions as approved: safe area, readable, no disclaimer chips, compressed time named
   - the loop join
   - audio: real CC0 recordings, continuous BGM, -14 LUFS, true peak ≤ -1.5
   - medical context per SOURCES.md: one case example, scoped claims
   - licences, with the audit appended to SOURCES.md
   - description.txt: title "신경치료", plain-text credits for every used asset with a licence
   - a 9-frame master sheet
   - an Astra audit of the full master
4. Make a preview under 25 MB (preview_master_v1.mp4).
5. Do NOT upload to YouTube, schedule, or push to GitHub.

Rules: nice -n 5 (priority), never kill other processes.
Report: append ≤10 lines to PROD_REPORT.md with paths, SHA256, the Astra score and each check.
Deadline: as fast as possible. The target is the master ready by 11:30 KST.
