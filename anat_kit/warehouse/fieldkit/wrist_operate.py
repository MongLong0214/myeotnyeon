"""What happens in the scene of the carpal-tunnel release on the whole hand on one frame of its clock (wrist_timeline.tl): the wound patch rewritten (wrist.depth) with its blood,
the nerve reshaped, the cut face of the wrist recomputed and revealed, the tingle on the hand, every instrument posed. Needs bpy.

    apply(frame, mode)   poses the scene for clock frame `frame`; mode selects a complete exterior or cutaway shot, including the incoming plates of an opaque wipe
    after_place(mode)    the lights for the frame, after rig.place: raking key for the whole hand, low key and glint strips for the wound, low side light on the cut face
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from . import palm as P
from . import wrist as W
from . import palm_meshes as PM
from .geo import sstep
from .operate import MM, pose, hide, nodeval
from .timeline import ramp
from .wrist_timeline import tl
from .wrist_build import NERVE_Z, NERVE_N, THREAD_N, THREAD_R, SECTION_STATIC
from .wrist_shading import add_cut

O = bpy.data.objects
_G = {}
_T = {}
A_SCALPEL = np.array([-.40, .75, -.52]); A_SCALPEL = A_SCALPEL / np.linalg.norm(A_SCALPEL)
E_SCALPEL = np.array([1., 0., 0.])
A_SKIN = np.array([-.30, .80, -.52]); A_SKIN = A_SKIN / np.linalg.norm(A_SKIN)          # the skin incision: the blade's belly drawn toward the fingers, handle raised
A_SYR = np.array([.42, .38, .82]); A_SYR = A_SYR / np.linalg.norm(A_SYR)                # the syringe from the wrist on the thumb side at a shallow angle, the needle running distally under the skin
DYN = ('tcl', 'gapd', 'ten', 'nrv', 'tid', 'tlx', 'tly', 'nlx', 'nly')
PARK = 170.      # mm an instrument is drawn out of the field when it is switched on or off: beyond the edge of every view, the whole hand's included
_rng = np.random.default_rng(7)
BEADS = [(float(z), float(sd), float(_rng.uniform(.05, .45)), float(_rng.uniform(.22, .62)), float(_rng.uniform(.5, 4.))) for z, sd in
         zip(_rng.uniform(-15., 15., 34), np.where(_rng.uniform(size=34) > .5, 1., -1.))]
TRICKLES = [(10.4, .9, .4, 2.6, 1.5), (4.6, .8, 2.1, 1.7, 4.0), (-3.4, 1.0, 1.2, 2.2, 3.5)]
CUTS = ('Hand skin', 'Wound tissue', 'Median nerve', 'Flexor tendon')


def grid():
    if not _G:
        ob = O['Hand']; me = ob.data; n = len(me.vertices); nr, nc, p0 = ob['rows'], ob['cols'], ob['p0']
        get = lambda k: (lambda a: (me.attributes[k].data.foreach_get('value', a), a)[1])(np.empty(n, 'f')).astype(float)[p0:p0 + nr * nc].reshape(nr, nc)
        co = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        _G.update(base=co.copy(), p0=p0, X=co[p0:p0 + nr * nc, 0].astype(float).reshape(nr, nc) / MM, Z=co[p0:p0 + nr * nc, 2].astype(float).reshape(nr, nc) / MM,
                  Y0=get('y0'), SREF=get('sref'), XL=get('xl'), ZL=get('zl'), nr=nr, nc=nc, n=n)
        zs = _G['ZL'][:, 0]; sr = _G['SREF'][:, 0]
        _G['sline'] = lambda z: np.interp(np.asarray(z, float), zs, sr)
        _G['row_c'] = int(np.argmin(np.abs(zs - P.ZC)))
    return _G


def setattr_(ob, name, arr):
    ob.data.attributes[name].data.foreach_set('value', np.asarray(arr, 'f').ravel())


def setpatch(name, arr):
    """A per-vertex attribute of the hand, written on its patch only (zero elsewhere)."""
    G = grid(); full = np.zeros(G['n'], 'f'); full[G['p0']:G['p0'] + G['nr'] * G['nc']] = np.asarray(arr, 'f').ravel()
    O['Hand'].data.attributes[name].data.foreach_set('value', full)


def H_(x, y, z):
    """Hand point (mm) of a local field point."""
    s = grid()['sline']
    return np.array([x + W.OX, float(s(z)) + y, z + W.OZ])


def wound(t, f):
    G = grid(); X, Z = G['XL'], G['ZL']; st = t['st']
    D = W.depth(X, Z, st)
    w = sstep(0., 1.5, D)
    Y = (1 - w) * (G['Y0'] - D) + w * (G['SREF'] - D)
    co = G['base'].copy(); co[G['p0']:G['p0'] + G['nr'] * G['nc'], 1] = (Y * MM).ravel()
    me = O['Hand'].data; me.vertices.foreach_set('co', co.ravel()); me.update()
    D0 = W.depth(X, Z, dict(st, flat_lig=True))      # walls are read without the ligament's bundle ridges, which are relief, not walls
    dxs = np.gradient(D0, axis=1) / np.gradient(X, axis=1); dzs = np.gradient(D0, axis=0) / np.gradient(Z, axis=0)
    slope = np.hypot(dxs, dzs)
    o = st.get('open', 0.); cz = st.get('cut_z', 99.); close = st.get('close', 0.)
    cut_on = (Z > cz) * (Z < P.Z_INC + .3) * (Z > -P.Z_INC - .3) * (o > 0)
    ws = W.skin_half(Z, max(o * (1 - close), 1e-4)) * cut_on
    # a fresh skin cut: a line of dark blood in the slit, wet beads along both lips, a little run behind the blade
    slit = np.exp(-(X / .16) ** 2) * cut_on * (1 - sstep(.35, 1.2, ws)) * (1 - .55 * close)
    lips = np.exp(-((np.abs(X) - ws) / .35) ** 2) * cut_on * (ws > .05) * .55 * (1 - sstep(.1, .4, o))      # a fresh cut's lips; once held open the edge shows its dermis
    since = np.clip(Z - cz, 0, None)
    fresh = cut_on * (1 - sstep(.15, .6, o))      # the fresh cut's blood fades as the retractors open it
    run = np.exp(-(X / (.5 + .18 * since)) ** 2) * np.exp(-since / 6.) * fresh * .9
    fill = sstep(.12, .45, D) * fresh * (.9 + .1 * np.sin(Z * 3.1))                                              # the slit brims with dark blood
    beads = 0. * X
    for zb, side, off, r, delay in BEADS:      # beads of blood standing on the lips, each its own size, appearing a little after the blade has passed
        grow = sstep(delay, delay + 3., np.clip(zb - cz, 0, None)) * fresh[:1, :1]
        beads = np.maximum(beads, np.exp(-((side * X - ws - off) / r) ** 2 - ((Z - zb) / (1.3 * r)) ** 2) * grow * (zb > cz) * (o > 0) * .97)
    beads = beads * fresh
    trick = 0. * X
    for zk, amp, ph, length, delay in TRICKLES:      # trickles off the ulnar lip, wandering down the slope of the palm, each ending in a drop
        L = length * sstep(delay, delay + 8., float(max(0., zk - cz)))
        u = np.clip(-X - ws, 0, None)
        zz = zk + .35 * u + amp * np.sin(u * 1.6 + ph) * sstep(0., 1.2, u)      # runs down and toward the wrist, wandering
        wd = .26 - .10 * np.clip(u / max(L, .1), 0, 1)
        line = np.exp(-((Z - zz) / wd) ** 2) * (u < L) * (X < -ws * .5)
        drop = np.exp(-(((u - L) / .45) ** 2 + ((Z - zk - .35 * L - amp * np.sin(L * 1.6 + ph)) / .42) ** 2)) * (L > .3)
        trick = np.maximum(trick, np.maximum(line, drop) * fresh * .92)
    blood = np.maximum(np.maximum(lips, run), np.maximum(np.maximum(fill, beads), trick))
    if f < 180:      # the hook: blood already spread a little on the skin around the first centimetre of the cut, so it reads from the whole hand
        r = np.hypot(X / 2.2, (Z - (cz + 15.6) / 2) / max(.5 * (15.6 - cz), 1.))
        blood = np.maximum(blood, (1 - sstep(.7, 1.15, r + .12 * np.sin(Z * 2.7 + X * 1.9))) * (X < 1.2) * .7)
    spots = (np.sin(Z * 1.9 + X * .7) + np.sin(Z * .73 + 3.) + .7 * np.sin(Z * 3.7 + X * 1.3 + 1.)) > 1.1
    blood = np.maximum(blood, np.exp(-((D - .7) / .30) ** 2) * (D > .05) * .45 * spots * sstep(.2, .5, o))     # blood on the cut skin edge once opened, in irregular runs
    fl = st.get('floor', 2.)
    patch = np.clip(.5 + .5 * np.sin(Z * .9 + 1.3 * np.sign(X)) * np.sin(Z * .37 + 2.) + .25 * np.sin(Z * 2.3 + X), 0, 1)
    film = sstep(.3, .8, slope) * sstep(fl - 1.0, fl - .2, D0) * sstep(.2, .5, o) * (.25 + .6 * patch)      # blood lying in the gutter where the wall meets the bed, here thicker, there thin      # dark blood gathered in the crevice where each wall meets the bed
    blood = np.maximum(blood, film)
    if st.get('tip_z') is not None and st.get('gap', 0.) > 0:
        xl = P.xl_of(Z); g = P.gap_of(Z, st); edge = np.abs(np.abs(X - xl) - g)
        blood = np.maximum(blood, np.exp(-(edge / .5) ** 2) * (g > .15) * (Z > st['tip_z']) * (D > 5) * .3)
        bz = np.clip(Z - st['tip_z'], 0, None)
        ooze = np.exp(-((X - xl) / (.75 + .22 * np.clip(bz, 0, 6))) ** 2) * np.exp(-bz / 4.5) * sstep(-.9, .2, Z - st['tip_z']) * sstep(4.0, 5.0, D)
        blood = np.maximum(blood, np.maximum(sstep(7.0, 8.0, D) * .95, ooze * .95))
        tension = np.exp(-(edge / 1.5) ** 2) * (g > .12) * (Z > st['tip_z']) * sstep(.1, 1.2, g)
    else: tension = np.zeros_like(D)
    if close > 0:      # the closed line: a thin crust of blood between the edges, wiped back to a dark line as the sutures go in
        blood = np.maximum(blood * (1 - .7 * close), np.exp(-(X / .45) ** 2) * cut_on * close * .55)
    for (zs_, xe, xx), dn in zip(W.suture_points(), st.get('sutures', ())):      # a dot of blood where each stitch goes through the skin
        if dn > 0:
            for xp in (xe, xx): blood = np.maximum(blood, .9 * dn * np.exp(-(((X - xp) / .32) ** 2 + ((Z - zs_) / .32) ** 2)))
    blood = np.clip(blood, 0, 1)
    fasc = W.fascia_cover(D0, st)
    # Tissue identity follows the undulating layer, not its height after relief:
    # the crown of a collagen bundle must not turn into fat when it rises 0.9 mm.
    for n, v in (('dz', np.maximum(D0, 0)), ('slope', slope), ('slit', slit), ('blood', blood), ('tension', tension), ('fasc', fasc), ('blanch', t['blanch'] * np.exp(-(((X - W.INJECT[0]) / 6.) ** 2 + ((Z - W.INJECT[1] + 2.5) / 7.5) ** 2) ** 1.3) * (D < .05))):
        setpatch(n, v)
    G['row_y'] = Y[G['row_c']]
    for k, (z, side, radius) in enumerate(W.BLOOD_BEADS):
        ob = O['Wound bead %d' % k]
        x = side * (float(W.skin_half(z, o * (1 - close))) - .2)
        gone = t['sect'] and z > P.ZC
        shown = o > .3 and close < .5 and z > cz and not gone
        hide(ob, not shown)
        if shown:
            row = int(np.argmin(abs(G['ZL'][:, 0] - z)))
            y = float(np.interp(x, X[row], Y[row])) + .03
            ob.location = ((x + W.OX) * MM, y * MM, (z + W.OZ) * MM)
            ob.scale = (radius, radius * .55, radius * 1.25)


def nerve(t):
    G = grid(); z = NERVE_Z
    a, b = W.nerve_profile(z, dict(squeeze=t['squeeze']))
    b = b * (1 + .05 * t['pulse'] * (1 - t['squeeze']))
    cx = P.NERVE_X + .25 * np.sin(z / 6.) + .1 * np.sin(z / 2.3); cy = -7.15 - b + t['rise'] * np.exp(-((z + 1.) / 14.) ** 2)
    if t['sect']:
        sa, sb, sy = P.nerve_oval(dict(squeeze=t['s_squeeze'], round=t['s_round'], rise=t['s_rise']))
        u = sstep(P.ZC - 4., P.ZC, z)
        a = a * (1 - u) + sa * u; b = b * (1 - u) + sb * u
        cx = cx * (1 - u) + P.NERVE_X * u; cy = cy * (1 - u) + sy * u
    Pl = PM.tube_arrays(z, cx, cy, a, b, NERVE_N)
    x, y, zz = W.to_hand(Pl[:, 0], Pl[:, 1], Pl[:, 2], G['sline'])
    if t['sect']: zz = np.minimum(zz, W.ZC - .04)      # in the section views the nerve ends at the cut, so no ray has to pass its far half
    Pv = np.stack([x, y, zz], 1); Pv = np.vstack([Pv, Pv[:NERVE_N].mean(0), Pv[-NERVE_N:].mean(0)])
    me = O['Median nerve'].data; me.vertices.foreach_set('co', (Pv * MM).astype('f').ravel()); me.update()
    cong = np.repeat(t['squeeze'] * np.exp(-((z - 11.5) / 5.5) ** 2) * .75, NERVE_N); setattr_(O['Median nerve'], 'cong', np.append(cong, [0, 0]))
    nodeval('Median nerve', 'pallor', t['pallor']); nodeval('Median nerve', 'ncx', P.NERVE_X + W.OX)


def section(t):
    ob = O['Wrist section']; G = grid()
    if 'face' not in _G:
        me = ob.data; co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) / MM
        _G['face'] = (co[:, 0].astype(float), co[:, 1].astype(float))
    X, Y = _G['face']
    st = dict(squeeze=t['s_squeeze'], rise=t['s_rise'], gap=t['s_gap'], round=t['s_round'], glide=t['s_glide'])
    d = W.section(X, Y, st, want=DYN)
    for k in DYN: setattr_(ob, k, np.clip(d[k], -60, 60))
    xs = G['X'][G['row_c']]; ys = G.get('row_y', G['Y0'][G['row_c']])
    # The incision opens the skin/roof; the canal still has a complete cut face.
    cav = W.section_cavity(X, Y, xs, ys, st)
    setattr_(ob, 'cav', np.clip(cav, -60, 60))
    nodeval('Wrist section', 'sweep', 0.); nodeval('Wrist section', 'press', t['s_squeeze'])
    nodeval('Wrist section', 'faceon', float(t['reveal'] > 0))


def retractors(t):
    r = t['retract']
    for name, sgn, z0 in (('Retractor', 1., -9.5), ('Retractor 2', -1., 9.5)):
        ob = O[name]
        if not r['on']: hide(ob, True); continue
        o = t['st'].get('open', 0.)
        foot = float(W.skin_half(z0, max(o, .2))) - min(P.WALL * .85, float(W.skin_half(z0, max(o, .2))) * .6)
        tip = H_(sgn * (foot + .15), -min(t['st'].get('floor', 2.), P.LIG_TOP) + .2, z0)
        d = np.array([sgn * .40, .92, 0.]); d /= np.linalg.norm(d)
        come = np.array([sgn * .88, .47, 0.]); come /= np.linalg.norm(come)      # in from the side of the hand, never down through the captions
        ob.matrix_world = pose(tip + come * PARK * r['lift'], d, xdir=(0, 0, sgn)); hide(ob, False)


def scalpel(t):
    sc = t['scalpel']; ob = O['Scalpel']
    if not sc['on']: hide(ob, True); return
    if sc['pose'] == 'sect':      # in the section view: the blade comes down on the roof from in front of the cut face, beside the gap
        dn = sc['down']; a = np.array([.62, .62, .48]); a /= np.linalg.norm(a)
        tip = np.array([P.XL + W.OX + 3.0 * (1 - dn), W.SREF_C + float(P.tcl_y(P.XL)) + 7.0 * (1 - dn) + .1, W.ZC + .35])
        ob.matrix_world = pose(tip + a * PARK * sc['lift'], a, xdir=(.2, -1, 0)); hide(ob, False); return
    x, d, z = sc['tip']; tip = H_(x, -d, z)
    a = A_SKIN if sc['pose'] == 'skin' else A_SCALPEL
    come = np.array([-.80, .50, .33]); come /= np.linalg.norm(come)      # in from the little-finger side and below, never down through the captions
    ob.matrix_world = pose(tip + come * PARK * sc['lift'], a, xdir=E_SCALPEL); hide(ob, False)


def syringe(t):
    s = t['syringe']; ob = O['Syringe']
    if not s['on']: hide(ob, True); return
    entry = H_(W.INJECT[0], -.15, W.INJECT[1])
    tip = entry - A_SYR * s['depth'] + A_SYR * PARK * s['lift']
    ob.matrix_world = pose(tip, A_SYR, hint=(-1, 0, 0)); hide(ob, False)
    O['Plunger'].matrix_local = Matrix.Translation((0, 0, (54 - s['plunger']) * MM))


def sutures(t):
    s = t['suture']; G = grid()
    for k, done in enumerate(s['done']):
        ob = O['Suture %d' % k]; v = sstep(0., 1., done)
        ob.scale = (max(float(v), .001),) * 3; hide(ob, bool(v <= 0))
    nh, nd, th = O['Hemostat'], O['Suture needle'], O['Suture thread']
    if not s['on']:
        for ob in (nh, nd, th): hide(ob, True)
        return
    z, xe, xx = W.suture_points()[s['k']]
    ph = s['phase']; hop = s.get('hop', 0.)
    if hop > 0:      # on its way to the next stitch: along the line, swung back to where it starts, lifted a little
        z2 = W.suture_points()[min(s['k'] + 1, len(W.SUTURES) - 1)][0]; z = z + (z2 - z) * sstep(0., 1., hop)
    # the needle turns about an axis along the line, 3.2 mm above the skin: point in on the thumb side, out on the little-finger side, then drawn on through
    centre = H_(0., 3.2 + 2.5 * math.sin(math.pi * hop), z)
    ang = math.radians(-20 - 150 * sstep(0., .7, ph) - 60 * sstep(.7, 1., ph) + 210 * sstep(0., 1., hop))
    lift = s['lift']
    R = Matrix.Rotation(ang, 4, 'Z')
    come = np.array([.85, .15, .50]); come /= np.linalg.norm(come)      # in from the lower right of the picture, below the captions
    nd.matrix_world = Matrix.Translation(V(centre * MM) + V(come * PARK * MM * lift)) @ R
    hide(nd, False)
    back = centre + np.array([4.0 * math.cos(math.radians(200) + ang), 4.0 * math.sin(math.radians(200) + ang), 0.]) + come * PARK * lift
    hd = np.array([.70, .40, .59]); hd /= np.linalg.norm(hd)
    nh.matrix_world = pose(back, hd, xdir=(0, 0, 1)); hide(nh, False)
    for nm, sgn in (('near', 1), ('far', -1)):
        O['Hemostat ' + nm].matrix_local = Matrix.Translation((0, 0, 22 * MM)) @ Matrix.Rotation(sgn * math.radians(3.), 4, 'Y')
    # the thread: from where it leaves the skin on the little-finger side (once the needle is through) or from the swage, sagging to the swage and on out of the picture
    w_ = float(sstep(.45, .65, ph)) * (1 - float(sstep(0., .4, hop)))      # the thread's end slides from the swage to the exit point as the needle comes through, and back as it is tied
    exitp = back + (H_(xx, 0., W.suture_points()[s['k']][0]) - back) * w_
    tail = back + np.array([10., 12., 18.])
    u = np.linspace(0, 1, THREAD_N)[:, None]
    mid = (exitp + back) / 2 + np.array([0, -1.0, 0])
    c1 = (1 - u) ** 2 * exitp + 2 * u * (1 - u) * mid + u * u * back
    c2 = (1 - u) ** 2 * back + 2 * u * (1 - u) * (back + np.array([4., 6., 5.])) + u * u * tail
    pts = np.vstack([c1[: THREAD_N // 2], c2[:: 2][: THREAD_N - THREAD_N // 2]])
    tg = np.gradient(pts, axis=0); tg /= np.maximum(np.linalg.norm(tg, axis=1), 1e-9)[:, None]
    b1 = np.cross(tg, [0, 1, 0]); b1 /= np.maximum(np.linalg.norm(b1, axis=1), 1e-9)[:, None]; b2 = np.cross(tg, b1)
    ring = np.array([pts[i] + .1 * (math.cos(math.tau * j / THREAD_R) * b1[i] + math.sin(math.tau * j / THREAD_R) * b2[i]) for i in range(THREAD_N) for j in range(THREAD_R)])
    Pv = np.vstack([ring, pts[0], pts[-1]])
    th.data.vertices.foreach_set('co', (Pv * MM).astype('f').ravel()); th.data.update(); hide(th, False)


def apply(f, mode):
    if mode == 'sect' and f < 180: f = 180      # incoming anatomy plate is the uncut hand, not the opening flash-forward
    t = tl(f)
    t['sect'] = mode == 'sect'; t['reveal'] = float(t['sect'])
    if t['sect']:
        for k in ('scalpel', 'syringe', 'retract', 'suture'): t[k]['on'] = False
    _T.clear(); _T.update(t)
    for nm in ('Elevator', 'Splitter', 'Applicator'):
        if nm in O: hide(O[nm], True)
    cut = t['reveal']
    for m in CUTS:
        nodeval(m, 'clipz', W.ZC * MM + .00002 if cut > 0 else 1000.)
        nodeval(m, 'cutfade', float(cut > 0))
    for m in ('Hand skin', 'Wound tissue'): nodeval(m, 'glow', t['glow'])
    nodeval('Hand skin', 'numb', t['numb'])
    nodeval('Wound tissue', 'bloodamt', t['bloodamt'])
    wound(t, f); nerve(t)
    O['Median nerve'].hide_render = not bool(t['nerve_on'] or t['sect'])
    for k in range(len(P.TENDONS)): O['Flexor tendon %d' % k].hide_render = True      # under the canal's floor in every open view; the cut face draws them in section
    O['Wrist section'].hide_render = not bool(t['sect'])
    if t['sect']: section(t)
    retractors(t); scalpel(t); syringe(t); sutures(t)
    return t


def after_place(mode):
    """Lights for the frame, from the camera's own field height: the whole hand raked from the little-finger side (hand.VIEWS 'whole'); the palm base and the wound
    lit from low on the little-finger side with the glint strips (palm_operate.after_place); the cut face from the left at a low angle. Between them the rig blends."""
    cam = O['Camera']; fwd = -(cam.matrix_world.to_3x3() @ V((0, 0, 1))); aim = cam.matrix_world.translation + fwd * cam.data.dof.focus_distance
    height = 36. * cam.data.dof.focus_distance / MM / cam.data.lens
    right = cam.matrix_world.to_3x3() @ V((1, 0, 0)); back = -fwd
    _cards()
    for nm, off, size in (('Strip A', (-.07, .16, .10), (.07, .012)), ('Strip B', (.10, .12, -.02), (.012, .05)), ('Soft', (.0, .30, .12), (.30, .16))):
        pa = aim + right * off[0] + V((0, off[1], 0)) + back * off[2]; c = O[nm]
        zx = (pa - aim).normalized(); xx = (right - zx * right.dot(zx)).normalized(); yx = zx.cross(xx)      # built from the camera's right, so a card never flips its roll as the view turns
        c.matrix_world = Matrix.Translation(pa) @ Matrix((xx, yx, zx)).transposed().to_4x4() @ Matrix.Diagonal((size[0], size[1], 1, 1))
    # A narrow theatre strip reflected in the wet roof of the tunnel. Its curved
    # bundles catch and lose the light as the camera moves; flat diffuse lighting
    # hid their relief even though the actual surface was arched.
    reflection = V((-back.x, back.y, -back.z)).normalized()
    pa = aim + reflection * .18 + right * .008
    zx = (pa - aim).normalized(); xx = (right - zx * right.dot(zx)).normalized(); yx = zx.cross(xx)
    O['Wet reflection'].matrix_world = Matrix.Translation(pa) @ Matrix((xx, yx, zx)).transposed().to_4x4() @ Matrix.Diagonal((.009, .055, 1, 1))
    wide = float(sstep(110., 230., height))      # 0 close, 1 the whole hand
    for m in ('Hand skin', 'Wound tissue'): nodeval(m, 'skinbump', .40 + .60 * float(sstep(55., 170., height)))
    sect = _T.get('reveal', 0.)
    key = O['Key']; fill = O['Fill']; rim = O['Rim']
    s = height / 60.
    if True:      # the same theatre light for the cut face as for the hand, so the section sits in the scene
        close = aim + right * (-.075 * s) + V((0, .045 * s, 0)) - fwd * (.05 * s)
        far = aim + right * (-.090 * s) + V((0, .090 * s, 0)) + back * (.060 * s)
        pos = close.lerp(far, wide); e = (1.3 * (1 - wide) + .62 * wide) * ((pos - aim).length / .24) ** 2
    key.matrix_world = Matrix.Translation(pos) @ (aim - pos).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    key.data.energy = e * (.35 + .25 * wide); key.data.size = .025 * max(1., s * .6)
    # the theatre light's pool: a soft spot from above on the little-finger side, brightest on the work and falling off toward the picture's edges (the masters' look)
    pool = O['Pool']; dist = 4. * height * MM; pdir = V((-.35, .85, 0.)) + back * .45; pdir.normalize()
    upv = cam.matrix_world.to_3x3() @ V((0, 1, 0)); low = aim - upv * (.28 * height * MM)      # a little below the picture's middle: the captions sit in the falloff, as in the masters
    pp = low + pdir * dist
    pool.matrix_world = Matrix.Translation(pp) @ (low - pp).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    pool.data.energy = (3.0 - .075 * wide) * (dist / .24) ** 2
    fill.data.energy *= .10 + .25 * wide
    rp = aim + right * (.22 * s) + V((0, .02 * s, 0)) - back * (.02 * s)
    rim.matrix_world = Matrix.Translation(rp) @ (aim - rp).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); rim.data.energy = .5 * 1.15 * ((rp - aim).length / .22) ** 2


def _cards():
    if 'Strip A' in O: return
    sp = bpy.data.lights.new('Pool', 'SPOT'); sp.spot_size = math.radians(13.); sp.spot_blend = 1.; sp.shadow_soft_size = .02; sp.color = (1., .95, .86)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('Pool', sp))
    for nm in ('Strip A', 'Strip B', 'Soft', 'Wet reflection'):
        me = bpy.data.meshes.new(nm); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(ob); ob.visible_camera = False; ob.visible_shadow = False      # a card that cast shadow put the pool's beam out as it passed over (f579-580)
        m = bpy.data.materials.new(nm); m.use_nodes = True; n = m.node_tree.nodes; n.remove(n['Principled BSDF'])
        em = n.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = {'Soft': 1.2, 'Wet reflection': 3.}.get(nm, 4.)
        m.node_tree.links.new(em.outputs[0], n['Material Output'].inputs['Surface']); me.materials.append(m)
