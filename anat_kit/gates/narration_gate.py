#!/usr/bin/env python3
"""usage: python narration_gate.py EPISODE_DIR -> JSON, exit 1 on fail. Whisper (mlx large-v3-turbo, local) transcript vs the script (CER <= 8 %), caption/narration sync, pauses <= 0.2 s inside a line."""
import sys, os, json; os.environ.update(HF_HUB_OFFLINE='1')
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import checks
import mlx_whisper
E = sys.argv[1]; ep = json.load(open(E + '/episode.json')); lines = json.load(open(E + '/audio/narration.json'))
M = str(next(Path('/Users/isaac/.cache/huggingface/hub/models--mlx-community--whisper-large-v3-turbo/snapshots').glob('*/weights.safetensors')).parent)
hyp = [mlx_whisper.transcribe(E + '/audio/' + l['file'], path_or_hf_repo=M, language='ko', temperature=0, condition_on_previous_text=False, verbose=None)['text'].strip() for l in lines]
ok1, r1 = checks.narration_wer([(l['text'], h) for l, h in zip(lines, hyp)]); ok2, r2 = checks.narration_sync(lines, ep['beats'])
gaps = []
for l in lines:
    x, sr = sf.read(E + '/audio/' + l['file'], dtype='float32'); x = x.reshape(-1) if x.ndim == 1 else x.mean(1); w = int(sr * 0.01); n = len(x) // w; q = 20 * np.log10(np.sqrt(np.mean(x[:n * w].reshape(-1, w) ** 2, 1)) + 1e-9) < -42
    run = best = 0
    for v in q[int(0.05 * 100):-int(0.05 * 100)]: run = run + 1 if v else 0; best = max(best, run)
    if best * 0.01 > 0.2: gaps.append((l['line'], round(best * 0.01, 2)))
# final-mix listen flags (owner/CEO: Whisper disagreeing is a signal, not a verdict): transcribe every narration window of the FINAL MIX (argv[2], an mp4/wav) at temperature 0 and 0.4 and flag every
# lexicon target (episode.json "lexicon_heard": "씨짜|C짜", "하중", ...) that is not heard in its line. Flags go to a HUMAN LISTEN; they never fail the gate.
mix = {}
if len(sys.argv) > 2:
    import subprocess, tempfile, re
    wav = tempfile.mktemp(suffix='.wav'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sys.argv[2], '-ac', '1', '-ar', '16000', wav], check=True); y, sr = sf.read(wav, dtype='float32'); T = ep.get('lexicon_heard', []); flags = []; rows = []
    norm = lambda s: re.sub(r'[\s,.?!]', '', s)
    for l in lines:
        seg = y[max(0, int((l['start'] - 0.1) * sr)):int((l['end'] + 0.1) * sr)]; p = wav + '_seg.wav'; sf.write(p, seg, sr)
        h = [mlx_whisper.transcribe(p, path_or_hf_repo=M, language='ko', temperature=t, condition_on_previous_text=False, verbose=None)['text'].strip() for t in (0, 0.4)]; rows.append({'line': l['line'], 'heard_t0': h[0], 'heard_t04': h[1]})
        for t in T:
            alts = [norm(a) for a in t.split('|')]
            if any(a in norm(l['text'].replace('-', '')) or a in norm(ep['narration'][l['line']]['text']) for a in alts) or any(re.sub('C', '씨', a) in norm(ep['narration'][l['line']]['text']) for a in alts):
                if not all(any(a in norm(x) for a in alts) for x in h): flags.append({'line': l['line'], 'target': t, 'heard_t0': h[0], 'heard_t04': h[1]})
    mix = {'source': sys.argv[2], 'lines': rows, 'listen_flags': flags, 'note': 'flags are for a human listen, not a failure'}
out = {'wer': {'ok': ok1, **r1, 'heard': hyp}, 'sync': {'ok': ok2, **r2}, 'pauses': {'ok': not gaps, 'over_0.2s': gaps}, 'final_mix': mix}; out['pass'] = ok1 and ok2 and not gaps
print(json.dumps(out, ensure_ascii=False, indent=1)); sys.exit(0 if out['pass'] else 1)
