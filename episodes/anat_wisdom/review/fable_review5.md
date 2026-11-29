# anat_wisdom draft13: strict review 5 against EBS 명의 refs

Verdict: **FIX-THEN-FINAL.** Overall is 6, one point under the refs (7). The story now reads start to finish with no broken beat. What remains is look, not structure.

Method: all 300 frames extracted and viewed as band-crop sheets; native view of f8, 75, 145, 185, 240, 290; per-frame luma difference on all frames; pixel colour sampled at f185 and f290. Not checked: audio, phone playback. Resolution, noise and softness were not penalised. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Builder's two suspicions
- **Bone block too opaque and flat: CONFIRMED.** Fully opaque tan, about (203,167,126) with under 10% variation (f185), fine speckle only. It reads as a wooden board, and it casts a rectangular shadow on the ramus (f75 at 560–1000, 110–260).
- **Label reads grey: CONFIRMED.** Text peaks at about (193,188,179), against 245 for the tag chip; the pill is olive (91,79,55). Legible, but dull, and the pill's top edge is cut by the tooth (f185 at 215–490, 330–420).

## Round-4 item status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Bur reaches the canal | FIXED | Bur stays at the top edge (f95–f158). |
| P0-2 Kerf is a missing block | PARTIAL | Grey plate gone; gap is still a 50 px flat olive band (f185 at 490–545). |
| P0-3 Callout weak, wrong place | PARTIAL | Pill and readable text; bracket is a 20 px tick at the tooth neck (505,405), not under the roots. |
| P0-4 Jaw in pieces | PARTIAL | Gap closed, nerve continuous, roots inside the block; block still sits proud of the jaw as a box, with a notch at (500,680) on f8. |
| P1-5 No contact event | PARTIAL | Orange glow at the contact, f4–f24 (525,520). No molar movement. |
| P1-6 Camera snaps | FIXED | Both moves ramp in and out; label scales in and out. |
| P1-7 Debris in socket | FIXED | Socket is empty at f290. |
| P1-8 Glassy disc on root piece | PARTIAL | Faint ring on the cut face (f240 at 545,430). |
| P1-9 Molar root on canal, S-bend | PARTIAL | Root clears the canal; the steep S-bend remains. |
| P1-10 Second molar blank white | PARTIAL | Some shading at f145; highlights still clip. |
| P1-11 Giraffe trabeculae | FIXED | Replaced by fine speckle. Now too flat (see above). |
| P1-12 No trace of cutting | NOT | No debris or spray. |
| P2-13 Gum ghost | FIXED | Gum strip fades cleanly, f60–f68. |
| P2-14 Pale nerve pulse | FIXED | Pulse is brighter and more saturated (f172–f178). |
| P2-15 Weak ending | NOT | f273–f299 is a hold on the empty socket. |
| P2-16 Empty bottom of frame | NOT | Unchanged. |

## Scores (refs = 7)
| Axis | Round 4 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 6 | 6 | Bur depth fixed; bracket still not at the roots; canal S-bend; cartoon tooth. |
| 2. Material design | 5 | 5 | Cleaner, but bone is a board and the socket is a brown stain. |
| 3. Lighting design | 5 | 5 | From f60 the frame is beige on beige; the dark background is gone. |
| 4. Camera and motion | 5 | 6 | Eased moves; extraction paths are plausible. |
| 5. Composition and layout | 6 | 6 | Subject large and centred; blurred molar still covers the left quarter at f185. |
| 6. Hook | 5 | 6 | Contact glow by f5 on a readable jaw. |
| 7. Overall | 5 | 6 | Coherent and correct in outline. Plain. |

## P0
1. **Bone reads as a board (f30–f299).** Fix: 6–8 px ivory cortical rim on every cut edge, darker trabecular fill with visible pores, slight translucency, and merge the block into the jaw so it casts no shadow on the ramus.
2. **Beige on beige (f60–f299).** Tooth (183,171,140) sits on bone (203,167,126). Fix: darken and cool the bone about 25%, keep the tooth ivory, add a rim light, keep some dark background in frame.
3. **Bracket does not measure root to nerve (f166–f202).** Move it 150 px right, under the lower root (about 650,330), make it at least 40 px tall, in white.
4. **Socket reads as a stain (f235–f299; f290 at 300–690, 150–490).** Flat olive-brown (133,105,70) with no depth. Fix: dark red-brown interior, shadowed walls, a lit rim.

## P1
5. Kerf band is 50 px of flat olive (f160–f215). Narrow to 12–15 px with dentin faces.
6. The cut line travels down the tooth by itself while the bur stays at the top (f100–f130), and the bur is cream-coloured like the bone. Make it steel, move it along the cut, add debris.
7. Label: pure white text, darker neutral pill, drawn on top of the tooth, not behind it.
8. Wisdom tooth crown is a smooth pillow with no cusps (f75). Use a real third molar mesh.
9. Canal S-bend under the second molar (f75 at 400–620, 620–790). Flatten it.
10. Add a 1–2 degree molar nudge with the glow (f4–f24).
11. Ending: pulse the nerve under the empty socket at f280–f295.

## P2
12. Ring on the root cut face (f240). 13. Notch under the block (f8 at 500,680). 14. Molar highlights clip (f145). 15. Bottom of the full frame is empty.

## What gets it to 9 in the final render
- P0 1–4 and P1 5–7 bring it level with the refs, about 7.
- Going past the refs needs P1 8 (real tooth mesh), P1 6 (steel bur with debris), P1 10–11 (hook and ending events), and bone and enamel shaders with real depth: subsurface on enamel, pores and cortex on bone.
- Without the mesh and shader work the final render will land at 7, not 9, however clean it is.
