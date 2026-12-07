"""The toe's skin shader values are set from the frame in every view mode, so a frame does not depend on the frames rendered before it in the same Blender session.

Found on the 2026-12-07 master of the ingrown toenail: the dissolve into the closing section (alt plates, a fresh session) showed the fold without the phenol blanching,
the plate that takes over at f810 (rendered after the surgical frames) showed it, a one-frame pop. bpy is replaced by a recorder here; the real scene is not needed.
"""
import sys
import types
import unittest
from unittest import mock

KIT = __import__('pathlib').Path(__file__).resolve().parents[1]


class Recorder(mock.MagicMock):
    pass


def load():
    values = {}
    mats = mock.MagicMock()
    def material(name):
        m = mock.MagicMock()
        def node(key):
            n = mock.MagicMock(); n.outputs = [types.SimpleNamespace()]
            class Out:
                def __setattr__(self, k, v): values[(name, key)] = v
            n.outputs = [Out()]
            return n
        m.node_tree.nodes.__getitem__.side_effect = node
        return m
    mats.__getitem__.side_effect = material
    bpy = mock.MagicMock(); bpy.data.materials = mats
    stubs = {'bpy': bpy, 'mathutils': mock.MagicMock(), 'bmesh': mock.MagicMock()}
    for name in [m for m in sys.modules if m.startswith('fieldkit')]: del sys.modules[name]
    sys.path.insert(0, str(KIT / 'warehouse'))
    with mock.patch.dict(sys.modules, stubs):
        import fieldkit.operate as operate
    return operate, values


class SkinState(unittest.TestCase):
    def test_closing_view_carries_the_phenol_whatever_came_before(self):
        operate, values = load()
        operate.strip_shape = lambda *a, **k: None
        operate.set_coll = lambda *a, **k: None
        operate.apply(809, 'sect2'); fresh = values[('Prepared toe skin', 'phenol')]
        values.clear()
        values[('Prepared toe skin', 'phenol')] = 0.37      # a leftover from an earlier frame of this session
        operate.apply(810, 'sect2')
        self.assertEqual(values[('Prepared toe skin', 'phenol')], fresh)
        self.assertGreater(fresh, 0.9)


if __name__ == '__main__':
    unittest.main()
