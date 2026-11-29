# anat_neck draft07: strict review 3 against EBS 명의 refs

Verdict: **FIX, then another draft. Not ready for a final render.** Overall 6.5 (refs = 7), up from 6. The herniation is now visible and the load arrow works. Two things got worse: the first second is a tiny figure in black, and the legend now covers the disc it explains.

Method: all 990 frames extracted; every third frame viewed as band-crop sheets; native view of f0, 45, 280, 490, 620, 690, 810, 940; per-frame luma difference on all frames (no pops). Audio: I cannot listen to it; I measured loudness, level over time and onsets, and compared them with the `sfx` list in `episode.json`. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Round-2 item status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Herniation not visible | PARTIAL | A red-orange lobe appears at f582–f597 and stays (f620 at 640–700, 415–480). It is a smooth bead, it is half under the legend, and no frame shows it touching a root. |
| P0-2 "역C" not shown | PARTIAL | Arc now bows the other way a little (f490 at 605–715, 395–565); the column itself still reads as a straight incline. |
| P0-3 Plumb line ends on the spine | NOT | Upper dot inside the skull base, lower dot on a vertebra (f940 at 527,100 and 555,515). No ear, no shoulder tip. |
| P1-4 Arc in every beat, lens sweep | FIXED | Arc only in beats 1 and 3. |
| P1-5 Muscle blink | PARTIAL | One change, red to pale peach at f795–f807, then held. No cycling. Pale peach reads as bleached, not strained. |
| P1-6 Clavicle handle | PARTIAL | Hidden in the load beat; still a white rod in beats 3, 5 and 6 (f490, f940). |
| P1-7 Legend | PARTIAL | One panel now, but it sits on the disc and the lobe, and the "디스크" label shows through it as ghost text (f620 at 700–1050, 350–600). |
| P1-8 Load framing and arrow | FIXED | Arrow tilts with the head and lands on the neck at every angle (f150–f285). |
| P1-9 Leftovers | PARTIAL | Cut faces now cancellous. White fragments remain (f490 at 420–520, 600–650). f114–f140 still has no event. |
| P1-10 Ghost body | PARTIAL | Softer at f940; at f40–f60 the ghost head is orange with flat angular panels (f45 at 430–1080, 250–600). |
| P2-11 Label on the brain; P2-12 caption overlap | FIXED | |
| P2-13 Small source notes; P2-14 empty bottom | NOT | |

## Scores (refs = 7)
| Axis | Round 2 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 6 | 6.5 | Lobe exists; reversed curve and ear-shoulder line still not shown. |
| 2. Material design | 5.5 | 6 | Cancellous cut faces; bead-like lobe, olive nuclei. |
| 3. Lighting design | 6 | 6.5 | Bloom gone from the disc beat. |
| 4. Camera and motion | 6 | 6 | Arrow and arc better; 1.5 s zoom from far away. |
| 5. Composition and layout | 6 | 6 | Legend and magnifier cover the subject for 4 s. |
| 6. Hook | 6 | 5 | f0–f33: figure under 100 px tall in a black band. |
| 7. Overall | 6 | 6.5 | Half a point under the refs. |

## P0
1. **Opening (f0–f45).** For 1.1 s the subject is a speck (f0 at 475–615, 110–390). Start on the f45 framing, or finish the zoom by f12.
2. **Disc beat is covered by its own graphics (f585–f717).** The legend hides the lobe; the "접촉 확대" magnifier (250 px circle) shows blurred yellow shapes and a grey patch, with no red lobe in it (f690 at 395–725, 85–415). Fix: legend to the lower-left corner; drop the magnifier or point it at the lobe and root together, in focus; show the lobe reaching the root.
3. **Plumb line (f885–f975).** Ear and shoulder tip must be drawn and the line must join them.
4. **"역C" (f465–f510).** Bend the column itself, not only the arc.

## P1
5. Lobe is a glossy sphere and stays on screen through the muscle beat (f756–f860). Make it an irregular bulge continuous with the disc; hide it after f750.
6. Disc nuclei render as olive-brown ovals (f620 at 560–640, 590–650). Lighter amber-grey, lower contrast.
7. Muscle colour: keep red and add a brightness pulse or fibre shortening; avoid the peach wash.
8. Clavicle rod, white fragments, angular ghost panels at f40–f60, dead time at f114–f140.
9. Cord shows as a long skewer through the torso during the zoom (f30–f42).

## Audio (measured, not heard)
- Loudness -15.9 LUFS against a -14 target; sample peak -0.2 dBFS, over the pipeline's -1.5 dBTP limit. Level never falls below about -30 dBFS until the last second, so there is no silence between events.
- Events in the file match the list: whoosh at each beat change; creaks at 4.8, 6.9 and 8.9 s, on the three head tilts (f144, f207, f270); squish at 19.4 s as the lobe appears (f582–f597); groan at 27.0 s in the muscle beat; ticks on label pops. These placements fit.
- Each "pulse" appears to be a train of low thumps about 0.9 s apart (onsets at 0.3, 1.2, 2.1, 3.0 s and 20.2 to 25.8 s). The opening train plays over a zoom with no pulsing object; the last train runs 0.8 s into the muscle beat. Most energy is at 55–130 Hz, which phone speakers barely reproduce.
- Loudest stretches are 20–24.5 s and 26.5–29 s (about -12 dBFS RMS); the load beat is 8–10 dB quieter. Whether the timbres suit a medical clip needs a human ear.

## What remains for 9
- To 7: P0-1 to P0-4. To 8: P1-5 to P1-9 and the audio levels. To 9: disc and soft-tissue materials at the level of the wisdom episode, and a physical hook event in the first half second.
- Rights record: brain, skin ghost, torso and clavicle are still not listed in `SOURCES.md`.
