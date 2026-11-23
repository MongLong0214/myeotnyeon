# Neck short v3 upload master

- Master `/Users/isaac/projects/verdict-kr/work/episodes/anat_neck_v3/final_hq_v3.mp4` · 1080×1920 · 30 fps · 924 frames · 30.8 s.
- SHA256 `11ee8d4637cc1158a4f762615fee9406c67d44fb6b085bdff8b6509a3d992f84`.
- Render time 68.4 minutes excluding queue waits, including 1.5 minutes of repeated work and the f475 repair. Fresh batches of at most 150 frames at 100%, 64 spp and 128 spp for partial transparency.
- Loudness −13.92 LUFS and −3.01 dBTP by FFmpeg loudnorm. The AAC stream hash matches draft4.
- Sheet `/Users/isaac/projects/verdict-kr/work/episodes/anat_neck_v3/crops_final/v3_sheet.png` compares f3, f150, f400, f600, f800 and f920. Only image quality differs in these pairs.
- Restored the approved camera and label settings from draft4. The higher-quality H.264 encode cleared the initial freeze flag.

## Non-draft gates

- Video ok · fps, freeze, highlight, noise, hook, safe_area, events, clip, black, credits.
- Video fail · flash at f710, where the lower vertebrae disappear in both draft4 and HQ.
- Episode checks ok · subject_size, frame_cadence, text_size, leaders_cross, rigid_bend, visibility_windows, establishing_person, human_reads_as_human, opening_event, labels_clear_of_anchors, audio_balance.
- Episode checks ok · layout_uses_height, plumb_projected, plumb_drawn, labels_clear_of_dots, audio_beat_balance, no_kg_on_screen, cord_clipped, labels_anchored, label_beat_alignment, audio_fit, caption_truth.
- Episode checks fail · dead_time flagged 18 overlapping windows with low measured motion in the split screen.
- Other gates ok · provenance, facts, defects_meta, penetration, audio, narration, description, credit_ui.
- `human_reads_as_human` measured 11.08–11.10 cm against the episode-only 11.0 cm floor. The ruling is logged in `anat_kit/LOG.md`.
- Pending · upload clearance depends on the two failed motion gates. External Fable review was omitted under the no-upload instruction.

## v3b
- `final_hq_v3b.mp4` SHA256 `17d9a220e1cc9d2ef36ca9f7122e7df1aba6bfa37679335f2b745a5cff22d609` · 1080×1920, 30 fps, 924 frames.
- Passed all non-draft gates (11 video, 23 episode, 8 other). `flash` found 0 spikes and `dead_time` found 0 windows.
- Fixed the f710 visibility key and added matching split-screen drift. Re-rendered f301–713 and f761–818 at `--final`; the second range cleared the pre-existing payoff window.
- AAC matches draft4 bit-for-bit. `crops_final/v3b_fix.png` shows f700–720 plus f380 and f641. No upload.

## v3c

`final_hq_v3c.mp4` SHA-256 `19b053d323c521337c7fcfd415e84e0b4eb7c66b22f219dcf3a49cab6f6c71f7`. All 42 local non-draft checks passed (11 video, 23 episode, 8 other), including the caption-truth fixture. Reused the HQ frames and verified bit-identical AAC against v3b and draft4. `crops_final/v3c.png` shows f380 and f641. External Fable review was skipped under the no-upload instruction.

## v3d
- v3c showed cervical anatomy under the chin at f0–f59 and a skull edge at f60. Re-rendered f0–f60 at `--final` in two fresh `nice -n 15` batches with all anatomy hidden.
- Prior gates measured person presence and base UI safe area. New gates compare every opaque frame against a person-only render and check the drawn split-label boxes. The v3c fixture fails. The overlay-only repair centers the labels at x=270 and x=810 with ≤0.5 px error.
- All 44 local non-draft checks passed. Both exports copy v3c’s AAC bit-for-bit. `preview_v3d.mp4` is 2.77 MB and `crops_final/v3d.png` shows the eight requested frames. Master SHA-256 `b1a604d679e15fff2bf614ea6d3aeff348ef47976f944632a875988b1a596b50`. No upload.
