"""The carpal-tunnel release on the whole hand as procedures a plan can place, on a 2-minute clock of its own (frames 0-3599), the way palm_timeline.py holds the 30 s field's.

No Blender import. `tl(f)` gives everything that changes on clock frame f: the section's reveal (the forearm removed at the cut across the wrist), the wound's state
(wrist.depth), the nerve, the canal in section, the numb-pad tint on the whole hand, and the pose of every instrument (scalpel, syringe, retractors, needle holder).
A plan whose steps run exactly these windows plays them at their own pace; a step of another length stretches its window (fstate.FieldState).

The order is the operation's: the hook (the blade already in the palm), why (the canal in section, the nerve pressed, the numb fingers on the whole hand), the local
anaesthetic, the skin incision, the fat held apart, the palmar fascia divided, the ligament bared and divided fibre by fibre, its ends parting, the nerve rounding out, the
whole hand with its open wound, the canal in section widening, the skin sutured, the closed wound on the whole hand.
"""
import math
from . import palm as P
from . import wrist as W
from .timeline import ramp, path

MASTER_FRAMES = 3600
RENDER_CHUNK = 30          # a 50-plate session also lost f3436-3449; keep sessions below that observed 36-plate failure and still scan/repair every plate
MASTER_WINDOWS = dict(hook=(0, 180), anatomy=(180, 360), squeeze=(360, 570), numb=(570, 810), inject=(810, 1050), incise=(1050, 1320), fat=(1320, 1560),
                      fascia=(1560, 1770), ligament=(1770, 1950), release=(1950, 2310), ends_part=(2310, 2490), nerve_round=(2490, 2730), overview=(2730, 2910),
                      widen=(2910, 3150), suture=(3150, 3420), closed=(3420, 3600))
LANDMARKS = ('nerve_sect', 'ligament', 'nerve')
SOUND = {k: ('wet',) for k in MASTER_WINDOWS}
JOLTS = ()
PULSE_PERIOD, PULSE_PHASE = 45, 6          # the pressed nerve's throb: the heartbeat recording's 40 a minute (audio.heart_offset aligns the sound to it)
CAPTION_LEADS_DISSOLVE = False
LOOP_CAPTION_AT_END = True
SECTION_WINDOWS = ((180, 570), (2910, 3150))      # fully revealed cutaway shots; the plan's preceding opaque wipes contain their incoming plates
SUTURE_T = (3172, 3206, 3243, 3275, 3316, 3346)                 # each suture's needle pass begins (irregular: a hand, not a metronome)
SUTURE_LEN = 26
# Sound only for what is on screen, clock frames (first, last, cue): the blade in the skin, the needle's prick and the fluid going in, the skin cut, the retractors' wet
# pull, the fascia cut, the fibres of the ligament letting go bite by bite, the ends springing apart, the nerve's throb in the section, the needle through the skin.
SOUND_EVENTS = [(0, 44, 'slice'), (382, 560, 'heart'), (884, 894, 'tick'), (902, 980, 'wet'), (1108, 1176, 'slice'), (1196, 1262, 'slice'),
                (1362, 1404, 'wet'), (1614, 1690, 'slice'), (2004, 2040, 'fibres'), (2078, 2118, 'fibres'), (2150, 2176, 'fibres'), (2212, 2256, 'fibres'),
                (2326, 2376, 'fibres'), (2930, 2968, 'fibres'), (3176, 3184, 'tick'), (3247, 3255, 'tick'), (3320, 3328, 'tick')]


def camera_dist(height):
    """Camera to aim, mm: the master's 320 for the close views; backed off for the wide ones, so the whole hand is seen through a 70 mm-ish lens and not a wide angle."""
    return max(320., 1.9 * height)


def pulse(f):
    return .5 - .5 * math.cos(math.tau * (f - PULSE_PHASE) / PULSE_PERIOD)


def reveal(f):
    return float(any(a <= f < b for a, b in SECTION_WINDOWS))


# --- the open wound -------------------------------------------------------------------------------------------------
def cut_z(f):
    if f < 900: return float(path(f, [(-30, 4.0), (0, 3.0), (180, -4.0)]))      # the hook: the blade already a centimetre into its cut (a flash-forward), still drawing
    if f < 1090: return P.Z_INC + 2
    return float(path(f, [(1100, P.Z_INC + .6), (1268, -P.Z_INC - .8)]))


def open_(f):
    if f < 180: return .07 + .02 * ramp(f, 0, 180)
    if f < 1090: return 0.
    return float(path(f, [(1090, .06), (1270, .085), (1318, .10), (1380, 1.0)]))


def floor_(f):
    if f < 1318: return 2.0
    return float(path(f, [(1318, 2.0), (1400, W.FAT_FLOOR), (1545, W.FASCIA), (1760, W.FASCIA), (1800, P.LIG_TOP)]))


def tip_z(f): return float(path(f, [(1966, 13.8), (2004, 12.6), (2040, 9.0), (2078, 8.2), (2118, 3.0), (2150, 1.8), (2176, -3.2), (2212, -4.2), (2256, -16.8)], smooth=True))
def lig_gap(f): return float(path(f, [(1966, .16), (2060, .30), (2260, .85), (2310, 1.2), (2400, 3.4), (2490, 3.9), (2700, 5.2), (3150, 5.4)]))


def tl(f):
    t = {}
    t['pulse'] = pulse(f)
    t['reveal'] = reveal(f)
    t['sect'] = bool(t['reveal'])
    # the wound's state (wrist.depth): the hook's slit; nothing (the section, the numb hand, the anaesthetic); the cut; the retracted wound; closure
    st = dict(cut_z=cut_z(f), open=open_(f), floor=floor_(f))
    if 1500 <= f: st['fascia'] = ramp(f, 1500, 1545) * (1 - ramp(f, 1745, 1800))
    if 1600 <= f: st.update(fcut_z=float(path(f, [(1612, 15.)  , (1696, -16.)])), fgap=float(path(f, [(1612, .05), (1700, 1.6), (1770, 3.2), (1800, 9.)])))
    if 1966 <= f: st.update(tip_z=tip_z(f), gap=lig_gap(f))
    elif 1770 <= f: st.update(tip_z=P.Z_START + 4, gap=0.)
    if 3100 <= f: st['close'] = ramp(f, 3150, 3170)
    if 3100 <= f: st['sutures'] = [min(1., max(0., (f - s0 - SUTURE_LEN + 4) / 16.)) for s0 in SUTURE_T]
    if 810 <= f < 1100: st['wheal'] = ramp(f, 902, 990) * (1 - .25 * ramp(f, 1010, 1090))
    elif f >= 1100: st['wheal'] = .75 * (1 - ramp(f, 1100, 1300))
    if f >= 1090 and f < 1100: st['open'] = 0.
    t['st'] = st
    t['bloodamt'] = 1.
    t['blanch'] = st.get('wheal', 0.)
    # the nerve in the open view: pinched and pale where the ligament held it, rounding out and pinking once released, rising a little into the gap
    sq = 1.0 if f < 2520 else float(path(f, [(2520, 1.0), (2680, .05)]))
    t['squeeze'] = sq; t['pallor'] = sq; t['rise'] = 2.2 * (1 - sq)
    t['nerve_on'] = f >= 1960       # under the ligament from its first cut, so it shows only as the cut parts over it
    # the canal in section: healthy, then the contents swell and press the nerve against the roof; after the release: the roof parted, the canal widened, the nerve round
    if f < 900:
        t['s_squeeze'] = float(path(f, [(180, .18), (360, .22), (420, .45), (520, 1.0), (570, 1.0)])); t['s_gap'] = 0.; t['s_rise'] = 0.; t['s_round'] = 0.
        t['s_glide'] = (math.sin(math.tau * (f - 200) / 80.) * .5 + .5) * (200 <= f < 350) * .55
    else:
        t['s_squeeze'] = float(path(f, [(2915, .55), (3060, 0.)])); t['s_gap'] = float(path(f, [(2915, .9), (2990, 2.6), (3080, 4.2)]))
        t['s_rise'] = float(path(f, [(2930, 0.), (3090, 1.3)])); t['s_round'] = ramp(f, 2940, 3090); t['s_glide'] = 0.
    # The supplied finger pads become subtly pale; no emissive nerve streaks.
    t['glow'] = 0.      # no light on the skin: the numb pads are shown by their colour, the caption says what they feel
    t['glow_phase'] = (f - 556) * 2.6
    t['numb'] = ramp(f, 560, 630) * (1 - ramp(f, 812, 860)) * (.88 + .12 * math.sin(f * .23))
    # --- instruments -------------------------------------------------------------------------------------------------------
    # scalpel: (on, lift 0 in place - 1 drawn 70 mm out along its axis, tip in local (x, depth under the skin line, z), which pose)
    sc = dict(on=False)
    if f < 200:
        sc = dict(on=True, lift=ramp(f, 150, 196), tip=(0., 1.9 + .25 * t['pulse'] * 0, cut_z(f) - .2), pose='skin')
    elif 1040 <= f < 1320:
        z = float(path(f, [(1090, P.Z_INC + .6), (1100, P.Z_INC + .6), (1268, -P.Z_INC - .8)])) - .2
        d = float(path(f, [(1090, .2), (1102, 2.1), (1262, 2.1), (1272, .6)]))
        sc = dict(on=True, lift=(1 - ramp(f, 1046, 1092)) + ramp(f, 1272, 1314), tip=(0., d, z), pose='skin')
    elif 1566 <= f < 1740:
        z = float(path(f, [(1604, 15.4), (1612, 15.0), (1696, -16.0)])) - .1
        d = float(path(f, [(1604, W.FASCIA - .2), (1614, W.FASCIA + .55), (1692, W.FASCIA + .55), (1700, W.FASCIA - .4)]))
        sc = dict(on=True, lift=(1 - ramp(f, 1570, 1608)) + ramp(f, 1700, 1736), tip=(float(P.xl_of(z)) - .4, d, z), pose='lig')
    elif 1920 <= f < 2310:
        z = tip_z(f)
        sc = dict(on=True, lift=(1 - ramp(f, 1924, 1964)) + ramp(f, 2262, 2304), tip=(float(P.xl_of(z)), P.LIG_TOP + 1.15, z), pose='lig')
    t['scalpel'] = sc
    # syringe: the needle in at a shallow angle at INJECT, the plunger pressed while the bleb rises
    t['syringe'] = dict(on=826 <= f < 1050, lift=(1 - ramp(f, 830, 878)) + ramp(f, 1010, 1046), depth=ramp(f, 878, 896) * 6.5 * (1 - ramp(f, 1004, 1020)), plunger=ramp(f, 902, 990) * 9.)
    # retractors: in from the sides, hook the cut edges, held while the wound is open, out before the skin is closed
    t['retract'] = dict(on=1292 <= f < 2906, lift=(1 - ramp(f, 1294, 1322)) + ramp(f, 2866, 2902))      # out as the camera leaves the whole hand, before the section: the cut face is not crossed by them
    # needle holder with a curved needle: six passes across the closed line, each tied off as the next begins
    k = sum(1 for s in SUTURE_T if f >= s) - 1
    ph = 0. if k < 0 else min(1., (f - SUTURE_T[k]) / SUTURE_LEN)
    # between two stitches the needle travels to the next one: `hop` 0-1 over the frames from the end of one pass to the start of the next
    hop = 0. if k < 0 or k + 1 >= len(SUTURE_T) else min(1., max(0., (f - SUTURE_T[k] - SUTURE_LEN) / max(1., SUTURE_T[k + 1] - SUTURE_T[k] - SUTURE_LEN)))
    t['suture'] = dict(on=3138 <= f < 3422, k=max(k, 0), phase=ph if k >= 0 else 0., hop=hop, lift=(1 - ramp(f, 3140, 3170)) + ramp(f, 3380, 3416),
                       done=[min(1., max(0., (f - s - SUTURE_LEN + 4) / 16.)) for s in SUTURE_T])      # each tied stitch drawn tight over 16 frames, not popped in
    return t


def landmark(name):
    """Hand coordinates (mm) of a named place, for labels."""
    if name == 'nerve_sect':      # the median nerve in the cut across the canal
        a, b, ny = P.nerve_oval(dict(squeeze=1., round=0., rise=0.))
        return (P.NERVE_X + W.OX, ny + W.SREF_C, W.ZC + .1)
    if name == 'ligament':        # the face of the bared ligament, a little distal of the wound's middle
        return (-4.0 + W.OX, W.SREF_C + 1.4 - P.LIG_TOP, -6.0 + W.OZ)
    if name == 'nerve':           # the nerve in the parted ligament
        return (P.NERVE_X - .6 + W.OX, W.SREF_C + 1.4 - 7.6, -4.0 + W.OZ)
    raise KeyError(name)


# What is on screen, on the clock: one definition for the renderer and the composer's caption check (fstate.visibility_misses).
def hook_blade(f): return f < 150
def section_on(f): return reveal(f) > .55
def numb_on(f): return tl(f)['numb'] > .3
def needle_in(f): return 878 <= f < 1016
def syringe_on(f): return 836 <= f < 1040
def skin_cut(f): return 1104 <= f
def opened(f): return open_(f) > .3
def fascia_on(f): return 1540 <= f < 1790
def ligament_bare(f): return f >= 1700
def blade_on_ligament(f): return 1940 <= f < 2290
def parted(f): return lig_gap(f) > .9
def nerve_on(f): return f >= 2230
def canal_open(f): return section_on(f) and f >= 2915
def sutures_on(f): return 3150 <= f
def closed_on(f): return f >= 3170

SHOWN = dict(hook=[('blade in the palm', hook_blade, True, .7)], anatomy=[('canal in section', section_on, False, .7)], squeeze=[('pressed nerve in section', section_on, True, .9)],
             numb=[('numb fingers', numb_on, False, .75)], inject=[('syringe', syringe_on, False, .8), ('needle in the skin', needle_in, False, .5)],
             incise=[('skin cut', skin_cut, False, .7)], fat=[('opened fat', opened, False, .6)], fascia=[('palmar fascia', fascia_on, True, .9)],
             ligament=[('bare ligament', ligament_bare, True, .95)], release=[('blade on the ligament', blade_on_ligament, True, .8)], ends_part=[('parted ends', parted, True, .9)],
             nerve_round=[('nerve', nerve_on, True, .95)], overview=[('open wound', opened, True, .95)], widen=[('canal in section', canal_open, False, .7)],
             suture=[('needle holder and sutures', sutures_on, False, .85)], closed=[('closed wound', closed_on, True, .95)])
# This film's captions must match every frame, including arrival and withdrawal.
SHOWN = {key: [(name, pred, True, 1.) for name, pred, _strict, _share in items] for key, items in SHOWN.items()}
EVENTS = dict(nerve_sect=190, ligament=1760, nerve=2300)
