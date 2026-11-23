# anat_neck_v3 draft3: review of the changed segments (f300-f938)

Verdict: **FIX before the final. Changed segments score 7.5 (refs = 7).** The rework is honest: nothing claims a long-term change, deformity, pain or nerve compression. As a piece of video it has one large problem: the side-by-side is a still picture for almost 14 seconds, and the two halves look nearly the same.

Method: reviewed `draft3.mp4` as of 10:12 (sha256 prefix `54bea517b90bee5d`, 939 frames, 31.3 s). Every 16th frame from f288 as full frames; every frame of f296-f316 and f708-f728; full-size view of f360, f520, f660, f770; per-frame luma difference on all frames. Narration transcribed with the local speech-recognition model, not heard. f0-f287 not re-reviewed. I have not read the cited paper and took the summary in the request as given. Coordinates are band pixels (1080x880, band at y 470).

## The five checks
1. **Claims: PASS.** Captions and narration in f300-f938 state a comparison of two postures and say outright that long-term change was not examined. No pain, nerve, deformity or progression wording. Two notes in "anything misleading" below.
2. **Side-by-side: honest, weak on legibility.**
   - The halves read as two postures because of the labels and divider. The pictures themselves are almost identical at phone size: the head on the right is tipped a few degrees (f520).
   - The three dots are about 12 px across, pale cyan on pale bone, with a fourth pale dot just above them on the right half (f520 right at 715-730, 415-430). They are easy to miss and nothing links them to "일부 목뼈 마디".
   - Honest: no arcs, numbers or magnitude cues; curve lordotic in both.
3. **Joins and hold.**
   - f299-f300: the load arrow disappears in one frame (difference 2.1).
   - f301-f312: crossfade with a double image, the bent skull ghosted over the two upright ones. About 0.4 s. Acceptable.
   - **f313-f713: no motion at all** (frame difference 0.2-0.6 for 13.4 s; the only change is the caption swap at f546). This is 43% of the clip.
   - f717-f725: crossfade to the person; for a few frames the right-hand skull sits over the person's head. Acceptable.
   - f728-f827: the person holds still for 3.3 s, as intended; the gap marker arrives about f760.
   - f875: dissolve step of 6.0, unchanged from the approved ending.
4. **Timing.**
   - Captions fit one line. Beat 3's caption runs nearly the full width, with about 50 px margin each side.
   - Narration gaps: 7.95-10.15 s (2.2 s) and 29.6-31.3 s (1.7 s).
   - Narration is aligned with its beats. Beat 2's line is 7.8 s over a still frame.
5. **Anything misleading.**
   - **The person's posture is far more extreme than the skeleton's.** The texting skeleton tips the head about 14 degrees; the person in beat 4 leans the trunk forward about 40 degrees with the head well ahead of the shoulders (f770). Shown straight after "장기 변화는 확인 안 됨", it suggests the study's posture looks like this. Use the person's ordinary texting pose from the opening (f30-f60), or say in the caption that this is a different, exaggerated posture.
   - **The load beat no longer belongs** (f84-f299, unchanged). The title asks how angles change; the 27 kg model estimate is a different claim from a different source, and the arrow growing with tilt is the only "worsening" cue left in the clip. Consider shortening or removing it.
   - "엑스레이에서" is spoken over a 3D model. The next sentence says the picture is a comparison drawing, which covers it for listeners; a muted viewer gets no such note. A small "비교 그림" tag on the split would close that.

## Issues, in order
1. Still frame for 13.4 s. Honest ways to add motion: a slow push-in on the upper neck in both halves during beat 2; the three dots pulsing once as "일부 목뼈 마디" is said; in beat 3 a slow pull-back. Or shorten beats 2-3 to about 8 s in total.
2. The difference between the halves is not visible. Honest options: overlay the neutral outline as a faint ghost on the texting half; or align both halves at C7 so the small head and upper-neck difference is easy to compare.
3. Dots too small and pale. About double the size, a saturated colour, and the same three levels clearly matched left and right. Remove the stray fourth pale dot on the right half.
4. Person's posture versus the skeleton's (above).
5. Load beat's place in the story (above).
6. Arrow pop at f299-f300; fade it over 4-6 frames.
7. Narration gap 7.95-10.15 s and the 1.7 s of silence at the end.
8. Listen check: the recogniser wrote "신자" for "씨자" and "나아" for "나와", and produced "다음 영상에서 만나요" at 30.0 s, after the last scripted line. The last is probably a recogniser artefact on silence or SFX, but confirm by ear that nothing is spoken there.

## Measured audio
-14.1 LUFS, true peak -1.7 dBFS, loudness range 3.5 LU.

## Not checked
The cited paper; f0-f287; whether the dots sit on the named levels; a human listen; phone playback.
