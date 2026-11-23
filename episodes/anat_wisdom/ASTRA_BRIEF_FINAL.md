# Astra: FULL-QUALITY final render of the surgery episode (owner: "풀렌더 뽑고 12시에 예약")

Hard deadline: final file verified by 11:15 KST today (it is about 07:45 now). Publishing is at 12:00.
Picture: astra_surgery/draft5 (surgery_draft5.blend), the approved cut (52.65 s). Audio: take the AAC stream exactly from sfx_real/surgery_draft5_realsfx.mp4 (owner-approved real-recording mix). Captions and callouts as in draft5.

1. **Estimate first.** Render 3 representative frames (fluid-heavy, macro tissue, gauze end) at 1080x1920 with the kit `--final-fast` look (Cycles, about 24–32 spp plus OIDN, motion blur on for the bur). From that, pick the highest quality that finishes by 11:00, including assembly. The preference order is:
   - 30 fps at 32 spp
   - 30 fps at 24 spp
   - 20 fps (the draft rate) at 32 spp
   - 20 fps at 24 spp

   If you go to 30 fps, the timing and the audio must stay frame-accurate. Re-bake or interpolate the sims only if that is safe. If it is not, stay at 20 fps.
2. Render in fresh Blender processes of ≤150 frames each, under `nice -n 5` (this job has priority now). Use one process at a time unless the measured throughput is better with two.
3. Composite the captions and callouts at 1080 width (scale the draft5 caption layout exactly). Mux the approved audio with `-c:a copy`.
4. **Checks:**
   - decode the full file; no black or frozen frames; no noise or fireflies
   - the penetration gate still passes
   - the captions stay inside the safe area and are readable at 1080 width
   - loudness is unchanged
   - extract 9 frames into final_sheet.png
5. Write description.txt for upload:
   - title: "사랑니 뽑을 때 실제로 일어나는 일"
   - plain-text sources: StatPearls PMIDs, the asset credits required by their licences (from SOURCES.md and SOURCES_AUDIO.md), the BodyParts3D CC BY line if DBCLS parts are used, and the Z-Anatomy credit (CC BY-SA 4.0) for the inherited parts
   - no internal markup
   - run anat_kit/gates/description_gate.py if it applies

## Output
- final_surgery.mp4 (1080x1920)
- preview_surgery.mp4 under 25 MB
- final_sheet.png
- 8 lines or fewer appended to ASTRA_SURGERY_REPORT.md: SHA256, fps, spp, render minutes, checks

Do not upload. Never kill other processes.
