# Licence audit · trach_master_v1 and v2 (2026-11-27, v2 note 2026-11-28)

Master v2 uses exactly the same assets, recordings and credits as v1; only the in-house tube mesh is thinner and the window margins no longer move. The credit text in `description.txt` is unchanged; one sentence of its scope paragraph was shortened.

Every asset and recording that reaches the master picture or sound, checked against `description.txt`. "In description" means the credit text is present there.

## Picture

| Asset in the master | Author and source | Licence | Changes made | In description |
| --- | --- | --- | --- | --- |
| BodyParts3D Release 4.0 meshes: cricoid FJ2440, thyroid cartilage FJ2808, skin FJ2810 (rendered); trachea FJ2541 (registration only, not rendered) | The Database Center for Life Science (DBCLS). https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ . Local copy of the licence page: `research/anatomy3d/bodyparts3d_4.0/lic.html` | Rigid registration to the tracheal axis; cricoid and thyroid cartilage cut at the midline with section faces; skin cropped to neck and jaw, shifted 4.9 mm and dimpled under the flange; new materials; subdivision | Yes, with the required credit sentence and the changes |
| 3D-COSI v1.1 small Langenbeck retractor scan (three instances) | Gijs Luijten et al., *3D-COSI – 3D Collection of Surgical Instruments*, v1.1 (2023). https://doi.org/10.5281/zenodo.10091715 | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ | Simplified scan taken from the wisdom episode scene; scaled non-uniformly (1.7 × 1.25 × 1.0, cranial 1.2 × 1.25 × 1.5); steel material; new motion | Yes, with author, DOI, licence link and changes |
| Poly Haven "Studio Small 09" HDRI | Sergej Majboroda. https://polyhaven.com/a/studio_small_09 | CC0 | Strength 0.12, hidden from camera | Yes |
| ambientCG "Metal 032" roughness map inside the steel materials | ambientCG. https://ambientcg.com/view?id=Metal032 | CC0 | Used as supplied inside the materials carried over from the wisdom scene | Yes |
| No. 15 scalpel rig | In-house (wisdom episode) | Own work | Scaled, handle lengthened | Not needed |
| Trachea, rings, mucosa, strap muscles, platysma, fat, skin patch, thyroid isthmus, oesophagus section, deep tissue, drapes, gauze, tracheostomy tube, cuff, flange, obturator, inner cannula connector, circuit, pilot line and balloon, tie, oral tube, Allis clamp, window fragment, airflow tracer, capnogram graphic | In-house, `production/build.py` and `production/compose.py` | Own work | n/a | Not needed |
| Black Han Sans, Pretendard | The Black Han Sans Project Authors; Kil Hyung-jin | SIL OFL 1.1 | None | Yes |

Not in the master: the MPFB hand (removed after draft 2), the blood-pool mesh (hidden), NIH HRA G08 and Hoshi I12 (never downloaded), and the photographs in `lookdev/references/` and `lookdev/corpus/` (used only for side-by-side look matching and realism measurement, never shown or redistributed).

## Sound

Each Freesound page was fetched again on 2026-11-27 and shows a single licence link, Creative Commons 0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/). The fetched pages are saved in `sfx_real/live_check_2026-11-27/`. File digests are in `production/audio_metrics.json`.

| Recording | Creator and page | Licence on the live page | Use | In description |
| --- | --- | --- | --- | --- |
| Breathing machine | VoxHumanaMusiCurators, https://freesound.org/s/703025/ | CC0 1.0 | Ventilator from frame 0 and in the confirmation shot | Yes |
| Foley - Cotton clothes rustling | khenshom, https://freesound.org/s/481075/ | CC0 1.0 | Drape and flange contact | Yes |
| Plastic snap | redpanda69, https://freesound.org/s/686167/ | CC0 1.0 | Inner cannula and circuit connection | Yes |
| CUTTING MEAT WITH DULL KNIFE | levypeck, https://freesound.org/s/593682/ | CC0 1.0 | Skin and tracheal cuts | Yes |
| Chicken Meat Slime | qubodup, https://freesound.org/s/211605/ | CC0 1.0 | Tissue movement | Yes |
| TweezerTooth.wav | tiptoe84, https://freesound.org/s/155913/ | CC0 1.0 | Metal contacts | Yes |
| point broderie.mp3 | joesgarage, https://freesound.org/s/563779/ | CC0 1.0 | Tie | Yes |
| room tone operating room ... Gaza 2016.wav | kyles, https://freesound.org/s/406512/ | CC0 1.0 | Room tone | Yes |
| Earshot drone and pizzicato stems | Generated with Earshot 1.0.0, https://github.com/Leonxlnx/earshot#licence | Earshot output terms: free for any use, no credit required | Re-timed to 30.000 s | Yes |

The audio in the master was made from the Freesound preview files (HQ MP3), not the original uploads.
