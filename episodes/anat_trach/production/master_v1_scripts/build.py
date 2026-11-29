"""Build the registered tracheostomy scene: a full operative field (SURG) and a midsagittal
half section (SECT) on one local frame. Run: Blender -b --factory-startup -P build.py"""
import math
import os
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as K
from common import sstep, field, tr_out, G

WORK = '/Users/isaac/projects/verdict-kr/work'
BP3D = WORK + '/research/anatomy3d/bodyparts3d_4.0/obj/isa_BP3D_4.0_obj_99/'
WISDOM = WORK + '/episodes/anat_wisdom/astra_surgery/draft5/surgery_draft5.blend'
HDRI = WORK + '/anat_kit/assets/studio_small_09_2k.exr'
MM = .001

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = {}
for n in ('SURG', 'SECT', 'EXT', 'DEVICE', 'TOOLS', 'RIG'):
    COL[n] = bpy.data.collections.new(n); S.collection.children.link(COL[n])

# ---------------------------------------------------------------- materials
def nodes(m):
    nt = m.node_tree
    return nt, nt.nodes, nt.links

def coord(nt, kind):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'
    nt.links.new(tc.outputs['UV' if kind == 'uv' else 'Object'], sc.inputs[0])
    sc.inputs['Scale'].default_value = 100 if kind == 'uv' else 1000
    return sc.outputs[0]

def stretch(nt, v, s):
    n = nt.nodes.new('ShaderNodeVectorMath'); n.operation = 'MULTIPLY'
    nt.links.new(v, n.inputs[0]); n.inputs[1].default_value = s
    return n.outputs[0]

def noise(nt, v, scale, detail=4, rough=.55):
    n = nt.nodes.new('ShaderNodeTexNoise'); nt.links.new(v, n.inputs['Vector'])
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    return n.outputs['Fac']

def voronoi(nt, v, scale, feature='F1', rand=1.0):
    n = nt.nodes.new('ShaderNodeTexVoronoi'); n.feature = feature
    nt.links.new(v, n.inputs['Vector']); n.inputs['Scale'].default_value = scale
    n.inputs['Randomness'].default_value = rand
    return n.outputs['Distance']

def ramp(nt, fac, stops, interp='LINEAR'):
    n = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(fac, n.inputs['Fac'])
    cr = n.color_ramp; cr.interpolation = interp
    cr.elements.remove(cr.elements[1])
    for k, (p, c) in enumerate(stops):
        e = cr.elements[0] if k == 0 else cr.elements.new(p)
        e.position = p; e.color = (*c, 1) if len(c) == 3 else c
    return n.outputs['Color']

def mix(nt, fac, a, b, mode='MIX'):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
    for sock, val in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if hasattr(val, 'is_output'): nt.links.new(val, sock)
        elif isinstance(val, (int, float)): sock.default_value = val
        else: sock.default_value = (*val, 1)
    return n.outputs[2]

def attr(nt, name):
    n = nt.nodes.new('ShaderNodeAttribute'); n.attribute_name = name
    return n.outputs['Fac']

def math_(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for sock, val in ((n.inputs[0], a), (n.inputs[1], b)):
        if val is None: continue
        if hasattr(val, 'is_output'): nt.links.new(val, sock)
        else: sock.default_value = val
    return n.outputs[0]

def material(name, base, rough=.4, sss=0., sss_scale=1.2, coat=0., coat_rough=.07, trans=0., metal=0.,
             spec=.5, bump=None, bump_strength=.3, bump_dist=.2, sheen=0., ior=1.45, emit=None, build=None,
             sss_radius=(1, .35, .2)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt, N, L = nodes(m)
    p = N['Principled BSDF']
    I = p.inputs
    I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    I['Subsurface Weight'].default_value = sss; I['Subsurface Scale'].default_value = sss_scale * MM
    I['Subsurface Radius'].default_value = sss_radius
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = coat_rough
    I['Transmission Weight'].default_value = trans; I['IOR'].default_value = ior
    I['Specular IOR Level'].default_value = spec; I['Sheen Weight'].default_value = sheen
    col = base; height = None; rtex = None
    if build:
        res = build(nt); col, height = res[0], res[1]; rtex = res[2] if len(res) > 2 else None
        vo = coord(nt, 'obj')
        micro = ramp(nt, noise(nt, vo, 3.2, 5, .7), [(.25, (.80, .80, .80, 1)), (.75, (1.12, 1.12, 1.12, 1))])
        col = mix(nt, 1., col, micro, 'MULTIPLY')
        height = math_(nt, 'ADD', height, math_(nt, 'MULTIPLY', noise(nt, vo, 5.5, 3, .6), .35 if coat >= .5 else .15))
        if rtex is None:
            rtex = math_(nt, 'ADD', rough * .7, math_(nt, 'MULTIPLY', noise(nt, vo, 1.3, 4, .6), rough * .6))
        L.new(rtex, I['Roughness'])
    if hasattr(col, 'is_output'): L.new(col, I['Base Color'])
    else: I['Base Color'].default_value = (*col, 1)
    if emit:
        I['Emission Color'].default_value = (*emit[0], 1); I['Emission Strength'].default_value = emit[1]
    if height is not None:
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump_strength
        b.inputs['Distance'].default_value = bump_dist * MM
        L.new(height, b.inputs['Height']); L.new(b.outputs[0], I['Normal'])
        if coat: L.new(b.outputs[0], I['Coat Normal'])
    return m

def value(nt, name, v=0.):
    n = nt.nodes.new('ShaderNodeValue'); n.name = name; n.label = name; n.outputs[0].default_value = v
    return n.outputs[0]

def skin_detail(nt, v, k=1.):
    """Pores, fine creases and vellus-hair streaks as height; freckles and capillary mottling as colour."""
    pores = voronoi(nt, v, 2.2 * k)
    fine = noise(nt, v, 1.1 * k, 6, .7)
    lines = noise(nt, stretch(nt, v, (.35, .35, 2.6)), 1.5 * k, 3)
    hair = ramp(nt, noise(nt, stretch(nt, v, (7, 7, .22)), 1.0 * k, 2, .4), [(.60, (0, 0, 0, 1)), (.68, (1, 1, 1, 1))])
    h = math_(nt, 'ADD', math_(nt, 'ADD', math_(nt, 'MULTIPLY', pores, .9), math_(nt, 'MULTIPLY', hair, .35)),
              math_(nt, 'ADD', math_(nt, 'MULTIPLY', fine, .6), math_(nt, 'MULTIPLY', lines, .6)))
    return h, hair

def b_skin_any(blood):
    def build(nt):
        v = coord(nt, 'uv')
        tone = ramp(nt, noise(nt, v, .10, 5, .65), [(.25, (.44, .26, .19)), (.5, (.58, .37, .28)), (.75, (.67, .45, .34))])
        red = ramp(nt, noise(nt, v, .45, 4, .7), [(.45, (0, 0, 0, 1)), (.72, (1, 1, 1, 1))])
        tone = mix(nt, math_(nt, 'MULTIPLY', red, .40), tone, (.66, .24, .20))
        frk = ramp(nt, voronoi(nt, v, .35), [(.0, (1, 1, 1, 1)), (.10, (0, 0, 0, 1))])
        tone = mix(nt, math_(nt, 'MULTIPLY', frk, .35), tone, (.36, .20, .13))
        iod = ramp(nt, noise(nt, stretch(nt, v, (1, 1, .55)), .045, 4, .6), [(.18, (.55, .55, .55, 1)), (.55, (1, 1, 1, 1))])
        tone = mix(nt, math_(nt, 'MULTIPLY', iod, .80), tone, (.62, .30, .035))
        h, hair = skin_detail(nt, v)
        tone = mix(nt, math_(nt, 'MULTIPLY', hair, .10), tone, (.80, .68, .52))
        if blood:
            sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, sep.outputs[0].node.inputs[0])
            ax = math_(nt, 'DIVIDE', math_(nt, 'ABSOLUTE', sep.outputs['X']), 100.)
            amt = value(nt, 'blood'); front = value(nt, 'front', 99.)
            behind = math_(nt, 'GREATER_THAN', sep.outputs['Y'], front)
            edge = ramp(nt, math_(nt, 'ADD', ax, math_(nt, 'MULTIPLY', noise(nt, v, .9, 3), .016)), [(.022, (1, 1, 1, 1)), (.048, (0, 0, 0, 1))])
            run = ramp(nt, noise(nt, stretch(nt, v, (.10, .10, 1.3)), 1, 3, .5), [(.50, (0, 0, 0, 1)), (.58, (1, 1, 1, 1))])
            reach = ramp(nt, ax, [(.04, (1, 1, 1, 1)), (.30, (0, 0, 0, 1))])
            inlen = ramp(nt, math_(nt, 'DIVIDE', math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', sep.outputs['Y'], 2.)), 100.), [(.11, (1, 1, 1, 1)), (.15, (0, 0, 0, 1))])
            m = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', math_(nt, 'MAXIMUM', edge, math_(nt, 'MULTIPLY', run, reach)), inlen), math_(nt, 'MULTIPLY', amt, behind))
            tone = mix(nt, m, tone, (.20, .003, .006))
            return tone, h, math_(nt, 'SUBTRACT', .52, math_(nt, 'MULTIPLY', m, .40))
        return tone, h
    return build

def b_skin_ext(nt):
    v = coord(nt, 'obj')
    tone = ramp(nt, noise(nt, v, .05, 5), [(.3, (.58, .37, .28)), (.7, (.70, .47, .36))])
    red = ramp(nt, noise(nt, v, .2, 3), [(.45, (0, 0, 0, 1)), (.75, (1, 1, 1, 1))])
    tone = mix(nt, math_(nt, 'MULTIPLY', red, .34), tone, (.66, .26, .22))
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, sep.inputs[0])
    dz = math_(nt, 'DIVIDE', math_(nt, 'SUBTRACT', sep.outputs['Z'], 2.), 34.); dx = math_(nt, 'DIVIDE', sep.outputs['X'], 42.)
    r2 = math_(nt, 'ADD', math_(nt, 'MULTIPLY', dz, dz), math_(nt, 'MULTIPLY', dx, dx))
    prep = ramp(nt, math_(nt, 'ADD', r2, math_(nt, 'MULTIPLY', noise(nt, v, .06, 3), .5)), [(.75, (1, 1, 1, 1)), (1.25, (0, 0, 0, 1))])
    tone = mix(nt, math_(nt, 'MULTIPLY', prep, .80), tone, (.62, .30, .035))
    frk = ramp(nt, voronoi(nt, v, .3), [(.0, (1, 1, 1, 1)), (.10, (0, 0, 0, 1))])
    tone = mix(nt, math_(nt, 'MULTIPLY', frk, .3), tone, (.36, .20, .13))
    h, hair = skin_detail(nt, v)
    tone = mix(nt, math_(nt, 'MULTIPLY', hair, .10), tone, (.80, .68, .52))
    return tone, h

def b_glove(nt):
    v = coord(nt, 'obj')
    c = ramp(nt, noise(nt, v, .08, 3), [(.3, (.80, .76, .62)), (.7, (.88, .85, .72))])
    return c, math_(nt, 'ADD', noise(nt, stretch(nt, v, (.25, 1.6, 1.6)), 1, 3), math_(nt, 'MULTIPLY', noise(nt, v, 3, 2), .2))

def b_gown(nt):
    v = coord(nt, 'obj')
    return ramp(nt, noise(nt, v, .03, 3), [(.3, (.05, .17, .25)), (.7, (.08, .24, .33))]), math_(nt, 'ADD', noise(nt, stretch(nt, v, (6, 6, .4)), 1, 2), noise(nt, stretch(nt, v, (.4, .4, 6)), 1, 2))

def b_dermis(nt):
    v = coord(nt, 'uv')
    lay = attr(nt, 'lay')
    c = ramp(nt, lay, [(0, (.80, .50, .38)), (.55, (.86, .60, .55)), (.86, (.78, .36, .32)), (.97, (.60, .36, .27))])
    c = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, noise(nt, v, .9, 3), [(.38, (0, 0, 0, 1)), (.62, (1, 1, 1, 1))]), .85), c, (.36, .01, .012))
    return c, noise(nt, v, 1.5, 4)

BLOOD = (.20, .004, .007)

def pooled(nt, v, c, amount=.9, bias=.55):
    """Dark blood gathering in the low, caudal part of the wound and in crevices."""
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, sep.inputs[0])
    low = math_(nt, 'MULTIPLY', ramp(nt, math_(nt, 'DIVIDE', math_(nt, 'SUBTRACT', 6., sep.outputs['Y']), 26.), [(0, (0, 0, 0, 1)), (1, (1, 1, 1, 1))]), bias)
    m = ramp(nt, math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, v, .13, 4, .6), .75), low), [(.56, (0, 0, 0, 1)), (.68, (1, 1, 1, 1))])
    return mix(nt, math_(nt, 'MULTIPLY', m, amount), c, BLOOD)

def b_fat(nt):
    v = coord(nt, 'uv')
    cell = voronoi(nt, v, .42, 'SMOOTH_F1')
    c = ramp(nt, cell, [(.05, (.93, .72, .30)), (.5, (.90, .62, .22)), (.85, (.74, .36, .20))])
    c = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, noise(nt, v, .22, 4), [(.44, (0, 0, 0, 1)), (.66, (1, 1, 1, 1))]), .72), c, (.40, .015, .015))
    h = math_(nt, 'SUBTRACT', 1, cell)
    return pooled(nt, v, c, .85), math_(nt, 'ADD', h, math_(nt, 'MULTIPLY', noise(nt, v, 2, 3), .15))

def fibre(nt, v, lo, hi, sheen_col=(.84, .70, .64), sheen_amt=.22, freq=2.4):
    f = noise(nt, stretch(nt, v, (freq, freq, .06)), 1, 5, .6)
    c = ramp(nt, f, [(.3, lo), (.7, hi)])
    fas = ramp(nt, noise(nt, stretch(nt, v, (.5, .5, .05)), 1, 3), [(.45, (0, 0, 0, 1)), (.8, (1, 1, 1, 1))])
    return mix(nt, math_(nt, 'MULTIPLY', fas, sheen_amt), c, sheen_col), f

def b_strap(nt):
    v = coord(nt, 'uv'); c, f = fibre(nt, v, (.30, .035, .03), (.56, .10, .08))
    return pooled(nt, v, c, .9, .7), f

def b_platysma(nt):
    v = coord(nt, 'uv'); c, f = fibre(nt, v, (.52, .14, .11), (.74, .30, .22), sheen_amt=.3, freq=3.2)
    return pooled(nt, v, c, .8), f

def b_thyroid(nt):
    v = coord(nt, 'uv')
    c = ramp(nt, noise(nt, v, .35, 5, .6), [(.3, (.30, .075, .12)), (.7, (.47, .14, .16))])
    ves = ramp(nt, voronoi(nt, v, .22, 'DISTANCE_TO_EDGE'), [(0, (1, 1, 1, 1)), (.035, (0, 0, 0, 1))])
    c = mix(nt, math_(nt, 'MULTIPLY', ves, .6), c, (.22, .02, .06))
    return c, math_(nt, 'ADD', noise(nt, v, .5, 4), math_(nt, 'MULTIPLY', voronoi(nt, v, .7, 'SMOOTH_F1'), .5))

def vessels(nt, v, c, scale=.16, amt=.5, col=(.55, .06, .06)):
    ves = ramp(nt, voronoi(nt, v, scale, 'DISTANCE_TO_EDGE'), [(0, (1, 1, 1, 1)), (.02, (0, 0, 0, 1))])
    gate = ramp(nt, noise(nt, v, .1, 2), [(.45, (0, 0, 0, 1)), (.6, (1, 1, 1, 1))])
    return mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', ves, gate), amt), c, col)

def b_trachea(nt):
    v = coord(nt, 'uv')
    r = math_(nt, 'MULTIPLY', attr(nt, 'ring'), ramp(nt, noise(nt, stretch(nt, v, (.25, .25, 1.2)), 1, 3), [(.22, (.35, .35, .35, 1)), (.6, (1, 1, 1, 1))]))
    mem = ramp(nt, noise(nt, v, .6, 4), [(.3, (.50, .13, .12)), (.7, (.66, .27, .22))])
    car = ramp(nt, noise(nt, v, .8, 5, .7), [(.25, (.60, .30, .25)), (.55, (.74, .48, .40)), (.8, (.84, .66, .55))])
    c = mix(nt, math_(nt, 'MULTIPLY', r, .85), mem, car)
    c = vessels(nt, v, c, .16, .8)
    c = vessels(nt, stretch(nt, v, (1.7, 1.7, .8)), c, .45, .5, (.62, .10, .09))
    film = ramp(nt, noise(nt, stretch(nt, v, (.3, .3, .06)), 1, 3), [(.5, (0, 0, 0, 1)), (.8, (1, 1, 1, 1))])
    c = pooled(nt, v, mix(nt, math_(nt, 'MULTIPLY', film, .22), c, (.86, .70, .62)), .55, .5)
    return c, math_(nt, 'ADD', math_(nt, 'MULTIPLY', r, .28), math_(nt, 'MULTIPLY', noise(nt, v, 1.1, 5), .5))

def b_mucosa(nt):
    v = coord(nt, 'uv')
    r = attr(nt, 'ring')
    c = mix(nt, math_(nt, 'MULTIPLY', r, .7), (.50, .11, .11), (.74, .36, .31))
    c = vessels(nt, v, c, .12, .6, (.50, .04, .05))
    return c, math_(nt, 'ADD', math_(nt, 'MULTIPLY', r, .5), math_(nt, 'MULTIPLY', noise(nt, v, 1.2, 4), .3))

def b_wallcut(nt):
    v = coord(nt, 'uv')
    return ramp(nt, noise(nt, v, 1.0, 3), [(.3, (.74, .36, .33)), (.7, (.86, .52, .46))]), noise(nt, v, 2, 3)

def b_areolar(nt):
    v = coord(nt, 'uv')
    cell = voronoi(nt, v, .6, 'SMOOTH_F1')
    c = ramp(nt, cell, [(.1, (.84, .52, .34)), (.6, (.72, .34, .24)), (.9, (.52, .14, .12))])
    return pooled(nt, v, c, .9, .8), math_(nt, 'SUBTRACT', 1, cell)

def b_deep(nt):
    return fibre(nt, coord(nt, 'uv'), (.17, .025, .03), (.33, .07, .06), sheen_amt=.25, freq=1.2)

def b_esoph(nt):
    lay = attr(nt, 'lay')
    c = ramp(nt, lay, [(.0, (.50, .13, .12)), (.36, (.58, .18, .16)), (.44, (.86, .56, .52)), (.50, (.25, .05, .06)),
                       (.56, (.86, .56, .52)), (.64, (.58, .18, .16)), (1, (.50, .13, .12))])
    v = coord(nt, 'uv')
    return c, noise(nt, stretch(nt, v, (1, 1, .2)), 1.2, 3)

def b_cart(nt):
    v = coord(nt, 'obj')
    return ramp(nt, noise(nt, v, .7, 4), [(.3, (.80, .83, .78)), (.7, (.90, .91, .86))]), noise(nt, v, 2.5, 3)

def b_perich(nt):
    v = coord(nt, 'obj')
    c = ramp(nt, noise(nt, v, .5, 4), [(.3, (.82, .62, .54)), (.7, (.92, .82, .74))])
    return vessels(nt, v, c, .2, .4), noise(nt, v, 1.5, 3)

def b_drape(nt):
    v = coord(nt, 'uv')
    wx = noise(nt, stretch(nt, v, (9, 9, .4)), 1, 2); wz = noise(nt, stretch(nt, v, (.4, .4, 9)), 1, 2)
    weave = math_(nt, 'ADD', wx, wz)
    c = ramp(nt, noise(nt, v, .05, 4), [(.3, (.10, .30, .44)), (.7, (.16, .40, .55))])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, sep.inputs[0])
    rx = math_(nt, 'DIVIDE', sep.outputs['X'], 46.); rz = math_(nt, 'DIVIDE', sep.outputs['Y'], 50.)
    near = ramp(nt, math_(nt, 'ADD', math_(nt, 'MULTIPLY', rx, rx), math_(nt, 'MULTIPLY', rz, rz)), [(.5, (1, 1, 1, 1)), (1.5, (0, 0, 0, 1))])
    st = ramp(nt, noise(nt, v, .11, 4, .65), [(.56, (0, 0, 0, 1)), (.66, (1, 1, 1, 1))])
    c = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', st, near), .85), c, (.30, .02, .03))
    crinkle = math_(nt, 'ADD', math_(nt, 'MULTIPLY', voronoi(nt, v, .12, 'DISTANCE_TO_EDGE'), 3.), noise(nt, v, .25, 4))
    return c, math_(nt, 'ADD', weave, crinkle)

def b_gauze(nt):
    v = coord(nt, 'uv')
    weave = math_(nt, 'ADD', ramp(nt, math_(nt, 'SINE', math_(nt, 'MULTIPLY', nt.nodes.new('ShaderNodeSeparateXYZ').outputs[0], 1.)), [(0, (0, 0, 0, 1)), (1, (1, 1, 1, 1))]), noise(nt, v, 2.2, 3))
    wx = noise(nt, stretch(nt, v, (7, 7, .5)), 1, 2); wz = noise(nt, stretch(nt, v, (.5, .5, 7)), 1, 2)
    soak = ramp(nt, noise(nt, v, .09, 4, .6), [(.40, (0, 0, 0, 1)), (.58, (1, 1, 1, 1))])
    c = mix(nt, math_(nt, 'MULTIPLY', soak, .92), (.86, .85, .80), (.30, .008, .012))
    return c, math_(nt, 'ADD', wx, wz)

def b_tie(nt):
    v = coord(nt, 'uv')
    return (.86, .87, .84), math_(nt, 'ADD', noise(nt, stretch(nt, v, (6, 6, .5)), 1, 2), noise(nt, stretch(nt, v, (.5, .5, 6)), 1, 2))

M = {}
def mats():
    wet = dict(coat=1., coat_rough=.06)
    M['skin'] = material('Prepped skin', None, rough=.46, sss=.8, sss_scale=1.2, coat=.30, coat_rough=.22, sheen=.25, build=b_skin_any(True), bump_strength=1., bump_dist=.4)
    M['skin_sect'] = material('Prepped skin without blood', None, rough=.50, sss=.8, sss_scale=1.3, coat=.16, coat_rough=.28, sheen=.25, build=b_skin_any(False), bump_strength=1., bump_dist=.4)
    M['glove'] = material('Latex surgical glove', None, rough=.42, sss=.55, sss_radius=(1, .8, .6), sss_scale=1.2, coat=.25, coat_rough=.3, build=b_glove, bump_strength=.5, bump_dist=.3)
    M['gown'] = material('Surgical gown', None, rough=.85, sheen=.5, build=b_gown, bump_strength=.5, bump_dist=.3, spec=.3)
    M['gauze'] = material('Cotton gauze', None, rough=.8, sheen=.5, sss=.3, build=b_gauze, bump_strength=.8, bump_dist=.3)
    M['blood'] = material('Pooled blood', (.10, .002, .004), rough=.07, coat=1., coat_rough=.03, spec=.8)
    M['pilot'] = material('Pilot balloon', (.35, .55, .80), rough=.25, sss=.4, sss_radius=(1, 1, 1), coat=.4)
    M['skin_ext'] = material('Skin exterior', None, rough=.5, sss=.8, sss_scale=1.6, coat=.12, coat_rough=.3, sheen=.25, build=b_skin_ext, bump_strength=1., bump_dist=.45)
    M['dermis'] = material('Cut dermis', None, rough=.38, sss=.7, build=b_dermis, bump_strength=.2, **wet)
    M['fat'] = material('Subcutaneous fat', None, rough=.33, sss=.75, sss_scale=1.6, sss_radius=(1, .7, .3), build=b_fat, bump_strength=.55, bump_dist=.5, **wet)
    M['platysma'] = material('Platysma', None, rough=.36, sss=.4, build=b_platysma, bump_strength=.35, **wet)
    M['strap'] = material('Strap muscle', None, rough=.34, sss=.35, sss_scale=.8, build=b_strap, bump_strength=.5, bump_dist=.3, **wet)
    M['thyroid'] = material('Thyroid isthmus', None, rough=.28, sss=.4, sss_scale=.8, build=b_thyroid, bump_strength=.4, bump_dist=.35, **wet)
    M['trachea'] = material('Tracheal adventitia and rings', None, rough=.30, sss=.55, build=b_trachea, bump_strength=.5, bump_dist=.3, **wet)
    M['mucosa'] = material('Tracheal mucosa', None, rough=.26, sss=.5, build=b_mucosa, bump_strength=.4, bump_dist=.25, **wet)
    M['wallcut'] = material('Tracheal wall section', None, rough=.36, sss=.5, build=b_wallcut, bump_strength=.15, coat=.6)
    M['areolar'] = material('Pretracheal areolar tissue', None, rough=.32, sss=.6, build=b_areolar, bump_strength=.5, bump_dist=.4, **wet)
    M['deep'] = material('Deep cervical muscle', None, rough=.62, sss=.35, build=b_deep, bump_strength=.4, coat=.2, coat_rough=.3, spec=.3)
    M['esoph'] = material('Oesophageal wall section', None, rough=.4, sss=.4, build=b_esoph, bump_strength=.2, coat=.7)
    M['cart'] = material('Hyaline cartilage section', None, rough=.3, sss=.8, sss_scale=1.0, sss_radius=(.8, .9, 1), build=b_cart, bump_strength=.1, coat=.8)
    M['perich'] = material('Laryngeal perichondrium', None, rough=.34, sss=.5, build=b_perich, bump_strength=.25, **wet)
    M['drape'] = material('Slate surgical drape', None, rough=.62, sheen=.4, build=b_drape, bump_strength=.9, bump_dist=.6, spec=.4)
    M['tie'] = material('Cotton twill tie', None, rough=.9, sheen=.6, sss=.2, build=b_tie, bump_strength=.6, bump_dist=.2)
    M['pvc'] = material('Ivory PVC cannula', (.95, .88, .70), rough=.26, trans=.06, sss=.25, sss_radius=(1, .9, .7), ior=1.5, coat=.3)
    M['flange'] = material('Soft ivory flange', (.92, .88, .77), rough=.42, sss=.5, sss_radius=(1, .9, .7), sss_scale=1.5)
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
    M['cuff'] = film('Cuff film', (.86, .93, .97), .13, .42)
    M['conn'] = material('White connector', (.90, .90, .87), rough=.30, sss=.3, sss_radius=(1, 1, 1))
    M['obt'] = material('Obturator', (.50, .68, .78), rough=.32, sss=.2, sss_radius=(1, 1, 1))
    M['clear'] = film('Clear circuit polymer', (.80, .90, .95), .30, .6, .2)
    M['ett'] = film('Clear PVC oral tube', (.93, .95, .92), .10, .5, .15)
    M['tracer'] = material('Airflow tracer', (.05, .3, .32), rough=.5, emit=((.22, .78, .84), 2.2))
    M['dark'] = material('Shadowed mucosa', None, rough=.3, sss=.3, build=b_mucosa, bump_strength=.4, bump_dist=.25, coat=1., coat_rough=.08)

# ---------------------------------------------------------------- mesh helpers
def axis(lo, hi, flo, fhi, df, dc, must=()):
    vals = list(np.arange(lo, hi + 1e-6, dc)) + list(np.arange(flo, fhi + 1e-6, df)) + list(must) + [hi]
    must = list(must) + [lo, hi]
    vals = np.unique(np.round(vals, 4)); vals = vals[(vals >= lo - 1e-9) & (vals <= hi + 1e-9)]
    keep = [vals[0]]
    for v in vals[1:]:
        if v - keep[-1] > df * .45 or any(abs(v - m) < 1e-6 for m in must): keep.append(v)
    return np.array(keep)

def make(name, P, faces, mat_list, fmat, coll, uv=None, flat=None, attrs=None, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(P) * MM).tolist(), [], faces)
    for m in mat_list: me.materials.append(m)
    me.polygons.foreach_set('material_index', list(fmat))
    smooth = [True] * len(faces)
    if flat is not None: smooth = [not f for f in flat]
    me.polygons.foreach_set('use_smooth', smooth)
    if uv is not None:
        layer = me.uv_layers.new(name='UV')
        if callable(uv):
            data = []
            for fi, f in enumerate(faces):
                for vi in f: data.extend(uv(fi, vi))
        else:
            data = [c for f in faces for vi in f for c in uv[vi]]
        layer.data.foreach_set('uv', data)
    for an, arr in (attrs or {}).items():
        a = me.attributes.new(an, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(arr, 'f'))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.update()
    ob = bpy.data.objects.new(name, me); COL[coll].objects.link(ob)
    if parent: ob.parent = parent
    return ob

def add_key(ob, name, P, value=0.):
    if not ob.data.shape_keys: ob.shape_key_add(name='Basis')
    k = ob.shape_key_add(name=name)
    k.data.foreach_set('co', (np.asarray(P) * MM).ravel()); k.value = value; k.slider_max = 1.5
    return k

def slab(name, xs, zs, top, bot, mat_list, coll, split=None, cut=False, warp=None):
    """Thick sheet between two height fields. Faces: 0 top, 1 outer wall, 2 medial or cut wall, 3 bottom."""
    xs = np.asarray(xs, float); zs = np.asarray(zs, float); nx, nz = len(xs), len(zs)
    X, Z = np.meshgrid(xs, zs, indexing='ij')
    if warp: X, Z = warp(X, Z)
    Yt = top(X, Z); Yb = np.minimum(bot(X, Z), Yt)
    P = []; side = []; lay = []
    idx = np.zeros((2, nx, nz), int)
    for l, Y in ((1, Yt), (0, Yb)):
        for i in range(nx):
            for j in range(nz):
                idx[l, i, j] = len(P); P.append((X[i, j], Y[i, j], Z[i, j])); side.append(np.sign(xs[i])); lay.append(l)
    idxR = idx.copy(); i0 = None
    if split:
        i0 = int(np.argmin(abs(xs)))
        for l, Y in ((1, Yt), (0, Yb)):
            for j in range(nz):
                if split[0] + 1e-6 < zs[j] < split[1] - 1e-6:
                    side[idx[l, i0, j]] = -1
                    idxR[l, i0, j] = len(P); P.append((0, Y[i0, j], zs[j])); side.append(1); lay.append(l)
    faces = []; fm = []; flat = []
    def q(a, b, c, d, m, fl=False): faces.append((a, b, c, d)); fm.append(m); flat.append(fl)
    for i in range(nx - 1):
        I = idx if (i0 is None or i < i0) else idxR
        for j in range(nz - 1):
            q(I[1, i, j], I[1, i, j + 1], I[1, i + 1, j + 1], I[1, i + 1, j], 0)
            q(I[0, i, j], I[0, i + 1, j], I[0, i + 1, j + 1], I[0, i, j + 1], 3)
    for j in range(nz - 1):
        q(idx[1, 0, j], idx[0, 0, j], idx[0, 0, j + 1], idx[1, 0, j + 1], 1, True)
        e = nx - 1
        q(idxR[1, e, j], idxR[1, e, j + 1], idxR[0, e, j + 1], idxR[0, e, j], 2 if cut else 1, True)
    for i in range(nx - 1):
        I = idx if (i0 is None or i < i0) else idxR
        q(I[1, i, 0], I[1, i + 1, 0], I[0, i + 1, 0], I[0, i, 0], 1, True)
        e = nz - 1
        q(I[1, i, e], I[0, i, e], I[0, i + 1, e], I[1, i + 1, e], 1, True)
    if split:
        for j in range(nz - 1):
            if zs[j] >= split[0] - 1e-6 and zs[j + 1] <= split[1] + 1e-6:
                q(idx[1, i0, j], idx[1, i0, j + 1], idx[0, i0, j + 1], idx[0, i0, j], 2, True)
                q(idxR[1, i0, j], idxR[0, i0, j], idxR[0, i0, j + 1], idxR[1, i0, j + 1], 2, True)
    P = np.array(P, float); side = np.array(side); lay = np.array(lay, float)
    def uv(fi, vi):
        x, y, z = P[vi]
        return ((y + 300) / 100, z / 100) if fm[fi] in (1, 2) else (x / 100, z / 100)
    ob = make(name, P, faces, mat_list, fm, coll, uv=uv, flat=flat, attrs={'lay': lay})
    return ob, P, side, lay

def lathe(name, profile, origin, mat, coll, n=48, parent=None, ax='y'):
    """Surface of revolution. profile is [(h, r)] along the axis from origin."""
    P = []; faces = []
    for h, r in profile:
        for k in range(n):
            a = math.tau * k / n
            if ax == 'y': P.append((origin[0] + r * math.cos(a), origin[1] + h, origin[2] + r * math.sin(a)))
            else: P.append((origin[0] + r * math.cos(a), origin[1] + r * math.sin(a), origin[2] + h))
    for i in range(len(profile) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    return make(name, P, faces, [mat], [0] * len(faces), coll, parent=parent)

def frames(pts):
    pts = np.asarray(pts, float)
    t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    b = np.tile(np.array([1., 0, 0]), (len(pts), 1))
    n = np.cross(b, t); n /= np.linalg.norm(n, axis=1)[:, None]
    return t, b, n

def sweep(name, pts, radius, mat, coll, n=28, inner=None, parent=None, caps=True):
    """Tube along a curve in the midline plane. radius is a scalar, an array per point or f(i, beta)."""
    pts = np.asarray(pts, float); t, b, nn = frames(pts); m = len(pts)
    def ring(rad):
        out = []
        for i in range(m):
            for k in range(n):
                be = math.tau * k / n
                r = rad(i, be) if callable(rad) else (rad[i] if np.ndim(rad) else rad)
                out.append(pts[i] + r * (math.cos(be) * b[i] + math.sin(be) * nn[i]))
        return out
    P = ring(radius); faces = []
    for i in range(m - 1):
        for k in range(n):
            a, c = i * n + k, i * n + (k + 1) % n
            faces.append((a, c, c + n, a + n))
    if inner is not None:
        off = len(P); P += ring(inner)
        for i in range(m - 1):
            for k in range(n):
                a, c = off + i * n + k, off + i * n + (k + 1) % n
                faces.append((a, a + n, c + n, c))
        for i in (0, m - 1):
            for k in range(n):
                a, c = i * n + k, i * n + (k + 1) % n
                faces.append((a, c, off + c, off + a))
    elif caps:
        for i in (0, m - 1):
            P.append(pts[i]); cidx = len(P) - 1
            for k in range(n):
                faces.append((i * n + k, i * n + (k + 1) % n, cidx))
    return make(name, P, faces, [mat], [0] * len(faces), coll, parent=parent), np.array(P)

def yz(pts2, x=0.):
    pts2 = np.asarray(pts2, float)
    return np.stack([np.full(len(pts2), x), pts2[:, 0], pts2[:, 1]], 1)

# ---------------------------------------------------------------- anatomy
def trachea(name, half, coll, inner_mat='mucosa'):
    if half: th = np.linspace(np.pi, 2 * np.pi, 49)
    else: th = np.linspace(-np.pi, np.pi, 96, endpoint=False)
    thw = np.where(th > np.pi, th - 2 * np.pi, th)
    zs = axis(-112, 116, -34, 15, .5, 2.0, [K.WIN_LO]); nz = len(zs); nt = len(th); j0 = int(np.argmin(abs(zs - K.WIN_LO)))
    P = []; surf = []; ups = []; ringa = []; uvs = []; colx = []
    cart = 1 - sstep(2.2, 2.6, np.abs(thw))
    def point(s, i, z, proud=0.):
        m = float(K.ring_mask(z)) * cart[i]
        bp = K.YC - float(K.post_y(z))
        if s == 0:
            a, b = K.TA, (K.TB if math.cos(th[i]) >= 0 else bp); k = 1 + .043 * m
        else:
            a, b = K.TA - K.WALL, (K.TB - K.WALL if math.cos(th[i]) >= 0 else bp - 1.2); k = 1 - .022 * m
        return (a * k * math.sin(th[i]) + proud, K.YC + b * k * math.cos(th[i]), z), m
    def add(s, i, j, up, proud=0., kind=None):
        p, m = point(s, i, zs[j], proud)
        P.append(p); surf.append(s if kind is None else kind); ups.append(up); ringa.append(m); colx.append(K.TA * math.sin(th[i]) if math.cos(th[i]) > 0 else 99.)
        uvs.append((K.TA * thw[i] / 100 + (3 if kind is not None else 0) + s * .5, zs[j] / 100))
        return len(P) - 1
    idx = np.zeros((2, nt, nz), int)
    for s in (0, 1):
        for i in range(nt):
            for j in range(nz):
                idx[s, i, j] = add(s, i, j, 0 if j == j0 else (1 if j > j0 else -1))
    idxU = idx.copy()
    slit = [i for i in range(nt) if abs(K.TA * math.sin(th[i])) < K.SLIT_W and math.cos(th[i]) > 0]
    for s in (0, 1):
        for i in slit:
            ups[idx[s, i, j0]] = -1
            idxU[s, i, j0] = add(s, i, j0, 1)
    faces = []; fm = []; flat = []
    def q(a, b, c, d, m, fl=False): faces.append((a, b, c, d)); fm.append(m); flat.append(fl)
    cols = range(nt - 1) if half else range(nt)
    for i in cols:
        i2 = (i + 1) % nt
        for j in range(nz - 1):
            A = idxU if j == j0 else idx
            lo = A[:, :, j]; hi = idx[:, :, j + 1]
            q(lo[0, i], lo[0, i2], hi[0, i2], hi[0, i], 0)
            q(lo[1, i], hi[1, i], hi[1, i2], lo[1, i2], 1)
        if i in slit or i2 in slit:
            q(idxU[0, i, j0], idxU[0, i2, j0], idxU[1, i2, j0], idxU[1, i, j0], 1)
            q(idx[0, i, j0], idx[1, i, j0], idx[1, i2, j0], idx[0, i2, j0], 1)
    if half:
        for i in (0, nt - 1):
            chain = []
            for j in range(nz):
                if j == j0 and i in slit:
                    chain.append((add(0, i, j, -1, .03, 2), add(1, i, j, -1, .03, 3)))
                    chain.append(None)
                    chain.append((add(0, i, j, 1, .03, 2), add(1, i, j, 1, .03, 3)))
                else:
                    chain.append((add(0, i, j, 0 if j == j0 else (1 if j > j0 else -1), .03, 2), add(1, i, j, 0 if j == j0 else (1 if j > j0 else -1), .03, 3)))
            for a, b in zip(chain[:-1], chain[1:]):
                if a and b: q(a[0], b[0], b[1], a[1], 2, True)
    P = np.array(P, float); surf = np.array(surf); ups = np.array(ups)
    ob = make(name, P, faces, [M['trachea'], M[inner_mat], M['wallcut']], fm, coll, uv=uvs, flat=flat, attrs={'ring': ringa})
    return ob, P, np.array(colx), ups

def lips(P, cx, ups, fn):
    out = P.copy(); up = ups > 0
    out[up, 2] = fn(cx[up], P[up, 2])
    return out

def rings(coll):
    prof = [(.65 * np.sign(math.cos(a)) * abs(math.cos(a)) ** .5, 2.2 * np.sign(math.sin(a)) * abs(math.sin(a)) ** .5) for a in np.linspace(0, math.tau, 14, endpoint=False)]
    th = np.linspace(.012, -2.35, 64)
    P = []; Q = []; faces = []; fm = []; n = len(prof); bp = K.YC - K.POST
    for zc in K.RINGS:
        rows = []
        for t in th:
            o = np.array([K.TA * math.sin(t), K.YC + (K.TB if math.cos(t) >= 0 else bp) * math.cos(t)])
            inn = np.array([(K.TA - K.WALL) * math.sin(t), K.YC + ((K.TB - K.WALL) if math.cos(t) >= 0 else bp - 1.2) * math.cos(t)])
            mid = (o + inn) / 2 + (o - inn) * .12; nrm = (o - inn) / np.linalg.norm(o - inn)
            gone = abs(mid[0]) < K.WIN_W and K.WIN_LO < zc < float(K.win_top(mid[0])) and math.cos(t) > 0
            if gone: rows.append(None); continue
            rows.append(len(P))
            z2 = float(K.stretch(np.array([o[0]]), np.array([float(zc)]))[0]) if math.cos(t) > 0 else zc
            for r, dz in prof:
                P.append((mid[0] + r * nrm[0], mid[1] + r * nrm[1], zc + dz)); Q.append((mid[0] + r * nrm[0], mid[1] + r * nrm[1], z2 + dz))
        for a, b in zip(rows[:-1], rows[1:]):
            if a is None or b is None: continue
            for k in range(n): faces.append((a + k, a + (k + 1) % n, b + (k + 1) % n, b + k)); fm.append(0)
        for a, prev in zip(rows, [None] + rows[:-1]):
            if a is not None and prev is None: faces.append(tuple(a + k for k in range(n))); fm.append(0)
    ob = make('Tracheal ring sections', P, faces, [M['cart']], fm, coll, flat=[False] * len(faces))
    add_key(ob, 'stretch', Q)
    return ob

def fragment():
    """The anterior second-ring window, as the piece that is lifted out."""
    xs = np.linspace(-K.WIN_W, K.WIN_W, 25); vs = np.linspace(0, 1, 17)
    P = []; ring = []; uv = []
    def pt(s, x, z):
        th = math.asin(x / K.TA); m = float(K.ring_mask(z))
        if s == 0: return (K.TA * (1 + .043 * m) * math.sin(th), K.YC + K.TB * (1 + .043 * m) * math.cos(th), z), m
        return ((K.TA - K.WALL) * (1 - .022 * m) * math.sin(th), K.YC + (K.TB - K.WALL) * (1 - .022 * m) * math.cos(th), z), m
    idx = np.zeros((2, len(xs), len(vs)), int)
    for s in (0, 1):
        for i, x in enumerate(xs):
            for j, v in enumerate(vs):
                z = K.WIN_LO + v * (float(K.win_top(x)) - K.WIN_LO)
                p, m = pt(s, x, z); idx[s, i, j] = len(P); P.append(p); ring.append(m); uv.append((K.TA * math.asin(x / K.TA) / 100 + s * .5, z / 100))
    faces = []; fm = []
    for i in range(len(xs) - 1):
        for j in range(len(vs) - 1):
            faces.append((idx[0, i, j], idx[0, i + 1, j], idx[0, i + 1, j + 1], idx[0, i, j + 1])); fm.append(0)
            faces.append((idx[1, i, j], idx[1, i, j + 1], idx[1, i + 1, j + 1], idx[1, i + 1, j])); fm.append(1)
        for j in (0, len(vs) - 1):
            faces.append((idx[0, i, j], idx[0, i + 1, j], idx[1, i + 1, j], idx[1, i, j])); fm.append(2)
    P = np.array(P)
    ob = make('Tracheal window fragment', P, faces, [M['trachea'], M['mucosa'], M['cart']], fm, 'TOOLS', uv=uv, attrs={'ring': ring})
    Q = P.copy(); Q[:, 2] = K.slit(P[:, 0], P[:, 2]); add_key(ob, 'slit', Q)
    return ob

def bp3d(name, fid, coll, frame):
    v = []; f = []
    for l in open(BP3D + fid + '.obj'):
        if l.startswith('v '): v.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '): f.append([int(t.split('/')[0]) - 1 for t in l.split()[1:]])
    P = frame(np.array(v))
    me = bpy.data.meshes.new(name); me.from_pydata((P * MM).tolist(), [], f)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); COL[coll].objects.link(ob)
    box = bpy.data.meshes.new('box'); bb = bmesh.new(); bmesh.ops.create_cube(bb, size=1.); bb.to_mesh(box); bb.free()
    bo = bpy.data.objects.new('box', box); COL[coll].objects.link(bo); bo.scale = (.2, .4, .4); bo.location = (-.1 + .08 * MM, 0, 0)
    md = ob.modifiers.new('cut', 'BOOLEAN'); md.operation = 'INTERSECT'; md.object = bo; md.solver = 'EXACT'
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.remove(md); ob.data = new; me = new
    bpy.data.objects.remove(bo)
    caps = [p for p in me.polygons if abs(p.normal.x) > .98 and abs(p.center.x - .08 * MM) < 1e-6]
    for p in me.polygons: p.use_smooth = True
    me.materials.append(M['perich']); me.materials.append(M['cart'])
    for p in caps: p.material_index = 1; p.use_smooth = False
    print('BP3D', name, len(me.vertices), 'caps', len(caps))
    return ob
    me.materials.append(M['perich']); me.materials.append(M['cart'])
    ob = bpy.data.objects.new(name, me); COL[coll].objects.link(ob)
    sub = ob.modifiers.new('Subdivision', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    print('BP3D', name, len(me.vertices), 'caps', len(caps))
    return ob

def bp_frame():
    v = np.array([[float(x) for x in l.split()[1:4]] for l in open(BP3D + 'FJ2541.obj') if l.startswith('v ')])
    zz = np.arange(1340, 1392, 4.); front = []
    for z in zz:
        s = v[abs(v[:, 2] - z) < 3]; front.append(s[:, 1].min())
    slope, icpt = np.polyfit(zz, front, 1)
    zo = 1374.0; yo = slope * zo + icpt
    s = v[abs(v[:, 2] - zo) < 4]; xo = (s[:, 0].min() + s[:, 0].max()) / 2
    al = math.atan(-slope)
    print('BP3D frame origin', round(xo, 2), round(yo, 2), zo, 'tilt deg', round(math.degrees(al), 2))
    def frame(p):
        q = np.stack([-(p[:, 0] - xo), -(p[:, 1] - yo), p[:, 2] - zo], 1)
        y = q[:, 1] * math.cos(al) - q[:, 2] * math.sin(al); z = q[:, 1] * math.sin(al) + q[:, 2] * math.cos(al)
        return np.stack([q[:, 0], y, z], 1)
    return frame

def surgical():
    xs = axis(-60, 60, -16, 16, .5, 2.5, [0]); zs = axis(-60, 45, -18, 24, .5, 2.5, [K.ZC - K.LI, K.ZC + K.LI])
    sp = (K.ZC - K.LI, K.ZC + K.LI)
    u = lambda z: np.clip(np.abs(z - K.ZC) / K.LI, 0, 1)
    g4 = lambda z: (1 - u(z) ** 4) ** .8
    g2 = lambda z: (1 - u(z) ** 2) ** .6
    def opened(P, side, lam, lift=0., lay=None):
        out = P.copy()
        out[:, 0] += side * K.A_MAX * g4(P[:, 2]) * np.exp(-np.abs(P[:, 0]) / lam)
        if lift: out[:, 1] += lift * g4(P[:, 2]) * np.exp(-np.abs(P[:, 0]) / 3.5) * lay
        return out
    ob, P, side, lay = slab('Skin', xs, zs, field('skin_t'), field('skin_b'), [M['skin'], M['dermis'], M['dermis'], M['dermis']], 'SURG', split=sp)
    A0 = .85
    cut = lambda: side * A0 * g2(P[:, 2]) * np.exp(-np.abs(P[:, 0]) / 2.5)
    for k in range(12):
        hw = 2 * K.LI / 12; c = (K.ZC + K.LI) - (k + .5) * hw
        w = np.clip(1 - np.abs(P[:, 2] - c) / hw, 0, 1)
        if k == 0: w = np.where(P[:, 2] > c, 1, w)
        if k == 11: w = np.where(P[:, 2] < c, 1, w)
        d = P.copy(); d[:, 0] += cut() * w
        add_key(ob, f'cut{k}', d)
    full = opened(P, side, 14, .7, lay); full[:, 0] -= cut()
    add_key(ob, 'retract', full)
    for nm, a, b, mt, lam in (('Fat', 'skin_b', 'fat_b', [M['fat']] * 4, 14), ('Platysma', 'fat_b', 'plat_b', [M['platysma']] * 4, 13),
                              ('Strap muscles', 'strap_t', 'strap_b', [M['strap']] * 4, 10)):
        ob, P, side, lay = slab(nm, xs, zs, field(a, -.02), field(b), mt, 'SURG', split=sp)
        add_key(ob, 'open', opened(P, side, lam))
    floor = lambda X, Z: -2 + (field('strap_b')(X, Z) - .05 + 2) * sstep(6.5, 11.5, np.abs(X))
    slab('Pretracheal bed', axis(-40, 40, -14, 14, .5, 2.5, [0]), axis(-60, 45, -17, 21, 1, 2.5), lambda X, Z: np.where(np.abs(X) > 10.2, floor(X, Z), -17.), lambda X, Z: X * 0 - 17., [M['areolar']] * 4, 'SURG')
    ob, P, retract = isthmus('SURG', False); add_key(ob, 'retract', retract(16.6))
    ob, P, cx, ups = trachea('Trachea', False, 'SURG', 'dark')
    up = ups > 0
    for k in range(6):
        c = -K.SLIT_W + (k + .5) * (2 * K.SLIT_W / 6); hw = 2 * K.SLIT_W / 6
        w = np.clip(1 - np.abs(cx - c) / hw, 0, 1)
        d = P.copy(); d[up, 2] = K.slit(cx[up], P[up, 2], w=w[up])
        add_key(ob, f'slit{k}', d)
    d = P.copy(); d[up, 2] += K.window(cx[up], P[up, 2]) - K.slit(cx[up], P[up, 2])
    add_key(ob, 'open', d)
    fragment()
    clutter()
    drape('SURG', lambda X, Z: (np.abs(X / 29) ** 3.2 + np.abs((Z - 0) / 33) ** 3.2) > 1, axis(-95, 95, -36, 36, .6, 3), axis(-100, 90, -40, 40, .6, 3), False)

def isthmus(coll, half):
    xs = axis(-13, 0 if half else 13, -13, 13, .5, .5, [0]); zs = np.arange(-8, 5.01, .4)
    def bot(X, Z): return tr_out(X) + .25
    def top(X, Z):
        prof = np.sqrt(np.clip(1 - ((Z + 1.5) / 6.5) ** 2, 0, 1))
        return bot(X, Z) + 3.3 * prof * (1 - (np.abs(X) / 13) ** 3)
    ob, P, side, lay = slab('Thyroid isthmus', xs, zs, top, bot, [M['thyroid']] * 4 if not half else [M['thyroid'], M['thyroid'], M['thyroid'], M['thyroid']], coll, cut=half)
    def retract(dT):
        out = P.copy(); wx = np.exp(-(P[:, 0] / 12) ** 4)
        z2 = (5. + dT) - (5. - P[:, 2]) * .62
        out[:, 2] = P[:, 2] + (z2 - P[:, 2]) * wx
        thick = P[:, 1] - bot(P[:, 0], P[:, 2])
        out[:, 1] = bot(P[:, 0], P[:, 2]) + 3.6 * sstep(9, 13, out[:, 2]) * wx + thick * (1 + .3 * wx)
        return out
    return ob, P, retract

def drape(coll, keep, xs, zs, half):
    if half:
        X, Z = np.meshgrid(xs, zs, indexing='ij')
    else:
        ang = np.linspace(0, math.tau, 180, endpoint=False); sc = np.array([1, 1.02, 1.05, 1.1, 1.2, 1.35, 1.55, 1.8, 2.1, 2.5, 3.0, 3.6])
        cx = np.sign(np.cos(ang)) * np.abs(np.cos(ang)) ** (2 / 3.2); sz = np.sign(np.sin(ang)) * np.abs(np.sin(ang)) ** (2 / 3.2)
        X = 29 * np.outer(cx, sc); Z = 33 * np.outer(sz, sc)
    skin = field('skin_t')(X, Z)
    edge = np.clip((np.abs(X / 29) ** 3.2 + np.abs(Z / 33) ** 3.2) ** (1 / 3.2) - 1, 0, 3) * 4
    wr = 1.1 * np.sin(X * .11 + 1.3 * np.sin(Z * .05)) * np.sin(Z * .08 + .7) + .7 * np.sin(X * .23 + Z * .19) + .4 * np.sin(X * .05 - Z * .31)
    Y = np.minimum(skin, 30 - .003 * Z * Z) + .7 + (wr + 1.6) * np.clip(edge, 0, 1.5) * .9
    nx, nz = X.shape; faces = []
    idx = np.arange(nx * nz).reshape(nx, nz)
    for i in range(nx - 1 if half else nx):
        i2 = (i + 1) % nx
        for j in range(nz - 1):
            if not half or keep(np.array((X[i, j] + X[i2, j + 1]) / 2), np.array((Z[i, j] + Z[i2, j + 1]) / 2)):
                faces.append((idx[i, j], idx[i, j + 1], idx[i2, j + 1], idx[i2, j]))
    P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    ob = make('Surgical drape', P, faces, [M['drape']], [0] * len(faces), coll, uv=[(p[0] / 100, p[2] / 100) for p in P])
    so = ob.modifiers.new('Cloth thickness', 'SOLIDIFY'); so.thickness = .7 * MM; so.offset = 1
    sb = ob.modifiers.new('Subdivision', 'SUBSURF'); sb.levels = 1; sb.render_levels = 1
    return ob

def section(frame):
    zs = axis(-112, 116, -24, 22, .5, 2.5)
    u = lambda z: np.clip(np.abs(z - K.ZC) / K.LI, 0, 1)
    g4 = lambda z: (1 - u(z) ** 4) ** .8
    def tract(P, wide, lam=14):
        out = P.copy()
        if wide:   # wound held open by the retractors
            out[:, 0] = P[:, 0] - K.A_MAX * g4(P[:, 2]) * np.exp(-np.abs(P[:, 0]) / lam)
            return out
        out[:, 1] = K.dimple(P[:, 0], P[:, 1], P[:, 2])
        w = K.tract_width(out[:, 1], out[:, 2])
        out[:, 0] = -(w + np.abs(P[:, 0]) * (1 - w / 40))
        return out
    specs = [('Skin', -96, 'skin_t', 'skin_b', [M['skin_sect'], M['dermis'], M['dermis'], M['dermis']], 0),
             ('Fat', -92, 'skin_b', 'fat_b', [M['fat']] * 4, -.02),
             ('Platysma', -88, 'fat_b', 'plat_b', [M['platysma']] * 4, -.02),
             ('Strap muscles', -60, 'strap_t', 'strap_b', [M['strap']] * 4, -.02)]
    for nm, x0, a, b, mt, dy in specs:
        ob, P, side, lay = slab(nm + ' section', axis(x0, 0, -16, 0, .5, 2.5, [0]), zs, field(a, dy), field(b), mt, 'SECT', cut=True)
        ob.data.vertices.foreach_set('co', (tract(P, False) * MM).ravel()); add_key(ob, 'wide', tract(P, True))
    ob, P, side, lay = slab('Pretracheal tissue section', axis(-34, 0, -16, 0, .5, 2.5, [0]), zs, field('strap_b', -.05),
                            lambda X, Z: tr_out(X) - .3, [M['areolar']] * 4, 'SECT', cut=True)
    ob.data.vertices.foreach_set('co', (tract(P, False) * MM).ravel()); add_key(ob, 'wide', tract(P, True))
    ob, P, retract = isthmus('SECT', True)
    ob.data.vertices.foreach_set('co', (retract(16.6) * MM).ravel())
    slab('Deep cervical tissue section', axis(-92, 0, -16, 0, 1, 4, [0]), zs, lambda X, Z: np.where(np.abs(X) < 14, K.post_y(Z) + .2, np.minimum(K.post_y(Z) + .2 + (np.abs(X) - 14) * .9, field('fat_b')(X, Z) - .5)),
         lambda X, Z: -128. + .011 * X * X, [M['deep']] * 4, 'SECT', cut=True)
    slab('Oesophagus section', axis(-9, .04, -9, .04, .5, .5, [.04]), zs, lambda X, Z: K.post_y(Z) + .15 + 0 * X,
         lambda X, Z: K.post_y(Z) - 6.2 + 0 * X, [M['deep'], M['deep'], M['esoph'], M['deep']], 'SECT', cut=True)
    ob, P, cx, ups = trachea('Trachea section', True, 'SECT')
    W = lips(P, cx, ups, K.window); ob.data.vertices.foreach_set('co', (W * MM).ravel())
    St = W.copy(); St[:, 2] = K.stretch(cx, W[:, 2]); add_key(ob, 'stretch', St)
    rings('SECT')
    bp3d('Cricoid cartilage (BodyParts3D FJ2440)', 'FJ2440', 'SECT', frame)
    bp3d('Thyroid cartilage (BodyParts3D FJ2808)', 'FJ2808', 'SECT', frame)
    drape('SECT', lambda X, Z: (Z < -45) | (Z > 39), axis(-95, 0, -40, 0, 1.5, 3, [0]), axis(-100, 90, -44, 44, 1.5, 3), True)

def exterior(frame):
    from mathutils.bvhtree import BVHTree
    v = []; f = []
    for l in open(BP3D + 'FJ2810.obj'):
        if l.startswith('v '): v.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '): f.append([int(t.split('/')[0]) - 1 for t in l.split()[1:]])
    P = frame(np.array(v))
    ok = (np.abs(P[:, 0]) < 230) & (P[:, 2] > -190) & (P[:, 2] < 215)
    remap = -np.ones(len(P), int); remap[ok] = np.arange(ok.sum())
    faces = [[remap[i] for i in fc] for fc in f if all(ok[i] for i in fc)]
    Pc = P[ok]
    tree = BVHTree.FromPolygons([V(p) for p in Pc], faces)
    def h(X, Z):
        X = np.asarray(X, float); Z = np.asarray(Z, float); out = np.zeros(X.shape)
        for idx in np.ndindex(X.shape):
            hit = tree.ray_cast(V((X[idx], 400, Z[idx])), V((0, -1, 0)))
            out[idx] = hit[0].y if hit[0] is not None else -200
        return out
    y0 = float(h(np.array(0.), np.array(K.Z0))); dy = K.D - y0
    print('EXT skin at stoma', round(y0, 2), 'shift', round(dy, 2))
    Pe = Pc.copy(); Pe[:, 1] += dy
    near = (Pe[:, 1] > 2) & (np.abs(Pe[:, 0]) < 60) & (np.abs(Pe[:, 2] - K.Z0) < 60)
    Pe[near, 1] = K.dimple(Pe[near, 0], Pe[near, 1], Pe[near, 2])
    ob = make('Skin exterior (BodyParts3D FJ2810)', Pe, faces, [M['skin_ext']], [0] * len(faces), 'EXT')
    sb = ob.modifiers.new('Subdivision', 'SUBSURF'); sb.levels = 2; sb.render_levels = 2
    # drapes over the chest and the upper face
    def maximum_filter(A, k):
        r = k // 2; Pd = np.pad(A, r, mode='edge'); out = A.copy()
        for i in range(k):
            for j in range(k): out = np.maximum(out, Pd[i:i + A.shape[0], j:j + A.shape[1]])
        return out
    def gaussian_filter(A, sg):
        for _ in range(3):
            Pd = np.pad(A, 2, mode='edge'); A = sum(Pd[i:i + A.shape[0], j:j + A.shape[1]] for i in range(5) for j in range(5)) / 25
        return A
    for nm, z0, z1 in (('Chest drape', -190, -44), ('Head drape', 70, 215)):
        xs = np.arange(-228, 228.1, 4.); zs = np.arange(z0, z1 + .1, 4.)
        X, Z = np.meshgrid(xs, zs, indexing='ij'); H = h(X, Z)
        H = np.where(H < -150, -150, H)
        Hs = gaussian_filter(maximum_filter(H, 5), 2.2)
        wr = 2.2 * np.sin(X * .05 + 1.3 * np.sin(Z * .04)) * np.sin(Z * .06 + .7) + 1.3 * np.sin(X * .11 + Z * .09)
        Y = Hs + 2.5 + wr + 1.5 + dy
        nx, nz = X.shape; idx = np.arange(nx * nz).reshape(nx, nz)
        fc = [(idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]) for i in range(nx - 1) for j in range(nz - 1)]
        Pd = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
        d = make(nm, Pd, fc, [M['drape']], [0] * len(fc), 'EXT', uv=[(p[0] / 100, p[2] / 100) for p in Pd])
        so = d.modifiers.new('Cloth thickness', 'SOLIDIFY'); so.thickness = 1. * MM
        sb = d.modifiers.new('Subdivision', 'SUBSURF'); sb.levels = 2; sb.render_levels = 2
    return y0

# ---------------------------------------------------------------- device
def tube3d(name, pts, r, mat, coll, parent=None, n=10):
    pts = np.asarray(pts, float); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    P = []; faces = []
    for i in range(len(pts)):
        b = np.cross(t[i], (0, 0, 1.)); b = b / np.linalg.norm(b) if np.linalg.norm(b) > 1e-6 else np.array([1., 0, 0]); nn = np.cross(b, t[i])
        for k in range(n): P.append(pts[i] + r * (math.cos(math.tau * k / n) * b + math.sin(math.tau * k / n) * nn))
    for i in range(len(pts) - 1):
        for k in range(n): faces.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    return make(name, P, faces, [mat], [0] * len(faces), coll, parent=parent)

def blob(name, centre, radii, mat, coll, parent=None):
    P = []; faces = []; nu, nv = 14, 9
    for j in range(nv + 1):
        a = math.pi * j / nv
        for i in range(nu): P.append((centre[0] + radii[0] * math.cos(a), centre[1] + radii[1] * math.sin(a) * math.cos(math.tau * i / nu), centre[2] + radii[2] * math.sin(a) * math.sin(math.tau * i / nu)))
    for j in range(nv):
        for i in range(nu): faces.append((j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i))
    return make(name, P, faces, [mat], [0] * len(faces), coll, parent=parent)

SKIN_D = lambda X, Z: K.dimple(X, field('skin_t')(X, Z), Z)

def device():
    rig = bpy.data.objects.new('Tracheostomy tube rig', None); COL['DEVICE'].objects.link(rig)
    sweep('Outer cannula', yz(K.centerline()), K.RT, M['pvc'], 'DEVICE', inner=K.RI, parent=rig)
    cl = K.centerline(step=.3); i0 = int(K.R * math.radians(70) / .3); cpts = yz(cl[i0:len(cl) - 4]); m = len(cpts)
    env = np.sin(np.pi * np.linspace(0, 1, m)) ** .5
    t, b, nn = frames(cpts)
    def wall(i, be):
        d = math.cos(be) * b[i] + math.sin(be) * nn[i]
        for r in np.arange(K.RT, 10, .05):
            p = cpts[i] + r * d
            by = (K.TB - K.WALL) if p[1] >= K.YC else (K.YC - float(K.post_y(p[2])) - 1.2)
            if (p[0] / (K.TA - K.WALL - .3)) ** 2 + ((p[1] - K.YC) / (by - .3)) ** 2 >= 1 or (p[2] > K.WIN_LO - 1.6 and p[1] > -3.2): return r - .1
        return 9.5
    cuff, P0 = sweep('Cuff', cpts, lambda i, be: K.RT + .1 + .28 * env[i] * (1 + .25 * math.sin(7 * be)), M['cuff'], 'DEVICE', n=36, parent=rig, caps=False)
    tmp, P1 = sweep('Cuff inflated tmp', cpts, lambda i, be: K.RT + .1 + (wall(i, be) - K.RT - .1) * env[i], M['cuff'], 'DEVICE', n=36, caps=False)
    add_key(cuff, 'inflate', P1); bpy.data.objects.remove(tmp)
    warp = lambda X, Z: (X, K.Z0 + (Z - K.Z0) * np.sqrt(np.clip(1 - (X / 24.5) ** 4, 0, 1)))
    for nm, xs, coll in (('Neck flange', np.arange(-23, .01, .5), 'DEVICE'), ('Neck flange near half', np.arange(0, 23.01, .5), 'EXT')):
        fl, P, side, lay = slab(nm, xs, np.arange(-7.5, 7.51, .5) + K.Z0, lambda X, Z: SKIN_D(X, Z) + 1.75, lambda X, Z: SKIN_D(X, Z) + .2, [M['flange']] * 4, coll, warp=warp)
        if coll == 'DEVICE': fl.parent = rig
    lathe('Flange hub', [(3.2, 0), (3.2, 8.2), (4.0, 8.6), (4.8, 8.0), (7, 8.0), (7, 4.9), (1.5, 4.9)], (0, K.Y0, K.Z0), M['flange'], 'DEVICE', parent=rig)
    ob_e = bpy.data.objects.new('Obturator', None); COL['DEVICE'].objects.link(ob_e); ob_e.parent = rig
    ocl = K.centerline(extra=K.OBT); n_ext = int(K.OBT / .25); rad = np.full(len(ocl), 2.3)
    rad[-(n_ext + 1):] = 3.0 * np.sqrt(np.clip(1 - np.linspace(0, 1, n_ext + 1) ** 2, .04, 1)); rad[-(n_ext + 8):-(n_ext + 1)] = 2.45
    sweep('Obturator shaft', yz(ocl), rad, M['obt'], 'DEVICE', parent=ob_e, n=20)
    sweep('Obturator stem', yz([(K.Y0 - 38 + h, K.Z0) for h in np.arange(0, 46, 2.)]), 2.3, M['obt'], 'DEVICE', parent=ob_e, n=16)
    lathe('Obturator cap', [(7.2, 0), (7.2, 6.0), (9.6, 6.6), (11.8, 5.6), (11.8, 0)], (0, K.Y0, K.Z0), M['obt'], 'DEVICE', parent=ob_e)
    lathe('Inner cannula connector', [(7.05, 4.4), (7.05, 9.0), (9.4, 9.4), (9.4, 7.5), (23, 7.5), (23, 6.0), (8, 6.0)], (0, K.Y0, K.Z0), M['conn'], 'DEVICE', parent=rig)
    path = [(K.Y0 + 12 + h, K.Z0) for h in np.arange(0, 18.1, 1)]
    cy, cz = K.Y0 + 30, K.Z0 - 14
    path += [(cy + 14 * math.sin(a), cz + 14 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 16)[1:]]
    path += [(cy + 14, cz - s) for s in np.arange(.8, 150, .8)]
    path = np.array(path); sl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    rad = np.where(sl < 16, 9.7, np.where(sl < 42, 8.8, 8.4 + .9 * np.sin(sl * math.tau / 3.2)))
    sweep('Breathing circuit', yz(path), rad, M['clear'], 'DEVICE', parent=rig, n=28)
    a = np.array([-7.8, K.Y0 + 3.6, K.Z0 + 3.5]); c = np.array([-31., float(SKIN_D(np.array(-31.), np.array(K.Z0 + 15.))) + 3.4, K.Z0 + 15.])
    ts = np.linspace(0, 1, 24)[:, None]; mid = (a + c) / 2 + np.array([0, 9., 2.])
    tube3d('Pilot line', (1 - ts) ** 2 * a + 2 * ts * (1 - ts) * mid + ts ** 2 * c, .75, M['conn'], 'DEVICE', parent=rig)
    blob('Pilot balloon', c + np.array([-5.5, 0, 0]), (6.5, 3.3, 4.0), M['pilot'], 'DEVICE', parent=rig)
    for nm, xs, coll, sg in (('Neck tie', np.arange(-64, -21.9, 1.), 'DEVICE', -1), ('Neck tie near half', np.arange(22, 64.1, 1.), 'EXT', 1)):
        tie, P, side, lay = slab(nm, xs, np.arange(-4.5, 4.51, 1.) + K.Z0, lambda X, Z: SKIN_D(X, Z) + 1.5, lambda X, Z: SKIN_D(X, Z) + .15, [M['tie']] * 4, coll)
        if sg < 0:
            slack = P.copy(); u = np.clip((-22 - P[:, 0]) / 42, 0, 1)
            slack[:, 1] += 5.5 * np.sin(np.pi * u) ** 1.3 + 1.2 * np.sin(np.pi * 3 * u) * u; slack[:, 2] += 2.5 * np.sin(np.pi * 2 * u) * u
            add_key(tie, 'slack', slack, 1.)
    ett = bpy.data.objects.new('Oral endotracheal tube', None); COL['DEVICE'].objects.link(ett)
    sweep('Oral tube wall', yz([(-5.7, z) for z in np.arange(10.5, 95, 2.)]), 3.6, M['ett'], 'DEVICE', inner=2.9, parent=ett)
    tr = bpy.data.objects.new('Tracer', None); COL['DEVICE'].objects.link(tr)
    for k in range(26):
        P = []; faces = []; n = 10; prof = [(-2.6, 0.02), (-1.9, .75), (0, 1.0), (1.9, .75), (2.6, 0.02)]
        for h, r in prof:
            for a_ in range(n): P.append((r * .7 * math.cos(math.tau * a_ / n), r * .7 * math.sin(math.tau * a_ / n), h * .9))
        for i in range(len(prof) - 1):
            for a_ in range(n): faces.append((i * n + a_, i * n + (a_ + 1) % n, (i + 1) * n + (a_ + 1) % n, (i + 1) * n + a_))
        make(f'Tracer bead {k:02d}', P, faces, [M['tracer']], [0] * len(faces), 'DEVICE', parent=tr)

CLAMP_S = np.array((.94, -.34))   # (y, z) direction of the clamp shaft

def clamp():
    """Allis clamp in its grasping pose at x = 2.4: shanks from a box lock, each ending in a short transverse toothed
    tip. The inner tip hooks in through the incision and up behind the lower edge of the window."""
    e = bpy.data.objects.new('Allis clamp', None); COL['TOOLS'].objects.link(e)
    steel = bpy.data.materials['Turned surgical steel']; dz = K.WIN_LO + 1.15
    def rod(name, pts, r0, grow=.03, x=1.2):
        pts = np.array(pts, float); dense = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            n = max(2, int(np.linalg.norm(b - a) / .25)); dense += [a + (b - a) * k / n for k in range(1, n + 1)]
        dense = np.array(dense)
        for _ in range(3): dense[1:-1] = (dense[:-2] + 2 * dense[1:-1] + dense[2:]) / 4
        sl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))])
        sweep(name, yz(dense, x), r0 + np.clip(sl - 5, 0, 40) * grow, steel, 'TOOLS', parent=e, n=10)
    inner = [(-2.15, .85 + dz), (-2.2, .3 + dz), (-1.9, -.2 + dz), (-1.0, -.38 + dz), (.3, -.42 + dz), (1.6, -.6 + dz)]
    outer = [(.36, 1.0 + dz), (.66, .5 + dz), (1.42, 0. + dz), (2.5, -.35 + dz)]
    lock = np.array(outer[-1]) + CLAMP_S * 46
    side = np.array([-CLAMP_S[1], CLAMP_S[0]])
    rod('Clamp jaw inner', inner + [tuple(np.array(inner[-1]) + CLAMP_S * 20 - side * 1.6), tuple(lock - side * .8)], .25)
    rod('Clamp jaw outer', outer + [tuple(np.array(outer[-1]) + CLAMP_S * 20 + side * 1.6), tuple(lock + side * .8)], .25)
    for nm, tip in (('inner', inner[0]), ('outer', outer[0])):       # transverse toothed tips, 4.4 mm wide
        P = []; faces = []; n = 8
        for i, xo in enumerate(np.linspace(-1.3, 1.3, 23)):
            rr = .30 + .10 * (i % 2)
            for k in range(n): P.append((1.2 + xo, tip[0] + rr * math.cos(math.tau * k / n), tip[1] + rr * math.sin(math.tau * k / n)))
        for i in range(22):
            for k in range(n): faces.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
        make('Clamp teeth ' + nm, P, faces, [steel], [0] * len(faces), 'TOOLS', parent=e)
    blob('Clamp box lock', (1.2, lock[0], lock[1]), (2.6, 2.2, 2.2), steel, 'TOOLS', parent=e)
    for sg in (1, -1):                                               # shanks to the ring handles
        end = lock + CLAMP_S * 78 + side * 9 * sg
        rod('Clamp shank ' + ('a' if sg > 0 else 'b'), [tuple(lock), tuple(lock + CLAMP_S * 30 + side * 2.5 * sg), tuple(end)], 1.5, 0.)
        ring = [tuple(end + CLAMP_S * 9 + (CLAMP_S * math.cos(a) + side * sg * math.sin(a)) * 9) for a in np.linspace(math.pi, 3 * math.pi, 26)]
        rod('Clamp ring ' + ('a' if sg > 0 else 'b'), ring, 1.4, 0.)
    return e

def clutter():
    """A blood-soaked gauze swab on the drape beside the field and a dark pool in the low end of the wound."""
    def cloth(X, Z): return field('skin_t')(X, Z) + 2.2 + 1.4 * np.sin(X * .9 + Z * .4) * np.sin(Z * .7) + .8 * np.sin(X * 2.3 - Z * 1.7)
    slab('Gauze swab', np.arange(24, 50.1, .8), np.arange(-34, -9.9, .8), lambda X, Z: cloth(X, Z) + 1.3, cloth, [M['gauze']] * 4, 'SURG')
    ob, P, side, lay = slab('Blood pool', np.arange(-9.4, 9.41, .6), np.arange(-15, -5.9, .6), lambda X, Z: -1.1 + .06 * np.sin(X * 1.3) * np.sin(Z * 1.1) - .05 * (Z + 9) * (Z > -9),
                            lambda X, Z: X * 0 - 4., [M['blood']] * 4, 'SURG')

# ---------------------------------------------------------------- tools, light, camera
def tools():
    names = ['3D-COSI • small Langenbeck retractor', 'No. 15 scalpel', 'No. 15 blade', 'Scalpel handle'] + ['Scalpel grip ring' + s for s in ('', '.001', '.002', '.003', '.004', '.005')]
    with bpy.data.libraries.load(WISDOM) as (src, dst):
        dst.objects = [n for n in names if n in src.objects]
        dst.materials = ['Turned surgical steel', 'Polished instrument steel', 'Dark metal grooves']
    obs = {o.name: o for o in dst.objects}
    for o in obs.values():
        COL['TOOLS'].objects.link(o); o.animation_data_clear()
        if o.type == 'MESH':
            for i, m in enumerate(o.data.materials):
                if m and 'contact film' in m.name:
                    o.data.materials[i] = bpy.data.materials['Polished instrument steel' if 'Polished' in m.name else 'Turned surgical steel']
    sc = obs['No. 15 scalpel']; sc.rotation_mode = 'QUATERNION'; sc.scale = (2, 2, 2)
    h = obs['Scalpel handle']; h.scale = (1, 1, 2.4); h.location = (0, 0, -7.6 * 1.4 * MM)
    for n, o in obs.items():
        if 'grip ring' in n: o.location = (0, 0, 10 * MM)
    r0 = obs['3D-COSI • small Langenbeck retractor']; r0.parent = None
    for i, nm in enumerate(('Retractor right', 'Retractor left', 'Retractor cranial')):
        e = bpy.data.objects.new(nm, None); COL['TOOLS'].objects.link(e)
        r = r0 if i == 0 else r0.copy()
        if i: COL['TOOLS'].objects.link(r)
        r.name = nm + ' · 3D-COSI Langenbeck'; r.parent = e; r.matrix_parent_inverse = Matrix()
        r.location = (0, 0, 0); r.rotation_euler = (0, 0, 0); r.scale = (1.7, 1.25, 1.0)
        r.data.materials.clear(); r.data.materials.append(bpy.data.materials['Turned surgical steel'])

def lights():
    w = bpy.data.worlds.new('OR'); S.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; L = nt.links
    bg = N['Background']; env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(HDRI)
    L.new(env.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = .12
    dark = N.new('ShaderNodeBackground'); dark.inputs['Color'].default_value = (.012, .006, .008, 1); dark.inputs['Strength'].default_value = 1
    lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader')
    L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(dark.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N['World Output'].inputs['Surface'])
    for nm, size, col in (('Key', .16, (1, .97, .92)), ('Rim', .10, (.80, .90, 1)), ('Fill', .30, (1, .93, .88))):
        d = bpy.data.lights.new(nm, 'AREA'); d.size = size; d.color = col; d.shape = 'DISK'
        o = bpy.data.objects.new(nm, d); COL['RIG'].objects.link(o)
    cam = bpy.data.cameras.new('Camera'); co = bpy.data.objects.new('Camera', cam); COL['RIG'].objects.link(co); S.camera = co
    cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 36; cam.clip_start = .01; cam.clip_end = 5
    cam.dof.use_dof = True
    S.render.engine = 'CYCLES'
    S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
    S.render.fps = 30; S.frame_start = 0; S.frame_end = 629

mats()
frame = bp_frame()
surgical()
section(frame)
S['ext_y'] = exterior(frame)
device()
tools()
clamp()
lights()
bpy.ops.wm.save_as_mainfile(filepath=HERE + '/trach.blend')
print('BUILD OK', {c: len(COL[c].objects) for c in COL})
