# anat_neck draft22 (variant B): strict review 15 against EBS 명의 refs

Verdict: **REDO, limited to two fixes; not SHIP-TO-FINAL.** Overall 8.5 (refs = 7), down from 9.0; the target is 9.5. All three P0s from review 14 are fixed. Two things broke in the process: the ending lost its plumb line, and the load beat now has nothing on screen that shows load.

Method: reviewed the file as of 20:13 (sha256 prefix `84b28bb68c3a3abf`, 1,080 frames). One frame per second across the clip; every third frame of f0–f105; every fourth of f770–f909; every fifth of f900–f1079; native view of f200, 758–762, 830, 1035, 1072; per-frame luma difference on all frames. Audio: loudness only (-14.5 LUFS, true peak -1.8 dBFS); narration not re-transcribed. Resolution ignored. Coordinates are band pixels (1080x880, band at y 470). Crops are in `review/crops15/`.

## Review-14 P0 status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Skull in front of the face, f0–f18 | FIXED | Clean face from f0; skull appears only inside the dissolve at f69–f84. |
| P0-2 Broken transition into the payoff, f824–f846 | FIXED | Muscle shot crossfades to the person over f816–f834. No rod, no blobs. Residue: a small skull and muscle sit behind and above the person's head for about 0.4 s (f822–f833; `crops15/p1_f830_skull_behind_head.png`). |
| P0-3 Skull through the jaw; shoulder dot on the back | FIXED | The straighten (f975–f992) stays in side view and reads clearly. Gap marker held f936–f964 with the "어깨" dot on the shoulder. |

## New P0
1. **The ending has no readable plumb line, 34.4–36.0 s (f1030–f1079).** After the person fades, the skeleton appears small with black blobs around it (f1035; `crops15/new2_f1035_ending_blobs.png`), zooms in until f1062, and only then a thin grey line with a faint ear outline fades in for the last half second (`crops15/new2_f1072_ending_line.png`). No "귀" or "어깨" labels can be read. In draft21 the line and labels were on screen for about 2 s. The caption "지금 내 귀는 어깨 위에?" is up from f975 and is never answered on screen. Fix: draw the vertical ear-to-shoulder line on the straightened person at f992–f1020, where the audience can compare it with the slanted gap marker they just saw; keep it through the dissolve and on the skeleton to the last frame, at the weight and colour of draft21. Remove the black blobs.
2. **The load beat shows no load, 3.6–10.0 s (f108–f300).** With the kg labels, the chip and also the arrow gone, the skeleton only tilts its head three times for 6.4 s (`crops15/new1_f200_load_beat_no_cue.png`). A muted viewer sees the caption "고개 숙일수록 하중 증가" and nothing that grows. The owner directive removed numbers and the chip; a number-free cue is still needed. Fix: bring back the arrow from the skull's centre to the lower neck, growing in length and thickness at each of the three tilts, or a glow on the lower cervical vertebrae that intensifies with each step.

## P1
3. Skull behind the head during the crossfade (f822–f833). Hide the skeleton two frames earlier or fade it faster.
4. Hard cut at f108 (frame difference 9.3 for one frame), unchanged from draft21.
5. Muscle beat is still short: muscles are on screen f770–f816, about 1.5 s, under a caption that runs 4.5 s.
6. The gap marker in the payoff is small relative to the frame (labels about 40 px). Enlarge.

## Scores (refs = 7)
| Axis | draft21 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 8.5 | 8.5 | Shoulder marker correct; ending relation not shown. |
| 2. Material design | 8.5 | 9 | No skull through skin anywhere. |
| 3. Lighting design | 8.5 | 8.5 | Same. |
| 4. Camera and motion | 8.5 | 8.5 | Straighten reads well; ending is a zoom on a bare skeleton. |
| 5. Composition and layout | 9 | 8 | Load beat and ending are both missing their graphic. |
| 6. Hook | 9 | 9.5 | Clean person from the first frame. |
| 7. Overall | 9.0 | 8.5 | |

## Minimum fixes for SHIP-TO-FINAL
New P0-1 and New P0-2. Both are overlays and timing; no new assets or re-render of other beats. With them fixed this returns to 9 or slightly above, because the hook and the straighten are now better than in draft21. P1-5 and P1-6 move it toward 9.5.

## Not checked
Human listen, phone playback, the bottom of the full frame, and the rights record for the human figure.
