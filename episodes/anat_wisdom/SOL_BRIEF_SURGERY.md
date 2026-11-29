# Sol: the wisdom-tooth SURGERY episode (사랑니 발치 수술 과정), very vivid, ultra-low draft first

Owner: "사랑니 수술하는 과정 아주 자극적이고 적나라하게 표현해 다시 만들어." The earlier explanatory cut (main_draft5) is rejected.

## Format
- 9:16, 35–45 s, Korean, Sohee narration. Photoreal 3D cutaway that feels like watching a real operation from inside the jaw.
- Few cuts, each with a purpose. Long continuous shots with camera motion; the owner hates meaningless fast cuts.

## The operation (clinically accurate impacted lower third molar removal, step by step)
Verify the sequence against a real source (StatPearls "Third Molar Extraction" or an oral surgery review; verify the PMID or URL; write it to SOURCES.md).
1. **Hook (0–3 s):** the drill bur already grinding into bone right next to the yellow nerve canal, with water spray and bone dust. Narration hook, e.g. "누워 있는 사랑니, 실제로는 이렇게 뽑아요."
2. **Anaesthesia:** a needle goes deep into the gum near the back of the jaw.
3. **Incision:** a scalpel cuts the gum, blood wells up along the line, and the gum flap is peeled back to expose bone.
4. **Bone removal:** a high-speed bur grinds away bone around the crown, with water spray, bone chips and blood mixed in the irrigation.
5. **Sectioning:** the bur cuts the tooth in half and the crown cracks apart from the roots. This is the most intense moment: show the crack.
6. **Elevation and extraction:** an elevator wedges in and levers the pieces out, crown first, then the roots one by one. The roots slide out of the socket next to the nerve canal.
7. **The empty socket:** it fills with blood. Irrigation.
8. **Sutures:** a curved needle stitches the flap closed and the knot is tied.
9. **End:** "이 구멍에 피떡이 생겨야 아물어요" or a similar factual closing question.

## Visual rules
- Realistic tissue: wet gum with subsurface scattering, realistic blood (dark red, viscous, pooling). Wet metal instruments.
- Vivid but educational. Keep gore at the level of a surgical animation, not horror, so YouTube doesn't age-restrict it: no exaggerated spurting.
- Model the instruments yourself in Blender (bur handpiece, scalpel, elevator, curved suture needle, syringe). Original work, recorded in SOURCES.md.
- Reuse the draft34 and main_draft4/5 jaw, nerve canal and third molar assets. Record each asset's source; Z-Anatomy-derived parts are allowed, and the owner is handling the rights.
- No on-screen disclaimer tags (추정, 도해, 비교 그림). No in-video credits.
- Narration states facts plainly, with no "확인되지 않았다"-style hedges, but every factual line must be true to the source.

## Render
- Ultra-low draft only: 540x960, `--draft` with RS_PCT=25 RS_SPP=4 or EEVEE.
- Run Blender under `nice -n 15`, one process at a time. Never kill other processes.
- Output surgery_draft1.mp4 and sheet_surgery1.png (one frame per step).
- Write SOL_SURGERY_REPORT.md, 15 lines or fewer: steps and times, sources, assets, gates, and anything not done.
- No HQ render, no upload.
