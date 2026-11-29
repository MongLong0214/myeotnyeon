"""Blood on screen, for advertiser suitability (owner, 29 Nov 2026: no pooling or spraying blood, no realistic open wounds).

    python blood.py MOVIE [...]        # the advisory hue reading only

The gate is exact: composer/tagpass.py renders the scene with every material flat, white where the material library tagged it
blood, and `tag_misses` holds the screen share of those pixels under CAP. The hue reading below (saturated dark red of any
source) stays as a number in the report: it cannot tell blood from red tissue (it reads 32% on the approved wisdom-tooth
master, mostly mucosa) and is never a reason to refuse. The published masters cannot be measured by tag: their scenes predate it.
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


# Owner, 29 Nov 2026: "내성발톱정도 수준의 붉은피는 괜찮아." The approved ingrown-toenail master has no blood material to tag (its red is
# painted into the skin and section shaders), so its level is its hue reading, 6.73% on average and 19.06% at its reddest frame, plus a
# tenth. Tagged blood may cover up to that; the hue reading counts red tissue too, so this is the generous side of the owner's line.
CAP = dict(share=.074, peak=.21)      # of the picture: on average, and on any sampled frame


def tag_misses(measured):
    """Misses of a tagpass.py result {share, peak}."""
    out = []
    if measured.get('share') is None: return ['blood: the tag pass did not measure the film']
    if measured['share'] > CAP['share']: out.append(f"blood {measured['share']} over {CAP['share']}: blood covers more of the film than an ad-suitable episode may show")
    if measured['peak'] > CAP['peak']: out.append(f"blood_peak {measured['peak']} over {CAP['peak']}: one frame shows more blood than an ad-suitable episode may show")
    return out


if __name__ == '__main__':
    for movie in sys.argv[1:]: print(movie, measure(movie))
