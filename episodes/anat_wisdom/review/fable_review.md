# anat_wisdom 10 s clip: strict review against EBS 명의 refs

Verdict: **REDO** (scene 2 and the anatomy), plus one assembly bug that will hit any version.

## Scope and method

- Reviewed raw frames `frames10/f_0000`–`f_0155` (0–5.2 s), composited over `comp/base.png`, `comp/band_bg.png` and the captions with the same filter graph as `assemble.sh`, so the full 1080x1920 layout was judged.
- `final10.mp4` did not exist when the review ended (render at frame 155 of 300). **5.2–10 s was not seen**: crown and root lift-out and the nerve glow are unreviewed.
- Viewed at native resolution: frames 0, 8, 15, 30, 45, 60, 89, 90, 110, 130, 147, 155, plus crop strips every 8 frames (0–88) and every 4 frames (108–152).
- Every-frame luma difference was measured on all 155 frames for motion and pops.
- Refs: both sheets, 2 fps band strips, and native frames at 0.1, 1.5 and 4.0 s (ref) and 1.0 s (ref2).
- Not checked: audio, playback on a real phone, temporal noise flicker in motion (judged from stills only).

Frame numbers are source frame indices (30 fps). Coordinates are band pixels (1080x660).

## Scores (1–10, refs = 7)

| Axis | Score | Reason |
|---|---|---|
| 1. Anatomical accuracy | 2 | The wisdom tooth floats in empty space and touches nothing. |
| 2. Material realism | 4 | Scene 1 teeth are decent; the wisdom tooth is orange wax; there is no bone or gum. |
| 3. Lighting and render | 4 | Orange fog opening, grain in the translucent skull, denoise halos, clipped molar in scene 2. |
| 4. Camera and motion | 4 | The raw move is smooth, but `assemble.sh` adds judder, and 3.0 s is a hard cut to a different-looking scene. |
| 5. Composition and layout | 5 | Title and caption are legible; the brand block sits under the Shorts UI; a third of the screen is empty. |
| 6. Hook | 3 | The first 0.5 s is a muddy orange frame with no readable subject. |
| 7. Overall | 3 | Worse than EBS. |

## P0: must fix

1. **The impacted tooth is not impacted (all frames; clearest at f30, f60, f89).**
   - The orange tooth hangs in the ramus region at occlusal height, about 90 px behind the second molar. It never touches the molar.
   - The caption says "옆으로 누워 앞 어금니를 민다". The picture shows the opposite.
   - Fix: put the crown against the distal cervical third of the second molar, below the occlusal plane, with the roots toward the ramus and the tooth sunk in bone.

2. **There is no bone (all frames).**
   - The jaw is a thin ghost shell in scene 1 and a flat grey silhouette in scene 2. Tooth roots hang in air.
   - Without bone, "통째론 안 빠져" has no visible cause, and sectioning has no reason.
   - Fix: a solid semi-opaque mandible with a cutaway window or socket around the third molar, and an alveolar crest and gum line on the lower arch.

3. **Two red teeth, and the wrong one reads as the subject (f8–f80).**
   - The in-arch second molar pulses pink while the wisdom tooth is orange. A viewer cannot tell which is the wisdom tooth.
   - The pulse is irregular: off at f0, full at f8–f16, dim at f24, full at f40–f48, dim at f56, off at f88. It reads as flicker.
   - Fix: one highlight colour for the wisdom tooth only. Show pressure on the molar as a small contact glow at the touch point, one ease in and out.

4. **Scene 2 is a different, cheaper film (f90–f155).**
   - At the cut every other tooth, the skull and the gum vanish. Only one molar, the tooth, the nerve and a grey shape remain.
   - The jaw outline is faceted, with straight polygon edges on the right side (f90, x 980–1080).
   - The second molar is clipped white with no surface detail (f90–f155, left third).
   - Fix: keep the scene 1 assets and lighting, and push in with the same camera instead of swapping scenes.

5. **The cut is not a cut (f112–f155).**
   - A white glowing lens-shaped slab grows down through the tooth from f112 to about f136. There is no bur, no kerf and no debris.
   - It reads as a white disc inserted into the tooth.
   - Fix: a fissure bur or handpiece tip entering from the occlusal side, a narrow dark kerf with a dentin-coloured cut face, a little dust or irrigation spray, then the halves separating by a small gap.

6. **`assemble.sh` adds judder to every version.**
   - The looped stills (`base.png`, `band_bg.png`, `cap_*.png`) default to 25 fps, so the 30 fps render is resampled to 25 and back to 30.
   - Measured on a scratch rebuild of the same graph: every 6th frame is a duplicate (difference 0.1 against about 3.4) and is followed by a double step (about 5.8).
   - The raw frames and `partial_0-4.7s.mp4` do not have this; `final10.mp4` will.
   - Fix: add `-framerate 30` before each `-loop 1` input.

7. **The nerve is a yellow ladder (all frames; f0 zoom, f30).**
   - It is a flat ribbon with straight right-angle sticks up to each root, and the second molar roots pierce it (f30, 520,420).
   - It stops in a hook behind the wisdom tooth (f30, 735,400) and never climbs the ramus to the mandibular foramen. The front end is a cut stub (f0, 215,580).
   - A dark offset copy runs beside it and reads as a misregistered shadow (f90–f155).
   - Fix: a round tube inside a visible canal, curving up the ramus, passing 1–3 mm under the wisdom tooth roots, with thin curved branches or none.

## P1: should fix

8. **Opening exposure (f0–f20).** The skin dissolve makes the frame a low-contrast orange wash; saturation falls by half between f0 and f89. Start on the dark x-ray look of f30, or finish the dissolve within 6 frames.
9. **Black hole at the lower left (f0–f30; f0 at x 0–60, y 440–660).** The shell ends and the background shows through as a black wedge. Reframe or extend the geometry.
10. **Stray grey bar behind the wisdom tooth (f15 at 690,240; f90–f155 running from 700,130 to 440,470).** An unidentified translucent tube crosses behind the tooth to the nerve. Remove it or make it an identifiable structure.
11. **Floating specks near the nerve hook (f30 at 740,375; f110 at 760,425; f155 at 790,440).** Loose geometry fragments. Delete them.
12. **Wisdom tooth model (f90–f155).** The crown is a smooth bag with no cusps or fissures, the roots are two short fingers, and the specular highlight is a faceted polygon (f110, 430,290). Use a real third molar mesh with smooth normals, and enamel and root as separate materials.
13. **Halo around the tooth (f90–f155).** A smeared double outline surrounds it and the upper root tip dissolves into blur (f147, 740,235). Remove the offset shell, raise samples, and denoise with albedo and normal passes.
14. **Grain in the translucent skull and vertebrae (f15–f60, right third).** Visible noise at 64 samples. Raise samples for the transparent layers or drop the vertebrae from the shot.
15. **Second molar pose (f30–f89).** It leans back about 30 degrees with roots sweeping to the nerve, and the whole lower arch leans with it. Set the teeth upright in sockets.
16. **Upper gum (f30, 430–500, 100–170).** A pink sheet with a hard free edge; the lower arch has no gum at all. Model both or neither.
17. **Dead time and the cut at 3.0 s (f86–f112).** The camera stops at f89, hard-cuts at f90, and nothing happens until f112: 0.7 s idle. Start the bur at f92 and carry the camera move through the transition.
18. **Brand block (y 1560–1660 of the full frame).** It sits where the Shorts channel name and description are drawn. The sub-line is about 22 px grey on black and unreadable on a phone. Move the brand above y 1500 or into the band corner.

## P2: polish

19. The band tag ("매복 사랑니", about 24 px) is too small on a phone; make it 34 px or more.
20. The full frame is empty from y 0–290 and y 1700–1920, and the band is 34% of the height. A taller band (about 800 px) would give the CG more area than the refs have.
21. The line "실제 수술 순서 기반 재구성" claims accuracy the picture does not have yet. Hold it until the P0 items are fixed.
22. The wisdom tooth is flat saturated orange with a dark rim at f0 and looks like a 2D sticker. Give it the same enamel shader as the other teeth, with a tint.
23. The layout is the EBS template (title, band, corner tag, brand). Matching it does not beat it.

## Hook compared with the refs

- Ref 1 opens on a full face that dissolves to the open mouth within 1.5 s, and a tumour starts growing by 2 s: a recognisable subject, then an event.
- Ref 2 opens on a skull with bright orange muscle against a dark background: instant contrast.
- Ours opens on an orange haze in which the subject is a small flat orange shape. Nothing changes in the first 1.5 s except a slow push and a fade.
- Fix: open on the dark x-ray look with the tooth already pressed into the molar, and have a pressure pulse or crack line fire by 0.5 s.

## Overall

A viewer who has seen the EBS clips would rate this **worse**.

- The refs are plainly shaded, but they are coherent: one scene, a readable subject, anatomy that matches the caption.
- Ours has the better tooth shading for two seconds (f30–f89), then cuts to a scene that looks unfinished.
- The central claim of the clip, a tooth lying against its neighbour inside bone above a nerve, is not shown at any frame.
