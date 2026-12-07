"""The head set's composer pieces: the scalp layer made from BodyParts3D's thin double-walled skin, the `over:A:B` landmark, the disc a trephine frees. python anat_kit/composer/test_head.py"""
import sys
import unittest
from pathlib import Path

import numpy as np

import parts
import pstate


class Scalp(unittest.TestCase):
    def test_a_double_walled_skin_becomes_a_layer_of_the_scalp_thickness_under_its_outer_surface(self):
        import trimesh
        outer = trimesh.creation.icosphere(subdivisions=3, radius=40.); inner = trimesh.creation.icosphere(subdivisions=3, radius=38.5); inner.invert()
        both = trimesh.util.concatenate([outer, inner]); hero = dict(v=np.asarray(both.vertices, float), f=np.asarray(both.faces, int))
        axes = [np.arange(-50, 50.5, 1.0)] * 3; field = parts.scalp_field(hero, axes); x, y, z = np.ix_(*axes); r = np.sqrt(x ** 2 + y ** 2 + z ** 2)
        at = lambda radius: float(field[int(round(radius)) + 50, 50, 50])
        self.assertGreater(at(38), 0)          # 2 mm under the surface: scalp
        self.assertLess(at(30), 0)             # 10 mm under: not
        self.assertLess(at(44), 0)             # outside the head
        want = float(((r < 40) & (r > 40 - parts.SCALP)).sum())
        self.assertLess(abs(float((field > 0).sum()) - want) / want, .12)      # the layer is about SCALP thick all round


class Over(unittest.TestCase):
    def test_the_point_over_a_part_is_the_outermost_vertex_of_the_other_along_the_line_of_sight(self):
        d = np.array([1., 0, 0]); rng = np.random.default_rng(1)
        sheet = lambda x: np.stack([np.full(400, x), rng.uniform(-20, 20, 400), rng.uniform(-20, 20, 400)], 1)
        scalp = dict(v=np.vstack([sheet(30.), sheet(24.)])); skull = dict(v=sheet(20.))
        found = parts.over([scalp, skull], 0, 1, [20., 0, 0], d)
        self.assertEqual(float(found[0]), 30.); self.assertLess(abs(float(found[1])), 4.); self.assertLess(abs(float(found[2])), 4.)

    def test_plans_may_name_it_and_it_needs_two_different_parts(self):
        names = [('skin', 'FJ1'), ('left precentral gyrus', 'FJ2')]
        self.assertIsNone(pstate.landmark_problem('over:skin:left precentral gyrus', names))
        self.assertIn('over:A:B', pstate.landmark_problem('over:skin:skin', names))


class Disc(unittest.TestCase):
    def state(self):
        st = object.__new__(pstate.PartState); st.d0 = np.array([1., 0, 0]); st.up = np.array([0, 0, 1.]); st.right = np.array([0, 1., 0]); st.N = 1800; return st

    def test_the_disc_rests_until_the_cut_is_through_then_rises_toward_the_lens_and_up_out_of_the_shot(self):
        st = self.state(); a = dict(index=0, step=1, start=100, end=400, family='trephine', params=dict(radius_mm=12, depth_mm=7), at=[0, 0, 0], into=[-1., 0, 0])
        self.assertIsNone(st.disc_pose(a, 150))
        self.assertIsNone(st.disc_pose(a, 250)); self.assertIsNone(st.disc_pose(a, 99)); self.assertIsNone(st.disc_pose(a, 400))
        rest, late = st.disc_pose(a, 272)[0], st.disc_pose(a, 399)[0]
        self.assertLess(np.linalg.norm(rest), 3)                       # at its place in the ring (u = .5 of the step is before the lift: pose starts at .55)
        self.assertGreater(late[2], 90); self.assertGreater(late[0], 8)    # up out of the picture, toward the lens


class Title(unittest.TestCase):
    def test_every_title_formula_the_upload_takes_the_composer_takes_too(self):
        import make
        sys.path.insert(0, str(Path(make.__file__).resolve().parents[2] / 'channel')); import experiments
        for ok in ('뇌에 칩을 심을 때 머릿속에서 생기는 일 #뉴럴링크', '뇌에 전극을 심고 2일 뒤 운동피질에서 생기는 일 #뉴럴링크', '멀쩡한 두개골을 일부러 뚫는다고? #뇌수술', '뇌에 칩을 심는데, 왜 사람 손이 아니라 로봇이 꽂을까? #뉴럴링크'):
            self.assertIsNone(experiments.title_problem(ok), ok)
        self.assertTrue(experiments.title_problem('뇌 임플란트 수술 과정 #뉴럴링크'))
        self.assertTrue(experiments.title_problem('뇌 임플란트의 모든 것 #뉴럴링크'))
        self.assertIs(make.refuse.__module__, 'make')      # the composer asks the planner's one contract (plan.problems), which asks channel/experiments.py


if __name__ == '__main__':
    unittest.main()
