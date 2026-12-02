"""The plan of an operative_field film as numbers: shots, the master clock each step runs on, camera, callouts and sound cues. No Blender import.

An operative field is the approved ingrown-toenail master made reusable (warehouse/fieldkit): a skin surface with shape keys, a nail plate, a section, a
drape, and procedures (inject, free_edge, split_plate, extract_strip, swab) whose instruments touch the tissue. A plan names, per step, a view `mode`
(ext, sect, surg, sect2), a camera path from plan.cameras, and the procedure that step shows. fieldkit.timeline holds each procedure on the master's own
clock; this class maps the step onto it, so a step of any length runs the whole procedure. `problems(plan)` lists why a plan cannot be composed.
"""
import json
import math
import re
import sys
import numpy as np
import paths
from state import TubeState, HOLD, FADE, duration_misses, film_frames, title_back_of

sys.path.insert(0, str(paths.KIT / 'warehouse'))
MODES = ('ext', 'sect', 'surg', 'sect2')
SOUND = dict(hook_press=('wet',), section_pulse=('wet',), inject=('wet',), free_edge=('wet', 'rush'), split_plate=('wet', 'rush'), extract_strip=('wet', 'rush'), swab=('wet',), after=('wet',))
PROCEDURES = dict(hook_press=(0, 84), section_pulse=(84, 188), inject=(188, 292), free_edge=(292, 405), split_plate=(405, 540), extract_strip=(540, 660), swab=(660, 810), after=(810, 900))
LANDMARKS = ('tip', 'fold', 'root', 'site')
# Each field on the shelf: its clock (procedure windows, landmarks, sound, camera jolts) and the module that poses its scene.
KITS = {'great_toe_nail_unit': dict(timeline='fieldkit.timeline', operate='fieldkit.operate', build='toe'),
        'fingertip_pulp': dict(timeline='fieldkit.finger_timeline', operate='fieldkit.finger_operate', build='finger'),
        'subungual_nail': dict(timeline='fieldkit.nail_timeline', operate='fieldkit.nail_operate', build='finger'),
        'carpal_tunnel_palm': dict(timeline='fieldkit.palm_timeline', operate='fieldkit.palm_operate', build='palm'),
        'carpal_tunnel_hand': dict(timeline='fieldkit.wrist_timeline', operate='fieldkit.wrist_operate', build='wrist')}
FIELDS = tuple(KITS)
MASTER_FRAMES = 900                # the length of a field's own clock unless its timeline names MASTER_FRAMES (the whole-hand release runs on a 2-minute clock); a step stretches its procedure's window
NEW_VIEWS, NEW_VIEWS_FRAMES = 4, 900     # at most 4 new views in every 30 s of film (a 30 s film: 4, as before; 120 s: 16)


def max_new_views(n):
    """The most new_view dissolves a film of n frames may have: NEW_VIEWS for each 30 s, rounded down, never fewer than NEW_VIEWS."""
    return max(NEW_VIEWS, n * NEW_VIEWS // NEW_VIEWS_FRAMES)
JOLTS = (443, 475, 507)           # the toe master's three bites of the nail splitter, on its clock


def kit(field):
    """(PROCEDURES, LANDMARKS, SOUND, JOLTS) of a field's clock; the toe's own tables stand in where its timeline does not name them."""
    import importlib
    T = importlib.import_module(KITS[field]['timeline'])
    return getattr(T, 'MASTER_WINDOWS', PROCEDURES), getattr(T, 'LANDMARKS', LANDMARKS), getattr(T, 'SOUND', SOUND), getattr(T, 'JOLTS', JOLTS)


def problems(plan):
    out = []; steps = plan.get('steps') or []; sub = plan.get('subject') or {}
    if duration_misses(plan): return duration_misses(plan)
    N = film_frames(plan); TITLE_BACK = title_back_of(N)
    if sub.get('field') not in FIELDS: return [f"subject.field {sub.get('field')!r} is not an operative field on the shelf: {list(FIELDS)}"]
    PROCEDURES, LANDMARKS, _, _ = kit(sub['field'])
    if sum(s.get('frames', 0) for s in steps) != N: out.append(f"steps sum to {sum(s.get('frames', 0) for s in steps)} frames, the film is {N}")
    if sum(bool(s.get('new_view')) for s in steps[1:]) > max_new_views(N): out.append(f'more than {max_new_views(N)} new_view dissolves')
    cams = plan.get('cameras') or {}
    for name, keys in cams.items():
        if len(keys) < 2 or any(len(k) != 5 or len(k[1]) != 3 for k in keys): out.append(f"camera path {name!r}: keys are [frame, [x, y, z] mm, azimuth deg, elevation deg, field height mm], at least two")
    labels, ids = [], []
    for i, s in enumerate(steps):
        w = f"step {s.get('id', i)}"; ids.append(s.get('id'))
        length = s.get('frames', 0) - (N - TITLE_BACK if i == len(steps) - 1 else 0)
        if length < HOLD: out.append(f"{w}: {length} frames on screen, a caption needs {HOLD} (the last step loses {N - TITLE_BACK} to the returning title)")
        if 'caption_window' in s:
            a, b = s['caption_window']
            if not 0 <= a < b <= length or b - a < HOLD:
                out.append(f'{w}: caption_window must stay inside its step and hold for {HOLD} frames')
        cap = s.get('caption') or []
        if not 1 <= len(cap) <= 2 or not all(isinstance(c, str) and c.strip() for c in cap): out.append(f"{w}: caption must be one or two lines")
        elif s.get('keyword') not in ' '.join(cap): out.append(f"{w}: keyword {s.get('keyword')!r} is not in the caption")
        if s.get('procedure') not in PROCEDURES: out.append(f"{w}: procedure {s.get('procedure')!r} is not one of {list(PROCEDURES)}")
        if s.get('mode') not in MODES: out.append(f"{w}: mode {s.get('mode')!r} is not one of {list(MODES)}")
        if s.get('camera') not in cams: out.append(f"{w}: camera {s.get('camera')!r} is not in plan.cameras {list(cams)}")
        if i and s.get('new_view') is None: out.append(f"{w}: say new_view true or false")
        if s.get('transition', 'dissolve') not in ('wipe', 'dissolve'): out.append(f'{w}: transition must be wipe or dissolve')
        if s.get('transition') == 'wipe' and not s.get('new_view'): out.append(f'{w}: a wipe needs a new camera view')
        if not re.fullmatch(r'\d{6,9}', str(s.get('pmid', ''))): out.append(f"{w}: cites no pmid")
        if s.get('label'):
            labels.append(s['label'].get('text'))
            if s['label'].get('at') not in LANDMARKS: out.append(f"{w}: label at {s['label'].get('at')!r} is not one of {list(LANDMARKS)}")
            if s.get('frames', 0) < 71: out.append(f"{w}: a labelled step needs 71 frames")
    if len(set(ids)) != len(ids): out.append('step ids repeat')
    if not out: out += visibility_misses(plan)
    out += [f"label {t!r} is used {labels.count(t)} times; a label is shown once" for t in sorted(set(labels)) if labels.count(t) > 1]
    return out


class FieldState(TubeState):
    dist = 320.
    basis = (np.array([1., 0, 0]), np.array([0, 0, -1.]), np.array([0, 1., 0]))     # right, forward, up of the toe frame (+X toward the ingrown fold, +Y dorsal, +Z distal)
    scales = {}

    def __init__(self, plan=None, lm=None):
        self.plan = plan or json.loads(paths.PLAN.read_text()); self.lm = {}; self._clock(self.plan); N = self.N
        self.field = self.plan['subject']['field']; self.windows, self.landmarks, self.sound, jolts = kit(self.field)
        s = self.steps = self.plan['steps']
        self.starts = [int(v) for v in np.cumsum([0] + [x['frames'] for x in s])[:-1]]; self.ends = self.starts[1:] + [N]
        tune = paths.CACHE / 'tune.json'      # the probe raises the camera's travel for a film that reads too still
        self.travel = float(json.loads(tune.read_text()).get('travel', 1.0)) if tune.exists() else 1.0
        stage = lambda x: tuple(x['stage']) if x.get('stage') else None
        import importlib
        Tm = importlib.import_module(KITS[self.field]['timeline']); lead = FADE if getattr(Tm, 'CAPTION_LEADS_DISSOLVE', False) else 0
        self.cues = [(a - (lead if i and x.get('new_view') and x.get('transition') != 'wipe' else 0), x['caption'], x['keyword'], stage(x)) for i, (a, x) in enumerate(zip(self.starts, s))] + [(self.title_back, s[0]['caption'], s[0]['keyword'], stage(s[0]))]; self.lead = lead
        if getattr(Tm, 'LOOP_CAPTION_AT_END', False): self.cues[-1] = (self.loop[1], *self.cues[-1][1:])
        self.caption_spans = [(a + x['caption_window'][0], a + x['caption_window'][1]) if 'caption_window' in x
                              else (self.cues[i][0], self.cues[i + 1][0]) for i, (a, x) in enumerate(zip(self.starts, s))]
        self.caption_spans.append((self.cues[-1][0], N))
        news = [i for i, x in enumerate(s) if i and x.get('new_view')]
        # A cutaway is revealed with an opaque spatial wipe: each pixel belongs to
        # one complete shot, so the exterior and cut face never become ghosts.
        self.wipes = [(self.starts[i] - 32, self.starts[i]) for i in news if s[i].get('transition') == 'wipe']
        self.dissolves = [(self.starts[i] - (32 if s[i].get('transition') == 'wipe' else FADE), self.starts[i]) for i in news] + [self.loop]
        self.shot_steps = [list(range(a, b)) for a, b in zip([0] + news, news + [len(s)])]
        self.modes = [s[g[0]]['mode'] for g in self.shot_steps]
        self.paths = [self.plan['cameras'][s[g[0]]['camera']] for g in self.shot_steps]
        self.shots = self.paths
        import importlib
        self.T = importlib.import_module(KITS[self.field]['timeline'])
        self.master_frames = getattr(self.T, 'MASTER_FRAMES', MASTER_FRAMES)
        self.jolts = [self.film_frame(m, jolts) for m in jolts]
        self._callouts()

    # --- the master's clock --------------------------------------------------------------------------------------
    def master_time(self, t):
        """Frame on the master's clock for film frame t: each step runs its procedure's whole window; outside the steps the nearest step's pace goes on."""
        i = max([k for k, a in enumerate(self.starts) if a <= t] or [0])
        a, b = self.starts[i], self.ends[i]; m0, m1 = self.windows[self.steps[i]['procedure']]
        return m0 + (t - a) * (m1 - m0) / max(1, b - a)

    def film_frame(self, m, _=None):
        """Film frame at which the clock reads m (the inverse of master_time) in the step whose window holds it."""
        for i, x in enumerate(self.steps):
            m0, m1 = self.windows[x['procedure']]
            if m0 <= m < m1: return self.starts[i] + (m - m0) * (self.ends[i] - self.starts[i]) / (m1 - m0)
        return m * self.N / self.master_frames      # outside every step's window: the clock's frame at the film's own scale (a 30 s film on a 900-frame clock: unchanged)

    # --- camera: the master's (anim.py camera()): an eased move between keys, a faint hand-held drift ---------------
    def camera(self, shot, t):
        keys = self.paths[shot]; f0 = float(t); f = min(max(f0, keys[0][0]), keys[-1][0])
        for ka, kb in zip(keys[:-1], keys[1:]):
            if ka[0] <= f <= kb[0]: break
        L = lambda a, b, u: np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u
        u = (f - ka[0]) / (kb[0] - ka[0]); e = .7 * u + .3 * u * u * (3 - 2 * u)
        if f0 < keys[0][0]: e = .7 * (f0 - ka[0]) / (kb[0] - ka[0]); f = f0      # before the first key the move is continued backwards at its starting speed (the loop's pre-roll)
        height = ka[4] * (kb[4] / ka[4]) ** e
        w = lambda a, b, c: math.sin(.071 * f + a) + .5 * math.sin(.173 * f + b) + .22 * math.sin(.61 * f + c)
        g = self.travel      # 1 = the master's own hand-held drift; more is a wider drift and a slow swing round the subject
        tg = L(ka[1], kb[1], e) + height * .0045 * g * np.array([w(.3, 1.1, 2.0), w(2.2, .4, 5.1), w(4.0, 3.3, .7)])
        for b0 in self.jolts:      # the splitter's bites, the point breaking through, the cutters snapping: each jolts the hand
            if self.modes[shot] == 'surg' and f >= b0: tg = tg + height * .012 * math.exp(-(f - b0) / 4.) * math.cos((f - b0) * .9) * np.array([.3, 0, 1.])
        az = math.radians(float(L(ka[2], kb[2], e)) + .35 * w(1.7, 2.9, 4.4) + 4. * (g - 1) * math.sin(.021 * f)); el = math.radians(float(L(ka[3], kb[3], e)) + .30 * w(5.2, .9, 3.1) + 2.5 * (g - 1) * math.sin(.014 * f + 1.))
        return tg, np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]), float(height)

    def distance(self, height):
        """Camera to aim, mm, for a field height: the master's fixed 320 mm, unless the timeline's camera_dist backs the camera off for the wide views (the whole hand)."""
        f = getattr(self.T, 'camera_dist', None)
        return float(f(height)) if f else self.dist

    def project(self, point, f):
        """Design-pixel position (540 x 960) of a world point on frame f, at the distance the renderer puts the camera."""
        aim, d, height = self.camera(*self.shot_of(f)); dist = self.distance(height)
        forward = -d; right = np.cross(forward, self.basis[2]); right /= np.linalg.norm(right); up = np.cross(right, forward)
        v = np.asarray(point, float) - (aim + dist * d); depth = float(v @ forward)
        return 270 + 960 * float(v @ right) / (depth * height / dist), 480 - 960 * float(v @ up) / (depth * height / dist)

    def landmark(self, name): return list(self.T.landmark(name))

    def _callouts(self):
        self.callouts = []; self.dropped = []
        for i, x in enumerate(self.steps):
            if not x.get('label'): continue
            a = self.starts[i] + max(8, (x['frames'] - 61) // 2); p = self.landmark(x['label']['at'])
            event = getattr(self.T, 'EVENTS', {}).get(x['label']['at'])
            if event is not None: a = max(a, int(math.ceil(self.film_frame(event))) + 2)      # a label shows only once its landmark exists
            end = min(a + 60, self.ends[i]); px = self.project(p, a + 30)[0]
            self.callouts.append((a, end, x['label']['text'], tuple(p), 'right' if px < 300 else 'left'))

    def drive(self, t): return {}

    def sound_cues(self):
        """(first frame, last frame, cue) for the mix. A field whose timeline names its SOUND_EVENTS (clock frame, last clock frame, cue) gets exactly those, sound for what is on
        screen and nothing in between (owner, 1 Dec 2026: "반복되는 퓨슈슉 소리 거슬려"); a timeline without them keeps the older rule, which soundcheck.misses refuses for a new film."""
        events = getattr(self.T, 'SOUND_EVENTS', None)
        if events is not None:
            return sorted((int(round(self.film_frame(a))), min(self.N - 1, int(round(self.film_frame(b)))), name) for a, b, name in events)
        cues = []
        for i, x in enumerate(self.steps):
            lo, hi = max(0, self.starts[i]), min(self.N - 1, self.ends[i] - 1); names = self.sound[x['procedure']]
            cues.append((lo, min(hi, lo + 26), names[-1]))
            cues += [(f, min(hi, f + 16), names[0]) for f in range(lo + 8, hi - 10, 34)]
        return sorted(cues)


def visibility_misses(plan):
    """Caption windows whose named instrument or event is not on screen: for each procedure's items (the field timeline's SHOWN), the share of the caption's frames
    on which it is visible, and whether it already is on the first frame. Labels that start before their landmark's event (EVENTS) are listed too. Fields whose timeline names none are not checked."""
    st = FieldState(plan); T = st.T; shown = getattr(T, 'SHOWN', None)
    if not shown: return []
    out = []; cue_t = [c[0] for c in st.cues]
    for i, x in enumerate(st.steps):
        a, b = st.caption_spans[i]; frames = range(a, b)
        for name, pred, strict, share in shown.get(x['procedure'], []):
            on = [bool(pred(st.master_time(t))) for t in frames]
            if sum(on) < share * len(on): out.append(f"step {x['id']}: caption {x['caption']} is up for {len(on)} frames but {name} is on screen on {sum(on)} (needs {share:.0%})")
            if strict and not on[0]: out.append(f"step {x['id']}: {name} is not on screen on the caption's first frame {a}")
    events = getattr(T, 'EVENTS', {})
    for (s, e, text, *_), x in zip(st.callouts, [x for x in st.steps if x.get('label')]):
        ev = events.get(x['label']['at'])
        if ev is not None and s < st.film_frame(ev): out.append(f"label {text!r} starts at film frame {s}, before its landmark exists (clock {ev})")
    return out
