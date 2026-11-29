# Licence audit · ingrown_master_v1 (2026-11-27)

Every asset and recording that reaches the master picture or sound, checked against `description.txt`. "In description" means the credit text is present there.

## Picture

| Asset in the master | Author and source | Licence | Changes made | In description |
| --- | --- | --- | --- | --- |
| BodyParts3D Release 4.0 mesh FJ3182, distal phalanx of the right big toe (not rendered as a mesh; its outline at the section plane shapes the bone in the section face) | The Database Center for Life Science (DBCLS). https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ . Local copy of the licence page: `research/anatomy3d/bodyparts3d_4.0/lic.html` | Principal-axis registration to the toe axis, two levels of subdivision, planar cut at mid-nail; only the cut outline is used, with in-house colour and texture | Yes, with the required credit sentence and the changes |
| Poly Haven "Studio Small 09" HDRI | Sergej Majboroda. https://polyhaven.com/a/studio_small_09 | CC0 | Strength 0.12, hidden from camera | Yes |
| Straight elevator, ring-handled clamp (needle-holder pattern used as the hemostat), satin steel material | In-house parametric models, `anat_kit/library/instruments.py`, library build v0.2.0 (catalogue: "No third-party geometry") | Own work | New motion; the two clamp halves pivot at the box joint | Not needed |
| Toe, nail plate and strip, nail bed and folds, transverse section face (skin, fat, vessels, nerves, bone colour), drape, nail splitter, syringe, cotton-tipped applicator | In-house, `production/build.py`, `production/geo.py` | Own work | n/a | Not needed |
| Captions, stage markers, callouts | In-house, `production/compose.py` with `anat_kit/layout/operative_captions.py` | Own work | n/a | Not needed |
| Black Han Sans, Pretendard | The Black Han Sans Project Authors; Kil Hyung-jin | SIL OFL 1.1 | None | Yes |

Not in the master: no photograph, no scanned instrument, no third-party texture image. The 3D-COSI retractor and the ambientCG metal map used in the tracheostomy episode are not used here.

## Sound

The recordings and their saved Freesound pages were copied from the wisdom-tooth and tracheostomy libraries into `sfx_real/recordings/`. `production/audio.py` refuses a recording unless its saved page carries the Creative Commons 0 1.0 link (https://creativecommons.org/publicdomain/zero/1.0/) and no other Creative Commons licence link; all eight passed on 2026-11-27. Live pages: 574752, 640672 and 680616 were fetched again on 2026-11-27 and saved in `sfx_real/live_check_2026-11-27/` (one CC0 1.0 link each, no other licence link); 155913, 211605, 406512, 481075 and 593682 are covered by the same-day fetch in `../anat_trach/sfx_real/live_check_2026-11-27/`. File digests are in `production/audio_metrics.json`.

| Recording | Creator and page | Licence on the live page | Use | In description |
| --- | --- | --- | --- | --- |
| TweezerTooth.wav | tiptoe84, https://freesound.org/s/155913/ | CC0 1.0 | Instrument contacts, from frame 0 | Yes |
| Chicken Meat Slime | qubodup, https://freesound.org/s/211605/ | CC0 1.0 | Fold, nail edge and phenol dabs | Yes |
| CUTTING MEAT WITH DULL KNIFE | levypeck, https://freesound.org/s/593682/ | CC0 1.0 | Strip coming out | Yes |
| Foley - Cotton clothes rustling | khenshom, https://freesound.org/s/481075/ | CC0 1.0 | Needle and applicator contact | Yes |
| Bone Breaks (celery snaps) | ericnorcross81, https://freesound.org/s/574752/ | CC0 1.0 | The three bites of the nail splitter | Yes |
| clicking kitchen tongs.wav | itinerantmonk108, https://freesound.org/s/640672/ | CC0 1.0 | Hemostat closing | Yes |
| Water flow with a syringe | unfa, https://freesound.org/s/680616/ | CC0 1.0 | Injections | Yes |
| room tone operating room ... | kyles, https://freesound.org/s/406512/ | CC0 1.0 | Room tone | Yes |
| Earshot drone and pizzicato stems (`earshot make --sound drone/dark` and `note/pizzicato`, seed 36, rendered for the root-canal episode with the installed package) | Earshot 1.0.0, commit 7a7f7c5c70d4a763a1eca4b3666af7c77e313f97, https://github.com/Leonxlnx/earshot | Two separate grounds, see below | Re-timed to 30.000 s | Yes |

The audio in the master was made from the Freesound preview files (HQ MP3), not the original uploads.

### Earshot: two separate grounds

1. **Licence of the code (MIT).** File `LICENSE` in the package, installed copy `.venv/lib/python3.12/site-packages/earshot-1.0.0.dist-info/licenses/LICENSE`: "MIT License. Copyright (c) 2026 Leon Lin." It covers the software ("the Software and associated documentation files"). It says nothing about the sounds the software renders. We do not redistribute the code, so this licence is not what the video relies on.
2. **Grant for what the software renders (README statement, not a licence file).** README section "Licence", https://github.com/Leonxlnx/earshot#licence, installed copy `.venv/lib/python3.12/site-packages/earshot-1.0.0.dist-info/METADATA`: "Everything earshot renders (`make`, `sfx`, `kit`, `forge`) belongs to whoever rendered it: free for any use, commercial too, without credit." This is the ground for using the stems in the video. It is the author's statement in the README at commit 7a7f7c5c; it is not part of the MIT text.
3. **Source recordings behind the rendered sounds (README and package credits).** README: "The learned sounds, beds, drums and instrument notes come from recordings in the public domain (… all CC0 or an explicit public-domain dedication)". `earshot/data/notes/CREDITS.md`: each note model is "analysed from one recording of a single note in the public domain (CC0 1.0); no audio is shipped." The individual recordings behind the pizzicato and drone designs were not traced one by one.
