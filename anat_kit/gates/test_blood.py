"""python anat_kit/gates/test_blood.py   (the scene test starts Blender for a few seconds)"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

import blood

KIT = Path(__file__).resolve().parents[1]
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
SCENE = """
import bpy, sys
sys.path.insert(0, %r)
import fluids
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 16; cam.location = (0, 0, 10)          # 9 x 16 units in view at 135 x 240
def plane(name, x, w, blood):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, 0, 0)); o = bpy.context.object; o.scale = (w, 16, 1)
    m = bpy.data.materials.new(name); m.use_nodes = True; fluids.body(m, blood=blood); o.data.materials.append(m)
plane('Blood', -3.6, 1.8, True)        # a fifth of the width, tagged
plane('Red tissue', 1.0, 6.0, False)   # red but not blood: must not count
bpy.data.materials['Red tissue'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.5, .02, .02, 1)
bpy.ops.wm.save_as_mainfile(filepath=%r)
"""


class Tag(unittest.TestCase):
    def test_only_the_material_tagged_blood_is_counted_however_red_the_rest_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            blend, out = str(Path(tmp) / 's.blend'), Path(tmp) / 'blood.json'
            subprocess.run([BLENDER, '-b', '--factory-startup', '--python-expr', SCENE % (str(KIT / 'composer'), blend)], check=True, capture_output=True)
            subprocess.run([BLENDER, '-b', blend, '-P', str(KIT / 'composer/tagpass.py'), '--', str(out), '--frames', '1'], check=True, capture_output=True, cwd=tmp, env=dict(os.environ, COMPOSER_WORK=tmp))
            got = json.loads(out.read_text())
        self.assertEqual(got['tagged'], ['Blood'])
        self.assertAlmostEqual(got['share'], .2, delta=.02)
        self.assertEqual(len(blood.tag_misses(got)), 1)                                  # a fifth of the picture as blood on every frame is over the average cap

    def test_the_cap_is_the_ingrown_master_level_the_owner_allowed(self):
        ref = json.loads(blood.REFERENCE.read_text()); ingrown = ref['masters']['anat_ingrown/ingrown_master_v1.mp4']
        self.assertIn('내성발톱', ref['owner']['said'])
        self.assertAlmostEqual(blood.CAP['share'], ingrown['share'] * 1.1, delta=.001); self.assertAlmostEqual(blood.CAP['peak'], ingrown['peak'] * 1.1, delta=.001)
        self.assertEqual(blood.tag_misses(dict(share=ingrown['share'], peak=ingrown['peak'])), [])      # blood at that level passes
        self.assertEqual(blood.tag_misses(dict(share=0., peak=0.)), [])
        self.assertEqual(len(blood.tag_misses(dict(share=.03, peak=.30))), 1)                           # a spray: one frame far over
        self.assertEqual(len(blood.tag_misses(dict(share=.12, peak=.30))), 2)                           # a pool: the trach master's level of red, as blood


class Hue(unittest.TestCase):
    def test_the_advisory_reading_sees_red_of_any_source(self):
        f = np.zeros((480, 270, 3), np.uint8); f[:] = (10, 10, 130)
        self.assertGreater(blood.mask(f).mean(), .99)


if __name__ == '__main__':
    unittest.main()
