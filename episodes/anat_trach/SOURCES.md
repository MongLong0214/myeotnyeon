# Clinical sources · 기관절개술

The episode depicts one planned adult **open surgical tracheostomy** in an operating room, with a cuffed tube connected to the breathing circuit. The edit compresses preparation and the airway handoff. The anterior inter-ring opening and superior retraction of the thyroid isthmus are supported options for this case. [StatPearls, PMID 32644550](https://www.ncbi.nlm.nih.gov/sites/books/NBK559124/) · [Iowa Head and Neck Protocols, Operative Procedure](https://iowaprotocols.medicine.uiowa.edu/protocols/tracheotomy-tracheostomy#operative-procedure)

| Claim | Shots | Clinical verification and depiction |
| --- | --- | --- |
| C1 · The tube provides a breathing route from the front of the neck into the trachea toward the lungs. | S01, S08, S09 and thumbnail | The neck opening and tube give air a path through the trachea that bypasses the nose and mouth. Show an illustrative flow marker along the connected tube, then caudally within the lumen. [Johns Hopkins Medicine, What is a tracheostomy?](https://www.hopkinsmedicine.org/health/treatment-tests-and-therapies/tracheostomy) |
| C2 · The operation starts with an anterior midline skin incision. | S02 | A vertical skin incision is one open approach. The patient is supine in an OR with the neck extended, prepared and draped. [StatPearls, Preparation and Technique or Treatment, PMID 32644550](https://www.ncbi.nlm.nih.gov/sites/books/NBK559124/) · [Iowa, Operative Procedure items 1–7](https://iowaprotocols.medicine.uiowa.edu/protocols/tracheotomy-tracheostomy#operative-procedure) |
| C3 · The skin margins and superficial tissues are opened to expose the strap muscle plane. | S03 | The approach passes through subcutaneous layers and platysma before the deeper muscles are exposed. Model distinct thin platysma and pale fat with held margins. [StatPearls, Open Tracheostomy, PMID 32644550](https://www.ncbi.nlm.nih.gov/sites/books/NBK559124/) · [Iowa, Operative Procedure items 7–10](https://iowaprotocols.medicine.uiowa.edu/protocols/tracheotomy-tracheostomy#operative-procedure) |
| C4 · The strap muscles are separated along their midline and drawn laterally. | S04 | The sternohyoid and sternothyroid part at the midline raphe. Preserve their longitudinal fibers through the reveal. [StatPearls, Open Tracheostomy, PMID 32644550](https://www.ncbi.nlm.nih.gov/sites/books/NBK559124/) |
| C5 · The thyroid isthmus appears behind the strap muscles. In this case it is retracted upward to expose the anterior trachea. | S04, S05 | Iowa describes encountering the isthmus after separating the strap muscles and retracting the mobilized isthmus superiorly when anatomy permits. Show the bridge moving up as a unit with the bulk of the lobes outside the working aperture. [Iowa, Operative Procedure items 10–13](https://iowaprotocols.medicine.uiowa.edu/protocols/tracheotomy-tracheostomy#operative-procedure) |
| C6 · An opening is made in the anterior trachea between the second and third rings. | S06 | StatPearls describes an inter-ring opening at this level. Keep the first ring, the cricoid, posterior tracheal wall and esophagus intact. The clinical opening is small. The side section is an explanatory camera view. [StatPearls, Anatomy and Physiology and Open Tracheostomy, PMID 32644550](https://www.ncbi.nlm.nih.gov/sites/books/NBK559124/) |
| C7 · A curved tracheostomy tube is placed through the opening after the oral tube is withdrawn above it. | S07 | Iowa describes staging the oral endotracheal tube above the entry site, seating the tracheostomy tube with an obturator, removing the obturator and placing the inner cannula. For this cuffed case the distal cuff sits within the tracheal lumen and the tube connects to the circuit before airflow is illustrated. [Iowa, Operative Procedure items 20–21 and Dictation Template](https://iowaprotocols.medicine.uiowa.edu/protocols/tracheotomy-tracheostomy) · [StatPearls, Open Tracheostomy, PMID 32644550](https://www.ncbi.nlm.nih.gov/sites/books/NBK559124/) |
| C8 · Exhaled CO₂ helps confirm ventilation through the tube, and the flange is secured at the neck. | S08 | Show a recurring capnogram trace after circuit connection, followed by the secured flange and soft tie. Capnography indicates tracheal ventilation. The side section shows the tip within the lumen and pointing toward the lungs. [StatPearls, Open Tracheostomy, PMID 32644550](https://www.ncbi.nlm.nih.gov/sites/books/NBK559124/) · [Lewith and Athanassoglou, Update on management of tracheostomy, Checking the position and size](https://pmc.ncbi.nlm.nih.gov/articles/PMC7807977/#sec5) |

The airway-flow marks and monitor trace are authored explanatory graphics. The thumbnail uses the completed tube placement and the same airway anatomy as the opening. [Episode](episode.json)

## Assets and rights used in draft 1 (2026-11-27)

Each licence was re-read from the local licence file or the saved source page before use. The draft was built without GPT/codex.

| Asset | Use in draft 1 | Licence and evidence | Changes |
| --- | --- | --- | --- |
| BodyParts3D Release 4.0: FJ2541 trachea, FJ2440 cricoid, FJ2808 thyroid cartilage, FJ2810 skin | FJ2541 sets the local frame (origin, 9.2° axis tilt) and is not rendered. FJ2440 and FJ2808 are rendered as midsagittal sections. FJ2810 is the exterior neck in f0–17 and f606–629. | CC BY 4.0. Local `research/anatomy3d/bodyparts3d_4.0/lic.html`. Credit line in `description.txt`. | Rigid registration, midsagittal cut with section faces, skin cropped to neck and jaw, new materials, subdivision. |
| 3D-COSI v1.1 small Langenbeck retractor | Three retractors, f117–452. | CC BY 4.0, DOI 10.5281/zenodo.10091715, as audited for the wisdom episode. | Appended from the wisdom scene, scaled non-uniformly (1.7 × 1.25 × 1.0, cranial 1.2 × 1.25 × 1.5), steel material, new motion. |
| No. 15 scalpel rig | f52–111 and f384–439. | In-house, from the wisdom surgery scene. | Scaled 2×, handle lengthened. |
| Poly Haven Studio Small 09 HDRI | Reflections and low ambient light. | CC0. | Strength 0.22, hidden from camera. |
| Tracheal rings, mucosa, strap muscles, platysma, fat, skin field, thyroid isthmus, oesophagus section, drapes, cuffed tube, flange, obturator, inner cannula connector, circuit, tie, oral tube, tracer, capnogram | All shots. | In-house, authored procedurally in `production/build.py` and `production/compose.py`. | Original. |
| Freesound 703025 ventilator, 481075 cotton rustle, 686167 plastic snap | Air cue from frame 0, drape and flange contact, connector clicks. They replace the in-house Foley planned in pre-production, which could not be recorded in this pass. | CC0 1.0. Saved pages and SHA-256 in `sfx_real/recordings/` and `production/audio_metrics.json`. | Band-limited, levelled, enveloped. |
| Freesound 593682, 211605, 155913, 563779, 406512 | Incision, tissue, metal, tie, room tone. | CC0 1.0, wisdom ledger `../anat_wisdom/sfx_real/SOURCES_AUDIO.md`, digests re-verified by `production/audio.py`. | Recut. |
| Earshot drone and pizzicato stems | Continuous score. | Reused stems from the root canal episode cache. | Re-timed to 21.000 s, ducked at most 5.5 dB. |
| Black Han Sans, Pretendard | Captions. | SIL OFL 1.1. | None. |

Not used in draft 1: G08 NIH HRA trachea and larynx (CC BY 4.0) and I12 Hoshi tracheal cannula (CC BY 4.0). Neither file is in the local library, the pre-production asset list already registers the neck on BodyParts3D, and ASSETS.md specifies an in-house unbranded cannula. They remain options for the HQ pass.

Deviations from `episode.json`, by CTO instruction on 2026-11-27 (growth research): the first 18 frames and the last 24 frames show the exterior neck with the tube in place before cutting to the section, the hook caption is the one-line title "기관절개술 과정", and the ventilator recording sounds from frame 0.

## Draft 2 (2026-11-27): how the trachea is opened, with the source lines

Draft 1 showed the tube passing between rings 2 and 3 by spreading them. No cited source shows that, so draft 2 shows a tracheal window in the anterior second ring instead. The exact lines, read from the Iowa Head and Neck Protocols page on 2026-11-27 ([Tracheotomy - Tracheostomy, Operative Procedure](https://iowaprotocols.medicine.uiowa.edu/protocols/tracheotomy-tracheostomy)):

- "In adults, a window of cartilage may be removed - however the senior author (HH) prefers to use a Bjork flap in most cases (see 's' below). The anterior second tracheal ring or third tracheal ring is usually chosen."
- "The tracheal window is grasped with an Allis clamp prior to making the final cut to avoid loss of the fragment into the airway."
- Dictation template: "A window was created at the level of the second tracheal ring using a #15 blade and curved Mayo scissors."
- Isthmus: "It is occasionally reasonable to retract the isthmus superiorly and perform the tracheotomy below the gland. In most cases, we divide the thyroid isthmus ..." The film shows the occasional option (retraction), and `description.txt` says the handling of the isthmus varies.
- Dilator: "In most circumstances, use of the tracheal dilator for insertion is not necessary." No ring is displaced in draft 2.

What the film shows against those lines: the No. 15 blade makes the cut along the lower edge of the window (between rings 2 and 3), then a 10-frame dissolve (f430-439) jumps to the finished window. The Allis clamp, the scissors and the removal of the fragment are not shown; the dissolve stands for that compressed time, and `description.txt` names the compression. The window is the anterior second ring with the membrane above and below it (8.0 mm tall, 9.2 mm wide in the model); rings 1 and 3 are untouched. The StatPearls page (PMID 32644550) could not be re-read on 2026-11-27 (the site returned a block page), so claim C6's StatPearls wording is unverified in this pass and C6 now rests on the Iowa lines above. Caption text is unchanged ("기관에 작은 통로를 만든다").

Model simplification to confirm before HQ: the tube is advanced along its own seated path, so its curved part follows the tract as if flexible. A rigid angled tube is rotated in. Nothing is displaced by it, but the motion is not a literal record of the hand movement.

Additional assets in draft 2: MakeHuman/MPFB base mesh (CC0) hand, posed and used as the gloved hands (`production/make_hand.py`); in-house pilot line and balloon, blood shading and angled cuffed tube. The lookdev photos in `lookdev/references/` remain comparison-only.

## Draft 3 (2026-11-27)

- **Window removal is now shown.** The No. 15 blade cuts the lower edge of the window, a simplified Allis clamp grasps that edge (its inner jaw hooks in through the incision), and the fragment is lifted out on the clamp, following the Iowa lines quoted above ("The tracheal window is grasped with an Allis clamp prior to making the final cut ..."). The side and upper cuts and the Mayo scissors are not shown as separate actions.
- **The tube is rotated in.** It is a rigid arc (outer diameter 6.2 mm in the model), seated by rotation about the centre of its own curve, so it never leaves its tract and no ring is displaced. This replaces the draft-2 "flexible" slide. The model tube is small and short for an adult (the tip sits about 9 mm below the window); the proportions were chosen so that a rigid tube clears a one-ring window in a rigid model.
- **Ring spacing** in the model is 6.6 mm (4.2 mm ring, 2.4 mm membrane), so the window is the anterior second ring with the membrane above and below it: 8.9 mm tall, 8.8 mm wide. Rings 1 and 3 are intact.
- **No hands.** The crude gloved hands of draft 2 were removed and the shots reframed; instruments enter from the frame edges.
- **Realism measurement.** `production/realism_trach.py` runs the factory gate (`anat_kit/gates/realism.py`, branch anat-kit-pipeline) against ten openly licensed operative photographs listed in `lookdev/corpus/manifest.json` (Wikimedia Commons; measurement only, never shown or redistributed). Each still is cut into six tiles because the gate needs at least six images per side. Results per iteration are in `lookdev/realism_a.json`, `realism_b.json`, `realism_c.json`.

## Draft 4 (2026-11-27): adult-size tube

- **Tube size.** The model tube now has the proportions of a Shiley size 6 cuffed tube: outer diameter 10.8 mm, inner diameter 6.4 mm. These two figures are quoted from memory of the Medtronic Shiley quick reference guide linked in `ASSETS.md`; the guide was not re-opened in this pass, so they need a check against it. The Iowa dictation template names a larger tube: "A number 8 Shiley tracheostomy tube with obturator was then placed."
- **Length.** The modelled tube is 37 mm from flange to tip along its axis (a quarter arc of radius 17.9 mm and a 9 mm straight tip). A real size 6 is about twice that. In a rigid model a longer tube crosses the tracheal wall more obliquely and needs a taller opening, so this is the longest tube that goes in with the margins moving less than 5 mm.
- **Why the window margins move.** The window is still the anterior second ring with the membrane above and below it (Iowa lines quoted above): 9.9 mm tall, 12.8 mm wide in the model. A 10.8 mm tube that crosses the wall at about 31 degrees cannot pass a 9.9 mm opening without the margins giving way. The model therefore lets the wall above the window move up by 2.4 mm and the wall below it move down by 4.4 mm at the midline while the tube passes and sits, fading to nothing 9 mm and 16 mm away. No instrument does this; it is passive give of the wall. **No cited source describes or measures this deformation.** It is a model assumption and should be reviewed by a clinician before the HQ render.
- **Insertion.** The straight tip is advanced through the window along its own axis, then the arc is rotated about its centre until the flange sits on the skin. The retractor is taken out and the wound closes round the tube during the rotation.
- **Window removal.** The film now shows, in order: the cut along the lower margin, the Allis clamp taking the lower margin (Iowa: "The tracheal window is grasped with an Allis clamp prior to making the final cut ..."), the blade tracing the side and upper margins, and the fragment lifted out on the clamp. The clamp has a box lock, ring handles and toothed transverse tips; its inner tip is drawn hooked so that it can pass through the 2 mm incision, which a real Allis jaw is not.
- **Other model changes.** Ring spacing is 7.2 mm (4.4 mm ring, 2.8 mm membrane). The trachea is rounder than the BodyParts3D mesh (outer 21 mm wide, 18.5 mm front to back) so that an adult tube and cuff fit. The skin incision is 34 mm long.
- **Step 5 caption** is now "기관에 작은 창을 낸다" (owner instruction).

## Master v1 (2026-11-27): what the film claims and what supports it

| On screen | Support |
| --- | --- |
| "기관절개술 과정" with "성인 개방 기관절개술 · 한 사례" (f0-180, f606-629) | Scope line required by the CEO review: one adult open example. Case definition at the top of this file. |
| "목으로 이어진 새 숨길", label "코·입 우회" | C1, Johns Hopkins Medicine. |
| Steps 1-4 (skin incision, superficial layers, strap muscles, isthmus retracted, trachea exposed) | C2-C5. Iowa: the isthmus is "occasionally" retracted superiorly; division is their usual method. `description.txt` says the handling varies. |
| Step 5 "기관에 작은 창을 낸다" | Iowa lines quoted under "Draft 2": a window of cartilage at the anterior second (or third) ring, grasped with an Allis clamp before the final cut. |
| Step 6 "새 통로에 기관절개관을 넣는다" | C7, Iowa items 20-21: tube with obturator placed, obturator removed, inner cannula placed. |
| Step 7 "환기를 확인하고 관을 고정한다", "날숨 CO₂" trace | C8. The trace is an authored graphic and shows no numbers. |
| "수술 과정 · 시간 압축" and "시간 압축" under every step caption | Names the compression after each compressed cut (f172-182, f505-515) and through the continuous procedure shot. |

**Wall give, reduced for the master.** The tube is now 9.4 mm in outer diameter, crosses the wall at 29 degrees, and the ring spacing is 7.6 mm (4.6 mm ring, 3.0 mm membrane), so the one-ring window is 10.5 mm tall and 11.2 mm wide. While the tube passes and sits, the wall above the window moves up 1.7 mm and the wall below moves down 1.5 mm at the midline, fading out within 9 mm and 16 mm. In draft 4 these were 2.4 mm and 4.4 mm. No cited source measures this give; it is the smallest the rigid model allows for this tube and is kept subtle so that it does not read as rings being pushed apart.

**Tube dimensions are not sourced.** The Medtronic guide could not be opened in this pass (the site returned a block page), and Iowa names only "a number 8 Shiley" without dimensions. The 9.4 mm outer and 5.0 mm inner diameters are a small adult size chosen to minimise the give; no size is stated on screen. The modelled tube is 35.5 mm from flange to tip, shorter than a real adult tube.

**Still unverified.** The StatPearls page (PMID 32644550) could not be re-read on 2026-11-27, so claims C2-C4 and C8 rest on the pre-production reading recorded in the table at the top of this file.

## Master v2 (2026-11-28): no wall movement

The CEO review held v1 because the insertion shot could be read as "spread the tracheal wall and push the tube in", which no source supports. In v2 the window margins do not move at all, in any frame. The tube is drawn thinner (7.0 mm outer diameter instead of 9.4 mm) so that it passes the window exactly as cut and sits in it without touching the margins: measured clearance problems are all under 0.11 mm (`production/penetration_master.json`). Nothing else in the film changed. The tube's diameter is a model choice, is not taken from a source, is smaller than a typical adult tube, and is not stated on screen; the one-ring window is unchanged (anterior second ring with the membrane above and below, per the Iowa lines quoted under "Draft 2").

## Master v3 (2026-11-28): the tube's passage is not shown

The CEO review ruled that the v2 shot of the tube rotating into the window could be read as the standard insertion technique. The sources were searched for a line that describes how the tube is passed (along its curve, rotated, or otherwise). The Iowa page says only: "The tracheostomy tube with obturator should then be placed." and, in the dictation template, "A number 8 Shiley tracheostomy tube with obturator was then placed." Neither Iowa nor the Johns Hopkins page describes the movement, and the StatPearls page could not be re-read. With no supporting line, the movement is left out: the tube is shown poised outside the window with the wound held open, and a dissolve (animation clock 520-532, output frames 743-759, under the "시간 압축" caption) goes straight to the tube seated with the wound closed round it. Nothing else changed from v2: the same audio, captions, cuts and assets.
