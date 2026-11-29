"""Build the ingrown-toenail scene: the operative field (FIELD) and a transverse section at mid-nail (SECT)
on one local frame. Run: Blender -b --factory-startup -P build.py"""
import math
import os
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
WORK = '/Users/isaac/projects/verdict-kr/work'
sys.path.insert(0, '/Users/isaac/worktrees/verdict-kr/anat-kit-pipeline/anat_kit/library')
import geo as K
from geo import sstep
import helpers as H
from helpers import coord, stretch, noise, voronoi, ramp, mix, attr, math_, material, value, skin_detail, nodes, make, add_key, lathe, slab

BP3D = WORK + '/research/anatomy3d/bodyparts3d_4.0/obj/isa_BP3D_4.0_obj_99/FJ3182.obj'   # distal phalanx of the right big toe
LIB = WORK + '/anat_kit/library/v0.2.0/body_inside_library.blend'
HDRI = WORK + '/anat_kit/assets/studio_small_09_2k.exr'
MM = .001

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = H.COL
for n in ('FIELD', 'SECT', 'COMMON', 'TOOLS', 'RIG'):
    COL[n] = bpy.data.collections.new(n); S.collection.children.link(COL[n])
M = {}
BLOOD = (.36, .008, .012)

# ---------------------------------------------------------------- materials
def b_toe(nt):
    """Prepared skin as it looks under a theatre light: uneven povidone-iodine wash that pools in creases and around the
    nail, blotchy tone, fine cross wrinkles, a crusted and weeping fold, and blood that appears as the work goes on."""
    v = coord(nt, 'obj')
    tone = ramp(nt, noise(nt, v, .10, 5, .65), [(.25, (.36, .19, .14)), (.5, (.50, .29, .21)), (.75, (.60, .37, .27))])
    red = ramp(nt, noise(nt, v, .45, 4, .7), [(.45, (0, 0, 0, 1)), (.72, (1, 1, 1, 1))])
    tone = mix(nt, math_(nt, 'MULTIPLY', red, .35), tone, (.62, .22, .18))
    blotch = ramp(nt, noise(nt, v, .9, 4, .7), [(.40, (0, 0, 0, 1)), (.70, (1, 1, 1, 1))])
    tone = mix(nt, math_(nt, 'MULTIPLY', blotch, .16), tone, (.30, .14, .10))
    pl = attr(nt, 'plantar')
    tone = mix(nt, math_(nt, 'MULTIPLY', pl, .55), tone, (.72, .50, .40))
    prep = math_(nt, 'SUBTRACT', 1., math_(nt, 'MULTIPLY', pl, .75))
    wash = ramp(nt, noise(nt, stretch(nt, v, (1, 1, .55)), .045, 4, .6), [(.15, (.30, .30, .30, 1)), (.60, (1, 1, 1, 1))])
    tone = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', wash, prep), .55), tone, (.52, .25, .03))
    wipe = ramp(nt, noise(nt, stretch(nt, v, (2.6, 2.6, .12)), 1., 3, .6), [(.48, (0, 0, 0, 1)), (.66, (1, 1, 1, 1))])
    tone = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', wipe, prep), .30), tone, (.38, .16, .02))
    pool = math_(nt, 'MULTIPLY', attr(nt, 'crease'), ramp(nt, noise(nt, v, .6, 3), [(.30, (.35, .35, .35, 1)), (.60, (1, 1, 1, 1))]))
    tone = mix(nt, math_(nt, 'MULTIPLY', pool, .34), tone, (.30, .13, .02))
    h, hair = skin_detail(nt, v)
    cross = noise(nt, stretch(nt, v, (.22, .22, 3.2)), 1.6, 3, .6)
    h = math_(nt, 'ADD', h, math_(nt, 'MULTIPLY', cross, .9))
    tone = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'cuticle'), .50), tone, (.80, .66, .52))
    infl = attr(nt, 'inflam'); gran = ramp(nt, attr(nt, 'gran'), [(.35, (0, 0, 0, 1)), (.6, (1, 1, 1, 1))])
    tone = mix(nt, math_(nt, 'MULTIPLY', infl, .88), tone, (.56, .08, .085))
    tone = mix(nt, math_(nt, 'MULTIPLY', gran, .9), tone, (.48, .03, .045))
    pus = math_(nt, 'MULTIPLY', ramp(nt, attr(nt, 'gran'), [(.80, (0, 0, 0, 1)), (.95, (1, 1, 1, 1))]), ramp(nt, noise(nt, v, 1.4, 3), [(.35, (0, 0, 0, 1)), (.55, (1, 1, 1, 1))]))
    tone = mix(nt, math_(nt, 'MULTIPLY', pus, .55), tone, (.80, .68, .36))
    crust = math_(nt, 'MULTIPLY', attr(nt, 'crust'), ramp(nt, noise(nt, v, 1.1, 4, .7), [(.42, (0, 0, 0, 1)), (.56, (1, 1, 1, 1))]))
    tone = mix(nt, math_(nt, 'MULTIPLY', crust, .6), tone, (.27, .045, .03))
    bed = attr(nt, 'bed')
    bedcol = ramp(nt, noise(nt, stretch(nt, v, (3, 3, .3)), .5, 3), [(.3, (.56, .17, .16)), (.7, (.68, .26, .23))])
    bedcol = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, noise(nt, v, 1.2, 4, .7), [(.45, (0, 0, 0, 1)), (.7, (1, 1, 1, 1))]), .45), bedcol, (.44, .07, .07))
    ooze = ramp(nt, math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, v, .35, 4, .6), .6), math_(nt, 'MULTIPLY', value(nt, 'blood'), .55)), [(.56, (0, 0, 0, 1)), (.68, (1, 1, 1, 1))])
    bedcol = mix(nt, math_(nt, 'MULTIPLY', ooze, attr(nt, 'side')), bedcol, BLOOD)
    tone = mix(nt, bed, tone, bedcol)
    ph = math_(nt, 'MULTIPLY', value(nt, 'phenol'), attr(nt, 'matrix'))
    tone = mix(nt, math_(nt, 'MULTIPLY', ph, .85), tone, (.80, .74, .70))
    # blood that wells up along the groove and runs down the side once the edge has been lifted and cut
    run = math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, stretch(nt, v, (1.6, .25, 1.6)), .55, 4, .6), .5), math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', value(nt, 'ooze'), attr(nt, 'oozem')), .75))
    wetb = ramp(nt, run, [(.57, (0, 0, 0, 1)), (.74, (1, 1, 1, 1))])
    tone = mix(nt, math_(nt, 'MULTIPLY', wetb, .92), tone, (.46, .012, .016))
    ridge = noise(nt, stretch(nt, v, (4, 4, .25)), 1.2, 3)
    height = math_(nt, 'ADD', math_(nt, 'MULTIPLY', h, math_(nt, 'SUBTRACT', 1., bed)), math_(nt, 'MULTIPLY', ridge, bed))
    height = math_(nt, 'SUBTRACT', height, math_(nt, 'MULTIPLY', crust, 1.5))
    wet = math_(nt, 'MAXIMUM', math_(nt, 'MAXIMUM', bed, wetb), math_(nt, 'MAXIMUM', gran, math_(nt, 'MULTIPLY', infl, .45)))
    sheen = math_(nt, 'MULTIPLY', noise(nt, v, 2.2, 4, .7), .22)
    rough = math_(nt, 'SUBTRACT', math_(nt, 'ADD', .40, sheen), math_(nt, 'MULTIPLY', wet, .34))
    nt.nodes.new('NodeReroute').name = 'wet'; nt.links.new(wet, nt.nodes['wet'].inputs[0])
    return tone, height, rough

def b_nail(nt):
    v = coord(nt, 'obj')
    c = ramp(nt, noise(nt, v, .2, 3), [(.3, (.50, .24, .21)), (.7, (.61, .33, .28))])
    c = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, noise(nt, stretch(nt, v, (5, 5, .25)), .6, 3), [(.45, (0, 0, 0, 1)), (.7, (1, 1, 1, 1))]), .22), c, (.72, .50, .44))
    c = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'lun'), .8), c, (.76, .62, .56))
    c = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'yel'), .68), c, (.70, .55, .27))
    c = mix(nt, attr(nt, 'free'), c, (.78, .73, .56))
    c = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'dirt'), .55), c, (.24, .16, .10))
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, sep.inputs[0])
    behind = math_(nt, 'GREATER_THAN', sep.outputs['Z'], value(nt, 'cutz', 99.))
    seep = math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, stretch(nt, v, (1.2, 1.2, .35)), .9, 4, .65), .5), math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', attr(nt, 'kerf'), value(nt, 'cutblood')), .8))
    seep = math_(nt, 'MULTIPLY', ramp(nt, seep, [(.60, (0, 0, 0, 1)), (.76, (1, 1, 1, 1))]), behind)
    nt.nodes.new('NodeReroute').name = 'seep'; nt.links.new(seep, nt.nodes['seep'].inputs[0])
    fleck = ramp(nt, voronoi(nt, v, .45), [(.0, (1, 1, 1, 1)), (.05, (0, 0, 0, 1))])
    c = mix(nt, math_(nt, 'MULTIPLY', fleck, .25), c, (.86, .80, .74))
    c = mix(nt, math_(nt, 'MULTIPLY', seep, .93), c, (.46, .012, .016))
    ridges = math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, stretch(nt, v, (9, 9, .10)), 1, 3), 1.6), math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, v, .8, 3), .4), math_(nt, 'MULTIPLY', noise(nt, stretch(nt, v, (.3, .3, 2.5)), 1, 2), .5)))
    return c, ridges, math_(nt, 'ADD', .17, math_(nt, 'MULTIPLY', noise(nt, v, 2.5, 4, .7), .22))

def b_nailcut(nt):
    v = coord(nt, 'obj')
    return ramp(nt, noise(nt, stretch(nt, v, (1, 6, 1)), 1, 3), [(.3, (.80, .74, .58)), (.7, (.92, .88, .74))]), noise(nt, v, 4, 2)

def b_sect(nt):
    v = coord(nt, 'obj')
    fat = ramp(nt, noise(nt, v, .3, 3), [(.3, (.86, .48, .20)), (.7, (.95, .64, .32))])
    cells = voronoi(nt, v, .55, 'DISTANCE_TO_EDGE')
    septa = ramp(nt, cells, [(.0, (1, 1, 1, 1)), (.07, (0, 0, 0, 1))])
    col = mix(nt, math_(nt, 'MULTIPLY', septa, .75), fat, (.94, .74, .64))
    col = mix(nt, attr(nt, 'bedz'), col, (.74, .30, .28))
    ds = math_(nt, 'DIVIDE', attr(nt, 'dskin'), 4.)
    col = mix(nt, ramp(nt, ds, [(.28, (1, 1, 1, 1)), (.48, (0, 0, 0, 1))]), col, (.90, .62, .52))
    de = math_(nt, 'DIVIDE', attr(nt, 'depi'), 4.)
    epi = ramp(nt, de, [(.07, (1, 1, 1, 1)), (.10, (0, 0, 0, 1))])
    col = mix(nt, epi, col, (.70, .47, .36))
    col = mix(nt, math_(nt, 'MULTIPLY', epi, math_(nt, 'MULTIPLY', attr(nt, 'plantar'), .7)), col, (.90, .78, .62))
    bx = math_(nt, 'ADD', math_(nt, 'DIVIDE', attr(nt, 'bone'), 4.), .5)
    canc = ramp(nt, voronoi(nt, v, 1.0, 'DISTANCE_TO_EDGE'), [(.0, (.88, .80, .64)), (.14, (.52, .13, .10))])
    col = mix(nt, ramp(nt, bx, [(.49, (1, 1, 1, 1)), (.51, (0, 0, 0, 1))]), col, (.93, .89, .79))
    col = mix(nt, ramp(nt, bx, [(.30, (1, 1, 1, 1)), (.33, (0, 0, 0, 1))]), col, canc)
    col = mix(nt, attr(nt, 'nrv'), col, (.94, .90, .72))
    col = mix(nt, attr(nt, 'ves'), col, (.50, .02, .03))
    col = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'infl'), value(nt, 'throb', 1.)), col, (.66, .05, .07))
    return col, math_(nt, 'ADD', noise(nt, v, 1.5, 4), math_(nt, 'MULTIPLY', cells, 1.5))

def b_drape(nt):
    v = coord(nt, 'uv')
    wx = noise(nt, stretch(nt, v, (9, 9, .4)), 1, 2); wz = noise(nt, stretch(nt, v, (.4, .4, 9)), 1, 2)
    c = ramp(nt, noise(nt, v, .05, 4), [(.3, (.05, .18, .28)), (.7, (.085, .26, .37))])
    st = ramp(nt, noise(nt, v, .11, 4, .65), [(.60, (0, 0, 0, 1)), (.70, (1, 1, 1, 1))])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, sep.inputs[0])
    rx = math_(nt, 'DIVIDE', sep.outputs['X'], 40.); rz = math_(nt, 'DIVIDE', sep.outputs['Y'], 46.)
    near = ramp(nt, math_(nt, 'ADD', math_(nt, 'MULTIPLY', rx, rx), math_(nt, 'MULTIPLY', rz, rz)), [(.5, (1, 1, 1, 1)), (1.5, (0, 0, 0, 1))])
    c = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', st, near), .55), c, (.42, .20, .04))
    spot = ramp(nt, voronoi(nt, v, .16), [(.0, (1, 1, 1, 1)), (.07, (0, 0, 0, 1))])
    c = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', spot, near), .8), c, (.22, .012, .016))
    crinkle = math_(nt, 'ADD', math_(nt, 'MULTIPLY', voronoi(nt, v, .12, 'DISTANCE_TO_EDGE'), 3.), noise(nt, v, .25, 4))
    return c, math_(nt, 'ADD', math_(nt, 'ADD', wx, wz), crinkle)

def b_cotton(nt):
    v = coord(nt, 'obj')
    return ramp(nt, noise(nt, v, .8, 4), [(.3, (.80, .79, .74)), (.7, (.95, .94, .90))]), math_(nt, 'ADD', noise(nt, stretch(nt, v, (3, 3, .4)), 2, 4), noise(nt, v, 6, 2))

def b_wood(nt):
    v = coord(nt, 'obj')
    return ramp(nt, noise(nt, stretch(nt, v, (6, 6, .05)), 1, 3), [(.3, (.66, .50, .30)), (.7, (.82, .68, .46))]), noise(nt, stretch(nt, v, (8, 8, .1)), 1, 2)

def film(name, tint, base, fres, rough=.12):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, N_, L_ = nodes(m)
    N_.remove(N_['Principled BSDF'])
    tr = N_.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tint, 1)
    gl = N_.new('ShaderNodeBsdfPrincipled'); gl.inputs['Roughness'].default_value = rough; gl.inputs['Base Color'].default_value = (*tint, 1)
    lw = N_.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .35
    mul = N_.new('ShaderNodeMath'); mul.operation = 'MULTIPLY_ADD'; mul.inputs[1].default_value = fres; mul.inputs[2].default_value = base
    L_.new(lw.outputs['Facing'], mul.inputs[0])
    mx = N_.new('ShaderNodeMixShader'); L_.new(mul.outputs[0], mx.inputs[0]); L_.new(tr.outputs[0], mx.inputs[1]); L_.new(gl.outputs[0], mx.inputs[2])
    L_.new(mx.outputs[0], N_['Material Output'].inputs['Surface']); return m

def mats():
    M['toe'] = material('Prepared toe skin', None, rough=.5, sss=.8, sss_scale=1.3, coat=.2, coat_rough=.2, sheen=.25, build=b_toe, bump_strength=.6, bump_dist=.22)
    nt = M['toe'].node_tree; p = nt.nodes['Principled BSDF']
    nt.links.new(math_(nt, 'ADD', .18, math_(nt, 'MULTIPLY', nt.nodes['wet'].outputs[0], .8)), p.inputs['Coat Weight'])
    p.inputs['Coat Roughness'].default_value = .09
    M['nail'] = material('Nail plate', None, rough=.24, sss=.3, sss_scale=.9, sss_radius=(1, .5, .35), coat=.5, coat_rough=.14, build=b_nail, bump_strength=.6, bump_dist=.22)
    M['nailcut'] = material('Nail plate edge', None, rough=.45, sss=.5, sss_radius=(1, .8, .5), build=b_nailcut, bump_strength=.3, bump_dist=.1)
    M['sect'] = material('Transverse section of the toe', None, rough=.36, sss=0., coat=.4, coat_rough=.14, build=b_sect, bump_strength=.3, bump_dist=.25)
    nt = M['sect'].node_tree; N_, L_ = nt.nodes, nt.links
    mx = N_.new('ShaderNodeMixShader'); tr = N_.new('ShaderNodeBsdfTransparent')
    L_.new(math_(nt, 'GREATER_THAN', attr(nt, 'sd'), 0.), mx.inputs[0]); L_.new(N_['Principled BSDF'].outputs[0], mx.inputs[1]); L_.new(tr.outputs[0], mx.inputs[2])
    L_.new(mx.outputs[0], N_['Material Output'].inputs['Surface'])
    M['drape'] = material('Slate surgical drape', None, rough=.62, sheen=.4, build=b_drape, bump_strength=.9, bump_dist=.6, spec=.4)
    M['cotton'] = material('Cotton tip', None, rough=.9, sheen=.7, sss=.4, sss_radius=(1, 1, 1), build=b_cotton, bump_strength=.9, bump_dist=.35)
    M['wood'] = material('Applicator stick', None, rough=.6, build=b_wood, bump_strength=.3, bump_dist=.1)
    M['barrel'] = film('Clear syringe barrel', (.90, .94, .95), .10, .5, .12)
    M['hub'] = material('Needle hub', (.20, .45, .70), rough=.3, sss=.3, sss_radius=(1, 1, 1), coat=.3)
    M['rod'] = material('Plunger rod', (.86, .87, .86), rough=.35, sss=.3, sss_radius=(1, 1, 1))
    M['rubber'] = material('Plunger stopper', (.025, .025, .03), rough=.5)
    with bpy.data.libraries.load(LIB) as (src, dst):
        dst.materials = ['Library satin steel']
    M['steel'] = dst.materials[0]

# ---------------------------------------------------------------- toe
def thetas(k=560):
    th = np.linspace(0, math.tau, 20001)[:-1]
    c, s = np.cos(th), np.sin(th)
    x = K.A0 * np.sign(c) * np.abs(c) ** (2 / K.N_EXP); y = np.where(s > 0, K.BD, K.BPL) * np.sign(s) * np.abs(s) ** (2 / K.N_EXP)
    ds = np.hypot(np.diff(x, append=x[:1]), np.diff(y, append=y[:1]))
    w = 1 + 2.5 * ((y > 0) & (np.abs(x) > 6) & (np.abs(x) < 12.4)) + .6 * ((y > 0) & (np.abs(x) <= 6))
    cum = np.concatenate([[0], np.cumsum(ds * w)])
    return np.interp(np.arange(k) * cum[-1] / k, cum[:-1], th)

TH = thetas()

def zrows(zmax):
    z = np.concatenate([np.arange(-52, -30, 1.), np.arange(-30, -18, .25), np.arange(-18, -14, .5), np.arange(-14, 10, .14),
                        10 + (K.Z_TIP - .012 - 10) * np.sin(np.linspace(0, math.pi / 2, 24)[1:])])
    if zmax is not None: z = np.append(z[z < zmax - .03], zmax)
    return z

def toe(name, coll, zmax=None, keys=True):
    z = zrows(zmax); k, nz = len(TH), len(z)
    c, s = np.cos(TH), np.sin(TH)
    cx = (np.sign(c) * np.abs(c) ** (2 / K.N_EXP))[:, None]; sy = (np.sign(s) * np.abs(s) ** (2 / K.N_EXP))[:, None]
    Z = np.broadcast_to(z[None, :], (k, nz)).copy()
    X = K.half_width(z)[None, :] * cx
    Y0 = np.where(sy > 0, K.dorsal_b(z)[None, :] * sy, K.plantar_b(z)[None, :] * sy)
    wd = np.broadcast_to(sstep(0., .5, sy), (k, nz))
    Y = Y0 + K.relief(X, Z) * wd
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    idx = np.arange(k * nz).reshape(k, nz)
    faces = []
    a = idx[:, :-1]; b = np.roll(idx, -1, 0)[:, :-1]; cc = np.roll(idx, -1, 0)[:, 1:]; d = idx[:, 1:]
    faces = np.stack([a, d, cc, b], -1).reshape(-1, 4).tolist()
    if zmax is None:
        P = np.vstack([P, [[0, 0, K.Z_TIP]]]); tip = len(P) - 1
        faces += [(int(idx[i, -1]), tip, int(idx[(i + 1) % k, -1])) for i in range(k)]
    XR = X; X = X / K.narrow(Z)
    win = K.window(X, Z) * wd
    strip = sstep(K.SEAM - .1, K.SEAM + .1, X)
    at = dict(bed=win, side=win * strip,
              matrix=strip * (1 - sstep(K.z_prox(X) + 2.5, K.z_prox(X) + 4.5, Z)) * sstep(K.z_prox(X) - 1.5, K.z_prox(X) - .3, Z) * wd * (1 - sstep(9.3, 10.2, np.abs(X))),
              inflam=np.clip(np.exp(-((X - 10.0) / 3.0) ** 2) * K.fold_span(Z) + .45 * np.exp(-((X - 9.5) / 5) ** 2 - ((Z - 2) / 9) ** 2), 0, 1) * wd * (1 - win),
              gran=K.granulation(X, Z) * wd * (1 - win), cuticle=np.exp(-((Z - K.z_prox(X) + .35) / .45) ** 2) * (1 - sstep(8, 8.6, np.abs(X))) * wd,
              plantar=np.broadcast_to(1 - sstep(-.3, .3, sy), (k, nz)),
              crease=np.clip(sum(np.exp(-((Z - zk + .7 * np.sin(XR / 2.6 + zk)) / .42) ** 2) for zk in (-20.6, -23.0, -25.4, -27.6))
                             + np.exp(-((np.abs(X) - 8.75) / .55) ** 2) * K.fold_span(Z) + .8 * np.exp(-((Z - K.z_prox(X) + .25) / .4) ** 2) * (np.abs(X) < 8.6), 0, 1) * wd,
              crust=np.exp(-((X - 8.75) / .5) ** 2) * sstep(-5, -1, Z) * (1 - sstep(4.5, 7.5, Z)) * wd,
              oozem=np.clip(np.exp(-((X - 8.9) / 1.2) ** 2) * sstep(-8, -5, Z) * (1 - sstep(8, 10.5, Z))
                            + .45 * sstep(8.6, 9.6, X) * (1 - sstep(10.2, 11.6, X)) * np.exp(-((Z - 4.5) / 3.2) ** 2) + .6 * np.exp(-((X - 6.5) / 2.5) ** 2 - ((Z - 9.2) / 1.5) ** 2), 0, 1))
    at = {n: (np.append(v.ravel(), 0) if zmax is None else v.ravel()) for n, v in at.items()}
    ob = make(name, P, faces, [M['toe']], [0] * len(faces), coll, attrs=at)
    if keys:
        def key(nm, dX=0, dY=0, dZ=0):
            Q = np.stack([XR + dX, Y + dY, Z + dZ], -1).reshape(-1, 3)
            if zmax is None: Q = np.vstack([Q, [[0, 0, K.Z_TIP]]])
            add_key(ob, nm, Q)
        fold = np.exp(-((X - 9.9) / 1.7) ** 2) * K.fold_span(Z) * wd * sstep(8.2, 8.8, X)
        key('press', dX=1.25 * fold, dY=-.5 * fold)
        cz = np.exp(-((Z - K.z_prox(X)) / 1.3) ** 2) * sstep(1.5, 3.5, X) * (1 - sstep(8.6, 9.6, X)) * wd * (1 - win)
        key('cuticle', dZ=-1.0 * cz, dY=.25 * cz)
        tent = np.exp(-((X - 6.3) / 2.2) ** 2 - ((Z + 8.6) / 2.4) ** 2) * wd
        key('tent', dY=1.7 * tent * (1 - win * .8))
        key('tentcut', dY=1.3 * np.exp(-((X - K.SEAM) / 1.6) ** 2 - ((Z + 8.4) / 2.2) ** 2) * wd * (1 - win * .8))
        for nm, x0 in (('wheal1', -9.5), ('wheal2', 9.5)):
            key(nm, dY=1.1 * np.exp(-(((X - x0) / 4.2) ** 2 + ((Z + 34) / 5) ** 2)) * wd)
        key('settle', dX=-.45 * fold, dY=-.35 * fold)
    return ob, (X[:, -1], Y[:, -1])

def nail_attrs(P):
    z = P[:, 2]; x = P[:, 0] / K.narrow(z)
    return dict(free=sstep(K.z_dist(x) + .1, K.z_dist(x) + .8, z), dirt=np.exp(-((z - K.z_dist(x) - .05) / .28) ** 2), kerf=np.exp(-((x - K.SEAM) / .75) ** 2), lun=1 - sstep(K.z_prox(x) + 2.0 - 1.6 * (x / K.NAIL_W) ** 2, K.z_prox(x) + 3.0 - 1.6 * (x / K.NAIL_W) ** 2, z),
                yel=sstep(5.0, 8.5, x) * (.6 + .4 * sstep(-6, 6, z)))

def nail(name, x0, x1, coll, zmax=None):
    xs = np.arange(x0, x1 + 1e-6, .11); xs[-1] = x1
    z1 = K.Z_FREE if zmax is None else zmax
    zs = np.append(np.arange(K.Z_ROOT, z1 - .05, .22), z1)
    def edge(X, Z):
        # rounded free corner on the healthy side; the ingrown corner keeps its spike
        if zmax is not None: return X, Z
        r = np.clip((Z - (K.Z_FREE - 3.2)) / 3.2, 0, 1)
        lim = -K.NAIL_W - .25 + 2.8 * (1 - np.sqrt(1 - r * r))
        X = np.maximum(X, lim) if x0 < -1 else X
        Z = Z - .9 * (X / K.NAIL_W) ** 2 * sstep(3, K.Z_FREE, Z)
        return X * K.narrow(Z), Z
    top = lambda X, Z: K.nail_top(X, Z)
    bot = lambda X, Z: K.bed_y(X, Z)
    ob, P, side, lay = slab(name, xs, zs, top, bot, [M['nail'], M['nailcut'], M['nailcut'], M['nail']], coll, warp=edge)
    for n, v in nail_attrs(P).items():
        a = ob.data.attributes.new(n, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(v, 'f'))
    return ob

# ---------------------------------------------------------------- section face
def bone_section():
    v = np.array([[float(q) for q in l.split()[1:4]] for l in open(BP3D) if l.startswith('v ')])
    f = [[int(q.split('/')[0]) - 1 for q in l.split()[1:]] for l in open(BP3D) if l.startswith('f ')]
    c = v - v.mean(0); w, U = np.linalg.eigh(np.cov(c.T))
    zax = -U[:, 2] if U[1, 2] > 0 else U[:, 2]          # distal is anterior (negative Y in BodyParts3D)
    yax = U[:, 0] if U[2, 0] > 0 else -U[:, 0]          # dorsal is up
    xax = np.cross(yax, zax)
    q = np.stack([c @ xax, c @ yax, c @ zax], 1)
    q[:, 2] += 8.0 - q[:, 2].max()                      # tuft just short of the free edge
    me = bpy.data.meshes.new('Distal phalanx (BodyParts3D FJ3182)'); me.from_pydata(q.tolist(), [], f)
    ob = bpy.data.objects.new(me.name, me); COL['COMMON'].objects.link(ob)
    ob.modifiers.new('s', 'SUBSURF').levels = 2
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); bm = bmesh.new(); bm.from_mesh(ev.to_mesh())
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, K.ZS), plane_no=(0, 0, 1))
    pts = np.array([p.co[:2] for p in cut['geom_cut'] if isinstance(p, bmesh.types.BMVert)]); bm.free()
    pts[:, 0] -= pts[:, 0].mean()
    cen = pts.mean(0); pts = pts[np.argsort(np.arctan2(pts[:, 1] - cen[1], pts[:, 0] - cen[0]))]
    top = pts[np.abs(pts[:, 0]) < 2.5][:, 1].max()
    dy = float(K.bed_y(0, K.ZS)) - 1.7 - top
    pts[:, 1] += dy
    ob.hide_render = True; ob.hide_viewport = True
    S['bone_section'] = [float(pts[:, 0].min()), float(pts[:, 0].max()), float(pts[:, 1].min()), float(pts[:, 1].max())]
    return pts

def poly_sdf(p, poly):
    """Signed distance (negative inside) from points p to a closed polygon."""
    a = poly; b = np.roll(poly, -1, 0); out = np.empty(len(p))
    for i in range(0, len(p), 4000):
        q = p[i:i + 4000, None, :]
        ab = (b - a)[None]; t = np.clip(((q - a[None]) * ab).sum(-1) / (ab ** 2).sum(-1), 0, 1)
        d = np.linalg.norm(q - (a[None] + t[..., None] * ab), axis=-1).min(1)
        x, y = q[..., 0], q[..., 1]
        cross = ((a[None, :, 1] > y) != (b[None, :, 1] > y)) & (x < (b[None, :, 0] - a[None, :, 0]) * (y - a[None, :, 1]) / (b[None, :, 1] - a[None, :, 1] + 1e-12) + a[None, :, 0])
        out[i:i + 4000] = np.where(cross.sum(1) % 2 == 1, -d, d)
    return out

def section_face(outline, bone):
    """Fine regular grid over the cut plane; the shader cuts it to the toe outline with the interpolated signed distance."""
    ox, oy = outline; O = np.stack([ox, oy], 1)
    xs = np.arange(-15.5, 15.51, .11); ys = np.arange(-13.2, 12.61, .11)
    X, Y = np.meshgrid(xs, ys, indexing='ij'); P2 = np.stack([X.ravel(), Y.ravel()], 1)
    sd = poly_sdf(P2, O)
    idx = np.arange(len(P2)).reshape(X.shape); S2 = sd.reshape(X.shape)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
    keep = np.minimum(np.minimum(S2[:-1, :-1], S2[1:, :-1]), np.minimum(S2[1:, 1:], S2[:-1, 1:])) < .05
    faces = np.stack([a[keep], b[keep], c[keep], d[keep]], -1)
    used = np.unique(faces); remap = np.full(len(P2), -1); remap[used] = np.arange(len(used))
    faces = remap[faces].tolist(); P2 = P2[used]; sd = sd[used]
    dskin = np.clip(-sd, 0, None)
    x, y = P2[:, 0], P2[:, 1]
    plantar = 1 - sstep(-4, 1, y)
    tipx, tipy = K.NAIL_EDGE, float(K.bed_y(K.NAIL_EDGE, K.ZS)) + .3
    bedz = (1 - sstep(K.NAIL_W - .4, K.NAIL_EDGE + .6, np.abs(x))) * sstep(-.5, 1.0, y) * (1 - sstep(1.6, 3.0, dskin)) * (np.abs(x) < K.NAIL_EDGE + 1)
    spots = lambda pts, r: np.clip(sum(np.exp(-(((x - px) / r) ** 2 + ((y - py) / r) ** 2) ** 2) for px, py in pts), 0, 1)
    at = dict(sd=sd, dskin=dskin, depi=dskin / (1 + 2.4 * plantar), plantar=plantar, bone=poly_sdf(P2, bone), bedz=bedz,
              infl=np.clip(1.15 * np.exp(-(((x - tipx) / 3.0) ** 2 + ((y - tipy) / 2.6) ** 2)), 0, 1),
              ves=spots([(-8.6, -4.6), (8.6, -4.6), (-9.6, 2.4), (9.9, 2.2)], .55), nrv=spots([(-7.2, -5.6), (7.2, -5.6)], .62))
    P = np.column_stack([x, y, np.full(len(x), K.ZS)])
    ob = make('Section face', P, faces, [M['sect']], [0] * len(faces), 'SECT', attrs=at)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0]); bm.to_mesh(ob.data); bm.free()
    return ob

# ---------------------------------------------------------------- drape
def drape_y(x, z):
    far = np.clip((np.hypot(np.abs(x), np.clip(np.abs(z + 16) - 30, 0, None)) - 10) / 16, 0, 1)
    wr = (.95 * np.sin(x / 7.5 + 1.1 * np.sin(z / 19)) + .55 * np.sin(z / 6.3 + x / 23) + .3 * np.sin((x + z) / 3.1)) * far
    base = -11.2 - 1.2 * far + wr
    w = 17 + 48 * sstep(-42, -64, z); h = 10.1 + 11 * sstep(-44, -95, z)
    dome = -12.4 + (h + 12.4) * np.sqrt(np.clip(1 - (x / w) ** 2, 0, 1)) + .35 * np.sin(x / 2.3 + z / 4.1)
    ze = z - 5.5 * np.clip(np.abs(x) / 13, 0, 1.6) ** 2          # the opening in the drape is rounded: its edge runs further down the sides of the toe
    k = sstep(-38.5, -41.5, ze)
    return np.maximum(base, (dome + 2.2) * k + base * (1 - k))

def drape():
    xs = np.arange(-80, 80.1, 1.1); zs = np.arange(-125, 85.1, 1.1)
    X, Z = np.meshgrid(xs, zs, indexing='ij'); Y = drape_y(X, Z)
    P = np.stack([X, Y, Z], -1).reshape(-1, 3); nx, nz = X.shape
    idx = np.arange(nx * nz).reshape(nx, nz)
    faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4).tolist()
    ob = make('Surgical drape', P, faces, [M['drape']], [0] * len(faces), 'COMMON', uv=[(p[0] / 100, p[2] / 100) for p in P])
    ob.modifiers.new('s', 'SUBSURF').levels = 1; ob.modifiers['s'].render_levels = 1

# ---------------------------------------------------------------- instruments
def rig(name):
    e = bpy.data.objects.new(name, None); COL['TOOLS'].objects.link(e); return e

def adopt(ob, parent, mm=True):
    for c in list(ob.users_collection): c.objects.unlink(ob)
    COL['TOOLS'].objects.link(ob); ob.parent = parent
    if mm: ob.scale = (MM, MM, MM)

def tools():
    import instruments as I
    names = ['Needle holder near half', 'Needle holder far half', 'Straight dental elevator']
    with bpy.data.libraries.load(LIB) as (src, dst):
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

def lights():
    w = bpy.data.worlds.new('OR'); S.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; L = nt.links
    bg = N['Background']; env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(HDRI)
    L.new(env.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = .07
    dark = N.new('ShaderNodeBackground'); dark.inputs['Color'].default_value = (.012, .006, .008, 1); dark.inputs['Strength'].default_value = 1
    lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader')
    L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(dark.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N['World Output'].inputs['Surface'])
    for nm, size, col in (('Key', .16, (1, .95, .87)), ('Rim', .10, (.80, .90, 1)), ('Fill', .30, (1, .93, .88))):
        d = bpy.data.lights.new(nm, 'AREA'); d.size = size; d.color = col; d.shape = 'DISK'
        o = bpy.data.objects.new(nm, d); COL['RIG'].objects.link(o)
    cam = bpy.data.cameras.new('Camera'); co = bpy.data.objects.new('Camera', cam); COL['RIG'].objects.link(co); S.camera = co
    cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 36; cam.clip_start = .01; cam.clip_end = 5
    cam.dof.use_dof = True
    S.render.engine = 'CYCLES'
    S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
    S.render.fps = 30; S.frame_start = 0; S.frame_end = 899

mats()
toe('Toe', 'FIELD')
nail('Nail plate', -K.NAIL_W - .25, K.SEAM, 'FIELD')
nail('Nail strip', K.SEAM, K.NAIL_EDGE, 'FIELD')
ob, outline = toe('Toe section', 'SECT', zmax=K.ZS, keys=False)
section_face(outline, bone_section())
nail('Nail plate section', -K.NAIL_W - .25, K.SEAM, 'SECT', zmax=K.ZS + .04)   # just proud of the section face, so the two never share a plane
nail('Nail strip section', K.SEAM, K.NAIL_EDGE, 'SECT', zmax=K.ZS + .04)
drape()
tools()
lights()
bpy.ops.wm.save_as_mainfile(filepath=HERE + '/ingrown.blend')
print('BUILD OK', {c: len(COL[c].objects) for c in COL}, S['bone_section'][:])
