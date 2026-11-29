# STUCK — 역류성식도염 draft movie (2026-11-29, stopped after ~5 min of work: blocked at step 1)

## What I produced

No movie. Nothing was rendered, so there is no draft to judge with `approved_bar.py judge MOVIE`.

Local artefacts (untracked, all under `.astra-work/`; nothing uploaded, pushed or changed outside this checkout):

- `.astra-work/kit-deps/` — jsonschema 4.26.0 installed per RUNBOOK (`uv pip install --target`). `import jsonschema` failed in the production venv before that.
- `.astra-work/reflux-solo1/` — `solo.py wisdom` run on the topic. `trial.json` has status "Sonnet blocked: …", elapsed 21.98 s. `sonnet01.json` holds Sonnet's reply. The folder holds only the copied template sidecars; there are no renders.
- `.astra-work/reflux-solo2/` — the same with `neck_v3`. `trial.json` status "Sonnet blocked: …", elapsed 29.12 s.
- `.astra-work/solo1.out` — stdout of the first run (empty).

No gate, limit, test or threshold was edited. `git status` shows only `?? .astra-work/` (it is not in .gitignore; I left .gitignore alone).

## Blocking point 1: the factory has no template for this topic

Commands, run from the checkout root with `PY=/Users/isaac/projects/verdict-kr/work/.venv/bin/python`, `PYTHONPATH=$PWD/.astra-work/kit-deps`, `ANAT_KIT=$PWD/anat_kit`, `ANAT_FRAME_CACHE=$PWD/.astra-work/frame-cache`:

```
nice -n 15 $PY $ANAT_KIT/solo.py wisdom  $PWD/.astra-work/reflux-solo1 '역류성식도염: 식도에서는 무슨 일이 일어날까?'
nice -n 15 $PY $ANAT_KIT/solo.py neck_v3 $PWD/.astra-work/reflux-solo2 '역류성식도염: 식도에서는 무슨 일이 일어날까?'
```

Both stop before preflight, with no render. The error is Sonnet's own `status: "blocked"` in `sonnet01.json` and `trial.json["status"]`. Translated from the Korean:

- wisdom: the frozen shots are the face in jaw.blend, the lower dentition and the gum behind the second molar. Claims C0–C5 and their sources (NHS wisdom-tooth removal, DBCLS lower jaw) are all about wisdom-tooth position. No oesophagus, stomach or lower oesophageal sphincter is on screen or sourced. Writing reflux sentences on these shots would make captions contradict the visible evidence. Fixing it needs "a scene with oesophagus geometry plus reflux sources and a claim table, newly approved".
- neck_v3: every shot is a cervical-spine scene (neck.blend). The only sources are N (BodyParts3D structure identification), L (Hansraj 2014, head-flexion load model) and X (Trior Simonovich 2025, texting radiographs). No oesophagus, gastric acid, LES or mucosal-inflammation shot or source exists.

This is enforced in code and not only by Sonnet's judgement:

- `anat_kit/solo.py:332` — `parser.add_argument("template", choices=NAMES)`, and `anat_kit/episode_template.py:20` — `NAMES = ("neck_v3", "wisdom")`.
- `anat_kit/episode_template.py:50` — `raise ValueError("new episodes require a registered neck_v3 or wisdom template")`.
- `anat_kit/episode_template.py:57` — `frozen_view(ep) != frozen_view(base)` raises "shot, study condition, geometry or evidence differs from the template". Only title, beat captions, narration text and callout text/dx/dy are authorable.
- `anat_kit/episode_template.py:84` — SOURCES.md, REFERENCES.txt, ABOUT_BLOCK.txt and assets.json must be byte-identical to the template's ("unreviewed template source or attribution"). A reflux claim table cannot be added from an episode folder.
- RUNBOOK line 21 says the same: "A different mechanism needs its own supported claims and verified shots before it enters the catalog."

The other templates do not help either. `templates/body/library.json` has one case, `skin_incision` (closed choices, scalpel_15 and tissue_forceps_adson). `templates/restorative` "only re-captions the cavity" (RUNBOOK line 140). The `operative` cases are tooth and surgery cases. None has oesophagus geometry.

I did not hand-write reflux captions over the molar or neck shots. That would be a mislabelled movie, and the preflight Opus clinical grader would block it anyway.

### What the factory would need for a model like me to get past this

1. A registered template (a new `NAMES` entry, a `templates/<name>/` folder and a `templates/versions.json` entry). It needs a frozen `episode.json` with oesophagus shots: lumen, mucosa, the gastro-oesophageal junction/LES, and acid rising. It also needs its own SOURCES.md claim table (for example a GERD guideline or review with PMIDs), REFERENCES.txt, ABOUT_BLOCK.txt and assets.json. The topic then becomes "Sonnet authors title/captions/narration within a frozen shot list", which is the only job the RUNBOOK gives me.
2. An oesophagus/stomach mesh. I found none: `anat_kit/assets/bodyparts3d/` contains only README_e.html and lic_2025-02-27.html, and the shared kit `/Users/isaac/projects/verdict-kr/work/anat_kit/assets/bodyparts3d/` has the same two files. The grep for "esophag" over `anat_kit/library`, `assets`, `packs` and `blender` in both locations found nothing. `anat_neck_v3/scene_dump.json` has no trachea/larynx/pharynx/thyroid/oesophagus names either. I did not open the .blend files.
3. That template certified by whoever maintains the shots, and its shots verified by the geometry/continuity/realism gates. I cannot add this myself: the RUNBOOK says the template maintainer owns structural blocks, and I may not weaken gates.
4. Optionally, a catalog or `solo.py --list` of supported topics, or a pre-flight topic-to-template check. I only learned the topic was unsupported after a Sonnet call (about 22–29 s each). The RUNBOOK topic-selection sentence "Choose wisdom for neighbouring molar-landmark topics" is the only guidance, and it does not say what to do for a topic that matches neither template.

## Minor frictions (not blockers for this run)

- `timeout` does not exist on this macOS (`nice: timeout: No such file or directory`); I used `solo.py`'s own 2-hour deadline instead.
- `blender` is not on PATH (`/Applications/Blender.app` exists). The kit uses `anat_kit/blender/launch.py`, and I never reached it.
- The machine load average was about 23 at start (another GPU job, as stated). I never reached a Blender render, so the nice-15 constraint was only exercised on the two `solo.py` runs, which render nothing.
- I did not run `episode_template.py neck_v3 … --prime` (the RUNBOOK's cold prime). It would only have rendered neck-posture frames, which are unrelated to this topic.
- `approved_bar.py status` works: "4 references, 19 of 19 rejected drafts miss it, 3 references fail held out". I did not run `judge`, since there is no movie.
