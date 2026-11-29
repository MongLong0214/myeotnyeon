# Sol: replace the AI-sounding SFX with a reference-grade sound design

The owner on surgery draft5 (../astra_surgery_draft5.mp4, 52.65 s, no narration): "효과음들도 레퍼런스 모방해. 지금 너무 AI스러워." The current earshot procedural SFX sound synthetic.

## 1. Analyse the reference audio
- Sources:
  - ../../../anat_kit/refs/ref.webm, ref2.webm and ref3.webm (EBS 명의)
  - youtube.com/shorts/nlFa690wPbU and youtube.com/shorts/pcY9WAneCdw (owner refs; fetch them with yt-dlp)
- Measure the layers (music bed, real recorded SFX, room tone, silence), the music genre, tempo and mood, the SFX density per 10 s, the loudness and dynamics, and how hits sync to cuts.
- Write REF_AUDIO.md, 15 lines or fewer.

## 2. Rebuild the soundtrack
Build it to match the measured references, using REAL RECORDINGS only, with licences that allow commercial use and no attribution traps.
- **Sources:** Freesound CC0 only; Sonniss GDC bundles (royalty-free); Pixabay Sound Effects; Mixkit SFX; the YouTube Audio Library (including its music). See ../../../anat_kit/research/public_assets_survey.md.
- **Licence check:** verify each file's licence on its page and record the URL, licence and file hash in SOURCES_AUDIO.md.
- **Needed:**
  - a real dental high-speed handpiece whine (with load changes when it touches bone)
  - a slow-speed surgical drill
  - an irrigation squirt
  - a suction aspirator gurgle
  - a scalpel on wet tissue (subtle)
  - a tooth crack or crunch (a real crack recording, e.g. a crunchy foley)
  - an elevator scrape on bone
  - forceps metal clicks
  - a needle and suture pull
  - instruments placed on a tray
  - operating-room ambience (monitor beeps far in the background, room tone)
  - a tense music bed in the style the references use (YouTube Audio Library or Pixabay music; no attribution-required tracks unless we credit them in the description)
- **Sync:** match the picture events precisely. Use the event timing from ../astra_surgery/draft5 (episode.json, timing.json, or derive it from the cut and caption times).
- **Mix:** realistic, close-mic'd. Music ducks under the key moments, there is silence before the crack, and the crack is loud. Final level -14 LUFS, true peak ≤ -1.5.

## Output
- surgery_draft5_realsfx.mp4: video stream copied from draft5, new audio, under 25 MB.
- stems/
- SOURCES_AUDIO.md
- 8 lines or fewer appended to REF_AUDIO.md, covering what was matched.

No upload. Keep CPU polite (nice -n 10). Never kill other processes.



## FINAL DIRECTION (owner, latest): "최대한 실제 녹음본 활용해"
- PRIMARY: real recordings for every sound, from the licence-verified sources above (Freesound CC0, Sonniss GDC, Pixabay, Mixkit, YouTube Audio Library). Search widely and choose the most realistic close-mic recordings: real dental handpiece, suction aspirator, real bone or tooth crack foley, metal instruments, OR ambience.
- earshot (installed in the kit venv; anat_kit/layout/sfx_earshot.py) only fills gaps where no usable real recording exists. Mark which ones in SOURCES_AUDIO.md.
- Do NOT use Logic Pro or logic-pro-mcp.
- Match the reference analysis for the layering, density, music bed, silences and sync.
