# Astra: refine the wisdom-tooth surgery episode shot by shot. Extremely realistic and visceral.

Owner: "수술장면 한컷한컷 극도로 사실적이고 자극적으로 다듬어와."
The base is surgery_draft1.mp4, scene surgery/surgery_draft1.blend, plus SOL_SURGERY_REPORT.md and SOURCES.md. The procedure order and narration stay. Every shot has to look like a real operation filmed inside the jaw, not a 3D model. The current draft looks stylized: blocky gum flap, floating tools, a few blood dots, plastic materials.

## Shot by shot, upgrade each of the 9 steps
1. **Drill beside the nerve canal:** the bur visibly spins, with an irrigation water jet, mist, wet bone slurry and chips flying, and the bone surface wet and glistening. The nerve canal is close enough to feel dangerous.
2. **Injection:** a thin needle with a bevel catches the light as it pierces wet mucosa. The tissue dimples and gives, and a small bead of blood appears when it withdraws.
3. **Incision and flap:**
   - The scalpel's pressure makes the tissue part along the line, and blood wells up immediately and runs along the cut.
   - The flap is a thick, soft, full-thickness mucoperiosteal flap that curls back (soft-body or shape-key deformation, not a rigid plate). Its underside is raw red with periosteum, exposing white-yellow bone.
4. **Bone removal:**
   - A trough is ground around the crown, with blood mixing into the irrigation water as pink fluid.
   - Suction pulls the fluid away.
   - The bone edges are wet and rough.
5. **Sectioning (the climax):**
   - Close-up as the bur cuts a groove through enamel and dentin.
   - The elevator twists, and the crown CRACKS apart with a visible fracture line and micro-chips.
   - Use a slow-motion beat on the crack.
6. **Extraction:**
   - The pieces are levered out against the bone with a visible, effortful fulcrum.
   - The roots slide out of a wet, bloody socket right next to the canal.
   - Blood strings and drips follow them.
7. **The empty socket** fills with dark, viscous blood: a pooling fluid sim or a convincing shader-animated fill. Then saline irrigation washes it pink, and it refills.
8. **Sutures:**
   - A curved needle in a needle holder passes through both flap edges, and the tissue tents as it does.
   - The thread pulls taut and the knot cinches.
9. **The clot** forms in the socket, dark and glossy.

## Realism toolkit (use what you need)
- Cycles with SSS on soft tissue, wet clearcoat and specular on everything moist, and correct IOR on the fluids.
- Fluids: Mantaflow or particle-based blood and irrigation, or convincing animated meshes with a wet shader.
- Soft-body or shape keys for the tissue.
- Macro-lens look: shallow depth of field, strong key light like an operating light, rim light, and an endoscope-like camera.
- Sound: a high-pitch dental drill whine, water spray, wet tissue, a crack, suction. All procedural or license-clean, recorded in SOURCES.md.

## Limits
- It must read as a surgical animation, vivid and visceral, but not horror gore. No exaggerated spurting, so YouTube doesn't age-restrict it.
- No on-screen disclaimer tags. Narration stays factual.
- Medical accuracy: instruments and steps must match the cited sources (StatPearls PMIDs in SOURCES.md).
- Keep shot count and pacing: few cuts with continuous motion.

## Process
- Refine shot by shot.
- For each shot, deliver a low-res still pair (before and after) in astra_surgery/shotN_before_after.png.
- When all 9 are done, render a low-res draft: astra_surgery_draft2.mp4 at 540x960 with Cycles at low samples plus denoise. If the full low-res draft would take over 40 minutes, render key shots at higher quality and the rest at draft.
- Run Blender under `nice -n 15`, one process at a time. Never kill processes you didn't start.
- No upload. Write ASTRA_SURGERY_REPORT.md, 20 lines or fewer.

## MANDATORY: use every asset we have already found (owner: "지금까지 찾은 모든 에셋 적극 사용")
- **Public asset survey:** /Users/isaac/projects/verdict-kr/work/anat_kit/research/public_assets_survey.md lists 65 sources with USE, USE-WITH-CREDIT and EXCLUDE verdicts. Go through it and actively use every USE and USE-WITH-CREDIT source relevant to this episode: PBR textures (ambientCG or Poly Haven for wet tissue, metal, blood and bone), HDRIs (operating-room-like light), and any medical or instrument models. Record each one in SOURCES.md, with any credit line in description.txt.
- **Sound:** the earshot engine is installed in /Users/isaac/projects/verdict-kr/work/.venv and wired up by anat_kit/layout/sfx_earshot.py. ALL SFX must come from earshot, with its listen check: drill whine, water spray, suction, a wet tissue cut, the crack, the knot pull.
- **Anatomy:** DBCLS BodyParts3D parts in anat_kit/assets, plus the draft34 jaw, canal and molar.
- **Motion and people:** Mixamo and Rokoko mocap in anat_kit/assets/mocap and the Astra human, only if a person appears. Probably none here.
- **References:** the EBS reference sheets in anat_kit/refs/ (ref.webm, ref2.webm, ref3.webm) set the realism bar. Match or beat them.
- **Owner's X bookmarks:** /Users/isaac/projects/verdict-kr/work/research/x_bookmarks/bookmarks.json. Scan it for any surgical, medical-3D or VFX reference that helps, and note which ones you used.
- In the report, list which assets were used and which survey sources were checked but not used, with the reason.
