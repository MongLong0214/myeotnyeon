"""Shared clock and anatomy constants of the reflux episode: 900 frames at 30 fps, millimetres in BodyParts3D body coordinates."""
import math
import numpy as np

N = 900
# Lumen path through the cardia: lower oesophagus (P0), sphincter (LES), then into the gastric lumen (P2).
P0 = np.array([7.0, -100.4, 1148.]); LES = np.array([14.4, -114.1, 1128.]); P2 = np.array([23.4, -125.6, 1121.4])
AXIS = (P0 - LES) / np.linalg.norm(P0 - LES)       # oesophageal axis at the junction, pointing up
Z0 = float(LES[2])                                 # heights above the sphincter are measured along z from here
# Reflux episodes: (opens, peak, closed) frames. The hook is already rising at frame 0 (and at 900: the film loops).
EPISODES = [(-14, 22, 70), (214, 262, 318), (350, 392, 440), (480, 520, 566), (612, 640, 668)]
PEAKS = [62., 70., 84., 92., 30.]              # how far above the sphincter the acid climbs, mm
LEVEL = [(0, 1108.), (600, 1108.), (700, 1094.), (900, 1094.)]   # resting acid level in the stomach (drops while acid is suppressed), then loops via the dissolve


def _ease(u): u = min(1., max(0., u)); return u * u * (3 - 2 * u)


def opening(f):
    """0 = sphincter closed, 1 = fully relaxed."""
    out = 0.
    for a, p, c in EPISODES:
        if a <= f <= c: out = max(out, _ease((f - a) / 10.) * (1 - _ease((f - (c - 14)) / 14.)))
    return out


def climb(f):
    """Height of the refluxed column above the sphincter, mm (0 = none)."""
    out = 0.
    for (a, p, c), top in zip(EPISODES, PEAKS):
        if a + 4 <= f <= c + 10:
            up = _ease((f - a - 4) / max(1, p - a - 4)); down = 1 - _ease((f - p) / max(1, c + 10 - p))
            out = max(out, top * (up if f <= p else down) * (1 + .06 * math.sin(f * .9)))
    return out


def stomach_level(f):
    k = np.array(LEVEL, float); return float(np.interp(f % N if f >= 0 else f + N, k[:, 0], k[:, 1]))


def burn(f):
    """Reach of the reddened mucosa above the sphincter (mm) and how deep the erosions are (0-1); both ease back while acid is suppressed."""
    reach = 20 + 70 * _ease(f / 560.) - 34 * _ease((f - 690) / 150.)
    erosion = _ease((f - 430) / 130.) * (1 - .8 * _ease((f - 700) / 130.))
    return (reach, erosion) if f >= 0 else burn(f + N)
