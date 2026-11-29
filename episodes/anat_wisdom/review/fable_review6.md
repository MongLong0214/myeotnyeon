# anat_wisdom draft14: strict review 6 against EBS 명의 refs

Verdict: **FIX-THEN-FINAL.** Overall stays at 6 (refs = 7). Materials and lighting each gained a point; the tooth asset, the leftover geometry in the socket and the blown whites hold the total down. A final render of this draft would land at about 6.5, not 9.

Method: all 300 frames extracted and viewed as band-crop sheets; native view of f10, 80, 140, 185, 245, 292; per-frame luma difference on all frames. Not checked: audio, phone playback. Resolution, noise and softness were not penalised. Coordinates are band pixels (1080x800); f = frame at 30 fps.

## Builder's admissions, checked
- Molar nudge invisible: confirmed. Only the glow shows (f4–f24).
- Bur spray invisible: confirmed, no debris on any frame of f95–f158.
- Shell in the socket: confirmed, and it is wider than stated. It is visible from f228 to f299, not only f280–f288 (f245 at 330–520, 300–540; f292 at 350–580, 200–480).
- Bracket: about 45 px including caps at f185, so the size is borderline; the position is the problem (P0-3).
- Tooth is a procedural sculpt: confirmed (P0-1).

## Round-5 item status
| Item | Status | Evidence |
|---|---|---|
| P0-1 Bone reads as a board | PARTIAL | Pores and a white cortical top now read as bone. Still a separate box; rim on the top edge only. |
| P0-2 Beige on beige | FIXED | Ivory tooth on grey bone against a dark background. Whites now clip (P1-6). |
| P0-3 Bracket not root to nerve | PARTIAL | White and visible, but still at the kerf base (505,395), not under the roots. |
| P0-4 Socket reads as a stain | PARTIAL | Dark red textured cavity reads as a socket. Shell and shards remain inside it. |
| P1-5 Kerf too wide | FIXED | About 20 px, red-brown (f185). |
| P1-6 Bur and cut | PARTIAL | Bur is now a glassy rod, still parked at the top while the cut line travels alone. No debris. |
| P1-7 Label | PARTIAL | White on black, drawn on top. Glyphs are fused and the pill covers the kerf base. |
| P1-8 Real tooth mesh | NOT | Same sculpt. |
| P1-9 Canal S-bend | NOT | Unchanged (f80 at 330–620, 740–790). |
| P1-10 Molar nudge | NOT | Not visible. |
| P1-11 Ending nerve pulse | FIXED | Nerve pulses f281–f299. |
| P2-12 Ring on root cut face | NOT | Stronger: two white concentric rings (f245 at 520,440). |
| P2-13 Notch under the block | NOT | f10 at 540,660; f185 at 230,790. |
| P2-14 Molar highlights clip | NOT | Worse (P1-6 below). |
| P2-15 Empty bottom of frame | NOT | Unchanged. |

## Scores (refs = 7)
| Axis | Round 5 | Now | Reason |
|---|---|---|---|
| 1. Anatomical accuracy | 6 | 6 | Kerf and socket improved; bracket position, S-bend and cartoon tooth unchanged. |
| 2. Material design | 5 | 6 | Bone and socket now read correctly; shell, rings and glass bur do not. |
| 3. Lighting design | 5 | 6 | Subject separates from the background; teeth are blown out. |
| 4. Camera and motion | 6 | 6 | Fine overall; the move at f205–f207 starts too hard. |
| 5. Composition and layout | 6 | 6 | Unchanged. |
| 6. Hook | 6 | 6 | Glow only; no physical event. |
| 7. Overall | 6 | 6 | Closer to 7 than draft13, not there. |

## P0
1. **Tooth asset (all frames; f80, f185).** Pillow crown with no cusps or fissures, two cone roots, and at f185 the whole tooth is near-white with almost no form. It is the subject of every frame. Fix: a real third molar mesh, enamel and root as separate materials.
2. **Leftover geometry in the socket (f228–f299).** A translucent tooth-shaped shell, plus two cream shards at the left wall (f245 at 330,480; f292 at 320,400). The clip ends on them. Delete both.
3. **Bracket position (f166–f205).** It measures from the kerf base. Root tips are at (700,170) and (690,280), far from the canal, so "뿌리 밑" is not shown. Rotate the tooth so the apices are the nearest point, or move the bracket and change the caption to match.
4. **Jaw is still in pieces (f0–f60; f10).** A dark gap separates the block from the ramus (770–800, 420–560) and the nerve crosses it in open air; the block sits in front of the jaw as a box. Merge it into one mandible, with a cortical rim on all cut edges.

## P1
5. Seam between crown and root halves is visible before the cut (f10 at 625,440–480; f80 at 600,400–470). Hide it until the bur arrives.
6. Whites clip on all teeth (f140, f185). Lower the key about one stop; keep the rim light.
7. Bur: opaque steel, travelling down with the cut, with visible debris (f95–f158).
8. Root cut face shows white rings like a washer (f232–f250). Use flat dentin with a small pulp dot.
9. Label glyphs fuse ("mm" is a blob at f185). Lighter weight, and move the pill left so the kerf base stays visible.
10. Molar nudge must read at the wide shot: 3–4 degrees, or push in sooner (f4–f24).
11. Camera move at f205–f207 goes from 0.2 to 6.6 in two frames. Ease over 6 frames.
12. Canal S-bend under the second molar. Flatten it.

## P2
13. Pink gum slab on the block reads as an eraser (f0–f68). 14. Thin diagonal line across the bone face (f185 from 220,700 to 330,560). 15. Notch under the block. 16. Empty bottom of the full frame.

## What stands between this and 9
- To reach 7 (level with the refs): P0-2, P0-3, P0-4 and P1-5, P1-6, P1-8, P1-9.
- To reach 8: P0-1 (real tooth mesh) and P1-7 (steel bur with debris).
- To reach 9: on top of those, enamel with subsurface depth, a single continuous mandible with cortex and gum, and a physical hook event (P1-10). None of these come from render settings.
