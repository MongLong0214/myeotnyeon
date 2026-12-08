"""Mix recorded CC0 cues, room tone and the circular score for a plan (48 kHz, the plan's duration_s, 30.000 s by default). Cues follow the plan's actions.
Every recording is checked against its saved Freesound page (CC0 link) before use."""
import hashlib
import json
import re
import subprocess
from functools import lru_cache
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, correlate, sosfilt

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths
from state import State
import soundcheck
CACHE = paths.CACHE; ST = State()
RATE = 48000; FPS = 30; N = ST.N * RATE // FPS   # cue frames are output frames; N is the film's length in samples (30 s unless the plan says duration_s)
LOOP_MAX = 30 * RATE     # the drone recording holds about 50 s: a longer film repeats a loop of at most 30 s, each seamless on its own
LIBS = [paths.SRC / 'episodes/anat_cavity/sfx_real/recordings', paths.SRC / 'episodes/anat_wisdom/sfx_real/.sfx-work/recordings', paths.SRC / 'anat_kit/assets/sfx_cc0', paths.KIT / 'assets/sfx_cc0']   # copied, with their saved Freesound pages, from the wisdom-tooth and ingrown-toenail libraries
SCORE = paths.SRC / 'episodes/anat_rootcanal/production/.cache/score'
linear = lambda db: 10 ** (np.asarray(db) / 20)
try:      # a set may ask for the quiet pad instead of the drone under its films (view.score = 'pad')
    import json as _json, parts as _P
    SCORE_KIND = ((_P.record(_json.loads(paths.PLAN.read_text())).get('need') or {}).get('view') or {}).get('score') or 'pad'      # the quiet pad under every set unless it asks for the drone (owner, 8 Dec 2026: a fitting, quiet BGM; the drone reads as 'a low ominous drone')
except Exception: SCORE_KIND = 'pad'
rms = lambda x: float(np.sqrt(np.mean(x * x)))
def filtered(x, limits):
    return sosfilt(butter(2, limits, fs=RATE, btype='bandpass', output='sos'), x, axis=0)

USED = {}
@lru_cache(None)
def take(key):
    path = next(lib / f'{key}.mp3' for lib in LIBS if (lib / f'{key}.mp3').exists())
    page = path.with_suffix('.html').read_text()
    if len(re.findall(r'creativecommons\.org/publicdomain/zero/1\.0/', page)) < 1 or re.search(r'creativecommons\.org/licenses/', page):
        raise ValueError(f'Licence check failed for {key}')
    USED[key] = hashlib.sha256(path.read_bytes()).hexdigest()
    data = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-ar', str(RATE), '-ac', '2', '-f', 'f32le', '-'])
    return np.frombuffer(data, np.float32).reshape(-1, 2).copy()

def envelope(x, attack, release):
    for count, rev in ((round(attack * RATE), False), (round(release * RATE), True)):
        n = min(len(x), count)
        if n:
            r = (.5 - .5 * np.cos(np.linspace(0, np.pi, n)))[:, None]
            if rev: x[-n:] *= r[::-1]
            else: x[:n] *= r

def score():
    """The circular bed, a whole number of seamless loops of at most 30 s (one loop for a 30 s film), with a pluck on each caption change."""
    pad = SCORE_KIND != 'drone'
    if pad:      # music, and quieter than the drone was: it lies under the film (owner, 8 Dec 2026: "Bgm을 좀 어울리는걸 은은하게 깔아")
        import bgm
        bed = bgm.pad(N, RATE).astype('float64'); bed *= linear(-35) / rms(bed)
    else:
        k = -(-N // LOOP_MAX); L = -(-N // k)
        bed = np.tile(loop_bed(L), (k, 1))[:N]
        avg = uniform_filter1d(np.mean(bed * bed, axis=1), RATE, mode='wrap')
        bed *= (linear(-27) / np.sqrt(avg))[:, None]
    notes = {k: sf.read(SCORE / f'pluck-{k}.wav', always_2d=True, dtype='float32')[0] for k in 'dfac'}
    # One pluck on each caption change and midway through each step, a D that rings over the loop point.
    marks = sorted(set([c[0] for c in ST.cues] + [(x + y) // 2 for x, y in zip(ST.starts, ST.ends)]))
    for i, (frame, note) in enumerate(zip(marks, 'dafadcafdacafdafcadfa' * (3 + len(marks) // 21))):
        pos = round(frame / FPS * RATE)
        if pad:      # a pluck is a note of the chord under it, and sits back
            fits = [x for x in 'dfac' if dict(d=2, f=5, a=9, c=0)[x] in bgm.chord_at(pos, N, RATE)]
            if note not in fits: note = fits[i % len(fits)]
        part = notes[note].copy(); part *= linear((-17.5, -21, -20, -22)[i % 4] - (5 if pad else 0)) / np.max(abs(part))
        envelope(part, .009, .075)
        first = min(N - pos, len(part))
        bed[pos:pos + first] += part[:first]; bed[:len(part) - first] += part[first:]
    return bed

def loop_bed(N):
    x, sr = sf.read(SCORE / 'drone.wav', always_2d=True, dtype='float32'); assert sr == RATE
    x = filtered(x, (62, 4100))
    start = 2 * RATE; overlap = RATE; margin = round(.016 * RATE)
    head = x[start:start + overlap].mean(axis=1)
    tail = x[start + N - margin:start + N + overlap + margin].mean(axis=1)
    offset = np.argmax(correlate(tail, head, mode='valid', method='fft')) - margin
    ix = start + np.arange(N + overlap) * (1 + offset / N)
    base = np.floor(ix).astype(int); frac = (ix - base)[:, None]
    raw = x[base] * (1 - frac) + x[base + 1] * frac
    bed = raw[:N].copy()
    w = (.5 - .5 * np.cos(np.linspace(0, np.pi, overlap)))[:, None]
    bed[:overlap] = raw[N:] * (1 - w) + raw[:overlap] * w
    return bed

def room_tone():
    bed = np.zeros((N, 2)); clip = take('406512'); width = round(.85 * RATE)
    pieces = max(3, round(N / (10 * RATE)))      # three of 10 s in a 30 s film, as before; a longer film takes a piece for every 10 s
    for i, offset in enumerate((75.8, 76.2, 76.5) * (pieces // 3)):
        t = round(i * N / pieces); end = round((i + 1) * N / pieces); n = end - t + width; s = round(offset * RATE)
        part = filtered(clip[s:s + n], (68, 3550)); part *= linear(-41) / rms(part)
        envelope(part, width / RATE, width / RATE)
        first = min(n, N - t); bed[t:t + first] += part[:first]; bed[:n - first] += part[first:]
    return bed

# key: recording, target rms dB, passband, attack, release (the recording of each cue is soundcheck.RECORDINGS: one table, so the check and the mix cannot disagree)
_TREAT = {'gurgle': (-18, (120, 6000), .03, .12), 'rush': (-19, (300, 7200), .06, .12), 'fizz': (-24, (1500, 12000), .1, .2), 'wet': (-22, (135, 5100), .02, .08),
          'heart': (-23, (38, 160), .30, 1.2), 'sizzle': (-27, (2500, 12000), .02, .15), 'pop': (-18, (250, 5500), .002, .07), 'weld': (-27, (135, 3800), .05, .25),
          'dab': (-28, (300, 5500), .03, .12), 'tick': (-33, (1500, 8000), .002, .05),
          'slice': (-23, (140, 6500), .008, .08), 'fibres': (-25, (220, 5600), .05, .22),
          'drill': (-27, (180, 9000), .06, .25), 'pierce': (-34, (300, 7000), .004, .08), 'snap': (-25, (400, 8000), .002, .06)}
TREAT = {k: (soundcheck.RECORDINGS[k], *v) for k, v in _TREAT.items()}
VARY = ((1.00, 0.), (1.05, -1.5), (.95, 1.), (1.08, -2.))      # per use of a recording: pitch factor and level change in dB, so no sound is played the same way twice
# Cues from the plan: each surge is a rush with a gurgle under it and a fizz as it falls back; quiet gurgles while the contents only slosh.
CUES = ST.sound_cues()

def window(clip, dur, k):
    """Pick the k-th loudest non-overlapping window of the recording."""
    n = round(dur * RATE)
    if len(clip) < n + RATE:                      # a long hold of a short recording: run it back and forth, which has no seam
        clip = np.concatenate([clip, clip[::-1]] * (1 + (n + RATE) // (2 * len(clip))))
    mono = clip.mean(axis=1)
    p = uniform_filter1d(mono * mono, n)[n // 2:len(mono) - n // 2:max(1, n // 4)]
    order = np.argsort(p)[::-1]; chosen = []
    for o in order:
        s = o * max(1, n // 4)
        if all(abs(s - c) >= n for c in chosen): chosen.append(s)
        if len(chosen) > k: break
    return clip[chosen[min(k, len(chosen) - 1)]:][:n]

def heart_offset(clip):
    """Samples into the heartbeat recording at which the film starts, so one of its beats falls on the first peak of the picture's throb (nail_timeline.pulse)."""
    from scipy.signal import find_peaks
    peak = (getattr(ST.T, 'PULSE_PHASE', 6) + .5 * getattr(ST.T, 'PULSE_PERIOD', 27)) / FPS if hasattr(ST, 'T') else .95
    env = uniform_filter1d(abs(filtered(clip.mean(axis=1), (38, 160))), round(.04 * RATE))
    peaks, _ = find_peaks(env, height=.5 * env.max(), distance=round(.9 * RATE))
    t0 = next(p / RATE for p in peaks if p / RATE >= peak)
    return round((t0 - peak) * RATE)

def effects():
    bus = np.zeros((N, 2)); count = {}; log = []
    for f0, f1, cue in CUES:
        key, level, band, attack, release = TREAT[cue]
        dur = (f1 - f0) / FPS; k = count.get(key, 0); count[key] = k + 1
        pitch, shift = VARY[k % len(VARY)] if cue != 'heart' else VARY[0]
        clip = take(key)
        if cue == 'heart':       # one continuous passage: the recording's own beats, aligned to the throb; it is one use of the recording
            from cue_audio import periodic
            src = periodic(clip, ST, f0, f1, ST.T.PULSE_PERIOD, ST.T.PULSE_PHASE, RATE)
        elif cue in ('fizz', 'sizzle'):       # one squirt, run back and forth, makes a steady hiss
            seg = window(clip, .5, k); src = np.concatenate([seg, seg[::-1]] * (1 + round(dur * RATE) // (2 * len(seg))))[:round(dur * RATE)]
        else: src = window(clip, max(dur, .3) * pitch, k)
        mono = src.mean(axis=1)
        if pitch != 1: mono = np.interp(np.linspace(0, len(mono) - 1, round(len(mono) / pitch)), np.arange(len(mono)), mono)
        x = filtered(mono, band)
        bound = rms(x) * 3.1; x = bound * np.tanh(x / max(bound, 1e-9)); x *= linear(level + shift) / rms(x)
        pan = (.08, -.1, .05)[k % 3]; st = x[:, None] * np.sqrt([1 - pan, 1 + pan])
        envelope(st, attack, release)
        start = round(f0 / FPS * RATE)
        idx = (start + np.arange(len(st))) % N
        np.add.at(bus, idx, st)
        log.append(dict(cue=cue, recording=key, f0=f0, f1=f1))
    return bus, log

def loudness(path):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-af', 'loudnorm=I=-14:TP=-1.5:print_format=json', '-f', 'null', '-'], capture_output=True, text=True, check=True)
    return json.loads(re.search(r'\{[^{}]+"input_i"[^{}]+\}', p.stderr, re.S)[0])

def main():
    sfx, log = effects(); ambient = room_tone()
    power = uniform_filter1d(np.mean(sfx * sfx, axis=1), round(.055 * RATE), mode='wrap')
    held = maximum_filter1d(power, round(.15 * RATE), mode='wrap')
    depth = np.clip((10 * np.log10(np.maximum(held, 1e-12)) + 44) / 2.0, 0, 11.0)
    depth = uniform_filter1d(depth, round(.18 * RATE), mode='wrap')
    music = score() * linear(-depth)[:, None]
    program = music + sfx + ambient
    wav = CACHE / 'mix.wav'; dest = CACHE / 'audio.m4a'
    np.save(CACHE / 'sfx.npy', sfx.astype('f'))
    sf.write(wav, program, RATE, subtype='FLOAT')
    gain = -14 - float(loudness(wav)['input_i'])
    for attempt in range(14):
        sf.write(wav, program * linear(gain), RATE, subtype='PCM_24')
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', str(wav), '-c:a', 'aac', '-b:a', '320k', str(dest)], check=True)
        m = loudness(dest); error = -14 - float(m['input_i'])
        if abs(error) < .05 and float(m['input_tp']) <= -1.5: break
        if float(m['input_tp']) > -1.5:
            ceiling = linear(-2.8 - gain)
            allowance = np.maximum(ceiling - np.max(abs(ambient + music), axis=1), .004)
            sfx = allowance[:, None] * np.tanh(sfx / allowance[:, None]); program = ambient + music + sfx
        gain += error
    else:
        # A long film whose sound is sparse (soundcheck) takes its loudness from the score, so the gain that brings it to -14 LUFS lifts the score's plucks over the true-peak
        # ceiling, which limiting the effects alone cannot fix. Only then are the score's own peaks softened as well; a film that met the limits above never comes here.
        music0 = music; sfx0 = sfx
        for attempt in range(14):
            ceiling = linear(-3.2 - gain)
            bed = ceiling * np.tanh((ambient + music0) / ceiling); music = bed - ambient
            allowance = np.maximum(ceiling - np.max(abs(bed), axis=1), .004)
            sfx = allowance[:, None] * np.tanh(sfx0 / allowance[:, None]); program = bed + sfx
            sf.write(wav, program * linear(gain), RATE, subtype='PCM_24')
            subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', str(wav), '-c:a', 'aac', '-b:a', '320k', str(dest)], check=True)
            m = loudness(dest); error = -14 - float(m['input_i'])
            if abs(error) < .05 and float(m['input_tp']) <= -1.5: break
            gain += error
        else: raise ValueError(m)
    first = program[:round(.1 * RATE)] * linear(gain)
    seg = np.sqrt(uniform_filter1d(np.mean((music * linear(gain)) ** 2, axis=1), round(.1 * RATE), mode='wrap'))
    metrics = dict(sample_rate=RATE, samples=N, integrated_lufs=float(m['input_i']), true_peak_dbtp=float(m['input_tp']),
                   maximum_duck_db=float(depth.max()), music_min_100ms_rms_db=float(20 * np.log10(seg.min())),
                   first_100ms_rms_db=float(20 * np.log10(rms(first))), peak=float(np.max(abs(program * linear(gain)))),
                   cues=log, recordings=USED)
    (paths.OUT / 'audio_metrics.json').write_text(json.dumps(metrics, indent=1))
    print(json.dumps({k: v for k, v in metrics.items() if k not in ('cues', 'recordings')}, indent=1))

if __name__ == '__main__': main()
