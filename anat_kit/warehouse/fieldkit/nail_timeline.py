"""The subungual-hematoma film as procedures a plan can place, on a clock of its own (frames 0-899), the way finger_timeline.py holds the fishhook's.

No Blender import. `tl(f)` gives everything that changes on frame f: the throb and the fill of the trapped blood (as it shows through the nail and as a lens under the plate
in the lengthwise section), the heated wire's path and glow, the scorch and the charred track, the hole, the spurt and the pool that wells out a little at a time, the
bruise draining, the cotton. A plan places a procedure in a step of any length; fstate.FieldState maps the step onto its window.
"""
import math
from . import nailbed as B
from .timeline import ramp, path, unit

MASTER_WINDOWS = dict(bruise_view=(0, 84), throb=(84, 180), press_in=(180, 292), heat_up=(292, 392), burn=(392, 484), spurt=(484, 568), drain=(568, 668), clean=(668, 752), after=(752, 900))
LANDMARKS = ('bruise', 'hole', 'edge', 'lens')
SOUND = dict(bruise_view=('wet',), throb=('wet',), press_in=('wet',), heat_up=('fizz',), burn=('fizz',), spurt=('wet', 'rush'), drain=('wet',), clean=('wet',), after=('wet',))
JOLTS = (484,)                       # the wire goes through: the hand gives
T_ENTER, T_TOUCH, T_PIERCE, T_OUT = 262, 406, 484, 524
D_SPRAY = ((0, 9, 1.), (27, 4, .62), (54, 3, .45))      # (frames after the break-through, drops, strength): a first small spurt and two weaker beats of the pulse
D_CAUT = unit((.55, .75, -.3))
# Sound only for what is on screen, in clock frames (first, last, cue): the heartbeat with the throb until the pressure is let out, a sizzle where the hot wire touches the plate, a tick of
# the metal, a snap as it goes through, blood welling three times (irregularly), three dabs of cotton. Nothing in between.
SOUND_EVENTS = [(0, T_PIERCE + 40, 'heart'), (T_TOUCH + 1, T_TOUCH + 25, 'sizzle'), (T_TOUCH + 1, T_TOUCH + 7, 'tick'), (T_TOUCH + 46, T_TOUCH + 64, 'sizzle'), (T_PIERCE, T_PIERCE + 9, 'pop'),
                (T_PIERCE + 8, T_PIERCE + 34, 'weld'), (T_PIERCE + 50, T_PIERCE + 68, 'weld'), (T_PIERCE + 79, T_PIERCE + 97, 'weld'), (670, 682, 'dab'), (694, 706, 'dab'), (736, 748, 'dab')]       # the cotton comes in from the radial side, steeper than the wire


PULSE_PERIOD, PULSE_PHASE = 45, 6        # frames: the throb is the heartbeat recording's 40 a minute, slow (the sound is aligned to it, audio.heart_offset)


def pulse(f):
    """Beat of the trapped blood, slowly, the way the finger throbs."""
    return .5 - .5 * math.cos(math.tau * (f - PULSE_PHASE) / PULSE_PERIOD)


def pen_dist(f):
    """mm from the hole along the wire's axis: it slides in beside the nail, settles, comes down slowly, sinks through the plate and is drawn out."""
    return float(path(f, [(T_ENTER, 6.5), (292, 2.6), (340, 1.8), (T_TOUCH, .25), (T_TOUCH + 8, 0.), (448, -.20), (T_PIERCE - 8, -.50), (T_PIERCE + 8, -1.15), (T_PIERCE + 16, -1.15), (T_OUT, 28.)]))


def drain(f): return ramp(f, T_PIERCE + 8, 640)


def welling(f):
    """How many of the pulse's beats have pushed blood out of the hole so far (0-6): the pool grows a little at a time."""
    return sum(ramp(f, T_PIERCE + 27 * k, T_PIERCE + 27 * k + 14) for k in range(6))


def tl(f):
    t = {}
    p = pulse(f); d = drain(f); k = ramp(f, T_PIERCE, T_PIERCE + 20); late = ramp(f, 752, 900)
    t['pulse'] = p
    t['pen'] = pen_dist(f)
    t['heat'] = (.62 + .38 * ramp(f, T_ENTER, T_ENTER + 80)) * (1 - .8 * ramp(f, T_PIERCE + 4, T_OUT)) * (1 + .22 * math.sin(f * 1.9) * ramp(f, T_TOUCH - 20, T_TOUCH)) if T_ENTER <= f < T_OUT else 0.
    t['tremor'] = .06 * math.sin(f * .53) + .04 * math.sin(f * 1.37)
    t['scorch'] = ramp(f, T_TOUCH + 2, T_PIERCE - 4)
    t['burnd'] = B.PT * ramp(f, T_TOUCH + 8, T_PIERCE - 6)
    t['hole'] = float(f >= T_PIERCE)
    t['specks'] = ramp(f, T_PIERCE + 4, T_PIERCE + 50)
    # blood under the plate: it fills the nail from the proximal side as the pressure builds, throbs, and drains away to a stain
    t['bfront'] = (.98 + .22 * ramp(f, 0, 330)) * (1 - .68 * d) * (1 - .30 * late)
    t['bruise'] = (.72 + .18 * k + (.28 - .18 * k) * p) * (1 - .55 * d) * (1 - .35 * late)
    t['lens'] = (.65 + .35 * p * (1 - k)) * (1 - .88 * ramp(f, T_PIERCE + 4, T_PIERCE + 60))
    t['red'] = (.24 + .26 * p) * (1 - .8 * d) * (1 - .35 * ramp(f, 668, 760)) * (1 - .5 * late)        # the skin round the nail, reddened by the pressure
    # what wells out of the hole, a little at a time
    t['clean'] = ramp(f, 700, 746)
    rx = ramp(f, T_PIERCE, T_PIERCE + 7) * (.30 + .20 * welling(f)) if f >= T_PIERCE else 0.
    t['pool_rx'] = rx * (1 + .05 * p * (1 - t['clean'])) * (1 - .80 * t['clean']) * (1 - .25 * late)
    t['spill'] = ramp(welling(f), 2.5, 6.) * (1 - t['clean'])      # the pool outgrows its bead and runs a little toward the fingertip
    t['pool_h'] = (.30 - .10 * ramp(f, 560, 700)) * (1 - .55 * t['clean']) if f >= T_PIERCE else 0.
    t['spurt'] = f - T_PIERCE if T_PIERCE <= f < T_PIERCE + 96 else None
    # cotton 668-752
    t['ap_x'] = float(path(f, [(630, -1.0), (668, -1.0), (680, -3.6), (694, 3.6), (708, -3.6), (722, 3.8), (736, -2.4), (748, 3.)]))
    t['ap_z'] = float(path(f, [(680, -1.8), (708, -1.0), (736, 0.), (752, -.8)]))
    t['ap_in'] = float(path(f, [(630, 1.), (664, .05), (688, 0.)])) if f < 688 else ramp(f, 756, 812)      # in the picture and above the plate by the time the caption names it
    return t


def landmark(name):
    return tuple(float(v) for v in B.landmark_point(name))


# What is on screen, on the clock's frames: one definition for the renderer (nail_operate) and the composer's caption check (fstate.visibility_misses).
def pen_in(f): return T_ENTER <= f < T_OUT
def hot_tip(f): return pen_in(f) and tl(f)['heat'] > .45
def scorching(f): return T_TOUCH + 2 <= f < T_PIERCE
def blood_out(f): return f >= T_PIERCE
def bruise_on(f): return tl(f)['bruise'] > .3
def trapped(f): return tl(f)['lens'] > .5
def throbbing(f): return f < T_PIERCE
def cotton_in(f): return 630 <= f < 816
def hole_open(f): return f >= T_PIERCE + 8

# Per procedure: (what the caption names, predicate on the clock, strict: already on screen when the caption appears, share of the caption's frames it must be on screen)
SHOWN = dict(bruise_view=[('bruise', bruise_on, True, .9)], throb=[('bruise', bruise_on, True, .9), ('throb', throbbing, True, .9)], press_in=[('blood under the plate', trapped, True, .9)],
             heat_up=[('wire', pen_in, True, .9), ('heated tip', hot_tip, True, .9)], burn=[('wire', pen_in, True, .9), ('scorched spot', scorching, True, 1.)],
             spurt=[('blood', blood_out, True, .9)], drain=[('blood', blood_out, True, .9), ('bruise', bruise_on, True, .9)],
             clean=[('cotton', cotton_in, True, .8)], after=[('hole', hole_open, True, .9)])
CAPTION_LEADS_DISSOLVE = True        # a caption changes when the picture starts to dissolve into the next view, not after it
# A label may show only once its landmark exists: the clock frame of the event that makes it true.
EVENTS = dict(bruise=0, edge=0, lens=0, hole=T_PIERCE + 8)


def visible(name, f, mode):
    """Visibility/state used by both the renderer and the caption gate."""
    if name == 'cotton': return cotton_in(f) and mode in ('ext','surg')
    if name == 'hole': return tl(f)['hole'] > 0
    if name == 'scorched spot': return pen_in(f) and tl(f)['scorch'] > 0
    predicates = {'wire':pen_in, 'heated tip':hot_tip, 'bruise':bruise_on,
                  'blood under the plate':trapped, 'throb':throbbing,
                  'blood':blood_out, 'hole':hole_open}
    return predicates[name](f)


def visible_point(name, f, mode):
    """World point of a named item, using the renderer's poses (millimetres)."""
    import numpy as np
    from . import finger as F
    t = tl(f); section = mode not in ('ext','surg')
    if name in ('wire','heated tip'):
        return B.tip_s(t['pen'],t['lens']) if section else B.tip(t['pen'])
    if name == 'cotton':
        x,z=t['ap_x'],t['ap_z']
        return np.array([x,float(F.nail_top(max(-4.8,min(4.8,x)),z))+.55,z]) + D_CAUT*95*t['ap_in']
    if name in ('hole','scorched spot','blood'):
        p=B.HOLE_S.copy() if section else B.HOLE.copy()
        if section: p[1]=B.plate_top(t['lens'])
        return p
    return B.landmark_point('lens' if name=='blood under the plate' else 'bruise')
