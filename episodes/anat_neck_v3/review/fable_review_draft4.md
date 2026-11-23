# anat_neck_v3 draft4: review of the changed segments (f300-f923)

Verdict: **FIX. One P0: the narration appears to be missing from the file's audio.** Picture score for the changed segments 8.5 (refs = 7), up from 7.5; target 9.5. The picture changes all landed. The file as delivered is a silent-voice clip, and its meaning depends on the narration.

Method: reviewed `draft4.mp4` as of 11:40 (sha256 prefix `92c488c6f47c6776`, 924 frames, 30.8 s). Every 16th frame from f288 as full frames; every frame of f296-f316 and f708-f728; every fourth frame of f820-f923; band view of f340, f460, f620, f770; per-frame luma difference on all frames. Audio: loudness, level over time, transcription of the file's track and of the source audio files. Not heard. f0-f287 not re-reviewed; the cited paper not read. Coordinates are band pixels (1080x880, band at y 470).

## P0
1. **No narration in the mix.**
   - The recogniser finds no speech in the file's audio (two attempts, one band-limited to speech). The same recogniser transcribes `audio/narr_2.wav` word for word, and transcribed every earlier draft.
   - The file's level over time matches `audio/sfx_norm.wav` half-second by half-second, and `audio/sfx.wav` has the same level profile as `audio/sfx_only.wav`. So the track in the file appears to be the SFX bed alone.
   - `narr_0..5.wav` are dated 09:57; `sfx*.wav` were rebuilt at 11:39. The narration step was probably not re-run after the SFX rebuild.
   - The audio and narration gates reported green on this file, so one of them is not checking the delivered track.
   - I cannot hear the file. Confirm by ear, re-mix, and re-check with a transcript of the delivered mp4.
   - Consequence: "엑스레이에서", "두 자세를 비교한 그림", and "장기적인 변화는 확인하지 않았어요" exist only in the script right now. Until this is fixed, check (4) on narration timing cannot be done.

## Draft3 issues
| Item | Status | Evidence |
|---|---|---|
| 1 Still frame for 13.4 s | FIXED | Continuous slow camera move through f313-f713 (frame difference 0.4-1.5 throughout); push-in to about f540, pull-back after. |
| 2 Difference between halves not visible | PARTIAL | Both skeletons are larger and comparable; the right head is tipped a little further. Still subtle, which is honest. |
| 3 Dots small and pale; stray fourth dot | FIXED | Three clear blue dots on the texting half only (f460). They go dark, nearly black, for the last second (f708-f717). |
| 4 Person's posture more extreme than the skeleton's | FIXED | Mild forward-head pose, the same as the opening's end pose (f770). |
| 5 Load beat's place in the story | NOT (unchanged by decision) | Still a separate claim; the arrow now fades. |
| 6 Arrow pop at f299 | PARTIAL | Shorter, still a visible step at f299-f300 (difference 2.0). |
| 7 Narration gaps | Cannot check. |
| 8 Words to check by ear | Cannot check. |

## Checks asked for
1. **Claims:** captions PASS. Narration cannot be confirmed in this file.
2. **Side-by-side:** legible and honest. Labels readable from about f352; dots mark positions only.
3. **Joins and hold:** f301-f312 double-image crossfade, acceptable. f717-f725 crossfade to the person, acceptable. Person holds f726-f827, gap marker from about f760 to f826. Straighten f836-f864 is smooth. f875 dissolve step of 6.0 remains.
4. **Timing:** captions fit one line. Narration: see P0.
5. **Misleading:** with no narration, a muted-equivalent viewer sees "문자 입력 중, 일부 목뼈 마디 각도 변화" over two nearly identical skeletons with three dots and no statement that it is a comparison drawing. A small on-screen "비교 그림" tag would make the picture stand on its own.

## Other issues, in order
2. **Labels are tiny for the first 1.5 s of the split** (f313-f350: about 20 px text) and then grow to full size, and they shrink again at f700-f716. Hold them at full size for the whole split.
3. **Dots turn dark at f708-f717.** Fade them out in their own colour.
4. **The end of the straighten is a tight close-up with the phone and hands out of frame** (f856-f868), then the dissolve shows a small tilted skeleton that zooms up (f876-f896). The approved ending dissolved at matching size. Check this against the approved build; it looks like the earlier, weaker version of that transition.
5. **Gap marker and plumb line:** marker ends at f826, line starts at f836. Ten bare frames.
6. **Left half is the same picture as the earlier beats' neutral pose**, so for the first second of the split the eye has no cue which side to watch. The dots' pulse on "일부 목뼈 마디" will help once the narration is there.
7. Load beat, as above.

## Measured audio
-13.7 LUFS, true peak -2.5 dBFS, loudness range 4.8 LU. These numbers describe the SFX bed.

## Not checked
A human listen; phone playback; the cited paper; f0-f287; whether the dots sit on the named levels.
