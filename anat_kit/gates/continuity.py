"""Find one-frame pops and returns anywhere in the assembled picture.

transients.py inspects the middle band. The extraction trial's returning tooth and
forceps sat mostly below it, and appeared only in the native-size terminal render,
so this scan covers the whole frame and runs on every assembled movie. Instrument
tips smaller than one percent of the frame are checked on poses in occlusion.py.
"""
import sys

import cv2
import numpy as np

RULE = dict(width=270, excursion=14.0, min_fraction=0.01, isolation=4.0, floor=600.0, cut=10.0, edge_ratio=8.0, edge_step=6.0)


def reversal(previous, current, following):
    forward, reverse = current - previous, current - following
    excess = np.maximum(0, np.minimum(forward, reverse)) + np.maximum(0, np.minimum(-forward, -reverse))
    excess = np.maximum(0, excess - 0.5 * np.abs(previous - following))
    mask = (excess > RULE['excursion']).astype('uint8')
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), 'uint8'))
    count, groups, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    # Across an edit the outgoing and incoming shots can coincide by chance.
    step = sorted((float(np.abs(forward).mean()), float(np.abs(reverse).mean())))
    if count <= 1 or (step[1] > RULE['cut'] and step[0] < step[1] * 0.6):
        return 0.0, 0, [0, 0, 0, 0]
    sums = np.bincount(groups.ravel(), weights=excess.ravel(), minlength=count)
    index = 1 + int(np.argmax(sums[1:]))
    x, y, w, h, area = map(int, stats[index])
    return float(sums[index]), area, [x, y, x + w, y + h]


def measure(movie):
    """Per-frame reversal and step measurements; `judge` decides on these alone."""
    cap = cv2.VideoCapture(str(movie))
    frames, rows, steps, scale, size = [], [], [], 1.0, 0
    try:
        while True:
            ok, data = cap.read()
            if not ok:
                break
            h, w = data.shape[:2]
            scale = w / RULE['width']
            small = cv2.resize(data, (RULE['width'], round(h / scale)), interpolation=cv2.INTER_AREA)
            frames.append(cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (3, 3), .8).astype('float32'))
            frames = frames[-3:]
            size = frames[-1].size
            if len(frames) > 1:
                steps.append(round(float(np.abs(frames[-1] - frames[-2]).mean()), 3))
            if len(frames) == 3:
                energy, area, box = reversal(*frames)
                rows.append([round(energy, 1), area, [round(v * scale) for v in box]])
    finally:
        cap.release()
    if not rows:
        raise ValueError('too few readable frames for a continuity check')
    return dict(pixels=size, rows=rows, steps=steps)


def judge(measured):
    rows, steps = measured['rows'], measured['steps']
    found = []
    for i, (energy, area, box) in enumerate(rows):
        near = [rows[k][0] for k in (i - 2, i - 1, i + 1, i + 2) if 0 <= k < len(rows)]
        # A pop is isolated: its neighbours do not show the same excursion.
        if area < RULE['min_fraction'] * measured['pixels'] or energy < RULE['floor'] or energy < RULE['isolation'] * max(near + [1.0]):
            continue
        found.append(dict(frame=i + 1, box=box, pixels=area, energy=energy))
    # A stray frame on either side of an edit looks like part of the cut above.
    # steps[k] is the change from frame k to k+1; the shot must settle at once.
    for k in range(1, len(steps) - 2):
        if steps[k] <= RULE['cut'] or steps[k] < max(steps[k - 1], steps[k + 1]):
            continue
        for stray, inner, frame in ((steps[k + 1], steps[k + 2], k + 1), (steps[k - 1], steps[k - 2] if k > 1 else steps[k - 1], k)):
            if stray > RULE['edge_step'] and stray > RULE['edge_ratio'] * max(inner, 1.0) and not any(p['frame'] == frame for p in found):
                found.append(dict(frame=frame, box=None, pixels=None, energy=stray, edge_of_cut=True))
    return sorted(found, key=lambda p: p['frame'])


def scan(movie):
    return judge(measure(movie))


if __name__ == '__main__':
    pops = scan(sys.argv[1])
    for p in pops:
        print(p)
    sys.exit(1 if pops else 0)
