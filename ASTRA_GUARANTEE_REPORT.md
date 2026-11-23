# Operative factory measurement · 23 November 2026

The 9.5 guarantee remains unproven. GPT-6.2 Astra now judges operative cuts. Both original Sonnet trials completed two numbered drafts.

| Edition | Completed measurement | Result |
|---|---|---|
| Shipped surgery v3 | Fable, historical | 7.5/10, four P0s and eleven P1s |
| Same shipped v3 | Independent Astra calibration on the original frame packet and rubric, 306 s | 7.5/10, seven P0s and six P1s |
| First repaired surgery cut | Fable on the complete 690-frame, 30 fps movie | 7.5/10, two P0s and nine P1s |
| Second repaired surgery cut | Fable on the complete 801-frame, 30 fps movie | 7.0/10, one P0 and 21 P1s |
| CT mandible edition | Independent Astra audit, 840 frames at 360 × 640 and 30 fps, 408 s | **8.0/10, one P0 and seven P1s** |
| Rinse repair | Independent Astra audit, 840 frames at 30 fps, 527 s | **8.0/10, three P0s and seven P1s** |
| Closure and crown-label repair | Independent Astra audit, 865 frames at 30 fps, 466 s | **8.0/10, one P0 and eight P1s** |
| Original crown lengthening | Sonnet JSON in 10.64 s with zero fallback rows, 457/457 poses passed, maximum hard overlap 0.104063 mm | [Astra 7.0/10](anat_kit/templates/operative/evidence/crown_lengthening_astra.json), two P0s and four P1s after two drafts, 4h39m46s wall time |
| Simple extraction | Sonnet authored the JSON in 14.52 s with zero fallback rows | 469/469 poses passed still preflight, maximum hard-tissue penetration 0 mm |

The shipped audit flagged the detached cortical slab and its removal, stray geometry, an incorrect enamel leader and unresolved jaw provenance. The first repair still skipped a root delivery and retained stray objects in the lower-right field. The second cut restored both root deliveries and measured a 0.010682 mm maximum engaged bur-to-cortex gap. The adjacent molar still looked unsupported.
The CT edition uses the G21 lower-jaw segmentation from the catalogue linked by TOP20. Its isolated jaw and posterior landmark passed all 39 visibility checks. The complete 840-frame cut passed still preflight. Astra accepted the credit and location evidence. At f665, an opaque irrigation surface obscured the recessed socket. The atlas fit is illustrative. [Rendered jaw](.astra-work/operative/surgery_ct_registered/gates/locate_jaw.jpg)
The rinse repair removed the duplicate fluid surface. All 52 poses showed exposed socket wall and simulated saline. The measured level fell 2.76 mm. Astra downgraded that defect to P1. It found the holder vanishes at f745, the crown dot touches the elevator at f816 and the callout blinks at f406–410.
The next audit cleared both crown-label defects and confirmed the holder stays visible through withdrawal. It flagged the free ends changing length after the holder left. The drill motor also ended before the bur stopped. The next cut shows a single scissor trim and extends the recording to the final bur contact. The swept tooth channel measured at most 0.091 mm penetration and 0.030 mm engaged clearance across 65 native poses. [Closure audit](anat_kit/templates/operative/evidence/surgery_ct_closure_astra.json)
The two second drafts passed decoded audio seam and peak checks at −14.01 and −14.02 LUFS. Against the shipped 7.5 diagnostic reference, Opus rated six of nine axes worse for each second draft. Unmapped findings stopped both loops after draft two. The original crown incision showed a disconnected blade and a flickering tip. Wall time through comparison was 92m57s for crown lengthening and 96m54s for extraction, including renderer queue time.
The library contains 13 registered surgery ranges and eight editable step choices across the two new topics. Sonnet chooses approved tool, target, caption, PMID and thumbnail tuples. The factory supplies the macro cameras, tracked labels, step badges, contact animation, blood, irrigation, suction, CC0 Foley, continuous music and 30 fps loop.
The 1080 × 1920 root-canal final supplied six candidate steps. Its 930 unique frames had a maximum measured overlap of 0.042385 mm. The extracted file-canal step had 165 frames and 5.50 s of synchronized audio.
The next extraction template uses the registered left maxilla. All 88 payoff poses show gingiva, bone and blood. The crown-lengthening template identifies the preoperative view and retrieves a separate collar of gingiva. Its 457 poses measured zero hard-tissue penetration and a maximum engaged blade gap of 0.063 mm. Three incisal landmarks agree within 0.063 pixels at 1080 × 1920 through the comparison.
Changed ranges are cached. Astra now compares new drafts across nine axes. The previous Opus receipts remain available for the original trials. A passing reference and an individually verified default are required for production.
Astra reproduced four archived defects concerning posture separation, claim scope, comparison-note styling and marker contrast. All four block the production visual review. The complete registry passed all 141 checks. [Fixture replay](anat_kit/templates/operative/evidence/registry_fixture_replay.json)

[Rinse audit](anat_kit/templates/operative/evidence/surgery_ct_wash_astra.json) · [CT edition audit](anat_kit/templates/operative/evidence/surgery_ct_registered_astra.json) · [Astra calibration](anat_kit/templates/operative/evidence/surgery_v3_astra.json) · [Historical audit](anat_kit/templates/operative/evidence/surgery_v3_fable.json) · [Sonnet evidence](anat_kit/templates/operative/evidence/sonnet_trials.json) · [Runbook](anat_kit/RUNBOOK.md#operative-shorts)
