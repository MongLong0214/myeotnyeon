# anat_wisdom draft10: strict review 2 against EBS 명의 refs

Verdict: **REDO**, limited to the bone, the wisdom tooth asset and beats 3–4 (5.9–10 s). Keep the single-scene structure and the camera path. It needs another low-res draft, not a final render.

Method: all 300 frames extracted and viewed as band-crop sheets (30 per sheet); native view of f0, 45, 121, 122, 150, 205, 232, 285; per-frame luma difference on all frames; both ref sheets. Not checked: audio, phone playback, the refs in motion. Resolution, noise and softness were not penalised. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Previous P0 status
| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Tooth not impacted | FIXED | Crown sits on the distal cervical third of the second molar, below the occlusal plane (f0–f176). |
| 2 | No bone | PARTIAL | The jaw is one flat grey translucent sheet: no thickness, cortex, socket or alveolar crest. The tooth is not buried in anything. |
| 3 | Two red teeth | FIXED | Only the wisdom tooth is tinted. The contact glow is flawed (P1-8). |
| 4 | Scene 2 a different film | FIXED | One continuous scene, no cut at f90. |
| 5 | The cut is not a cut | PARTIAL | A bur and a groove exist, but there is no kerf depth or debris, and the bur overshoots (P0-2). |
| 6 | `assemble.sh` judder | FIXED | `-framerate 30` on every input; no duplicate frames (minimum difference is non-zero, steps are even). |
| 7 | Nerve is a ladder | PARTIAL | Now a round tube with no sticks, but it crosses the second molar root and a separate ghost ribbon runs beside it (P1-9). |

## Scores (refs = 7)
| Axis | Score | Reason |
|---|---|---|
| 1. Anatomical accuracy | 4 | Contact is right; no bone, bur goes through to the nerve, root removal is impossible. |
| 2. Material design | 4 | Wisdom tooth is flesh-coloured wax, bone is a grey film, the "socket" is a faceted ghost. |
| 3. Lighting design | 4 | Flat frontal light, molars clipped to blank white, no rim or depth separation. |
| 4. Camera and motion | 5 | Smooth and continuous; one-frame glitch at f122; root piece spins like a wing. |
| 5. Composition and layout | 5 | Taller band helps; subject is off-centre and small; bottom 22% of the frame is empty. |
| 6. Hook | 4 | A readable still, but nothing happens before f10 and then only a 40 px glow. |
| 7. Overall | 4 | Coherent now, still below the refs (7). Goal is 9. |

## P0
1. **A ghost copy of the whole tooth stays in the jaw after extraction (f190–f299; f205 at 500,470; f285 at 580,250).** It is a faceted, polygonal translucent tooth, so the end state reads as "tooth still there, broken". Fix: delete the ghost; show an empty dark socket cut into solid bone.
2. **The bur passes through the tooth and out the bottom, onto the nerve (f139–f159; tip at 520,650 on f150).** This shows the injury the last beat warns about. Fix: stop the tip at about two thirds of the crown depth; finish the split with a crack line and a small gap.
3. **One-frame material pop at f122 (700,430).** The root half turns transparent for a single frame, then returns solid at f123. Fix the visibility or alpha keyframe swap; re-check the luma difference (0.63 at f121–f122 against 0.3 around it).
4. **Still no bone (all frames).** Roots of every tooth are fully visible in a flat sheet; the wisdom tooth lies on top of it with no gum or bone over it, so "통째론 안 빠져" has no visible cause. Fix: a solid semi-opaque mandible body with thickness and a cortical edge, a cutaway window around the third molar, an alveolar crest and gum that covers the tooth.
5. **Root removal is physically wrong (f220–f250).** The root piece rotates about 90 degrees in place inside the "bone" and exits as a three-pronged wing (f232 at 560,330). Fix: slide the roots forward into the space the crown left, then lift along the same path, with under 20 degrees of rotation.
6. **The nerve beat does not land (f246–f299).** The gap marker is a white tick about 20 px tall (f285 at 570,405) between a ghost and the nerve, with no dimension line or label, and no nerve pulse is visible in the stills. The second molar fills the left 40% of the frame. Fix: frame only the roots and the nerve, draw a bracket with "1~2 mm", and pulse the nerve brightness at least twice.

## P1
7. **Wisdom tooth asset (f0–f176).** The crown is a smooth lump with no cusps or fissures; the detached crown is a rounded cube (f205 at 580,240); the roots are three blunt fingers. Colour is skin-peach and reads as flesh. Fix: a real third molar mesh, the same enamel shader as the other teeth, and an amber rim or emission tint only.
8. **Contact glow (f0–f44; 540,490).** A grey disc sits at the contact on f0–f8 and f40–f43, turns into an orange blob on f10–f36, then vanishes in one frame at f43–f44 (difference 0.53 against 0.42). Fix: no disc at rest; one eased amber glow on the molar surface, 12 frames up and 12 down.
9. **Nerve and canal (all frames).** The distal root tip of the second molar overlaps the nerve (f285 at 430,520), with a white bead on it (f0 at 545,545). A translucent ribbon leaves the nerve and runs up the ramus to a cut V-notch (f0 at 890,340), reading as a second, misregistered canal. Fix: route the nerve below the molar apices, delete the bead, make the canal a sheath around the nerve up to the foramen.
10. **Second molar pose (all frames).** It leans back about 20 degrees with roots swept toward the nerve. Set it upright.
11. **Clipped whites (f90–f299, left third).** The first and second molar crowns are blank white with no surface form. This is exposure, not resolution: lower the key about one stop and add a rim light from behind the ramus.
12. **Jaw has no context (f0).** No upper teeth, skull or face; the grey sheet with a black void at the upper left (0–450, 0–250) does not read as a jaw. Ref 1 opens on a face and ref 2 on a skull. Fix: start half a second wider with a skull silhouette, then push in.
13. **Sectioning has no physical trace (f100–f160).** No dust, no irrigation spray, no dark kerf; the groove is a faint line (f150 at 590,440). Add a 6–8 px dark kerf with a dentin-coloured face and a short particle burst.
14. **Hook (f0–f45).** Total change in the first 1.5 s is a slow push and a small glow. Fix: at f3–f12 have the wisdom tooth visibly nudge the molar (1–2 degrees of molar tilt plus the glow), and time the thump to it.

## P2
15. Full frame y 1500–1920 is empty and the brand line (about 36 px grey at y 1465) is weak. Move the band down about 60 px or enlarge the caption to fill the space.
16. The wisdom tooth is at x 520–780 at f0 and never reaches centre. Centre it by f60.
17. The crown leaves the top of the band at f216 with heavy blur. Hold it in frame for 6 more frames so the "머리 먼저" beat is seen.
18. Jaw colour is drab olive-grey; the refs use warm bone and saturated tissue. Shift bone to warm ivory at 35–45% opacity.
19. Tag changes at f90, f177 and f246 are hard swaps. Acceptable, but a 3-frame fade would be cleaner.
