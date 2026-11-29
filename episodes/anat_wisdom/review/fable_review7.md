# anat_wisdom draft16: strict review 7 against EBS 명의 refs

Verdict: **FIX-THEN-FINAL.** Overall stays at 6 (refs = 7), now at the top of that band: hook and lighting each reached 7. The tooth asset, the glass bur and the stray translucent sheets and lines keep the total under the refs.

Method: all 300 frames extracted and viewed as band-crop sheets; native view of f0, 6, 75, 130, 185, 245, 270, 295; per-frame luma difference on all frames. verify16.png was not used for any finding. Not checked: audio, phone playback. Resolution, noise and softness were not penalised. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## The four changes
- **Close-up opening: better than the wide opening.** The subject fills the frame at f0 and an event lands by f6. Two flaws: the tooth starts with a visible gap and hops about 20 px into the molar in three frames (f3–f6), and the left 45% of the frame is a translucent smear over the second molar (f0 at 0–540, 300–800).
- **AgX: better.** Teeth now show form (f0, f245). The second molar crown is still near-white at f75–f160.
- **Third molar at 0.75: worse.** The tooth now reads as a small bullet: crown about 130 px tall beside a second molar twice its bulk (f75 at 450–700, 340–520).
- **Bur chips: visible, but wrong.** Uniform beige balls that read as popcorn (f110–f158), and they hang in the air as large blurred discs into the nerve beat (f160–f167).

## Round-6 item status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Tooth asset | NOT | Same sculpt, smaller. Cone roots, no cusps. |
| P0-2 Shell and shards in socket | FIXED | Socket is clean, f270–f299. |
| P0-3 Bracket position | FIXED | Caption now says "사랑니 밑"; bracket sits under the tooth at the canal (f185 at 500,400), about 50 px. |
| P0-4 Jaw in pieces | PARTIAL | Block now sits inside the jaw outline; still a box with a notch under it and a white flap at its right edge (f75 at 830–930, 360–500). |
| P1-5 Seam visible before the cut | NOT | Ring groove around the tooth from f0 (715,240–470). |
| P1-6 Whites clip | PARTIAL | Improved by AgX; second molar still blank at f75–f160. |
| P1-7 Steel bur, travelling, debris | PARTIAL | Debris added. Bur is still a glass rod parked at the top (f130 tip at 700,270) while the cut line runs down alone. |
| P1-8 Rings on root cut face | NOT | f228–f248 (f245 at 520,410). |
| P1-9 Label glyphs | FIXED | Clean "1~2 mm" (f185). |
| P1-10 Molar nudge | PARTIAL | The wisdom tooth moves and glows; the molar does not react. |
| P1-11 Camera start at f205 | NOT | 0.05 to 6.36 in two frames. |
| P1-12 Canal S-bend | NOT | Sharper than before (f75 at 370–600, 520–680). |
| P2-13 Gum slab | PARTIAL | Now draped over the tooth; still a pink block (f0). |
| P2-14 Line across bone | NOT | Now several (see P1-6 below). |
| P2-15 Notch under block | NOT | f75 at 470–720, 740–800. |
| P2-16 Empty bottom of frame | NOT | Unchanged. |

## Scores (refs = 7)
| Axis | Round 6 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 6 | 6 | Caption and bracket now agree; tooth is undersized and bullet-shaped; molar root sits on the canal. |
| 2. Material design | 6 | 6 | Clean socket and bone; glass bur, popcorn chips, ghost sheets. |
| 3. Lighting design | 6 | 7 | Form reads on the teeth; dark background separates the subject. |
| 4. Camera and motion | 6 | 6 | Good pull-back at f0–f60; hard start at f205; tooth hop at f3–f6. |
| 5. Composition and layout | 6 | 6 | Subject large at f0; left side cluttered. |
| 6. Hook | 6 | 7 | Contact event inside 0.2 s on a readable close-up. |
| 7. Overall | 6 | 6 | Just under the refs. |

## P0
1. **Tooth asset (all frames).** Replace the sculpt with a real third molar mesh at full size: cusps, fissures, two curved roots, separate enamel and root materials.
2. **Bur (f90–f160).** Opaque steel shank and a small round head, moving down the kerf as it cuts. Chips: irregular flakes, a third of the present size, gone by f160.
3. **Stray translucent geometry (all frames).** Grey column above the contact (f0 at 530–600, 0–170; f270 at 270–330, 0–200), a glass pane across the second molar (f0), sheet edges crossing the bone face (f185 at 870–930, 180–700; f295 at 380–420, 500–700), the white flap at the block edge. Remove them or resolve them into one mandible surface.

## P1
4. Tooth hop (f0–f6): start in contact and press 5–8 px, with a 2–3 degree tilt of the molar.
5. Second molar root tip touches the canal (f0 at 530,700), and the canal steps up sharply behind it. Lower and flatten the canal.
6. Thin white lines and a white bead in the bone (f0 at 580,545–590 and 610,650; f185 at 230,450–290,560; f270 at 360,560–400,640). Delete.
7. Seam ring on the tooth before the cut. Hide until the bur arrives.
8. Rings on the root cut face (f228–f248). Flat dentin with a pulp dot.
9. Socket texture is lumpy and reads as a convex red mass (f295 at 360–640, 180–440). Shade it as a cavity: dark centre, lit far wall, a thin bone rim.
10. Ease the camera start at f205–f207 over 6 frames.
11. Second molar exposure at f75–f160.

## P2
12. Label pill is cut by the ramus sheet at its right end (f185 at 900–930). 13. Notch under the block. 14. Gum slab. 15. Empty bottom of the full frame.

## What stands between this and 9
- To 7: P0-3 and P1-4 to P1-8. All are deletions or small keyframe changes.
- To 8: P0-1 and P0-2.
- To 9: enamel with subsurface depth, a single continuous mandible with cortex and gum in place of block plus sheets, and a socket with real depth (P1-9). Render settings will not supply any of these.
