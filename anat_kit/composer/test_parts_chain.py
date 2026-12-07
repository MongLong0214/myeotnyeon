"""python anat_kit/composer/test_parts_chain.py

parts.dynamic end to end on a two-ball fixture, once for every kind of action it can be handed: each primitive family, a
swelling drawn as a lining on a hard part, an insert that brings its own instrument, and a removal that takes a crust off
and leaves the part alone. On 29 Nov that last kind crashed the mesh stage of a real run (it was still walked as a reshape
with no field to reshape); no unit test reached parts.dynamic then. Real meshing, a few frames, about ten seconds.
"""
import tempfile
import unittest
from pathlib import Path

import numpy as np

import parts
import pstate

parts.warehouse()
import primitives
import trimesh


class Stub:
    """What parts.dynamic and action_job read of a PartState."""

    def __init__(self, actions): self.actions = actions
    def progress(self, a, t): return (t + 1) / 6 if 0 <= t < 6 else None
    def radius(self, a): return float(a['params'].get('radius_mm', a['params'].get('spread_mm', 4)))


def action(index, family, **more):
    base = dict(index=index, step=0, start=0, end=6, name=family, family=family, params={}, words=family, instrument=None, at=[9.5, 0, 0], axis=[0, 0, 1.], into=[-1., 0, 0],
                target=0 if family in parts.RESHAPE else None, lining=False, on=0)
    if family == 'flow': base.update(path=[[10, 0, -6], [10, 0, 0], [10, 0, 6]], target=None)
    return dict(base, **more)


class Chain(unittest.TestCase):
    def test_every_kind_of_action_goes_through_the_mesh_stage(self):
        ball = trimesh.creation.icosphere(subdivisions=3, radius=10.); other = ball.copy(); other.apply_translation([0, 0, -16])
        heroes = [dict(name='a', file='A', slot='bone', v=np.array(ball.vertices), f=np.array(ball.faces)), dict(name='b', file='B', slot='organ', v=np.array(other.vertices), f=np.array(other.faces))]
        fr = dict(cut=False, d=[1., 0, 0], centre=[0, 0, 0], parts=[dict(lo=(-10, -10, -10), hi=(10, 10, 10), wall=None), dict(lo=(-10, -10, -26), hi=(10, 10, -6), wall=None)])
        kinds = [action(i, family) for i, family in enumerate(sorted(primitives.FAMILIES))]
        n = len(kinds)
        kinds += [action(n, 'swell', target=None, lining=True, params=dict(amount_mm=3, radius_mm=6)),                      # on a hard part: a lining, not a reshape
                  action(n + 1, 'insert', instrument='some_scope'),                                                        # brings its own mesh: no shaft is made
                  action(n + 2, 'ablate', target=None, spares=True, instrument='some_scaler'),                              # takes a crust off, leaves the part
                  action(n + 3, 'deposit', removed_by=n + 2, implicit=True, params=dict(count=6, size_mm=1., spread_mm=4, shape='round'))]
        with tempfile.TemporaryDirectory() as tmp:
            keep = (parts.CACHE, parts.frame, parts.heroes, pstate.PartState)
            parts.CACHE = Path(tmp); parts.frame = lambda plan: fr; parts.heroes = lambda plan: heroes; pstate.PartState = lambda plan, lm=None: Stub(kinds)
            try:
                axes = parts.hero_grid(fr, fr['parts'][0]); field = parts.mesh_field(heroes[0]['v'], heroes[0]['f'], axes)
                np.savez_compressed(Path(tmp) / 'herofield0.npz', f=field, x=axes[0], y=axes[1], z=axes[2])
                parts.dynamic({}, 0, 3)
                parts.dynamic({}, 900, 902)                                                                                # pre-roll: nothing is in progress, nothing may fail
                made = {p.name for p in Path(tmp).glob('act*')} | {p.name for p in Path(tmp).glob('thr*')}
            finally:
                parts.CACHE, parts.frame, parts.heroes, pstate.PartState = keep
        for a in kinds:
            files = [m for m in made if m.startswith(f"act{a['index']}_")]
            if a['family'] == 'thread': self.assertIn(f"thr{a['index']}.npz", made, 'a thread action writes where its threads lie (each thread is a rigid piece of the scene), not per-frame meshes')
            elif a.get('spares') or (a['family'] == 'insert' and a.get('instrument')): self.assertEqual(files, [], a['family'])
            else: self.assertTrue(files, f"{a['family']} made no mesh")
        self.assertIn(f'act{n + 3}_pieces.json', made)                                                                     # the crust says where its pieces are


if __name__ == '__main__':
    unittest.main()
