# anat_wisdom draft12: strict review 4 against EBS 명의 refs

Verdict: **FIX-THEN-FINAL**, with one more low-res draft to confirm the four P0 fixes before the final render. The structure is now sound and every remaining defect is local. Overall is 5, still below the refs (7); the P0 and P1 fixes are what stand between this and the goal of 9.

Method: all 300 frames extracted and viewed as band-crop sheets; native view of f0, 75, 140, 185, 205, 206, 225, 270; per-frame luma difference on all frames; ref sheets from round 2. Not checked: audio, phone playback. Resolution, noise and softness were not penalised. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Round-3 item status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Flash frames | FIXED | No single-frame spikes; the only jumps are tag changes and camera starts. |
| P0-2 Roots never extracted | FIXED | Root piece rotates and lifts out over f250–f272. |
| P0-3 Socket unreadable | FIXED | Dark red-brown cavity in sectioned bone (f270). Leftover shell inside it: P1-7. |
| P0-4 Glass-bubble cutaway | FIXED | Replaced by a flat sectioned bone block. |
| P0-5 Nerve broken at window | FIXED | One continuous tube in a dark canal. |
| P0-6 Nerve beat | PARTIAL | Roots in place, label and two pulses exist; label is hard to read and the bracket is not at the roots (P0-3). |
| P1-7 Kerf nerve-coloured | PARTIAL | No longer yellow; now a white band, then a grey slab and a wide brown gap. No debris. |
| P1-8 Clipped whites | PARTIAL | Wisdom tooth has shading; second molar is still blank white (f140, f185). |
| P1-9 Low-contrast ending | FIXED | Dark socket against cream bone and dark background. |
| P1-10 Dead motion | FIXED | Every beat has an action. |
| P1-11 Contact glow | NOT | Removed, not fixed. Nothing shows the tooth pushing the molar. |
| P1-12 Bone material | PARTIAL | Block has trabecular fill and a cortical top; the rest of the jaw is still grainy film. |
| P1-13 Crown has no cusps | PARTIAL | Grooves visible at f75; still soft and lumpy. |

## Scores (refs = 7)
| Axis | Round 3 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 4 | 6 | Impaction, canal, section and two-piece removal read correctly; bur reaches the canal, roots hang outside bone. |
| 2. Material design | 3 | 5 | Sectioned bone and socket work; kerf slab, giraffe-pattern trabeculae and film jaw do not. |
| 3. Lighting design | 3 | 5 | Dark background separates the subject; molars still clip. |
| 4. Camera and motion | 4 | 5 | Clean and continuous; two unmotivated whip moves that start from standstill. |
| 5. Composition and layout | 5 | 6 | Subject centred and large; blurred molar blocks the left third in the nerve beat. |
| 6. Hook | 5 | 5 | Readable at f0, but no event in the first 1.5 s. |
| 7. Overall | 4 | 5 | First version that tells the story. Not yet at ref level. |

## P0
1. **The bur cuts through the tooth into the nerve canal (f120–f158; tip at 600,560 on f140).** The white kerf band runs the full depth and ends on the nerve. This is the round-2 defect back again. Fix: stop at two thirds depth; finish with a crack and a small separation.
2. **The kerf is a missing block (f160–f210; f185 at 450–530, 110–370).** The gap is about 70 px wide, a fifth of the tooth, capped by a flat grey rectangle (515,150). It reads as a slab removed and a grey plate inserted. Fix: a 10–15 px gap with dentin-coloured cut faces; delete the grey plate.
3. **The 1–2 mm callout is weak and in the wrong place (f166–f205; f185 at 300–520, 370–430).** Thin black text on a busy brown pattern, a 30 px bracket, and it measures from the tooth neck. The roots point up and away at (640,130) and (650,230), so "뿌리 밑" is not what is shown. Fix: rotate the tooth so the root apices are the closest point to the canal, or move the bracket to them; white text on a dark pill, at least 48 px.
4. **The jaw is in separate pieces (f0–f299; f0 at 700,600).** The bone block is a box with a dark gap between it and the ramus sheet; the nerve crosses that gap in open air; a thin strip floats at (620,200); the root tips stick out past the block into black (f75 at 730,370). Fix: one continuous mandible with the section cut into it, roots fully inside bone.

## P1
5. **No contact event (f0–f60).** Caption says "앞 어금니를 민다"; nothing pushes. Add a 1–2 degree molar nudge with a small glow at the contact by f12.
6. **Camera snaps (f150–f168, f205–f213).** Difference goes from 0.13 at f204 to 9.29 at f206 with no ease, and the label vanishes on the same frame. Ease both moves over 6–8 frames and fade the label.
7. **Debris left in the socket (f250–f299; f270 at 520,340 and 545,440).** A translucent grey shell with a bone-textured rim, and a pale lump inside. Delete both.
8. **Glassy disc on the root piece (f231–f262; f240 at 610,330).** The cut face renders as a transparent plate. Give it a dentin material.
9. **Second molar root touches the canal (f185 at 300,600), and the canal makes a steep S-bend under it.** The neighbour looks closer to the nerve than the wisdom tooth. Flatten the canal and clear the molar apex.
10. **Second molar still blank white (f90–f299).** Lower the key about one stop.
11. **Trabecular pattern (f160–f299).** Large uniform Voronoi cells read as giraffe skin and fight the label. Halve the cell size, lower the contrast, add a 6–8 px cortical rim on all cut edges.
12. **No trace of cutting (f100–f158).** Add a short particle burst or spray at the bur tip.

## P2
13. Gum cap over the tooth fades into a dark noisy ghost (f70–f80 at 640,330). Fade it cleanly or peel it back.
14. Nerve pulse turns the nerve pale cream (f173–f180). Pulse brighter and more saturated instead.
15. The clip ends on a 0.5 s hold of the empty socket; the nerve beat, the strongest point, is in the middle. Consider a final nerve pulse under the empty socket.
16. Bottom of the full frame (y 1500–1920) is still empty.
