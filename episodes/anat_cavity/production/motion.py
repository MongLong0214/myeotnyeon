"""Shared clock of the cavity episode: 900 output frames at 30 fps. Geometry, scene and sound read the same numbers."""
import math
import numpy as np

X0, Y0 = -.30, -.60                  # occlusal pit, behind the cut face (y = -.98)
RB = .72                             # round bur head radius, mm (bur_0 at the handpiece scale .82)
CUT = (216, 351)                     # first and last frame on which the bur removes tooth
LEVELS = (7.25, 6.55, 5.85, 5.22)    # bur-centre depth of the four passes
REACH = 1.60                         # widest bur-centre radius; cavity radius = REACH + RB
LESION_D = ((X0, Y0, 5.50), (2.00, 1.80, 1.05))     # carious dentin: centre, radii
LESION_E = ((X0, Y0, 6.80), (1.60, 1.60, 2.00))     # broken-down enamel around the crater
CRATER = ((X0, Y0, 6.72), (1.00, .95, 1.08))        # open cavitation: undermined enamel has collapsed into soft dentin


def _ease(u): u = min(1., max(0., u)); return u * u * (3 - 2 * u)


def bur_centre(f):
    """Centre of the round head. Approach 200-216, four widening passes 216-351, withdrawal 352-372."""
    a, b = CUT
    if f <= a:
        u = _ease((f - 200) / (a - 200)); return (X0, Y0, 15.5 + (8.02 - 15.5) * u)
    if f >= b + 1:
        u = _ease((f - b - 1) / 20.); cx, cy, cz = bur_centre(b + .999)
        return (cx + (X0 - cx) * min(1, u * 3), cy + (Y0 - cy) * min(1, u * 3), cz + (16. - cz) * u)
    n = len(LEVELS); span = (b + 1 - a) / n; k = min(n - 1, int((f - a) / span)); u = (f - a - k * span) / span
    z_prev = 8.02 if k == 0 else LEVELS[k - 1]
    z = z_prev + (LEVELS[k] - z_prev) * _ease(u / .22)                     # plunge at the centre, then spiral out
    v = min(1., max(0., (u - .16) / .74)); rho = REACH * v ** .8 * (1 - _ease((u - .94) / .06))
    ang = 2 * math.pi * (1.9 * v + .31 * k)
    return (X0 + rho * math.cos(ang), Y0 + rho * math.sin(ang), z)


def bur_tip(f):
    x, y, z = bur_centre(f); return (x, y, z - RB)
