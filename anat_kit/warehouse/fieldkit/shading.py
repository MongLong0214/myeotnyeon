"""Skin, nail, section, drape and instrument materials of the approved ingrown-toenail master (episodes/anat_ingrown/production helpers.py and build.py, code unchanged
except for the unit switch). Needs bpy: import only inside Blender.

    configure(unit)           Blender units per millimetre of the scene: .001 for a scene in metres (the master), 1.0 for a scene in millimetres (the composer's part sets)
    build_materials(library)  {name: material}; every material is driven by mesh attributes that default to 0 where a mesh has none, so any surface can wear them
"""
import math
import bpy
import numpy as np
MM = .001            # Blender units per millimetre (see configure)
COL = {}


def configure(unit):
    global MM
    MM = float(unit)


# ---------------------------------------------------------------- materials
def nodes(m):
    nt = m.node_tree
    return nt, nt.nodes, nt.links

def coord(nt, kind):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'
    nt.links.new(tc.outputs['UV' if kind == 'uv' else 'Object'], sc.inputs[0])
    sc.inputs['Scale'].default_value = 100 if kind == 'uv' else 1. / MM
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

BLOOD = (.36, .008, .012)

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
    # blood trapped under the plate (a nail with no 'bruise' attribute reads 0 here and is unchanged): it fills from the proximal side (value 'bfront' against the
    # attribute 'bdepth', 0 at its proximal edge and 1 at its far edge), soft edged, darkest at the root of the patch, the plate's own gloss and ridges on top
    m = attr(nt, 'bruise'); bd = attr(nt, 'bdepth')
    fill = ramp(nt, math_(nt, 'ADD', math_(nt, 'SUBTRACT', bd, value(nt, 'bfront', 0.)), math_(nt, 'MULTIPLY', noise(nt, stretch(nt, v, (1., 1., .7)), .45, 3, .6), .18)), [(-.25, (1, 1, 1, 1)), (.35, (0, 0, 0, 1))])
    edge = ramp(nt, bd, [(.0, (.028, .003, .008)), (.55, (.060, .006, .016)), (1., (.19, .028, .058))])
    mottle = ramp(nt, noise(nt, stretch(nt, v, (1.1, 1.1, .8)), .8, 4, .7), [(.30, (.80, .80, .80)), (.70, (1.20, 1.20, 1.20))])
    pigment = mix(nt, 1., edge, mottle, 'MULTIPLY')
    soft = ramp(nt, m, [(.0, (0, 0, 0, 1)), (.85, (1, 1, 1, 1))])
    strength = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', soft, fill), value(nt, 'bruise_amt', 0.)), .97)
    c = mix(nt, strength, c, pigment)
    c = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'scorchm'), value(nt, 'scorch', 0.)), c, (.045, .022, .014))
    c = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'holem'), value(nt, 'holeopen', 0.)), c, (.10, .004, .008))
    dots = ramp(nt, voronoi(nt, v, 1.9), [(.0, (1, 1, 1, 1)), (.075, (0, 0, 0, 1))])      # small dried specks of blood round the hole once it has come through
    c = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', dots, attr(nt, 'speckm')), math_(nt, 'MULTIPLY', value(nt, 'specks', 0.), .9)), c, (.17, .008, .012))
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
    # sagittal face of the fingertip (nailbed.py): the plate over a blood lens over the nail bed. ydn is the height above the bed, lensz the lens's length profile (0-1),
    # nzp the plate's length, hdm where there is head-room above the bed; a face without them reads 0 and is unchanged.
    ydn = attr(nt, 'ydn'); lt = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', attr(nt, 'lensz'), value(nt, 'lens', 0.)), 1.6)
    top = math_(nt, 'ADD', lt, .6)
    hi = lambda a_, b_: math_(nt, 'GREATER_THAN', a_, b_)
    lo = lambda a_, b_: math_(nt, 'LESS_THAN', a_, b_)
    nz = attr(nt, 'nzp')
    plate = math_(nt, 'MULTIPLY', nz, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', 1., lo(ydn, lt)), lo(ydn, top)))
    blood = math_(nt, 'MULTIPLY', nz, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', lo(ydn, lt), hi(ydn, -.03)), hi(lt, .03)))
    nail = mix(nt, ramp(nt, noise(nt, stretch(nt, v, (.3, 3., 5.)), 1.4, 3), [(.3, (0, 0, 0, 1)), (.7, (1, 1, 1, 1))]), (.80, .62, .55), (.90, .76, .68))
    col = mix(nt, plate, col, nail)
    pig = ramp(nt, noise(nt, v, 1.3, 4, .7), [(.3, (.055, .006, .014)), (.7, (.15, .014, .035))])
    col = mix(nt, math_(nt, 'MULTIPLY', blood, .97), col, pig)
    chan = math_(nt, 'MULTIPLY', attr(nt, 'holez'), math_(nt, 'MULTIPLY', math_(nt, 'ADD', plate, blood), hi(ydn, math_(nt, 'SUBTRACT', top, value(nt, 'burnd', 0.)))))
    col = mix(nt, math_(nt, 'MULTIPLY', chan, .96), col, (.035, .016, .010))
    vd = math_(nt, 'MULTIPLY', attr(nt, 'hdm'), hi(ydn, top))
    nt.nodes.new('NodeReroute').name = 'void'; nt.links.new(vd, nt.nodes['void'].inputs[0])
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

def add_clip(m):
    """Make a surface transparent where its object x exceeds the value 'clipx' (metres; 1000 = never): the near half of a finger cut lengthwise disappears and the rest
    stays in place. Every material that wears it must be given the same value by the caller."""
    nt = m.node_tree; N_, L_ = nt.nodes, nt.links
    out = N_['Material Output']; src = out.inputs['Surface'].links[0].from_socket
    tc = N_.new('ShaderNodeTexCoord'); sp = N_.new('ShaderNodeSeparateXYZ'); L_.new(tc.outputs['Object'], sp.inputs[0])
    mx = N_.new('ShaderNodeMixShader'); tr = N_.new('ShaderNodeBsdfTransparent')
    L_.new(math_(nt, 'GREATER_THAN', sp.outputs['X'], value(nt, 'clipx', 1000.)), mx.inputs[0]); L_.new(src, mx.inputs[1]); L_.new(tr.outputs[0], mx.inputs[2])
    L_.new(mx.outputs[0], out.inputs['Surface'])


def build_materials(library):
    M = {}
    BLOOD_ = BLOOD
    M['toe'] = material('Prepared toe skin', None, rough=.5, sss=.8, sss_scale=1.3, coat=.2, coat_rough=.2, sheen=.25, build=b_toe, bump_strength=.6, bump_dist=.22)
    nt = M['toe'].node_tree; p = nt.nodes['Principled BSDF']
    nt.links.new(math_(nt, 'ADD', .18, math_(nt, 'MULTIPLY', nt.nodes['wet'].outputs[0], .8)), p.inputs['Coat Weight'])
    p.inputs['Coat Roughness'].default_value = .09
    M['nail'] = material('Nail plate', None, rough=.24, sss=.3, sss_scale=.9, sss_radius=(1, .5, .35), coat=.5, coat_rough=.14, build=b_nail, bump_strength=.6, bump_dist=.22)
    M['nailedge_f'] = material('Finger nail wall', (.64, .38, .32), rough=.42, sss=.6, sss_radius=(1, .5, .3))
    M['nailcut'] = material('Nail plate edge', None, rough=.45, sss=.5, sss_radius=(1, .8, .5), build=b_nailcut, bump_strength=.3, bump_dist=.1)
    M['sect'] = material('Transverse section of the toe', None, rough=.36, sss=0., coat=.4, coat_rough=.14, build=b_sect, bump_strength=.3, bump_dist=.25)
    nt = M['sect'].node_tree; N_, L_ = nt.nodes, nt.links
    mx = N_.new('ShaderNodeMixShader'); tr = N_.new('ShaderNodeBsdfTransparent')
    L_.new(math_(nt, 'MAXIMUM', math_(nt, 'GREATER_THAN', attr(nt, 'sd'), 0.), nt.nodes['void'].outputs[0]), mx.inputs[0]); L_.new(N_['Principled BSDF'].outputs[0], mx.inputs[1]); L_.new(tr.outputs[0], mx.inputs[2])
    L_.new(mx.outputs[0], N_['Material Output'].inputs['Surface'])
    M['drape'] = material('Slate surgical drape', None, rough=.62, sheen=.4, build=b_drape, bump_strength=.9, bump_dist=.6, spec=.4)
    M['cotton'] = material('Cotton tip', None, rough=.9, sheen=.7, sss=.4, sss_radius=(1, 1, 1), build=b_cotton, bump_strength=.9, bump_dist=.35)
    M['wood'] = material('Applicator stick', None, rough=.6, build=b_wood, bump_strength=.3, bump_dist=.1)
    M['barrel'] = film('Clear syringe barrel', (.90, .94, .95), .10, .5, .12)
    M['hub'] = material('Needle hub', (.20, .45, .70), rough=.3, sss=.3, sss_radius=(1, 1, 1), coat=.3)
    M['rod'] = material('Plunger rod', (.86, .87, .86), rough=.35, sss=.3, sss_radius=(1, 1, 1))
    M['rubber'] = material('Plunger stopper', (.025, .025, .03), rough=.5)
    M['bronze'] = material('Hook bronze', (.34, .24, .11), rough=.30, metal=1., spec=.6)
    M['blooddrop'] = material('Blood drop', (.30, .006, .01), rough=.10, coat=.6, coat_rough=.05, spec=.6)
    M['blooddark'] = material('Dark blood drop', (.10, .003, .006), rough=.22, coat=.3, coat_rough=.08, spec=.4)
    for _k in ('toe', 'nail', 'nailedge_f'): add_clip(M[_k])
    M['hot'] = material('Heated needle tip', (.74, .74, .76), rough=.22, metal=1., spec=.8)
    nt = M['hot'].node_tree; p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
    glow = math_(nt, 'POWER', math_(nt, 'MAXIMUM', math_(nt, 'SUBTRACT', 1., math_(nt, 'MULTIPLY', sp.outputs['Z'], 1000. / 2.4)), 0.), 2.4)      # red-hot over the last 2.4 mm of the wire only; grey steel beyond
    nt.links.new(ramp(nt, glow, [(.0, (.0, .0, .0, 1)), (.3, (.55, .025, .0, 1)), (.7, (.95, .10, .005, 1)), (1., (1., .24, .02, 1))]), p.inputs['Emission Color'])
    nt.links.new(math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', glow, value(nt, 'heat', 0.)), 1.5), p.inputs['Emission Strength'])
    M['pen'] = material('Cautery pen body', (.20, .23, .30), rough=.40, sss=.15, sss_radius=(1, 1, 1), coat=.3)
    M['wire'] = material('Cautery needle shaft', (.62, .62, .64), rough=.28, metal=1., spec=.6)
    M['bloodpool'] = material('Blood pool', (.055, .0018, .0035), rough=.42, coat=0., spec=.18)
    M['grip'] = material('Cutter grip', (.50, .035, .04), rough=.5, sss=.2, sss_radius=(1, .4, .3))
    with bpy.data.libraries.load(str(library)) as (src, dst):
        dst.materials = ['Library satin steel']
    M['steel'] = dst.materials[0]
    return M

