# Sol brief: the wisdom-tooth main episode (사랑니 본편)

The owner wants a real episode, not the 10-second clip, which was rejected as too short.

## Format and base
- 9:16, 30–36 s, Korean, Sohee narration (Qwen3-TTS).
- Build it the same way as the neck short. Worked example: ../anat_neck_v3: episode.json, build script, gates, description.txt, REFERENCES.txt.
- Visual base: this folder's best build, draft34 (Fable 9/10), and its scene. Reuse those assets and shots. Don't author new anatomy unless it is unavoidable.

## Content
- Hook: a person (the Astra human, anat_kit/astra_human) touching the jaw or wincing for 2 s.
- Then inside the jaw: the third molar's position behind the second molar, impaction angle types, the nerve canal nearby, and what can happen (pericoronitis, a cavity on the second molar). Finish with a question ending.
- Use only claims a cited source actually showed, under the condition it studied. Hedge in the narration verbs.
- No long-term or causal chain unless sourced. No magnitude graphics the source doesn't give.
- On-screen disclaimer tags are banned: no "(도해)", "추정" or "모델" chips.
- Each claim → source (PMID/DOI verified on PubMed) goes in SOURCES.md. Citations go in plain text in REFERENCES.txt.
- Owner rules: no in-video credit (attribution goes in description.txt only). The opening person shot is 2 s. Something changes on screen every 2 s. Narration runs at 6.2–6.6 syllables/s with pauses of 0.2 s or less. No blanket "not everyone" disclaimers.

## Rights
- The existing build used Z-Anatomy-derived parts. The owner is handling that rights question personally.
- Prefer DBCLS BodyParts3D (CC BY 4.0) parts where they exist, from the anat_kit asset pack (it has a mandible, gingiva and lower teeth).
- Record exactly which assets come from which source in SOURCES.md. This episode will NOT be uploaded until the owner clears rights.

## Process
- Low-res drafts only (`--draft`); run Blender under `nice -n 15`, one process at a time. Another high-quality render and a factory job share this machine.
- Never kill processes you didn't start.
- Loop: build the draft → run the kit gates → fix → repeat. At most 5 drafts.
- Output main_draftN.mp4 and sheet_main_draftN.png.
- Do NOT render high quality, do NOT upload, and do NOT touch YouTube.
- Write SOL_MAIN_REPORT.md, 25 lines or fewer, with: final draft path, length, gate results, claims and their sources, the assets used and their sources, and anything not done.
