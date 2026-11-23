# anat_wisdom draft25 vs draft25b: strict review 14 against EBS 명의 refs

Verdict: **draft25b is better. FIX-THEN-FINAL on 25b; drop draft25.** 25b scores 8 (refs = 7), the first draft a full point above the refs. draft25 scores 7, below draft24.

Method: all 300 frames of each variant extracted and viewed as band-crop sheets; native view of f0, 22, 75, 125 for both and f270, 295 for 25b; per-frame luma difference on all frames. Not checked: audio, phone playback. Resolution, noise and softness were not penalised. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Scores (refs = 7)
| Axis | draft24 | draft25 | draft25b | Reason for the gap |
|---|---|---|---|---|
| 1. Anatomical accuracy | 7.5 | 7 | 7.5 | 25: flap vanishes and leaves bare bone. 25b: plausible gum line, but the bur cuts straight through it. |
| 2. Material design | 7 | 6.5 | 7.5 | 25: flap underside is flat dark red with white tabs. |
| 3. Lighting design | 7.5 | 7.5 | 7.5 | Same. |
| 4. Camera and motion | 7.5 | 7 | 7.5 | 25: flap snaps open in three frames. 25b: no pops. |
| 5. Composition and layout | 7 | 7 | 8 | 25b: nothing competes with the two teeth. |
| 6. Hook | 7 | 6.5 | 8 | 25: a red lid flips up over the contact at f15. 25b: glow and tilt read cleanly. |
| 7. Overall | 7.5 | 7 | 8 | |

## Why draft25 loses
- **The flap reads as a box lid (f15–f24; f22 at 550–1020, 40–260).** It swings up as a rigid plate with a flat dark-red inside and two white tabs. It does not curl.
- **It opens in three frames** (f15–f17, difference 0.97 to 4.58), **then leaves the frame by f29.** Nothing stays folded back.
- **What it leaves is worse than nothing:** a pink cube on the crest by the ramus (f75 at 780–850, 320–370) and a red-pink wedge at the contact (f75 at 420–450, 320–400), on screen from f30 to f299. The crest is bare bone, with no gum, from f30 on.
- The builder's own read is right: it is a placeholder. The flap adds 0.5 s of confusion to the hook and no information.

## Why draft25b wins
- The gum is a thin, quiet line on the crest (f0 at 600–1080, 130–250) and in front of the second molar (f0 at 0–240, 350–420). It reads as tissue and stays out of the way.
- Rubber band, plank, bullseye and flap snap are all gone. The contact is unobstructed for the whole hook.
- Cost: there is no incision. The bur passes through gum and bone as if they were not there (f96–f155). That is a simplification, not an error a viewer will catch.

## draft25b: what stands between it and 8 (holding 8 in the final)
The 8 is marginal. These are small and visible, and any of them in a clean final render will read as a mistake:
1. **Pink slivers inside the socket (f265–f299; f270 at 370–410, 320–340 and 550–640, 415–440).** Gum geometry is poking into the cavity. Clip the gum to outside the socket. draft25 does not have them.
2. **Stepped, blocky left end of the gum strip (f22 at 0–40, 380–450; f75 at 0–60, 430–500).** Smooth it or run it out of frame.
3. **Gum stops short of the second molar on both sides** (f0 at 240 and at 600). Close the gap so the margin meets the tooth neck.
4. **Black jagged speck at the socket's front edge** (f270 at 295–325, 390–470) and the **speck between the second molar's roots** (f0 at 400–440, 650–690).
5. **Brown blob at the lower-left corner** (f60–f160; f75 at 0–70, 700–770) and the **pink band on the ramus** (f75 at 930–1080, 420–520).

## draft25b: what stands between it and 9
6. **Crown morphology (f0–f160, f220–f234).** The crown is still two or three glossy balls (f0 at 530–780, 200–500). Flatten the cusps into low pyramids with ridges into a central groove. This is the largest single item: the tooth is the subject of every frame.
7. **Bone hood over the crown (f90–f160; f125 at 470–640, 240–350).** A thick-rimmed arch sits on the tooth while the bur works. Show the bur removing it first, or cut it back to the tooth outline.
8. **Bur.** The shank goes glassy inside the spray (f105–f148; f125 at 720–800, 100–250). Keep it opaque, add a handpiece head at the top of frame, and a short mist cone at the tip. The chips are acceptable now.
9. **Enamel.** Uniform bright white plastic on every tooth. Add subsurface depth, a slightly warmer cervical third and a faint cemento-enamel line on the wisdom tooth.
10. **Ramus slab at f165–f215.** The blurred grey band still fills the right 18% of the nerve beat. Rotate the camera a few degrees to clear it.
11. **Gum at the cut.** Either fade the gum over the wisdom tooth to 30% during f90–f160 or show a 6-frame incision line before the bur enters. Minimal, not a flap.
12. **Empty bottom of the full frame** (y 1500–1920). Open since round 1.

## Order of work
- Items 1–5 are deletions and clips: do them first, in one pass, and the 8 is safe.
- Items 6–9 are the asset and shader work that carry it to 9. Items 10–12 are polish.
- A final render of draft25b as it stands would score 8. With 1–5 only: a solid 8. With 6–9 as well: 9.
