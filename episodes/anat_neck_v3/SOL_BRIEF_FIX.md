# Sol fix brief: neck v3 master, 2 failing gates

The current master is final_hq_v3.mp4 (11ee8d46…). Fix the two failures and re-render only the affected frame ranges at the `--final` preset, in fresh batches of ≤150 frames under `nice -n 15`.

1. **Flash at f710:** the lower vertebrae disappear for a frame in both draft4 and HQ. That is a real defect. Find the cause (a visibility key, a camera clip plane or a dissolve mask) and fix it so the spine stays continuous. Verify f700–f720 on crops.
2. **dead_time:** 18 windows in the split screen show too little motion. Add a slow, continuous camera push or drift to both halves through the split-screen span, with matching motion on both sides. Don't add or change any content. Don't weaken the gate.

Keep the narration, captions, title, timing and audio unchanged; the audio stream stays bit-identical to draft4. Re-run all non-draft gates.

Output: final_hq_v3b.mp4, plus crops_final/v3b_fix.png (f700–f720 and two split-screen frames). Append 6 lines or fewer to SOL_REPORT.md with the SHA, the gate results and anything not done. No upload.
