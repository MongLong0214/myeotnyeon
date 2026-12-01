"""The hand part: its source is licensed for commercial use, its surface has five fingers with nails, the thenar and hypothenar eminences, the palmar and wrist creases and a forearm that leaves the
frame, and the palm base keeps a clean, regular region with the incision line in it that a cut can be made in. Numbers only (hand_geo.py); the Blender build is smoke-tested when Blender is installed."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'warehouse'))
from fieldkit import hand_geo as G

KIT = HERE.parent
BLENDER = Path('/Applications/Blender.app/Contents/MacOS/Blender')
_G = {}


def geo():
    if not _G: _G['g'] = G.build(3)
    return _G['g']


def valence(F, n):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e = np.unique(np.sort(e, 1), axis=0)
    return e, np.bincount(e.ravel(), minlength=n)


class Source(unittest.TestCase):
    def test_source_is_cc0_and_recorded(self):
        rights = (KIT / 'ASSETS_RIGHTS.md').read_text()
        src = (KIT / 'warehouse/fieldkit/hand.py').read_text()
        sha = re.search(r"human_base_meshes_bundle_v1\.4\.1:([0-9a-f]{64})", src).group(1)
        self.assertIn(sha, rights)                                  # the bundle hash the provenance gate checks is the one the rights file records
        self.assertIn('CC0', (KIT / 'warehouse/fieldkit/hand_source.py').read_text())
        self.assertNotRegex(src + (KIT / 'warehouse/fieldkit/hand_geo.py').read_text(), r'(?i)z-?anatomy|bodyparts3d')      # no share-alike source anywhere in the part

    def test_base_loads(self):
        V, F = G.load_base()
        self.assertGreater(len(V), 3000); self.assertTrue(all(len(f) == 4 for f in F))


class Landmarks(unittest.TestCase):
    def test_five_fingertips_in_order(self):
        lm = geo()['landmarks']
        tips = {n: lm['tip_' + n] for n in G.FINGERS}
        xs = [tips[n][0] for n in ('thumb', 'index', 'middle', 'ring', 'pinky')]
        self.assertEqual(xs, sorted(xs, reverse=True))                      # thumb on the right of the picture, little finger on the left
        for n in ('index', 'middle', 'ring', 'pinky'): self.assertLess(tips[n][2], -120)       # fingers reach well distal of the palm
        self.assertGreater(tips['middle'][2] - tips['pinky'][2], -60)
        for a, b in zip(G.FINGERS[1:], G.FINGERS[2:]): self.assertGreater(np.linalg.norm(tips[a] - tips[b]), 15)
        self.assertGreater(tips['thumb'][0], 60)

    def test_hand_size_is_an_adults(self):
        g = geo(); lm = g['landmarks']
        length = lm['wrist_crease_distal'][2] - lm['tip_middle'][2]
        self.assertTrue(170 < length < 215, length)

    def test_thenar_and_hypothenar_stand_above_the_palm(self):
        lm = geo()['landmarks']
        self.assertGreater(lm['thenar'][1] - lm['palm_centre'][1], 8)
        self.assertGreater(lm['hypothenar'][1] - lm['palm_centre'][1], 4)
        self.assertGreater(lm['thenar'][0], 20); self.assertLess(lm['hypothenar'][0], -15)

    def test_creases_are_grooved(self):
        g = geo(); V = g['rest'] / g['scale']; c = g['attr']['crease']
        for nm, pts in G.CREASES.items():
            if nm in ('wrist3',): continue
            x, z = pts[len(pts) // 2]
            m = (np.abs(V[:, 0] - x) < 2.5) & (np.abs(V[:, 2] - z) < 2.5) & (g['N'][:, 1] > .3)
            self.assertGreater(c[m].max(), .3, nm)

    def test_nails_are_closed_plates_on_their_own_digit(self):
        g = geo(); V = g['V']; dig = g['attr']['digit']
        self.assertEqual(len(g['nails']), 5)
        for k, nl in enumerate(g['nails']):
            F = nl['F']; self.assertGreater(len(nl['V']), 1000)
            e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1)
            _, cnt = np.unique(e, axis=0, return_counts=True); self.assertTrue((cnt == 2).all(), 'nail %d is not closed' % k)
            own = V[dig == k]; c = nl['V'].mean(0)
            self.assertLess(np.linalg.norm(own - c, axis=1).min(), 3.5)
            self.assertGreater(nl['attr']['lun'].max(), .5); self.assertGreater(nl['attr']['free'].max(), .5)

    def test_forearm_leaves_the_frame_and_widens(self):
        g = geo(); V = g['V']; lm = g['landmarks']
        self.assertGreater(V[:, 2].max() - lm['wrist_crease_distal'][2], 280)
        w = lambda z: np.ptp(V[np.abs(V[:, 2] - z) < 3, 0])
        self.assertGreater(w(200.), w(40.) + 4)
        self.assertLess(w(25.), w(-40.))                                    # the wrist is narrower than the palm


class IncisionRegion(unittest.TestCase):
    def test_line_is_on_the_palm_base(self):
        g = geo(); lm = g['landmarks']; a, b = lm['incision_a'], lm['incision_b']
        self.assertTrue(28 < np.linalg.norm((a - b)[[0, 2]]) < 36)
        self.assertLess(abs(a[2] - lm['wrist_crease_distal'][2]), 8)        # starts at the distal wrist crease
        self.assertLess(b[2], a[2] - 25)                                    # runs distally
        self.assertLess(a[0], lm['thenar'][0] - 25)                         # ulnar of the thenar eminence
        V = g['V']; pal = g['N'][:, 1] > .5
        for t in np.linspace(0, 1, 7):
            p = a + t * (b - a)
            d = np.linalg.norm(V[pal] - p, axis=1).min()
            self.assertLess(d, 1.0 if t in (0, .5, 1) else 2.0)       # the three landmarks are on the skin; the points between lie on its chord

    def test_clean_region_is_regular_and_free_of_creases(self):
        g = geo(); V = g['V']; m = G.zone_mask(V, g)
        self.assertGreater(m.sum(), 1200)
        self.assertLess(g['attr']['crease'][m].max(), .06)
        e, val = valence(g['F'], len(V))
        self.assertGreater((val[m] == 4).mean(), .995)                      # a regular quad grid: no poles to bend a cut
        em = m[e[:, 0]] & m[e[:, 1]]; el = np.linalg.norm(V[e[em, 0]] - V[e[em, 1]], axis=1)
        self.assertLess(np.percentile(el, 99), 1.4); self.assertLess(el.mean(), .9)       # fine enough that a 1 mm cut has several edges across
        a, b = g['landmarks']['incision_a'], g['landmarks']['incision_b']
        line = np.array([a + t * (b - a) for t in np.linspace(0, 1, 40)])
        pole = np.where(m & (val != 4))[0]
        for p in pole: self.assertGreater(np.linalg.norm(line[:, [0, 2]] - V[p, [0, 2]], axis=1).min(), 3)    # no pole within 3 mm of the line

    def test_incise_cuts_only_along_the_line(self):
        g = geo(); V = g['V']; W = G.incise(V, g)
        self.assertAlmostEqual(float((V[:, 1] - W[:, 1]).max()), 3.0, 1)
        moved = np.abs(W - V).max(1) > 1e-6
        a, t, n, L = G.incision_frame(g)
        d = np.abs((V[moved] - a) @ n); self.assertLess(d.max(), 6.01)
        self.assertEqual(len(np.unique(np.round(W[:, 1] - V[:, 1], 2))) > 3, True)


@unittest.skipUnless(BLENDER.exists(), 'Blender is not installed')
class BlenderPart(unittest.TestCase):
    def test_scene_builds_with_hand_nails_and_drape(self):
        code = ("import sys, json, bpy; sys.path.insert(0, %r)\nfrom fieldkit import hand as HD\nbpy.ops.wm.read_factory_settings(use_empty=True)\n"
                "sc = HD.build_scene(bpy.context.scene, levels=1)\nob = sc['hand']\nprint('RESULT' + json.dumps(dict(verts=len(ob.data.vertices), nails=len(sc['nails']), drape=sc['drape'].name, src=ob['src'][:40],"
                " attrs=sorted(ob.data.attributes.keys())[:0] + ['crease' in ob.data.attributes, 'incision' in ob.data.attributes], vg=list(ob.vertex_groups.keys()), mats=[m.name for m in ob.data.materials], tips=len(sc['landmarks']))))\n"
                ) % str(KIT / 'warehouse')
        run = subprocess.run([str(BLENDER), '-b', '--factory-startup', '--python-expr', code], capture_output=True, text=True, timeout=300)
        out = [l for l in run.stdout.splitlines() if l.startswith('RESULT')]
        self.assertTrue(out, run.stdout[-800:] + run.stderr[-800:])
        r = json.loads(out[0][6:])
        self.assertGreater(r['verts'], 10000); self.assertEqual(r['nails'], 5); self.assertEqual(r['drape'], 'Surgical drape')
        self.assertTrue(r['src'].startswith('cc0:human_base_meshes_bundle_v1.4.1:'))
        self.assertEqual(r['attrs'], [True, True]); self.assertEqual(r['vg'], ['incision']); self.assertEqual(r['mats'], ['Hand skin'])


if __name__ == '__main__':
    unittest.main()
