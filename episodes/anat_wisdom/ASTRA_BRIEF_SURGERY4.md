# Astra: surgery pass 5. Reference-grade captions, plus fix instrument-through-tooth clipping

Base: astra_surgery/draft4 and astra_surgery_draft4.mp4 (52.65 s). The owner liked the content. Two fixes are needed.

## 1. Clipping bug (owner: "칼날, 집게 등이 이빨을 통과하는 버그")
Instruments pass through the tooth when gripping, sectioning and elevating: the elevator blade, forceps beaks and bur.
- Audit EVERY frame where an instrument is near a tooth or bone fragment. Compute the mesh penetration depth per frame between each instrument and each tooth, root, bone or crown piece, using a BVH overlap check.
- Fix the animation so the instruments contact and never penetrate:
  - The forceps beaks close on the surface and the piece moves with them.
  - The elevator sits in the groove and levers against bone.
  - The bur cuts only where a groove is actually being cut (a boolean or displacement groove that grows with the bur).
- Add the per-frame penetration measurement as a gate (extend anat_kit/gates/penetration_gate.py if applicable). The threshold is 0.2 mm, except for the bur inside its own cut groove.
- Report the frames found and fixed.

## 2. Captions at the level of the references
The current captions are a plain lower band. Raise them to the level of the reference shorts. Study them frame by frame:
- anat_kit/refs/ref.webm, ref2.webm and ref3.webm, plus their sheets (EBS 명의).
- The owner's references youtube.com/shorts/nlFa690wPbU and youtube.com/shorts/pcY9WAneCdw. Fetch them with yt-dlp if possible.

Measure and match: font weight, size relative to frame width, stroke and shadow, box or no box, position, line breaks, keyword colour, and the entry and exit animation (pop or scale-in, word-by-word or line timing). Also how they label anatomy on screen: leader lines, callouts, step numbers.

Then design our caption system to be at least that polished:
- Bold Korean typography with a clean stroke or shadow, readable on a phone, with the keyword emphasised.
- Animated entry synced to the event on screen.
- On-screen callouts that point at the structure being operated on, e.g. "신경관" with a leader line to the canal, or "치관/치근".
- Step numbering that feels designed, not plain text.
- Safe area respected. No disclaimer tags.

Implement it as a reusable kit caption style, so later episodes get it too.

## Output
- astra_surgery_draft5.mp4: 540x960 low samples, under 25 MB, length about 52 s.
- caption_ref_analysis.md, 15 lines or fewer, covering the measured reference specs.
- penetration_report.json.
- 8 lines or fewer appended to ASTRA_SURGERY_REPORT.md.
- Rules: nice -n 15, one Blender process at a time, never kill other processes, no upload.
