"""Measure whether rendered gingiva reads as wet stippled tissue or as dry leather.

Both Sonnet trial audits called the gum leathery: deep creases about a millimetre
apart under a broad dry highlight. Normalised to a 270-pixel-wide frame those creases
fill the 0.8-2.2 px band (median relief 0.008-0.0095 on the two trial movies and
their drafts, 0.001 on the retuned shader). The band also responds to blood, bone
dust and wound edges, so callers pass only spans that show unbroken anterior gingiva.
"""
import sys

import cv2
import numpy as np

RULE = dict(width=270, crease_max=0.004, min_fraction=0.04)


def measure(image):
    h, w = image.shape[:2]
    small = cv2.resize(image, (RULE['width'], round(h * RULE['width'] / w)), interpolation=cv2.INTER_AREA).astype('float32')
    b, g, r = cv2.split(small)
    mask = (r > 95) & (r < 240) & (r > 1.45 * g) & (r > 1.35 * b)
    mask = cv2.erode(mask.astype('uint8'), np.ones((9, 9), 'uint8')).astype(bool)
    if mask.mean() < RULE['min_fraction']:
        return dict(gingiva_fraction=round(float(mask.mean()), 4), crease=None)
    light = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    wide = cv2.GaussianBlur(light, (0, 0), 2.2)
    band = (cv2.GaussianBlur(light, (0, 0), .8) - wide) / (wide + 1e-3)
    return dict(gingiva_fraction=round(float(mask.mean()), 4), crease=round(float(np.median(np.abs(band[mask]))), 4))


def judge(result, where=''):
    if result['crease'] is not None and result['crease'] > RULE['crease_max']:
        return [f"{where}gingiva reads as creased leather: relief {result['crease']} exceeds {RULE['crease_max']}"]
    return []


def errors(image, where=''):
    return judge(measure(image), where)


def scan(movie, every=15, spans=None):
    cap, found, index = cv2.VideoCapture(str(movie)), [], 0
    while True:
        ok, data = cap.read()
        if not ok:
            break
        if index % every == 0 and (spans is None or any(a <= index < b for a, b in spans)):
            found += errors(data, f'f{index}: ')
        index += 1
    cap.release()
    return found


if __name__ == '__main__':
    target = sys.argv[1]
    print(scan(target) if target.endswith('.mp4') else measure(cv2.imread(target)))
