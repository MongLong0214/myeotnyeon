"""The carpal-tunnel release on the whole hand: its 2-minute plan composes and every caption names something on screen, the sound is sparse, the palm field sits at the
hand's own incision, the wound patch is stitched into the hand without folds, the wound's numbers hold, and no instrument appears or vanishes in the picture."""
import json
import sys
import unittest
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'warehouse'))
import fstate
import soundcheck
from fieldkit import palm as P
from fieldkit import wrist as W
from fieldkit import wrist_timeline as T

PLAN = json.loads((HERE / 'plans/carpal_tunnel_release.json').read_text())
_HAND = {}


def hand():
    if not _HAND:
        from fieldkit import hand_geo as G
        g = G.build(3); _HAND.update(g=g, pt=W.patch(g['V'], np.asarray(g['F']), g['N']))
    return _HAND


class Plan(unittest.TestCase):
    def test_plan_composes_on_the_hand(self):
        self.assertEqual(PLAN['subject']['field'], 'carpal_tunnel_hand'); self.assertEqual(PLAN['duration_s'], 120)
        self.assertEqual(fstate.problems(PLAN), [])

    def test_steps_run_the_clock_one_to_one(self):
        st = fstate.FieldState(PLAN)
        self.assertEqual(st.master_frames, 3600)
        for t in (0, 179, 180, 1999, 3150, 3599): self.assertAlmostEqual(st.master_time(t), t)
        spans = sorted(T.MASTER_WINDOWS.values()); self.assertEqual((spans[0][0], spans[-1][1]), (0, 3600))
        self.assertTrue(all(a[1] == b[0] for a, b in zip(spans, spans[1:])))

    def test_every_claim_cites_pubmed_and_every_step_a_claim(self):
        ids = {c['id']: c['pmid'] for c in PLAN['claims']}
        for s in PLAN['steps']: self.assertEqual(ids[s['claim']], s['pmid'], s['id'])

    def test_caption_cannot_lead_its_event_or_remain_after_it(self):
        import copy
        p = copy.deepcopy(PLAN)
        p['steps'][4]['caption_window'] = [0, 240]
        self.assertTrue(any('syringe' in m or 'needle in the skin' in m for m in fstate.problems(p)))

    def test_whole_hand_at_the_start_middle_and_end(self):
        st = fstate.FieldState(PLAN)
        heights = {f: st.camera(*st.shot_of(f))[2] for f in (0, 700, 2850, 3570)}
        self.assertTrue(all(h > 250 for h in heights.values()), heights)

    def test_cutaway_changes_only_inside_an_opaque_transition(self):
        st = fstate.FieldState(PLAN)
        changes = [f for f in range(1, st.N) if T.tl(f)['sect'] != T.tl(f - 1)['sect']]
        self.assertEqual(changes, [b for a, b in st.wipes])
        for f in changes:
            self.assertNotEqual(st.shot_of(f - 1)[0], st.shot_of(f)[0])
            self.assertTrue(any(a == f - 32 and b == f for a, b in st.dissolves))

    def test_sound_is_sparse_and_irregular(self):
        self.assertEqual(soundcheck.misses(soundcheck.log_of(fstate.FieldState(PLAN).sound_cues()), 120), [])


class Timeline(unittest.TestCase):
    def test_instruments_enter_and_leave_out_of_the_picture(self):
        """An instrument is switched on or off only while it is drawn far out along its axis (lift near 1): nothing pops in or out."""
        prev = T.tl(-30)
        for f in range(-29, 3600):
            t = T.tl(f)
            for k in ('scalpel', 'syringe', 'retract', 'suture'):
                if bool(t[k]['on']) != bool(prev[k]['on']):
                    side = t[k] if t[k]['on'] else prev[k]
                    self.assertGreater(side['lift'], .95, (k, f))
            prev = t

    def test_section_only_while_revealed(self):
        for f in range(0, 3600, 5):
            t = T.tl(f)
            if t['reveal'] > 0: self.assertTrue(t['sect'], f)

    def test_the_canal_squeezes_then_widens(self):
        self.assertGreater(T.tl(540)['s_squeeze'], .9); self.assertLess(T.tl(220)['s_squeeze'], .3)
        self.assertGreater(T.tl(3140)['s_gap'], 3.5); self.assertGreater(T.tl(3140)['s_round'], .9)

    def test_fascia_is_revealed_without_a_surface_pop(self):
        amounts = [T.tl(f)['st'].get('fascia', 0.) for f in range(1480, 1560)]
        self.assertLess(float(np.max(np.abs(np.diff(amounts)))), .04)
        self.assertGreater(amounts[-1], .99)


class Geometry(unittest.TestCase):
    def test_field_origin_is_the_hands_incision(self):
        lm = hand()['g']['landmarks']
        self.assertAlmostEqual(lm['incision_mid'][0], W.OX, delta=.3); self.assertAlmostEqual(lm['incision_mid'][2], W.OZ, delta=.3)
        self.assertAlmostEqual(float(hand()['pt']['sline'](P.ZC)), W.SREF_C, delta=.3)

    def test_patch_is_stitched_without_folds(self):
        g, pt = hand()['g'], hand()['pt']
        self.assertFalse(np.isnan(pt['Y0']).any())
        keep, band = W.stitch(g['V'], np.asarray(g['F']), g['N'], pt)
        Pa = np.vstack([g['V'], np.stack([pt['X'].ravel(), pt['Y0'].ravel(), pt['Z'].ravel()], 1)])
        a, b, c = Pa[band[:, 0]], Pa[band[:, 1]], Pa[band[:, 2]]
        xz = (b[:, 2] - a[:, 2]) * (c[:, 0] - a[:, 0]) - (b[:, 0] - a[:, 0]) * (c[:, 2] - a[:, 2])
        self.assertTrue((xz > 0).all() or (xz < 0).all())
        self.assertGreater(np.cross(b - a, c - a)[:, 1].min(), 0)
        self.assertLess(max(np.linalg.norm(b - a, axis=1).max(), np.linalg.norm(c - b, axis=1).max()), 4.)

    def test_cut_opens_behind_the_blade_only(self):
        st = dict(cut_z=0., open=.08, floor=2.)
        d = W.depth(np.array([0., 0.]), np.array([6., -6.]), st)
        self.assertGreater(d[0], 1.); self.assertAlmostEqual(d[1], 0., 3)

    def test_ligament_divided_behind_its_blade(self):
        st = dict(cut_z=-20., open=1., floor=P.LIG_TOP, tip_z=0., gap=2.)
        X = np.array([P.XL, P.XL]); Z = np.array([6., -6.])
        d = W.depth(X, Z, st)
        self.assertGreater(d[0], P.CANAL_FLOOR - .5)
        uncut = W.depth(X, Z, dict(st, gap=0.))
        self.assertAlmostEqual(d[1], uncut[1], 6)      # ahead of the blade the curved ligament remains intact

    def test_finished_fascia_reveal_does_not_double_the_bed_depth(self):
        z = np.linspace(-9., 9., 80); x = np.zeros_like(z)
        st = T.tl(1860)['st']
        d = W.depth(x, z, dict(st, flat_lig=True))
        np.testing.assert_allclose(d, P.LIG_TOP, atol=.01)
        relief = W.depth(x, z, st)
        self.assertGreater(float(np.ptp(relief)), .15)

    def test_closed_wound_is_a_line_and_the_bleb_rises(self):
        d = W.depth(np.array([0., 3.]), np.array([0., 0.]), dict(cut_z=-20., open=1., floor=P.LIG_TOP, close=1.))
        self.assertLess(d[0], .5); self.assertAlmostEqual(d[1], 0., 3)
        self.assertLess(W.depth(np.array([W.INJECT[0]]), np.array([W.INJECT[1] - 2.5]), dict(wheal=1.))[0], -1.)

    def test_section_outline_and_canal(self):
        g = hand()['g']; ol = W.section_outline(g['V'], np.asarray(g['F']), W.ZC)
        st = dict(squeeze=1., rise=0., gap=0., round=0.)
        for (x, y, r) in P.TENDONS: self.assertLess(W.poly_sdf(np.array([x + W.OX]), np.array([y + W.SREF_C]), ol)[0], -3.)
        a, b, ny = P.nerve_oval(st)
        self.assertLess(W.section(np.array([P.NERVE_X + W.OX]), np.array([ny + W.SREF_C]), st, want=('nrv',))['nrv'][0], 0.)
        self.assertEqual(len(P.TENDONS), 9)

    def test_open_section_keeps_all_canal_contents_and_one_nerve_cap(self):
        pt = hand()['pt']; row = int(np.argmin(abs(pt['zs'] - P.ZC)))
        xs = pt['X'][row]
        for frame in (2910, 3020, 3149):
            t = T.tl(frame)
            ys = pt['sline'](P.ZC) - W.depth(xs - W.OX, np.full_like(xs, P.ZC), t['st'])
            st = dict(squeeze=t['s_squeeze'], rise=t['s_rise'], gap=t['s_gap'], round=t['s_round'], glide=t['s_glide'])
            x = np.array([v[0] for v in P.TENDONS]) + W.OX
            y = np.array([v[1] for v in P.TENDONS]) + W.SREF_C
            self.assertTrue((W.section_cavity(x, y, xs, ys, st) < 0).all(), frame)
            _, _, ny = P.nerve_oval(st)
            self.assertLess(W.section_cavity(np.array([P.NERVE_X + W.OX]), np.array([ny + W.SREF_C]), xs, ys, st)[0], 0)
            self.assertGreater(W.section_cavity(np.array([P.XL + W.OX]), np.array([W.SREF_C - 2.]), xs, ys, st)[0], 0)


if __name__ == '__main__':
    unittest.main()
