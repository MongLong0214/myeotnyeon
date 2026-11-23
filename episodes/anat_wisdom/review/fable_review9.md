# anat_wisdom draft20: strict review 9 against EBS 명의 refs

Verdict: **FIX-THEN-FINAL.** Overall 7 (refs = 7), up from 6.5: the first draft level with the refs. It is not above them. The wisdom tooth is still the sculpt, there is no gum anywhere, and several small geometry artefacts remain in frame.

Method: all 300 frames extracted and viewed as band-crop sheets; native view of f0, 8, 75, 130, 185, 245, 270, 295; per-frame luma difference on all frames. Not checked: audio, phone playback. Resolution, noise and softness were not penalised. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Claimed changes, checked
- **Label as 2D overlay left of the bracket: confirmed.** Full "1~2 mm", clean glyphs, f172–f194.
- **Bur head rides the cut front, one entry and exit: confirmed.** Dark steel shank, round head, f97–f154. Entry and exit take two frames each (f96–f97, f154–f155), which reads as a pop.
- **Pane removed, GumLower hidden: confirmed.** The second molar is fully visible with both roots, and the grey column is gone. Side effect: no gum exists in the scene.
- **Slit closed: partly.** Grey crumbs remain between the second molar and the socket (f270 at 280–340, 380–520).
- **Dentin cut face with pulp dot, cementum root: confirmed** (f232–f250).
- **Shorter second molar roots: confirmed.** The mesial root still lands on the front end of the canal (f270 at 160–250, 650–720).
- **Seam ring shaded: confirmed, and still visible** (f0 at 750,240–500; f75 at 520,330–520).

## Round-8 item status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Label cut by the ramus | FIXED | f185. |
| P0-2 Bur | FIXED | Steel, on the cut front. Stray balls gone. New issues: P0-2 and P1-6 below. |
| P0-3 Tooth asset | NOT | Same sculpt; nub still on the crown (f0 at 590,230). |
| P1-4 Grey column, glass pane | FIXED | Clean foreground at f0–f90. |
| P1-5 Slit, fragments, dashed rim | PARTIAL | Slit closed; crumbs remain; rim along the bone top is still dashes, some black (f75 at 470–640, 300–340; f185 at 630–780, 0–50). |
| P1-6 Seam ring | PARTIAL | Shaded, visible. |
| P1-7 No gum over the tooth | NOT | Now no gum on any tooth. |
| P1-8 True contact, visible tilt | NOT | f0 has a gap of about 15 px with a glassy sliver in it (545,345); tilt not visible. |
| P1-9 Camera start at f205 | FIXED | Ramps over f205–f212. |
| P1-10 Root cut face | FIXED | f245. |
| P1-11 Molar root on the canal | PARTIAL | See above. |
| P2-12 Pink band on the ramus | NOT | f75 at 900–1080, 470–500. |
| P2-13 Jagged ramus edge | NOT | f75 at 880–910, 250–400; f270 at 930–950, 140–220. |
| P2-14 Second molar highlight | FIXED | Form reads at f130 and f270. |
| P2-15 Empty bottom of frame | NOT | Unchanged. |

## Scores (refs = 7)
| Axis | Round 8 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 6 | 6 | Bullet-shaped wisdom tooth with a nub, no gum, bur reaches the canal, nerve dead-ends. |
| 2. Material design | 7 | 7 | Steel bur, dentin, cementum, bone all read. Bone texture leaks onto a tooth. |
| 3. Lighting design | 7 | 7 | Holds; teeth keep their form. |
| 4. Camera and motion | 6 | 7 | Eased moves; the tool now does the cutting. |
| 5. Composition and layout | 6 | 7 | Clean foreground; label readable. |
| 6. Hook | 7 | 7 | Stronger f0 framing; still a gap and no visible push. |
| 7. Overall | 6.5 | 7 | Level with the refs. |

## P0
1. **Bone texture on the second molar (f0–f160, f220–f299; f0 at 380–460, 530–690).** A speckled trabecular patch sits on the tooth between its roots, as if the root were cut open. Fix the material assignment or boolean overlap so the root is solid tooth.
2. **Bur head ends on the canal (f145–f153; f150 at 595,500).** The cut runs the full depth of the tooth and the head stops at its underside, on the canal rim, in the beat before the clip says the nerve is 1–2 mm away. Stop at about three quarters depth and finish with a crack.
3. **Wisdom tooth asset (all frames).** Real third molar mesh with cusps, fissures and two curved roots; delete the nub.

## P1
4. No gum (all frames). Teeth stand in bare sectioned bone. Add gingiva along the alveolar crest, covering the wisdom tooth at f0 and peeled or faded by f60.
5. The nerve ends in a blunt cap in mid-bone under the second molar (f75 at 280–330, 660–700; f270 at 105–160, 700–745). Continue it forward out of frame.
6. Bur entry and exit pop (f96–f97, f154–f155). Travel in and out over 6–8 frames.
7. f0 gap and glassy sliver at the contact. Start touching; show a 3–4 degree tilt of the molar.
8. Dashed and black rim segments along the bone top; grey crumbs beside the socket. Make the rim one continuous cortical line and delete the crumbs.
9. Seam ring before the cut (f0–f96). Remove it from the mesh until f97.
10. Mesial root of the second molar on the canal's front end (f270). Lower the canal there by its own width.

## P2
11. Pink band and jagged edge on the ramus. 12. Blurred ramus slab still fills the right 15% at f170–f210. 13. Translucent pink patch at the lower left (f75 at 0–60, 640–800). 14. Empty bottom of the full frame.

## What stands between this and 9
- To 8: P0-1 to P0-3, P1-4 and P1-5. With a real tooth, gum and a continuous nerve, the anatomy axis reaches 8 and carries the total.
- To 9: P1-6 to P1-9, plus enamel with subsurface depth and a visible handpiece head on the bur shank. At that point nothing in frame reads as a modelling artefact, which is the gap that separates this from the refs.
- A final render of draft20 as it stands would score 7.
