"""Beast Clash (variant BC, locale en) for make_short.py: spec checks, compile to episodes/beastclash/specs/<id>.json,
and the build steps that drive the existing episodes/beastclash scripts (synth.py, build.py, render.cjs, mix.py)."""
import hashlib
import json
import re
import subprocess
import time

import numpy as np

from factory.shorts import core
from factory.shorts.core import BC_DIR, LIB, ROOT, Fail

ORDER = re.compile(r'^face (stat ){3}prompt (clash ){2,5}(verdict ){1,2}loop$')
# fight-first format (owner 11-16, bc001-003 retention: the drop came during the stat cards before any action):
# the open IS the first collision (contact at frame 5), each stat rides one move as a one-line overlay, one short verdict, loop.
ORDER_FIGHT = re.compile(r'^face (clash ){3,5}(verdict ){1,2}loop$')
FIGHT_MAX_S, VERDICT_MAX_S, CONTACT_MAX_S = 25.0, 3.0, 2.0
SFX_ROLES = ('hit', 'slam', 'land', 'step')
COMPS_WATER = ['chase', 'low', 'ecu', 'dive', 'diag']   # chase puts the line's mover near: a different mover mirrors it; the opening's
# third beat is already the vertical stack
COMPS_LAND = ['chase', 'low', 'ecu', 'dive', 'diag']   # dive on land = the mover leaps down onto the other
CONV = {'lb': ('kg', .4536), 'lbs': ('kg', .4536), 'pounds': ('kg', .4536), 'pound': ('kg', .4536), 'ft': ('m', .3048), 'feet': ('m', .3048),
        'foot': ('m', .3048), 'in': ('cm', 2.54), 'inches': ('cm', 2.54), 'mph': ('km/h', 1.609), 'kg': ('lb', 2.2046), 'm': ('ft', 3.281), 'km/h': ('mph', .6214),
        'miles per hour': ('km/h', 1.609)}
NO_CONV = {'ton', 'tons'}  # short, long and metric tons differ: show the source's word, never a conversion
CANON = {'lbs': 'LB', 'lb': 'LB', 'pounds': 'LB', 'pound': 'LB', 'inches': 'IN', 'in': 'IN', 'feet': 'FT', 'foot': 'FT', 'ft': 'FT', 'mph': 'MPH', 'kg': 'KG', 'm': 'M', 'km/h': 'KM/H',
         'miles per hour': 'MPH', 'ton': 'TON', 'tons': 'TONS'}
GATE_BLOCKING = ['static_holds', 'jump_cuts', 'hook_text_over_face_ocr', 'subtitle_over_face', 'onscreen_text_clip_size', 'hook_title_overstatement',
                 'loudness_true_peak', 'thumbnail_reuses_frame']
MATCH_MIN = .85


def stat(v):
    big = f'{core.fmt_num(v.v)} {CANON.get(v.unit, v.unit.upper())}'
    if v.unit in NO_CONV or v.unit not in CONV:
        return {'big': big, 'small': ''}
    u, f = CONV[v.unit]
    return {'big': big, 'small': f'≈{approx(v.v * f)} {u}'}


def approx(c):
    """2 significant figures: a converted value never looks more precise than the rounded source (CEO bc004: 22,000 lb -> ≈10,000 kg, not 9,979)"""
    if c <= 0:
        return '0'
    from math import floor, log10
    r = round(c, 1 - int(floor(log10(c))))
    return f'{r:,.1f}' if r < 10 and r != int(r) else f'{int(r):,}'


MAX_CUE = re.compile(r'\b(up to|as much as|largest|biggest|record|maximum|max\.?|can reach|reach(?:es)?|at most|to)\s*$', re.I)
MAX_LABEL = re.compile(r'\b(MAX|UP TO|RECORD|TOP|LARGEST|BIGGEST)\b')


def max_quote(spec, ref, val):
    """the quote snippet when the source states this value as an upper bound ('weigh up to 9,920 pounds'), else None"""
    fid = ref.split('.')[0]
    for f in spec.get('facts', []):
        if f['id'] != fid:
            continue
        for q in f['quotes']:
            i = q['text'].find(val)
            if i > 0 and MAX_CUE.search(q['text'][max(0, i - 24):i]):
                return q['text'][max(0, i - 24):i + len(val)]
    return None


def spec_value_text(spec, ref):
    fid, key = (ref.split('.') + [''])[:2]
    for f in spec.get('facts', []):
        if f['id'] == fid:
            return (f.get('values', {}).get(key) or {}).get('text')
    return None


def compile_spec(spec):
    """-> (errors, warnings, legacy spec)"""
    E, W = [], []
    bc, L = spec['bc'], 'en'
    vals = core.fact_values(spec)
    if spec['locale'] != 'en':
        E.append('locale: Beast Clash is en only')
    if bc['a'] == bc['b']:
        E.append('bc: a and b must be different animals')
    from factory.shorts import bc_gates
    E += [f'assets: {g}' for g in bc_gates.asset_gaps(spec)]   # every missing species face set / box / body / background in one list, before TTS and render
    fight = spec.get('format') == 'fight'
    beats = ' '.join(ln['beat'] for ln in spec['lines'])
    if not (ORDER_FIGHT if fight else ORDER).match(beats):
        E.append(f'lines: beat order is "{beats}" -> must be {LIB["bc"]["beats_fight" if fight else "beats"]}')
    if fight:
        used = [ln['stat'] for ln in spec['lines'] if ln.get('stat') is not None]
        if spec['lines'][0].get('stat') is None:
            E.append('lines[0] (face): the first collision carries a stat overlay -> set "stat": 0 (fight format)')
        if sorted(used) != list(range(len(bc['stats']))):
            E.append(f'lines: stats used {sorted(used)} -> every bc.stats index exactly once, each on the move it explains')
        for i, ln in enumerate(spec['lines']):
            if ln.get('stat') is not None and ln['beat'] not in ('face', 'clash'):
                E.append(f'lines[{i}] ({ln["beat"]}): only the face line and clash lines carry a stat overlay')
        E += sfx_errors(spec.get('sfx_cues') or [])
        if not spec.get('sfx_cues'):
            E.append('sfx_cues: fight format needs the recorded SFX palette (roles hit, slam, land, step; ids from factory/assets/sfx/registry.json)')
    elif any(ln.get('stat') is not None for ln in spec['lines']):
        E.append('lines: "stat" overlays exist only in "format": "fight"')
    facts = {f['id']: f for f in spec['facts']}
    names = LIB['bc']['animals']
    for i, ln in enumerate(spec['lines']):
        f = facts.get(ln['fact'])
        if not f:
            E.append(f'lines[{i}].fact: {ln["fact"]} is not a fact id')
            continue
        quotes = ' '.join(q['text'] for q in f['quotes']) + ' ' + f['claim']
        allowed = core.nums_in(quotes, L)
        if ln['beat'] == 'stat' or ln.get('stat') is not None:  # a stat line (or a fight line with an overlay) may say every number of its stat
            k = ln['stat'] if ln.get('stat') is not None else [x for x in spec['lines'][:i] if x['beat'] == 'stat'].__len__()
            st = bc['stats'][k] if isinstance(k, int) and k < len(bc['stats']) else {}
            allowed |= {int(vals[st[sd]].v) for sd in ('a', 'b') if st.get(sd) in vals}
        miss = core.nums_in(ln['text'], L) - allowed if ln['beat'] != 'loop' else set()
        if miss:
            E.append(f'lines[{i}] ({ln["beat"]}): numbers {sorted(miss)} are not in {f["id"]} quotes')
        if ln['beat'] == 'clash' and not ln.get('shots'):
            E.append(f'lines[{i}] (clash): needs 1-2 shots (charge, rear, strike, impact, retreat)')
        if ln['beat'] != 'clash' and ln.get('shots'):
            E.append(f'lines[{i}] ({ln["beat"]}): only clash lines have shots')
        if re.search(r'\bcomment\b', ln['text'] + ' ' + ln.get('say', ''), re.I):
            E.append(f'lines[{i}]: asks viewers to comment -> the owner does not want comment calls-to-action; use "Who wins? Take your pick!"')
        if len(ln['text']) > 64:
            E.append(f'lines[{i}]: too long')
    E += verdict_evidence_errors(spec)
    for k, x in enumerate(bc['stats']):
        if not (x.get('a') or x.get('b')):
            E.append(f'bc.stats[{k}]: needs a value for a, b or both')
        for side in ('a', 'b'):
            ref = x.get(side)
            if ref and (ref not in vals or vals[ref].kind != 'measure'):
                E.append(f'bc.stats[{k}].{side}: {ref} must name a measure value (e.g. "3,000 pounds" with kind measure)')
        for side in ('a', 'b'):
            ref = x.get(side)
            fv = spec_value_text(spec, ref) if ref else None
            mq = max_quote(spec, ref, fv) if fv else None
            if mq and not MAX_LABEL.search(x['label'].upper() + ' ' + x.get(side + '_cond', '').upper()):
                E.append(f'bc.stats[{k}]: the source gives {fv} as an upper bound ("...{mq}") -> the label must say so on the card '
                         f'(e.g. "MAX {x["label"]}"), and the stat line should say it too (CEO bc004)')
    stat_lines = [ln for ln in spec['lines'] if ln['beat'] == 'stat']
    for k, (x, ln) in enumerate(zip(bc['stats'], stat_lines)):
        need = {int(vals[x[s]].v) for s in ('a', 'b') if x.get(s) in vals}
        if need and not need & core.nums_in(ln['text'], L):
            E.append(f'stat line {k + 1} "{ln["text"]}" does not say the card number(s) {sorted(need)} of bc.stats[{k}]')
    if E:
        return E, W, None
    def side(x, s):
        st = stat(vals[x[s]])
        if fight:  # overlay parts: condition and conversion are drawn separately on one line
            st.update(cond=x.get(s + '_cond', '').upper(), conv=st['small'])
        if x.get(s + '_cond'):  # the source condition sits on the card next to the number (CEO bc006)
            st['small'] = x[s + '_cond'].upper() + (' · ' + st['small'] if st['small'] else '')
        return st
    stats = [dict(label=x['label'], **({'a': side(x, 'a')} if x.get('a') else {}), **({'b': side(x, 'b')} if x.get('b') else {}), win=x['win'])
             for x in bc['stats']]
    sp = LIB['bc']['speeds']
    clashes = [i for i, ln in enumerate(spec['lines']) if ln['beat'] == 'clash']
    lines, ks, kv = [], 0, 0
    for i, ln in enumerate(spec['lines']):
        d = dict(id=f'L{i + 1:02d}', mode=ln['beat'], tts=ln.get('say') or core.say(ln['text'], 'en'), shown=ln['text'])
        if ln['beat'] == 'stat':
            d['k'], ks = ks, ks + 1
        if ln['beat'] == 'verdict':
            d['k'], kv = kv, kv + 1
        if ln.get('stat') is not None:
            d['stat'] = ln['stat']
        if fight and ln['beat'] == 'clash':   # one composition per clash line (Film.tsx Clash comp); no two lines share one
            seq = COMPS_WATER if LIB['bc']['bgs'].get(bc['bg'], '').startswith('open ocean') else COMPS_LAND
            d['comp'] = seq[[x for x in spec['lines'][:i] if x['beat'] == 'clash'].__len__() % len(seq)]
        if fight and ln['beat'] == 'verdict' and d['k'] == 0 and spec.get('engine', 4) >= 4:
            d['comp'] = 'ecu'   # Film.tsx VerdictX opens on the jaw ECU (bc004 r3): a declared ECU, framed as one by the gates
        lb = [s_ for s_ in ('a', 'b') if bc[s_] in LIB['bc'].get('long_bodied', [])]
        if fight and lb and (ln['beat'] == 'face' or (ln['beat'] == 'clash' and d.get('comp') != 'ecu')):
            d['partial'] = {'side': lb[0]}   # Film.tsx partBox frames these long bodies by their front (bc_gates judges the visible part)
        if ln['beat'] == 'clash':
            d['shots'] = [dict(s=x['scene'], who=x['who'], **{k: True for k in ('tank', 'pin') if x.get(k)}) for x in ln['shots']]
            d['hold'] = LIB['bc']['holds']['last_clash' if i == clashes[-1] else 'clash']
        if fight and ln['beat'] == 'loop' and spec.get('pace', 2) >= 2:
            d['hold'] = .35   # pace 2: the loop shot is >= 0.8 s
        if ln['beat'] in sp:
            d['speed'] = sp[ln['beat']]
        lines.append(d)
    win = bc[bc['winner']]
    leg = dict(id=spec['id'], voice=bc.get('voice', 'af_bella'), speed=sp['default'], a=bc['a'], b=bc['b'], winner=bc['winner'], bg=bc['bg'],
               title=[names[bc['a']], names[bc['b']]], tag=[stats[0].get('a', {}).get('big', ''), stats[0].get('b', {}).get('big', '')],
               gap=LIB['bc']['holds'].get('gap', .14), caps='words',
               keep=sorted({names[bc['a']].lower(), names[bc['b']].lower(), *LIB['bc'].get('aliases', {}).get(bc['a'], []), *LIB['bc'].get('aliases', {}).get(bc['b'], [])}), stats=stats, verdict=dict(**bc['verdict'], head='HYPOTHETICAL WINNER', name=names[win]), lines=lines)
    if fight:
        pal = {}
        for x in spec['sfx_cues']:
            pal.setdefault(x['role'], []).append(x['sfx'])
        leg.update(pace=spec.get('pace', 2), long=[s_ for s_ in ('a', 'b') if bc[s_] in LIB['bc'].get('long_bodied', [])], format='fight', engine=spec.get('engine', 4), sfx_palette=pal, keys=subject_keys(bc))   # 4 = adult-cartoon FX (fx/); 3 keeps bc004v2 as built
    return E, W, leg


EXTRA_KEYS = {'grizzly': ['bear'], 'polar': ['bear'], 'shark': ['great white', 'white'], 'croc': ['crocodile'], 'orca': ['whale']}


DEFINITIVE = re.compile(r"\bedge\b|\bwins?\b|\bwinner\b|\bbeats?\b|\bstronger\b|\bwould win\b", re.I)
PREDATION = re.compile(r"\bprey(?:ed|ing|s)?\b|\bkill(?:ed|ing|s)?\b|\bhunt(?:ed|ing|s)?\b|\bate\b|\beaten\b|\battack(?:ed|s)?\b|\bfought\b|\bfight\b", re.I)
HYPO = re.compile(r"\bhypothetical(?:ly)?\b|\bon paper\b|\bif they met\b", re.I)
LIMIT = re.compile(r"\bbut\b|\bthough\b|\balthough\b|\byet\b|\btoo\b|\bonly\b|\bnot always\b", re.I)
BOTH_WAYS = re.compile(r"\b(?:also|too|both ways|vice versa|in turn)\b", re.I)


def verdict_evidence_errors(spec):
    """CEO rule (11-17): a verdict may not use predation or fight records (one-way, or from another species, subspecies, size class
    or situation) as direct evidence of the matchup, and where the sources show outcomes both ways it may not name a definitive
    winner ("Edge: X", "X wins"); it is phrased to the evidence ("Heavier, but bears have killed tigers too")."""
    E = []
    facts = {f['id']: f for f in spec['facts']}
    for i, ln in enumerate(spec['lines']):
        if ln['beat'] != 'verdict' or ln['fact'] not in facts:
            continue
        f = facts[ln['fact']]
        quotes = ' '.join(q['text'] for q in f['quotes']) + ' ' + f['claim']
        ev = f.get('evidence') or ('record' if PREDATION.search(quotes) else None)
        both = bool(f.get('counter')) or (PREDATION.search(quotes) and BOTH_WAYS.search(quotes)) or any(
            g.get('counter') == f['id'] for g in spec['facts'])
        if PREDATION.search(quotes) and not f.get('evidence'):
            E.append(f'facts {f["id"]}: predation/fight wording in a verdict fact -> set "evidence" (record, proxy or matchup) '
                     f'and "counter" when the sources also record the opposite outcome')
        stated = HYPO.search(ln['text']) and LIMIT.search(ln['text'])   # a hypothetical verdict that states its limits is allowed (CEO 11-17)
        if DEFINITIVE.search(ln['text']) and (ev in ('record', 'proxy') or both) and not stated:
            why = 'the sources record outcomes both ways' if both else f'{f["id"]} is a {ev} (not a matchup measurement)'
            E.append(f'lines[{i}] (verdict): "{ln["text"]}" names a definitive winner but {why} -> phrase it to the evidence '
                     f'(e.g. "Heavier, but bears have killed tigers too"), or cite a measurement fact')
    return E


def subject_keys(bc):
    """words that name each animal in captions (Film.tsx cueSubj, post subject gate); a word naming both animals is dropped"""
    names, al = LIB['bc']['animals'], LIB['bc'].get('aliases', {})
    ks = {}
    for side in ('a', 'b'):
        k = bc[side]
        w = {k, names[k].lower(), *names[k].lower().split(), *al.get(k, []), *EXTRA_KEYS.get(k, [])}
        w |= {x[:-1] + 'ies' if x.endswith('y') else x + 's' for x in list(w)}   # plurals: 'grizzlies', 'tigers', 'sharks'
        ks[side] = w
    both = ks['a'] & ks['b']
    return {s: sorted(v - both) for s, v in ks.items()}


def side_in(keys, text):
    """the animal named last in a caption, or None (mirror of Film.tsx sideIn)"""
    s = ' ' + re.sub(r'[^a-z ]', ' ', text.lower()) + ' '
    best, at = None, -1
    for side in ('a', 'b'):
        for k in keys.get(side, []):
            i = s.rfind(' ' + k + ' ')
            if i > at:
                best, at = side, i
    return best


def _lay(col, W, H, f):   # per animal: centroid x/y and box width/height as frame fractions (None when absent)
    out = []
    for s_ in ('a', 'b'):
        m_ = col[s_][f]
        if m_.sum() < 150:
            out.append(None)
            continue
        ys_, xs_ = np.where(m_)
        out.append((xs_.mean() / W, ys_.mean() / H, (xs_.max() - xs_.min()) / W, (ys_.max() - ys_.min()) / H))
    return out


def _same(p_, q_, k=1.0):
    if [x is None for x in p_] != [x is None for x in q_]:
        return False
    return all(x is None or (abs(x[0] - y[0]) < .08 * k and abs(x[1] - y[1]) < .06 * k and abs(x[2] - y[2]) < .1 * k and abs(x[3] - y[3]) < .08 * k)
               for x, y in zip(p_, q_))


def layout_repeats(col, W, H, shots, ins):
    """composition_repeat: shot pairs within 60 s whose mid-frame animal layout matches (the opening/loop pair, one take split by impact
    frames or by a declared face ECU, and the ECU shot itself are not compared). Shared by the post gate and the pre-render precheck."""
    sig = [_lay(col, W, H, (a_ + b2) // 2) for a_, b2 in shots]
    return [f'{shots[i_][0]}-{shots[i_][1]} ~ {shots[j_][0]}-{shots[j_][1]}' for i_ in range(len(shots)) for j_ in range(i_ + 1, len(shots))
            if not (i_ == 0 and j_ == len(shots) - 1) and not (j_ == i_ + 1 and shots[j_][0] - shots[i_][1] <= 5)
            and not (any(a_ <= shots[i_][1] + 1 and shots[j_][0] <= b_ + 2 for a_, b_, _v in ins) and all(any(a_ - 1 <= shots[k_][0] and shots[k_][1] <= b_ + 2 for a_, b_, _v in ins) for k_ in range(i_ + 1, j_)))
            and not any(a_ - 1 <= shots[k_][0] and shots[k_][1] <= b_ + 1 for k_ in (i_, j_) for a_, b_, _v in ins)
            and (shots[j_][0] - shots[i_][0]) / 30 < 60 and _same(sig[i_], sig[j_])]


def _mask_cols(path):
    W, H = 270, 480
    data = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    F = np.frombuffer(data, np.uint8).reshape(-1, H, W, 3).astype(np.int16)
    R, G, B_ = F[..., 0], F[..., 1], F[..., 2]
    return {'a': (R > 140) & (G < 110) & (B_ < 110), 'b': (B_ > 140) & (R < 110) & (G < 130)}, W, H, len(F)


CAM_JUMP = 1.25   # subject-box size change per frame inside one shot (Film.tsx easeCam allows 6 %/frame plus the animals' own motion)


def camera_jumps(dom, cuts, n, limit=CAM_JUMP):
    """frames inside a shot where the union of the drawn subject boxes grows or shrinks by more than `limit` in one frame: a camera jump
    (bc005v3 f415-418 zoomed out and back in 3 frames, which the post gate reads as two cuts). dom: per-frame {side: box}. -> [frame]"""
    def size(f):
        bs = list(dom[f].values()) if f < len(dom) else []
        if not bs:
            return None
        x0, y0 = min(b[0] for b in bs), min(b[1] for b in bs)
        x1, y1 = max(b[2] for b in bs), max(b[3] for b in bs)
        return max(1.0, ((x1 - x0) * (y1 - y0)) ** .5)
    cs = set(cuts)
    out = []
    for f in range(1, n):
        if f in cs:
            continue
        a, b = size(f - 1), size(f)
        if a and b and max(a / b, b / a) > limit:
            out.append(f)
    return out


def camera_jumps_z(zs, cuts, limit=CAM_JUMP):
    """camera_rate on the camera's own zoom per frame (Film.tsx World data-cam, render.cjs boxes `z`): a change of more than `limit`
    in one frame inside a shot. The subject-box fallback misfires in declared ECU lines, where a cropped body moving changes its
    visible box with the camera still (bc005v3 f284 tank shove, f485 verdict bite). -> [frame]"""
    cs = set(cuts)
    return [f for f in range(1, len(zs)) if f not in cs and zs[f] and zs[f - 1] and max(zs[f] / zs[f - 1], zs[f - 1] / zs[f]) > limit]


def size_small(col, area, W, H, exempt, stinger):
    """frames below the pair/solo size rule (owner 11-16): a pair spans >= 70% width (or 55% height), a solo >= 55% width (or 50% height)"""
    small = []
    for f in range(len(area['a'])):
        if any((s_, f) in exempt for s_ in ('a', 'b')) or f in stinger:
            continue
        on = [s_ for s_ in ('a', 'b') if area[s_][f] >= 150]
        if not on:
            continue
        m = col['a'][f] | col['b'][f] if len(on) == 2 else col[on[0]][f]
        xs, ys = np.where(m.any(0))[0], np.where(m.any(1))[0]
        wf, hf = (xs.max() - xs.min() + 1) / W, (ys.max() - ys.min() + 1) / H
        if (len(on) == 2 and wf < .70 and hf < .55) or (len(on) == 1 and wf < .55 and hf < .5):
            small.append(f)
    return small


def precheck(b, c):
    """every gate computable before the video render (coordinator 11-18): mix.py (face ECU and partial windows), the mask pass, and a
    low-resolution dry render of the real video (~1/3 of a full render; render.cjs dry). Checks: bg-change rate (post.LIMITS) from
    post.cadence on the dry render, composition_repeat on those shots (layout_repeats, the
    post gate's rule), the pair/solo size rule (size_small), per-animal size (bc_gates.size_errors) and partial-framing acceptance.
    -> list of failure strings"""
    from factory.shorts import post as _post, bc_gates as G
    from factory.make_short import V
    _sh(b, [V, 'mix.py', b.id])
    _sh(b, ['node', 'render.cjs', b.id, 'mask'], tail=2)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(b.P / 'mask.mp4'), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    W, H = 270, 480
    F = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.int16)
    n = len(F)
    R, G_, B_ = F[..., 0], F[..., 1], F[..., 2]
    col = {'a': (R > 140) & (G_ < 110) & (B_ < 110), 'b': (B_ > 140) & (R < 110) & (G_ < 130)}
    area = {s_: m.sum((1, 2)) for s_, m in col.items()}
    hd, th = (G_ > 200) & (R < 80) & (B_ < 80), (G_ > 200) & (B_ > 200) & (R < 80)
    # the real picture at low resolution (render.cjs dry, ~1/3 of a full render): cuts, rate and stingers by the post gate's own code
    _sh(b, ['node', 'render.cjs', b.id, 'dry'], tail=2)
    vid = _post.frames(BC_DIR / 'stills' / f'dry_{b.id}.mp4')
    met, cuts = _post.cadence(vid)
    E = []
    rate = met['bg_changes_per_min']
    L = _post.LIMITS
    gold0 = np.array([255, 212, 90])
    flash = [(f, f + 1) for f in range(len(vid)) if (np.abs(vid[f] - gold0).sum(-1) < 60).mean() > .3]   # step_post's own exemptions
    flash += [(L_['from'], L_['from'] + L_['dur']) for L_ in c['lines'] if L_.get('comp') == 'ecu']
    fx0 = json.loads((b.P / 'fx_events.json').read_text()) if (b.P / 'fx_events.json').exists() else {}
    flash += [(a_, b_) for a_, b_, _v in fx0.get('inserts', [])]
    E += [f'min_shot_length {x}' for x in _post.pace_errors(cuts, met['frames'], flash)]
    if not L['bg_changes_per_min_min'] <= rate <= L['bg_changes_per_min_max']:
        E.append(f'bg_change_rate {rate:.1f}/min (allowed {L["bg_changes_per_min_min"]}-{L["bg_changes_per_min_max"]}); cuts {cuts}')
    fx = json.loads((b.P / 'fx_events.json').read_text()) if (b.P / 'fx_events.json').exists() else {}
    ins = fx.get('inserts', [])
    bounds = [0] + cuts + [n]
    shots = [(a_, b2) for a_, b2 in zip(bounds, bounds[1:]) if b2 - a_ >= 6]
    reps = layout_repeats(col, W, H, shots, ins)
    if reps:
        E.append(f'composition_repeat {len(reps)} pairs: ' + ', '.join(reps[:6]))
    exempt = G.exempt_frames(c, n, ins)
    edge = np.zeros((H, W), bool); edge[:2] = edge[-2:] = True; edge[:, :2] = edge[:, -2:] = True
    pb = []
    for a_, z, s_ in fx.get('partial', []):
        for f in range(a_, min(n, z)):
            if area[s_][f] >= 150 and (col[s_][f] & edge).sum() >= 3 and (s_, f) not in exempt:
                ok, why = partial_ok(col[s_][f], hd[f], th[f], W, H)
                if ok:
                    exempt.add((s_, f))
                else:
                    pb.append(f'f{f} {why}')
    if pb:
        E.append(f'partial framing refused on {len(pb)} frames: {pb[:4]}')
    gold = np.array([255, 212, 90])
    stinger = {f for f in range(min(n, len(vid))) if (np.abs(vid[f] - gold).sum(-1) < 60).mean() > .3}   # mask_checks' own stinger test
    bx = json.loads((BC_DIR / 'stills' / f'dry_boxes_{b.id}.json').read_text()); bx.pop('_meta', None)   # dry pass [data-head]/word/card boxes
    from factory.qa.gate import HOOK_HEAD_SHARE
    hh, ht = G.hook_inputs(bx)
    hook = sorted({int(f) for f, hs in hh.items() for h in hs for t in ht.get(f, []) if (h[2] - h[0]) * (h[3] - h[1]) > 0 and
                   max(0, min(h[2], t[2]) - max(h[0], t[0])) * max(0, min(h[3], t[3]) - max(h[1], t[1])) > HOOK_HEAD_SHARE * (h[2] - h[0]) * (h[3] - h[1])})
    if hook:
        E.append(f'hook_text_over_face text covers a head on frames {hook[:12]}')
    E += [f'head_overlap {x}' for x in G.head_overlap_errors({int(f): v['h'] for f, v in bx.items() if v.get('h')}, exempt)]   # the post gate's calls
    E += [f'impact_text {x}' for x in G.impact_text_errors({f: v['w'] for f, v in bx.items() if v.get('w')}, G.dom_subjects(bx), {f: v['k'] for f, v in bx.items() if v.get('k')}, exempt=exempt)]
    zs = [(bx.get(str(f)) or {}).get('z') for f in range(n)]
    jumps = camera_jumps_z(zs, cuts) if any(z for z in zs) else camera_jumps(G.dom_subjects(bx), cuts, n)   # the camera's own zoom (data-cam)
    if jumps:
        E.append(f'camera_rate {len(jumps)} frames where the framing jumps inside a shot: {jumps[:10]}')
    E += [f'stat_card_in_frame {x}' for x in G.card_in_frame_errors({f: v['k'] for f, v in bx.items() if v.get('k')})]
    cutf = sorted({f for s_ in ('a', 'b') for f in range(n) if area[s_][f] >= 150 and (col[s_][f] & edge).sum() >= 3 and (s_, f) not in exempt} - stinger)
    if cutf:
        E.append(f'animal_in_frame {len(cutf)} frames with an animal cut by the frame edge: {cutf[:12]}')
    small = size_small(col, area, W, H, exempt, stinger)
    judged = n - len({f for _, f in exempt})
    if len(small) > .03 * judged:
        E.append(f'subject_size {len(small)} of {judged} frames below the pair/solo rule (first {small[:10]})')
    E += [f'subject_size_each {x}' for x in G.size_errors(G.animal_boxes(G.mask_cols(b.P / 'mask.mp4')), c, exempt)]
    return E


def partial_ok(body, head, third, W=270, H=480):
    """declared partial framing (CTO 11-17) for a long-bodied animal, on one mask frame. The mask pass draws the head box in green and
    the point one third of the body back from the snout in cyan. Accepted only when the head box and the front-third point are fully
    in frame, the visible body is >= 45% of the frame width, and the body touches the frame only on its tail side (never top/bottom,
    never the head side). -> (ok, reason)"""
    if head.sum() < 4:
        return False, 'head box not visible'
    if third.sum() < 2:
        return False, 'front third not in frame'
    m = 2
    for nm, k in (('head box', head), ('front-third point', third)):
        if k[:m].any() or k[-m:].any() or k[:, :m].any() or k[:, -m:].any():
            return False, f'{nm} cut by the frame edge'
    xs = np.where(body.any(0))[0]
    if not len(xs) or (xs.max() - xs.min() + 1) / W < .45:
        return False, 'visible body < 45% of the frame width'
    if body[:m].any() or body[-m:].any():
        return False, 'body cut at the top or bottom edge'
    hx, tx = np.where(head)[1].mean(), np.where(third)[1].mean()
    tail_left = hx > tx   # the head points right, so the tail runs off the left edge
    if (body[:, -m:].any() if tail_left else body[:, :m].any()):
        return False, 'body cut on the head side'
    return True, ''


def mask_checks(b, c):
    """engine v3 framing + subject gates on the mask pass (render.cjs mask: animal a solid red, b solid blue, on black, 270x480).
    animal_in_frame: no animal pixel within 2 px of the frame edge on any frame (owner 11-16: every subject whole, nothing cut).
    caption_subject: while a caption names an animal, that animal is on screen and whole on >= 90% of the caption's frames."""
    import numpy as np
    mk = b.P / 'mask.mp4'
    if not mk.exists() or mk.stat().st_mtime < (b.P / 'video_muted.mp4').stat().st_mtime:   # one mask pass per render
        _sh(b, ['node', 'render.cjs', b.id, 'mask'], tail=2)
    import subprocess
    W, H = 270, 480
    data = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(b.P / 'mask.mp4'), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    F = np.frombuffer(data, np.uint8).reshape(-1, H, W, 3).astype(np.int16)
    R, G, B_ = F[..., 0], F[..., 1], F[..., 2]
    col = {'a': (R > 140) & (G < 110) & (B_ < 110), 'b': (B_ > 140) & (R < 110) & (G < 130)}
    edge = np.zeros((H, W), bool); edge[:2] = edge[-2:] = True; edge[:, :2] = edge[:, -2:] = True
    cut = {s: (m & edge).sum((1, 2)) >= 3 for s, m in col.items()}
    area = {s: m.sum((1, 2)) for s, m in col.items()}
    # exits allowed: the beaten animal flees out of frame in the verdict (Film.tsx VERDICT_EXIT, after the hit-stop)
    marks = {'head': (G > 200) & (R < 80) & (B_ < 80), 'third': (G > 200) & (B_ > 200) & (R < 80)}   # Film.tsx B mask markers (long bodies)
    exempt = {('a' if c['winner'] == 'b' else 'b', f) for L in c['lines'] if L['mode'] == 'verdict' and L.get('k') in (0, None)
              for f in range(L['from'] + 8, min(len(F), L['from'] + L['dur']))}   # knocked out, flees, then the winner's pose alone
    for L in c['lines']:   # declared head-on close-ups (ECU) crop by design
        if L.get('comp') == 'ecu':
            exempt |= {(s_, f) for s_ in ('a', 'b') for f in range(L['from'], min(len(F), L['from'] + L['dur']))}
    fxe = b.P / 'fx_events.json'   # the face ECU cuts mix.py declares there (Film.tsx Ecu) are declared ECUs too: the mask still shows the wide shot
    if fxe.exists():
        exempt |= {(s_, f) for a_, b_, _v in json.loads(fxe.read_text()).get('inserts', []) for s_ in ('a', 'b') for f in range(a_ - 1, min(len(F), b_ + 1))}
    part_bad = []
    for a_, b_, s_ in (json.loads(fxe.read_text()).get('partial', []) if fxe.exists() else []):   # declared partial framing (mix.py)
        for f in range(a_, min(len(F), b_)):
            if not cut[s_][f] or area[s_][f] < 150 or (s_, f) in exempt:
                continue
            ok, why = partial_ok(col[s_][f], marks['head'][f], marks['third'][f], W, H)
            if ok:
                exempt.add((s_, f))
            else:
                part_bad.append(f'f{f} {why}')
    for s_ in ('a', 'b'):
        for f in np.where(cut[s_])[0]:
            if (s_, int(f)) in exempt:
                cut[s_][f] = False
    from factory.shorts import post as _post
    vid = _post.frames(b.P / 'video.mp4')
    gold = np.array([255, 212, 90])   # impact frames (ink silhouettes on the gold burst) are a 4-frame stinger, not a framed shot
    stinger = {f for f in range(min(len(F), len(vid))) if (np.abs(vid[f] - gold).sum(-1) < 60).mean() > .3}
    bad = sorted(set(np.where(cut['a'])[0]) | set(np.where(cut['b'])[0]))
    spans = []
    for f in bad:
        if spans and f == spans[-1][1] + 1:
            spans[-1][1] = f
        else:
            spans.append([f, f])
    miss = []
    for q in c['subs']:
        sd = side_in(c.get('keys', {}), q['text'])
        if not sd:
            continue
        fr = range(int(round(q['s'] * 30)), min(len(F), int(round(q['e'] * 30))))
        fr = [f for f in fr if (sd, f) not in exempt]   # the verdict exit (the named loser flees out of frame by design) is not judged
        ok = sum(1 for f in fr if area[sd][f] >= 150 and not cut[sd][f])
        if fr and ok / len(fr) < .9:
            miss.append(f'"{q["text"]}" {q["s"]:.2f}-{q["e"]:.2f}s: {c["title"][0 if sd == "a" else 1]} whole on screen {ok}/{len(fr)} frames')
    # subject size (owner 11-16): a two-shot pair spans >= 70% of the frame width; a solo animal >= 55% of the width (or >= 50% of the
    # height when it rears); frames inside the verdict exit are not judged
    small = size_small(col, area, W, H, exempt, stinger)
    judged = len(F) - len({f for _, f in exempt})
    # composition repeat (owner 11-16): shots compared on the animal layout (mask occupancy, 9x16 grid), not on colour, so a palette
    # swap of the same side-by-side two-shot still counts. The loop shot may match the opening shot (that is the loop).
    _, cuts_v = _post.cadence(vid)
    bounds = [0] + list(cuts_v) + [len(F)]
    shots = [(a_, b2) for a_, b2 in zip(bounds, bounds[1:]) if b2 - a_ >= 6]
    ins = json.loads(fxe.read_text()).get('inserts', []) if fxe.exists() else []
    reps = layout_repeats(col, W, H, shots, ins)
    return [('composition_repeat', not reps, f'{len(reps)} shot pairs with the same animal layout within 60 s' + (': ' + ', '.join(reps[:6]) if reps else '')),
            ('subject_size', len(small) <= .03 * judged, f'{len(small)} of {judged} frames below size (pair >= 70% width or 55% height, solo >= 55% width or 50% height)' + (f' (first {small[:10]})' if small else '')),
            ('animal_in_frame', not bad, f'{len(bad)} frames with an animal cut by the frame edge' + (f' (frames {spans[:8]})' if spans else '') + (f'; partial framing refused: {part_bad[:4]}' if part_bad else '')),
            ('caption_subject', not miss, f'{len(miss)} captions whose named animal is not whole on screen' + (': ' + ' | '.join(miss[:4]) if miss else ''))]


def box_checks(b, c):
    """2026-11-17 CTO review gates (factory/shorts/bc_gates.py): per-animal subject size, head overlap, impact text clear of subjects/cards/captions.
    Size reads the mask pass; head overlap, impact text and stat cards read boxes.json, which `render.cjs video` writes in the same pass as the
    video (so the boxes are the engine that drew it). A package whose boxes.json is missing or not from that pass prints "not judged: pre-sync
    boxes" and does not fail on it; a synced one whose animal boxes miss mask.mp4 fails the MEASUREMENT."""
    from factory.shorts import bc_gates as G
    mk = b.P / 'mask.mp4'
    if not mk.exists() or mk.stat().st_mtime < (b.P / 'video_muted.mp4').stat().st_mtime:
        _sh(b, ['node', 'render.cjs', b.id, 'mask'], tail=2)
    boxes = G.animal_boxes(G.mask_cols(mk))
    fxe = b.P / 'fx_events.json'
    ex = G.exempt_frames(c, len(boxes), json.loads(fxe.read_text()).get('inserts', []) if fxe.exists() else [])
    size = G.size_errors(boxes, c, ex)
    size_row = ('subject_size_each', not size, '; '.join(size) or 'each animal large enough per beat and in the first second')
    m, synced = G.load_boxes(b.P / 'boxes.json', b.P / 'video_muted.mp4')
    if not synced:   # boxes.json missing or not written by the pass that rendered this video: print it, do not fail the video on it
        nj = 'not judged: pre-sync boxes (boxes.json is not from the render.cjs video pass of this video)'
        return [size_row] + [(k, True, nj) for k in ('box_measurement', 'head_overlap', 'impact_text', 'stat_card_in_frame')]
    dom = G.dom_subjects(m)
    ok, n_cmp, n_bad, med = G.measurement_check(dom, boxes, ex)
    meas = ('box_measurement', ok, f'{n_cmp - n_bad}/{n_cmp} subject boxes match mask.mp4 (IoU >= 0.6, median {med:.2f})' if ok else
            f'MEASUREMENT INVALID (not a video defect): {n_bad} of {n_cmp} subject boxes miss the mask bbox of the same frame (IoU < 0.6, median {med:.2f}) -> head_overlap and impact_text are not judged')
    head = G.head_overlap_errors({int(f): v['h'] for f, v in m.items() if v.get('h')}, ex) if ok else []
    text = G.impact_text_errors({f: v['w'] for f, v in m.items() if v.get('w')}, dom, {f: v['k'] for f, v in m.items() if v.get('k')}, exempt=ex) if ok else []
    card = G.card_in_frame_errors({f: v['k'] for f, v in m.items() if v.get('k')})
    return [meas, size_row,
            ('head_overlap', not head, '; '.join(head) or ('the two heads never stack' if ok else 'not judged: box measurement invalid')),
            ('impact_text', not text, '; '.join(text) or (f'impact words clear of subjects and stat cards, {G.MARGIN} px from the caption band' if ok else 'not judged: box measurement invalid')),
            ('stat_card_in_frame', not card, '; '.join(card) or 'stat cards inside the frame once their entry is done')]


def sfx_errors(cues):
    from factory.lib.sfx_bank import PERMITTED_LICENSES, load_registry
    reg, E = load_registry(), []
    for k, x in enumerate(cues):
        if x.get('sfx') not in reg:
            E.append(f'sfx_cues[{k}]: {x.get("sfx")} is not in factory/assets/sfx/registry.json')
        elif reg[x['sfx']]['license'] not in PERMITTED_LICENSES:
            E.append(f'sfx_cues[{k}]: {x["sfx"]} license {reg[x["sfx"]]["license"]} is not permitted')
        if x.get('role') not in SFX_ROLES:
            E.append(f'sfx_cues[{k}]: role must be one of {SFX_ROLES}')
    return E


def _sh(b, cmd, **kw):
    from factory.make_short import sh
    return sh(cmd, cwd=BC_DIR, **kw)


def step_tts(b):
    from factory.make_short import K
    t = time.time()
    _sh(b, [K, 'synth.py', b.id], tail=3)
    return f'{len(list((BC_DIR / "cand" / b.id).glob("*.wav")))} takes in {time.time() - t:.0f}s'


PACE_MAX = 3.9  # caption words per second a line may reach: gate --cue-rule per_word needs 0.25 s per word


def _slow_fast_lines(b):
    """Lower the TTS speed of every line whose on-screen words pass faster than PACE_MAX; -> [(id, pace, new speed)]"""
    c = json.loads((b.P / 'case.json').read_text())
    p = BC_DIR / 'specs' / f'{b.id}.json'
    leg = json.loads(p.read_text())
    out = []
    import importlib.util
    cs = importlib.util.spec_from_file_location('bc_captions', BC_DIR / 'captions.py')
    cap = importlib.util.module_from_spec(cs)
    cs.loader.exec_module(cap)
    for ln, u in zip(leg['lines'], c['lines']):
        span = max(.1, u['offset'] - u['onset'])
        pace = len((ln['shown'] or '').split()) / span
        need = sum(cap.need_s(x) for x in cap.split(ln['shown'] or '', leg.get('keep', []))) / .97  # every caption's minimum must fit
        k = max(pace / (PACE_MAX - .1), need / span)
        if pace > PACE_MAX or need > span:
            ln['speed'] = round(ln.get('speed', leg['speed']) / k, 2)
            out.append((ln['id'], round(pace, 2), ln['speed']))
    if out:
        p.write_text(json.dumps(leg, ensure_ascii=False, indent=1))
    return out


def step_voice(b):
    from factory.make_short import K, V
    notes = []
    for rnd in range(5):
        _sh(b, [V, 'build.py', b.id], tail=4)
        rep = json.loads((b.P / 'whisper.json').read_text())
        bad = [r for r in rep if r['match'] < MATCH_MIN]
        if not bad:
            pace = _slow_fast_lines(b)
            if pace and rnd < 4:  # a line spoken faster than captions can follow: slower take, then check it again
                notes.append(pace)
                _sh(b, [K, 'synth.py', b.id], tail=3)
                continue
            return {'rounds': rnd + 1, 'min_match': min(r['match'] for r in rep), 'notes': notes}
        notes.append([(r['id'], r['match'], r['heard']) for r in bad])
        if rnd == 4:
            break
        p = BC_DIR / 'specs' / f'{b.id}.json'
        leg = json.loads(p.read_text())
        for ln in leg['lines']:  # slower read for the misheard lines, then a fresh take
            if ln['id'] in {r['id'] for r in bad}:
                ln['speed'] = round(ln.get('speed', leg['speed']) - .1, 2)
        p.write_text(json.dumps(leg, ensure_ascii=False, indent=1))
        _sh(b, [K, 'synth.py', b.id], tail=3)
    raise Fail('voice', [f'{r["id"]}: whisper heard "{r["heard"]}" for "{r["expected"]}" (match {r["match"]} < {MATCH_MIN}) after 3 rounds -> '
                         f'rewrite that line with plainer words, rerun --from compile --force-tts' for r in bad])


def step_timing(b):
    c = json.loads((b.P / 'case.json').read_text())
    E = []
    if not 18 <= c['n'] / 30 <= 40:
        E.append(f'duration {c["n"] / 30:.1f}s outside 18-40 s -> {"add" if c["n"] / 30 < 18 else "cut"} a clash line')
    for s in c['subs']:
        if s['e'] - s['s'] < .4:
            E.append(f'subtitle "{s["text"]}" shows {s["e"] - s["s"]:.2f}s (< 0.4 s) -> shorten the line or merge')
    extra = {}
    if c.get('format') == 'fight':
        ver = sum(L['offset'] - L['onset'] for L in c['lines'] if L['mode'] == 'verdict')
        first = c['lines'][0]['from'] + 5 if c['lines'][0]['mode'] == 'face' else None   # FaceOff collides on its frame 5
        extra = dict(first_contact_s=round(first / 30, 3) if first is not None else None, verdict_voice_s=round(ver, 2))
        if c['n'] / 30 > FIGHT_MAX_S:
            E.append(f'duration {c["n"] / 30:.1f}s > {FIGHT_MAX_S} s (fight format) -> shorten lines or cut a clash line')
        if ver > VERDICT_MAX_S:
            E.append(f'verdict speech {ver:.2f}s > {VERDICT_MAX_S} s -> one short verdict line')
        if first is None or first / 30 > CONTACT_MAX_S:
            E.append('first contact later than 2 s -> the open must be the face-off collision')
    if E:
        raise Fail('timing', E)
    return {'duration_s': round(c['n'] / 30, 2), 'cues': len(c['subs']), **extra}


ENGINE_PATHS = ['episodes/beastclash', 'factory/shorts', 'factory/schema', ':!episodes/beastclash/pilot_raster', ':!episodes/beastclash/specs']


def engine_state():
    """(commit, dirty paths) of the engine (coordinator 11-17: a package must be reproducible from a commit). Specs and their compiled
    copies (episodes/beastclash/specs) may be dirty; pilot_raster/ is a rejected experiment kept out of the tree."""
    run = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout   # noqa: E731
    dirty = [ln[3:] for ln in run('status', '--porcelain', '--', *ENGINE_PATHS).splitlines() if ln.strip()]
    return run('rev-parse', 'HEAD').strip(), dirty


def step_render(b):
    eng, dirty = engine_state()
    if dirty:
        raise Fail('render', [f'engine files are not committed: {", ".join(dirty[:8])} -> commit them, then rebuild (the package records the engine commit)'])
    (b.P / 'engine_state.json').write_text(json.dumps({'engine_commit': eng, 'git_dirty': False}))
    t = time.time()
    c = json.loads((b.P / 'case.json').read_text())
    if c.get('engine', 2) >= 4:   # composition_repeat precheck on the mask pass before the full render (~1/16 of its pixels)
        pre = precheck(b, c)
        if pre:
            raise Fail('render', ['pre-render checks (mask pass, no video rendered): ' + x for x in pre])
    import os
    final = bool(getattr(b, 'final', False))
    os.environ['BC_RENDER_SCALE'] = '1' if final else '0.5'   # draft: half resolution, fastest encode, upscaled to 1080x1920 for the gates
    st0 = json.loads((b.P / 'engine_state.json').read_text()); st0['draft'] = not final; (b.P / 'engine_state.json').write_text(json.dumps(st0))
    _, out = _sh(b, ['node', 'render.cjs', b.id, 'video'], tail=4)
    if not any(x.startswith('DONE') for x in out):
        raise Fail('render', out[-3:])
    _sh(b, ['node', 'render.cjs', b.id, 'cover'])
    return f'{time.time() - t:.0f}s'


def step_assemble(b):
    from factory.make_short import V
    _sh(b, [V, 'mix.py', b.id])
    _sh(b, ['rm', '-rf', str(b.P / 'sheets')])
    _sh(b, [V, str(core.BF / 'sheets.py'), b.P / 'video.mp4', b.P / 'sheets', 60])
    _, out = _sh(b, [V, str(core.BF / 'measure_b3.py'), b.P / 'video.mp4'])
    (b.P / 'measure.json').write_text(out[-1])
    return json.loads(out[-1])


def step_gate(b):
    from factory.make_short import V, sh
    sh(['rm', '-rf', str(b.P / 'gate')], cwd=ROOT)
    from factory.shorts import bc_gates as G
    m, synced = G.load_boxes(b.P / 'boxes.json', b.P / 'video_muted.mp4')
    extra = []
    if synced:   # render-time head disks and text boxes from the video pass; without them hook_text_over_face runs on the vision detectors and says so
        hd, tx = G.hook_inputs(m)
        (b.P / 'head_boxes_rt.json').write_text(json.dumps(hd))
        (b.P / 'text_boxes_rt.json').write_text(json.dumps(tx))
        extra = ['--head-boxes', b.P / 'head_boxes_rt.json', '--text-boxes', b.P / 'text_boxes_rt.json']
    rc, out = sh([V, 'factory/qa/gate.py', b.P / 'video.mp4', '--srt', b.P / 'subs.srt', '--out', b.P / 'gate', '--format', 'shorts', '--lang', 'en',
                  '--voice', b.P / 'narration.wav', '--thumbnail', b.P / 'cover.jpg', '--max-cps', 22, '--line-max', 28, '--cue-rule', 'per_word'] + extra, cwd=ROOT, check=False)
    (b.P / 'gate.log').write_text('\n'.join(out))
    if not (b.P / 'gate/gate.json').exists():
        raise Fail('gate', ['gate.py crashed: ' + ' | '.join(out[-4:])])
    g = json.loads((b.P / 'gate/gate.json').read_text())
    return {'pass': sum(1 for i in g['items'] if i['status'].startswith('PASS')), 'items': len(g['items'])}


def step_post(b):
    from factory.shorts import post
    F = post.frames(b.P / 'video.mp4')
    m, cuts = post.cadence(F)
    L = post.LIMITS
    g = json.loads((b.P / 'gate/gate.json').read_text())
    gi = {i['check']: i for i in g['items']}
    rows = [('motion', m['motion_pct'] >= L['motion_pct_min'], f"{m['motion_pct']}% (min {L['motion_pct_min']})"),
            ('static_hold', m['static_hold_s'] <= L['static_hold_s_max'], f"{m['static_hold_s']} s (max {L['static_hold_s_max']})"),
            ('bg_change_rate', L['bg_changes_per_min_min'] <= m['bg_changes_per_min'] <= L['bg_changes_per_min_max'], f"{m['bg_changes_per_min']}/min"),
            ('longest_same_bg', m['longest_same_bg_s'] <= L['longest_same_bg_s_max'], f"{m['longest_same_bg_s']} s"),
            ('loop_seam', m['loop_seam'] <= L['loop_seam_max'], f"{m['loop_seam']}/255 (max {L['loop_seam_max']})")]
    c0 = json.loads((b.P / 'case.json').read_text())
    gold = np.array([255, 212, 90])   # impact frames: ink silhouettes on the gold burst, a 4-frame stinger
    fl = [f for f in range(len(F)) if (np.abs(F[f] - gold).sum(-1) < 60).mean() > .3]
    flash = [(f, f + 1) for f in fl] + [(L_['from'], L_['from'] + L_['dur']) for L_ in c0['lines'] if L_.get('comp') == 'ecu']
    fxp = b.P / 'fx_events.json'
    flash += [(a_, b_) for a_, b_, _v in json.loads(fxp.read_text()).get('inserts', [])] if fxp.exists() else []
    slow = post.pace_errors(cuts, m['frames'], flash)
    rows.append(('min_shot_length', not slow, '; '.join(slow[:4]) or f"no shot under {L['min_shot_s']} s except flashes and ECU punches"))
    rows += [(f'gate:{k}', bool(gi.get(k)) and gi[k]['status'].startswith('PASS'), (gi.get(k) or {}).get('summary', 'missing')[:140]) for k in GATE_BLOCKING]
    case = json.loads((b.P / 'case.json').read_text())
    if case.get('engine', 2) >= 3:   # BC animals have no character boxes for the shared framing checks; the mask pass measures them
        rows += mask_checks(b, case)
        if case.get('engine', 2) >= 4:
            rows += box_checks(b, case)
        k = 'repeated_compositions'   # owner 11-16: no repeated screens; blocking for engine v3
        rows.append((f'gate:{k}', bool(gi.get(k)) and gi[k]['status'].startswith('PASS'), (gi.get(k) or {}).get('summary', 'missing')[:140]))
    blocking = GATE_BLOCKING + (['repeated_compositions'] if json.loads((b.P / 'case.json').read_text()).get('engine', 2) >= 3 else [])
    review = [dict(check=i['check'], id=i['id'], status=i['status'], summary=i['summary'][:160]) for i in g['items'] if i['check'] not in blocking and not i['status'].startswith('PASS')]
    n = post.sheet_1fps(b.P / 'video.mp4', b.P / 'sheet_1fps.jpg', m['frames'])
    if (b.P / 'head_boxes.json').exists():
        post.faces_1fps(b.P / 'video.mp4', b.P / 'head_boxes.json', b.P / 'faces_1fps.jpg')
    res = dict(pkg=str(b.P), variant='BC', metrics=m, limits=L, checks=[dict(check=a, ok=bool(x), detail=d) for a, x, d in rows],
               gate_pass=sum(1 for i in g['items'] if i['status'].startswith('PASS')), gate_items=len(g['items']), gate_review=review, sheet_1fps=n,
               ok=all(x for _, x, _ in rows), note='BC: no ArticulatedGuy character boxes; engine v3 cases are framed and subject-checked on the mask pass (animal_in_frame, caption_subject)')
    (b.P / 'shorts_checks.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
    md = [f"# shorts checks — {b.P.name} (BC): {'PASS' if res['ok'] else 'FAIL'}", '', '| check | ok | detail |', '|---|---|---|']
    md += [f"| {a} | {'PASS' if x else 'FAIL'} | {d} |" for a, x, d in rows]
    md += ['', f"gate.py: {res['gate_pass']}/{res['gate_items']} PASS. Non-blocking items for REVIEW.md:"] + [f"- {x['check']}: {x['status']} — {x['summary']}" for x in review]
    (b.P / 'shorts_checks.md').write_text('\n'.join(md) + '\n')
    if not res['ok']:
        raise Fail('post', [f'{a}: {d}' for a, x, d in rows if not x])
    return {'metrics': m, 'gate_pass': res['gate_pass']}


def step_package(b):
    s = b.spec
    fight = s.get('format') == 'fight'
    cues = json.loads((b.P / 'sfx_cues.json').read_text()) if (b.P / 'sfx_cues.json').exists() else []
    from factory.lib.sfx_credits import append_credits
    desc = append_credits(s['description'], cues) if any(x.get('sfx') for x in cues) else s['description']   # CC-BY credits attach from the used cues
    pinned = (['[Pinned comment]', s['pinned'], ''] if s.get('pinned') else []) if fight else ['[Pinned comment]', 'Who wins? Take your pick!', '']
    meta = ['[Title]', s['title'], '', '[Description]', desc, '',
            'Stats come from the sources below; cards convert units (1 lb = 0.4536 kg, 1 in = 2.54 cm, 1 mph = 1.609 km/h).', '',
            'Original 2D cartoon animals; this is a fun what-if based on published facts, not real footage.',
            'Narration: synthesized locally with Kokoro-82M, an AI text-to-speech model.', ' '.join(s['hashtags']), ''] + pinned + ['[Sources]'] + [f"{x['outlet']} | {x['url']}" for x in s['sources']]
    (b.P / 'meta.txt').write_text('\n'.join(meta) + '\n')
    fs = [f'# {s["title"]}', '']
    for f in s['facts']:
        fs.append(f'- {f["id"]}: {f["claim"]}')
        fs += [f'  - {q["source"]}: "{q["text"]}"' for q in f['quotes']]
    fs += ['', 'Sources:'] + [f"- {x['id']} {x['outlet']} {x['url']}" for x in s['sources']]
    (b.P / 'facts_source.md').write_text('\n'.join(fs) + '\n')
    st = json.loads((b.P / 'engine_state.json').read_text()) if (b.P / 'engine_state.json').exists() else {}
    eng, dirty = engine_state()
    if dirty or not st or st.get('git_dirty') or st.get('engine_commit') != eng and subprocess.run(
            ['git', 'diff', '--quiet', st.get('engine_commit', 'HEAD'), 'HEAD', '--', *ENGINE_PATHS], cwd=ROOT).returncode:
        raise Fail('package', [f'engine changed or dirty since the render (rendered at {st.get("engine_commit", "?")[:10]}, now {eng[:10]}, dirty {dirty[:5]}) -> rebuild --from render'])
    sha = hashlib.sha256((b.P / 'video.mp4').read_bytes()).hexdigest()
    chk = json.loads((b.P / 'shorts_checks.json').read_text())
    m = chk['metrics']
    ev = b.id.startswith('zz')
    (b.P / 'READY.txt').write_text('\n'.join([
        ('EVAL BUILD — never upload. ' if ev else '') + ('DRAFT — not for upload (rebuild with --final after the final PASS). ' if st.get('draft') else '') + f'{b.id.upper()}_B · {s["title"]} · Beast Clash · make_short.py (spec {b.path.name}) · producer self-check, no upload',
        f'file: upload/pkg/{b.id}_B/video.mp4  SHA256 {sha}',
        f'engine_commit {st["engine_commit"]} git_dirty=false',
        f'{m["frames"]} frames ({m["frames"] / 30:.2f}s) · motion {m["motion_pct"]}% · bg {m["bg_changes_per_min"]}/min · loop {m["loop_seam"]}/255',
        f'shorts checks: all PASS · gate.py {chk["gate_pass"]}/{chk["gate_items"]} PASS; review items: ' + ', '.join(x['check'] for x in chk['gate_review']),
        'next: factory/runbooks/REVIEW.md, then UPLOAD.md']) + '\n')
    return {'sha256': sha[:12], 'eval_build': ev}
