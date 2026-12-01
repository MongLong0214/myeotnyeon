"""The subungual-hematoma field: the needle's contact with the nail as numbers (no renderer), the plan, and that every caption names only what is on screen while it is up.
No Blender: run with the production Python, `python -m unittest test_nailbed` from anat_kit/composer."""
import json
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault('COMPOSER_PLAN', str(HERE / 'plans/subungual_hematoma.json'))
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'warehouse'))
import fstate
import make
from fieldkit import finger as F
from fieldkit import nailbed as B
from fieldkit import nail_timeline as T

PLAN = json.loads((HERE / 'plans/subungual_hematoma.json').read_text())
THICK = B.PLATE_TOP - B.PLATE_BOT


class Contact(unittest.TestCase):
    def test_the_hole_is_on_the_plate_over_the_blood(self):
        self.assertLess(abs(B.HX), F.NAIL_W - 2); self.assertGreater(B.HZ, F.Z_ROOT + 4); self.assertLess(B.HZ, F.Z_FREE - 4)
        self.assertGreater(float(B.bruise(B.HX, B.HZ)), .7)
        self.assertAlmostEqual(THICK, B.PT, delta=.06)

    def test_the_blood_lies_under_the_plate_only(self):
        import numpy as np
        xs, zs = np.meshgrid(np.linspace(-9, 9, 91), np.linspace(-14, 12, 131)); m = B.bruise(xs, zs)
        outside = (np.abs(xs) > F.NAIL_W - .3) | (zs < F.Z_ROOT + .3) | (zs > F.Z_FREE - .5)
        self.assertLess(float(m[outside].max()), .3)      # fades out at the plate's sides, root and free edge
        self.assertGreater(float(m.sum()) * (18 / 90) * (26 / 130), 18.)      # a patch of a few tens of square millimetres, a clear share of the 10.8 x 15.4 mm plate

    def test_the_needle_touches_comes_through_and_leaves(self):
        depth = lambda f: -T.pen_dist(f) * B.AXIS[1]            # mm under the plate's upper surface along its normal
        self.assertGreater(T.pen_dist(T.T_TOUCH - 30), .5)       # still above the nail a second before it touches
        self.assertLess(abs(depth(T.T_TOUCH)), .3)
        self.assertGreater(depth(T.T_PIERCE - 1), .2); self.assertLess(depth(T.T_PIERCE - 1), THICK)          # in the plate but not yet through
        self.assertGreater(depth(T.T_PIERCE + 8), THICK + .05)                                               # through into the blood
        self.assertGreater(T.pen_dist(T.T_OUT), 20.)

    def test_the_tip_is_hot_when_it_arrives_and_cools_as_it_leaves(self):
        self.assertGreater(T.tl(T.T_ENTER)['heat'], .5); self.assertEqual(T.tl(T.T_OUT)['heat'], 0.)
        self.assertLess(T.tl(T.T_OUT - 4)['heat'], .45)

    def test_the_blood_drains_to_a_stain_and_the_pool_is_wiped_to_a_bead(self):
        self.assertLess(T.tl(640)['bruise'], .7 * T.tl(T.T_PIERCE - 1)['bruise']); self.assertGreater(T.tl(640)['bruise'], .3); self.assertLess(T.tl(T.T_PIERCE + 80)['lens'], .2)
        self.assertEqual(T.tl(T.T_PIERCE - 1)['pool_rx'], 0.); self.assertGreater(T.tl(660)['pool_rx'], 1.0); self.assertLess(T.tl(790)['pool_rx'], .8); self.assertGreater(T.tl(520)['pool_rx'], T.tl(490)['pool_rx'])      # it wells a little at a time

    def test_the_clock_windows_tile_the_film(self):
        w = sorted(T.MASTER_WINDOWS.values()); self.assertEqual(w[0][0], 0); self.assertEqual(w[-1][1], 900)
        for a, b in zip(w[:-1], w[1:]): self.assertEqual(a[1], b[0])


def project(st, point, f, alt=None):
    """Design-pixel position of a point on frame f; inside a dissolve, in the incoming shot (the one the caption that leads the dissolve is about)."""
    import numpy as np
    alt = any(a <= f < b for a, b in st.dissolves[:-1]) if alt is None else alt
    aim, d, height = st.camera(*st.shot_of(f, alt))
    forward = -d; right = np.cross(forward, st.basis[2]); right /= np.linalg.norm(right); up = np.cross(right, forward)
    v = np.asarray(point, float) - (aim + st.dist * d); depth = float(v @ forward)
    return 270 + 960 * float(v @ right) / (depth * height / st.dist), 480 - 960 * float(v @ up) / (depth * height / st.dist)


class OnScreen(unittest.TestCase):
    """Each caption's named instrument or event is on screen for the caption's window, a label waits for its landmark, and the instrument is inside the frame."""
    def test_the_plan_composes(self):
        self.assertEqual(make.refuse(PLAN), [])

    def test_every_caption_window_shows_what_it_names(self):
        self.assertEqual(fstate.visibility_misses(PLAN), [])

    def test_the_needle_tip_is_inside_the_picture_for_the_whole_of_its_captions(self):
        st = fstate.FieldState(PLAN); cue = [c[0] for c in st.cues]; out = []
        for i, x in enumerate(st.steps):
            if x['procedure'] not in ('heat_up', 'burn'): continue
            for t in range(cue[i], cue[i + 1]):
                tl = T.tl(st.master_time(t)); p = B.tip_s(tl['pen'], tl['lens'])      # these steps are the lengthwise section
                for alt in ((False, True) if any(a <= t < b for a, b in st.dissolves[:-1]) else (None,)):      # inside a dissolve both shots are on screen
                    px, py = project(st, p, t, alt)
                    if not (70 <= px <= 470 and 250 <= py <= 860): out.append((x['id'], t, alt, round(px), round(py)))      # well inside the frame, clear of the caption at the top
        self.assertEqual(out, [])

    def test_the_cotton_is_inside_the_picture_while_its_caption_is_up(self):
        import numpy as np
        st = fstate.FieldState(PLAN); cue = [c[0] for c in st.cues]; out = []
        i = next(k for k, x in enumerate(st.steps) if x['procedure'] == 'clean')
        for t in range(cue[i], cue[i + 1]):
            tl = T.tl(st.master_time(t)); x, z = tl['ap_x'], tl['ap_z']
            p = np.array([x, float(F.nail_top(max(-4.8, min(4.8, x)), z)) + .55, z]) + T.D_CAUT * 95 * tl['ap_in']
            px, py = project(st, p, t)
            if not (0 <= px <= 540 and 0 <= py <= 960): out.append((t, round(px), round(py)))
        self.assertEqual(out, [])

    def test_the_hole_is_in_the_picture_when_its_label_shows(self):
        st = fstate.FieldState(PLAN)
        for a, b, text, p, side in st.callouts:
            for t in range(a, b, 10):
                px, py = st.project(p, t); self.assertTrue(20 <= px <= 520 and 40 <= py <= 920, (text, t, px, py))


if __name__ == '__main__':
    unittest.main()
