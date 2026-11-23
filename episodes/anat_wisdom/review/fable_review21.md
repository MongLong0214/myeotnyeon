# anat_wisdom draft34: strict review 21 against EBS 명의 refs

Verdict: **SHIP-TO-FINAL-RENDER. Overall 9 (refs = 7), narrowly.** Both gating items are fixed and nothing regressed. It is a narrow 9: the axis scores average 8.6, and the open items below will show more at full quality than they do in this draft.

Method: all 300 frames extracted; band-crop sheets viewed for f60–f89 and f120–f299; native view of f152, 156, 165, 185, 200, 216, 219, 223, 228, 236. f0–f59 and f90–f119 were not re-viewed: sampled frames (f0, 50, 100) differ from draft33 only at noise level (mean difference 0.5–0.7). Per-frame luma difference on all frames: no pops. Not checked: audio, phone playback. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Gating items
| Item | Status | Evidence |
|---|---|---|
| 1 Bracket and label above the nerve | FIXED | Full "I" with both caps on every frame of f170–f197; lower cap sits on the nerve's upper edge (f185 at 500–565, 345–455). |
| 2 Nerve composite follows the ramus fade | FIXED | At f150–f154 the nerve stops at the solid ramus (f152 at 905,550). The stripe appears only while the ramus is fading (f155–f159, f220–f224) and reads as the bone thinning. The residue the builder notes is acceptable. |
| Grey band and plug rim | FIXED | Nerve edge is clean at f165–f205; one small dark tick remains at the canal mouth (f185 at 865,375). |

## Scores (refs = 7)
| Axis | draft33 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 8.5 | 8.5 | Same. |
| 2. Material design | 8.5 | 8.5 | Same. |
| 3. Lighting design | 7.5 | 7.5 | Same. |
| 4. Camera and motion | 8.5 | 9 | The fade now reads as intended, with no stripe on solid bone. |
| 5. Composition and layout | 8.5 | 9 | The nerve beat is clean: label, bracket, nerve, nothing else. |
| 6. Hook | 8.5 | 8.5 | Same. |
| 7. Overall | 8.5 | 9 | Two points over the refs on story, clarity and materials. |

## Open, not gating (fix before the final if cheap)
1. Black gap between the second molar and the socket (f235–f299; f236 at 385–400, 420–520).
2. Notch and line on the ramus return (f216 at 930–1010, 180–260; f219 at 900–960, 290–340).
3. The old pink band on the ramus is now a pale yellow stripe (f60–f99 and f225–f299; f228 at 990–1080, 520–570). It reads as the nerve continuing up the ramus, which is better, but it sits about 30 px above the line of the nerve and there is a gap at the ramus edge. Align it or remove it.
4. Composited nerve is flatter than the rendered part past x 850 (f165–f205); dark tick at the canal mouth.
5. Buccal face of the crown is still knobby with a dimple (f100–f150).
6. Gum neck gaps and stepped left end; white stroke under the gum (f165 at 510–770, 150–215); bottom of the full frame (y 1500–1920).

## Final-render must-hold list (confirmed)
- Nerve composite tracks the render at full resolution on every frame of f145–f225: no offset, no width change, no fringe against the bone.
- Label and bracket stay above every 3D layer and inside the frame, both caps visible (f170–f197).
- No single-frame pops outside the tag changes (f90, f160, f206).
- Bone feather stays soft with no banding; the ramus fade stays 10 frames each way.
- Crown hold at f225–f231 in focus; chips small; handpiece never covers the cut front.
- Enamel keeps visible form on the second molar (f90–f160); the nerve pulse (f281–f299) does not clip.
- The socket outline and its 0.28 mm fit to the tooth do not change.

## Limits of this verdict
- It rests on a half-resolution draft. Run the same check on the final: all 300 frames, luma difference, and the must-hold list.
- Audio and playback on a phone have not been reviewed in any round.
