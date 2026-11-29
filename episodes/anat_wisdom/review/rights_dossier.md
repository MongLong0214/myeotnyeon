# Rights dossier: Z-Anatomy / BodyParts3D in anatomy episodes (2026-11-21)

Facts only. No legal conclusion is drawn; section 4 lists what the owner or a licensor must settle.
Checked today: local files, `base.py`/`build.py`/`solids.py` and the .blend files of both episodes, the upstream GitHub tree, creativecommons.org (4.0 legal code, 2.1 JP legal code, compatible-licences page), dbarchive.biosciencedbc.jp and lifesciencedb.jp (BodyParts3D).

## 1. Assets and versions

### Z-Anatomy
- **Local copy:** `work/research/anatomy3d/zanatomy/` (downloaded 2026-11-20; `anat_kit/assets/zanatomy` is a symlink to it). Files: Skeletal, Nervous, Visceral, Muscular, "Regions of human body" `…100.fbx`, `License.txt`, `Readme.txt`.
- **Version:** no download record was kept. All seven files match, by git blob hash, the files at `github.com/LluisV/Z-Anatomy`, branch `PC-Version`, commit `6c7f9016bd58` (2024-12-25), path `Resources/Models/`. Readme.txt says: "These models may not be up to date. For the latest version … https://www.z-anatomy.com/atlas". The FBX headers show a Blender FBX export; no model version number is inside.
- **Licence stated upstream:** repository README: "This work is licensed under a Creative Commons Attribution-ShareAlike 4.0 International License" (link http://creativecommons.org/licenses/by-sa/4.0/). Repository LICENSE opens: "Lluís Vinent Juanico developed this app, incorporating models from the Z-Anatomy project [CC-BY-SA]. For more information about the license of Z-Anatomy's models, please visit the following link: https://docs.google.com/document/d/1peWW_7IiVgTTAwcI_auv38YSJ6qGWRuTMxzzhkRpXIk/…" followed by the 4.0 legal code. That document was not opened.
- **License.txt (shipped with the models), verbatim:**
  > The content of this file is a derivative of the model from 'BodyParts3D' made by 'Z-Anatomy' in a modified version of 'Blender'
  > Please be sure attribute any content copied or derived from the content of this file as follows:
  > -"BodyParts3D - The Database Center for Life Science - CC-BY-SA 2.1 Japan"
  > -"Z-Anatomy - The open source atlas of anatomy - CC-BY-SA 4.0"
  > … You must attribute this database in the manner specified by the author or licensor when distributing part or whole of this database or any derivative work.
  > You must distribute any derivative work based on part or whole of the data from this database under the same license.
  > A good practice is to inform the authors when derivated works are produced.
  > Other models have been included and adapted: "Brainder" and "White matter" from the University of Washington; "Cranial Nerves and Foramina - by University of Dundee, CAHID - CC-BY 4.0"; "Anatomy of the Inner Ear - by University of Dundee School of Medicine - CC-BY-NC-SA 4.0"; "Kidney - by lissiecowley - CC-BY-NC 4.0"

### BodyParts3D
- **Data version:** the archive's update history lists Release 4.0 (2013-06-19) as the latest 3D data. Which release Z-Anatomy started from is not recorded in any file we hold.
- **Licence, two statements found:**
  - lifesciencedb.jp/bp3d licence page: "Copyright© 2008 ライフサイエンス統合データベースセンター licensed by CC表示－継承2.1 日本".
  - dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html, "Last updated : 2025/02/27": "The license for this database is specified in the Creative Commons Attribution 4.0 International. … please be sure attribute this database as follows: 'BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International'". The update history shows "License is updated" on 2025/02/27 and on 2011/08/25.
  - Z-Anatomy's License.txt still gives the 2.1 Japan string. Which statement governs material Z-Anatomy took earlier is not something these pages say.
- **CC BY-SA 2.1 JP legal code, article 5 (my summary of the Japanese text):**
  - 5(b): a derivative work may be used only under this licence or another CC licence with the same licence elements (a later version, or another jurisdiction's licence).
  - 5(c), 5(d): a copy or the URI of the licence must be attached to or shown on copies of the work, and of a derivative work.
  - 5(g): notices referring to the licence and its disclaimer must be kept unaltered and legible.
  - 5(j): keep every copyright notice; credit the original author in a reasonable way; show the work's title if one is given; show the URI the licensor specified, if any; for a derivative, a credit identifying the use of the original. In a derivative the credit must appear at least where comparable authorship credits appear and be at least as prominent.
  - Article 1 defines 二次的著作物 as a work created by translating, arranging, transforming, dramatising, **cinematising (映画化)** or otherwise adapting.
- **Differences from 4.0, as text:** 2.1 JP requires the title and sets a placement and prominence rule; 4.0 does not. 4.0 requires indicating that the material was modified and allows "any reasonable manner based on the medium, means, and context"; 2.1 JP asks for a credit identifying use of the original. 4.0's ShareAlike allows "this version or later, or a BY-SA Compatible License"; 2.1 JP allows the same-element CC licences only. 2.1 JP names cinematisation in its definition; 4.0's definition of Adapted Material names moving images only for music synchronisation.

### What each licensor supplies, to be retained
| Element | Z-Anatomy | BodyParts3D |
|---|---|---|
| Credit string | "Z-Anatomy - The open source atlas of anatomy - CC-BY-SA 4.0" | "BodyParts3D - The Database Center for Life Science - CC-BY-SA 2.1 Japan" (via Z-Anatomy); archive now asks for the CC BY 4.0 string above |
| Copyright notice | None supplied | "Copyright© 2008 ライフサイエンス統合データベースセンター" / "© The Database Center for Life Science" |
| Source URI | https://www.z-anatomy.com/atlas (Readme); github.com/LluisV/Z-Anatomy | https://dbarchive.biosciencedbc.jp/en/bodyparts3d/ ; DOI 10.18908/lsdba.nbdc00837-000 |
| Licence and URI | CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/ | CC BY-SA 2.1 JP, https://creativecommons.org/licenses/by-sa/2.1/jp/ |
| Disclaimer | None beyond the licence text | None beyond the licence text |
| Existing modification notice | "a derivative of the model from 'BodyParts3D' made by 'Z-Anatomy'" | — |

## 2. Episode asset lists (all from the Z-Anatomy files above, commit `6c7f9016bd58`, CC BY-SA 4.0 over BodyParts3D)

### anat_wisdom (released; detail in `ccbysa_scope.md`)
| Mesh | What we changed |
|---|---|
| Mandible | Bone block unioned in, voxel-remeshed, socket/canal/section booleaned, re-materialed |
| Lower second molar tooth.l | Rotated, roots shortened, re-seated, re-materialed, animated |
| Lower first molar, two premolars, canine, two incisors (.l) | Geometry unchanged; re-materialed |
| GumLayer | Built from the remeshed mandible's crest faces |

### anat_neck (draft02, not released; from `base.py`, `solids.py`, `build.py`, `neck.blend`)
| Mesh | Source file | What we changed |
|---|---|---|
| Atlas (C1), Axis (C2), Vertebra C3–C7, T1–T4 | Skeletal | Voxel-remeshed (about 1,100 to 20,000–35,000 verts each), cut at the sagittal plane, re-materialed, posed |
| Skull | Skeletal | 13 cranial and facial bones joined into one mesh, remeshed, cut |
| Mandible | Skeletal | Remeshed, cut |
| White matter of spinal cord; anterior and posterior root of spinal nerve.l; spinal ganglion.l | Nervous | Geometry unchanged; deformed by hooks to follow the pose; re-materialed |
| Nine neck muscles (.l): splenius capitis, semispinalis colli, levator scapulae, descending trapezius, spinalis capitis, longus colli, sternocleidomastoid, rhomboid minor (in frame f735–f870); semispinalis capitis imported, not seen in frame | Muscular | Geometry unchanged; hook-deformed; re-materialed |
| Discs, nuclei, curve line, rims | Ours | — |
- Not established: License.txt lists "White matter" from the University of Washington among "other models" and gives no licence for it. Whether the mesh named "White matter of spinal cord" is that model is not recorded.

## 3. Proposed attribution texts (drafts for the owner; no licence is claimed for the video)

### anat_wisdom
(a) Full in-video credit:
> 3D 해부 모델: 아래턱뼈·아래 치아 — Z-Anatomy, "Z-Anatomy - The open source atlas of anatomy - CC-BY-SA 4.0" (z-anatomy.com/atlas · creativecommons.org/licenses/by-sa/4.0). 원본: "BodyParts3D - The Database Center for Life Science - CC-BY-SA 2.1 Japan", © The Database Center for Life Science (dbarchive.biosciencedbc.jp/en/bodyparts3d · creativecommons.org/licenses/by-sa/2.1/jp). 변형함: 리메시, 단면 절개, 재질 변경, 둘째 어금니 뿌리 변형. 사랑니·신경·기구는 자체 제작.

(b) Minimal in-video credit: `3D 모델: Z-Anatomy (CC BY-SA 4.0) · BodyParts3D (CC BY-SA 2.1 JP) · 변형함 · 상세: 채널 정보`

About block:
> **누운 사랑니를 뽑을 때 — 3D 모델 출처.** Mandible and lower left teeth: "Z-Anatomy - The open source atlas of anatomy - CC-BY-SA 4.0", https://www.z-anatomy.com/atlas , licence https://creativecommons.org/licenses/by-sa/4.0/ . Z-Anatomy's models derive from "BodyParts3D - The Database Center for Life Science - CC-BY-SA 2.1 Japan", © The Database Center for Life Science, https://dbarchive.biosciencedbc.jp/en/bodyparts3d/ , licence https://creativecommons.org/licenses/by-sa/2.1/jp/ . Modified by us: mandible remeshed and sectioned; second molar roots reshaped; materials replaced. Third molar, nerve and instruments are our own. Both licences disclaim warranties.

### anat_neck
(a) Full in-video credit:
> 3D 해부 모델: 목뼈·등뼈(C1–T4), 머리뼈, 아래턱뼈, 척수·신경뿌리, 목 근육 — Z-Anatomy, "Z-Anatomy - The open source atlas of anatomy - CC-BY-SA 4.0" (z-anatomy.com/atlas · creativecommons.org/licenses/by-sa/4.0). 원본: "BodyParts3D - The Database Center for Life Science - CC-BY-SA 2.1 Japan", © The Database Center for Life Science (dbarchive.biosciencedbc.jp/en/bodyparts3d · creativecommons.org/licenses/by-sa/2.1/jp). 변형함: 리메시, 정중 단면 절개, 자세 변형, 재질 변경. 디스크는 자체 제작.

(b) Minimal in-video credit: same line as wisdom.

About block:
> **거북목이 계속되면 — 3D 모델 출처.** Vertebrae C1–T4, skull, mandible, spinal cord, nerve roots, ganglion and neck muscles: "Z-Anatomy - The open source atlas of anatomy - CC-BY-SA 4.0", https://www.z-anatomy.com/atlas , licence https://creativecommons.org/licenses/by-sa/4.0/ . Derived from "BodyParts3D - The Database Center for Life Science - CC-BY-SA 2.1 Japan", © The Database Center for Life Science, https://dbarchive.biosciencedbc.jp/en/bodyparts3d/ , licence https://creativecommons.org/licenses/by-sa/2.1/jp/ . Modified by us: bones remeshed and cut at the sagittal plane; skull bones joined; soft tissue re-posed; materials replaced. Discs are our own. Both licences disclaim warranties.

- Fact relevant to variant (b): 2.1 JP 5(j) asks that the credit in a derivative appear at least where comparable authorship credits appear and as prominently. 4.0 3(a)(2) says a link to a resource holding the information "may be reasonable".

## 4. Open items (owner or licensor)
1. **ShareAlike scope for renders.** Unresolved, as in `ccbysa_scope.md`. New fact: 2.1 JP's definition of a derivative work names cinematisation (映画化); 4.0's definition does not mention rendering or film outside music sync.
2. **2.1 JP and 4.0 material in one adapted work.** Facts: 2.1 JP 5(b) permits a derivative under a later version or another jurisdiction's same-element CC licence. CC's compatible-licences page says, for BY-SA 2.0 and 2.5, that adaptations may be licensed under "the license used for the original work, or a later version of that BY-SA license" or ported versions "the same or later version"; it has no separate 2.1 entry. For 4.0 it lists BY-SA 4.0 or later, ported 4.0+ versions, and two "BY-SA Compatible" licences (Free Art License 1.3; GPLv3, one-way). Z-Anatomy itself re-licensed its BodyParts3D derivative under 4.0. Whether that covers our use is not decided here.
3. **Which BodyParts3D licence statement applies** (CC BY-SA 2.1 JP per Z-Anatomy and the old page, or CC BY 4.0 per the archive since 2025-02-27), and which credit string DBCLS wants today. A question for DBCLS or Z-Anatomy.
4. **"White matter" (University of Washington):** origin and licence of the spinal-cord mesh used in anat_neck. A question for Z-Anatomy before that episode ships.
5. **Z-Anatomy's own licence document** (the Google doc linked from the repository LICENSE) has not been read.
6. **Version record:** add the commit `6c7f9016bd58` and download date to both SOURCES.md files; wisdom's SOURCES.md also still lists the third molar as a Z-Anatomy derivative.
