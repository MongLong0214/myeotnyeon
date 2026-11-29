# Licence audit · cavity (2026-11-29)

Every asset and recording that reaches the picture or sound, checked against `description.txt`. "In description" means the credit text is present there. The list is fixed by `production/build.py` and `production/audio.py`; re-check it if either changes before the master.

## Picture

| Asset | Author and source | Licence | Changes made | In description |
| --- | --- | --- | --- | --- |
| BodyParts3D Release 4.0 meshes FJ1254 (lower first molar), FJ1257, FJ1256 (neighbours), FJ1253 (gingiva), FJ3289 (mandible) | The Database Center for Life Science (DBCLS). https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html | CC BY 4.0. Local copy of the licence page: `research/anatomy3d/bodyparts3d_4.0/lic.html` | Registered, smoothed, sectioned; enamel, dentin, pulp, lesion, cavity, restoration and trabeculae are derived in `production/geometry.py` | Yes |
| "Healthy gingiva" photograph, as the gingival colour texture `clinical_attached.png` | Mohamed Hamze, https://commons.wikimedia.org/wiki/File:Healthy_gingiva.jpg | Public domain (grant on the file page; recorded in `anat_rootcanal/SOURCES.md`) | Cropped and tiled as a colour map | Yes |
| Coral Gravel (relief of dentin and bone), Leather Red 02 (roughness of the oral lining) | Rob Tuytel, Poly Haven | CC0 | Used as bump and roughness maps | Yes |
| Metal 032 (steel roughness) | ambientCG, https://ambientcg.com/view?id=Metal032 | CC0 | Roughness map | Yes |
| Studio Small 09 HDRI | Sergej Majboroda, Poly Haven | CC0 | Strength 0.36 | Yes |
| Handpiece, round bur, aspirator | In-house surgery kit of the wisdom-tooth episode (`anat_wisdom/surgery/build.py`), extracted by `anat_rootcanal/production/extract_tools.py` | Own work | New motion | Not needed |
| Etchant syringe tip, micro-applicator, composite plugger, curing light, etchant and adhesive films, composite, lesion shader | In-house, `production/build.py` | Own work | n/a | Not needed |
| Enamel and dentin base look (`Enamel3`, `Dentin` from `anat_wisdom/wisdom_draft34.blend`) | In-house procedural materials | Own work | Mixed at 9 % as in the published root-canal scene | Not needed |
| Coolant jets and droplets, carious slurry and chunks, enamel chips | In-house, `production/build.py` | Own work | n/a | Not needed |
| Captions, stage markers, callouts | In-house, `production/compose.py` with `anat_kit/layout/operative_captions.py` | Own work | n/a | Not needed |
| Black Han Sans, Pretendard | The Black Han Sans Project Authors; Kil Hyung-jin | SIL OFL 1.1 | None | Yes |

Not in the picture: no clinical photograph as a plate, no scanned instrument (the 3D-COSI retractors of the wisdom-tooth episode are not loaded), no non-commercial asset.

## Sound

Recordings and their saved Freesound pages were copied from `anat_wisdom/sfx_real/.sfx-work/recordings/` and `anat_ingrown/sfx_real/recordings/` into `sfx_real/recordings/`. `production/audio.py` refuses a recording unless its saved page carries the CC0 1.0 link and no other Creative Commons licence link; all eleven passed on 2026-11-29. The live pages were not re-fetched for this draft.

| Recording | Creator and page | Licence on the saved page | Use | In description |
| --- | --- | --- | --- | --- |
| Dentist High-Speed Drill Turning On and Off | ricmetal, https://freesound.org/s/728347/ | CC0 1.0 | Caries removal | Yes |
| Dental slow hand piece | mht23SD, https://freesound.org/s/707344/ | CC0 1.0 | Finishing | Yes |
| Dental suction pipe in mouthwash, loud | mht23SD, https://freesound.org/s/707321/ | CC0 1.0 | Etchant suction | Yes |
| Chef Knife sharpening 01 | Sadiquecat, https://freesound.org/s/816678/ | CC0 1.0 | Loaded bur passes | Yes |
| Water flow with a syringe | unfa, https://freesound.org/s/680616/ | CC0 1.0 | Etchant application | Yes |
| Spray Bottle | OwlStorm, https://freesound.org/s/212178/ | CC0 1.0 | Coolant spray under the drill | Yes |
| Bone Breaks (celery snaps) | ericnorcross81, https://freesound.org/s/574752/ | CC0 1.0 | Pieces breaking out | Yes |
| TweezerTooth.wav | tiptoe84, https://freesound.org/s/155913/ | CC0 1.0 | Instrument contacts | Yes |
| Chicken Meat Slime | qubodup, https://freesound.org/s/211605/ | CC0 1.0 | Composite packing | Yes |
| Foley - Cotton clothes rustling | khenshom, https://freesound.org/s/481075/ | CC0 1.0 | Micro-applicator | Yes |
| room tone operating room ... | kyles, https://freesound.org/s/406512/ | CC0 1.0 | Room tone | Yes |
| Earshot drone and pizzicato stems rendered for the root-canal episode (`anat_rootcanal/production/.cache/score`) | Earshot 1.0.0, https://github.com/Leonxlnx/earshot | Same two grounds as `anat_ingrown/LICENCE_AUDIT.md` (README grant for rendered sound; CC0 source recordings) | Re-timed to 30.000 s | Yes |

The audio is made from the Freesound preview files (HQ MP3), not the original uploads.

## Medical sources (all five PMIDs resolved on PubMed E-utilities, 2026-11-29)

| Caption | Source |
| --- | --- |
| 충치는 속에서 더 넓게 퍼진다 | Kidd & Fejerskov 2004, PMID 15286119; Pitts et al. 2017, PMID 28540937 |
| 썩은 부분을 드릴로 갈아 낸다 / 무른 상아질을 걷어 낸다 | Schwendicke et al. 2016, PMID 27099358 |
| 산성 젤로 표면을 미세하게 거칠게 만든다 / 접착제를 바르고 빛으로 굳힌다 | Buonocore 1955, PMID 13271655; Ferracane 2011, PMID 21093034 |
| 레진을 한 층씩 채운다 / 파란 빛을 쬐어 레진을 굳힌다 | Ferracane 2011, PMID 21093034 |

The bibliographic records were verified; the caption-to-paper match rests on the abstracts and on general knowledge of these papers, not on a full-text reading done for this episode.
