"""Calibration of factory/shorts/listen.py: a defect set made by corrupting real narration, plus clean controls.
  python -m factory.shorts.listen_calib [--write]     prints the detection table; --write stores listen_calibration.json (the sign-off evidence)
Sources are read-only: shipped lines of upload/pkg/<episode>_B (narration.wav, sfx.wav, case.json). Nothing here is a stored audio file:
defects are generated from those lines at run time; the two re-synthesised kinds (wrong word, raw km symbol) call Qwen3 Sohee once and cache the wav
under factory/tests/fixtures/listen/ (wav is git-ignored; the texts and picks are in factory/tests/fixtures/listen_defects.json)."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from factory.shorts import listen as L
from factory.shorts.core import PKG, ROOT

FIX = ROOT / 'factory/tests/fixtures'
RECIPES = FIX / 'listen_defects.json'
CACHE = FIX / 'listen'
SR = 48000
SYNTH_PY = ROOT / 'research/tts_bakeoff/venvs/mlx/bin/python'
ALL_ROWS = ['content_cer', 'both_miss', 'latin_leak', 'dropped_extra', 'repeat', 'cut_off_end', 'clipping', 'silence_gap', 'click_edge', 
            'pace', 'line_level', 'mix_ratio', 'mix_mask', 'naturalness']


def line(ep, lid):
    P = PKG / f'{ep}_B'
    c = json.loads((P / 'case.json').read_text())
    u = next(u for u in c['utterances'] if u['id'] == lid)
    n, sr = L.load(P / 'narration.wav')
    s, _ = L.load(P / 'sfx.wav')
    a, b = int(u['placed'] * sr), int((u['offset'] + .12) * sr)
    ref = float(np.median([L.lufs(n[int(v['placed'] * sr):int((v['offset'] + .12) * sr)], sr) for v in c['utterances']]))    # the episode's median line level
    return dict(x=n[a:b].copy(), sfx=s[a:b].copy(), tts=u['tts'], sr=sr, ref=ref)


def cut(x, a, b, fade=.002):
    f = int(fade * SR)
    l, r = x[:a].copy(), x[b:].copy()
    l[-f:] *= np.linspace(1, 0, f)
    r[:f] *= np.linspace(0, 1, f)
    return np.concatenate([l, r])


def insert(x, at, seg):
    return np.concatenate([x[:at], seg, x[at:]])


def tempo(x, f):
    with tempfile.TemporaryDirectory() as d:
        sf.write(f'{d}/a.wav', x, SR)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{d}/a.wav', '-af', f'atempo={f}', f'{d}/b.wav'], check=True)
        y, _ = sf.read(f'{d}/b.wav', dtype='float32')
    return y


def music(n, level_rms, seed=3):
    """synthetic bed: an A-minor pad with slow tremolo plus a little noise (stands in for a music bed)"""
    t = np.arange(n) / SR
    m = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate([110, 164.8, 220, 261.6, 329.6, 440]))
    m = m * (.7 + .3 * np.sin(2 * np.pi * .5 * t)) + .3 * np.random.default_rng(seed).standard_normal(n)
    return (m / np.sqrt(np.mean(m ** 2)) * level_rms).astype(np.float32)


def speech_rms(x):
    f, l, m, d, ref = L.active(x, SR)
    k = int(SR * .01)
    seg = x[f * k:(l + 1) * k]
    return float(np.sqrt(np.mean(seg ** 2)))


def words_of(asr, x):
    return [w for w in asr('turbo', x, SR, words=True)['words'] if w[2] - w[1] > .05]


def synth(texts):
    """{name: text} -> {name: 48k mono array} through Qwen3 Sohee; cached wav per name"""
    CACHE.mkdir(parents=True, exist_ok=True)
    todo = {k: v for k, v in texts.items() if not (CACHE / f'{k}.wav').exists()}
    if todo:
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'jobs.json').write_text(json.dumps([dict(name=k, text=v) for k, v in todo.items()], ensure_ascii=False))
            r = subprocess.run([str(SYNTH_PY), str(ROOT / 'factory/shorts/listen_synth.py'), f'{d}/jobs.json', str(CACHE)], capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError('synth failed: ' + r.stderr[-400:])
    return {k: sf.read(CACHE / f'{k}.wav', dtype='float32')[0] for k in texts}


def as_line(raw, sr0, like, intended_tts):
    """a re-synthesised take in the shape of a shipped line: 48 kHz, tempo to the house pace, level of the reference line, 30 ms lead / 120 ms tail"""
    from scipy import signal
    y = signal.resample_poly(raw, SR // np.gcd(SR, sr0), sr0 // np.gcd(SR, sr0)).astype(np.float32) if sr0 != SR else raw
    f, l, *_ = L.active(y, SR)
    y = y[max(0, f * 480 - 480):(l + 1) * 480 + 480]
    n = L.units(L.say(L.km(intended_tts), 'ko'), 'ko')
    y = tempo(y, min(1.4, max(.7, (len(y) / SR) / (n / 6.4))))
    y = y * (speech_rms(like) / (speech_rms(y) + 1e-9))
    return np.concatenate([np.zeros(int(.03 * SR), np.float32), y, np.zeros(int(.12 * SR), np.float32)])


def build(asr):
    rec = json.loads(RECIPES.read_text())
    items = []

    def add(name, kind, x, tts, bed=None, mix=None, expect=(), required=True, ref=None):
        items.append(dict(name=name, kind=kind, required=required, ref=ref if ref is not None else base_ref, x=x, tts=tts, bed=np.zeros_like(x) if bed is None else bed, mix=x + (0 if bed is None else bed) if mix is None else mix, expect=set(expect)))

    base = line(*rec['base'].split(':'))
    base_ref = base['ref']
    for c in rec['controls']:
        b = line(*c.split(':'))
        add('control ' + c, 'control', b['x'], b['tts'], b['sfx'], b['x'] + b['sfx'], ref=b['ref'])
    other = line(*rec['other'].split(':'))
    x, tts = base['x'], base['tts']
    W = words_of(asr, x)
    mid = W[len(W) // 2]
    s0, e0 = int(mid[1] * SR), int(mid[2] * SR)
    # re-synthesised. TTS is stochastic: a recipe with "pick": "misread" tries up to `takes` takes and keeps the first one whose turbo transcript
    # is not the script reading (that is the defect being modelled: the engine read the symbol wrongly); none -> reported as not reproduced
    for k, v in rec['synth'].items():
        names = [f'{k}_t{i}' for i in range(1, v.get('takes', 1) + 1)]
        got = synth({n: v['text'] for n in names}) if v.get('pick') != 'misread' else {}
        chosen = None
        for n in names:
            if v.get('pick') == 'misread':
                got.update(synth({n: v['text']}))
            y = as_line(got[n], 24000, x, tts)
            if v.get('pick') != 'misread':
                chosen = y
                break
            hear = asr('turbo', y, SR)['text']
            if L.compare(L.script_words(tts), hear)['cer'] > L.THRESH['cer'] or L.latin_leak(tts, hear):
                chosen = y
                break
        if chosen is None:
            print('NOT REPRODUCED:', v['label'], 'in', len(names), 'takes', file=sys.stderr)
            continue
        add(v['label'], 'defect', chosen, tts, expect=v['expect'])
    add('dropped_word', 'defect', cut(x, s0, e0), tts, expect=['both_miss', 'dropped_extra', 'content_cer'])
    s1 = int(W[1][1] * SR)
    add('doubled_syllable', 'defect', insert(x, s1 + int(.14 * SR), x[s1:s1 + int(.14 * SR)]), tts, expect=['repeat', 'both_miss', 'dropped_extra', 'content_cer'])
    add('extra_word', 'defect', insert(x, e0, other['x'][int(.4 * SR):int(.85 * SR)]), tts, expect=['dropped_extra', 'both_miss', 'content_cer'])
    add('clipping', 'defect', np.clip(x * 7, -1, 1), tts, expect=['clipping'])
    add('gap_0.6s', 'defect', insert(x, e0, np.zeros(int(.6 * SR), np.float32)), tts, expect=['silence_gap'])
    c = x.copy()
    c[e0:e0 + 2] += .35          # a splice click at a word boundary, where the speech under it is quiet
    add('click', 'defect', c, tts, expect=['click_edge'])
    add('quiet_line_-10dB', 'defect', x * 10 ** (-10 / 20), tts, expect=['line_level'])
    add('sped_up_1.3x', 'defect', tempo(x, 1.3), tts, expect=['pace'])
    add('cut_off_end', 'defect', np.concatenate([x[:int((W[-1][1] + (W[-1][2] - W[-1][1]) * .45) * SR)], np.zeros(int(.2 * SR), np.float32)]), tts,
        expect=['cut_off_end', 'click_edge', 'both_miss'])
    # TTS stall glitches: a grain looped (codec-LM stall), a noise burst inside a vowel, an AM-buzz with bit-crush
    gs = s0 + int(.05 * SR)
    gl = int(.04 * SR)
    add('tts_glitch_loop', 'defect', np.concatenate([x[:gs]] + [x[gs:gs + gl]] * 5 + [x[gs + gl:]]), tts, expect=['repeat', 'both_miss', 'content_cer'])
    nb = x.copy()
    n = int(.08 * SR)
    nb[gs:gs + n] += (np.random.default_rng(1).standard_normal(n) * speech_rms(x) * .7).astype(np.float32)
    add('tts_glitch_noise_burst', 'defect', nb, tts, expect=['click_edge', 'naturalness', 'content_cer'], required=False)
    g = x.copy()
    t = np.arange(int(.12 * SR)) / SR
    g[s0:s0 + len(t)] = np.round(g[s0:s0 + len(t)] * np.sin(2 * np.pi * 70 * t) * 12) / 12
    add('tts_glitch_buzz', 'defect', g, tts, expect=['click_edge', 'naturalness', 'content_cer'], required=False)
    r = speech_rms(x)
    bed = music(len(x), r * 10 ** (-2 / 20))
    add('music_over_speech', 'defect', x, tts, bed, x + bed, expect=['mix_ratio', 'mix_mask'])
    burst = np.zeros_like(x)
    n = int(.5 * SR)
    burst[s0:s0 + n] = (np.random.default_rng(5).standard_normal(len(burst[s0:s0 + n])) * np.exp(-np.arange(len(burst[s0:s0 + n])) / (.15 * SR)) * r * 4).astype(np.float32)
    add('sfx_masks_word', 'defect', x, tts, burst, x + burst, expect=['mix_ratio', 'mix_mask'])
    return items


def run_set(asr=None, mos=True):
    asr = asr or L.Asr(CACHE / 'asr_cache.json')
    items = build(asr)
    mosd = L.utmos({str(i): it['x'] for i, it in enumerate(items)}, SR) if mos else {}
    out = []
    for i, it in enumerate(items):
        r = L.analyze_line(it['x'], SR, it['tts'], asr, bed=it['bed'], mixx=it['mix'], mos=mosd.get(str(i)), ref_lufs=it['ref'])
        fails = sorted(k for k, (ok, _) in r['rows'].items() if not ok)
        out.append(dict(name=it['name'], kind=it['kind'], required=it['required'], fails=fails, expect=sorted(it['expect']), m=r['m'], rows={k: v[1] for k, v in r['rows'].items()}))
    return out


def summarize(res, blocking_mos=False):
    def eff(f):
        return [k for k in f if k != 'naturalness' or blocking_mos]
    d = [r for r in res if r['kind'] == 'defect']
    c = [r for r in res if r['kind'] == 'control']
    for r in d:
        r['caught'] = bool(set(eff(r['fails'])) & set(r['expect']))
    req = [r for r in d if r['required']]
    for r in c:
        r['fp'] = eff(r['fails'])
    return dict(defect_types=len(req), caught=sum(r['caught'] for r in req), missed=[r['name'] for r in req if not r['caught']],
                blind_spots=[r['name'] for r in d if not r['required'] and not r['caught']],
                controls=len(c), false_positives=sum(1 for r in c if r['fp']), fp_detail={r['name']: r['fp'] for r in c if r['fp']})


def table(res, s):
    md = ['| defect | caught | failing rows | expected rows |', '|---|---|---|---|']
    md += [f"| {r['name']}{'' if r['required'] else ' (known blind spot)'} | {'CAUGHT' if r['caught'] else 'MISSED'} | {', '.join(r['fails']) or '-'} | {', '.join(r['expect'])} |" for r in res if r['kind'] == 'defect']
    md += ['', '| control | false positive rows |', '|---|---|']
    md += [f"| {r['name']} | {', '.join(r['fp']) or 'none'} |" for r in res if r['kind'] == 'control']
    md += ['', f"caught {s['caught']}/{s['defect_types']}; false positives {s['false_positives']}/{s['controls']} controls"]
    return '\n'.join(md)


if __name__ == '__main__':
    res = run_set(mos='--no-mos' not in sys.argv)
    mos_rows = [r for r in res if 'mos' in r['m']]
    # naturalness blocks only if it flags a defect and no control
    nat_def = [r for r in res if r['kind'] == 'defect' and 'naturalness' in r['fails']]
    nat_ctl = [r for r in res if r['kind'] == 'control' and 'naturalness' in r['fails']]
    blocking = bool(mos_rows) and len(nat_def) >= 3 and not nat_ctl
    s = summarize(res, blocking_mos=blocking)
    print(table(res, s))
    print('naturalness: defects flagged', [r['name'] for r in nat_def], 'controls flagged', [r['name'] for r in nat_ctl], 'blocking', blocking)
    if '--write' in sys.argv:
        L.CALIB.write_text(json.dumps(dict(thresholds=L.THRESH, thresholds_sha=L.thresh_sha(), naturalness_blocking=blocking,
                                           naturalness_note=f"UTMOS flagged {len(nat_def)} defect types and {len(nat_ctl)} controls; English-trained, indicative",
                                           summary=s, results=[{k: v for k, v in r.items() if k != 'rows'} for r in res]), ensure_ascii=False, indent=1))
        print('wrote', L.CALIB)
