# anat_wisdom draft11: strict review 3 against EBS 명의 refs

Verdict: **REDO** of the cutaway window and beats 2–4 (3–10 s). The opening (f0–f60) is the first part that can be kept. No net gain over draft10: overall stays at 4.

Method: all 300 frames extracted and viewed as band-crop sheets; native view of f0, 75, 134, 135, 200, 290; per-frame luma difference on all frames; ref sheets from round 2. Not checked: audio, phone playback. Resolution, noise and softness were not penalised. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Round-2 item status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Ghost tooth left in jaw | FIXED | Ghost is gone. Its replacement is a new defect (P0-3 below). |
| P0-2 Bur exits onto the nerve | FIXED | Tip stops inside the tooth (f117–f159). |
| P0-3 One-frame pop at f122 | NOT | Now three pops: f135, f138, f149 (difference 1.75 against 0.4). |
| P0-4 No bone | PARTIAL | Mandible outline with ramus and a cutaway exist, but the bone is still a flat grainy film and the window is a glass bubble. |
| P0-5 Root removal wrong | NOT | The roots are never removed on screen; they vanish at f149–f150. |
| P0-6 Nerve beat does not land | PARTIAL | Closer framing and a bracket, but the bracket is white on cream with no label, and no pulse is visible. |
| P1-7 Wisdom tooth asset | PARTIAL | Colour now matches enamel; crown is still a lump, roots are two cones (f75). |
| P1-8 Contact glow | PARTIAL | No grey disc; the tint now covers the whole window (f10–f20), not the contact point. |
| P1-9 Nerve and canal | NOT | Nerve in the window is a detached dash; ribbon with V-notch still there (f0 at 790,440). |
| P1-10 Second molar pose | PARTIAL | Arch reads upright at f0; second molar still leans back at f75. |
| P1-11 Clipped whites | NOT | Molars blank white f60–f245; window rim also blown (f134 at 480,620). |
| P1-12 Jaw has no context | FIXED | f0 shows the half mandible with ramus and coronoid notch. |
| P1-13 No trace of sectioning | PARTIAL | A kerf exists but it is a nerve-yellow slab; no debris or spray. |
| P1-14 Hook | PARTIAL | Wider start and a tint by f10; still no physical event. |

## Scores (refs = 7)
| Axis | Round 2 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 4 | 4 | Jaw shape and bur depth improved; roots vanish, nerve is broken at the window, socket is unreadable. |
| 2. Material design | 4 | 3 | Glass-bubble window, crumpled brown-pink socket, yellow kerf, grainy bone. |
| 3. Lighting design | 4 | 3 | More clipping than before; the last two seconds are a cream wash with no contrast. |
| 4. Camera and motion | 5 | 4 | Three flash frames; nothing moves in f222–f299 except the push-in. |
| 5. Composition and layout | 5 | 5 | Subject is now centred; the end frame is abstract. |
| 6. Hook | 4 | 5 | f0 is a readable jaw with a highlighted window. |
| 7. Overall | 4 | 4 | Opening better, second half worse. |

## P0
1. **Flash frames at f135, f138 and f149 (630,430).** The root half disappears for single frames and the socket shows through, then returns. It reads as a strobe. Fix: the hide keyframe on the root half is firing early; key visibility once, at the frame the piece leaves.
2. **The roots are never extracted (f150–f299).** After f150 the root half is simply gone. Only the crown lifts (f200–f222). The caption "머리 먼저, 뿌리는 나중에" (f177–f245) plays over an empty socket. Fix: keep the root half in place until the crown has left, then slide it forward and lift it out over f222–f245.
3. **The socket is unreadable (f150–f299; f290 at 520,250).** It is a jagged pink blob with a crumpled brown shape on its left and hard polygon edges. A viewer cannot tell it is an empty tooth socket. Fix: boolean the tooth's own shape out of solid bone, with a dark red-brown interior, smooth normals and a visible rim.
4. **The cutaway is a glass bubble (f0–f299; f75 at 640,330).** A thick translucent dome with a white rim sits on the jaw; the tooth looks sealed in a capsule and the bur passes through its wall (f100–f160). Fix: a flat section cut through the bone showing cortex and trabecular fill, or bone fading to 30% opacity over the tooth. No lens.
5. **The nerve is broken at the window (f0–f299; f75 at 640,570).** Inside the window it is a separate straight yellow dash. It does not line up with the nerve outside, which enters on the right at (880,575) and on the left at (430,640). Two grey ovals float beside it (575,625 and 835,470). Fix: one continuous tube through the window; delete the ovals.
6. **The nerve beat still does not show 1–2 mm (f246–f299).** The bracket is black for one frame (f248), then white on cream (f290 at 580,420), about 60 px, with no number. Root tips are absent, so the gap is measured to nothing. No pulse is visible. Fix: do this beat with the roots still in place, before extraction or as a ghost outline; dark bracket with "1~2 mm"; two brightness pulses.

## P1
7. **Kerf is nerve-coloured (f117–f148; f134 at 610,420).** A flat yellow slab reads as a second nerve. Use a dark kerf with a dentin face, and add debris.
8. **Clipped whites (f60–f245).** Second molar and the window rim have no surface form. Lower the key by about one stop.
9. **Last two seconds are a low-contrast wash (f255–f299).** Cream bone, cream rim, pale yellow nerve, white bracket. Darken the bone around the socket and saturate the nerve.
10. **Dead motion (f222–f299).** 2.6 s with only a push-in. Fix by item 2 and the pulses in item 6.
11. **Contact glow tints the whole window (f10–f20).** Limit it to the contact point on the second molar, with a visible 1–2 degree nudge.
12. **Bone material (all frames).** Uniform grainy khaki film with no cortex line; tooth roots of the whole arch still show through it. Give it thickness, a brighter cortical edge and 40–50% opacity.
13. **Wisdom tooth crown (f60–f117).** Still no cusps or fissures.

## P2
14. Nerve under the premolars wiggles in steps (f0 at 300–520, 600–640). Smooth the path.
15. Canal ribbon with V-notch behind the window (f0 at 790,440; f75 at 930,360). Delete it.
16. Bottom of the full frame (y 1500–1920) is still empty.
