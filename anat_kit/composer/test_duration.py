"""A plan's duration_s sets the film's length; a 30 s plan (no field) behaves as it always did. No Blender, no render."""
import copy
import os
import tempfile
import json
import sys
import unittest
from pathlib import Path

os.environ['ANAT_STATE'] = tempfile.mkdtemp()      # before proc and runstate are imported: a test never waits on, or takes, the real render lock
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'gates'), str(HERE.parent / 'layout'), str(HERE.parent / 'warehouse')]
import state
import fstate
import soundcheck
import make

PLANS = HERE / 'plans'


def stretched(plan, factor):
    """The same film at `factor` times the length: every step and camera key scaled."""
    p = copy.deepcopy(plan); p['duration_s'] = 30 * factor
    for s in p['steps']: s['frames'] *= factor
    for keys in p['cameras'].values():
        for k in keys: k[0] *= factor
    return p


class Thirty(unittest.TestCase):
    """The hematoma plan: the frame ranges, cue frames and sound cues recorded before duration_s existed."""
    def setUp(self): self.plan = json.loads((PLANS / 'subungual_hematoma.json').read_text())

    def test_default_is_900_frames(self):
        self.assertEqual(state.film_frames(self.plan), 900); self.assertEqual(state.film_frames({'duration_s': 30}), 900)
        self.assertEqual((state.loop_of(900), state.title_back_of(900)), (state.LOOP, state.TITLE_BACK))

    def test_ranges_and_cues_as_before(self):
        self.assertEqual(fstate.problems(self.plan), [])
        st = fstate.FieldState(self.plan)
        self.assertEqual(st.starts, [0, 84, 180, 292, 392, 484, 568, 668, 752]); self.assertEqual(st.ends, [84, 180, 292, 392, 484, 568, 668, 752, 900])
        self.assertEqual([c[0] for c in st.cues], [0, 84, 164, 292, 392, 484, 552, 668, 752, 888]); self.assertEqual(st.dissolves, [(164, 180), (552, 568), (880, 898)])
        self.assertEqual(st.sound_cues(), [(0, 524, 'heart'), (407, 413, 'tick'), (407, 431, 'sizzle'), (452, 470, 'sizzle'), (484, 493, 'pop'), (492, 518, 'weld'), (534, 552, 'weld'), (563, 581, 'weld'), (670, 682, 'dab'), (694, 706, 'dab'), (736, 748, 'dab')])
        self.assertEqual([st.scene_frame(t) for t in (-30, -1, 0, 899)], [900, 929, 0, 899]); self.assertEqual([st.film_clock(s) for s in (900, 929, 0, 899)], [-30, -1, 0, 899])

    def test_audio_samples_and_soundcheck(self):
        self.assertEqual(state.film_frames(self.plan) * 48000 // 30, 30 * 48000)
        self.assertEqual(soundcheck.max_uses(30), 4)
        log = [dict(cue='wet', recording='211605', f0=i * 50 + (i % 2) * 31, f1=i * 50 + 9) for i in range(5)]
        self.assertEqual(soundcheck.misses(log), ["recording 211605 is used 5 times in 30 s (at most 4): ['wet']"])

    def test_glitch_runs_are_found(self):
        import numpy as np
        rng = np.random.default_rng(1); n = 120
        film = np.array([np.full((96, 54), 120.) + f * .35 + rng.normal(0, .3, (96, 54)) for f in range(n)])      # a slow drift, no change of view
        self.assertEqual(make.glitches(film), [])
        bad = film.copy(); bad[40:74, 10:50, 5:50] = 0.                                                              # a block gone black for 34 frames while the camera drifts
        self.assertEqual(make.glitches(bad), list(range(40, 74)))
        long = film.copy(); long[20:110, 5:90, 3:52] = 0.                                                            # 90 frames of a session gone black (the carpal draft's f360-449)
        self.assertEqual(make.glitches(long), list(range(20, 110)))
        cut = film.copy(); cut[60:] -= 60.                                                                          # a change of view that stays: not a glitch
        self.assertEqual(make.glitches(cut), [])
        incoming = film[40:72].copy()
        self.assertEqual(make.transition_glitches(incoming, film[72]), [])
        incoming[:, 10:50, 5:50] = 0.      # an entire incoming wipe range can be bad, with no healthy alternate frame on either side
        self.assertEqual(make.transition_glitches(incoming, film[72]), list(range(32)))

    def test_a_plate_that_renders_the_same_twice_is_the_picture_not_a_fault(self):
        import numpy as np
        rng = np.random.default_rng(2); n = 120
        film = np.array([np.full((96, 54), 120.) + f * .35 + rng.normal(0, .3, (96, 54)) for f in range(n)])
        film[40:60, 20:60, 10:40] += 60.      # an instrument that dips into the shot and out again: flagged as out and back
        self.assertEqual(make.glitches(film), list(range(40, 60)))
        again = film + rng.normal(0, .3, film.shape)      # rendered again: the same picture
        self.assertEqual(make.persistent(make.glitches(again), film, again), [])
        broken = film.copy(); broken[40:60, 10:50, 5:50] = 0.
        fixed = film.copy(); fixed[45:50] += 30.      # a different picture the second time round: still suspect
        self.assertEqual(make.persistent([45, 46], broken, fixed), [45, 46])
        self.assertEqual(make.persistent([45], film, broken), [45])      # dark in part

    def test_a_surge_that_must_fall_too_fast_is_refused_before_any_geometry(self):
        import event_cues
        plan = json.loads((Path(__file__).resolve().parents[2] / 'planner/plans/reflux.json').read_text())
        self.assertEqual(event_cues.fall_misses(plan), [])      # the reflux plan whose meshes passed meshcheck (60 mm once in the 100-frame hook)
        fast = copy.deepcopy(plan); fast['steps'][0]['actions'][0].update(height_mm=70, times=2)      # twice in the hook: 70 mm falling in 11 frames (the 7 Dec 2026 plan fell 4.1 mm/frame and lurched at f95)
        found = event_cues.fall_misses(fast)
        self.assertEqual(len(found), 1); self.assertIn('step hook', found[0]); self.assertIn('mm/frame over 11 frames', found[0])
        self.assertEqual(event_cues.fall_misses(dict(plan, subject=dict(kind='part_set'))), [])

    def test_a_dissolve_without_a_wipe_has_its_incoming_plates_checked(self):
        import numpy as np, types
        self.assertTrue(make.incoming_is_checked(types.SimpleNamespace(dissolves=[(880, 898)], wipes=[])))
        self.assertFalse(make.incoming_is_checked(types.SimpleNamespace(dissolves=[], wipes=[])))
        rng = np.random.default_rng(3)
        incoming = np.array([np.full((96, 54), 60.) + rng.normal(0, .3, (96, 54)) for _ in range(18)])
        after = np.full((96, 54), 60.)
        incoming[:, 20:70, 25:50] = 0.      # a laparoscope rendered black over a sixth of the picture for the whole loop dissolve (f880-897, 7 Dec 2026)
        self.assertEqual(make.transition_glitches(incoming, after), list(range(18)))

    def test_a_label_run_moves_to_frames_where_its_anchor_is_on_the_picture(self):
        drift = lambda f: (270., 900. if 60 <= f <= 140 else 500.)      # the anchor is off the bottom of the picture between frames 60 and 140
        self.assertEqual(state.safe_window(drift, 100, 8, 400), 141)      # the nearest start whose whole run is on the picture
        self.assertEqual(state.safe_window(drift, 300, 8, 400), 300)      # already fine: untouched
        self.assertEqual(state.safe_window(lambda f: (270., 900.), 100, 8, 400), 100)      # nowhere fits: kept, and the composer refuses it

    def test_make_reports_a_crash_by_stage_and_error_with_seconds_per_stage(self):
        import proc
        def slow(*a, **k):
            make.WHERE[0] = 'render'; make.STAGES['render'] = 12.5; raise proc.Timeout(['blender'], 3600)
        def broken(*a, **k):
            make.WHERE[0] = 'compose'; raise KeyError('x')
        real = make._make
        try:
            make._make = slow; result = make.make(Path('/x/plan.json'), Path('/x'), True)
            self.assertEqual((result['pass'], result['stage'], result['error']), (False, 'render', 'Timeout')); self.assertEqual(result['stages']['render'], 12.5); self.assertIn('queued', result['stages'])
            make._make = broken; result = make.make(Path('/x/plan.json'), Path('/x'), True)
            self.assertEqual((result['stage'], result['error']), ('compose', 'KeyError')); self.assertEqual(make.stage_of(['b', 'render.py'])[0], 'render')
        finally: make._make = real

    def test_the_sparse_pass_covers_the_seam_every_dissolve_every_shot_start_and_a_periodic_beat(self):
        spans = make.sparse_windows([0, 150, 300], [(130, 150), (280, 300), (880, 898)], 900)
        covered = {f for a, b in spans for f in range(a, b)}
        for f in list(range(0, 6)) + list(range(874, 900)) + list(range(127, 153)) + list(range(277, 303)) + list(range(150 - 4, 150 + 4)):
            self.assertIn(f, covered, f)
        for a, b in ((130, 150), (150 - 4, 150 + 4), (75, 83)):      # each meant window is judged with full neighbours: four pictures before it and three after
            self.assertTrue(all(f in covered for f in range(a - 4, b + 3)), (a, b))
        self.assertTrue(all(any(f in range(a, b) for a, b in spans) for f in (75, 76, 82, 450, 457)))      # a beat every 75 frames shows within 8 frames
        self.assertLess(len(covered), 450)      # sparse: under half of the film
        self.assertEqual(spans, sorted(spans)); self.assertTrue(all(spans[i][1] < spans[i + 1][0] for i in range(len(spans) - 1)))

    def test_make_chunks_as_before(self):
        self.assertEqual(make.flow_ranges(900), [(0, 465), (465, 930)])      # two mesh workers at most (owner, 9 Dec)
        self.assertEqual(list(range(0, 900, make.CHUNK)), [0, 150, 300, 450, 600, 750])

    def test_bar_limits_as_before_at_30_s(self):
        import approved_bar as bar
        rec = json.loads(bar.LIMITS.read_text())['limits']; scaled = bar.for_length(rec, 30)
        self.assertEqual({k: v for k, v in scaled.items() if k != 'duration'}, {k: v for k, v in rec.items() if k != 'duration'})
        self.assertEqual({k: v for k, v in scaled['duration'].items() if k != 'max'}, {k: v for k, v in rec['duration'].items() if k != 'max'})
        row = dict(width=1080, height=1920, fps=30.0, duration=30.0, pops=2, cut_rate=0.0, replace_rate=30.0, detail=15., stable=.7, light=50., contrast=18., chroma=20., motion=15., busy=.03,
                   longest_still=0., lufs=-14., true_peak=-2., silent=0, delta_e=5., lpips=.4)
        self.assertEqual(bar.misses(row, scaled), bar.misses(row, rec)); self.assertEqual(bar.misses(dict(row, pops=3), scaled), bar.misses(dict(row, pops=3), rec))


class TwoMinutes(unittest.TestCase):
    def setUp(self): self.plan = stretched(json.loads((HERE / 'fixture_carpal_palm_30s.json').read_text()), 4)

    def test_frames(self):
        self.assertEqual(state.film_frames(self.plan), 3600); self.assertEqual(state.loop_of(3600), (3580, 3598)); self.assertEqual(state.title_back_of(3600), 3588)

    def test_plan_is_accepted_and_ranges_scale(self):
        self.assertEqual(fstate.problems(self.plan), [])
        st = fstate.FieldState(self.plan)
        self.assertEqual((st.N, st.ends[-1], st.starts[-1]), (3600, 3600, 3600 - 960)); self.assertEqual(st.dissolves[-1], (3580, 3598)); self.assertEqual(st.cues[-1][0], 3588)
        self.assertEqual(st.scene_frame(-1), 3629); self.assertEqual(st.film_clock(3629), -1); self.assertEqual(st.film_clock(3600), -30)
        self.assertTrue(st.sound_cues() and all(0 <= a <= b <= 3599 for a, b, _ in st.sound_cues()))

    def test_steps_must_sum_to_the_duration(self):
        bad = copy.deepcopy(self.plan); bad['steps'][0]['frames'] -= 1
        self.assertIn('steps sum to 3599 frames, the film is 3600', fstate.problems(bad))
        old = json.loads((HERE / 'fixture_carpal_palm_30s.json').read_text()); old['duration_s'] = 120
        self.assertTrue(any('the film is 3600' in m for m in fstate.problems(old)))

    def test_duration_limits(self):
        for d in (9, 181, '30', True, 30.01): self.assertTrue(state.duration_misses({'duration_s': d}), d)
        for d in (10, 30, 120, 180, 30.5): self.assertEqual(state.duration_misses({'duration_s': d}), [], d)
        self.assertEqual(state.duration_misses({}), [])
        bad = dict(self.plan, duration_s=181); self.assertEqual(len(state.problems(bad)), 1)

    def test_chunks_and_flow_ranges(self):
        r = make.flow_ranges(3600)
        self.assertEqual((r[0][0], r[-1][1]), (0, 3630)); self.assertTrue(all(a[1] == b[0] for a, b in zip(r, r[1:])))
        chunks = list(range(0, 3600, make.CHUNK)); self.assertEqual((len(chunks), chunks[-1] + make.CHUNK), (24, 3600))

    def test_audio_length(self):
        self.assertEqual(state.film_frames(self.plan) * 48000 // 30, 120 * 48000)

    def test_soundcheck_scales_and_keeps_the_rate(self):
        self.assertEqual([soundcheck.max_uses(s) for s in (30, 60, 120, 180)], [4, 8, 16, 24])
        self.assertEqual(soundcheck.max_uses(10), 4)         # never fewer than 4
        log = lambda n: [dict(cue='wet', recording='211605', f0=i * 200 + (i % 2) * 31, f1=i * 200 + 9) for i in range(n)]
        self.assertEqual(soundcheck.misses(log(16), 120), []); self.assertEqual(len(soundcheck.misses(log(17), 120)), 1)
        self.assertEqual(len(soundcheck.misses(log(5), 30)), 1)      # 30 s still takes 4

    def test_new_views_and_the_field_clock_scale(self):
        self.assertEqual([fstate.max_new_views(n) for n in (300, 900, 1800, 3600, 5400)], [4, 4, 8, 16, 24])
        many = copy.deepcopy(self.plan)
        for s in many['steps'][1:]: s['new_view'] = True
        self.assertFalse(any('new_view' in m for m in fstate.problems(many)))      # 5 views in 2 minutes: within 16
        st = fstate.FieldState(self.plan); self.assertEqual(st.master_frames, 900)      # a field without MASTER_FRAMES keeps the 900-frame clock, stretched
        self.assertAlmostEqual(st.master_time(st.starts[1] + 4), 120 + 1)
        thirty = json.loads((HERE / 'fixture_carpal_palm_30s.json').read_text())
        for s in thirty['steps'][1:]: s['new_view'] = True
        self.assertTrue(any('more than 4 new_view' in m for m in fstate.problems(thirty)))
        self.assertEqual(fstate.FieldState(json.loads((HERE / 'fixture_carpal_palm_30s.json').read_text())).distance(40.), 320.)

    def test_bar_accepts_120_s_and_caps_at_180(self):
        import approved_bar as bar
        rec = json.loads(bar.LIMITS.read_text())['limits']
        for s, ok in ((120, True), (180, True), (181, False), (20, False)):
            self.assertEqual(not bar.outside(s, bar.for_length(rec, s)['duration']), ok, s)
        self.assertEqual(bar.for_length(rec, 120)['pops']['max'], 8); self.assertEqual(bar.for_length(rec, 30)['pops']['max'], 2)
        for k in ('cut_rate', 'replace_rate', 'busy', 'longest_still', 'motion', 'lufs', 'true_peak', 'silent', 'detail', 'stable'):
            self.assertEqual(bar.for_length(rec, 120)[k], rec[k], k)


if __name__ == '__main__': unittest.main()
