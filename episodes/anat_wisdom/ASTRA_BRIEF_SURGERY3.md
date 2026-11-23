# Astra: surgery pass 4. Refine hard (owner: "좀 더 다듬어봐")

Base: astra_surgery/draft3 scene and surgery_draft3_sfx.mp4. There is NO narration now. The audio is earshot SFX only, and the captions carry all the information.
CTO review of draft3, fix every point:
1. **Blood is missing. This is the biggest gap.** The incision is bloodless, the field is clean pink, and the socket barely fills. A real third-molar surgery field is bloody:
   - Bleeding wells up along the whole incision as soon as the blade passes, then runs.
   - Blood pools in the field and around the flap.
   - Pink-red slurry during drilling.
   - Blood on instrument tips.
   - The socket fills dark red after extraction.
   - Suction and irrigation clear it briefly, and it comes back.

   Keep it surgical, not horror, but clearly vivid.
2. **Hook:** the current opening is a cutaway with a speckled sponge-like bone and a toy-looking tooth. It reads fake. Open on the most intense real-looking moment instead: the crown CRACKING under the elevator in a bloody field, in slow motion, with the crack SFX. Then go back to the start of the procedure.
3. **Flat shots:** the anaesthesia and incision shots show large, uniform, plastic-pink surfaces where nothing happens. Go tighter, with macro shallow DOF, tissue indentation, a blood bead, and the blade parting tissue with ragged wet edges.
4. **Tissue realism:** the gingiva and mucosa are too uniform and too pink. Add colour variation (redder at the margins, paler attached gingiva), saliva wetness, vessels, slight translucency, and blood staining near the wound.
5. **Bone:** the speckled texture looks like a sponge. Use realistic cortical bone (ivory, slightly translucent, wet), with bur grooves and bleeding cancellous bone where it is cut.
6. **Tooth:** too clean and toy-like. Add enamel translucency, a yellowish crown, darker roots with periodontal-ligament remnants, and blood on the roots when they come out.
7. **Sutures:** make them bigger and readable, using a realistic 4-0 black silk or violet suture, with the knot tied and the ends cut.
8. **Captions:**
   - They are too small, sit mid-frame, and some shots have none.
   - Put them in one fixed lower band, much larger (≥64 px at 1080w), with the key word in amber. Every shot needs a caption.
   - Since there is no narration, re-time the captions to the picture events and write punchy step captions, e.g. "① 잇몸 절개", "② 뼈를 갈아낸다", "③ 이를 쪼갠다", "④ 뿌리를 뽑는다", "⑤ 꿰맨다".
   - Plain facts only. No disclaimer tags.
9. **Length: at least 44 s, longer is OK** (owner: "분량 44초 좋아. 오히려 필요하면 더 늘려도 돼, 컷 추가해서"). Do not shorten. Add meaningful extra shots where they make the procedure more vivid and real, e.g. a suction close-up, the gauze bite at the end, the extracted tooth pieces laid out on gauze, a blood-filled socket macro. Each added cut must show a new event.
   - Spend more time on the intense moments (crack, roots coming out, blood filling) and less on the setup.
   - Use few cuts, each with a purpose.
10. **Audio:** SFX only (earshot). Make it louder and more visceral: a high drill whine, a wet suction gurgle, the crack, blood dripping, the suture pull. Mix at -14 LUFS with true peak ≤ -1.5.

## Output
- astra_surgery_draft4.mp4: 540x960, low samples plus denoise, under 25 MB.
- shot before/after stills.
- 10 lines or fewer appended to ASTRA_SURGERY_REPORT.md.
- Rules: nice -n 15, one Blender process at a time, never kill other processes, no upload. Keep using the public asset survey and earshot.
