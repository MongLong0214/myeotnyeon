# anat_wisdom draft33: strict review 20 against EBS 명의 refs

Verdict: **FIX-THEN-FINAL. Not 9 yet: 8.5 (refs = 7).** The gate I set is met: the nerve now runs edge to edge with no collar and no brown bands. But the composite that fixed it sits on top of two things it should sit behind, and one of them is the measurement bracket. Both are layer-order or mask fixes, not new work.

Method: all 300 frames extracted and viewed as band-crop sheets; native view of f0, 125, 154, 165, 185, 200, 212, 216, 219, 222, 238, 295; per-frame luma difference on all frames (no pops; largest step 6.77 at f212, a camera move). Not checked: audio, phone playback. Resolution, noise and softness were not penalised. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Round-19 item status
| Item | Status | Evidence |
|---|---|---|
| 1 Nerve across the feather (the 9 gate) | FIXED | One continuous tube, f160–f215 (f165, f185, f200). Residue, all minor: the nerve is flatter and slightly paler past x 850; a grey glassy band with a thin white arc runs along its upper edge (f185 at 920–1080, 240–300); a small dark tick at the lower edge (f185 at 865,375). |
| 2 Buccal face knobs and dimple | NOT | f100–f150 (f125). |
| 3 Black gap at the socket front | NOT | f238 at 370–400, 420–500; f295 at 320–345, 310–370. |
| 4 Hole between the second molar's roots | FIXED | Filled. It is now a pink fleck (f165 at 60–100, 620–670; f0 at 150–165, 235–245 on the sheet), which reads as tissue. Acceptable. |
| 5 Outline and jagged edge on the ramus return | NOT | f216 at 930–1010, 180–260; f219 at 900–960, 290–340 and the line at 960–1000, 700–800. |
| 6 Gum finish, white stroke, pink band, bottom of frame | NOT | Stroke at f165 (510–770, 150–215). |

## New defects from this round
1. **The bracket lost its lower cap (f170–f197; f185 at 500–565, 345–400).** The composited nerve is drawn over the bracket, so the "I" now reads as a "T" and no longer ends on the nerve. In draft31 it was a full "I" (both caps visible). This is the graphic that carries the 1~2 mm claim. Put the bracket and label above the nerve layer.
2. **The nerve is painted over the solid ramus (f148–f159 and f219–f224; f154 at 890–1080, 520–575; f222 at 830–1080, 500–570).** While the ramus is still opaque, a yellow stripe crosses its surface, as if drawn on the outside of the bone. Mask the composited nerve by the ramus opacity, so it appears only as the ramus fades.

## Scores (refs = 7)
| Axis | draft31 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 8.5 | 8.5 | Nerve continuous; stripe on the ramus surface is wrong for 18 frames. |
| 2. Material design | 8.5 | 8.5 | Joint gone; composited part is flat. |
| 3. Lighting design | 7.5 | 7.5 | Same. |
| 4. Camera and motion | 8.5 | 8.5 | Same. |
| 5. Composition and layout | 8.5 | 8.5 | Bracket broken. |
| 6. Hook | 8.5 | 8.5 | Same. |
| 7. Overall | 8.5 | 8.5 | |

## What exactly remains for 9
1. New defect 1: bracket above the nerve layer, both caps visible, lower cap on the nerve's top edge.
2. New defect 2: nerve composite masked by ramus opacity.

With these two fixed and nothing else changed, it is 9. They can be confirmed on f145–f225 alone.

## Not gating, but fix before the final if cheap
3. Give the composited nerve the same round shading as the rendered part; remove the grey band, white arc and tick at the canal mouth.
4. Black gap at the socket front (f235–f299).
5. Notch and line on the ramus return (f214–f221).
6. Buccal face of the crown; gum finish and the white stroke under the gum; pink band; bottom of the full frame.

## What must hold in the final render
- The nerve composite tracks the render at full resolution: no offset, no width change, no edge fringe against the bone, on every frame of f145–f225.
- Label and bracket stay above every 3D layer and inside the frame (f170–f197).
- No single-frame pops outside the tag changes (f90, f160, f206).
- Bone feather stays soft with no banding.
- Crown hold at f225–f231 in focus; chips small; handpiece never covers the cut front.
- Enamel keeps visible form on the second molar (f90–f160); the nerve pulse (f281–f299) does not clip.
