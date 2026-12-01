"""The carpal-tunnel release as procedures a plan can place, on a clock of its own (frames 0-899), the way nail_timeline.py holds the hematoma's.

No Blender import. `tl(f)` gives everything that changes on frame f: the blade's tip along the ligament and the opening between the cut edges (open view), the nerve's pinch and
colour, blood at the cut edges, then the wrist cut across the canal (section view): the contents swelling and pressing the nerve against the roof, the blade, the roof parted and
the canal widening. Each of the nine procedures changes something on screen for all of its frames: the chain is cut -> what is under it -> the nerve -> why it hurts -> release.
"""
import math
from . import palm as P
from .timeline import ramp, path, unit

MASTER_WINDOWS = dict(cut_start=(0, 120), ends_part=(120, 240), nerve_bare=(240, 360), squeeze=(360, 510), tunnel_widen=(510, 660), relax=(660, 900))
LANDMARKS = ('nerve', 'ligament')
SOUND = dict(cut_start=('wet',), ends_part=('wet',), nerve_bare=('wet',), squeeze=('wet',), tunnel_widen=('wet',), relax=('wet',))
JOLTS = ()
PULSE_PERIOD, PULSE_PHASE = 45, 6        # frames: the nerve's own pulse is the heartbeat recording's 40 a minute (audio.heart_offset aligns the sound to it)
T_OUT = 300                              # the blade has reached the distal end and is drawn out between this frame and T_OUT + 30
T_BLADE2 = (500, 604)                    # the blade in the section view: glides in from beside the wrist, cuts the roof, is drawn out
# Sound only for what is on screen, in clock frames (first, last, cue): the blade drawing on the ligament, the fibres letting go as the edges part, the throb of the pressed nerve.
SOUND_EVENTS = [(8, 56, 'slice'), (84, 128, 'fibres'), (140, 176, 'slice'), (262, 304, 'fibres'), (372, 500, 'heart'), (520, 556, 'slice'), (690, 738, 'fibres')]


def pulse(f):
    return .5 - .5 * math.cos(math.tau * (f - PULSE_PHASE) / PULSE_PERIOD)


def tip_z(f): return float(path(f, [(0, 8.2), (120, 2.0), (240, -8.0), (T_OUT, -16.8)]))
def gap_open(f): return float(path(f, [(0, .16), (50, .36), (120, .85), (240, 2.2), (330, 3.5), (420, 4.2), (800, 4.9)]))
def squeeze_s(f): return float(path(f, [(360, .12), (400, .25), (480, 1.0), (545, 1.0), (660, .45)]))
def gap_s(f): return float(path(f, [(540, 0.), (556, .06), (590, .7), (625, 2.4), (660, 4.0)]))
def rise_s(f): return float(path(f, [(570, 0.), (660, 1.3)]))


def tl(f):
    t = {}
    t['pulse'] = pulse(f)
    t['tip_z'] = tip_z(f) if f < T_OUT + 30 else -17.5
    t['gap'] = gap_open(f)
    t['blade'] = 1. if f < T_OUT + 30 else 0.
    t['lift'] = ramp(f, T_OUT, T_OUT + 30)                                  # the blade drawn up and out
    t['press'] = 1. + .12 * t['pulse'] * (f >= 186)
    # the nerve in the open view: pinched flat under the ligament, pale where it was held; the pressure drops and it fills out and pinks up in the last step
    sq = 1.0 if f < 660 else float(path(f, [(660, .55), (900, 0.)]))
    t['squeeze'] = sq
    t['pallor'] = sq                                                         # 1: blanched yellow-white where pressed; 0: the colour of a nerve with blood in it
    t['bloodamt'] = .5 + .5 * ramp(f, 0, 120)
    # section view
    t['s_squeeze'] = squeeze_s(f)
    t['s_gap'] = gap_s(f)
    t['s_rise'] = rise_s(f)
    t['s_round'] = ramp(f, 575, 655)
    t['s_glide'] = (math.sin(math.tau * (f - 360) / 80.) * .5 + .5) * (360 <= f < 470) * .55             # the nine tendons slide a little with the fingers
    t['s_hl'] = 0.
    t['blade2'] = 1. if T_BLADE2[0] <= f < T_BLADE2[1] else 0.
    t['b2_down'] = ramp(f, 520, 556) * (1 - ramp(f, 586, 604))
    t['hole'] = ramp(f, 540, 560)
    return t


def landmark(name):
    if name == 'nerve': return (P.NERVE_X + .4, -7.0, -1.5)
    if name == 'ligament': return (-6.5, float(P.tcl_y(-6.5)) - .9, P.ZC)
    raise KeyError(name)


# What is on screen, on the clock's frames: one definition for the renderer (palm_operate) and the composer's caption check (fstate.visibility_misses).
def blade_on(f): return f < T_OUT + 20
def parted(f): return gap_open(f) > .3
def nerve_on(f): return f >= 170
def ligament_on(f): return True

SHOWN = dict(cut_start=[('blade', blade_on, True, .9)], ends_part=[('parted ends', parted, True, .9)], nerve_bare=[('nerve', nerve_on, False, .6)],
             squeeze=[('pressed nerve', nerve_on, True, .9)], tunnel_widen=[('roof', ligament_on, True, .9)], relax=[('nerve', nerve_on, True, .9)])
CAPTION_LEADS_DISSOLVE = True
EVENTS = dict(nerve=170, ligament=0)
