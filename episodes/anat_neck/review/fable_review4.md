# anat_neck draft08: strict review 4 against EBS 명의 refs

Verdict: **FIX, then one more draft. Not ready for a final render.** Overall 7 (refs = 7), up from 6.5: level with the refs, narrowly. Every caption now has a picture that supports it. What is left is one wrong anchor in the ending and a set of visible leftovers.

Method: all 990 frames extracted; every third frame viewed as band-crop sheets; native view of f0, 24, 490, 630, 900, 950; per-frame luma difference on all frames (no pops). Audio measured, not heard: loudness, level over time, onsets, compared with the `sfx` list. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Round-3 item status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Opening is a speck | FIXED | Figure is 600 px tall at f0 and the zoom ends by f18. |
| P0-2 Disc beat covered by its graphics | FIXED | Legend in the lower-left corner, magnifier removed, lobe in clear view against the root (f630 at 580–740, 1170–1280 in the stack, i.e. band 370–480). |
| P0-3 Plumb line | PARTIAL | "귀" and "어깨" labels added. The ear dot is plausible (f900 at 685,135). The "어깨" dot sits on the spine at C7 (565,548), and the line needs a sideways jog to reach it. No ear or shoulder tip is drawn. |
| P0-4 "역C" | FIXED | The column and the arc now bow backward (f490), visibly different from the C at f375. It is modest. |
| P1-5 Lobe a bead, stays into muscle beat | PARTIAL | Gone by f756. Still a glossy orange bead, not a bulge continuous with the disc. |
| P1-6 Olive nuclei | FIXED | Pale grey-beige (f630). |
| P1-7 Muscle colour | PARTIAL | Stays red and brightens once (f795–f810). The bright state is flat neon orange-red with no fibre detail. |
| P1-8 Clavicle rod, fragments, ghost panels, dead time | PARTIAL | Clavicle hidden except in the ending. White fragments remain (f490 at 430–520, 660–740 in the stack). Ghost head still has flat angular panels (f24, lower-right quarter). f114–f128 has no event. |
| P1-9 Cord skewer in the zoom | FIXED | |
| P2 Small source notes; empty bottom of frame | NOT | |
| Audio: loudness and peak | FIXED | -14.4 LUFS; true peak -1.4 dBFS. |
| Audio: pulse trains, low-frequency only | FIXED | Single hits at 0.4, 20.2, 21.8, 23.5 s, now around 200–500 Hz. |
| Audio: level balance | PARTIAL | See below. |
| Rights record | FIXED | `SOURCES.md` now lists brain, teeth, clavicle and scapula (BodyParts3D Release 4.0) and the ghost skin (Blender Studio Human Base Meshes v1.4.1). I did not re-verify those licences. |

## Scores (refs = 7)
| Axis | Round 3 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 6.5 | 7 | All six beats shown; shoulder point is wrong. |
| 2. Material design | 6 | 6.5 | Disc and bone sections read well; bead lobe, neon muscle. |
| 3. Lighting design | 6.5 | 6.5 | Same. |
| 4. Camera and motion | 6 | 7 | Fast, purposeful opening; no dead graphics. |
| 5. Composition and layout | 6 | 7 | Disc beat is clear. |
| 6. Hook | 5 | 6 | Readable at f0; angular ghost panels at f18–f60; first event at f36. |
| 7. Overall | 6.5 | 7 | Level with the refs. |

## P0
1. **"어깨" is on the neck (f891–f975).** Put the dot on the shoulder tip of the ghost body (acromion, or the lateral end of the clavicle), draw the ear on the ghost head, and make the line one straight vertical with no jog.

## P1
2. Ghost head panels in the hook (f18–f60; f24 at 700–1080, 450–700): flat planes fan out from the jaw and neck. Fix the mesh or hide the head ghost until f60.
3. Hook event: nothing happens until the 5 kg label at f36. Light the C-curve arc or pulse the vertebrae by f12.
4. Lobe: irregular bulge joined to the disc edge, matte, not a sphere. The pink halo over the contact (f630, band 580–650, 370–450) hides the touch point; use a thin ring.
5. Muscle bright state: keep fibre texture and shading; raise brightness by half as much.
6. White fragments between the lower spinous processes; f114–f128 dead time.
7. Ending ghost neck has a jagged grey edge (f900 at 410–500, 280–330).
8. Clavicle in the ending still reads as a white knob (f900 at 600–740, 580–680). Tint to bone colour and show its lateral end reaching the shoulder; this also gives item 1 its anchor.

## P2
9. Source notes about 24 px. 10. Bottom of the full frame (y 1500–1920) empty. 11. "역C" could bend 20–30% more to read at phone size.

## Audio (measured, not heard)
- Events match the list and the beats: whoosh at beat changes, creaks on the three tilts, squish at 19.4 s as the lobe grows, three pulses on the contact, groan at 27.0 s.
- The groan stretch (27.0–29.5 s) sits at about -10 dBFS RMS, 6 dB above every other part of the track. Lower it 4–5 dB.
- The load beat (5–15 s) is the quietest part at about -22 dBFS; the creaks may be lost on a phone.
- Timbre still needs a human ear.

## What remains for 9
- To 8: P0-1 and P1-2 to P1-5. To 9: P1-6 to P1-8, the audio balance, and soft-tissue materials at the level of the wisdom episode's bone and enamel.
