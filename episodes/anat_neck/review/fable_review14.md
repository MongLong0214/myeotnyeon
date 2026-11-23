# anat_neck draft21: strict review 14 against EBS 명의 refs

Verdict: **REDO, limited to three fixes; not SHIP-TO-FINAL.** Overall 9.0 (refs = 7); the target is 9.5. The realistic person makes the opening and the payoff work for the first time. Three artefacts sit in the most-watched moments and will be sharper in the final.

Method: reviewed the file as of 19:41 (md5 `cdd8a51c…`, 1,080 frames). One frame per second across the clip; every third frame of f0–f105; every fourth of f752–f884; every sixth of f864–f1079; native crops of f3, 840, 950, 1008; per-frame luma difference on all frames. Narration transcribed with the local speech-recognition model, not heard. Judged as variant B: kg labels and the model chip treated as absent. Resolution ignored. Coordinates are band pixels (1080x880, band at y 470). Crops are in `review/crops14/`.

## Scores (refs = 7)
| Axis | Score | Reason |
|---|---|---|
| 1. Anatomical accuracy | 8.5 | Payoff posture is plausible; the "어깨" marker sits on the upper back in the rear view. |
| 2. Material design | 8.5 | Person, bone, disc and muscle all hold together; skull pokes through the skin twice. |
| 3. Lighting design | 8.5 | Person and skeleton are lit consistently. |
| 4. Camera and motion | 8.5 | Good dissolves at f69–f84 and f1020–f1032; one broken transition and one hard cut. |
| 5. Composition and layout | 9 | Subject fills the band in every beat. |
| 6. Hook | 9 | A person on a phone, head tipping forward, then the spine revealed inside 2.8 s. |
| 7. Overall | 9.0 | |

## P0
1. **Skull sticks out in front of the face, 0.0–0.6 s (f0–f18).** A white skull edge shows ahead of the forehead, nose and chin in the first frames of the clip. Crop: `crops14/p0_1_f3_skull_at_face.png` (band 440–880, 0–440). Fix: hide the skull until the dissolve starts at f66, or fit it inside the head.
2. **Broken transition into the payoff, 27.5–28.2 s (f824–f846).** The skeleton shrinks to a small shape trailing a long white rod with orange muscle shreds, alone on black, with black blobs below it at f840. Crop: `crops14/p0_2_f840_transition.png` (band 300–940, 330–770). Fix: dissolve from the muscle shot straight to the person at the payoff framing; no shrinking skeleton. Hide the cord below the last vertebra.
3. **Skull through the jaw and a wrong shoulder point in the rear view, 33.1–34.0 s (f993–f1020).** A white jagged patch shows at the jaw and under the chin, and the "어깨" dot sits on the upper back near the spine, not on the shoulder. Crop: `crops14/p0_3_f1008_jaw_and_shoulder.png` (band 400–940, 60–500). Fix: keep the camera in side view for the straighten, as in f936–f960, so the dot stays on the shoulder tip; hide the skull under the skin until the dissolve.

## P1 (not gating the final)
4. Gap marker in the payoff is on screen for under 1 s and small (f936–f962; `crops14/p1_f950_gap_marker.png`). Hold it for the whole beat and enlarge the labels.
5. The straighten (f972–f990) happens during a fast push-in, so the posture change is hard to see. Hold the camera and let the body move; keep the line on screen so the gap visibly closes.
6. Hard cut at f108 (difference 9.5 for one frame) inside the load beat. Ease or dissolve.
7. Variant B: with the kg labels gone, f108–f300 is an arrow only, and at f210 and f270 the arrow is small. Make the arrow grow clearly from pose to pose, since it now carries the whole beat.
8. Muscle beat is on screen for about 1.5 s (f776–f820) while its caption and narration run to 29.5 s. After fix 2, give the muscles the time freed.
9. Ending holds the clean skeleton line for about 1 s (f1038–f1062) and the last 0.4 s has no line. Hold to the final frame.

## Narration
- All seven lines present, in order, matching the captions; qualifiers kept ("추정돼요", "휠 수도", "사람마다 달라요", "밀려날 수도", "모두에게 생기는 건 아니에요").
- The transcript is clean except "휠" heard as "힐" and "뿌리" as "꼬리". Both need a human ear.
- The narration still states "약 27킬로" with "컴퓨터 모델로는 … 추정돼요". With variant B that is the only place the number appears.
- Loudness -14.5 LUFS, true peak -2.0 dBFS, loudness range 2.2 LU.

## Minimum fixes for SHIP-TO-FINAL
P0-1, P0-2 and P0-3. All three are visibility and camera changes; no new assets. With them fixed, and nothing else changed, this is 9 and can go to the final render. P1-4, 5 and 7 are what move it toward 9.5.

## Not checked
Human listen, phone playback, the bottom of the full frame, the rights record for the new human figure, and variant B itself, which I have not seen rendered.
