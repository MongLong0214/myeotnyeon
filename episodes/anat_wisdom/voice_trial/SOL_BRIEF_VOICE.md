# Sol: a narration voice that sounds like a real person (voice samples, NO rendering)

The owner: "나레이션이 별로다, 실제 사람처럼 하고 싶어." The current Qwen3-TTS CustomVoice "Sohee" (via anat_kit/layout/narration.py) sounds synthetic.
Script: the narration lines of ../astra_surgery/episode.json (the surgery episode).

Produce candidate voices for the FIRST 3 lines, each as a separate wav/m4a, then rank them. Constraint: commercial use must be allowed (no non-commercial licences such as CC-BY-NC weights), and it must run locally or with a key we already have. Do not sign up for anything.
1. **Qwen3-TTS (already installed):**
   - Try every Korean-capable speaker.
   - Use instruction or style control for a natural documentary narrator: conversational, varied pitch, natural breaths, slightly slower and warmer, with emphasis on the key words.
   - Try the Base model's voice-clone mode ONLY with a reference voice whose licence permits it. If none is available, skip it.
2. **Other locally runnable, commercially licensed Korean TTS:** e.g. MeloTTS (MIT), GPT-SoVITS (MIT code; needs a licensed reference), CosyVoice2 (Apache-2.0; check the weights licence), IndexTTS2 (check its licence), Zonos (Apache-2.0; check Korean support). Verify each licence from the source repo before use, and skip anything non-commercial.
3. **Post-processing that adds realism:** a room tone touch, de-essing, light compression, and natural pauses from punctuation.

Use the kit venv /Users/isaac/projects/verdict-kr/work/.venv, or a new venv inside this folder. Keep CPU and GPU use polite (nice -n 10). Astra is rendering on this machine; never kill other processes.

Output:
- samples/NN_<engine>_<voice>.m4a
- compare.m4a: the top 4 back to back, each announced by a 0.3 s gap
- VOICE_REPORT.md, 15 lines or fewer: engines tried, licence verdicts with links, your ranking, and what a paid service (ElevenLabs, Typecast, Naver Clova) would need from the owner (an account or key) and what it would cost, if local options can't sound human.
