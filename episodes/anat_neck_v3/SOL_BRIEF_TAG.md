# Sol: remove the "비교 그림" tag (overlay only)

final_hq_v3b.mp4 shows a "비교 그림" tag at the bottom of the split screen (f380, f641). It is an on-screen disclaimer tag, which the owner banned, the same as "(도해)" (see the CEO ruling: no on-screen disclaimer).
- Remove it from the overlay/label data and re-run ONLY the compose and assemble steps on the existing HQ raw frames. Do NOT re-render 3D. The audio stream must stay bit-identical.
- Add "비교 그림" to the banned on-screen tag list in the description/credit or caption-truth gate, so it cannot come back. Add a fixture.
- Run all non-draft gates. Output final_hq_v3c.mp4 and crops_final/v3c.png (f380, f641). Append 4 lines or fewer to SOL_REPORT.md with the SHA and gates. No upload.
