# anat_wisdom draft18: strict review 8 against EBS 명의 refs

Verdict: **FIX-THEN-FINAL.** Overall 6.5 (refs = 7), up from 6. The single mandible, rimmed canal and walled socket are the largest gain since draft12. Three things still hold it under the refs: the label is cut off by the ramus, the bur still renders as glass, and the tooth is still the sculpt.

Method: all 300 frames extracted and viewed as band-crop sheets; native view of f0, 8, 75, 130, 185, 245, 270, 295; per-frame luma difference on all frames. Not checked: audio, phone playback. Resolution, noise and softness were not penalised. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Claimed changes, checked
- **One continuous mandible, cortical rim, canal tunnel: confirmed.** Reads as sectioned bone (f75, f270). The cut-out rim is broken into dashes along the top of the socket (f270 at 400–500, 225–250).
- **Socket back wall: confirmed.** It now reads as a cavity (f270, f295).
- **Hook starts in contact with a tilt: partly.** f0 still shows a gap of about 20 px, bridged by a thin white bar (540,340). The glow fires at f5–f10. The molar tilt cannot be seen.
- **Steel round-head bur: not confirmed.** It renders as a transparent glass rod with no visible head (f130 at 680–800, 0–270).
- **Flake chips plus mist: confirmed.** Small and plausible (f105–f148). One large white ball falls through frame at f90–f96 (600,50 to 615,410) and another at f158–f161.
- **Seam hidden until the cut: not confirmed.** The ring is visible from f0 (750,250–600) and at f75 (520,330–520).

## Round-7 item status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Tooth asset | NOT | Same sculpt, with a new nub on the crown (f0 at 590,230). |
| P0-2 Bur and chips | PARTIAL | Chips fixed. Bur is glass, parked at the top; the cut line still runs down alone (f100–f150). |
| P0-3 Stray translucent geometry | PARTIAL | Block, flap and sheet edges gone. Grey column remains on every frame (f0 at 520–620, 0–180; f75 at 400–480, 0–330); glass pane still covers the second molar (f0 at 0–540, 300–800). |
| P1-4 Tooth hop | PARTIAL | Smaller, but f0 is not in contact. |
| P1-5 Molar root on canal, canal step | PARTIAL | Bend is gentler; root tip still rests on the canal rim (f0 at 520,690). |
| P1-6 White lines and bead in bone | FIXED | One short tick left (f0 at 770,650). |
| P1-7 Seam ring before the cut | NOT | See above. |
| P1-8 Rings on root cut face | PARTIAL | Now a pale plate with one ring (f245 at 490–540, 1130–1340 in the stacked view). |
| P1-9 Socket reads convex | FIXED | Rim, wall shading and depth. |
| P1-10 Camera start at f205 | NOT | 0.05, 3.27, 7.31 over two frames. |
| P1-11 Second molar exposure | PARTIAL | Form visible at f75; still near-white at f130. |
| P2-12 Label pill cut | NOT | Worse: now a P0. |
| P2-13 Notch under block | FIXED | No block. |
| P2-14 Gum slab | FIXED | Gone. Nothing covers the tooth now (P1-7 below). |
| P2-15 Empty bottom of frame | NOT | Unchanged. |

## Scores (refs = 7)
| Axis | Round 7 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 6 | 6 | Bone, canal and socket are right; the tooth is a bullet with cone roots and a nub. |
| 2. Material design | 6 | 7 | Cortex, trabeculae, canal lining and socket work. Glass bur does not. |
| 3. Lighting design | 7 | 7 | Holds. |
| 4. Camera and motion | 6 | 6 | Hard start at f205; cut line with no tool on it. |
| 5. Composition and layout | 6 | 6 | Ramus slab blocks the right fifth and the label; grey column in every frame. |
| 6. Hook | 7 | 7 | Readable event; gap at f0. |
| 7. Overall | 6 | 6.5 | Half a point under the refs. |

## P0
1. **Label cut off by the ramus (f172–f192; f185 at 860–1080, 0–800).** A blurred foreground slab covers the right fifth of the frame and the label reads "1~2 mr". Move the camera 5–8 degrees so the ramus clears, or put the label left of the bracket.
2. **Bur (f92–f158).** Give it an opaque steel material and a visible round head, and drive it down the kerf with the cut front. Delete the two stray white balls.
3. **Tooth asset (all frames).** Real third molar mesh: cusps, fissures, two curved roots; remove the nub.

## P1
4. Grey column and the glass pane over the second molar (all frames). Delete, or make the second molar fully opaque in front of the gum.
5. Dark slit and loose white fragments between the second molar and the socket (f270 at 240–340, 330–520), and the dashed rim along the socket top. Close the gap and make the rim continuous.
6. Seam ring before the cut (f0–f95). Hide it.
7. The crown lies fully exposed at the bone surface with no gum over it (f0, f75). Add a thin gum layer that the first frames peel back, or the tooth does not read as impacted.
8. Start f0 in true contact; make the tilt visible (3–4 degrees) or drop the claim.
9. Ease the camera start at f205–f207 over 6 frames.
10. Root cut face: flat dentin with a pulp dot (f230–f250).
11. Second molar root tip on the canal rim (f0, f270). Shorten the root or lower the canal by its own width.

## P2
12. Translucent pink band across the ramus (f75 at 900–1080, 470–500). 13. Jagged edge on the ramus sheet (f75 at 870–900, 290–400). 14. Second molar highlight at f130. 15. Empty bottom of the full frame.

## What stands between this and 9
- To 7: P0-1, P0-2 and P1-4 to P1-6. Material, camera and deletion changes only.
- To 8: P0-3 and P1-7. The tooth is the subject of every frame and is the weakest asset left.
- To 9: enamel with subsurface depth and separate root cementum, a tool that visibly does the cutting, and a clean foreground with nothing between the lens and the subject. Render settings will not supply these.
