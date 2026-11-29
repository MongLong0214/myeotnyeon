# Astra render plan · 기관절개술

Build one registered adult neck set with intact, retracted, open and cannulated states. Use a separate section mask for the explainer view and keep the same flange and ring landmarks between camera angles. Favor fitted shape keys, mesh moisture and subtle surface shading for the tissue motion. The master is **1080 × 1920, 30 fps, 630 frames, 21.000 s**. Frame ranges below are end-exclusive. [Episode and cue clock](episode.json) · [Asset paths and rights](ASSETS.md)

Plan 540 × 960 drafts at 8–12 Cycles samples, and full-size plates at 24 adaptive samples with OpenImageDenoise. The wisdom master averaged **9.0 s/frame** at 24 spp on the local machine. The ranges below are planning estimates for one Cycles Metal process after the current HQ job, with allowance for wet close-ups, moving steel and cuff transmission. [Wisdom render timings](../anat_wisdom/ASTRA_SURGERY_REPORT.md#final-surgery-master)

| Shot | Frames | Complexity and build | Draft min | Final min |
| --- | ---: | --- | ---: | ---: |
| S01 · Hook | 0–45 | High. Register external stoma and oblique section together. Keep the tip and cuff legible with a continuous camera and tracer shared with S09. | 1.9–3.0 | 6.8–11.2 |
| S02 · Incision | 45–117 | Medium. Match to intact skin. Use a keyed blade pass and a shallow opening with a thin edge highlight. | 2.4–3.8 | 8.4–14.4 |
| S03 · Superficial layers | 117–195 | High. Fit retractor contact and deform skin, fat and platysma as distinct layers. Rack focus to the strap fibers. | 3.4–5.5 | 11.7–20.8 |
| S04 · Strap muscles | 195–267 | High. Key paired muscle edges and keep the texture aligned as the midline opens. Project the tracked muscle label. | 2.9–4.8 | 10.8–18.0 |
| S05 · Tracheal exposure | 267–360 | Medium. Animate the thyroid isthmus upward in one piece and uncover the registered rings from above. | 3.4–5.9 | 12.4–21.7 |
| S06 · Airway opening | 360–489 | High. Open the fitted inter-ring mesh, preserve the posterior wall and match to the oblique section with a readable dark lumen. | 5.8–9.7 | 21.5–36.5 |
| S07 · Tube placement | 489–552 | High. Animate the curved tube in the fitted entry path. Use separate obturator, cannula, cuff and connector states, with one matched cut for the exchange. | 3.1–5.2 | 10.5–18.9 |
| S08 · Confirmation | 552–606 | Medium. Composite the authored CO₂ trace after connection, then pull back to show the seated flange and tensioned tie. | 1.6–2.7 | 5.4–9.9 |
| S09 · Return | 606–630 | Medium. Match from the final neck view into the opening-angle section. Briefly label the bypass, then continue the camera, tracer and held caption over the loop. | 1.0–1.6 | 3.6–6.0 |

Budget **14–20 artist hours** for the registered neck, device, pose and shot builds, recording and edit. Budget **26–42 minutes** for draft plates, **91–158 minutes** for final plates and **10–20 minutes** for compositing, audio, encoding and playback review. The wall-clock estimates exclude time waiting for the HQ machine. Once Astra has the machine, time representative frames from S01, S03, S06 and S07 before committing to the full batch.

Composite Korean operative captions at 30 fps on the clean plates. At phone size, check the slit and lumen in S06, continuity from the exterior connector to the distal tip in S07, and the first/last second in repeated playback. Extract **f27 at 0.900 s** for the thumbnail. Use the ivory tube, intact neck contour and clean side section with the two-line hook and no visible free blood. [Caption layout](../../anat_kit/layout/operative_captions.py) · [Clinical sources](SOURCES.md)
