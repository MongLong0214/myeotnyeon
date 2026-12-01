"""Meshes of a tube_into_body plan: wall and mucosa in section, and per frame the contents, the surge and the sphincter.

    python geometry.py static
    python geometry.py flow A B        frames A..B-1; N..N+29 (900-929 in a 30 s film) are the loop pre-roll (-30..-1). Run ranges in parallel.
"""
import json
import sys
import numpy as np
import paths
import organs
from state import State
sys.path.insert(0, str(paths.DEPS)); sys.path.insert(0, str(paths.DEPS / '.cache/deps'))
import sections as S

S.CACHE = paths.CACHE
PLAN = json.loads(paths.PLAN.read_text())


def grid(h, box): return [np.arange(a, b, h, dtype='f') for a, b in box]


def static():
    lm = organs.landmarks(PLAN); box = lm['box']
    F = organs.fields(PLAN, grid(.7, [(a + 12, b - 12) for a, b in box]))
    axes = grid(.7, [(a + 12, b - 12) for a, b in box])
    wall = np.minimum(F['outer'], -F['lumen'])
    S.save('wall', np.minimum(wall, F['face']), axes, .8)
    from scipy import ndimage as ndi
    S.save('mucosa', ndi.gaussian_filter(np.minimum.reduce([wall + .15, F['face'] + .15, 1.8 + F['lumen']]), .9), axes, .6)
    (paths.CACHE / 'STATIC_DONE').write_text('ok')


def flow(a, b):
    # The channel term fades in over 5-13 mm from the junction: a step there made the falling column change shape in one frame (bar, f95 and f241).
    lm = organs.landmarks(PLAN); st = State(PLAN, lm); J = np.array(lm['junction']); bc = np.array(lm['body']); p2 = np.array(lm['p2'])
    body = grid(1.0, [(bc[0] - 80, bc[0] + 60), (bc[1] - 75, bc[1] + 50), (bc[2] - 80, lm['level'] + 22)]); x, y, z = np.ix_(*body)
    F = organs.fields(PLAN, body)
    contents = np.minimum.reduce([F['lumen'] - .25, F['face'] + .04, F['body'] - organs.WALL['body'] + .2])
    col = grid(.5, [(J[0] - 28, J[0] + 26), (J[1] - 20, J[1] + 56), (J[2] - 20, J[2] + 112)]); cx, cy, cz = np.ix_(*col)
    G = organs.fields(PLAN, col)
    tube = np.minimum(np.maximum(G['tube'] - organs.WALL['tube'], organs.WALL['channel'] - G['path']) - .2, G['face'] + .04)
    up = lm['axis'][2]
    for f in range(a, b):
        t = st.film_clock(f)
        o = st.opening(t); swell = 5.5 * o * np.exp(-((x - p2[0]) ** 2 + (y - p2[1]) ** 2) / 14. ** 2)
        surface = st.level(t) + 3.4 * np.sin(.085 * x + .23 * t) + 2.0 * np.sin(.12 * y - .19 * t + 1.) + 1.5 * np.sin(.19 * x + .1 * y + .36 * t) + swell
        S.save('contents%04d' % f, np.minimum(contents, surface - z), body, .7)
        r_in = 2.35 * o + (2.9 - 2.35 * o) * np.clip(np.abs((cz - J[2]) / up) / 9., 0, 1) ** 2      # closed in the middle, flaring into the channel wall
        if o > .02:          # the column starts inside the body's contents and comes up as the sphincter gives way: appearing whole at the junction read as a one-frame change (f277)
            # The column grows out of the contents' surface as the sphincter gives way and sinks back into it as it closes: a column that
            # arrives or leaves whole, even inside a dissolve, is a one-frame change (f277, f264, f890).
            base = st.level(t) - 2.; front = base + (J[2] - base + st.climb(t)) * min(1., 1.25 * o) + 1.6 * np.sin(.55 * cx + .45 * t) + 1.0 * np.sin(.8 * cy - .3 * t) - cz
            column = np.minimum(cz - base, np.minimum.reduce([tube, front, r_in - .15 - G['path'] + 50 * np.clip((np.abs(cz - J[2]) - 5) / 8, 0, 1)]))
            if (column > 0).any(): S.save('surge%04d' % f, column, col, .6)
        S.save('sphincter%04d' % f, np.minimum.reduce([G['face'] + .12, 3.0 - G['path'], G['path'] - r_in, 9.5 - np.abs(cz - J[2]) / up + 0 * G['path']]), col, .6)
    print('flow', a, b, flush=True)


if __name__ == '__main__':
    static() if sys.argv[1] == 'static' else flow(int(sys.argv[2]), int(sys.argv[3]))
