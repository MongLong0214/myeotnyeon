# 사랑니 발치 수술 과정 · Astra draft 2

[Watch the local draft](astra_surgery_draft2.mp4) · [Blender scene](astra_surgery/surgery_draft2.blend). The original Korean narration runs 44 seconds across nine stages and four continuous camera moves. Cuts fall at 3, 13 and 33 seconds.

- **Drilling and anaesthesia.** The opening shows the rotating bur, offset saline jet, fine spray and slurry beside the canal. The hollow bevel depresses the posterior mucosa and leaves a small bead on withdrawal. [Drill](astra_surgery/shot1_before_after.png) · [Injection](astra_surgery/shot2_before_after.png)
- **Access and bone removal.** The scalpel parts the wound margins in profile. A scanned Willinger elevator reflects the full-thickness flap. A Langenbeck retractor holds the cheek as the bur opens the trough and suction gathers pink effluent. [Flap](astra_surgery/shot3_before_after.png) · [Osteotomy](astra_surgery/shot4_before_after.png)
- **Sectioning and delivery.** The elevator turns in the bur groove. The fracture propagates in slow motion and releases small chips. The crown and two roots move separately against the bony fulcrum, stretching and breaking thin blood films. [Fracture](astra_surgery/shot5_before_after.png) · [Extraction](astra_surgery/shot6_before_after.png)
- **Irrigation and closure.** The socket pool rises, dilutes under saline and refills. A curved needle carries thread through the tented lips, the knot tightens and a dark, wet clot appears beside it. [Socket](astra_surgery/shot7_before_after.png) · [Suture](astra_surgery/shot8_before_after.png) · [Clot](astra_surgery/shot9_before_after.png)
- **Picture and sound.** Cycles and OpenImageDenoise rendered all 880 frames at 540 × 960 and 20 fps, using 12 samples normally and 18 around the fracture and suture. Blender ran one process at a time under `nice -n 15`. All eight Earshot parts passed the listen check, with z scores from 2.27 to 5.02. [Listen results](astra_surgery/audio/sfx_report.json)
- **Rendered assets.** Draft34 jaw, canal and molar, DBCLS teeth and gingiva, 3D-COSI scans, Hamze’s gingival photograph, Poly Haven HDRI and relief maps, ambientCG steel roughness, and Paco Salas’s clot shader. [Asset records](SOURCES.md) · [Credits](description.txt)
- **References.** StatPearls PMIDs 36508551 and 37276280 supplied the procedure sequence. NIH 3D, Artec and the credited Sketchfab tooth and tool studies informed shape checks. Three EBS reference reels and one photorealism breakdown from 99 X bookmarks informed framing and surface detail.
- **Unused gross anatomy.** NLM Visible Human, NIH cranium/heart, Smithsonian, HRA/HuBMAP, VOXEL-MAN, Allen, SPL, AnatomyTOOL trachea/hyoid, Innerscene, OpenGameArt and BoneHub depict other structures or would replace the registered jaw.
- **Unused inserts.** RCSB/wwPDB, NIH BioArt and the Sketchfab artery, hernia, fracture, skin, eye, ear, blood-cell, femur, IV and stent models depict anatomy, devices or scales outside these shots.
- **Unused people and props.** Blender Studio, MPFB, Artec face/torso, Polycam, Astra, Mixamo and Rokoko concern people or whole scenes. TurboSquid and Blender Extensions’ Charge, Cube Diorama and Lite libraries duplicate covered prop or material roles.
- **Unused audio.** Freesound, Kenney, the YouTube Audio Library, Pixabay, Sonniss and Mixkit fall outside the Earshot-only soundtrack.
- **Unused data tools.** Molecular Nodes, Slicer, InVesalius, TotalSegmentator and TCIA’s CT-ORG, C4KC-KiTS, HCC-TACE, schwannoma and spine collections serve molecular or new segmentation work. The survey’s restricted and unverified entries were excluded from new acquisitions. [Individual exclusions and reasons](SOURCES.md#public-survey-entries-outside-this-cut)
- **Delivery checks.** The H.264/AAC file decoded end to end with 880 unique frames and no detected black or frozen stretches. The nine comparison pairs match the encoded timestamps. The 48 kHz stereo mix measured −15.0 LUFS and −3.8 dBTP.
- **Limits.** The lateral canal window is an anatomical cutaway. The fluid is mesh-animated and clot formation is accelerated. The inherited Z-Anatomy cutaway retains its existing rights-review note. Delivery stayed local.

## Astra draft 3

- The local H.264 draft runs 44.00 seconds at 540 × 960 and 20 fps. Cycles used 12–16 samples with OpenImageDenoise. The file is 18.64 MB. [Watch draft 3](astra_surgery_draft3.mp4)
- Eight Mantaflow FLIP bakes drive the spray, puncture bead, incision seepage, suction, three extraction films and socket wash. The 132-division socket uses the registered wall, submerged inlets and a 2× surface mesh. Saline dilution is shaded. [1080-wide drilling still](astra_surgery/draft3/macro_stills/drilling_1080w.png) · [Irrigation still](astra_surgery/draft3/macro_stills/irrigation_1080w.png)
- Capillaries and stippling follow the moving tissue. The reflected edge carries collagen fibers. Bur tracks, dentin and its enamel rim, craze lines and wet instrument tips are visible under a smaller operating light with macro focus and rotary motion blur. [Blender scene](astra_surgery/draft3/surgery_draft3.blend)
- Fifteen Korean caption cues follow the nine recorded surgery lines, using Pretendard Bold and amber emphasis. All cues fit the kit safe area in one or two lines. The 44-second narration is documented in the surgery timing file. [Editable captions](astra_surgery/draft3/captions.ko.ass) · [Voice script](surgery/timing.json)
- The registered anatomy, 3D-COSI scans, Hamze photograph, Poly Haven and ambientCG maps, clot shader and eight listen-checked Earshot effects carry forward. EBS close-ups informed the light and focus. The lateral nerve view uses the inherited cutaway. [Assets, credits and survey exclusions](SOURCES.md)
- The final file decoded to 880 unique frames. All 2,064 AAC packets match draft 2 in content and timing. Each comparison uses the same timestamp in both encoded videos. [Nine before/after pairs](astra_surgery/draft3/comparisons/) · [Contact sheet](astra_surgery/draft3/comparisons/all_shots.jpg)

## Astra draft 4

- A slow-motion crown fracture opens the 52.65-second cut. The procedure then runs from local anaesthesia to closure and ends with the last root fragment placed beside the other pieces on gauze. [Watch draft 4](astra_surgery_draft4.mp4)
- Blood follows the scalpel along both wound edges, collects on the flap and instrument tips, and mixes with irrigant at the bur. The socket meniscus follows the measured wall as it rises, dilutes and refills. Its timing is compressed for the edit. [Ten shot comparisons](astra_surgery/draft4/comparisons/all_shots.jpg)
- Macro views show needle compression, moist cortical striae, the enamel–dentin boundary, ligament remnants on the roots and the violet knot as scissors trim its ends. The scene carries forward the survey assets and fluid caches. [Blender scene](astra_surgery/draft4/surgery_draft4.blend) · [Asset credits](SOURCES.md)
- Eighteen Korean cues cover every frame in a fixed lower band, with Pretendard Bold at 54 px on the 540-wide layout and amber emphasis. The eight Earshot stems carry the drill, suction, fracture, drips and thread pull. The encoded stereo mix measures −14.01 LUFS and −1.89 dBTP. [Caption cues](astra_surgery/draft4/captions.ko.ass) · [Sound edit](astra_surgery/draft4/audio.py)
- The 17.88 MB H.264/AAC file decoded to 1,053 distinct frames at 540 × 960 and 20 fps. Cycles used 9–12 samples and OpenImageDenoise. Rendering ran locally under `nice -n 15`, one Blender process at a time.

## Astra draft 5

- The local H.264/AAC cut runs 52.65 seconds at 540 × 960 and 20 fps (19.64 MB). All 1,053 encoded frames decoded distinctly, and the AAC payload matches draft 4. Revised shots use six Cycles samples. [Watch draft 5](astra_surgery_draft5.mp4)
- The 0.2 mm BVH gate flagged 1,019 draft 4 frames including the off-camera specimen forceps, with 496 on the active set. All 1,053 revised frames passed. Peak measured depth fell from 1.992 mm to 0.00856 mm. [Frame ranges and per-pair measurements](penetration_report.json)
- The bur leaves a growing cut in each affected piece. The elevator bears on the cortical rim during lift, and both forceps pads stay within 0.029 mm of the final root throughout the measured hold. [Editable scene](astra_surgery/draft5/surgery_draft5.blend)
- Eighteen Korean captions use two-line display type, timed entries and seven numbered stages. Tracked leaders identify the cortex, crown and roots. [Reference measurements](caption_ref_analysis.md) · [Reusable caption style](../../anat_kit/layout/operative_captions.py) · [Editable cues](astra_surgery/draft5/captions.json)

## Final surgery master

- SHA-256 `d6f8db97ea3e399b429db8715ecf272e620a0ae74b09012cc2f944b350ed65a6`. Verified at 10:39 KST.
- 1080 × 1920, 20 fps, 1,053 frames, 52.65 s. Cycles 24 spp with OIDN and bur motion blur. Rendering took 158.1 minutes. The 20 fps edit preserves the changing fluid meshes and approved cut timing.
- Master and 20.38 MB preview decoded completely. All master frames were distinct. No black frames, freezes or isolated hot pixels. Median high-pass noise was 2.66. Independent renders of the 21 textured outliers gave a maximum noise residual of 5.49 (limit 6).
- Maximum instrument penetration was 0.00856 mm across all 1,053 poses (limit 0.2 mm). All 18 caption cues and their callouts stayed inside the safe area. Nine master frames are in final_sheet.png. The upload description passed its gate.
- Picture timestamps and all 2,469 AAC packets and their timestamps match the approved cut. Loudness measured −14.01 LUFS-I and true peak −2.31 dBTP.

## Sol post-final surgery v2

- Trimmed 52.65 s to 44.30 s. The crack opens at frame zero, the next beats use factual mini-hooks, and the final step recap leads into the picture and audio loop.
- Re-composited the Korean title, irrigation and clot cues over Astra’s existing 24 spp plates. All seven step badges and tracked leaders use the operative layout.
- Master is 1080 × 1920 at 20 fps with 886 distinct frames. Both encodes decoded and the master had no detected black frames or freezes. SHA-256 `e64ed47c0ec39bf57ef2c95fa065fb84949e555dc8da2c1392592fa74d1bd3e3`.
- The preview was ready at 10:51 KST and the final 18.47 MB version was verified at 10:55 KST. The mix measured −14.01 LUFS-I and −2.21 dBTP with FFmpeg loudnorm. Three blood-free stills are in thumb_candidates/.
- The 19-track audit retained 16 CC0 recordings and replaced three Pixabay cues with CC0 or Earshot. The scoped description passed its gate and eight owner-reference rules were added to the factory. Delivery stayed local.
## Sol surgery v3 audio remix

Both 44.30 s files measured −14.02 LUFS-I and −1.83 dBTP. The continuous Earshot bed loops across the seam and ducks by at most 3.20 dB. SFX timings and all 886 video packets per file match v2. [Master](final_surgery_v3.mp4) SHA-256 `13f66a753f3d2a063874b2531d457f4acdae6540b4a801ecf4b7ad35b72777bd`. [18.49 MB preview](preview_surgery_v3.mp4) SHA-256 `7610cb0576d23ef0758b8b182af0e42692118b6c4a5ddd7ae9c43bfaec7b3558`. Delivery stayed local.
