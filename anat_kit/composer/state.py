"""The plan as numbers: cues, dissolves, surges, burn, acidity, camera and labels, frame by frame. No Blender import.

A plan names steps, views, actions and landmarks from vocabulary.json; everything timed or placed is derived here, the same
way for every plan. `problems(plan)` lists why a plan cannot be composed; make.py refuses before any geometry is made.
"""
import json
import math
import re
import numpy as np
import paths

VOC = json.loads((paths.HERE / 'vocabulary.json').read_text())
N, FPS, DIST, FADE = 900, 30, 700., 16     # N: the default film (30 s); a plan's own length is film_frames(plan)
DEFAULT_SECONDS, MAX_SECONDS, MIN_SECONDS = 30, 180, 10     # vertical Shorts run to 3 minutes
PREROLL = 30                                                # frames of loop pre-roll stored after the film's own frames in the scene
SCALES = dict(macro=(66., 44.), mid=(175., 112.), wide=(300., 215.))     # field height at the start and the end of a step, mm
HOLD = 63                                                             # frames: 1.5 s at full opacity plus the caption fades
LOOP = (880, 898); TITLE_BACK = 888       # the 30 s film's; loop_of(n) and title_back_of(n) are the same offsets from the end of an n-frame film


def duration_misses(plan):
    """Why plan.duration_s is not a film length; [] for no field (30 s) or a whole number of frames between MIN_SECONDS and MAX_SECONDS."""
    d = (plan or {}).get('duration_s', DEFAULT_SECONDS)
    if isinstance(d, bool) or not isinstance(d, (int, float)): return [f"duration_s {d!r} is not a number of seconds"]
    if not MIN_SECONDS <= d <= MAX_SECONDS: return [f"duration_s {d} is outside {MIN_SECONDS}-{MAX_SECONDS} s (vertical Shorts run to {MAX_SECONDS} s)"]
    if abs(d * FPS - round(d * FPS)) > 1e-6: return [f"duration_s {d} is not a whole number of frames at {FPS} fps"]
    return []


def film_frames(plan=None):
    """Frames in the plan's film: plan.duration_s (seconds, default 30) at 30 fps. 30 s is 900 frames, as before."""
    bad = duration_misses(plan)
    if bad: raise ValueError(bad[0])
    return round((plan or {}).get('duration_s', DEFAULT_SECONDS) * FPS)


def in_field(x, y): return 4 < x < 536 and 300 < y < 800      # the composer's safe field for a label anchor, design pixels


def safe_window(project, a, lo, hi, length=60):
    """First frame, searching outward from `a` within [lo, hi], where the anchor `project(f)` stays in the safe field for the whole label run (a..a+length). The camera moves during a step, so the middle of
    the step is not always where the landmark is on the picture (7 Dec 2026 reflux: a junction label at y 846 at f203). None fits: `a` is kept and the composer refuses it."""
    for d in range(0, max(a - lo, hi - a) + 1):
        for c in ((a,) if d == 0 else (a - d, a + d)):
            if lo <= c <= hi and all(in_field(*project(f)) for f in range(c, c + length + 1)): return c
    return a


def loop_of(n): return (n - 20, n - 2)                      # the dissolve back to the opening view
def title_back_of(n): return n - 12                         # the frame the opening caption returns on


def problems(plan):
    """Every reason this plan cannot be composed, in the planner's words."""
    out = []; steps = plan.get('steps') or []
    if not steps: return ['the plan has no steps']
    if duration_misses(plan): return duration_misses(plan)
    N, TITLE_BACK = film_frames(plan), title_back_of(film_frames(plan))
    if (plan.get('subject') or {}).get('kind') == 'part_set':
        import pstate
        return pstate.problems(plan)
    if (plan.get('subject') or {}).get('kind') == 'operative_field':
        import fstate
        return fstate.problems(plan)
    import organs
    sub = organs.subject(plan)
    if sub.get('kind') not in VOC['subjects']: out.append(f"subject.kind {sub.get('kind')!r} is not in the vocabulary: {list(VOC['subjects'])}")
    elif not organs.supported(plan): out.append(f"subject {sub} has no meshes in the library: {VOC['subjects'][sub['kind']]['supported']}")
    if sum(s.get('frames', 0) for s in steps) != N: out.append(f"steps sum to {sum(s.get('frames', 0) for s in steps)} frames, the film is {N}")
    if sum(bool(s.get('new_view')) for s in steps[1:]) > VOC['film']['max_new_views']: out.append('more than 4 new_view dissolves')
    labels, ids = [], []
    for i, s in enumerate(steps):
        w = f"step {s.get('id', i)}"
        ids.append(s.get('id'))
        length = s.get('frames', 0) - (N - TITLE_BACK if i == len(steps) - 1 else 0)
        if length < HOLD: out.append(f"{w}: {length} frames on screen, a caption needs {HOLD} (the last step loses {N - TITLE_BACK} to the returning title)")
        cap = s.get('caption') or []
        if not 1 <= len(cap) <= 2 or not all(isinstance(c, str) and c.strip() for c in cap): out.append(f"{w}: caption must be one or two lines")
        elif s.get('keyword') not in ' '.join(cap): out.append(f"{w}: keyword {s.get('keyword')!r} is not in the caption")
        m = re.fullmatch(r'(macro|mid|wide):(junction|body|fluid|whole|tube\+(\d+))', s.get('view', ''))
        if not m or (m[3] and not 5 <= int(m[3]) <= 110): out.append(f"{w}: view {s.get('view')!r} is not SCALE:LANDMARK from the vocabulary")
        for a in s.get('actions', []):
            if a.get('do') not in VOC['actions']: out.append(f"{w}: action {a.get('do')!r} is not in the library: {list(VOC['actions'])}")
            extra = set(a) - {'do'} - set(VOC['actions'].get(a.get('do'), {}).get('params', {}))
            if extra: out.append(f"{w}: action {a.get('do')} has unknown parameters {sorted(extra)}")
        if not any(VOC['actions'].get(a.get('do'), {}).get('kinetic') for a in s.get('actions', [])): out.append(f"{w}: nothing moves; a step needs an action marked kinetic in the vocabulary")
        claims = any(a.get('do') in ('surge', 'inflame', 'erode', 'heal', 'suppress_acid') for a in s.get('actions', []))
        if claims and i and s.get('pmid') and not re.fullmatch(r'\d{6,9}', str(s.get('pmid'))): out.append(f"{w}: pmid {s.get('pmid')!r} is not a PubMed id")      # a step may cite none (owner, 7 Dec 2026)
        if s.get('label'):
            labels.append(s['label'].get('text'))
            if not re.fullmatch(r'junction|body|fluid|whole|tube\+\d+', s['label'].get('at', '')): out.append(f"{w}: label.at {s['label'].get('at')!r} is not a landmark")
            if s.get('frames', 0) < 71: out.append(f"{w}: a labelled step needs 71 frames")
    if len(set(ids)) != len(ids): out.append('step ids repeat')
    out += [f"label {t!r} is used {labels.count(t)} times; a label is shown once" for t in sorted(set(labels)) if labels.count(t) > 1]
    first = steps[0]
    if not first.get('view', '').startswith('macro:') or not any(a.get('do') == 'surge' for a in first.get('actions', [])): out.append('the first step must be a macro view with a surge (the hook is already in motion at frame 0)')
    if first.get('new_view') is False and False: pass
    return out


def State(plan=None, lm=None):
    """The state class of the plan's subject kind."""
    plan = plan or json.loads(paths.PLAN.read_text())
    if (plan.get('subject') or {}).get('kind') == 'part_set':
        import pstate
        return pstate.PartState(plan, lm)
    if (plan.get('subject') or {}).get('kind') == 'operative_field':
        import fstate
        return fstate.FieldState(plan, lm)
    return TubeState(plan, lm)


class TubeState:
    basis = (np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.]))   # right, forward (the way the camera looks), up
    dist = DIST
    scales = SCALES
    N = N                 # the film's frames; _clock() sets it from the plan's duration_s (this is the 30 s default for a state built without a plan)
    travel = 1.0          # how far the camera swings round the subject within a shot; the probe raises it for a film that reads too still

    def _clock(self, plan):
        """The film's length and the frames that hang on its end; N is the default's, so every user of this state reads self.N."""
        self.N = film_frames(plan); self.loop = loop_of(self.N); self.title_back = title_back_of(self.N)

    def _timeline(self, plan, lm):
        self.plan = plan or json.loads(paths.PLAN.read_text()); self._clock(self.plan)
        N = self.N
        self.lm = lm or json.loads((paths.CACHE / 'landmarks.json').read_text())
        tune = paths.CACHE / 'tune.json'
        if tune.exists(): self.travel = float(json.loads(tune.read_text()).get('travel', 1.0))
        s = self.steps = self.plan['steps']
        self.starts = [int(v) for v in np.cumsum([0] + [x['frames'] for x in s])[:-1]]; self.ends = self.starts[1:] + [N]
        return s

    def __init__(self, plan=None, lm=None):
        s = self._timeline(plan, lm)
        self.Z0 = self.lm['junction'][2]
        # Captions: one cue per step, and the title again where the film dissolves back to its opening.
        stage = lambda x: tuple(x['stage']) if x.get('stage') else None
        self.cues = [(a, x['caption'], x['keyword'], stage(x)) for a, x in zip(self.starts, s)] + [(self.title_back, s[0]['caption'], s[0]['keyword'], stage(s[0]))]
        news = [i for i, x in enumerate(s) if i and x.get('new_view')]
        self.dissolves = [(self.starts[i] - FADE, self.starts[i]) for i in news] + [self.loop]
        self.shot_steps = [list(range(a, b)) for a, b in zip([0] + news, news + [len(s)])]
        # Surges: (opens, peak, closed, height). The first one is already rising at frame 0.
        from event_cues import tube_events
        N = self.N; self.episodes = tube_events(self.plan); self.held_open = []
        for i, x in enumerate(s):
            if any(a['do'] == 'sphincter' and a.get('state') == 'open' for a in x.get('actions', [])):
                self.held_open.append((self.starts[i], self.ends[i]))

        def ramp(start, keyed):
            keys = [(0, start)]
            for i, x in enumerate(s):
                v = keyed(x)
                if v is not None: keys += [(self.starts[i], keys[-1][1]), (self.ends[i], float(v))]
            return np.array(keys + [(N, keys[-1][1])], float)
        act = lambda x, name, *params: next((next((a[p] for p in params if p in a), None) for a in x.get('actions', []) if a['do'] == name), None)
        self.reach = ramp(18., lambda x: act(x, 'inflame', 'to_mm') if act(x, 'inflame', 'to_mm') is not None else act(x, 'heal', 'inflame_to_mm'))
        self.erode = ramp(0., lambda x: act(x, 'erode', 'to') if act(x, 'erode', 'to') is not None else act(x, 'heal', 'erode_to'))
        self.acid = ramp(1., lambda x: .2 if any(a['do'] == 'suppress_acid' for a in x.get('actions', [])) else None)
        self._shots()
        self._callouts()

    def _callouts(self):
        s = self.steps; self.callouts = []
        for i, x in enumerate(s):
            if x.get('label'):
                a = self.starts[i] + max(8, (x['frames'] - 61) // 2); p = self.landmark(x['label']['at'])
                a = safe_window(lambda f: self.project(p, f), a, self.starts[i] + 8, self.ends[i] - 61)
                px = self.project(p, a + 30)[0]
                self.callouts.append((a, a + 60, x['label']['text'], tuple(p), 'right' if px < 300 else 'left'))

    # --- anatomy -------------------------------------------------------------------------------------------------
    def cut_y(self, x, z):
        import organs
        return float(organs.cut_y(self.lm, x, z))

    def landmark(self, name):
        """World point of a vocabulary landmark, on the cut face."""
        lm = self.lm
        if name == 'junction': p = lm['junction']
        elif name.startswith('tube+'):
            c = np.array(lm['centreline']); z = self.Z0 + float(name[5:]); p = [float(np.interp(z, c[:, 0], c[:, 1])), 0, z]
        elif name == 'body': p = [lm['body'][0], 0, lm['body'][2]]
        elif name == 'fluid': p = [lm['body'][0], 0, lm['level'] - 6]
        else:
            c = np.array(lm['centreline']); z = self.Z0 + 55; p = [(float(np.interp(z, c[:, 0], c[:, 1])) + lm['body'][0]) / 2 + 8, 0, (z + lm['body'][2]) / 2]
        return [p[0], self.cut_y(p[0], p[2]) - .8, p[2]]

    # --- what moves ----------------------------------------------------------------------------------------------
    @staticmethod
    def ease(u): u = min(1., max(0., u)); return u * u * (3 - 2 * u)

    def opening(self, f):
        """0 = sphincter closed, 1 = relaxed. Before frame 0 the film is in its opening surge (the loop joins there)."""
        out = 0.
        for a, p, c, h in self.episodes:
            if a <= f <= c: out = max(out, self.ease((f - a) / 10.) * (1 - self.ease((f - (c - 14)) / 14.)))
        for a, b in self.held_open:
            if a <= f < b: out = max(out, self.ease((f - a) / 12.) * (1 - self.ease((f - (b - 14)) / 12.)))
        return out

    def climb(self, f):
        """Height of the surge above the junction, mm."""
        out = 0.
        for a, p, c, h in self.episodes:
            if a + 4 <= f <= c - 12:                       # the column is back in the body before the sphincter starts to close
                up = self.ease((f - a - 4) / max(1, p - a - 4)); down = (1 - self.ease((f - p) / max(1, c - 12 - p))) ** 1.6      # slowest through the narrow neck above the junction, where a steady fall emptied the column in three frames (meshcheck: lurch at f96, f849)
                out = max(out, h * (up if f <= p else down) * (1 + .06 * math.sin(f * .9)))
        return out

    def level(self, f): return self.lm['level']

    def burn(self, f):
        f = max(0, f); return float(np.interp(f, self.reach[:, 0], self.reach[:, 1])), float(np.interp(f, self.erode[:, 0], self.erode[:, 1]))

    def acidity(self, f): return float(np.interp(max(0, f), self.acid[:, 0], self.acid[:, 1]))

    # --- camera --------------------------------------------------------------------------------------------------
    def _shots(self):
        self.shots = []
        for n, group in enumerate(self.shot_steps):
            keys = []; sign = 1 if n % 2 == 0 else -1
            for j, i in enumerate(group):
                x = self.steps[i]; scale, where = x['view'].split(':', 1); f0, f1 = self.scales[scale]; p = np.array(self.landmark(where))
                u0, u1 = j / len(group), (j + 1) / len(group)
                g = self.travel; mean = (f0 + f1) / 2; push = min(g, 1.7)
                f0, f1 = mean + (f0 - mean) * push, mean + (f1 - mean) * push       # a livelier film pushes in further,
                # the subject sits a little below the middle, under the caption, and the frame drifts across it (travel 1 = no drift: the first films' move)
                lift = lambda field, u: .06 * field * self.basis[2] + sign * (g - 1) * .11 * field * (u - .5) * self.basis[0]
                start = (self.starts[i], f0, *(p + lift(f0, u0)), sign * g * (.24 - .46 * u0), .06 + .09 * u0 * min(g, 2.))
                end = (self.ends[i], f1, *(p + lift(f1, u1)), sign * g * (.24 - .46 * u1), .06 + .09 * u1 * min(g, 2.))
                if keys:                                                   # steps that share a camera meet half-way
                    start = (start[0], *[(a + b) / 2 for a, b in zip(keys[-1][1:], start[1:])]); keys[-1] = start
                else: keys.append(start)
                surge = [e for e in self.episodes if self.starts[i] <= e[1] < self.ends[i]] if scale != 'wide' else []
                for a, pk, c, h in surge[:1]:                              # follow the surge up the tube and come back
                    if self.starts[i] + 12 < pk < self.ends[i] - 12:
                        u = (pk - self.starts[i]) / x['frames']; mid = [a_ + (b_ - a_) * u for a_, b_ in zip(keys[-1][1:], end[1:])]
                        mid[3] += .32 * h * (f0 / 62.) ** .0; keys.append((pk, *mid))
                keys.append(end)
            k = np.array(keys, float)
            head = k[0] - (k[1] - k[0]) / (k[1, 0] - k[0, 0]) * 26; tail = k[-1] + (k[-1] - k[-2]) / (k[-1, 0] - k[-2, 0]) * 26   # the move runs on under the dissolves
            self.shots.append(np.vstack([head, k, tail]))

    def shot_of(self, f, alt=False):
        """(shot index, frame on that shot's own clock). `alt` asks for the incoming shot during a dissolve."""
        k = sum(1 for a, b in self.dissolves if f >= b)
        if alt: k = next(i for i, (a, b) in enumerate(self.dissolves) if a <= f < b) + 1
        return (0, f - self.N) if k == len(self.shots) else (k, f)

    def camera(self, shot, t):
        """Aim point, unit direction from the aim to the camera, field height; Catmull-Rom through the shot's keys."""
        keys = self.shots[shot]; T = keys[:, 0]
        f = float(min(max(t, T[0]), T[-1])); i = int(min(max(np.searchsorted(T, f, side='right') - 1, 0), len(T) - 2))
        u = (f - T[i]) / (T[i + 1] - T[i]); v = []
        for c in range(1, keys.shape[1]):
            col = keys[:, c]; p1, p2 = col[i], col[i + 1]; h = T[i + 1] - T[i]
            m1 = (p2 - col[i - 1]) / (T[i + 1] - T[i - 1]) * h if i > 0 else p2 - p1
            m2 = (col[i + 2] - p1) / (T[i + 2] - T[i]) * h if i + 2 < len(T) else p2 - p1
            v.append(float((2 * u ** 3 - 3 * u ** 2 + 1) * p1 + (u ** 3 - 2 * u ** 2 + u) * m1 + (-2 * u ** 3 + 3 * u ** 2) * p2 + (u ** 3 - u ** 2) * m2))
        height, x, y, z, ang, el = v[:6]
        R, Fw, U = self.basis
        d = math.sin(ang) * math.cos(el) * R - math.cos(ang) * math.cos(el) * Fw + math.sin(el) * U
        self._roll = self.upright(d, v[6]) if len(v) > 6 else 0.
        return np.array([x, y, z]), d, height

    def upright(self, d, amount):
        """Roll of the camera about its view axis (radians) that turns the world direction `self.plumb` (if the set names one) to point up the picture, by `amount` (0..1) of the way."""
        plumb = getattr(self, 'plumb', None)
        if plumb is None or not amount: return 0.
        forward = -np.asarray(d, float); right = np.cross(forward, self.basis[2]); right /= np.linalg.norm(right); up = np.cross(right, forward)
        return float(amount) * math.atan2(float(plumb @ right), float(plumb @ up))

    def frame_up(self, d, roll=0.):
        """(right, up) of the picture for a view direction and a roll."""
        forward = -np.asarray(d, float); right = np.cross(forward, self.basis[2]); right /= np.linalg.norm(right); up = np.cross(right, forward)
        c, s_ = math.cos(roll), math.sin(roll); return c * right - s_ * up, s_ * right + c * up

    def project(self, point, f):
        """Design-pixel position (540 x 960) of a world point on frame f."""
        aim, d, height = self.camera(*self.shot_of(f))
        forward = -d; right, up = self.frame_up(d, getattr(self, '_roll', 0.))
        v = np.asarray(point, float) - (aim + self.dist * d); depth = float(v @ forward)
        return 270 + 960 * float(v @ right) / (depth * height / self.dist), 480 - 960 * float(v @ up) / (depth * height / self.dist)

    def scene_frame(self, t):
        """Scene frame that holds this moment's meshes: the loop pre-roll -30..-1 is stored on N..N+29 (900..929 for a 30 s film)."""
        return self.N + PREROLL + t if t < 0 else t

    def film_clock(self, scene):
        """Film frame (negative in the pre-roll) of a scene frame; the inverse of scene_frame."""
        return scene - (self.N + PREROLL) if scene >= self.N else scene

    # --- what the renderer and the sound mix read ----------------------------------------------------------------
    def drive(self, t):
        """{material: {value node: number}} on film frame t."""
        reach, erosion = self.burn(t)
        return {'Mucosa': dict(reach=reach, erosion=erosion), 'Gastric acid': dict(acidity=self.acidity(t))}

    def sound_cues(self):
        from event_cues import tube_cues
        return tube_cues(self.episodes, self.N)
