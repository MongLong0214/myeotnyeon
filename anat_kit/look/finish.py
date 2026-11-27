"""Camera finish applied to every rendered frame: bloom, lateral colour, vignette, grain, sharpening.

Pure NumPy and OpenCV, so drafts, stills and the final render share one code path.
Values come from recipe.json; a keyword overrides one value for a controlled experiment.
"""
import json
from pathlib import Path

import cv2
import numpy as np

RECIPE = json.loads((Path(__file__).resolve().parent / 'recipe.json').read_text())


def camera_case(case, vary):
    """One photographer and camera per case: exposure, white balance, sensor gain and lens sharpness."""
    rng = np.random.default_rng(1000 + case)
    return dict(gain=float(2 ** (rng.normal(0, .35) * vary)), red=float(np.exp(rng.normal(0, .05) * vary)),
                blue=float(np.exp(rng.normal(0, .06) * vary)), grain=float(np.exp(rng.normal(0, .7) * vary)),
                sharpen=float(1 + rng.uniform(-.7, .7) * vary), soft=float(rng.uniform(0, .9) * vary))


def camera_finish(rgb, seed=0, case=0, **change):
    p = {**{k: v for k, v in RECIPE['finish'].items() if not k.startswith('_')}, **change}
    cam = camera_case(case, p['vary'])
    a = (np.asarray(rgb, dtype=np.float32) / 255.) ** 2.2 * cam['gain'] * np.array([cam['red'], 1, cam['blue']], np.float32)
    a = np.clip(a, 0, 1) ** (1 / 2.2)
    if cam['soft'] > .05:
        a = cv2.GaussianBlur(a, (0, 0), cam['soft'] * a.shape[1] / 540.)
    p['grain'], p['sharpen'] = p['grain'] * cam['grain'], p['sharpen'] * cam['sharpen']
    h, w = a.shape[:2]
    s = w / 1080.
    lum = a @ np.array([.2126, .7152, .0722], np.float32)
    if p['bloom']:
        hot = np.clip(lum - .78, 0, 1)[..., None] * a
        a = a + p['bloom'] * cv2.GaussianBlur(hot, (0, 0), 9 * s) + p['bloom'] / 4 * cv2.GaussianBlur(hot, (0, 0), 30 * s)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w / 2, h / 2
    if p['chroma']:
        for ch, k in ((0, 1 + p['chroma']), (2, 1 - p['chroma'])):
            a[..., ch] = cv2.remap(a[..., ch], cx + (xx - cx) / k, cy + (yy - cy) / k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    r2 = ((xx - cx) / (w * .5)) ** 2 * .45 + ((yy - cy) / (h * .5)) ** 2 * .55
    a *= (1 - p['vignette'] * r2)[..., None]
    a = np.clip(a, 0, 1)
    a = a * a * (3 - 2 * a) * p['contrast'] + a * (1 - p['contrast'])
    g = a.mean(-1, keepdims=True)
    a = np.clip(g + (a - g) * p['saturation'], 0, 1)
    if p['grain']:
        rng = np.random.default_rng(seed)
        sig = (.011 + .020 * (1 - np.clip(lum, 0, 1)))[..., None] * p['grain']
        ln = cv2.GaussianBlur(rng.standard_normal((h, w, 1)).astype(np.float32), (0, 0), max(.55 * s, .4))[..., None] * 1.9
        cn = cv2.GaussianBlur(rng.standard_normal((h, w, 3)).astype(np.float32), (0, 0), max(1.1 * s, .6)) * 2.2
        a = a + sig * ln + p['chroma_grain'] * sig * cn
    if p['sharpen']:
        a = a + p['sharpen'] * (a - cv2.GaussianBlur(a, (0, 0), max(1.2 * s, .5)))
    return np.uint8(np.clip(a, 0, 1) * 255 + .5)


def finish_file(source, target, seed=0, case=0, size=None, **change):
    """`size` (width, height) reduces a supersampled render first, as a sensor larger than the frame does."""
    image = cv2.imread(str(source), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f'unreadable frame: {source}')
    if size and tuple(size) != image.shape[1::-1]:
        image = cv2.resize(image, tuple(size), interpolation=cv2.INTER_AREA)
    out = camera_finish(cv2.cvtColor(image, cv2.COLOR_BGR2RGB), seed, case, **change)
    cv2.imwrite(str(target), cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
    return target
