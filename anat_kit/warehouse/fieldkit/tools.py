"""Instrument models of the approved ingrown-toenail master (episodes/anat_ingrown/production/build.py tools(), unchanged): the library's elevator and needle
holder (hemostat), a nail splitter lofted here, a syringe, a cotton applicator. Each is a rig (an empty at the tip, long axis +Z, millimetres) that operate.py
poses with its tip on the tissue; the moving parts (splitter blade, hemostat jaws, plunger) are child pivots. Needs bpy and anat_kit/library on sys.path.

    tools(materials, library_blend, collections)   builds rigs 'Elevator', 'Hemostat', 'Splitter', 'Syringe', 'Applicator' in collection TOOLS
    fishhook(materials, collections)               rig 'Hook' (empty at the centre of the bend, hook plane = local YZ, +Y out of the wound, +Z distal; children 'Hook body', 'Hook eye')
                                                   and rig 'Hook tip' (the point and its barb, the piece the cutters take off; the caller poses both)
    wire_cutter(materials, collections)            rig 'Cutter' (empty at the cutting edge, long axis +Z, jaws open along local X) with pivots 'Cutter jaw a', 'Cutter jaw b' at z = 24 mm
"""
import math
import bpy
from . import meshes as H
from . import finger as F
from .meshes import lathe

MM = .001
COL = {}


def rig(name):
    e = bpy.data.objects.new(name, None); COL['TOOLS'].objects.link(e); return e

def adopt(ob, parent, mm=True):
    for c in list(ob.users_collection): c.objects.unlink(ob)
    COL['TOOLS'].objects.link(ob); ob.parent = parent
    if mm: ob.scale = (MM, MM, MM)

def tools(M, library, collections):
    COL.update(collections)
    import instruments as I      # anat_kit/library/instruments.py (loft), put on sys.path by the caller
    names = ['Needle holder near half', 'Needle holder far half', 'Straight dental elevator']
    with bpy.data.libraries.load(str(library)) as (src, dst):
        dst.objects = list(names)
    obs = dict(zip(names, dst.objects))
    adopt(obs['Straight dental elevator'], rig('Elevator'))
    r = rig('Hemostat')
    for n in names[:2]:
        piv = rig('Hemostat ' + n.split()[2]); piv.parent = r; piv.location = (0, 0, 22 * MM)
        adopt(obs[n], piv); obs[n].location = (0, 0, -22 * MM)
    st = M['steel']
    a = I.loft('Nail splitter blade arm', [(0, 1.1, 0, .45, 1.8), (0, 1.6, 7, .9, 3.0), (-.5, 1.8, 13, 2.2, 4.4), (-1.5, .3, 18, 3.0, 7.5), (-1.5, -.3, 25, 3.0, 7.5),
                                          (-.8, -3, 30, 4.5, 4), (0, -7, 48, 7, 4.5), (0, -11.5, 90, 8, 5), (0, -12.5, 135, 7.5, 5)], st, bevel=.08)
    b = I.loft('Nail splitter anvil arm', [(0, -.32, 0, 1.8, .42), (0, -.40, 7, 2.6, .6), (.5, -1.0, 13, 3.2, 2.0), (1.5, -.3, 18, 3.0, 7.5), (1.5, .3, 25, 3.0, 7.5),
                                          (.8, 3, 30, 4.5, 4), (0, 7, 48, 7, 4.5), (0, 11.5, 90, 8, 5), (0, 12.5, 135, 7.5, 5)], st, bevel=.08)
    r = rig('Splitter'); piv = rig('Splitter blade pivot'); piv.parent = r; piv.location = (0, 0, 21.5 * MM)
    adopt(a, piv); a.location = (0, 0, -21.5 * MM); adopt(b, r)
    for o in (a, b): o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    H.COL = COL
    r = rig('Syringe')
    lathe('Needle', [(0, .03), (1.3, .27), (17, .27)], (0, 0, 0), st, 'TOOLS', n=16, parent=r, ax='z')
    lathe('Needle hub', [(15, .9), (17, 1.5), (24, 2.4), (24, 2.9), (27, 2.9), (27, 1.2)], (0, 0, 0), M['hub'], 'TOOLS', n=32, parent=r, ax='z')
    lathe('Syringe barrel', [(27, 1.2), (28.5, 4.4), (72, 4.4), (72, 7.6), (73.2, 7.6), (73.2, 3.95), (28.7, 3.95)], (0, 0, 0), M['barrel'], 'TOOLS', n=48, parent=r, ax='z')
    pl = rig('Plunger'); pl.parent = r
    lathe('Plunger stopper', [(0, .1), (0, 3.85), (1.2, 3.6), (2.4, 3.85), (3.6, 3.6), (4.8, 3.85), (5, .1)], (0, 0, 0), M['rubber'], 'TOOLS', n=40, parent=pl, ax='z')
    lathe('Plunger rod', [(5, 1.7), (54, 1.7), (54, 6.6), (55.4, 6.6), (55.4, .1)], (0, 0, 0), M['rod'], 'TOOLS', n=32, parent=pl, ax='z')
    r = rig('Applicator')
    lathe('Applicator stick', [(7, 1.1), (150, 1.1), (150, .05)], (0, 0, 0), M['wood'], 'TOOLS', n=20, parent=r, ax='z')
    lathe('Cotton tip', [(0, .05), (.5, 1.3), (2, 2.15), (5, 2.5), (8.5, 2.3), (11, 1.7), (12.6, 1.12)], (0, 0, 0), M['cotton'], 'TOOLS', n=32, parent=r, ax='z')



def fishhook(M, collections):
    """The hook of fingertip.HOOK, built from the same constants the contact logic uses, so wire and numbers cannot drift apart."""
    COL.update(collections); H.COL = COL
    arc = lambda a, r=F.R: (0, -r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    r = rig('Hook'); tip = rig('Hook tip')
    shank = [(0, y, -F.R) for y in [F.SHANK - i * 1.0 for i in range(int(F.SHANK) + 1)]]
    body = shank + [arc(a) for a in [-90 + i * 5 for i in range(1, int((F.ALPHA_CUT + 90) // 5) + 1)] + [F.ALPHA_CUT]]
    H.sweep('Hook body', body, F.WIRE, M['bronze'], 'TOOLS', n=14, parent=r)
    yc, zc = F.SHANK + .95, -F.R
    eye = [(0, yc - .95 * math.cos(t), zc + .95 * math.sin(t)) for t in [i * math.tau * .96 / 24 for i in range(25)]]
    H.sweep('Hook eye', eye, .24, M['bronze'], 'TOOLS', n=10, parent=r)
    n = 7; a0 = F.ALPHA_CUT; a1 = F.ALPHA_TIP; span = (a1 - a0) * math.pi / 180 * F.R
    pts = [arc(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    rad = [F.WIRE * min(1., max(.06, (span * (1 - i / n)) / 1.5)) for i in range(n + 1)]
    H.sweep('Hook point', pts, rad, M['bronze'], 'TOOLS', n=14, parent=tip)
    back = lambda d: F.ALPHA_TIP - math.degrees(d / F.R)
    b1 = arc(back(.25), F.R - F.WIRE * .6); b2 = arc(back(1.3), F.R - F.WIRE * .6); ap = arc(back(F.BARB_BACK), F.R - F.BARB_OUT)
    P = []
    for x in (.2, -.2): P += [(x, b1[1], b1[2]), (x, b2[1], b2[2]), (x, ap[1], ap[2])]
    faces = [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    H.make('Hook barb', P, faces, [M['bronze']], [0] * len(faces), 'TOOLS', parent=tip)
    return r, tip

def wire_cutter(M, collections):
    COL.update(collections)
    import instruments as I
    st = M['steel']
    rows = [(.4, 0, 0, .8, 2.6), (.9, 0, 6, 1.8, 3.8), (1.4, 0, 14, 2.8, 4.4), (1.4, 0, 22, 2.8, 4.4), (.8, 0, 25, 2.8, 4.2), (-1.0, 0, 29, 3.2, 3.8),
            (-4.5, 0, 42, 4.2, 3.4), (-7.5, 0, 70, 5.2, 3.2), (-9, 0, 100, 6, 3.2), (-9, 0, 126, 6, 3.2)]
    grip = [(-7.2, 0, 60, 7.2, 4.8), (-9, 0, 62, 8.2, 5.2), (-9, 0, 100, 8.2, 5.2), (-9, 0, 126, 8.2, 4.8)]
    r = rig('Cutter')
    for nm, sgn in (('a', 1), ('b', -1)):
        piv = rig('Cutter jaw ' + nm); piv.parent = r; piv.location = (0, 0, 24 * MM)
        for part, rr, mat in (('jaw', rows, st), ('grip', grip, M['grip'])):
            ob = I.loft(f'Cutter {part} {nm}', [(sgn * a, b, c, d, e) for a, b, c, d, e in rr], mat, bevel=.14)
            for q in ob.data.polygons: q.use_smooth = True
            adopt(ob, piv); ob.location = (0, 0, -24 * MM)
    H.COL = COL
    H.lathe('Cutter rivet', [(-3.3, .1), (-3.3, 2.5), (-2.9, 2.8), (2.9, 2.8), (3.3, 2.5), (3.3, .1)], (0, 0, 24), st, 'TOOLS', n=24, parent=r, ax='y')
    return r

def droplets(M, collections, n=12, fine=False):
    """Blood drops (rigs 'Drop 0'..): the spray at the moment the point breaks the skin; the caller flies them. fine: a rounder, smaller-faceted drop for a close view."""
    COL.update(collections); H.COL = COL
    prof = [(-1, .04), (-.92, .34), (-.74, .58), (-.45, .72), (0, .76), (.45, .68), (.74, .52), (.92, .30), (1, .04)] if fine else [(-1, .05), (-.8, .5), (0, .75), (.8, .5), (1, .05)]
    for k in range(n):
        d = rig('Drop %d' % k)
        H.lathe('Drop %d body' % k, prof, (0, 0, 0), M['blooddrop'], 'TOOLS', n=22 if fine else 12, parent=d, ax='z')


def cautery(M, collections):
    """A battery cautery pen: the heated needle (rig 'Cautery', empty at the needle's point, long axis +Z toward the handle). The last 2 mm of the needle is the glowing tip,
    its brightness the 'heat' value of the material 'Heated needle tip'."""
    COL.update(collections); H.COL = COL
    r = rig('Cautery')
    H.lathe('Cautery tip', [(0, .05), (.7, .20), (2.0, .31)], (0, 0, 0), M['hot'], 'TOOLS', n=16, parent=r, ax='z')
    H.lathe('Cautery shaft', [(2.0, .31), (30, .46), (30, 1.0), (44, 1.0), (44, 1.9), (50, 2.6)], (0, 0, 0), M['wire'], 'TOOLS', n=24, parent=r, ax='z')
    H.lathe('Cautery grip', [(50, 2.6), (54, 4.3), (62, 4.9), (110, 5.5), (150, 5.0), (160, 3.0), (162, .1)], (0, 0, 0), M['pen'], 'TOOLS', n=36, parent=r, ax='z')
    H.lathe('Cautery button', [(78, 5.4), (79, 6.3), (85, 6.3), (86, 5.4)], (0, 0, 0), M['grip'], 'TOOLS', n=24, parent=r, ax='z')
    return r

def blood_pool(M, collections):
    """The blood that wells out of the hole (rig 'Blood pool', origin at the hole's centre on the plate, local +Z the plate's normal, radius 1, height 1): a bead with an uneven
    edge, which the caller scales."""
    import math
    import numpy as np
    COL.update(collections); H.COL = COL
    r = rig('Blood pool')
    n = 56; prof = [(0, 1.0), (.14, .985), (.35, .90), (.62, .70), (.85, .42), (.97, .16), (1.0, .0)]
    wob = lambda a: 1 + .06 * math.sin(2 * a + 1.1) + .04 * math.sin(3 * a + .3) + .02 * math.sin(5 * a)
    P = [(rr * wob(math.tau * k / n) * math.cos(math.tau * k / n), rr * wob(math.tau * k / n) * math.sin(math.tau * k / n), h) for h, rr in prof for k in range(n)]
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(prof) - 1) for k in range(n)]
    H.make('Blood pool body', P, faces, [M['bloodpool']], [0] * len(faces), 'TOOLS', parent=r)
    return r
