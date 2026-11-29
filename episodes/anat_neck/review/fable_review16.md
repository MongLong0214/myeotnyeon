# anat_neck draft23 (variant B): strict review 16 against EBS 명의 refs

Verdict: **SHIP-TO-FINAL at 9.0 (refs = 7). No P0 remains. The 9.5 target is not met;** the items below are everything I found, in one list.

Method: reviewed the file as of 22:55 (sha256 prefix `8947aaed96528d85`, 1,080 frames). One frame per second across the clip; every sixth frame of f84–f300; every fourth of f750–f889; every fifth of f900–f1079; per-frame luma difference on all frames. Narration transcribed with the local speech-recognition model, not heard. f0–f83 and f300–f750 were checked only at one frame per second; they match draft22. Resolution ignored. Coordinates are band pixels (1080x880, band at y 470).

## Review-15 item status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Ending plumb line | FIXED | Line, ear outline and both labels appear on the straightened person at f1000 and stay at full strength on the skeleton to the last frame (f1030–f1079). |
| P0-2 Number-free load cue | FIXED | Arrow from the skull's centre to the lower neck at each tilt, thicker each time (f120, f216, f276), with a warm tint on the lower vertebrae. |
| P1-3 Skull behind the head in the crossfade | FIXED | Replaced by a different transition; see item 2 below. |
| P1-4 Hard cut at f108 | FIXED | No jump; largest step there is 3.6. |
| P1-5 Short muscle beat | FIXED | Muscles on screen f760–f824, about 2.1 s, under the caption from 24.0 s. |
| P1-6 Small gap-marker labels | FIXED | Readable at f940–f960 and in the ending. |
| Cord rod, narration cut | CONFIRMED | No rod in the muscle beat or payoff; "모두에게 생기는 건 아니에요" is gone from audio and script. |

## Scores (refs = 7)
| Axis | draft22 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 8.5 | 9 | Every caption is shown, including the ending. |
| 2. Material design | 9 | 9 | Same. |
| 3. Lighting design | 8.5 | 8.5 | Same. |
| 4. Camera and motion | 8.5 | 8.5 | Straighten and ending work; the payoff transition and the ending orbit are rough. |
| 5. Composition and layout | 8 | 9 | Load beat and ending have their graphics back. |
| 6. Hook | 9.5 | 9.5 | Same. |
| 7. Overall | 8.5 | 9.0 | |

## Remaining items for 9.5 (all P1; none blocks the final)
1. **Load arrow resets between tilts (f198–f212, f252–f272).** At each step the arrow shrinks to a thin short stroke and regrows, which reads as a flicker. At 60 degrees it is the thickest but also the shortest (about 100 px at f276–f282), and it is gone by f290, so the heaviest state is on screen for about 0.5 s. Keep the arrow on, grow it continuously, and hold the 60-degree state to f300.
2. **Transition into the payoff (f824–f847).** The skeleton whips out toward the upper right; for f830–f840 only a muscle-and-vertebra fragment sits at the frame edge, then a dark half-transparent torso (f840), then a large translucent person with the skull showing (f844) before the wide framing at f848. It is continuous, but for 0.5 s the viewer sees fragments. Draft22's straight crossfade was cleaner; use it with the skeleton hidden two frames earlier.
3. **Ending orbit (f996–f1030).** While the camera swings behind the person the "plumb" line is slanted (f1000–f1010), and at f1015–f1025 the "어깨" dot again sits on the upper back near the neck. It lasts about 0.4 s and resolves on the skeleton, but it is the same picture review 14 flagged. Stay in side view until the dissolve; the skeleton end view is a side view anyway.
4. **Black specks beside the skull at f1035** (about 1215–1260, 25–45 on the sheet row; upper right of the skull). Remove.
5. **Lower-neck glow in the load beat is faint.** The peach tint on the vertebrae barely changes between 15 and 60 degrees (f150 against f282). Make the three steps visibly different.
6. **Gap marker and plumb line never share a frame.** The slanted marker ends at f964 and the vertical line starts at f1000. Carrying one line from slanted to vertical through the straighten (f975–f992) would show the gap closing, which is the point of the last two beats.
7. **Silences:** 15.5–17.35 s and 22.2–24.15 s have no narration (about 1.9 s each).
8. **Narration words to check by ear:** the recogniser wrote "화중" for "하중" and "물린" for "눌린". The rest transcribed correctly.
9. **Legend box** shrinks as it fades at f690 instead of fading in place. Cosmetic.
10. **Not verified by me, and needed before a 9.5 is claimed:** a human listen, playback on a phone, the bottom of the full frame (y 1500–1920), and the rights record for the human figure.

## Audio
-14.4 LUFS, true peak -1.7 dBFS, loudness range 3.3 LU. All six narration lines are present and match the captions; qualifiers kept ("추정돼요", "휠 수도", "사람마다 달라요", "밀려날 수도").

## Final-render must-hold list
- Clean face from f0; skeleton appears only inside the dissolve at f66–f84.
- No single-frame jumps outside caption changes (f300, f510, f720, f885).
- Load arrow visible at all three tilts.
- Disc beat: saturated lobe touching the root, legend clear of it.
- Payoff: person in side view, gap marker on ear and shoulder tip, straighten readable at f975–f992.
- Ending: line, ear outline and both labels at full strength to the last frame.
- Loudness near -14 LUFS, true peak under -1 dBTP.
