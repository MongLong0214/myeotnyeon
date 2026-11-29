# anat_neck draft23, 23:37 build (variant B): strict review 17 against EBS 명의 refs

Verdict: **SHIP-TO-FINAL. Overall 9.3 (refs = 7); no P0. The 9.5 target is close but not met on this draft.** What separates it from 9.5 is two short rough transitions, about 0.3 s each, and the checks I cannot make. Everything I found is listed below.

Method: reviewed the file as of 23:37 (sha256 prefix `d3f8d02d22d7fece`, 1,080 frames). One frame per second across the clip; every sixth frame of f84–f300; every fourth of f700–f839; every fifth of f900–f1079; per-frame luma difference on all frames. Narration transcribed with the local speech-recognition model, not heard. f0–f83 and f300–f700 were checked at one frame per second only. Resolution ignored. Coordinates are band pixels (1080x880, band at y 470).

## Review-16 item status
| Item | Status | Evidence |
|---|---|---|
| 1 Load arrow resets | FIXED | One arrow, growing longer and thicker through 15, 30 and 60 degrees, held to f294. A doubled arrowhead shows for a few frames at f216. |
| 2 Payoff transition | PARTIAL | Crossfade over f816–f827. For about 8 frames a large translucent head and a small spine sticking out behind the back are visible (f820–f824) while the framing pulls wide. Much cleaner than before; still not seamless. |
| 3 Ending orbit, shoulder dot on the back | FIXED | The straighten and the line stay in near-side view (f975–f1015); the dot stays on the shoulder. The orbit now happens inside the dissolve (f1016–f1028). |
| 4 Black specks | NOT | Still present, now at f1025, to the upper right of the skull during the dissolve. |
| 5 Faint lower-neck glow | FIXED | The lower vertebrae are visibly warmer at f210 and f270 than at f150. |
| 6 Gap marker hands over to the plumb line | PARTIAL | The marker ends at f964 and the line appears at f979, so there is half a second with neither. From f979 the line swings from slanted to near vertical with the straighten, which reads well. |
| 7 Narration silences | FIXED | Longest gap inside the clip is 2.3 s (27.4–29.65 s). |
| 8 "하중", "눌린" | FIXED | Both transcribe correctly now. |
| 9 Legend fade | FIXED | Gone by f690 with no shrinking. |

## Scores (refs = 7)
| Axis | Review 16 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 9 | 9 | Same. |
| 2. Material design | 9 | 9 | Same. |
| 3. Lighting design | 8.5 | 8.5 | Same. |
| 4. Camera and motion | 8.5 | 9 | Load arrow and ending now move cleanly. |
| 5. Composition and layout | 9 | 9.5 | Every beat has one clear graphic. |
| 6. Hook | 9.5 | 9.5 | Same. |
| 7. Overall | 9.0 | 9.3 | |

## Everything remaining (all P1 or below)
1. **Payoff crossfade, f816–f827.** Hide the skeleton at f816, not f828, and fade the person in at the final wide framing only, so no large translucent head or loose spine appears.
2. **Ending dissolve, f1016–f1030.** During the orbit the line is slanted and the skeleton is tilted for about 10 frames, with black specks at f1025. Either finish the orbit before the dissolve starts or cut the orbit and dissolve in the side view; remove the specks.
3. **Line handover, f965–f978.** Keep the dashed gap marker on until the solid line takes over, or draw one line throughout.
4. **Plumb line on the person is a few degrees off vertical at rest (f990–f1009)** and the shoulder dot sits nearer the neck than the shoulder tip. Acceptable; a vertical line onto the tip would be cleaner.
5. **The orange disc lobe stays visible into the muscle beat (f716–f756).** Fade it by f720.
6. **Muscle beat is a held pose (f760–f812).** Colour and framing are good; there is still no visible contraction. This is the oldest open item and the largest single step toward 9.5.
7. **Doubled arrowhead at f216.**
8. **Narration words to check by ear.** In this mix the recogniser wrote "신경적으로" for "신경 쪽으로", "꼬리" for "뿌리" and "고기가" for "고개가". The same three were clean or different in earlier mixes, so this may be SFX masking at 17–21 s and 25–27 s. A human listen decides.
9. **Not verified by me:** a human listen, playback on a phone, the bottom of the full frame (y 1500–1920), and the rights record for the human figure. A 9.5 should not be claimed without the first two.

## Audio
-14.2 LUFS, true peak -1.5 dBFS, loudness range 3.5 LU. Six narration lines present, in order, matching the captions, with the qualifiers kept.

## Final-render must-hold list
- Clean face from f0; skeleton appears only inside the dissolve at f66–f84.
- No single-frame jumps outside caption changes (f300, f495, f690, f885) and the camera starts at f724 and f816.
- Load beat: one arrow from the skull's centre to the lower neck, growing through all three tilts and held to the caption change; lower-neck glow in three visible steps; no numbers, no chip.
- Curve beat: C, straight and reversed poses each held, arc bowing backward at the end.
- Disc beat: saturated lobe touching the root; legend clear of it and gone by f690.
- Payoff: person in side view; gap marker on the ear and shoulder (f935–f964); straighten readable at f975–f992.
- Ending: line, ear outline and both labels from f979 to the last frame at full strength; skeleton end view in profile.
- No skull or spine visible through or behind the person while the person is opaque.
- Loudness near -14 LUFS, true peak under -1 dBTP; narration intelligible over SFX.

## Limits
Low-res draft and sampled frames; audio transcribed, not heard. Run the same checks on the final render before upload.
