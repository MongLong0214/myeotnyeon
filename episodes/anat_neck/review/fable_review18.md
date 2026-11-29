# anat_neck draft23, 00:01 build (variant B): strict review 18 against EBS 명의 refs

Verdict: **SHIP-TO-FINAL. Overall 9.3 (refs = 7), unchanged; no P0. 9.5 is not met on this draft.** The payoff crossfade, the line handover and the load arrow are now clean. Two things offset that: the muscle beat's new colour, and a new weak moment in the ending where the skeleton appears tiny.

Method: reviewed the file as of 00:01 (sha256 prefix `ff27c19f3b6c2985`, 1,080 frames). One frame per second across the clip; every sixth frame of f186–f300; every fourth of f700–f839 and f940–f1079; per-frame luma difference on all frames. Narration transcribed with the local speech-recognition model, not heard. f0–f185 and f300–f700 were checked at one frame per second only. Resolution ignored. Coordinates are band pixels (1080x880, band at y 470).

## Review-17 item status
| Item | Status | Evidence |
|---|---|---|
| 1 Payoff crossfade | FIXED | A plain cross-dissolve over f816–f827; the person arrives at the wide framing. No loose spine. |
| 2 Ending dissolve | PARTIAL | The person dissolves in side view and the line stays vertical. But at f1020 the skeleton is about 130 px tall in an 880 px band, with black specks beside it, and then zooms up to full size by f1044. See item 1 below. |
| 3 Line handover | FIXED | Dashed marker to f974, solid line from f979; one bare frame at f976. |
| 4 Line slightly off vertical on the person | Left as agreed. Still a few degrees off at f987–f1012. |
| 5 Disc lobe into the muscle beat | FIXED | Gone by f712. |
| 6 Muscle contraction | PARTIAL | The muscles change over f716–f745 while the camera pulls back, then hold still for 2 s (frame difference 0.4–1.0 over f760–f810). The change is mostly colour: deep red at f716–f724, then flat pale orange from f744 to f812. See item 2 below. |
| 7 Doubled arrowhead | FIXED | One continuous arrow, thicker at each tilt, held to f294. |
| 8 Narration masking | PARTIAL | "뿌리" and "고개가" now transcribe correctly. "신경 쪽으로" still comes out as "신경적으로" and "휠" as "휘". Needs a human ear. |

## Scores (refs = 7)
| Axis | Review 17 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 9 | 9 | Same. |
| 2. Material design | 9 | 8.5 | Pale orange muscle reads as plastic; the red was better. |
| 3. Lighting design | 8.5 | 8.5 | Same. |
| 4. Camera and motion | 9 | 9.5 | Crossfade and load arrow clean; no jumps. |
| 5. Composition and layout | 9.5 | 9.5 | Same. |
| 6. Hook | 9.5 | 9.5 | Same. |
| 7. Overall | 9.3 | 9.3 | |

## Everything still open (all P1 or below)
1. **Ending, f1016–f1044.** The skeleton fades in tiny and far away, then zooms in for 0.8 s. Dissolve the person into the skeleton at the same size and position (as the opening does at f69–f84), then move to the end view. Remove the black specks at f1020.
2. **Muscle colour, f744–f812.** Keep the deep red of f716–f724 through the hold and let brightness rise slightly; avoid the pale orange. If possible let the bunching continue during the hold, not only while the camera moves.
3. **Dark red flash at f816.** The muscle turns dark red for one sampled frame as the crossfade starts. Hold the same colour into the dissolve.
4. **Plumb line on the person** leans a few degrees and the shoulder dot sits near the neck (f987–f1012). Acceptable.
5. **One bare frame at f976** between marker and line.
6. **Narration:** "신경 쪽으로" and "휠" by ear.
7. **Not verified by me:** human listen, phone playback, bottom of the full frame (y 1500–1920), rights record for the human figure. A 9.5 should not be claimed without the first two.

Items 1 and 2 are the two that would lift the score; with both done I would expect about 9.5 on the picture.

## Audio
-14.5 LUFS, true peak -1.6 dBFS, loudness range 2.4 LU. Six narration lines present, in order, matching the captions, qualifiers kept.

## Final-render must-hold list
- Clean face from f0; skeleton appears only inside the dissolve at f66–f84.
- No single-frame jumps outside caption changes (f300, f495, f690) and the camera start at f724.
- Load beat: one continuous arrow from the skull's centre to the lower neck, thicker at each of the three tilts, held to the caption change; lower-neck glow in three visible steps; no numbers, no chip.
- Curve beat: C, straight and reversed poses each held; arc bows backward at the end.
- Disc beat: saturated lobe touching the root; legend clear of it; lobe and legend gone before the muscle beat.
- Muscle beat: on screen about 3 s; no cord rod below the vertebrae.
- Payoff: plain cross-dissolve to the person at the wide framing (f816–f827); gap marker on ear and shoulder to f974; straighten readable at f975–f992.
- Ending: line, ear outline and both labels from f979 to the last frame at full strength; line vertical on the skeleton; end view in profile.
- No skull or spine visible through or behind the person while the person is opaque.
- Loudness near -14 LUFS, true peak under -1 dBTP; narration intelligible over SFX.

## Limits
Low-res draft and sampled frames; audio transcribed, not heard. Run the same checks on the final render before upload.
