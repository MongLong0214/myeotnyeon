# Sol: two owner defects in final_hq_v3c

The owner watched it on a phone and found two defects.
1. **"첫시작에 얼굴에 뼈보여":** the skull or bones show through the person's face at the very start. This is a recurrence of neck review14 P0-1 ("skull in front of the face at f0–f18").
   - Find exactly which frames show it, from f0 up to the opening dissolve. Hide every skeleton object under the skin until the dissolve begins, and make sure none show through the face, nose or chin.
   - Re-render only the affected opening frames at `--final` (fresh batches, `nice -n 15`).
   - Find out why the gates missed it and fix the gate (e.g. a face-region skull-pixel check across the opaque-person frames, applied in non-draft mode on the final frames). Add a fixture made from the v3c frames.
2. **"비교컷 상단 텍스트위치 안맞아":** in the split screen, the top labels "중립 자세" and "문자 입력 자세" are misaligned. The left one hugs the frame edge and the right one sits off-centre.
   - Centre each label horizontally over its own half, at the same y, with the same box padding, and clear of the divider and frame edges.
   - Overlay only, no 3D.
   - Add a layout check: each half-label's centre x must sit within 2% of its half's centre.

Keep the audio stream bit-identical. Run all non-draft gates.

Output: final_hq_v3d.mp4, a compressed preview_v3d.mp4 under 25 MB, and crops_final/v3d.png showing f0, f6, f12, f18, f30, f60, f380 and f641. Append 5 lines or fewer to SOL_REPORT.md.

Also append both findings as JSON lines to /Users/isaac/worktrees/verdict-kr/anat-kit-pipeline/factory/findings.jsonl, with source owner, the episode and the frames.

No upload.
