"""Fast pre-render check: sampling plan and the failures it lists at once from stills + boxes (no browser).
  .venv/bin/python -m unittest factory.tests.test_precheck"""
import json, sys, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image
W = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(W))
from factory.shorts import precheck  # noqa: E402


def case(n=600, shots=5):
    seg = n // shots
    us = [dict(id=f'L{i + 1}', mode='fact', from_frame=i * seg, dur=seg, shots=[{'s': 'act', 'action': 'walk', 'set': 'street'}]) for i in range(shots)]
    return dict(locale='en', n=n, duration=n / 30, utterances=us, subtitles=[])


def stills(out, c, colour):
    out.mkdir(parents=True, exist_ok=True)
    fr = precheck.sample_frames(c)
    for f in fr:
        Image.fromarray(np.full((960, 540, 3), colour(f), np.uint8)).save(out / f'f{f:05d}.png')
    return fr


class Precheck(unittest.TestCase):
    def test_sampling_covers_both_sides_of_every_boundary_and_the_mid_frame(self):
        c = case()
        fr = precheck.sample_frames(c)
        for i in range(5):
            a, b = i * 120, (i + 1) * 120
            self.assertTrue({a, (a + b) // 2, b - 1} <= set(fr), (a, b))
        self.assertLess(len(fr), 40)

    def test_lists_every_failure_at_once(self):
        c = case()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            fr = stills(out, c, lambda f: (90, 90, 90))  # one flat background for 20 s, no skin
            boxes = dict(actors={str(f): [[300, 600, 400, 700]] for f in fr}, heads={str(f): [[-150, 300, 250, 700]] for f in fr}, textOv={}, cards={})
            (out / 'boxes.json').write_text(json.dumps(boxes))
            names = {k for k, _ in precheck.evaluate(c, out)}
        self.assertTrue({'framing', 'subject_size', 'longest_same_bg', 'face_visible', 'layout_repeat'} <= names, names)

    def test_clean_shots_pass_the_picture_checks(self):
        c = case()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            fr = stills(out, c, lambda f: (40, 40, 40) if (f // 120) % 2 else (200, 120, 60))  # background changes every shot
            # heads inside the frame, different layout per shot, tall actors
            boxes = dict(actors={str(f): [[100 + 60 * (f // 120), 500, 600 + 60 * (f // 120), 1500]] for f in fr}, heads={str(f): [[200 + 60 * (f // 120), 500, 600 + 60 * (f // 120), 900]] for f in fr}, textOv={}, cards={})
            (out / 'boxes.json').write_text(json.dumps(boxes))
            names = {k for k, _ in precheck.evaluate(c, out)}
        self.assertFalse(names & {'framing', 'subject_size', 'longest_same_bg', 'layout_repeat', 'subtitle_over_head'}, names)

    def test_jump_cut_between_two_shots_on_one_palette(self):
        c = case(n=240, shots=2)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            def pic(f):
                a = np.full((960, 540, 3), 100, np.uint8)
                if f < 120:
                    a[:, :216] = 255   # white block on the left in shot 1, on the right in shot 2: same palette, new picture
                else:
                    a[:, 324:] = 255
                return a
            out.mkdir(exist_ok=True)
            for f in precheck.sample_frames(c):
                Image.fromarray(pic(f)).save(out / f'f{f:05d}.png')
            boxes = dict(actors={}, heads={}, textOv={}, cards={})
            (out / 'boxes.json').write_text(json.dumps(boxes))
            E = dict(precheck.evaluate(c, out))
        self.assertIn('jump_cuts', E)
        self.assertIn('[120]', E['jump_cuts'])


if __name__ == '__main__':
    unittest.main()
