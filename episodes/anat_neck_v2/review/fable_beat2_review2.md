# anat_neck_v2 beat 2 (f270-f525): segment re-review

Verdict: **Close, one more pass. Segment score 8.5 (refs = 7); target 9.** The content is now right: the head barely nods, the curve stays lordotic, and three upper levels carry marks with a dashed neutral reference. What is left is legibility: the marks are pale and sit on the jaw, and the change they show is small on screen.

Method: the 256 raw frames as of 08:32 (270x220 RGBA) composited on a dark background; every sixth frame on a labelled sheet; f350, f380, f440, f500 enlarged 4x; per-frame luma difference on all frames. No captions, overlays or audio. At this size line work is only a few pixels wide, so legibility findings remain provisional. Coordinates are in the 4x enlargement (1080x880).

## Previous issues
| Item | Status | Evidence |
|---|---|---|
| 1 Jaw opens | FIXED | The mandible keeps the same relation to the skull at f380 and f440. The teeth sit slightly apart in both, which is the model's rest pose, not a new opening. |
| 2 Marks read as spikes | PARTIAL | They are now pale wedges that start at the front of each disc (f380 at 440-620, 300-470). Better, but they still read as three pale pins pointing at the jaw more than as angles. |
| 3 Neutral reference invisible | PARTIAL | Dashed lines are visible above each wedge in the texting posture (f440 at 1460-1560 of the pair view, i.e. 380-480, 320-440). The gap between dash and wedge is about 10 px at this enlargement, which is honest for 3-7 degrees but easy to miss. |
| 4 Change not isolated | FIXED | The camera pushes in on the upper neck from f354; the skull's lower half and C1-C6 fill the frame. |
| 5 Caption over a moving skeleton | FIXED | Unbend runs f303-f322, then a neutral hold. |
| 6 Colour clash | PARTIAL | No longer amber. The cyan is so pale it reads as white, and it lies on the cream mandible. |

## Checks asked for
- **Lordotic, no reversal, no deformity:** PASS. Curve line convex forward throughout; lower levels do not move; head nod is small.
- **Joins:** smooth. No single-frame step. The unbend from the 60-degree pose is brisk (frame difference rises from 1.4 at f302 to 7.5 at f310), which is a fast move, not a pop. The pull-out into the disc beat starts around f500 and the marks are gone by f510.
- **Misleading:** nothing implies a lasting change inside this segment.

## Still open, in order
1. **Marks overlap the mandible** (f354-f504; f380 at 520-620, 300-450; f440 similar). The wedge tips lie on the jaw, pale on cream. Shorten them further so they end in the dark gap between spine and jaw, or place them on the cut face of the vertebral bodies.
2. **Colour and weight.** Use a saturated cyan and a slightly thicker line so the marks hold against bone at phone size. Keep the dashes white.
3. **The change is small on screen.** Options that stay truthful: push in further during f385-f420 so the three discs fill more of the frame; fill the sliver between the dashed line and the new line with a bright colour as it opens, so the eye sees a wedge growing; hold 10 more frames after f420.
4. **Wedges are already wedge-shaped at neutral** (f360-f384). A viewer may read the wedge itself as the abnormal thing. Show only the dashed neutral line and a coincident solid line until f385, and let the fill appear as the solid line moves away.
5. **Unbend speed at f303-f322.** Ease the start by 4-6 frames if the beat has room.
6. Which three levels are marked cannot be told from the picture alone; the caption carries that. Fine if the caption says "일부 마디".

## Not checked
Captions, narration and audio; beats after f525; the cited paper.
