"""Qwen3 Sohee re-synthesis for the listen calibration set. Run with the bake-off venv, same engine and instruction as b_format/synth.py:
  research/tts_bakeoff/venvs/mlx/bin/python factory/shorts/listen_synth.py <jobs.json> <out dir>      jobs: [{"name": ..., "text": ...}]"""
import json
import os
import sys
from pathlib import Path

B = '/Users/isaac/projects/verdict-kr/work/research/tts_bakeoff'
os.environ.update(HF_HOME=f'{B}/hf', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
sys.path.insert(0, B)
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from common import trim  # noqa: E402

FAST = "Tense, suspenseful documentary narration. Low, firm voice, fast and urgent pace with short pauses, crisp diction."

if __name__ == '__main__':
    from mlx_audio.tts.utils import load_model
    jobs = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    m = load_model('mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-6bit')

    def one(t):
        rs = list(m.generate_custom_voice(text=t, speaker='sohee', language='Korean', instruct=FAST))
        return np.concatenate([np.asarray(np.array(r.audio), np.float32).reshape(-1) for r in rs]), rs[0].sample_rate
    one('워밍업입니다.')
    for j in jobs:
        x, sr = one(j['text'])
        sf.write(out / f"{j['name']}.wav", trim(x, sr), sr)
        print('SYN', j['name'], round(len(x) / sr, 2), sr, flush=True)
