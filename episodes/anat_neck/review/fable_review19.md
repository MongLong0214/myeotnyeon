# anat_neck draft23, 00:24 build (variant B): strict review 19 against EBS 명의 refs

Verdict: **SHIP-TO-FINAL. Picture score 9.5 (refs = 7); no P0.** The two items that were holding it at 9.3, the ending and the muscle colour, are fixed. The 9.5 is for the picture and the measured audio only: nobody has listened to the track or watched it on a phone, and that still has to happen before upload.

Method: reviewed the file as of 00:24 (sha256 prefix `a482c3b634f07513`, 1,080 frames). One frame per second across the clip; every fourth frame of f700–f839 and f940–f1079; per-frame luma difference on all frames. Narration transcribed with the local speech-recognition model, not heard. f0–f700 was checked at one frame per second only and matches the previous build. Resolution ignored. Coordinates are band pixels (1080x880, band at y 470).

## Review-18 item status
| Item | Status | Evidence |
|---|---|---|
| 1 Ending: tiny skeleton, zoom, specks | FIXED | The camera pushes in on the person's head and neck (f987–f1008), the person dissolves into the skeleton at the same size (f1008–f1020), then a short move to the end view (f1020–f1044). The line and both labels stay on throughout. No specks. |
| 2 Muscle colour and motion | FIXED for colour, PARTIAL for motion | Deep red-brown held from f744 to f816. The bunching during the hold is slight: frame difference 0.4–1.0 over f760–f810. It reads as held tension, which suits "계속 버텨야 한다". |
| 3 Dark red flash at f816 | FIXED | Same colour into the cross-dissolve. |
| 4 Line slightly off vertical on the person | Left as agreed | A few degrees at f987–f1008; vertical on the skeleton. |
| 5 Bare frame at f976 | FIXED | Line present at f976. |
| 6 "신경 쪽으로", "휠" | FIXED in the transcript | The whole narration now transcribes correctly. |

## Scores (refs = 7)
| Axis | Review 18 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 9 | 9.5 | Every beat shows its caption, and the ending shows the same person becoming the skeleton. |
| 2. Material design | 8.5 | 9 | Muscle back to deep red. |
| 3. Lighting design | 8.5 | 9 | Consistent across person and skeleton shots. |
| 4. Camera and motion | 9.5 | 9.5 | No jumps; one fast step in the ending dissolve. |
| 5. Composition and layout | 9.5 | 9.5 | Same. |
| 6. Hook | 9.5 | 9.5 | Same. |
| 7. Overall (picture) | 9.3 | 9.5 | |

## Everything still open (none blocks the final)
1. **Ending dissolve is quick (f1012–f1018).** Frame difference peaks at 6.0 at f1016, and a faint grey scapula outline shows beside the person's shoulder at f1008–f1012 before the dissolve. Start the skeleton's fade two frames later, or lengthen the dissolve by 4–6 frames.
2. **Muscle bunching during the hold is subtle (f760–f810).** Optional: a slow 5–10% further shortening would make the effort visible without colour change.
3. **Plumb line leans a few degrees on the person (f987–f1008)** and the shoulder dot sits near the neck. Accepted.
4. **Disc stripes** on the cut faces still read as diagonal bands at some angles (f600–f690). Cosmetic.
5. **Not verified by me, required before upload:**
   - a human listen: voice quality, the SFX level under speech, and the words the recogniser earlier mis-heard;
   - playback on a phone at normal brightness;
   - the bottom of the full frame (y 1500–1920), which I have not looked at since the layout changed;
   - the rights record for the human figure and its clothing and phone assets.

## Audio (measured)
-14.2 LUFS, true peak -1.5 dBFS, loudness range 2.5 LU. Six narration lines, in order, matching the captions, with the qualifiers kept ("추정돼요", "휠 수도", "사람마다 달라요", "밀려날 수도").

## Final-render must-hold list
- Clean face from f0; skeleton appears only inside the dissolve at f66–f84.
- No single-frame jumps outside caption changes (f300, f495, f690), the camera start at f724 and the ending dissolve.
- Load beat: one continuous arrow from the skull's centre to the lower neck, thicker at each of the three tilts, held to the caption change; lower-neck glow in three visible steps; no numbers, no chip.
- Curve beat: C, straight and reversed poses each held; arc bows backward at the end.
- Disc beat: saturated lobe touching the root; legend clear of it; lobe and legend gone by f712.
- Muscle beat: deep red throughout, on screen about 3 s, no cord rod below the vertebrae, no colour flash into the dissolve.
- Payoff: plain cross-dissolve to the person at the wide framing (f816–f827); gap marker on ear and shoulder to f974; straighten readable at f975–f992.
- Ending: person dissolves into the skeleton at the same size; line, ear outline and both labels on from f976 to the last frame at full strength; line vertical on the skeleton; end view in profile; no specks.
- No skull or spine visible through or behind the person while the person is opaque.
- Loudness near -14 LUFS, true peak under -1 dBTP; narration intelligible over SFX.

## Limits
- This is a low-res draft judged on sampled frames. Fine detail that the draft hides, such as skin shading on the person, edge fringes in the dissolves and noise in the dark background, can only be judged on the final render.
- Run the same checks on the final: frame differences on all frames, the sheets for f700–f839 and f940–f1079, loudness, and the transcript.
