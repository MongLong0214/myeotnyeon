"""Mix recorded CC0 cues, room tone and a circular Earshot score for the tracheostomy edit (48 kHz, 30.000 s).
Adapted from ../../anat_rootcanal/production/audio.py. Every recording is checked against its saved
Freesound page (CC0 link) before use."""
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

EP = Path(__file__).resolve().parent.parent
CACHE = EP / 'production/.cache'
RATE = 48000; FPS = 21; N = 30 * RATE   # cue frames are on the 630-tick animation clock: 21 ticks per second over 30.000 s
LIBS = [EP / 'sfx_real/recordings', EP.parent / 'anat_wisdom/sfx_real/.sfx-work/recordings']
SCORE = EP.parent / 'anat_rootcanal/production/.cache/score'
linear = lambda db: 10 ** (np.asarray(db) / 20)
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
    avg = uniform_filter1d(np.mean(bed * bed, axis=1), RATE, mode='wrap')
    bed *= (linear(-23) / np.sqrt(avg))[:, None]
    notes = {k: sf.read(SCORE / f'pluck-{k}.wav', always_2d=True, dtype='float32')[0] for k in 'dfac'}
    # One pluck on each cut, a pickup before the airway opens, and a D that rings over the loop point.
    for i, (frame, note) in enumerate([(0, 'd'), (45, 'a'), (90, 'f'), (135, 'a'), (180, 'd'), (218, 'c'), (255, 'a'), (285, 'f'), (315, 'd'), (345, 'a'), (375, 'c'),
                                       (405, 'a'), (435, 'f'), (478, 'd'), (510, 'a'), (540, 'c'), (565, 'f'), (585, 'a'), (606, 'd')]):
        part = notes[note].copy(); part *= linear((-17.5, -21, -20, -22)[i % 4]) / np.max(abs(part))
        envelope(part, .009, .075)
        pos = round(frame / FPS * RATE); first = min(N - pos, len(part))
        bed[pos:pos + first] += part[:first]; bed[:len(part) - first] += part[first:]
    return bed

def room_tone():
    bed = np.zeros((N, 2)); clip = take('406512'); width = round(.85 * RATE)
    for i, offset in enumerate((75.8, 76.2, 76.5)):
        t = round(i * N / 3); end = round((i + 1) * N / 3); n = end - t + width; s = round(offset * RATE)
        part = filtered(clip[s:s + n], (68, 3550)); part *= linear(-41) / rms(part)
        envelope(part, width / RATE, width / RATE)
        first = min(n, N - t); bed[t:t + first] += part[:first]; bed[:n - first] += part[first:]
    return bed

# key: recording, target rms dB, passband, attack, release
TREAT = {'incision': ('593682', -22, (300, 9000), .03, .09), 'tissue': ('211605', -23, (135, 5100), .02, .08),
         'metal': ('155913', -25, (280, 8500), .004, .04), 'tie': ('563779', -24, (300, 8000), .03, .1),
         'drape': ('481075', -25, (200, 9000), .04, .12), 'coupling': ('686167', -19, (250, 10000), .002, .05),
         'air': ('703025', -25, (90, 7000), .2, .6)}
# (first frame, end frame, cue). The ventilator breath wraps the loop so that frame 0 is already sounding.
CUES = [(192, 206, 'drape'), (198, 233, 'incision'), (256, 266, 'metal'), (262, 306, 'tissue'), (322, 352, 'tissue'), (352, 362, 'metal'),
        (377, 386, 'metal'), (385, 401, 'tissue'), (432, 443, 'incision'), (449, 457, 'metal'), (456, 487, 'incision'), (489, 506, 'tissue'), (518, 540, 'tissue'),
        (540, 550, 'drape'), (552, 559, 'coupling'), (558, 565, 'coupling'), (578, 596, 'tie'), (565, 810, 'air')]

def window(clip, dur, k):
    """Pick the k-th loudest non-overlapping window of the recording."""
    n = round(dur * RATE); mono = clip.mean(axis=1)
    p = uniform_filter1d(mono * mono, n)[n // 2:len(mono) - n // 2:max(1, n // 4)]
    order = np.argsort(p)[::-1]; chosen = []
    for o in order:
        s = o * max(1, n // 4)
        if all(abs(s - c) >= n for c in chosen): chosen.append(s)
        if len(chosen) > k: break
    return clip[chosen[min(k, len(chosen) - 1)]:][:n]

def effects():
    bus = np.zeros((N, 2)); count = {}; log = []
    for f0, f1, cue in CUES:
        key, level, band, attack, release = TREAT[cue]
        dur = (f1 - f0) / FPS; k = count.get(cue, 0); count[cue] = k + 1
        clip = take(key)
        if cue == 'air':
            s = round(4.0 * RATE); src = clip[s:s + round(dur * RATE)]
        elif cue == 'coupling': src = clip[:round(max(dur, .3) * RATE)]
        else: src = window(clip, dur, k)
        x = filtered(src.mean(axis=1), band)
        bound = rms(x) * 3.1; x = bound * np.tanh(x / max(bound, 1e-9)); x *= linear(level) / rms(x)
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
    depth = np.clip((10 * np.log10(np.maximum(held, 1e-12)) + 34) / 2.6, 0, 5.5)
    depth = uniform_filter1d(depth, round(.18 * RATE), mode='wrap')
    music = score() * linear(-depth)[:, None]
    program = music + sfx + ambient
    wav = CACHE / 'trach-mix.wav'; dest = CACHE / 'trach-audio.m4a'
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
    else: raise ValueError(m)
    first = program[:round(.1 * RATE)] * linear(gain)
    seg = np.sqrt(uniform_filter1d(np.mean((music * linear(gain)) ** 2, axis=1), round(.1 * RATE), mode='wrap'))
    metrics = dict(sample_rate=RATE, samples=N, integrated_lufs=float(m['input_i']), true_peak_dbtp=float(m['input_tp']),
                   maximum_duck_db=float(depth.max()), music_min_100ms_rms_db=float(20 * np.log10(seg.min())),
                   first_100ms_rms_db=float(20 * np.log10(rms(first))), peak=float(np.max(abs(program * linear(gain)))),
                   cues=log, recordings=USED)
    (EP / 'production/audio_metrics.json').write_text(json.dumps(metrics, indent=1))
    print(json.dumps({k: v for k, v in metrics.items() if k not in ('cues', 'recordings')}, indent=1))

if __name__ == '__main__': main()
