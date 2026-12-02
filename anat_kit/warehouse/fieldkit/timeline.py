"""The ingrown-toenail master's timeline as procedures a plan can place (episodes/anat_ingrown/production/anim.py, tl() and its helpers, unchanged).

No Blender import. `tl(f)` is written on the master's own clock (frames 0-899): the hook, the section pulse and five procedures, each with a canonical window.
A plan places a procedure in a step of any length; `MASTER_WINDOWS` says which master frames the procedure spans and fstate.FieldState maps the step onto them.
"""
import math
import numpy as np
from . import geo as K
from .geo import sstep

# procedure -> (first, last) master frame. 'hook_press' and 'section_pulse' are the two opening views; the rest are the five operative steps.
MASTER_WINDOWS = dict(hook_press=(0, 84), section_pulse=(84, 188), inject=(188, 292), free_edge=(292, 405), split_plate=(405, 540), extract_strip=(540, 660), swab=(660, 810), after=(810, 900))
LANDMARKS = ('tip', 'fold', 'root', 'site')


def ramp(f, a, b, lo=0., hi=1.):
    return lo + (hi - lo) * float(sstep(a, b, f))

def lin(f, a, b, lo=0., hi=1.):
    return lo + (hi - lo) * min(1, max(0, (f - a) / (b - a)))

def L(a, b, u): return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u

def path(f, keys, smooth=True):
    """Piecewise interpolation through (frame, value) keys."""
    if f <= keys[0][0]: return np.asarray(keys[0][1], float)
    for (a, pa), (b, pb) in zip(keys[:-1], keys[1:]):
        if a <= f <= b:
            u = (f - a) / (b - a)
            if smooth: u = u * u * (3 - 2 * u)
            return L(pa, pb, u)
    return np.asarray(keys[-1][1], float)

def ysurf(x, z):
    return float(K.base_y(x, z) + K.relief(x, z))

def unit(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)

# ------------------------------------------------------------------ timeline
STRIP_C = (6.8, float(K.bed_y(6.8, 2.)) + K.NAIL_T / 2)     # axis the cut strip is rolled about
SEAM_Y = float(K.bed_y(K.SEAM, 0.)) + K.NAIL_T / 2
A_EL = unit((.25, .42, .87)); A_SP = unit((0, .03, 1)); A_HE = unit((.30, .38, .87)); A_AP = unit((.22, .50, .84))
D_A = unit((-.62, .60, .50)); D_B = unit((.62, .60, .50))
P_A = np.array((-9.5, ysurf(-9.5, -34), -34.)); P_B = np.array((9.5, ysurf(9.5, -34), -34.))

def tl(f):
    t = {}
    # hook: an elevator eases the swollen fold aside
    t['hook_press'] = ramp(f, 10, 18) * (1 - ramp(f, 44, 58)) if f < 84 else 0.
    # section: the buried edge presses in with each step
    pulse = .5 - .5 * math.cos(math.tau * (f - 96) / 30) if 96 <= f < 186 else 0.
    t['pulse'] = pulse
    # S1 anaesthesia 180-292
    t['wheal1'] = ramp(f, 210, 238); t['wheal2'] = ramp(f, 268, 282)
    t['plunger'] = 12 * ramp(f, 208, 236) + 12 * ramp(f, 266, 280)
    # S2 the edge is freed 292-405
    t['cuticle'] = ramp(f, 308, 330) * (1 - .5 * ramp(f, 520, 560))
    t['el_z'] = float(path(f, [(342, 7.0), (385, -5.0)], smooth=False))
    t['lift'] = ramp(f, 342, 350)            # how far the strip is raised behind the elevator tip
    # S3 the plate is split 405-540
    t['sp_z'] = float(path(f, [(405, 34.), (420, 9.2), (440, 2.5), (454, 2.5), (472, -3.5), (486, -3.5), (504, -8.0), (518, -8.0), (538, 40.)]))
    t['sp_open'] = 13 * (1 - ramp(f, 441, 445) + ramp(f, 449, 455) - ramp(f, 473, 477) + ramp(f, 481, 487) - ramp(f, 505, 509) + .5 * ramp(f, 516, 522))
    t['bite'] = max(ramp(f, 441, 445) * (1 - ramp(f, 449, 455)), ramp(f, 473, 477) * (1 - ramp(f, 481, 487)), ramp(f, 505, 509) * (1 - ramp(f, 516, 522)))
    t['cutblood'] = .35 * ramp(f, 446, 470) + .35 * ramp(f, 478, 502) + .30 * ramp(f, 510, 536)
    t['cut_z'] = float(path(f, [(441, 9.5), (445, 1.6), (473, 1.6), (477, -4.4), (505, -4.4), (509, K.Z_ROOT - .5)], smooth=False))   # the split runs a little ahead of the blade
    t['tentcut'] = ramp(f, 488, 502) * (1 - ramp(f, 518, 530))
    # S4 the strip is rolled out 540-660
    t['he_open'] = 16 * (1 - ramp(f, 566, 576))
    rock = path(f, [(578, 0.), (590, -30.), (598, -12.), (612, -46.), (640, -60.)])
    t['rock'] = math.radians(float(rock))
    t['pull'] = float(sstep(608, 644, f)) ** 1.5
    t['press'] = max(t['hook_press'], .7 * ramp(f, 342, 352) * (1 - ramp(f, 390, 402)), ramp(f, 578, 590) * (1 - ramp(f, 622, 640)))
    t['blood'] = ramp(f, 600, 650)
    t['ooze'] = .45 * ramp(f, 352, 400) + .35 * ramp(f, 446, 515) + .2 * ramp(f, 600, 640)
    t['settle'] = ramp(f, 636, 700)
    # S5 phenol 660-780
    t['tent'] = ramp(f, 688, 702) * (1 - ramp(f, 764, 778))
    t['ap_z'] = float(path(f, [(682, 5.), (700, -5.5), (712, -8.), (722, -5.5), (734, -8.), (744, -5.5), (756, -8.), (764, -6.)]))
    t['phenol'] = (ramp(f, 704, 714) + ramp(f, 726, 736) + ramp(f, 748, 758)) / 3
    return t



def landmark(name):
    """Field coordinates (mm) of a named place on the toe, for labels."""
    if name == 'tip': return (K.NAIL_EDGE - .35, float(K.bed_y(K.NAIL_EDGE - .35, K.ZS)) + .3, K.ZS)     # the buried edge in the section
    if name == 'fold': return (10.6, ysurf(10.6, -1.5), -1.5)                                           # the swollen nail fold
    if name == 'root': return (5.4, ysurf(5.4, -7.6) + .2, -7.6)                                        # under the proximal fold
    if name == 'site': return (6.8, float(K.bed_y(6.8, K.ZS)), K.ZS)                                    # where the strip was
    raise KeyError(name)

# Contact events, on the same master clock as tl(): two injections, the elevator,
# the splitter's continuous pass, extraction, and three irregular cotton dabs.
SOUND_EVENTS = [(208,236,'wet'), (266,280,'wet'), (342,385,'slice'),
                (441,518,'fibres'), (608,644,'wet'),
                (700,712,'dab'), (734,744,'dab'), (756,764,'dab')]
