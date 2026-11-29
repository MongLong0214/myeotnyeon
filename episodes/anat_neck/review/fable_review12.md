# anat_neck draft17: strict review 12 against EBS 명의 refs

Verdict: **FIX the payoff beat, then another draft. Overall 8.5 (refs = 7), down from 9; the target is 9.5.** The round-11 clean-up landed and the narration matches its script. The new payoff beat is the weakest three seconds in the clip: small, murky and anatomically implausible, and it is followed by a messy transition.

Method: one frame per second across all 1,080 frames; every sixth frame of f870–f1079; every third frame of f774–f879; native view of f630, 820, 930, 960, 1040; per-frame luma difference on all frames. Narration: the mixed track was transcribed with the local speech-recognition model and compared with `audio/narration.json` and the captions. I cannot hear it, so voice quality and pronunciation are not judged. Coordinates are band pixels (1080x880, band at y 470). Loudness -13.8 LUFS, true peak -1.5 dBFS.

## Round-11 item status
| Item | Status | Evidence |
|---|---|---|
| White beads along the spine | FIXED | None at f820 or f1040, or in the one-per-second view. |
| Muscle beat: real motion | NOT | Frame difference is 0.1–0.6 over f800–f850: the muscles are still. Only the colour changes, dark red to orange (f792–f815). |
| Cream sheet over the muscle | FIXED | Top edge is now red-brown (f820). |
| Disc rings | FIXED | Curved bands on the cut faces (f630). Faint, but they read as rings. |
| Mouth smudge | FIXED | Not visible at f1040. |
| Stippled oval on the atlas | Not checked this round. |
| Human listen, phone playback, bottom of frame | NOT | |

## New payoff beat, f885–f975 ("이런 자세가 굳어지면")
- **Not strong.** The figure is about 250 px tall in an 880 px band and dim against the background (f900–f960). On a phone it is a small pale shape. The beat that should be the visual punchline is the least legible shot in the clip.
- **Not plausible.** The head hangs almost straight down, with the skull below the shoulder line and the face pointing at the chest (f930). That is a dropped head, not forward-head posture. The spinous processes stick out through the ghost's back as a fan of spikes, and a hand or forearm passes through the face (f930–f960).
- **The gap graphic does not read.** "어깨" and "귀" dots sit side by side about 60 px apart with a short dotted link (f960); no vertical reference shows how far the ear is in front of the shoulder.
- **Claim risk.** The narration says "이렇게 보일 수 있어요" over this pose. The sources file supports a flattened or reversed curve, not a posture like this. Use a realistic forward-head pose: ear 5–8 cm in front of the shoulder, chin poked forward, upper back rounded, eyes level.
- **Transition out (f966–f990).** The camera whips in through the figure; for several frames the screen is a blurred hand and torso (f972–f984), with a 5.7 step at f975.

## Narration against captions
| Beat | Caption | Narration (as transcribed) | Match |
|---|---|---|---|
| 1 | 목뼈는 원래 C자 곡선 | 목뼈는 원래 앞으로 살짝 휜 씨자 곡선이에요 | Yes |
| 2 | 고개 숙일수록 하중 증가(추정) | 고개를 숙일수록 하중이 커져요. 컴퓨터 모델로는 60도에서 약 27킬로까지 추정돼요 | Yes; qualifier kept in both |
| 3 | C자가 펴지고 거꾸로 휠 수 있다 | 이 자세가 계속되면 씨자가 펴지다가 거꾸로 휠 수도 있어요 | Yes |
| 4 | 밀려난 디스크가 신경을 누를 수도 | 눌린 디스크가 신경 쪽으로 밀려날 수도 있어요. 그러면 뿌리를 누를 수 있고요 | Yes; conditional in both |
| 5 | 뒷목 근육이 계속 버텨야 한다 | 뒷목 근육은 계속 버텨야 해서 점점 긴장해요 | Mostly. "점점 긴장해요" is stated as fact; the sources file allows only the soft claim "버틴다". |
| 6 | 이런 자세가 굳어지면 | 이런 자세가 굳어지면 이렇게 보일 수 있어요 | Yes |
| 7 | 지금 내 귀는 어깨 위에? | 지금 내 귀는 어깨 위에 있나요? | Yes |
- All seven lines are present and in order. The recogniser wrote "시자" and "힐" for "씨자" and "휠"; whether those are mispronounced needs a human ear.
- Silent stretches with no narration: 13.9–17.2 s and 22.0–25.2 s, about 3 s each, over the curve and disc beats.
- Tags, leader labels and the in-video source line are gone; "(추정)" in the caption and "컴퓨터 모델로는" in the narration carry the qualifier. The credit is in `description.txt` (now BodyParts3D CC BY 4.0, not re-verified here).

## Scores (refs = 7)
| Axis | Round 11 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 8.5 | 7.5 | Payoff pose. |
| 2. Material design | 8 | 8.5 | Beads gone, disc rings. |
| 3. Lighting design | 8 | 7.5 | Payoff figure is dim. |
| 4. Camera and motion | 9 | 8 | Whip through the figure; muscles still static. |
| 5. Composition and layout | 9 | 8.5 | Payoff subject too small. |
| 6. Hook | 8.5 | 8.5 | Unchanged. |
| 7. Overall | 9 | 8.5 | |

## What remains for 9.5, in order
1. Payoff beat: a realistic forward-head figure filling at least two thirds of the band height, side view, lit like the ending; a vertical line from the shoulder with the ear clearly in front of it and the gap marked. No limbs through the head, no spikes through the back.
2. Transition into the ending: straighten the figure in place into the neutral pose, so the plumb line closes the gap on screen. That makes the last two beats one idea.
3. Muscle beat: visible shortening, not only a colour change. Soften "점점 긴장해요" or source it.
4. Fill the two 3 s narration gaps, or shorten those beats.
5. Human listen (voice, the two words above, SFX under speech), phone playback, bottom of the full frame.
