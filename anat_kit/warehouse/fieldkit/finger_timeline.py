"""The fishhook push-through as procedures a plan can place, on a clock of its own (frames 0-899), the way timeline.py holds the ingrown-toenail master's.

No Blender import. `tl(f)` gives everything that changes on frame f: the hook's turn about the centre of its bend (finger.HOOK), the blood at the two wounds, the
needle, the cutters, the cotton. A plan places a procedure in a step of any length; fstate.FieldState maps the step onto its window.
"""
import math
import numpy as np
from . import finger as F
from .geo import sstep
from .timeline import ramp, path, L, unit

MASTER_WINDOWS = dict(hook_view=(0, 84), barb_lodged=(84, 196), inject=(196, 296), push_through=(296, 468), cut_barb=(468, 586), back_out=(586, 700), clean=(700, 790), after=(790, 900))
LANDMARKS = ('barb', 'entry', 'exit', 'wound')
SOUND = dict(hook_view=('wet',), barb_lodged=('wet',), inject=('wet',), push_through=('wet', 'rush'), cut_barb=('wet', 'rush'), back_out=('wet', 'rush'), clean=('wet',), after=('wet',))
JOLTS = (392, 550)                  # the point breaks through; the cutters snap
T_PIERCE, T_CUT = 392, 550
SITES = ((-8.0, F.Y_HOOK), (6.4, F.Y_HOOK))     # z, y of the two anaesthetic wheals flanking the hook
D_NEEDLE = unit((.85, .42, .30))    # from the skin toward the syringe


def phi(f):
    """Turn of the hook about its bend, degrees: a tremor while it sits, tugs against the barb, the push (slow tenting, a pop, the barb clearing), held for the cutters, then the whole way back."""
    k = F.TIP_OUT
    if f < 84: return 1.1 * math.sin(f * .21)
    if f < 196: return 2.4 * (.5 - .5 * math.cos(math.tau * (f - 96) / 34)) * ramp(f, 90, 104) * (1 - ramp(f, 186, 196))      # the hook is tugged: the barb drags on the tissue
    if f < 296: return 0.
    if f < 468: return float(path(f, [(296, 0.), (322, 5.), (366, k - 3.), (T_PIERCE - 10, k - 1.6), (T_PIERCE - 3, k - 1.2), (T_PIERCE + 4, k + 7.), (416, F.PUSH_PHI - 6.), (440, F.PUSH_PHI), (462, F.CUT_PHI)]))
    if f < 586: return F.CUT_PHI + .5 * math.sin(f * .4) * ramp(f, 480, 500) * (1 - ramp(f, 536, 552))
    if f < 692: return float(path(f, [(586, F.CUT_PHI), (598, F.CUT_PHI - 8.), (692, F.OUT_PHI)]))
    return F.OUT_PHI

def lift_away(f):
    """After the cut end has cleared the wound the hook is lifted off (mm along +X and +Y)."""
    return float(ramp(f, 700, 730)) * 420.

_SLITS = {}
def slits(f):
    """z-extent of the entry and exit wounds so far: the wire has slid along both (finger.crossings), and the tissue stays opened."""
    if f not in _SLITS:
        zi, zo = [], []
        for g in range(0, int(f) + 1, 4):
            ph = phi(g); cut = g >= T_CUT
            a, b = F.crossings(ph, F.ALPHA_CUT if cut else F.ALPHA_TIP)
            if a is not None: zi.append(a)
            if b is not None: zo.append(b)
        zi = zi or [F.crossings(0.)[0]]
        _SLITS[f] = ((min(zi), max(zi)), (min(zo), max(zo)) if zo else None)
    return _SLITS[f]

def tl(f):
    t = {}
    t['phi'] = phi(f); t['away'] = lift_away(f)
    t['cut'] = float(f >= T_CUT)
    t['pulse'] = .5 - .5 * math.cos(math.tau * (f - 96) / 34) if 96 <= f < 196 else 0.
    # S1 anaesthesia 196-296: two needle sticks, a wheal at each
    t['wheal1'] = ramp(f, 226, 252); t['wheal2'] = ramp(f, 276, 290)
    t['plunger'] = 12 * ramp(f, 224, 250) + 12 * ramp(f, 274, 288)
    t['wheal_keep'] = 1 - ramp(f, 640, 780)
    # S2 the point is driven through: blood at the entry from the first lever, at the exit from the pop
    t['bl_in'] = .40 * ramp(f, 330, 380) + .30 * ramp(f, 400, 470) + .30 * ramp(f, 596, 690) + .15 * ramp(f, 690, 706)
    t['bl_out'] = ramp(f, T_PIERCE, T_PIERCE + 14) * .95 + .05 * ramp(f, 596, 690)
    t['drip'] = ramp(f, 408, 600) * .5 + .5 * ramp(f, 596, 700)
    t['clean'] = ramp(f, 722, 790)           # how much of the blood the cotton has taken up
    # S3 cutters 468-586
    t['cut_open'] = 15 * ramp(f, 480, 500) * (1 - ramp(f, 538, 550))
    t['cut_in'] = float(ramp(f, 440, 478))
    t['cut_out'] = float(ramp(f, 586, 614))
    t['fall'] = max(0., f - T_CUT) / 30.
    # S5 cotton 700-790
    t['ap_z'] = float(path(f, [(722, 5.5), (738, -7.), (754, 5.), (770, -7.), (786, 3.)]))
    t['ap_in'] = 1 - ramp(f, 690, 712) + ramp(f, 776, 790)
    return t

def landmark(name):
    """Field coordinates (mm) of a named place on the finger, for labels."""
    if name == 'barb': p = F.HOOK.barb_apex(0)
    elif name == 'entry': p = F.HOOK.at(np.array([0., -F.R]), 0) * [1, 1, 1]; p = np.array([float(F.skin_x(-5.5)), 0, -5.5])
    elif name == 'exit': p = np.array([float(F.skin_x(2.3)), 0, 2.3])
    elif name == 'wound': p = np.array([float(F.skin_x(-1.5)) + .2, 0, -1.5])
    else: raise KeyError(name)
    return tuple(float(v) for v in p)


# What is on screen, on the clock's frames: one definition for the renderer (finger_operate) and the composer's caption check (fstate.visibility_misses).
def syringe_in(f): return 180 <= f < 312      # from the start of the dissolve into the field until the needle has left the frame
def cutter_in(f): return 440 <= f < 626       # poised before the cut step opens, holding the stub until the hook is moving
def hook_in(f): return f < 736                # the wire, until it has been lifted clear
def cotton_in(f): return 690 <= f < 790
def barb_on(f): return f < T_CUT

# Per procedure: (what the caption names, predicate on the clock, strict: already on screen when the caption appears, share of the caption's frames it must be on screen)
SHOWN = dict(hook_view=[('hook', hook_in, True, .8)], barb_lodged=[('hook', hook_in, True, .8)], inject=[('syringe', syringe_in, True, .8)],
             push_through=[('hook', hook_in, True, .8)], cut_barb=[('cutter', cutter_in, True, .8), ('barb', barb_on, False, .5)], back_out=[('hook', hook_in, True, .8)],
             clean=[('cotton', cotton_in, True, .8)], after=[])
CAPTION_LEADS_DISSOLVE = True       # a caption changes when the picture starts to dissolve into the next view, not after it
# A label may show only once its landmark exists: the clock frame of the event that makes it true.
EVENTS = dict(barb=0, entry=330, exit=T_PIERCE + 16, wound=712)

# Needle contact, breakthrough, cutters closing, withdrawal, cotton contact.
SOUND_EVENTS = [(224,250,'wet'), (274,288,'wet'), (T_PIERCE,T_PIERCE+9,'pop'),
                (T_CUT,T_CUT+7,'tick'), (598,690,'wet'), (722,738,'dab'), (754,770,'dab')]
