# Astra: produce Body Inside episode #1 of 5, "신경치료 + 뿌리 끝 고름". Draft first.

Read first:
- PREPRO_REPORT.md
- REF_SHOTLIST.md (reference youtube.com/shorts/14z8m0lnUog: 238M views, no narration)
- episode.json
- SOURCES.md
- ASSETS.md
- ASTRA_RENDER_PLAN.md
- ../anat_wisdom/ASTRA_SURGERY_REPORT.md: the surgery-episode learnings, which all carry over.

## Binding rules (owner and CEO)
- **Sound:** no narration. Korean captions use the operative caption style already in anat_kit (step badges, tracked leaders). SFX are real recordings first (licence-verified, as in ../anat_wisdom/sfx_real/LICENCE_AUDIT.md), with earshot only to fill gaps. The BGM is continuous, never cut, and ducks by at most 6 dB.
- **Picture:** 30 fps from the start, including sims and animation. 1080x1920 final. Photoreal: wet tissue, real instrument contact, and no instrument penetration (penetration gate ≤ 0.2 mm).
- **Structure (shorts design):**
  - frame 0 is the shock: the black cavity and the abscess at the root tip;
  - captions chain mini-hooks;
  - breathless edit, no dead time;
  - the end loops into the start;
  - no comment-bait;
  - captions state facts only, scoped to "one example", and say which time is compressed;
  - no on-screen disclaimer chips.
- **Thumbnail:** plan one impactful, mostly no-blood frame. For example, the file in the canal of the cutaway tooth, or the dark abscess at the root tip.
- **Assets:** use every applicable asset from the public assets survey, plus the DBCLS teeth and jaw. Record each one in SOURCES.md.

## Process
- Produce a low-res draft first: 540x960, low samples plus denoise, 30 fps. Output rootcanal_draft1.mp4 and sheet_draft1.png.
- Run Blender under `nice -n 10`, one process at a time. Never kill processes you didn't start.
- Do not upload.
- Write PROD_REPORT.md in 12 lines or fewer.
