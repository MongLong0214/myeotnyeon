import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import realism


def textured(rng, grain, tint):
    """A photograph stand-in: smooth shading plus sensor-like grain."""
    yy, xx = np.mgrid[0:420, 0:420]
    base = 120 + 50 * np.sin(xx / rng.uniform(25, 60) + rng.uniform(0, 6)) * np.cos(yy / rng.uniform(25, 60))
    image = np.stack([base + tint[c] for c in range(3)], -1) + rng.normal(0, grain, (420, 420, 3))
    return np.clip(image, 0, 255).astype('uint8')


def write(folder, name, images):
    paths = []
    for i, image in enumerate(images):
        path = Path(folder) / f'{name}{i}.png'
        cv2.imwrite(str(path), image)
        paths.append(path)
    return paths


class Realism(unittest.TestCase):
    def test_ciede2000_matches_the_published_pairs(self):
        # Sharma, Wu and Dalal (2005), table 1, pairs 1, 4 and 17.
        pairs = [((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425),
                 ((50, -1.3802, -84.2814), (50, 0, -82.7485), 1.0000),
                 ((50, 2.5, 0), (50, 3.1736, .5854), 1.0000)]
        for a, b, expected in pairs:
            self.assertAlmostEqual(float(realism.ciede2000([a], [b])[0]), expected, places=3)

    def test_same_process_passes_and_a_clean_render_is_caught(self):
        rng = np.random.default_rng(7)
        with tempfile.TemporaryDirectory() as folder:
            real = write(folder, 'real', [textured(rng, 9, (0, 0, 0)) for _ in range(12)])
            alike = write(folder, 'alike', [textured(rng, 9, (0, 0, 0)) for _ in range(12)])
            clean = write(folder, 'clean', [textured(rng, 0.5, (0, 0, 0)) for _ in range(12)])
            same = realism.measure(alike, real, use_lpips=False)
            other = realism.measure(clean, real, use_lpips=False)
        self.assertLessEqual(same['accuracy'], realism.RULE['accuracy_max'])
        self.assertLessEqual(same['floor'], realism.RULE['accuracy_max'])
        self.assertLessEqual(same['control_accuracy'], realism.RULE['control_max'])
        self.assertGreater(other['accuracy'], .9)
        self.assertTrue(any('classifier' in e for e in realism.judge(dict(other, lpips=0, lpips_limit=1))))

    def test_a_set_real_photographs_would_fail_is_refused(self):
        # Photographs that differ from each other more than a render set can: no verdict either way.
        rng = np.random.default_rng(5)
        with tempfile.TemporaryDirectory() as folder:
            real = write(folder, 'real', [textured(rng, rng.uniform(1, 30), rng.uniform(-60, 60, 3)) for _ in range(14)])
            alike = write(folder, 'alike', [textured(rng, 9, (0, 0, 0)) for _ in range(6)])
            result = realism.measure(alike, real, use_lpips=False)
        self.assertGreater(result['floor'], realism.RULE['accuracy_max'])
        self.assertTrue(any('too small or too uniform' in e for e in realism.judge(dict(result, lpips=0, lpips_limit=1))))

    def test_colour_shift_exceeds_the_real_to_real_limit(self):
        rng = np.random.default_rng(3)
        with tempfile.TemporaryDirectory() as folder:
            real = write(folder, 'real', [textured(rng, 9, (0, 0, 0)) for _ in range(8)])
            tinted = write(folder, 'tint', [textured(rng, 9, (-40, 0, 45)) for _ in range(8)])
            result = realism.measure(tinted, real, use_lpips=False)
        self.assertGreater(result['delta_e'], result['delta_e_limit'])

    def test_fast_lpips_equals_the_reference_implementation(self):
        import torch
        rng = np.random.default_rng(5)
        images = [textured(rng, 9, (0, 0, 0)), textured(rng, 2, (30, 0, -20))]
        fast = realism.lpips_matrix(realism.embed(images[:1]), realism.embed(images[1:]))[0, 0]
        tensors = [torch.from_numpy(cv2.cvtColor(cv2.resize(i, (224, 224), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)).permute(2, 0, 1)[None].float() / 127.5 - 1
                   for i in images]
        with torch.no_grad():
            slow = float(realism._net()(tensors[0], tensors[1]))
        self.assertAlmostEqual(fast, slow, places=4)

    def test_held_out_images_never_share_a_source_with_training(self):
        rng = np.random.default_rng(1)
        rows = realism.table([textured(rng, 9, (0, 0, 0)) for _ in range(6)])
        self.assertEqual(sorted(set(rows[1].tolist())), list(range(6)))

    def test_judge_blocks_each_measurement_separately(self):
        good = dict(accuracy=.55, control_accuracy=.5, floor=.5, renders=8, held_out_patches=400, delta_e=3, delta_e_limit=5, lpips=.4, lpips_limit=.5)
        self.assertEqual(realism.judge(good), [])
        for change in (dict(accuracy=.61), dict(delta_e=5.1), dict(lpips=.51), dict(control_accuracy=.7), dict(floor=.7), dict(floor=None), dict(held_out_patches=100)):
            self.assertEqual(len(realism.judge(dict(good, **change))), 1, change)
        missing = {k: v for k, v in good.items() if not k.startswith('lpips')}
        self.assertEqual(len(realism.judge(missing)), 1)
        self.assertEqual(len(realism.judge(dict(error='needs at least 6 images on each side'))), 1)


if __name__ == '__main__':
    unittest.main()
