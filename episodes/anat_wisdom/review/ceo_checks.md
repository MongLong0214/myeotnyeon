# anat_wisdom final_loud.mp4: CEO checks (2026-11-21)

Result: no blocking finding. Four FLAGs: two caption qualifiers, one out-of-date provenance row, one unsourced line in the upload description.

Method: all 300 frames of `final_loud.mp4` extracted; captions read off f45, f120, f185, f250; caption change frames, flash screening and loudness measured with ffmpeg. Provenance from `anat_wisdom/SOURCES.md`, `anat_kit/RUNBOOK.md` section 6 (there is no `anat_kit/SOURCES` file), `build.py`, `sfx.py`, `compose.py`, `gates/draft34_geo.json`. The cited papers and NHS pages were not re-opened: source matching rests on what SOURCES.md records. This is not a clinician's review.

## 1. Medical accuracy
On-screen text. Title: "누운 사랑니를 뽑을 때 / 턱 속에서 생기는 일". Brand: "몸속 3D 해부도". In-band label: "1~2 mm".

| Caption (tag) | Frames | Verdict |
|---|---|---|
| "옆으로 누워 앞 어금니를 민다" (매복 사랑니) | f0–f89 | PASS. Horizontal impaction against the second molar matches the cited Winter classification. Model contact is 0.0 mm. The title scopes the clip to a lying tooth. |
| "통째론 안 빠져 둘로 자른다" (치아 분할) | f90–f159 | FLAG. Stated as a rule. The cited NHS page says the tooth comes out in one piece or is cut into 2–3 pieces. Suggested: "통째로 안 빠지면 둘로 자른다". |
| "사랑니 밑 신경까지 1~2 mm" (하치조신경) | f160–f205 | FLAG. Stated as a fixed distance. SOURCES.md itself says real cases run from contact to several mm. The description already says "불과할 수 있습니다". Suggested: "신경까지 1~2 mm일 수도". |
| "머리 먼저, 뿌리는 나중에" (머리 → 뿌리) | f206–f299 | PASS. Matches the cited sequence (sectioning, crown, then roots). |

- PASS: the picture agrees with the captions. Model gap tooth to nerve is 1.97 mm (geo gate), inside the 1–2 mm on screen; the bur stays 9.3 mm from the nerve.
- FLAG: the SOURCES.md fact-check row still says on-screen "몇 mm" and a model gap of "about 3.4 mm". Both are out of date; update the row.
- FLAG (minor): the clip skips incision, flap and bone removal, and no on-screen line says it is a simplified illustration. The description does ("의학적 조언이 아닌 일러스트입니다").
- FLAG: description line 3 gives the straw and dry-socket mechanism as fact. SOURCES.md marks it contested (PubMed 22432232) and says to phrase it as "권고". The clip does not show it; soften or drop the line.

## 2. Readability and safety
| Item | Verdict | Evidence |
|---|---|---|
| Caption reading time | PASS, one tight | Characters without spaces per second: 12 in 3.0 s = 4.0; 10 in 2.33 s = 4.3; 12 in 1.53 s = 7.8; 9 in 3.13 s = 2.9. The third is the fastest, and it is the caption with the number. The same number is repeated in the in-band label, which helps. |
| Flashes (screening only) | PASS | 18x32 grid, relative luminance. Largest area changing by 10% or more in one frame step: 4.7% (limit for a general flash is 25%). No opposing pairs, so 0 flashes in any one second. Mean luminance 0.087–0.158; largest frame step 0.008. No saturated red flashing, no stripe or checker pattern over a large area. Not a Harding test. |
| Speech | PASS | None. Audio is SFX only. The TTS takes in `audio/L*_t*.wav` are not referenced by `assemble.py`. |
| Loudness | PASS, one note | Integrated -14.2 LUFS (target -14), LRA 7.6 LU. True peak -0.9 dBFS, which is over the pipeline's own -1.5 dBTP target but under -1 dBTP only by 0.1; fine for YouTube. `final.mp4` measures -14.9 LUFS and -1.4 dBFS. |

## 3. Rights
| Asset | Source | Licence | Verdict |
|---|---|---|---|
| Mandible, teeth, nerve, gum | Z-Anatomy FBX (`research/anatomy3d/zanatomy`, License.txt present), from BodyParts3D | CC BY-SA 4.0 / CC BY-SA 2.1 JP | PASS. Attribution line is in `upload_description.txt`. ShareAlike applies. |
| Third molar | `anat_kit/assets/third_molar_v3b.blend`, built by `make_third_molar_v2.py` to `v3b.py`: metaballs from scratch, no copy of a Z-Anatomy tooth | Ours | FLAG (paperwork). SOURCES.md still lists it as a Z-Anatomy first-molar derivative. Correct the row. No licence risk either way. |
| Handpiece, bur, chips | Procedural in `build.py` | Ours | PASS |
| Textures | None: both .blend files reference no image files; materials are node trees | Ours | PASS |
| HDRI | Poly Haven "Studio Small 09" (2k EXR) | CC0 | PASS. Credited in the description. |
| Fonts | Black Han Sans, Pretendard Bold (`branding/_src/public/fonts`, OFL texts present) | OFL 1.1 | PASS |
| SFX | `anat_kit/layout/sfx.py`, numpy synthesis from `episode.json` events | Ours | PASS |
| Music | None | — | PASS |

- PASS: no EBS footage, images or audio. No build, compose, assemble or SFX script reads a file from the reference folder; the only video inputs are our rendered frames and `comp/*.png` written by `compose.py`. The EBS clips were used for comparison in reviews only.
- Note: the layout (two-line title, CG band, corner tag, brand line) follows the EBS template in structure. It uses our own text, fonts and colours, with no EBS marks. That is a look-alike question for the channel, not a rights issue.
- Nothing in the released file has an undocumented licence.
