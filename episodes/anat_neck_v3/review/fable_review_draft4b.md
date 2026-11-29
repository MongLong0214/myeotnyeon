# anat_neck_v3 draft4 (rebuilt 11:55): re-review of f300-f923 and the audio

Verdict: **P0 cleared. Changed segments score 8.8 (refs = 7); target 9.5 not met.** The narration is in the file and matches the script. What separates this from 9.5 is the set of items the builder left for a re-render, plus two small new ones.

Method: reviewed `draft4.mp4` as of 11:55 (sha256 prefix `b9c8a50cd974dfb4`, 924 frames, 30.8 s). Audio: the delivered track transcribed end to end with the local speech-recognition model; loudness and level over time measured. Not heard. Picture: every 16th frame from f288 as full frames; every frame of f310-f318, f706-f724 and f824-f840; f460 at full size; per-frame luma difference on all frames. f0-f287 and the cited paper not checked. Coordinates are full-frame pixels (1080x1920) unless marked as band.

## Audio
- **Narration present: CONFIRMED.** All six lines transcribe from the delivered file, in order, at the scripted times (0.0, 3.0, 10.1, 18.4, 24.0, 27.2 s).
- **Content matches the script and captions.** Qualifiers kept: "추정돼요", "화면은 두 자세를 비교한 그림이에요", "장기적인 변화는 확인하지 않았어요".
- Words to check by ear: "씨자" came out as "신자", "나와 보여요" as "나아 보여요", "입력 중의" as "입력 중에". The recogniser again wrote "다음 영상에서 만나요" after 30.0 s, where the script has nothing; treat as an artefact on the SFX tail unless a listener hears otherwise.
- -13.7 LUFS, true peak -3.0 dBFS, loudness range 2.8 LU. Speech sits at about -11 to -15 dBFS RMS; the 8.0-10.1 s gap falls to about -18.
- Gate note: the earlier build passed the audio and narration gates with no narration in the file. The builder reports the kit's `narration.py` crashes. Until the gate transcribes the delivered mp4, a green result does not show narration is present.

## Picture: items from the first draft4 review
| Item | Status | Evidence |
|---|---|---|
| Labels tiny at the start and end of the split | FIXED | Full size from f313 to f715; they shrink only inside the crossfade (f716-f719). |
| "비교 그림" tag | FIXED | Present f313-f717, under the divider (f460 at 300-500, 1215-1265). |
| Bare frames between gap marker and plumb line | FIXED | Dashed marker to f834, solid line from f835. |
| Dots turn dark at the end of the split | NOT | Black dots at f706-f717 (left for re-render). |
| Ending dissolve: small tilted skeleton, zoom | NOT | f876-f896; step of 6.0 at f875 (left for re-render). |
| Arrow step at f299-f300 | NOT | Difference 2.0 (left for re-render). |
| Subtle difference between halves | NOT | Unchanged; honest. |
| Load beat as a separate claim | NOT | Unchanged by decision. |

## Checks
- **Claims:** PASS, now for narration as well as captions. Nothing implies long-term change, deformity, pain, nerve compression or worsening.
- **Side-by-side:** legible and honest. Two labelled postures, a comparison tag, three position dots on the texting half.
- **Joins:** f301-f312 and f716-f724 crossfades acceptable. No single-frame jumps other than caption changes (f546, f714) and the f875 dissolve.
- **Timing:** captions fit one line; narration lines sit inside their beats. Silence 7.95-10.15 s accepted by the CEO; 29.7-30.8 s has no speech.

## Everything still open
1. Dots go black at f706-f717. Fade them in blue.
2. Ending dissolve (f856-f896): the person is in tight close-up, then a small tilted skeleton appears and zooms up. Dissolve at matching size, as in the approved neck final.
3. Arrow step at f299-f300.
4. **New: the "비교 그림" tag sits against the left skeleton's lowest vertebrae** (f460: tag at 300-500, 1215-1265; spine ends about 1220). Move it down 30-40 px or to the bottom-left corner of the band.
5. **New: the tag and labels are drawn in the same box style as the anatomy labels "귀" and "어깨".** Acceptable; a slightly dimmer tag would read as a note, not a label.
6. Labels shrink to a few pixels over f716-f719 instead of fading at size. Cosmetic.
7. The halves differ only slightly. Honest; if more is wanted, align both at C7 so the head offset is easier to see.
8. Load beat: a different claim from a different source than the title's question.
9. By ear: the three words above and the tail after 30 s.
10. Not verified by me: a human listen, phone playback, whether the three dots sit on C1-C2, C3-C4 and C4-C5, and the paper itself.

## Reading
Items 1-4 are what a viewer would notice; with them fixed I would expect about 9.3 on the changed segments. Reaching 9.5 also needs item 9 cleared by a listener.
