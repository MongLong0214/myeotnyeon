"""Find one-frame pops and returns anywhere in the assembled picture.

transients.py inspects the middle band. The extraction trial's returning tooth and
forceps sat mostly below it, and appeared only in the native-size terminal render,
so this scan covers the whole frame and runs on every assembled movie. Instrument
tips smaller than one percent of the frame are checked on poses in occlusion.py.
"""
import sys

import cv2
import numpy as np

RULE = dict(replaced=0.5, settle=0.5, width=270, excursion=14.0, min_fraction=0.01, isolation=4.0, floor=600.0, cut=10.0, edge_ratio=8.0, edge_step=6.0)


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
    frames, rows, steps, changed, scale, size = [], [], [], [], 1.0, 0
    anchor, replaced, index, wait = None, [], 0, 0
    settle = max(1, round(RULE['settle'] * (cap.get(cv2.CAP_PROP_FPS) or 30)))
    try:
        while True:
            ok, data = cap.read()
            if not ok:
                break
            h, w = data.shape[:2]
            scale = w / RULE['width']
            small = cv2.resize(data, (RULE['width'], round(h / scale)), interpolation=cv2.INTER_AREA)
            frames.append(cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (3, 3), .8).astype('float32'))
            # The picture is replaced when half of it no longer matches the frame it is compared with,
            # however that came about: a cut, a dissolve or a move. The next comparison frame is
            # taken half a second later, so one transition is counted once.
            if anchor is None or wait == 1:
                anchor = frames[-1]
            elif wait == 0 and float((np.abs(frames[-1] - anchor) > RULE['excursion']).mean()) >= RULE['replaced']:
                replaced.append(index)
                wait = settle + 1
            wait = max(0, wait - 1)
            index += 1
            frames = frames[-3:]
            size = frames[-1].size
            if len(frames) > 1:
                difference = np.abs(frames[-1] - frames[-2])
                steps.append(round(float(difference.mean()), 3))
                changed.append(round(float((difference > RULE['excursion']).mean()), 3))
            if len(frames) == 3:
                energy, area, box = reversal(*frames)
                rows.append([round(energy, 1), area, [round(v * scale) for v in box]])
    finally:
        cap.release()
    if not rows:
        raise ValueError('too few readable frames for a continuity check')
    return dict(pixels=size, rows=rows, steps=steps, changed=changed, replaced=replaced)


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


def cuts(measured):
    """Frames that start a new picture: a step larger than its neighbours that changes at least half the frame.

    A dissolve, a camera move and a label change do none of that, so they are not cuts.
    """
    steps, changed = measured['steps'], measured['changed']
    return [k + 1 for k in range(len(steps)) if steps[k] > RULE['cut'] and changed[k] >= 0.5
            and steps[k] >= max(steps[max(k - 1, 0)], steps[min(k + 1, len(steps) - 1)])]


def pacing(measured, fps):
    """Cuts per minute, the shortest and the median shot in seconds, and picture replacements per minute."""
    count = len(measured['steps']) + 1
    edges = [0, *cuts(measured), count]
    shots = sorted((b - a) / fps for a, b in zip(edges, edges[1:]))
    middle = (shots[(len(shots) - 1) // 2] + shots[len(shots) // 2]) / 2
    return dict(cut_rate=round((len(edges) - 2) * 60 * fps / count, 2), shortest_shot=round(shots[0], 2), median_shot=round(middle, 2),
                replace_rate=round(len(measured['replaced']) * 60 * fps / count, 2))


# A change that arrives between two frames and stays: something appears, vanishes or changes
# surface. A cut does the same on purpose, so the maker declares where its cuts are and only the
# rest is a defect. `width` and `excursion` are shared with the reversal scan above.
STEP = dict(min_fraction=0.005, isolation=4.0, flank=2.0, near=1)


def unexplained(previous, current):
    """What is left of the change once every part of the picture is allowed to have moved.

    An instrument that accelerates or leaves quickly is the same object somewhere else, and the
    dense flow carries it there. Something that was not in the previous frame cannot be carried.
    """
    flow = cv2.calcOpticalFlowFarneback(previous, current, None, 0.5, 4, 21, 3, 7, 1.5, 0)
    h, w = current.shape
    x, y = np.meshgrid(np.arange(w, dtype='float32'), np.arange(h, dtype='float32'))
    back = cv2.calcOpticalFlowFarneback(current, previous, None, 0.5, 4, 21, 3, 7, 1.5, 0)
    carried = cv2.remap(previous, x + back[..., 0], y + back[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    returned = cv2.remap(current, x + flow[..., 0], y + flow[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return np.minimum(np.abs(current - carried), cv2.remap(np.abs(previous - returned), x + back[..., 0], y + back[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))


def step(before, previous, current, after, ignored=()):
    change = np.minimum(np.abs(current - previous), unexplained(previous, current))
    moving = cv2.dilate(np.maximum(np.abs(previous - before), np.abs(after - current)), np.ones((5, 5), 'uint8'))
    # Motion that was already under way explains a change; so does one that is gone a frame later.
    excess = np.minimum(np.maximum(0, change - STEP['flank'] * moving), np.abs(after - before))
    for x0,y0,x1,y1 in ignored:
        excess[max(0,y0):max(0,y1), max(0,x0):max(0,x1)] = 0
    mask = cv2.morphologyEx((excess > RULE['excursion']).astype('uint8'), cv2.MORPH_OPEN, np.ones((3, 3), 'uint8'))
    count, groups, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if count <= 1:
        return 0.0, 0
    sums = np.bincount(groups.ravel(), weights=excess.ravel(), minlength=count)
    index = 1 + int(np.argmax(sums[1:]))
    return float(sums[index]), int(stats[index][4])


def read_movie(movie):
    """The movie's frames as BGR arrays, in order."""
    cap = cv2.VideoCapture(str(movie))
    try:
        while True:
            ok, data = cap.read()
            if not ok:
                break
            yield data
    finally:
        cap.release()


def measure_steps(movie, caption_changes=(), caption_width=None):
    """[frame, energy, area] for every frame that differs from the one before it in a lasting way."""
    return measure_pictures(read_movie(movie), caption_changes, caption_width)


def measure_pictures(pictures, caption_changes=(), caption_width=None, first=0):
    """The same measurement on consecutive BGR pictures whose first has film frame number `first` (a window of a film, not the whole of it)."""
    frames, rows, index, size = [], [], first, 0
    for data in pictures:
        h, w = data.shape[:2]
        small = cv2.resize(data, (RULE['width'], round(h * RULE['width'] / w)), interpolation=cv2.INTER_AREA)
        frames = (frames + [cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (3, 3), .8).astype('float32')])[-4:]
        size = frames[-1].size
        if len(frames) == 4:
            boxes = [box for change in caption_changes if abs(change['frame'] - (index - 1)) <= STEP['near'] for box in change['boxes']]
            ratio = RULE['width'] / (caption_width or w)
            boxes = [[round(v * ratio) for v in box] for box in boxes]
            energy, area = step(*frames, ignored=boxes)
            rows.append([index - 1, round(energy, 1), area])
        index += 1
    if not rows:
        raise ValueError('too few readable frames for a continuity check')
    return dict(pixels=size, rows=rows)


# A draft is rendered at 2 samples, so a change that stands out at the master (f343 of the Neuralink film, 8 Dec 2026: a bone breakthrough) can fall just under the thresholds there.
# The draft is judged with the thresholds scaled by this, so the CTO sees at draft time what the master check will report and can declare it.
DRAFT_SLACK = 0.6


def judge_steps(measured, declared=(), slack=1.0):
    """Frames where an isolated change arrives away from every declared cut. `slack` < 1 lowers the area and isolation thresholds (the draft's check)."""
    rows, found = measured['rows'], []
    for i, (frame, energy, area) in enumerate(rows):
        near = [rows[k][1] for k in (i - 2, i - 1, i + 1, i + 2) if 0 <= k < len(rows)]
        if area < STEP['min_fraction'] * slack * measured['pixels'] or energy < STEP['isolation'] * slack * max(near + [1.0]):
            continue
        if not any(abs(frame - cut) <= STEP['near'] for cut in declared):
            found.append(frame)
    return found


def judge_window(measured, declared=(), slack=1.0):
    """judge_steps on a window of a film: only the frames whose two rows before and two rows after are in the window.

    A row at the edge of a window has fewer neighbours to be compared with than it has in the whole film, so the tail of a movement that began before the window read
    as a change of its own. Brain-implant run 14, 7 Dec 2026: f778, the last frame of a trephine leaving the picture (25,224 after 86,378 and 51,211), was reported from
    the window f776-f783, whose first row is f778; the bar passes that frame on the whole film.
    """
    have = {row[0] for row in measured['rows']}
    return [frame for frame in judge_steps(measured, declared, slack) if {frame - 2, frame - 1, frame + 1, frame + 2} <= have]


def declared(movie, approved=None):
    """The cut frames its maker declared: MOVIE.cuts.json beside the file, else the approved list by digest.

    None means nobody declared anything for this file, which is itself a miss.
    """
    import hashlib
    import json
    from pathlib import Path
    movie = Path(movie)
    side = movie.with_suffix('.cuts.json')
    digest = hashlib.sha256(movie.read_bytes()).hexdigest()
    if side.is_file():
        record = json.loads(side.read_text())
        return record['frames'] if record.get('sha256') == digest else None
    listed = json.loads(Path(approved).read_text()) if approved and Path(approved).is_file() else {}
    return listed.get(digest, {}).get('frames')


def undeclared(movie, approved=None, slack=1.0):
    cuts = declared(movie, approved)
    if cuts is None: return None
    import json
    from pathlib import Path
    side = Path(movie).with_suffix('.cuts.json')
    record = json.loads(side.read_text()) if side.is_file() else {}
    return judge_steps(measure_steps(movie, record.get('caption_changes', []), record.get('width')), cuts, slack)


if __name__ == '__main__':
    pops = scan(sys.argv[1])
    for p in pops:
        print(p)
    sys.exit(1 if pops else 0)
