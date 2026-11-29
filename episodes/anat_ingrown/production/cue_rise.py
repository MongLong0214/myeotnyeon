"""Level rise at each cue start on an audio or movie file, measured as post_master.py does: python cue_rise.py FILE"""
import json, subprocess, sys
import numpy as np
pcm = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-ac', '1', '-ar', '48000', '-f', 'f32le', '-']), np.float32)
hp = pcm - np.convolve(pcm, np.ones(480) / 480, 'same')
low = []
for c in json.load(open('audio_metrics.json'))['cues']:
    s0 = round(c['f0'] / 30 * 48000)
    if s0 < 7200: continue
    b = float(np.sqrt(np.mean(hp[s0 - 7200:s0] ** 2)) + 1e-9); a = float(np.sqrt(np.mean(hp[s0 + 480:s0 + 7680] ** 2)) + 1e-9)
    r = 20 * np.log10(a / b); low.append((round(r, 1), c['cue'], c['f0']))
print('min %.1f  below3: %s' % (min(low)[0], [x for x in low if x[0] < 3]))
print(' '.join(f'{c}{f}:{r}' for r, c, f in low))
