"""Automated listening QA: what a human listener would catch in a short's audio, as PASS/FAIL rows with evidence.
  python -m factory.shorts.listen <episode|pkg dir> [--out DIR] [--no-mos]      (run with work/.venv)
Checks (ko calibrated; other locales run the same rows but never grant the audio sign-off):
  content    two independent recognitions (whisper large-v3-turbo + whisper-small), normalized CER, words BOTH miss, Latin-letter leak
  alignment  dropped / extra / doubled (text + acoustic self-repeat) syllables, cut-off ending
  signal     clipping, line loudness, internal silence > 0.35 s, abrupt edges / clicks, looped-grain glitches, final LUFS and true peak
  mix        narration-to-SFX ratio while speech runs, words masked by SFX (recognition of the mix vs the clean narration)
  pace       syllables per second per line
  naturalness UTMOS22 (English-trained, local torch venv): reported always; blocking only if the calibration shows it separates defects
Every threshold lives in THRESH. factory/shorts/listen_calibration.json records how each one did on the defect set
(factory/shorts/listen_calib.py); the sign-off in qa/gate.py accepts a listen pass only when that record matches THRESH."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
from factory.shorts.core import BF, PKG, ROOT, say, sino, units  # noqa: E402

CALIB = Path(__file__).with_name('listen_calibration.json')
HUB = Path('/Users/isaac/.cache/huggingface/hub')
MODELS = {'turbo': 'models--mlx-community--whisper-large-v3-turbo', 'small': 'models--mlx-community--whisper-small-mlx'}
MOS_PY = ROOT / 'research/tts_bakeoff/venvs/melo/bin/python'
MOS_HUB = ROOT / 'research/tts_bakeoff/torch_hub'

THRESH = dict(
    cer=.08,                 # a line fails when BOTH recognitions are above this (voice.LIMIT['ko'])
    word_miss=.3,            # a script word is missed by a recognition when >= this share of its syllables differ (one wrong syllable in <= 3)
    run_min=2,               # dropped / extra run (syllables) that counts
    clip_run=3,              # consecutive samples at full scale
    clip_level=.995,
    lufs=-14.0, lufs_tol=1.5, tp_max=-1.0,
    line_lu_dev=7.0,         # a line this many LU off the episode median is a level jump (shipped lines: p95 4.3, p99 6.4)
    gap_s=.35, gap_floor_db=35.0,   # internal silence: frames this far under the line's loud level
    edge_start=.6, edge_end=.2,  # first / last 2 ms of sound as a share of the line peak (a clean stop is < .05, a cut mid-vowel > .3)
    click=2.5, click_abs=.04,    # 2nd-difference jump over its neighbours' largest; and its absolute size
    repeat=.92,              # acoustic self-repeat score (0..1): doubled syllable or looped grain
    pace_lo=5.8, pace_hi=7.0, pace_abs_s=.35,   # house 6.2-6.6 plus a tolerance band; a line within this many seconds of its house duration passes (short lines)
    mix_margin_db=10.0, mix_min_s=.40,  # speech must exceed SFX/music by this much; breaches shorter than this are SFX hits (shipped lines have them up to .3 s)
    mix_mask_extra=.06,      # CER of the mix may exceed the clean CER by this much
    mos_min=1.6,             # UTMOS floor (Sohee baseline 2.2-2.6, English-trained)
)
SR = 48000


def thresh_sha():
    return hashlib.sha256(json.dumps(THRESH, sort_keys=True).encode()).hexdigest()[:16]


# ----------------------------------------------------------------------------- audio helpers
def load(path):
    x, sr = sf.read(str(path), dtype='float32', always_2d=True)
    return x.mean(1), sr


def rs(x, a, b):
    return signal.resample_poly(x, b, a).astype(np.float32) if a != b else x


def frames_db(x, sr, hop=.01):
    n = int(sr * hop)
    k = len(x) // n
    f = x[:k * n].reshape(k, n)
    return 10 * np.log10(np.mean(f ** 2, 1) + 1e-12)


def active(x, sr, floor_db=30.0):
    """(first, last, mask) of loud frames: frames within floor_db of the 95th percentile level"""
    d = frames_db(x, sr)
    ref = np.percentile(d, 95)
    m = d > max(ref - floor_db, -75)
    idx = np.flatnonzero(m)
    return (int(idx[0]), int(idx[-1]), m, d, ref) if len(idx) else (0, 0, m, d, ref)


def kweight(x, sr):
    def biq(b, a):
        return b, a
    A = 10 ** (3.999843853973347 / 40)
    w0 = 2 * np.pi * 1681.974450955533 / sr
    al = np.sin(w0) / (2 * .7071752369554196)
    c = np.cos(w0)
    sa = 2 * np.sqrt(A) * al
    b1 = [A * ((A + 1) + (A - 1) * c + sa), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - sa)]
    a1 = [(A + 1) - (A - 1) * c + sa, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - sa]
    w0 = 2 * np.pi * 38.13547087602444 / sr
    al = np.sin(w0) / (2 * .5003270373238773)
    c = np.cos(w0)
    b2 = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    a2 = [1 + al, -2 * c, 1 - al]
    y = signal.lfilter(np.array(b1) / a1[0], np.array(a1) / a1[0], x)
    return signal.lfilter(np.array(b2) / a2[0], np.array(a2) / a2[0], y)


def lufs(x, sr):
    """BS.1770 integrated loudness (mono), 400 ms blocks, 75% overlap, -70 abs / -10 rel gates; short clips use the plain mean"""
    y = kweight(x.astype(np.float64), sr)
    n, hop = int(.4 * sr), int(.1 * sr)
    if len(y) < n + hop:
        return float(-.691 + 10 * np.log10(np.mean(y ** 2) + 1e-12))
    z = np.array([np.mean(y[i:i + n] ** 2) for i in range(0, len(y) - n + 1, hop)])
    l = -.691 + 10 * np.log10(z + 1e-12)
    g = z[l > -70]
    if not len(g):
        return -70.0
    rel = -.691 + 10 * np.log10(g.mean()) - 10
    g = z[l > rel]
    return float(-.691 + 10 * np.log10(g.mean())) if len(g) else -70.0


def logmel(x16, n_mels=40, n_fft=400, hop=160):
    f, t, S = signal.stft(x16, 16000, nperseg=n_fft, noverlap=n_fft - hop, boundary=None, padded=False)
    P = np.abs(S) ** 2
    mel = lambda h: 2595 * np.log10(1 + h / 700)
    pts = np.linspace(mel(60), mel(7600), n_mels + 2)
    hz = 700 * (10 ** (pts / 2595) - 1)
    W = np.zeros((n_mels, len(f)))
    for i in range(n_mels):
        lo, c, hi = hz[i:i + 3]
        W[i] = np.clip(np.minimum((f - lo) / (c - lo), (hi - f) / (hi - c)), 0, None)
    return np.log(W @ P + 1e-8).T          # (frames, mels)


# ----------------------------------------------------------------------------- text
def km(t):
    return re.sub(r'(?i)(?<![a-z])(km|㎞|킬로미터|킬로)(?![a-z])', '킬로미터', t)


def script_words(tts):
    """Hangul-only words of the script reading, in order (numbers, km and A/B/C already spoken)"""
    return [w for w in (re.sub('[^가-힣]', '', x) for x in say(km(tts), 'ko').split()) if w]


def hyp_variants(t):
    """a transcript's digits read two ways (say(): native before counters; all-sino: 70대 -> 칠십 대): the closer one is used"""
    t = km(t)
    sin = re.sub(r'\d[\d,]*', lambda m: ' ' + sino(int(m.group(0).replace(',', ''))) + ' ', t)
    return [re.sub('[^가-힣]', '', say(t, 'ko')), re.sub('[^가-힣]', '', say(sin, 'ko'))]


def hyp_syll(t):
    return hyp_variants(t)[0]


def align(ref, hyp):
    """Levenshtein ops: list of (op, ref_i, hyp_j) with op in = s d i; indexes of the consumed symbol (-1 when none)"""
    n, m = len(ref), len(hyp)
    D = np.zeros((n + 1, m + 1), int)
    D[:, 0] = range(n + 1)
    D[0, :] = range(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i, j] = min(D[i - 1, j] + 1, D[i, j - 1] + 1, D[i - 1, j - 1] + (ref[i - 1] != hyp[j - 1]))
    ops, i, j = [], n, m
    while i or j:
        if i and j and D[i, j] == D[i - 1, j - 1] + (ref[i - 1] != hyp[j - 1]):
            ops.append(('=' if ref[i - 1] == hyp[j - 1] else 's', i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i and D[i, j] == D[i - 1, j] + 1:
            ops.append(('d', i - 1, -1))
            i -= 1
        else:
            ops.append(('i', -1, j - 1))
            j -= 1
    return ops[::-1], int(D[n, m])


def runs(ops, kind):
    out, cur = [], []
    for o in ops:
        if o[0] == kind:
            cur.append(o)
        elif cur:
            out.append(cur)
            cur = []
    return out + ([cur] if cur else [])


def compare(words, heard):
    """script words vs one recognition -> dict(cer, missed words, dropped runs, extra runs, repeats)"""
    ref = ''.join(words)
    ops, dist, hyp = min(((*align(ref, h), h) for h in hyp_variants(heard)), key=lambda z: z[1])
    bounds, k = [], 0
    for w in words:
        bounds.append((k, k + len(w)))
        k += len(w)
    wrong = {i for o, i, _ in ops if o in 'sd'}
    missed = [w for w, (a, b) in zip(words, bounds) if sum(1 for i in range(a, b) if i in wrong) / len(w) >= THRESH['word_miss']]
    dropped = [''.join(ref[o[1]] for o in r) for r in runs(ops, 'd') if len(r) >= THRESH['run_min']]
    extra, rep = [], []
    for r in runs(ops, 'i'):
        s = ''.join(hyp[o[2]] for o in r)
        a, b = r[0][2], r[-1][2] + 1
        if len(s) >= 1 and (hyp[a - len(s):a] == s or hyp[b:b + len(s)] == s) and s * 2 not in ref:
            rep.append(s)
        elif len(s) >= THRESH['run_min']:
            extra.append(s)
    tail = sum(1 for o, i, _ in ops if i >= len(ref) - 2 and o != '=')
    return dict(cer=dist / max(1, len(ref)), tail_bad=tail, missed=missed, dropped=dropped, extra=extra, repeat=rep, hyp=hyp)


def latin_leak(tts, heard):
    ref = say(km(tts), 'ko')
    if re.search('[A-Za-z]', ref):
        return []
    return re.findall('[A-Za-z]+', say(km(heard), 'ko'))      # say() turns a lone A/B/C into its Korean letter name, as it does for the script


# ----------------------------------------------------------------------------- recognition (cached)
class Asr:
    def __init__(self, cache_file=None):
        self.cache_file = Path(cache_file) if cache_file else None
        self.cache = json.loads(self.cache_file.read_text()) if self.cache_file and self.cache_file.exists() else {}
        self.path = {}

    def model(self, name):
        if name not in self.path:
            self.path[name] = str(next((HUB / MODELS[name] / 'snapshots').glob('*/weights.*')).parent)
        return self.path[name]

    def __call__(self, name, x, sr, words=False):
        x16 = rs(np.asarray(x, np.float32), sr, 16000)
        key = f'{name}:{int(words)}:{hashlib.sha1(np.round(x16 * 32767).astype(np.int16).tobytes()).hexdigest()}'
        if key not in self.cache:
            import mlx_whisper
            r = mlx_whisper.transcribe(x16, path_or_hf_repo=self.model(name), language='ko', word_timestamps=words, temperature=0,
                                       condition_on_previous_text=False, verbose=None)
            self.cache[key] = dict(text=r['text'], words=[[w['word'], round(float(w['start']), 3), round(float(w['end']), 3)]
                                                          for s in r['segments'] for w in s.get('words', [])])
            if self.cache_file:
                self.cache_file.parent.mkdir(parents=True, exist_ok=True)
                self.cache_file.write_text(json.dumps(self.cache, ensure_ascii=False))
        return self.cache[key]


# ----------------------------------------------------------------------------- per-line measurements
def clicks(x):
    """worst single-sample jump: |2nd difference| over the largest 2nd difference among the neighbours within +-5 ms (itself excluded)"""
    from scipy.ndimage import maximum_filter1d
    d2 = np.abs(np.diff(x.astype(np.float64), 2))
    m = maximum_filter1d(d2, size=237, mode='constant')          # max over a 237-sample window; shifted +-122 it covers the 4..240 samples either side
    pad = np.zeros(122)
    nb = np.maximum(np.concatenate([pad, m[:-122]]), np.concatenate([m[122:], pad]))
    r = np.where(d2 > THRESH['click_abs'], d2 / (nb + 1e-4), 0)
    i = int(np.argmax(r))
    return float(r[i]), i / SR


def self_repeat(x, sr):
    """highest similarity between a 40-220 ms stretch of the log-mel pattern and the stretch right after it (stationary stretches are removed
    by taking each stretch minus its own time mean, so a held vowel does not count; a doubled syllable does)"""
    M = logmel(rs(x, sr, 16000))
    n = len(M)
    best, at = 0.0, 0.0
    for w in range(4, 23):
        for i in range(0, n - 2 * w):
            a, b = M[i:i + w], M[i + w:i + 2 * w]
            if a.std(0).mean() < .6:
                continue
            a, b = (a - a.mean(0)).ravel(), (b - b.mean(0)).ravel()
            s = float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
            if s > best:
                best, at = s, i * .01
    return best, at


def measure_line(x, sr, tts):
    f, l, m, d, ref = active(x, sr)
    dur = (l - f + 1) * .01
    mx, run, at = 0, 0, 0
    for k in range(f, l + 1):          # internal silence
        if not m[k]:
            run += 1
            if run > mx:
                mx, at = run, k - run + 1
        else:
            run = 0
    peak = float(np.abs(x).max() + 1e-9)
    hot = np.abs(x) >= THRESH['clip_level']
    e = np.flatnonzero(np.diff(np.concatenate([[0], hot.astype(int), [0]])))
    nclip = int(sum(1 for a, b in zip(e[::2], e[1::2]) if b - a >= THRESH['clip_run']))
    ce, cat = clicks(x)
    rp, rat = self_repeat(x, sr) if dur < 8 else (0.0, 0.0)
    snd = np.flatnonzero(np.abs(x) > .02 * peak)       # first and last sound sample: how hard does speech start and stop
    n2 = int(sr * .002)
    es = float(np.abs(x[snd[0]:snd[0] + n2]).max() / peak) if len(snd) else 0.0
    ee = float(np.abs(x[max(0, snd[-1] - n2):snd[-1] + 1]).max() / peak) if len(snd) else 0.0
    return dict(dur=round(dur, 3), sps=round(units(say(km(tts), 'ko'), 'ko') / max(dur, .1), 3), peak=round(peak, 4),
                clip_runs=nclip, lufs=round(lufs(x, sr), 2), gap_s=round(mx * .01, 2), gap_at=round(at * .01, 2),
                edge_start=round(es, 3), edge_end=round(ee, 3), click=round(ce, 2), click_at=round(cat, 2),
                repeat=round(rp, 3), repeat_at=round(rat, 2))


def mix_measure(narr, bed, sr, mixx=None):
    """100 ms windows where the narration is loud: narration level minus SFX/music level. Returns longest breach, its time, minimum ratio."""
    n = int(sr * .1)
    k = min(len(narr), len(bed)) // n
    a = 10 * np.log10(np.mean(narr[:k * n].reshape(k, n) ** 2, 1) + 1e-12)
    b = 10 * np.log10(np.mean(bed[:k * n].reshape(k, n) ** 2, 1) + 1e-12)
    speech = a > np.percentile(a, 95) - 25
    ratio = np.where(speech, a - b, 99.0)
    bad = ratio < THRESH['mix_margin_db']
    best, cur, at, start = 0, 0, 0, 0
    for i, v in enumerate(bad):
        if v:
            cur += 1
            if cur == 1:
                start = i
            if cur > best:
                best, at = cur, start
        else:
            cur = 0
    return dict(breach_s=round(best * .1, 2), breach_at=round(at * .1, 2), min_ratio_db=round(float(ratio.min()), 1))


# ----------------------------------------------------------------------------- one line -> rows
def analyze_line(x, sr, tts, asr, bed=None, mixx=None, mos=None, ref_lufs=None):
    """x: clean narration of one line (mono). bed: SFX/music under the line (same length) or None. mixx: narration + bed as shipped.
    Returns dict(rows={name: (ok, detail)}, m=measurements)"""
    T = THRESH
    words = script_words(tts)
    A = asr('turbo', x, sr, words=True)
    B = asr('small', x, sr)
    ca, cb = compare(words, A['text']), compare(words, B['text'])
    m = measure_line(x, sr, tts)
    both = [w for w in ca['missed'] if w in cb['missed']]
    leak = sorted(set(latin_leak(tts, A['text'])) | set(latin_leak(tts, B['text'])))
    rows = {}
    ok = not (ca['cer'] > T['cer'] and cb['cer'] > T['cer'])
    rows['content_cer'] = (ok, f"CER turbo {ca['cer']:.3f} / small {cb['cer']:.3f} (limit {T['cer']}, both must exceed to fail); heard `{A['text'].strip()}` / `{B['text'].strip()}`")
    rows['both_miss'] = (not both, (f"words missed by both recognitions: {both}" if both else
                                    f"no word missed by both (turbo alone {[w for w in ca['missed'] if w not in both]}, small alone {[w for w in cb['missed'] if w not in both]})"))
    rows['latin_leak'] = (not leak, f"Latin letters in a transcript but not in the script: {leak}" if leak else 'no Latin letters outside the script')
    drop = sorted(set(ca['dropped']) & set(cb['dropped']))
    extra = sorted(set(ca['extra']) | set(cb['extra']))
    rep = sorted(set(ca['repeat']) | set(cb['repeat']))
    rows['dropped_extra'] = (not (drop or extra), f"dropped {drop}, extra {extra}" if (drop or extra) else 'no dropped or extra syllable run')
    stutter = bool(rep) or m['repeat'] >= T['repeat']
    rows['repeat'] = (not stutter, f"transcript repeats {rep}; acoustic self-repeat {m['repeat']} at {m['repeat_at']}s (limit {T['repeat']})")
    last = ''.join(words)[-2:]
    cut = (ca['tail_bad'] >= 2 and cb['tail_bad'] >= 2) or m['edge_end'] > T['edge_end']
    rows['cut_off_end'] = (not cut, f"final syllables `{last}`; speech stops at {m['edge_end']} of peak (cut-off if above {T['edge_end']}); heard ends `{ca['hyp'][-2:]}`/`{cb['hyp'][-2:]}`")
    rows['clipping'] = (m['clip_runs'] == 0, f"{m['clip_runs']} runs of >= {T['clip_run']} samples at full scale (peak {m['peak']})")
    rows['silence_gap'] = (m['gap_s'] <= T['gap_s'], f"longest silence inside the line {m['gap_s']}s at {m['gap_at']}s (max {T['gap_s']})")
    edge = m['edge_start'] > T['edge_start'] or m['edge_end'] > T['edge_end'] or m['click'] > T['click']
    rows['click_edge'] = (not edge, f"speech starts at {m['edge_start']} / stops at {m['edge_end']} of peak (max {T['edge_start']} / {T['edge_end']}); worst click {m['click']}x its neighbours at {m['click_at']}s (max {T['click']})")
    syl = units(say(km(tts), 'ko'), 'ko')
    off = abs(m['dur'] - syl / 6.4)
    rows['pace'] = (T['pace_lo'] <= m['sps'] <= T['pace_hi'] or off <= T['pace_abs_s'],
                    f"{m['sps']} syllables/s over {m['dur']}s (house 6.2-6.6, band {T['pace_lo']}-{T['pace_hi']}; or within {T['pace_abs_s']}s of the house duration, here {off:.2f}s off)")
    if ref_lufs is not None:
        dev = m['lufs'] - ref_lufs
        rows['line_level'] = (abs(dev) <= T['line_lu_dev'], f"{m['lufs']} LUFS, {dev:+.1f} LU from the episode median {ref_lufs:.1f} (max +-{T['line_lu_dev']})")
    if bed is not None:
        mm = mix_measure(x, bed, sr)
        m.update(mm)
        rows['mix_ratio'] = (mm['breach_s'] < T['mix_min_s'], f"speech minus SFX/music: min {mm['min_ratio_db']} dB, longest stretch under {T['mix_margin_db']} dB = {mm['breach_s']}s at {mm['breach_at']}s (fails at {T['mix_min_s']}s or more)")
        if mixx is not None:
            Mx = asr('turbo', mixx, sr)
            cm = compare(words, Mx['text'])
            masked = [w for w in cm['missed'] if w not in ca['missed']]
            ok = not masked and cm['cer'] <= ca['cer'] + T['mix_mask_extra']
            rows['mix_mask'] = (ok, f"mix CER {cm['cer']:.3f} vs clean {ca['cer']:.3f}; words lost only in the mix: {masked}; heard `{Mx['text'].strip()}`")
    if mos is not None:
        m['mos'] = mos
        rows['naturalness'] = (mos >= T['mos_min'], f"UTMOS {mos:.2f} (floor {T['mos_min']})")
    m['cer_turbo'], m['cer_small'] = round(ca['cer'], 3), round(cb['cer'], 3)
    return dict(rows=rows, m=m)


def utmos(arrs, sr):
    """UTMOS22-strong via the bake-off torch venv; {} when unavailable"""
    if not MOS_PY.exists() or not list(MOS_HUB.glob('hub/checkpoints/utmos*')):
        return {}
    with tempfile.TemporaryDirectory() as d:
        for k, a in arrs.items():
            sf.write(f'{d}/{k}.wav', rs(a, sr, 16000), 16000)
        code = ("import os,sys,json,glob;os.environ['TORCH_HOME']=sys.argv[2];import torch,soundfile as sf\n"
                "p=torch.hub.load('tarepan/SpeechMOS:v1.2.0','utmos22_strong',trust_repo=True,skip_validation=True)\n"
                "o={}\n"
                "for f in sorted(glob.glob(sys.argv[1]+'/*.wav')):\n"
                "  x,_=sf.read(f,dtype='float32');o[os.path.basename(f)[:-4]]=float(p(torch.from_numpy(x).unsqueeze(0),16000))\n"
                "print(json.dumps(o))")
        r = subprocess.run([str(MOS_PY), '-c', code, d, str(MOS_HUB)], capture_output=True, text=True, env={**os.environ, 'HF_HUB_OFFLINE': '1'})
        try:
            return json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            return {}


# ----------------------------------------------------------------------------- final audio (what ships)
def final_levels(video):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(video), '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    s = r[r.rfind('Summary:'):]
    i = float(re.search(r'I:\s+(-?[\d.]+) LUFS', s).group(1))
    tp = float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', s[s.find('True peak'):]).group(1))
    return i, tp


def final_clips(video):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(video), '-vn', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    hot = np.abs(x) >= THRESH['clip_level']
    e = np.flatnonzero(np.diff(np.concatenate([[0], hot.astype(int), [0]])))
    return int(sum(1 for a, b in zip(e[::2], e[1::2]) if b - a >= THRESH['clip_run'])), float(np.abs(x).max())


# ----------------------------------------------------------------------------- an episode
def resolve(arg):
    p = Path(arg)
    if p.is_dir():
        return p
    for c in (PKG / f'{arg}_B', PKG / arg):
        if c.is_dir():
            return c
    raise SystemExit(f'no package for {arg}')


def run(pkg, out=None, mos=True, cache=None):
    P = Path(pkg)
    O = Path(out) if out else P
    O.mkdir(parents=True, exist_ok=True)
    c = json.loads((P / 'case.json').read_text())
    L = c.get('locale', 'ko')
    narr, sr = load(P / 'narration.wav')
    sfx, _ = load(P / 'sfx.wav') if (P / 'sfx.wav').exists() else (np.zeros_like(narr), sr)
    mixx, _ = load(P / 'mix_pre.wav') if (P / 'mix_pre.wav').exists() else (narr + sfx, sr)
    asr = Asr(cache or (O / 'listen_asr_cache.json'))
    lines, arrs = [], {}
    for u in c['utterances']:
        a = int(u['placed'] * sr)
        b = int((u['offset'] + .12) * sr)
        arrs[u['id']] = narr[a:b]
    mosd = utmos(arrs, sr) if mos else {}
    med = float(np.median([lufs(arrs[u['id']], sr) for u in c['utterances']]))
    for u in c['utterances']:
        a = int(u['placed'] * sr)
        b = int((u['offset'] + .12) * sr)
        r = analyze_line(narr[a:b], sr, u['tts'], asr, bed=sfx[a:b], mixx=mixx[a:b], mos=mosd.get(u['id']), ref_lufs=med)
        r['id'] = u['id']
        r['tts'] = u['tts']
        lines.append(r)
    vid = P / 'video.mp4'
    rows = []
    if vid.exists():
        i, tp = final_levels(vid)
        nclip, peak = final_clips(vid)
        rows += [('loudness', abs(i - THRESH['lufs']) <= THRESH['lufs_tol'], f"final mix {i} LUFS (target {THRESH['lufs']} +-{THRESH['lufs_tol']})"),
                 ('true_peak', tp <= THRESH['tp_max'], f"final mix true peak {tp} dBTP (max {THRESH['tp_max']})"),
                 ('final_clipping', nclip == 0, f"{nclip} runs of full-scale samples in the shipped audio (peak {peak:.3f})")]
    else:
        rows.append(('final_audio', False, 'no video.mp4: loudness/true peak of the shipped audio not measured'))
    names = []
    for r in lines:
        for k in r['rows']:
            if k not in names:
                names.append(k)
    mos_ok = bool(mosd) and CALIB_INFO().get('naturalness_blocking', False)
    for k in names:
        if k == 'naturalness' and not mos_ok:
            vals = [f"{r['id']} {r['m'].get('mos', 0):.2f}" for r in lines if 'mos' in r['m']]
            rows.append(('naturalness', True, 'indicative only, not blocking (calibration: ' + CALIB_INFO().get('naturalness_note', 'not calibrated') + '); UTMOS ' + ', '.join(vals)))
            continue
        bad = [r for r in lines if k in r['rows'] and not r['rows'][k][0]]
        if bad:
            rows.append((k, False, '; '.join(f"{r['id']}: {r['rows'][k][1]}" for r in bad)))
        else:
            ev = [r['rows'][k][1] for r in lines if k in r['rows']]
            rows.append((k, True, f"{len(ev)} lines clean; e.g. {ev[0]}" if ev else 'n/a'))
    cal = CALIB_INFO()
    res = dict(pkg=str(P), locale=L, thresholds=THRESH, thresholds_sha=thresh_sha(), calibration=cal.get('summary'),
               calibrated=cal.get('thresholds_sha') == thresh_sha() and L == 'ko',
               video_sha256=sha256(vid) if vid.exists() else None,
               rows=[dict(check=a, ok=bool(b), detail=d) for a, b, d in rows], lines=[dict(id=r['id'], tts=r['tts'], m=r['m']) for r in lines],
               ok=all(b for _, b, _ in rows))
    (O / 'listen.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
    md = [f"# listen — {P.name}: {'PASS' if res['ok'] else 'FAIL'} (thresholds {res['thresholds_sha']}, calibrated: {res['calibrated']})", '',
          '| check | ok | detail |', '|---|---|---|'] + [f"| {a} | {'PASS' if b else 'FAIL'} | {d} |" for a, b, d in rows]
    (O / 'listen.md').write_text('\n'.join(md) + '\n')
    return res


def ensure(pkg):
    """listen.json for the package's current video and thresholds; runs listen when it is missing or stale (used by post.py)"""
    P = Path(pkg)
    f = P / 'listen.json'
    v = P / 'video.mp4'
    if f.exists() and v.exists():
        r = json.loads(f.read_text())
        if r.get('video_sha256') == sha256(v) and r.get('thresholds_sha') == thresh_sha():
            return r
    return run(P)


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''):
            h.update(ch)
    return h.hexdigest()


def CALIB_INFO():
    return json.loads(CALIB.read_text()) if CALIB.exists() else {}


def signoff(pkg, video_sha256):
    """(ok, detail) for qa/gate.py manual_signoff: a listen.json for THIS video that passed, with a calibration record for THESE thresholds
    in which every defect type was caught and no control failed"""
    P = Path(pkg)
    f = P / 'listen.json'
    if not f.exists():
        return False, f'no listen.json in {P} (run python -m factory.shorts.listen)'
    r = json.loads(f.read_text())
    cal = CALIB_INFO()
    if r.get('video_sha256') != video_sha256:
        return False, 'listen.json is for a different video (sha256 mismatch)'
    if r.get('locale') != 'ko':
        return False, f"listen is calibrated for ko only (this is {r.get('locale')})"
    if not r.get('ok'):
        return False, 'listen failed: ' + ', '.join(x['check'] for x in r['rows'] if not x['ok'])
    if r.get('thresholds_sha') != thresh_sha() or cal.get('thresholds_sha') != thresh_sha():
        return False, 'calibration record does not match the current thresholds (re-run python -m factory.shorts.listen_calib)'
    s = cal.get('summary', {})
    if s.get('missed') or s.get('false_positives'):
        return False, f"calibration is not clean: missed {s.get('missed')}, false positives {s.get('false_positives')}"
    return True, (f"listen PASS ({len(r['rows'])} rows) with calibration {s.get('caught')}/{s.get('defect_types')} defect types caught, {s.get('false_positives')} false positives "
                   f"on {s.get('controls')} controls (thresholds {r['thresholds_sha']}); not judged by any check: {', '.join(s.get('blind_spots', [])) or 'none known'}, plus what no row can hear (see listen_calib)")


if __name__ == '__main__':
    a = sys.argv[1:]
    out = a[a.index('--out') + 1] if '--out' in a else None
    P = resolve(a[0])
    r = run(P, out=out, mos='--no-mos' not in a)
    print((Path(out) if out else P).joinpath('listen.md').read_text())
    sys.exit(0 if r['ok'] else 1)
