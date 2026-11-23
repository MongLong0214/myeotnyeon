# Sol brief: finish the neck short v3 upload master

Folder: /Users/isaac/projects/verdict-kr/work/episodes/anat_neck_v3
Kit: /Users/isaac/projects/verdict-kr/work/anat_kit (run.py, rset.py, gates). Python: /Users/isaac/projects/verdict-kr/work/.venv/bin/python

## State
- draft4.mp4 is the approved low-res cut, 30.8 s / 924 frames. All gates pass except human_reads_as_human (ear 11.1 cm vs. a 12 cm floor).
- The HQ master of the previous cut is ../anat_neck/final_hq.mp4. Its unchanged frames can be reused; the changed range is roughly f300 to the end.

## Do
1. human_reads_as_human: add an episode-scoped override in thresholds.json (floor 11.0 cm) with this reason: "CEO ruling 11-22: payoff is one posture identical to the opening, no worsening; the 12 cm floor existed for the superseded severe-payoff directive." Add a LOG.md line. Do not change the global default.
2. Render the upload master at the `--final` preset (100%, 64 spp; partly transparent person frames ×2). Use fresh Blender processes of ≤180 frames each, because long batches produce black patches. Reuse HQ frames only where the frame content is provably identical; otherwise render.
3. Run the full pipeline in non-draft mode: crossfade, labels, compose, assemble.
   - Audio: take the draft4 mix as it is. It is already approved; do not re-synthesize.
   - Loudness -14 ±0.5 LUFS, true peak ≤ -1.5.
   - Run all non-draft gates.
4. Output final_hq_v3.mp4. Extract f3, f150, f400, f600, f800 and f920 into crops_final/v3_sheet.png, compare them with draft4, and confirm that only the image quality differs.
5. Write SOL_REPORT.md, 25 lines or fewer, containing: path, SHA256, render minutes, the gate list with ok or fail, loudness, the sheet path, and anything not done.

## Rules
- Don't upload anything or touch YouTube.
- Don't change narration, captions, title or timing.
- Don't weaken any gate.
- Don't kill processes you didn't start, by pattern or otherwise.
- Stop after 3 failed attempts on the same step and write down why in SOL_REPORT.md.
