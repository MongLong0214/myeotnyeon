# Sol: post-process the surgery final (after Astra's final_surgery.mp4 exists)

Inputs:
- final_surgery.mp4 and the HQ raw frames and caption layout in astra_surgery/draft5 (or wherever Astra's final pipeline wrote them; read ASTRA_SURGERY_REPORT.md)
- sfx_real/SOURCES_AUDIO.md
- SOURCES.md
- description.txt

## A. Caption changes (CEO medical ruling). Re-composite the captions only; no 3D re-render.
1. The first caption (opening) becomes "매복 사랑니 수술, 3D로 본 과정". This scopes the video to one example of impacted third-molar removal and signals that it is an animation. Keep it in the title style, not as a disclaimer chip.
2. Split the "blood fill" step:
   - irrigation shot: "식염수로 세척한다"
   - the following shot: "빈자리에 피떡(혈병)이 생긴다"
   
   Nothing may read as if the clinician fills blood in.
3. The accelerated clot or healing shot caption: "혈병이 생긴 뒤 회복이 시작된다". Do NOT say "며칠에 걸쳐 아문다".
4. Keep the existing caption style (Astra's operative caption style, step badges and leaders), the safe area and the sizes.

## B. Audio licence audit (CEO). For EACH track in SOURCES_AUDIO.md:
- Verify from the licence page (quote the clause, with the URL) that the track may be included in a video distributed on YouTube, including a monetised channel.
- Verify whether the licence or terms forbid sublicensing or making the audio available under CC BY-SA. Since the video will carry a CC BY-SA notice because of the Z-Anatomy-derived parts, the description must scope that notice to the 3D anatomy visuals only and state that the third-party audio, fonts and HDRIs remain under their own licences. Check that every audio licence permits this scoping, i.e. nothing requires the whole video to be "all rights reserved" and nothing prohibits combination.
- Any track that is unclear or conflicting gets REPLACED with a CC0 recording (Freesound CC0) or an earshot sound, re-mixed at the same timing.
- Check the YouTube platform licence choice: keep the standard YouTube licence on the platform setting. The description's BY-SA notice applies to the anatomy-model-derived visuals. State this so the two don't contradict each other.
- Write LICENCE_AUDIT.md, 25 lines or fewer, with one row per track and a verdict.

## C. Description
Rebuild description.txt as plain text:
- title line "매복 사랑니 뽑을 때 실제로 일어나는 일"
- a one-line scope ("매복 사랑니 발치 과정의 한 예를 3D로 표현했어요")
- a CC BY-SA 4.0 notice scoped to the Z-Anatomy-derived visuals, with Z-Anatomy attribution, licence link and changes
- the DBCLS CC BY line
- audio credits where required
- the StatPearls references (PMIDs)

Run anat_kit/gates/description_gate.py if it applies.

## D. Output
- final_surgery_v2.mp4 (1080x1920, audio stream re-muxed: a copy if unchanged, otherwise the new mix at -14 LUFS)
- preview_surgery_v2.mp4 under 25 MB
- thumb_candidates/: 3 frames with no visible blood
- 8 lines or fewer appended to ASTRA_SURGERY_REPORT.md

No upload. nice -n 10. Never kill other processes.

## E. Shorts retention edit (owner reference: x.com/ppasilofficial/status/2124465188355395641; a creator with 11 shorts at 1M+). Apply all 4:
1. **First 1.5 s = visual shock.** Frame 0 must already be mid-action: the crown cracking in a bloody field, no ramp-in, no title fade. The scope caption "매복 사랑니 수술, 3D로 본 과정" overlays the shock shot; it does not delay it.
2. **Loop (average view duration over 100%).**
   - The ending must flow seamlessly into the opening. End on the elevator re-seating into the groove on the cracked tooth, or on a match-cut back to the crack frame, so the replay feels continuous. Make the last-frame-to-first-frame join seamless in both picture and sound.
   - Also hide one fast key text in the last ~1 s that rewards a re-watch, e.g. "다시 보면: 신경관까지 2mm". Use only a fact that is true in our model or sources; if no such fact exists, use a step-recap flash instead.
3. **Comment hook: REMOVED** (owner: "댓글유도는 빼"). No question or comment-bait caption.
4. **Breathless edit.** Cut every dead 0.1–0.5 s: idle holds, slow approaches before contact, pauses between events, and empty transitions. Keep the procedure order and every step. If the length drops below 44 s after trimming dead air, that is fine, as long as no content event is removed. (The owner liked about 44 s for the content; dead time is not content.) Report the before and after lengths.

Also append rules 1, 2 and 4 (and the owner's rejection of comment-bait as a rule) as findings to /Users/isaac/worktrees/verdict-kr/anat-kit-pipeline/factory/findings.jsonl (source owner_reference, with the URL above), so the factory applies them to every short.

## F. Chained mini-hooks (owner reference: x.com/cheongchun123/status/2124457883408740783, "1천/1만/3만 뷰 벽")
- The 10k wall is a mid-video retention drop that happens once the first curiosity is answered. As soon as one question is answered on screen, the caption opens the NEXT question, so attention chains forward. There is no narration, so captions carry this. Examples, true to the picture and the sources:
  - after the crack: "그런데 뿌리는 신경관 바로 위에 있다"
  - before extraction: "신경을 건드리지 않고 뺄 수 있을까?"
  - after the empty socket: "이 구멍은 어떻게 메워질까?"
- Keep the step badges. Facts only. No comment-bait or share-bait (the owner banned comment-inducing captions).
- End the video immediately after the final payoff. No padding, but the loop join from section E still applies.

Also append to factory/findings.jsonl as owner_reference rules:
1. 0 s = result or strange situation.
2. Chained mini-hooks after each answer.
3. Cut immediately at the final payoff.
4. One variable per upload, diagnosed from Studio "계속 시청함" (swipe-away) → retention-curve drops → engagement, in that order.
