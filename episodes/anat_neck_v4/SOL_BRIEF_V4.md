# Sol: neck short v4, the previous tempo with the disc scene as standalone anatomy

Sources to reuse (HQ, final preset):
- v1 master ../anat_neck/final_hq.mp4 (36 s; previous fast tempo; its disc and nerve beat is about 16.5–23 s, f495–690).
- v3d master ../anat_neck_v3/final_hq_v3d.mp4 (fixed opening face, ear and shoulder ending), and its raw HQ frames.

## Owner and CEO decisions (binding)
- Remove ALL split-screen comparison cuts.
- Restore the previous version's tempo and cut rhythm: short cuts, something changing every ≤2 s, no long holds.
- Bring the disc scene back ONLY as standalone anatomy:
  - Do NOT cut directly from the phone person or the texting skeleton into the disc. Put a clear scene break before it (e.g. a short dissolve to a separate, neutral-posture anatomy model).
  - Narration must be exactly: "지금부터는 목 디스크 탈출이 어떤 모습인지 보여드릴게요. 디스크가 튀어나오면 가까운 신경뿌리를 누를 수 있어요. 휴대폰을 보는 자세가 탈출을 일으킨다는 뜻은 아니에요."
  - Do not use the word "터진다". No rupture or burst effect; a bulge pressing on the root is fine.
- Keep the segment line exactly: "휴대폰으로 문자를 입력할 때 찍은 엑스레이에서, 일부 목뼈 마디의 각도가 달라졌어요." Show it on a single texting skeleton with the dots at C1-C2, C3-C4 and C4-C5. No comparison, no reversal and no straight-neck animation.
- Ending line: "이 자세에서는 머리가 몸통보다 앞으로 나와 보여요." Keep the ear and shoulder cut. No worsening over time and no "습관/굳어지면".
- No muscle beat. Title: "휴대폰으로 문자 입력할 때, 목뼈 각도는 어떻게 달라질까?"
- Keep all owner rules: no 추정, 도해 or 비교 그림 tags; 씨짜; opening person shot of 2 s with no bones visible; Sohee voice. Synthesize only the new lines.
- Don't pad to 36 s.

## Order
Propose and apply an order that satisfies the scene-break rule, e.g. person → load → segment dots → payoff appearance → ear and shoulder → [break] → disc anatomy chapter → closing question. Explain the choice in one line.

## Sources
- Cite the disc herniation and radiculopathy anatomy from a verified general source (StatPearls or a review; check the PMID or URL).
- Add no association claim.
- Update SOURCES.md, REFERENCES.txt and description.txt.

## Render
- Reuse HQ frames wherever the content is identical. Render only what's new at `--final` (fresh batches, `nice -n 15`).
- Run all non-draft gates, including the new face-bone and label checks.
- Output final_hq_v4.mp4, preview_v4.mp4 (under 25 MB) and sheet_v4.png (12 frames).
- Write SOL_V4_REPORT.md, 15 lines or fewer, with the SHA, gates, order and anything not done.

No upload.
