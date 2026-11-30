"""The subungual-hematoma film as procedures a plan can place, on a clock of its own (frames 0-899), the way finger_timeline.py holds the fishhook's.

No Blender import. `tl(f)` gives everything that changes on frame f: the throb of the trapped blood, the heated needle's path and glow, the scorch, the hole, the
spurt, the pool, the drain of the bruise and the cotton. A plan places a procedure in a step of any length; fstate.FieldState maps the step onto its window.
"""
import math
import numpy as np
from . import nailbed as B
from .geo import sstep
from .timeline import ramp, path, L, unit

MASTER_WINDOWS = dict(bruise_view=(0, 84), throb=(84, 196), heat_up=(196, 300), burn=(300, 392), spurt=(392, 480), drain=(480, 590), clean=(590, 700), after=(700, 900))
LANDMARKS = ('bruise', 'hole', 'edge')
SOUND = dict(bruise_view=('wet',), throb=('wet',), heat_up=('fizz',), burn=('fizz',), spurt=('wet', 'rush'), drain=('wet',), clean=('wet',), after=('wet',))
JOLTS = (392,)                       # the needle goes through: the hand gives
T_ENTER, T_TOUCH, T_PIERCE, T_OUT = 120, 316, 392, 440
D_SPRAY = ((0, 14, 1.), (30, 6, .62), (58, 4, .42))      # (frames after the break-through, drops, strength): the first spurt and two weaker beats of the pulse
D_CAUT = unit((.55, .75, -.3))       # the cotton comes in from the radial side, steeper than the pen
SEED = 11


def pulse(f):
    """Beat of the trapped blood: about 1.1 per second, the way the finger throbs."""
    return .5 - .5 * math.cos(math.tau * (f - 6) / 27.)


def pen_dist(f):
    """mm from the hole along the pen's axis: it slides in beside the nail, settles, comes down slowly, sinks through the plate and is drawn out."""
    return float(path(f, [(T_ENTER, 14.), (150, 5.), (196, 3.6), (250, 3.0), (T_TOUCH, .25), (T_TOUCH + 8, 0.), (356, -.45), (T_PIERCE - 8, -.55), (T_PIERCE + 8, -1.1), (T_PIERCE + 16, -1.1), (T_OUT, 28.)]))


def tl(f):
    t = {}
    p = pulse(f)
    t['pulse'] = p
    t['pen'] = pen_dist(f)
    t['heat'] = (.62 + .38 * ramp(f, 172, 244)) * (1 - .8 * ramp(f, T_PIERCE + 4, T_OUT)) * (1 + .22 * math.sin(f * 1.9) * ramp(f, T_TOUCH - 20, T_TOUCH)) if T_ENTER <= f < T_OUT else 0.
    t['tremor'] = .06 * math.sin(f * .53) + .04 * math.sin(f * 1.37)
    t['scorch'] = ramp(f, T_TOUCH + 2, T_PIERCE - 4)
    t['hole'] = float(f >= T_PIERCE)
    # blood under the plate: it throbs until the needle is through, then drains away to a stain
    drain = ramp(f, T_PIERCE + 8, 560)
    k = ramp(f, T_PIERCE, T_PIERCE + 20); t['bruise'] = (.62 + .18 * k + (.38 - .18 * k) * p) * (1 - .62 * drain)
    t['red'] = (.24 + .26 * p) * (1 - .8 * drain) * (1 - .35 * ramp(f, 590, 700))        # the skin around the nail, reddened by the pressure
    # what wells out of the hole
    t['clean'] = ramp(f, 626, 690)
    rx = ramp(f, T_PIERCE, T_PIERCE + 7) * (.40 + .50 * ramp(f, T_PIERCE, T_PIERCE + 16) + .85 * ramp(f, T_PIERCE + 16, 580)) if f >= T_PIERCE else 0.
    t['pool_rx'] = rx * (1 + .14 * p * (1 - t["clean"])) * (1 - .82 * t['clean'])
    t['pool_h'] = ((.62 - .12 * ramp(f, 410, 520)) * (1 - .6 * t['clean'])) if f >= T_PIERCE else 0.
    t['spurt'] = f - T_PIERCE if T_PIERCE <= f < T_PIERCE + 96 else None
    # cotton 590-700
    t['ap_x'] = float(path(f, [(560, -1.2), (600, -1.2), (612, -4.2), (626, 3.6), (640, -3.6), (654, 3.8), (668, -2.4), (682, 3.)]))
    t['ap_z'] = float(path(f, [(612, -3.2), (640, -1.6), (668, -.4), (690, -1.4)]))
    t['ap_in'] = float(path(f, [(560, 1.), (588, .05), (612, 0.)])) if f < 612 else ramp(f, 686, 702)      # in the picture and above the plate by the time the caption names it
    return t


def landmark(name):
    return tuple(float(v) for v in B.landmark_point(name))


# What is on screen, on the clock's frames: one definition for the renderer (nail_operate) and the composer's caption check (fstate.visibility_misses).
def pen_in(f): return T_ENTER <= f < T_OUT
def hot_tip(f): return pen_in(f) and tl(f)['heat'] > .45
def scorching(f): return T_TOUCH + 2 <= f < T_PIERCE
def blood_out(f): return f >= T_PIERCE
def bruise_on(f): return tl(f)['bruise'] > .3
def throbbing(f): return f < T_PIERCE
def cotton_in(f): return 560 <= f < 704
def hole_open(f): return f >= T_PIERCE + 8

# Per procedure: (what the caption names, predicate on the clock, strict: already on screen when the caption appears, share of the caption's frames it must be on screen)
SHOWN = dict(bruise_view=[('bruise', bruise_on, True, .9)], throb=[('bruise', bruise_on, True, .9), ('throb', throbbing, True, .9)],
             heat_up=[('pen', pen_in, True, .9), ('heated tip', hot_tip, True, .9)], burn=[('pen', pen_in, True, .9), ('scorched spot', scorching, False, .6)],
             spurt=[('blood', blood_out, True, .9)], drain=[('blood', blood_out, True, .9), ('bruise', bruise_on, True, .9)],
             clean=[('cotton', cotton_in, True, .8)], after=[('hole', hole_open, True, .9)])
CAPTION_LEADS_DISSOLVE = True        # a caption changes when the picture starts to dissolve into the next view, not after it
# A label may show only once its landmark exists: the clock frame of the event that makes it true.
EVENTS = dict(bruise=0, edge=0, hole=T_PIERCE + 8)
