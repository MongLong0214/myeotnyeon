# anat_neck draft19: strict review 13 against EBS 명의 refs

Verdict: **Not reviewable as described. The picture in this file is draft17's picture; only the audio and one label changed. Overall 8.5 (refs = 7), unchanged; the target is 9.5.** The claimed payoff and opening changes are not in `draft19.mp4`. Check that the assembly used the new frames.

Method: reviewed the file as it stood at 17:45 (md5 `0c7636f0…`, 1,080 frames). The file was overwritten twice while I worked; an earlier copy was discarded. One frame per second across the clip; every third frame of f0–f105; every sixth frame of f864–f1079; native view of f30, 125, 150, 290, 930, 960; per-frame luma difference on all frames. Audio transcribed with the local speech-recognition model; not heard. Resolution and noise ignored. Coordinates are band pixels (1080x880, band at y 470).

## Claimed changes, checked
| Claim | Status | Evidence |
|---|---|---|
| Payoff: realistic forward-head person from mocap, straightening into the ending | NOT IN FILE | f885–f975 show the same figure as draft17: head hanging down below the shoulder line, spikes through the back, a forearm across the face, "어깨" and "귀" dots side by side (f930, f960). The whip through the torso at f966–f990 and the 5.7 step at f975 are also unchanged. |
| Opening: person held 1.5–2 s, then slow dissolve | NOT IN FILE | The ghost body is on screen for f0–f8 only (0.3 s); by f9 the spine is alone. Frame-difference profile for f1–f25 is the same shape as draft17's. |
| "(추정)" removed from the caption | CONFIRMED | Caption reads "고개 숙일수록 하중 증가". |
| "C자" read as "씨짜" | CONFIRMED in the script; in the transcript both occurrences come out as "C자". |
| Muscle shortening | NOT | Frame difference 0.5–0.9 over f805–f845: still a held pose with a colour change. |
| Narration gaps | PARTIAL | Curve and disc beats now end with "정도는 사람마다 달라요" and "모두에게 생기는 건 아니에요", leaving gaps of 1.7 s and 1.4 s. A new 2.6 s gap opens in the muscle beat (27.0–29.65 s), where the line was shortened to "뒷목 근육은 계속 버텨야 해요". |

## Owner/CEO condition: kg values with the sound off
- A chip "컴퓨터 모델 예시" is on screen from about f135 to f283, under the 12, 18 and 27 kg labels (f150). That tells a muted viewer the numbers come from a model.
- Gaps: the "12 kg" label is up from about f117, so it shows for roughly 0.6 s before the chip arrives (f125). The chip is about 32 px tall, much smaller than the kg figures, and sits at the bottom-left away from them.
- "예시" says it is an example, but nothing on screen says the values are estimates or vary by person. The caption no longer carries "(추정)", so the chip is the only qualifier a muted viewer gets.
- Judgment: PARTIAL. To meet the condition clearly: show the chip on the same frame as the first kg label, enlarge it to caption size or attach "모델 추정" to each kg label, and prefer "컴퓨터 모델 추정" over "예시".
- "약 5 kg" for head weight has "약" and needs nothing more.

## Narration against the script
- Script lines and qualifiers are all present and in order, and the "점점 긴장해요" claim from round 12 is gone.
- The recogniser did poorly on this mix: "하중이 커져요" came out as "하진 거잖아요", "거꾸로 휠 수도" as "허벅으로 펼 수도", "계속 버텨야 해요" as "계속되네요". On the copy written two minutes earlier the same lines transcribed correctly. That points to the mix, not the voice: speech may be masked by SFX around 4–5.5 s, 12.5–14 s and 25–27 s (creak, whoosh and groan sit there). Loudness range is 9.8 LU against 3.5 in draft17. This needs a human listen before upload.
- Loudness -13.9 LUFS, true peak -2.2 dBFS.

## Round-12 item status
| Item | Status |
|---|---|
| 1 Payoff beat redone | NOT (not in file) |
| 2 Transition: figure straightens in place | NOT (not in file) |
| 3 Muscle shortening; soften "점점 긴장해요" | PARTIAL: line softened, no motion |
| 4 Narration gaps | PARTIAL |
| 5 Human listen, phone playback, bottom of frame | NOT |

## Scores (refs = 7)
Unchanged from round 12, because the picture is unchanged: anatomy 7.5, materials 8.5, lighting 7.5, camera and motion 8, composition 8.5, hook 8.5, overall 8.5.

## What to do next
1. Re-assemble draft19 from the new frame folder and confirm by eye that f885–f975 show the mocap figure and f0–f50 hold the person. Then send it back; I will review that file.
2. Fix the chip timing and size for the muted-viewer condition.
3. Check the narration mix by ear at the three places above; duck the SFX under speech if it is masked.
4. Muscle beat motion, and the 2.6 s silence in it.
