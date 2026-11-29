"""Instrument models of the approved ingrown-toenail master (episodes/anat_ingrown/production/build.py tools(), unchanged): the library's elevator and needle
holder (hemostat), a nail splitter lofted here, a syringe, a cotton applicator. Each is a rig (an empty at the tip, long axis +Z, millimetres) that operate.py
poses with its tip on the tissue; the moving parts (splitter blade, hemostat jaws, plunger) are child pivots. Needs bpy and anat_kit/library on sys.path.

    tools(materials, library_blend, collections)   builds rigs 'Elevator', 'Hemostat', 'Splitter', 'Syringe', 'Applicator' in collection TOOLS
"""
import bpy
from . import meshes as H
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

