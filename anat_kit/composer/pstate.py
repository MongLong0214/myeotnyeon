"""The plan of a part_set film as numbers: timeline, camera, landmarks, the progress of each action, redness, debris and sound cues.

A part_set plan names a mesh set and action primitives held by the parts warehouse (anat_kit/warehouse/manifest.json). No Blender
import. `problems(plan)` lists why a plan cannot be composed, in the planner's words, without building any geometry.
"""
import json
import math
import re
import sys

import numpy as np

import paths
from state import TubeState, HOLD, FADE, duration_misses, film_frames, title_back_of

sys.path.insert(0, str(paths.KIT / 'warehouse'))
SCALES = ('micro', 'macro', 'mid', 'wide')
DRAWN = dict(micro=1., macro=3.2, mid=6., wide=8.)      # how many times its true width a thread, a contact and a hair are drawn in a shot of this scale: the same factor for all three, so a thread is always shown against the hair at the proportion that is true; only a micro shot shows them at their own size
RESHAPE = ('swell', 'constrict', 'incise', 'rupture', 'erode', 'bore', 'ablate', 'excise', 'trephine')
WOUND = ('incise', 'rupture', 'erode', 'bore', 'ablate', 'excise', 'trephine')           # tissue is opened: debris and blood leave the landmark
TOOLED = ('insert', 'bore', 'ablate', 'incise', 'excise', 'trephine', 'shatter')                     # done with an instrument: the plan names it and the scene draws its mesh, never a bare rod or nothing
WET = ('scaler', 'handpiece', 'bur', 'drill', 'phaco', 'ultrasonic', 'saw', 'trephine')   # instruments that run under a water spray and vibrate
FACING = ('trephine', 'neural_implant', 'insertion_needle')     # instruments whose round face meets the work square on: they come in along the view, not slanted from above like a needle
CRUST = ('calculus', 'tartar', 'plaque', 'stone', 'wax', 'crust')            # what a removal takes off: if the plan laid none down first, it was already there
FLAP_HINGE = .8                                                               # primitives.FLAP_HINGE
FLAP_ANGLE = math.radians(128.)                                               # how far a flap is turned back about its hinge
LIFT0, DESCENT, STAGGER, ARRIVE = 6.5, 30, 46, 12
HIGH = 2.2 * LIFT0                                                             # mm a thread and the needle are held while out of the picture                                         # a thread comes down to the cortex from this high (mm) over this many frames; threads go in this many frames apart
PREROLL = 30                                                                # the first step's action starts this many frames before the film
# Sound: recorded cues the mix already holds (audio.TREAT), by what the action does.
SOUND = dict(deposit=('fizz', 'wet'), flow=('rush', 'gurgle'), swell=('wet',), constrict=('wet',), erode=('fizz', 'wet'), incise=('wet', 'rush'), rupture=('wet', 'rush'),
             excise=('wet', 'rush'), bore=('fizz', 'rush'), ablate=('fizz', 'rush'), insert=('wet',), deploy=('wet',), suture=('wet',), staple=('wet',), shatter=('pop',))


def instruments():
    """{id: record} of the instruments on the shelf that have a mesh file."""
    import warehouse as W
    return {k: v for k, v in W.manifest()['assets'].items() if v['kind'] == 'instrument' and v.get('files')}


def missing_instruments(actions, drawn):
    """Tooled actions the scene did not draw an instrument for. actions: [{index, name, family, instrument}]; drawn: {index: object name}."""
    return [f"{a['name']} ({a['family']}) has no instrument mesh in the scene" + (f": {a.get('instrument')!r} was asked for" if a.get('instrument') else ': the plan names none')
            for a in actions if a['family'] in TOOLED and str(a['index']) not in {str(k) for k in drawn}]


def working_end(v, tip=None):
    """An instrument's vertices with its working end at the origin and the tool running up +Z. The working end is the end that is
    thinner sideways (scaler: tip 2.1 mm against a 9.5 mm handle); a tool the same at both ends keeps its low end."""
    v = np.asarray(v, float); z = v[:, 2]; span = np.ptp(z)
    if tip is not None: return v - np.asarray(tip, float)        # its record says where the working end is (the exported handpiece: bur tip at its origin)
    ends = [v[z < z.min() + .06 * span], v[z > z.max() - .06 * span]]
    width = [float(np.sort(np.ptp(e[:, :2], axis=0))[0]) for e in ends]
    if width[1] < width[0]: v = v * [1, -1, -1]
    tip = v[v[:, 2] < v[:, 2].min() + .01 * span + 1e-6].mean(0)
    return v - tip


def deposit_limits(params, extent, slot):
    """A deposit's numbers held to the size of what it sits on: a piece is at most a fiftieth of the target, and at most 0.6 mm on a
    tooth (plaque and tartar are a film and a crust, not balls: the first 스케일링 probe buried a 10 mm tooth under 2 mm spheres), the
    pieces stay within 0.45 of the target, and a tooth carries at most 140 (60 specks of 0.6 mm read as a few dots, not a crust)."""
    out = dict(params)
    size = min(float(out.get('size_mm', 2)), .6 if slot == 'tooth' else .02 * extent)       # on any tissue a piece is small beside what it sits on: 3 mm crystals on a 65 mm toe bone were white rods (통풍 draft, 30 Nov)
    out['size_mm'] = round(max(size, .12), 3); out['spread_mm'] = round(min(float(out.get('spread_mm', 10)), .45 * extent), 3)
    if slot == 'tooth': out['count'] = int(min(out.get('count', 40), 140))
    return out


def shelf():
    """(mesh sets, action primitives, primitive families) the warehouse holds."""
    import primitives
    import warehouse as W
    held = W.manifest()
    sets = {k: v for k, v in held['assets'].items() if v['kind'] == 'subject' and v.get('status') != 'unverified'}
    return sets, held['primitives'], primitives.FAMILIES


def part_index(names, name):
    key = str(name).strip().lower()
    exact = [i for i, n in enumerate(names) if key in (n[0].lower(), n[1].lower())]
    if exact: return exact[0]
    loose = [i for i, n in enumerate(names) if key and all(w in n[0].lower() for w in key.replace('_', ' ').split())]
    return loose[0] if len(loose) == 1 else None


def landmark_problem(mark, names, path=False):
    """None when the landmark names something in the set."""
    kind, _, rest = str(mark).partition(':')
    if kind == 'whole' and not rest: return None
    if kind == 'part' or (path and kind == 'along'):
        return None if part_index(names, rest) is not None else f'{mark!r}: {rest!r} is not one part of the set {[n[0] for n in names]}'
    if kind in ('between', 'over'):
        a, _, b = rest.partition(':')
        if part_index(names, a) is None or part_index(names, b) is None or part_index(names, a) == part_index(names, b):
            return f'{mark!r}: {kind}:A:B needs two different parts of the set {[n[0] for n in names]}'
        return None
    return f"{mark!r} is not a landmark (whole, part:NAME, between:A:B, over:A:B{', along:NAME' if path else ''})"


def param_problem(name, value, rule):
    if isinstance(rule, list): return None if value in rule else f'{name}={value!r} is not one of {rule}'
    if not isinstance(value, (int, float)) or isinstance(value, bool): return f'{name}={value!r} must be a number'
    span = re.match(r'\s*(\d+)-(\d+)\b', str(rule))
    return f'{name}={value} is outside {span[1]}-{span[2]}' if span and not int(span[1]) <= value <= int(span[2]) else None


def problems(plan):
    out = []; steps = plan.get('steps') or []; sub = plan.get('subject') or {}
    if duration_misses(plan): return duration_misses(plan)
    N = film_frames(plan); TITLE_BACK = title_back_of(N)
    sets, primitives, families = shelf(); tools = instruments()
    if sub.get('set') not in sets: return [f"subject.set {sub.get('set')!r} is not a mesh set on the shelf: {sorted(sets)}"]
    if sets[sub['set']].get('superseded_by'): return [f"subject.set {sub['set']!r} is kept for cross-section inserts only; a scene uses {sets[sub['set']]['superseded_by']!r}"]
    names = [(p['part'], p['file']) for p in sets[sub['set']]['source']['parts']]
    if sum(s.get('frames', 0) for s in steps) != N: out.append(f"steps sum to {sum(s.get('frames', 0) for s in steps)} frames, the film is {N}")
    if sum(bool(s.get('new_view')) for s in steps[1:]) > 4: out.append('more than 4 new_view dissolves')
    labels, ids = [], []
    for i, s in enumerate(steps):
        w = f"step {s.get('id', i)}"; ids.append(s.get('id'))
        length = s.get('frames', 0) - (N - TITLE_BACK if i == len(steps) - 1 else 0)
        if length < HOLD: out.append(f"{w}: {length} frames on screen, a caption needs {HOLD} (the last step loses {N - TITLE_BACK} to the returning title)")
        cap = s.get('caption') or []
        if not 1 <= len(cap) <= 2 or not all(isinstance(c, str) and c.strip() for c in cap): out.append(f"{w}: caption must be one or two lines")
        elif s.get('keyword') not in ' '.join(cap): out.append(f"{w}: keyword {s.get('keyword')!r} is not in the caption")
        scale, _, where = str(s.get('view', '')).partition(':')
        if scale not in SCALES: out.append(f"{w}: view scale {scale!r} is not one of {list(SCALES)}")
        elif landmark_problem(where, names): out.append(f"{w}: view {landmark_problem(where, names)}")
        if not s.get('actions'): out.append(f"{w}: nothing moves; a step needs an action")
        for a in s.get('actions', []):
            held = primitives.get(a.get('do'))
            if not held: out.append(f"{w}: action {a.get('do')!r} is not on the shelf: {sorted(primitives)}"); continue
            family = held['family']; rules = families[family]['params']
            given = {k: v for k, v in a.items() if k not in ('do', 'at', 'from', 'to', 'reverse', 'instrument')}
            if family in TOOLED and a.get('instrument') not in tools: out.append(f"{w}: {a['do']} is done with an instrument: give instrument: one of {sorted(tools)}")
            if set(given) - set(rules): out.append(f"{w}: {a['do']} takes {sorted(rules)}, got {sorted(set(given) - set(rules))}")
            out += [f"{w}: {a['do']} {p}" for p in (param_problem(k, v, rules[k]) for k, v in given.items() if k in rules) if p]
            if family == 'flow':
                marks = [a['at']] if 'at' in a else [a.get('from'), a.get('to')]
                if None in marks: out.append(f"{w}: {a['do']} is a flow: give at: along:NAME, or from and to landmarks")
                else: out += [f"{w}: {a['do']} {p}" for p in (landmark_problem(m, names, path=True) for m in marks) if p]
                if 'at' in a and not str(a['at']).startswith('along:'): out.append(f"{w}: {a['do']} is a flow: at must be along:NAME")
            elif landmark_problem(a.get('at'), names) or a.get('at') == 'whole': out.append(f"{w}: {a['do']} at {landmark_problem(a.get('at'), names) or 'whole is not a place; name a part or the gap between two'}")
        if s.get('pmid') and not re.fullmatch(r'\d{6,9}', str(s.get('pmid'))): out.append(f"{w}: pmid {s.get('pmid')!r} is not a PubMed id")      # a step may cite none (owner, 7 Dec 2026: the well-known steps of a procedure need no source)
        if s.get('label'):
            labels.append(s['label'].get('text'))
            if landmark_problem(s['label'].get('at'), names): out.append(f"{w}: label at {landmark_problem(s['label'].get('at'), names)}")
            if s.get('frames', 0) < 71: out.append(f"{w}: a labelled step needs 71 frames")
    if len(set(ids)) != len(ids): out.append('step ids repeat')
    out += [f"label {t!r} is used {labels.count(t)} times; a label is shown once" for t in sorted(set(labels)) if labels.count(t) > 1]
    if steps and str(steps[0].get('view', '')).partition(':')[0] == 'wide': out.append('the first step must be a macro or mid view of the action (the hook is already in motion at frame 0)')
    return out


class PartState(TubeState):
    preroll = PREROLL      # instances take the set's own value (view hint preroll_frames) in __init__
    def __init__(self, plan=None, lm=None):
        s = self._timeline(plan, lm)
        lm = self.lm
        self.preroll = int(lm.get('preroll') or PREROLL)       # frames the first step's action has already run at frame 0 (the set's view hint `preroll_frames`: a film that opens on the cut well under way)
        self.tilt = {k: tuple(v) for k, v in (lm.get('tilt') or {}).items()}      # per scale: (azimuth, elevation) in radians added to the camera's own swing: a close view is taken from the side, so that relief and depth read
        self.lift = dict(lm.get('lift') or {})                  # per scale: how far the aim sits above the landmark, as a share of the field (negative: below); the view hint `lift`
        self.d0, self.up, self.right = (np.array(lm[k], float) for k in ('d', 'up', 'right'))
        self.basis = (self.right, -self.d0, self.up)
        self.plumb = np.array(self.d0, float)      # the direction out of the tissue (toward the first camera): a close shot with a tilt marked upright keeps it pointing up the picture, so that a needle is vertical
        self.scales = {k: tuple(v) for k, v in lm['scales'].items()}
        self.dist = max(700., 2.6 * self.scales['wide'][0])
        self.names = [(p['name'], p['file']) for p in lm['parts']]
        stage = lambda x: tuple(x['stage']) if x.get('stage') else None
        self.cues = [(a, x['caption'], x['keyword'], stage(x)) for a, x in zip(self.starts, s)] + [(self.title_back, s[0]['caption'], s[0]['keyword'], stage(s[0]))]
        news = [i for i, x in enumerate(s) if i and x.get('new_view')]
        self.dissolves = [(self.starts[i] - FADE, self.starts[i]) for i in news] + [self.loop]
        self.shot_steps = [list(range(a, b)) for a, b in zip([0] + news, news + [len(s)])]
        self.episodes = []
        self._between = {}
        self._actions()
        self._shots()
        self._callouts()

    # --- places --------------------------------------------------------------------------------------------------
    def _gap(self, a, b):
        if (a, b) not in self._between:
            cached = self.lm.setdefault('between', {})
            if f'{a}:{b}' not in cached:
                import parts
                heroes = parts.heroes(self.plan); point, way = parts.between(heroes, a, b)
                cached[f'{a}:{b}'] = [point.tolist(), way.tolist()]
                (paths.CACHE / 'landmarks.json').write_text(json.dumps(self.lm))
            self._between[(a, b)] = tuple(np.array(v) for v in cached[f'{a}:{b}'])
        return self._between[(a, b)]

    def _over(self, a, b):
        cached = self.lm.setdefault('over', {})
        if f'{a}:{b}' not in cached:
            import parts
            heroes = parts.heroes(self.plan); cached[f'{a}:{b}'] = parts.over(heroes, a, b, self.lm['parts'][b]['face'], self.d0).tolist()
            (paths.CACHE / 'landmarks.json').write_text(json.dumps(self.lm))
        return np.array(cached[f'{a}:{b}'])

    def place(self, mark):
        """(point, axis, part index or None) of a landmark."""
        kind, _, rest = str(mark).partition(':'); P = self.lm['parts']
        if kind == 'over':
            a, _, b = rest.partition(':'); i, j = part_index(self.names, a), part_index(self.names, b)
            return self._over(i, j), self.up, i
        if kind == 'whole': return np.array(self.lm['centre']), self.up, None
        if kind in ('part', 'along'):
            i = part_index(self.names, rest); return np.array(P[i]['face']), np.array(P[i]['axis']), i
        a, _, b = rest.partition(':'); i, j = part_index(self.names, a), part_index(self.names, b)
        point, way = self._gap(i, j)
        return point, way, i

    def landmark(self, name): return self.place(name)[0].tolist()

    # --- camera --------------------------------------------------------------------------------------------------
    def _shots(self):
        """One continuous move per run of steps that share a view: a push in, a swing round the subject and a drift across it.
        A step whose label points somewhere other than its view frames both: the aim moves half-way and the field opens until the
        labelled point sits inside the caption-safe part of the picture (a label is never left pointing off screen)."""
        self.shots = []
        for n, group in enumerate(self.shot_steps):
            keys = []; sign = 1 if n % 2 == 0 else -1; g = self.travel; push = min(g, 1.7)
            for j, i in enumerate(group):
                x = self.steps[i]; scale, _, where = x['view'].partition(':'); f0, f1 = self.scales[scale]; p = np.array(self.landmark(where))
                kind, _, rest = where.partition(':')
                if scale != 'wide' and kind in ('part', 'between'):      # a close view is sized to the part it is of, not to the whole set: three teeth in a wide jaw were framed tiny (premolar shot, 29 Nov)
                    # its two smaller dimensions: a tooth is 25 mm long with its root but 8 mm across, and it is the crown that is looked at (the premolar shot stayed at a 66 mm field)
                    sizes = [float(np.sort(np.subtract(self.lm['parts'][j]['hi'], self.lm['parts'][j]['lo']))[:2].mean()) for j in (part_index(self.names, n) for n in rest.split(':')) if j is not None]
                    if sizes:
                        fit = min(sizes) * (2.6 if scale == 'macro' else 4.4); f0, f1 = min(f0, 1.18 * fit), min(f1, .8 * fit)
                if x.get('label'):
                    q = np.array(self.landmark(x['label']['at'])); off = q - p; flat = float(np.linalg.norm(off - (off @ self.d0) * self.d0))
                    if flat > .16 * f1:
                        p = (p + q) / 2; k = max(1., flat / (.32 * f1)); f0, f1 = min(f0 * k, self.scales['wide'][0]), min(f1 * k, self.scales['wide'][0])
                mean = (f0 + f1) / 2; f0, f1 = mean + (f0 - mean) * push, mean + (f1 - mean) * push
                u0, u1 = j / len(group), (j + 1) / len(group)
                lift = lambda field, u: self.lift.get(scale, .06) * field * (self.plumb if len(self.tilt.get(scale, ())) > 2 else self.up) + sign * (g - 1) * .11 * field * (u - .5) * self.right
                az, el, *upright = self.tilt.get(scale, (0., 0.))
                start = (self.starts[i], f0, *(p + lift(f0, u0)), sign * g * (.24 - .46 * u0) + az, .06 + .09 * u0 * min(g, 2.) + el, *upright)
                end = (self.ends[i], f1, *(p + lift(f1, u1)), sign * g * (.24 - .46 * u1) + az, .06 + .09 * u1 * min(g, 2.) + el, *upright)
                if keys:
                    start = (start[0], *[(a + b) / 2 for a, b in zip(keys[-1][1:], start[1:])]); keys[-1] = start
                else: keys.append(start)
                keys.append(end)
            k = np.array(keys, float)
            head = k[0] - (k[1] - k[0]) / (k[1, 0] - k[0, 0]) * 30; tail = k[-1] + (k[-1] - k[-2]) / (k[-1, 0] - k[-2, 0]) * 26
            self.shots.append(np.vstack([head, k, tail]))

    def _callouts(self):
        """A label holds 61 frames in the middle of its step, on the side with more room; one that would leave the safe field is not drawn and is listed."""
        self.callouts = []; self.dropped = []
        for i, x in enumerate(self.steps):
            if not x.get('label'): continue
            a = self.starts[i] + max(8, (x['frames'] - 61) // 2); p = self.landmark(x['label']['at'])
            spots = [self.project(p, f) for f in range(a, a + 61)]
            side = 'right' if spots[30][0] < 270 else 'left'
            reach = 31 * len(x['label']['text']) + 66             # the label box (25 px a glyph plus padding) and its clearance from the point
            safe = all(8 < px < 532 and 310 < py < 790 and (px < 460 - reach if side == 'right' else px > 24 + reach) for px, py in spots)      # the right edge from x = 460 is where the Shorts like bar and buttons sit, and the bottom strip below y = 790: nothing is placed there
            if safe: self.callouts.append((a, a + 60, x['label']['text'], tuple(p), side))
            else: self.dropped.append(dict(step=x['id'], label=x['label']['text'], at=[round(v) for v in spots[30]]))

    # --- actions -------------------------------------------------------------------------------------------------
    def _actions(self):
        _, held, families = shelf()
        self.actions = []
        for i, x in enumerate(self.steps):
            for a in x.get('actions', []):
                family = held[a['do']]['family']; params = {k: v for k, v in a.items() if k in families[family]['params']}
                act = dict(index=len(self.actions), step=i, start=self.starts[i], end=self.ends[i], name=a['do'], family=family, params=params, words=a['do'] + ' ' + held[a['do']].get('draws', ''), instrument=a.get('instrument'))
                if family == 'flow':
                    if 'at' in a:
                        _, _, part = self.place(a['at']); line = np.array(self.lm['parts'][part]['line'])
                    else:
                        line = np.array([self.place(a['from'])[0], self.place(a['to'])[0]])
                    if a.get('reverse'): line = line[::-1]
                    act.update(path=line.tolist(), at=line[0].tolist(), axis=self.up.tolist(), into=(-self.d0).tolist(), target=None)
                else:
                    point, axis, part = self.place(a['at'])
                    wall = self.lm['parts'][part].get('wall') if part is not None else None
                    flat = axis - (axis @ self.d0) * self.d0; flat = flat / (np.linalg.norm(flat) + 1e-9)
                    into = -self.d0
                    facing = any(w in (a.get('instrument') or '') for w in FACING)
                    if family in ('insert', 'deploy') and not facing:
                        into = axis * (-1 if axis @ self.up > 0 else 1) if wall else -(.8 * self.up + .6 * self.d0)
                        into = into / np.linalg.norm(into)
                    if family == 'constrict' and part is not None: point = np.array(self.lm['parts'][part]['centre'])   # a tube narrows around its own middle
                    if family == 'deposit' and part is not None:
                        P = self.lm['parts'][part]; act['params'] = deposit_limits(act['params'], float(np.max(np.subtract(P['hi'], P['lo']))), P['slot'])
                    hard = part is not None and self.lm['parts'][part]['slot'] in ('bone', 'tooth')
                    # Bone and tooth do not swell or narrow: on a hard part the swelling is drawn as the soft lining over it (the joint capsule, the gum), an added body.
                    lining = hard and family in ('swell', 'constrict')
                    act['on'] = part
                    act.update(at=np.asarray(point, float).tolist(), axis=(axis if family in ('constrict', 'deploy') else flat).tolist(), into=into.tolist(),
                               target=part if family in RESHAPE and not lining else None, lining=bool(lining))
                if family == 'thread': act['draw'] = DRAWN[str(x.get('view', 'macro')).partition(':')[0]]
                self.actions.append(act)
        self._removals()

    def _removals(self):
        """What a removal removes. A tooled ablate or excise takes off the deposits laid earlier on the same part; when the plan laid none
        and the action's words name a crust (calculus, plaque, a stone), the crust was there from the start: an implicit deposit, whole
        before the removal and coming off piece by piece during it. So a scaling film can open on a crusted gumline already being chipped."""
        extra = []
        for r in self.actions:
            draws_out = r['family'] == 'insert' and any(w in (r.get('instrument') or '') for w in ('needle', 'cannula', 'aspir'))      # a needle or cannula put in draws out what was deposited there
            if not (r['family'] in ('ablate', 'excise', 'shatter') or draws_out) or not r.get('instrument'): continue
            prior = [d for d in self.actions if d['family'] == 'deposit' and d.get('on') == r.get('on') and d['step'] < r['step'] and 'removed_by' not in d]
            for d in prior: d['removed_by'] = r['index']
            crusted = bool(prior) or r['family'] == 'shatter' or (not draws_out and r.get('on') is not None and any(w in r['words'].lower() for w in CRUST))
            if crusted: r['target'] = None; r['spares'] = True      # scaling takes the crust, not the enamel: the tooth under it keeps its own mesh (it was carved into grey grooves, 29 Nov)
            if not prior and not draws_out and r.get('on') is not None and any(w in r['words'].lower() for w in CRUST):
                P = self.lm['parts'][r['on']]; extent = float(np.max(np.subtract(P['hi'], P['lo'])))
                params = deposit_limits(dict(count=130, size_mm=.6, spread_mm=max(2. * self.radius(r), .25 * extent), shape='round'), extent, P['slot'])
                if r['family'] == 'shatter':      # the one stone the shock waves break, lodged where they meet; its size is the plan's
                    params = dict(count=1, size_mm=float(r['params'].get('size_mm', 6)), spread_mm=.5, shape='round')
                extra.append(dict(index=len(self.actions) + len(extra), step=r['step'] if r['family'] != 'shatter' else 0, start=r['start'] if r['family'] != 'shatter' else -PREROLL, end=r['start'] if r['family'] != 'shatter' else -PREROLL, name='existing ' + r['name'], family='deposit', params=params,
                                  words=r['words'], instrument=None, at=r['at'], axis=r['axis'], into=r['into'], target=None, lining=False, on=r['on'], removed_by=r['index'], implicit=True))
        self.actions += extra

    def progress(self, a, t):
        """How far the action has run on film frame t (0..1), or None outside its step. The first step's action is already under way at frame 0."""
        start = a['start'] - (self.preroll if a['step'] == 0 else 0)
        if a.get('removed_by') is not None and self.actions[a['removed_by']]['family'] == 'shatter' and not (start <= t < a['end']):      # a stone the shock waves break: whole until it cracks, gone a few frames later
            r = self.actions[a['removed_by']]; back = self.progress(r, t)
            if back is None: return 1. if t < r['start'] and (a.get('implicit') or t >= a['end']) else None
            return float(1. - min(1., max(0., (back - .3) / .12)))
        if a.get('removed_by') is not None and not (start <= t < a['end']):       # coming off: the removal's progress, backwards
            back = self.progress(self.actions[a['removed_by']], t)
            return None if back is None else float(1. - back)
        if not start <= t < a['end']: return None
        u = (t - start + 1) / (a['end'] - start)
        if a['family'] == 'swell': u *= 1 + .07 * math.sin(t * .42) * (1 - u)         # inflamed tissue throbs as it swells
        return float(min(1., max(0., u)))

    def tool_pose(self, a, t):
        """(tip point, unit direction from the tip up the handle) of the action's instrument on film frame t, or None when it is out of the picture.
        The tip follows what the action does (down a bore, along a track, across a cut), rests a little off the surface, comes in over the
        first 14 frames of the step and leaves over the last 10. A powered tip (scaler, bur) vibrates."""
        if not a.get('instrument'): return None
        u = self.progress(a, t)
        if u is None: return None
        p = a['params']; at, axis, into = (np.array(a[k], float) for k in ('at', 'axis', 'into')); f = a['family']
        if f == 'shatter':      # the head stays outside the body, square to the skin over the stone, its cushion on the skin; it does not move in
            out = self.outward(a); tip = at + out * self.standoff(a); start = a['start'] - (self.preroll if a['step'] == 0 else 0)
            away = max(0., 1 - (t - start) / 30.) ** 2 + max(0., 1 - (a['end'] - 1 - t) / 20.) ** 2
            return tip + out * 120. * away, out
        if f == 'trephine':      # the crown sinks with the cut (primitives.TREPHINE_LEAD: the cut starts above the landmark's plane)
            D = float(p.get('depth_mm', 7)); lead = 5.5; tip = at + into * min(D, (D + lead) * min(1., u / .6) - lead)      # primitives.TREPHINE_LEAD: it comes down on the bone as the cut sinks
        elif f in ('insert', 'bore'): tip = at + into * float(p.get('depth_mm', 12)) * u
        elif f == 'ablate': tip = at + axis * float(p.get('length_mm', 16)) * u
        elif f == 'incise': tip = at + axis * (float(p.get('length_mm', 22)) * (u - .5) - (.8 if p.get('sweep') else 0.)) + into * min(float(p.get('depth_mm', 6)), 5.) * .75      # the blade is in the cut, not over it
        elif f == 'excise' and p.get('flap'):      # round the arc over the top, as the cut goes (primitives.field), then drawn back from the finished cut
            R = self.radius(a); psi0 = math.acos(-FLAP_HINGE); psi = -psi0 + 2 * psi0 * min(1., u / .5); side = np.cross(axis, into)
            tip = at + R * (math.cos(psi) * axis + math.sin(psi) * side) + into * 2.2
        else: tip = at + axis * self.radius(a) * (2 * u - 1)
        hollow = a['target'] is None and f == 'insert' and abs(float(into @ self.d0)) < .5
        # Up and out of the picture, a little away from the lens: with the handle toward the camera the shank filled the frame, out of focus (스케일링 draft, 29 Nov).
        handle = -into if hollow else self.up * .8 + self.right * .32 - into * .22 - self.d0 * .25
        if any(w in a['instrument'] for w in FACING): handle = self.d0 * .5 + self.up * .8 + self.right * .15      # face-on to the work, tilted up so the lens sees the cut round it
        if 'implant' in a['instrument']: handle = self.d0 + (self.up * .7 + self.right * .1) * 1.2 * (1 - u) ** 2      # an implant comes in tilted and is square to the opening when it sits
        handle = handle / np.linalg.norm(handle)
        tip = tip + handle * .3
        start = a['start'] - (self.preroll if a['step'] == 0 else 0)
        away = max(0., 1 - (t - start) / 14.) ** 2 + max(0., 1 - (a['end'] - 1 - t) / 10.) ** 2
        tip = tip + handle * 70. * away
        if f == 'excise' and p.get('flap'): tip = tip + handle * 70. * min(1., max(0., (u - .5) / .12)) ** 2     # the blade leaves once the ring is cut and the flap comes up
        if any(w in a['instrument'] for w in WET): tip = tip + np.cross(handle, self.d0) * .22 * math.sin(t * 2.9) + handle * .1 * math.sin(t * 4.3)
        return tip, handle

    def outward(self, a):
        """Unit direction from a shatter's stone out through the nearest skin, across the view (a head between the lens and the stone would hide it)."""
        at = np.array(a['at'], float); skins = [p for p in self.lm['parts'] if p.get('slot') == 'skin']
        way = (np.array(skins[0]['centre'], float) - at) if skins else self.right.copy()
        if skins:      # the skin's centre lies inside the body: go the other way, to its nearer side
            lo, hi = np.array(skins[0]['lo'], float), np.array(skins[0]['hi'], float); near = np.where(at - lo < hi - at, lo, hi); k = int(np.argmin(np.abs(at - near))); way = np.zeros(3); way[k] = np.sign(near[k] - at[k]) or 1.
        way = way - (way @ self.d0) * self.d0
        if np.linalg.norm(way) < 1e-6: way = self.right.copy()
        return way / np.linalg.norm(way)

    def standoff(self, a):
        """mm from the stone to the head's cushion: to the skin along outward() when the set has skin, else the head's focal distance."""
        import instruments as I
        focus = I.FOCUS_MM.get('shockwave_head', 150.); skins = [p for p in self.lm['parts'] if p.get('slot') == 'skin']
        if not skins: return focus
        at, out = np.array(a['at'], float), self.outward(a); lo, hi = np.array(skins[0]['lo'], float), np.array(skins[0]['hi'], float)
        exits = [((hi[k] if out[k] > 0 else lo[k]) - at[k]) / out[k] for k in range(3) if abs(out[k]) > 1e-6]
        return float(min(focus, max(10., min(exits) + 2.)))

    def pulses(self):
        """The shock waves of each shatter: [{at, out, start, end, every, standoff}]. A pulse leaves the head's cushion as a wide ring and closes on the stone (build_parts draws it)."""
        return [dict(action=a['index'], at=a['at'], out=self.outward(a).tolist(), start=a['start'] - (self.preroll if a['step'] == 0 else 0) + 24, end=a['end'] - 16, every=18, standoff=self.standoff(a))
                for a in self.actions if a['family'] == 'shatter']

    def disc_pose(self, a, t):
        """(centre, tilt, spin) of the disc a trephine frees on film frame t, or None while it is still in the bone or out of the picture: it rests in its ring until the cut is through,
        then tips up, turns and rises out of the opening, toward the lens and up out of the shot. tilt and spin are radians about the screen's right axis and the disc's own axis."""
        u = self.progress(a, t)
        if u is None or u < .55: return None
        v = min(1., max(0., (u - .6) / .4)); at = np.array(a['at'], float); toward = -np.array(a['into'], float)
        centre = at + toward * (.15 + 16. * v ** 2) + self.up * (130. * v ** 2.2) + self.right * (30. * v ** 2)
        return centre, 1.0 * v ** 1.4, 2.6 * v

    def flap_angle(self, a, t):
        """Radians a flap (an excise with flap=1) is turned about its hinge on film frame t, or None while it is not a separate piece yet: it comes free when the ring is cut (half the step), is turned back
        over the next 40 % of it and stays turned."""
        start = a['start'] - (self.preroll if a['step'] == 0 else 0)
        u = (t - start + 1) / (a['end'] - start)
        if u < .5: return None
        v = min(1., (u - .5) / .4); return FLAP_ANGLE * (3 * v ** 2 - 2 * v ** 3)

    # --- threads, one by one, as the needle lowers them -------------------------------------------------------------
    def thread_clock(self, a, i):
        """Film frame at which thread i of a `thread` action starts to come down."""
        n = max(int(a['params'].get('count', 6)), 1); return a['start'] + 12 + i * min(STAGGER, (a['end'] - a['start'] - 60) // n)

    def descent(self, a):
        """Frames a thread takes to go down. The needle arrives (ARRIVE), goes down, waits 2 frames and is drawn back over 8 before it is due at the next thread: when the
        threads follow each other faster than that allows, the descent is what gives. Before this the needle was still down in the tissue when its turn at the next thread
        began, and it went from the one to the other in a frame (brain-implant run 17, f1100)."""
        n = max(int(a['params'].get('count', 6)), 1); every = min(STAGGER, (a['end'] - a['start'] - 60) // n)
        return max(8, min(DESCENT, every - ARRIVE - 10))

    def thread_lift(self, a, i, t):
        """mm that thread i is held above the cortex on frame t: out of the picture (HIGH) before its turn, brought down to LIFT0 with the needle over the ARRIVE frames before, lowered to 0 over DESCENT frames, and there it stays."""
        t0 = self.thread_clock(a, i)
        if t < t0:
            v = min(1., max(0., (t - (t0 - ARRIVE)) / ARRIVE)); return HIGH + (LIFT0 - HIGH) * (3 * v ** 2 - 2 * v ** 3)
        v = min(1., max(0., (t - t0) / self.descent(a))); return LIFT0 * (1 - (3 * v ** 2 - 2 * v ** 3))

    def needle_lift(self, a, i, t):
        """mm the needle's tip is above where thread i's tip lies in the tissue: with the thread while it comes in and goes down, then drawn back out of the picture (HIGH)."""
        t0 = self.thread_clock(a, i); w = min(1., max(0., (t - (t0 + self.descent(a) + 2)) / 8.))
        return max(self.thread_lift(a, i, t), HIGH * (3 * w ** 2 - 2 * w ** 3))

    def needle_thread(self, a, t):
        """Index of the thread the needle is working on at film frame t (the last one whose arrival has begun), or None before the first."""
        n = int(a['params'].get('count', 6)); live = [i for i in range(n) if t >= self.thread_clock(a, i) - ARRIVE]
        return live[-1] if live else None

    def dimple(self, a, i, t):
        """0..1: how far the cortex under thread i is pressed in. The surface gives under the tip, then the tip pierces it and the surface springs back."""
        t0 = self.thread_clock(a, i)
        d = self.descent(a)
        if t < t0 + d: lift = self.thread_lift(a, i, t); return float(max(0., 1 - lift / 1.1) ** 1.6)
        return float(max(0., 1 - (t - t0 - d) / 6.) ** 2)

    def spikes(self, t, count):
        """([firing 0..1 for each thread], how strongly pulses run up the threads) at film frame t. Nothing fires until the signals step starts; then each thread's contacts fire in bursts of their own."""
        step = next((i for i, x in enumerate(self.steps) if x['id'] == 'signals'), None)
        if step is None: step = max((a['step'] for a in self.actions if a['family'] == 'thread'), default=0) + 1
        start = self.starts[step] if step < len(self.starts) else self.N; on = min(1., max(0., (t - start + 6) / 40.))
        out = []
        for i in range(count):
            rng = np.random.default_rng(101 + i); times = np.cumsum(rng.uniform(10, 30, 60)) + start - 4 + 12 * i
            fire = sum((1 - np.exp(-(t - T) / 2.2)) * np.exp(-(t - T) / 8.) for T in times if 0 <= t - T < 60)      # a spike rises over a few frames and fades over many: never a one-frame flash
            out.append(float(on * min(1., .9 * fire)))
        return out, on

    def shown(self, a, scene):
        """Which mesh of action `a` a scene frame shows: 'frame', 'final' or None."""
        t = self.film_clock(scene)
        if self.progress(a, t) is not None: return 'frame'
        if a.get('removed_by') is not None:
            taker = self.actions[a['removed_by']]
            if t >= taker['end']: return None                                       # taken off
            if a.get('implicit'): return 'final'                                   # there from the start
        return 'final' if t >= a['end'] else None

    def radius(self, a):
        p = a['params']
        return float(p.get('radius_mm', p.get('spread_mm', p.get('length_mm', 10) / 2)))

    def heat(self, t):
        """(point, radius, amount 0..1): the reddened spot on film frame t; tissue that is swollen or opened stays red. Every action that has begun to open or swell contributes its own
        spot in proportion to how red it is, so that the redness moves from one action's place to the next without a frame where it jumps (the retract-to-drill hand-over was a hard cut)."""
        spots = []
        for a in self.actions:
            if a['family'] not in WOUND + ('swell', 'deposit', 'constrict'): continue
            u = self.progress(a, t)
            amount = (1. if t >= a['end'] else 0.) if u is None else min(1., u * 1.6)
            if a['family'] == 'swell' and u is not None: amount *= 1 + .12 * math.sin(t * .42)
            if amount > 0: spots.append((np.array(a['at'], float), 1.7 * self.radius(a) + 4, min(1., amount) * (.55 if a['family'] in ('deposit', 'constrict') else 1.)))
        if not spots: return [0., 0, 0], 1., 0.
        weight = np.array([x[2] for x in spots]); at = sum(w * x[0] for w, x in zip(weight, spots)) / weight.sum(); radius = float(sum(w * x[1] for w, x in zip(weight, spots)) / weight.sum())
        return at.tolist(), radius, float(weight.max())

    def drive(self, t):
        at, radius, amount = self.heat(t)
        out = {'@Heat': dict(heat_at=list(at), heat_radius=radius, heat_amount=amount)}
        thread = next((a for a in self.actions if a['family'] == 'thread'), None)
        if thread:      # the contacts' firing and the pulses on the threads (build_parts makes the group Spikes when a plan lays threads)
            n = int(thread['params'].get('count', 6)); p, wave = self.spikes(t, n); out['@Spikes'] = dict({f'p{i}': v for i, v in enumerate(p)}, clock=t / 30., wave=wave)
        return out

    def debris(self):
        """Particles the scene throws from each action: [{at, dir, start, end, count, reach, size, kind}] on the film clock."""
        out = []
        for a in self.actions:
            start = a['start'] - (self.preroll if a['step'] == 0 else 0); r = self.radius(a)
            if a['family'] in WOUND:
                # Blood at a cut is drawn by build_parts from the cut's own edge (dress.py): a film, runs and a pool, never flying beads.
                slot = self.lm['parts'][a['on']]['slot'] if a.get('on') is not None else 'organ'
                if slot in ('bone', 'tooth'):      # bone dust and chips fly from a cut bone; a blade through skin throws nothing
                    out.append(dict(at=a['at'], dir=(-np.array(a['into'])).tolist(), start=start, end=a['end'], count=150, reach=3. * r + 6, size=max(.12, r * .035), kind='chip', slot=slot))
            if a.get('instrument') and any(w in a['instrument'] for w in WET):       # a powered tip runs under water: a fine spray leaves it
                out.append(dict(at=a['at'], dir=(-np.array(a['into'])).tolist(), start=start, end=a['end'], count=320, reach=3. * r + 10, size=max(.16, r * .06), kind='water', tool=a['index']))
            if a['family'] in WOUND: pass
            elif a['family'] == 'deposit':
                out.append(dict(at=a['at'], dir=self.d0.tolist(), start=start, end=a['end'], count=240, reach=2.6 * r + 6, size=max(.12, a['params'].get('size_mm', 2) * .07), kind='grain', inward=True))
            elif a['family'] == 'flow':
                out.append(dict(at=a['path'][0], path=a['path'], dir=self.d0.tolist(), start=start, end=self.N, count=90, reach=2.5 * r + 3, size=max(.25, r * .22), kind='drop'))
        return out

    def shards(self):
        """What flies when a removal breaks a deposit: [{deposit, tool, start, end, count, size, reach}]. Each piece of the crust cracks
        into about three shards at the instrument's tip as it comes off; they are thrown away from the tip, tumble, and fall or wash away
        over 6-12 frames (build_parts animates them). A crust that only vanished piece by piece is the static look the owner refused."""
        out = []
        for d in self.actions:
            if d['family'] != 'deposit' or d.get('removed_by') is None: continue
            r = self.actions[d['removed_by']]; size = float(d['params'].get('size_mm', 2))
            if r['family'] == 'shatter':      # sand-like grains that part where the stone was and wash down the tube (toward the lower end of its centre line)
                line = np.array(self.lm['parts'][d['on']]['line'], float) if d.get('on') is not None else None
                down = (line[0] if line[0] @ self.up < line[-1] @ self.up else line[-1]) - np.array(r['at'], float) if line is not None and len(line) > 1 else -self.up
                out.append(dict(kind='shard', wash=True, deposit=d['index'], tool=r['index'], at=r['at'], dir=(down / (np.linalg.norm(down) + 1e-9)).tolist(), start=r['start'] - (self.preroll if r['step'] == 0 else 0), end=r['end'],
                                count=int(r['params'].get('count', 40)), size=max(.35, size * .16), reach=4. * size + 8.))
                continue
            out.append(dict(kind='shard', deposit=d['index'], tool=r['index'], at=r['at'], dir=(-np.array(r['into'])).tolist(), start=r['start'] - (self.preroll if r['step'] == 0 else 0), end=r['end'],
                            count=int(min(560, 4 * int(d['params'].get('count', 40)))), size=max(1.1, 1.8 * size), reach=14. * size + 10.))      # a chip you can see: 0.5 mm flakes were specks on a 40 mm field (frames 296-307 of the 스케일링 draft)
        return out

    def sound_cues(self):
        from event_cues import action_cues, plan_cues
        return plan_cues(self.plan) if hasattr(self, 'plan') else action_cues(self.actions, self.N)
