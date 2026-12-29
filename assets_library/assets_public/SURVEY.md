# Public anatomy asset survey (2026-12-14, no login, not legal advice)

## Summary
| Part | Best option | Meets need? |
|---|---|---|
| 1 Trachea (C-rings + posterior membrane) | None public as a mesh. Build procedurally; use TotalSegmentator `trachea` CT label (CC BY 4.0) for lumen shape/size only | No ring structure in any mesh found |
| 2 Proximal femur, cortical/trabecular | TotalSegmentator small subset s0011: CT + femur_left/right masks, CC BY 4.0. Segment cortex/trabeculae by HU threshold | Yes (CT volume) |
| 3 Abdominal wall + bowel | TotalSegmentator s0011: small_bowel, colon labels; wall layers only partly (see below) | Bowel yes; wall layers no |

## Sources
### BodyParts3D (local metadata only: ~/worktrees/verdict-kr/watch-pr/bodyinside/research/anatomy3d/bodyparts3d_4.0/)
- Only isa_element_parts.txt and isa_parts_list_e.txt exist locally; no mesh/OBJ files found there (searched only the allowed worktree dirs).
- License: CC BY 4.0 per DBCLS licence page (lic_2025-02-27.html in anat_kit/assets/bodyparts3d). Commercial and modification OK. Credit: "BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution 4.0 International". Older DBCLS page and Z-Anatomy still cite CC BY-SA 2.1 Japan (conflict, see anat_kit ASSETS_RIGHTS.md).
- Trachea FMA7394 = FJ2541 only. The parts list has NO tracheal cartilage entry (only cricoid FJ2440/FJ2769, thyroid, arytenoid, corniculate, costal). So no separate rings, no posterior membrane. Confirmed from the list.
- Femur FMA9611 = FJ3259, FJ3365: one solid bone each, no cortical/trabecular split. No parts for abdominal wall layers except external oblique (FMA13335), linea alba FJ1448, "muscle of anterior abdominal wall" FMA20278, skin, peritoneum regions, bowel segments (colon, jejunum, ileum). No internal oblique, transversus abdominis, rectus sheath entries found by grep (rectus abdominis not checked individually).
### Z-Anatomy (github.com/Z-Anatomy/Models-of-human-anatomy)
- CC BY-SA 4.0 for all code and content; commercial use and modification allowed; credit Z-Anatomy and BodyParts3D required.
- ShareAlike: applies to adaptations of the material that you share. A rendered video is generally a separate work that uses the model, but CC gives no safe harbour and the rule is untested; the .blend/meshes you modify and distribute must be CC BY-SA. Keeping meshes internal and crediting in the description is the low-risk path. Ask a lawyer to be sure.
- Not downloaded (repo holds Z-Anatomy.zip, size unknown, and I could not confirm rings or layers without opening it). Unverified.
### TotalSegmentator dataset (Zenodo)
- Full v2.0.1: doi 10.5281/zenodo.10047292, 23.6 GB: too large. Small subset (102 subjects): https://zenodo.org/records/10047263 (3.2 GB zip, over budget), but the server supports HTTP range requests, so I extracted only one subject.
- License: CC BY 4.0 (Zenodo metadata). Commercial and modification OK; credit Wasserthal et al., "TotalSegmentator: robust segmentation of 104 anatomic structures in CT images", Radiology: AI 2023, and link the dataset. Software is Apache-2.0 (some add-on models non-commercial; not needed).
- Labels in s0011 (verified by zip listing): femur_left/right, hip, trachea, small_bowel, colon, duodenum, stomach, esophagus, costal_cartilages, ribs, vertebrae, autochthon, iliopsoas, gluteus. No abdominal wall muscle or fat labels, no tracheal cartilage, no femur cortical/trabecular split (do it by HU threshold: cortex roughly >700 HU, cancellous below, tune per scan).
- Not covered: MSD (large, per-task CC BY-SA 4.0) and TCIA sets were not downloaded; abdominal wall layers would need a different CT with threshold segmentation of muscle/fat (e.g. skin/fat/muscle by HU ranges on the same CT, rectus/oblique layers by hand).
- Local path: ~/worktrees/verdict-kr/assets_public/totalsegmentator_small/ (files prefixed s0011__). Nifti files treated as data only; nothing executed.

## Per-part recommendation
1. Trachea: no public option has C-rings plus posterior membranous wall. Use procedural model (rings as C-shaped torus segments + flat membrane), sized from TotalSegmentator `trachea` mask. Login-gated candidates (not visited, licences unchecked): Sketchfab/BioDigital trachea models, TurboSquid, NIH 3D entries marked CC BY/CC BY-NC (see ASSETS_RIGHTS.md); Z-Anatomy may contain tracheal cartilages (CC BY-SA 4.0) - check after download.
2. Femur: TotalSegmentator s0011 CT (CC BY 4.0). Pipeline: load ct.nii.gz, mask by femur_left, threshold cortex vs trabecular, marching cubes. Credit required.
3. Abdominal wall + bowel: bowel from TotalSegmentator small_bowel/colon masks (CC BY 4.0); wall layers (skin, fat, rectus sheath, muscles, peritoneum) modelled procedurally or from Z-Anatomy (CC BY-SA 4.0, unverified content). BodyParts3D has external oblique, linea alba, skin, peritoneum parts (CC BY 4.0, need to download from DBCLS).
