"""Share of the picture that is blood-red, for advertiser suitability (owner, 29 Nov 2026: no pooling or spraying blood, no realistic open wounds).

    python blood.py MOVIE [...]

A pixel counts when it is a saturated, dark-to-mid red (OpenCV HSV: hue within 9 of red, saturation over 150, value 35-215):
blood and raw wound surfaces, not pink mucosa, skin or the amber of captions. `share` is the mean over frames sampled twice
a second; `peak` is the worst frame. CAP and PEAK_CAP are set under the published masters that show the least blood, not
at their ceiling: the older surgery masters carry more than a new episode may (measured values in blood_reference.json).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
REFERENCE = HERE / 'blood_reference.json'


def mask(frame):
    hsv = cv2.cvtColor(cv2.resize(frame, (270, 480), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0].astype(int), hsv[..., 1], hsv[..., 2]
    return ((h <= 9) | (h >= 171)) & (s > 150) & (v > 35) & (v < 215)


def measure(movie):
    cap = cv2.VideoCapture(str(movie)); every = max(1, round((cap.get(cv2.CAP_PROP_FPS) or 30) / 2)); shares, index = [], 0
    while True:
        ok, frame = cap.read()
        if not ok: break
        if index % every == 0: shares.append(float(mask(frame).mean()))
        index += 1
    cap.release()
    return dict(share=round(float(np.mean(shares)), 4), peak=round(float(np.max(shares)), 4)) if shares else dict(share=None, peak=None)


def limits():
    with open(REFERENCE) as f: return json.load(f)['limits']


def misses(movie):
    got, cap = measure(movie), limits()
    out = []
    if got['share'] is None: return ['blood: no readable frames']
    if got['share'] > cap['share']: out.append(f"blood {got['share']} over {cap['share']}: more of the film is blood-red than an ad-suitable episode may show")
    if got['peak'] > cap['peak']: out.append(f"blood_peak {got['peak']} over {cap['peak']}: one frame is more blood-red than an ad-suitable episode may show")
    return out


if __name__ == '__main__':
    for movie in sys.argv[1:]: print(movie, measure(movie))
