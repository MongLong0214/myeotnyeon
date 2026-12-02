"""Materials of the carpal-tunnel release on the whole hand: skin with a subtle tint on numb pads, volumetric wound tissue, the palmar fascia and anaesthetic's bleb,
the nerve, tendons, cut face of the wrist, polished steel and nylon sutures. Needs bpy.

Every surface that the section passes through wears the same cut: transparent beyond the plane object z > 'clipz', by the value 'cutfade' (0 the whole hand, 1 the forearm
gone). The renderer switches this cut opaquely to avoid a double image. The cut face follows the wound cavity (attribute 'cav'). Uncut parts of the wound patch use the
hand's skin shader, and its mesh is stitched to the hand at the perimeter.

    add(M)   adds 'hand', 'wound', 'nerve', 'tendon', 'wrist', 'nylon' to the dict build_materials returned
"""
from . import shading as S
from . import palm_shading as PS
from . import hand as H
from .shading import coord, stretch, noise, ramp, mix, attr, math_, value, material

BLK, WHT = (0, 0, 0, 1), (1, 1, 1, 1)
CUT_MATERIALS = ('Hand skin', 'Wound tissue', 'Median nerve', 'Flexor tendon')


def add_cut(m, extra=None):
    """Transparent where object z > 'clipz' (by 'cutfade') and, if given, wherever the value `extra(nt)` is 1."""
    nt = m.node_tree; N_, L_ = nt.nodes, nt.links
    out = N_['Material Output']; src = out.inputs['Surface'].links[0].from_socket
    tc = N_.new('ShaderNodeTexCoord'); sp = N_.new('ShaderNodeSeparateXYZ'); L_.new(tc.outputs['Object'], sp.inputs[0])
    gone = math_(nt, 'MULTIPLY', math_(nt, 'GREATER_THAN', sp.outputs['Z'], value(nt, 'clipz', 1000.)), value(nt, 'cutfade', 0.))
    if extra is not None: gone = math_(nt, 'MAXIMUM', gone, extra(nt))
    mx = N_.new('ShaderNodeMixShader'); tr = N_.new('ShaderNodeBsdfTransparent')
    L_.new(gone, mx.inputs[0]); L_.new(src, mx.inputs[1]); L_.new(tr.outputs[0], mx.inputs[2])
    L_.new(mx.outputs[0], out.inputs['Surface'])


def b_hand_k(nt):
    """hand.b_hand with its relief scaled by the value 'skinbump' (wrist_operate sets it from the camera's field height: the photograph's pores, taken at hand scale,
    read as a sponge at 45 mm across the picture)."""
    tone, height, rough = H.b_hand(nt)
    return tone, math_(nt, 'MULTIPLY', height, value(nt, 'skinbump', 1.)), rough


def b_hand_tingle(nt):
    """The hand's skin; where the median nerve supplies the fingers (attribute 'numb'), paler and a little blue-grey by the value 'numb'."""
    tone, height, rough = b_hand_k(nt)
    nb = math_(nt, 'MULTIPLY', attr(nt, 'numb'), value(nt, 'numb', 0.))
    tone = mix(nt, math_(nt, 'MULTIPLY', nb, .30), tone, (.66, .66, .73))      # a subtle anatomical tint, without bleaching the pads white
    return tone, height, rough


def glow(m):
    """Emission along the nerve's course under the palm (attribute 'mglow', arc length 'marc' mm): a steady faint line and bright pulses travelling out toward the fingertips
    (value 'glow_phase' mm), all by the value 'glow'."""
    nt = m.node_tree; p = nt.nodes['Principled BSDF']
    w = math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', attr(nt, 'marc'), value(nt, 'glow_phase', 0.)), 6.2832 / 46.)
    wave = math_(nt, 'POWER', math_(nt, 'ADD', .5, math_(nt, 'MULTIPLY', math_(nt, 'COSINE', w), .5)), 8.)
    tip = math_(nt, 'MULTIPLY', attr(nt, 'numb'), math_(nt, 'MULTIPLY', math_(nt, 'POWER', math_(nt, 'ADD', .5, math_(nt, 'MULTIPLY', math_(nt, 'SINE', math_(nt, 'MULTIPLY', value(nt, 'glow_phase', 0.), .11)), .5)), 3.), .25))
    k = math_(nt, 'MULTIPLY', value(nt, 'glow', 0.), math_(nt, 'ADD', math_(nt, 'MULTIPLY', attr(nt, 'mglow'), math_(nt, 'ADD', .10, math_(nt, 'MULTIPLY', wave, 2.0))), tip))
    p.inputs['Emission Color'].default_value = (1., .74, .22, 1)
    nt.links.new(math_(nt, 'MULTIPLY', k, 1.6), p.inputs['Emission Strength'])


def fascia_layers(nt, t2, dz, v):
    """The palmar fascia over the ligament (attribute 'fasc'): a thin pearly sheet, its fibres running along the hand (local z), the fat faintly through it;
    and the skin over the anaesthetic's bleb, pale and tight (attribute 'blanch')."""
    fib = ramp(nt, noise(nt, stretch(nt, v, (2.4, 2.4, .07)), 1.6, 5, .62), [(.25, (.70, .66, .58)), (.62, (.95, .92, .86))])
    fib = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, noise(nt, stretch(nt, v, (6, 6, .05)), 1., 3, .5), [(.55, BLK), (.72, WHT)]), .5), fib, (1., .98, .94))
    # the fat as it looks in an open wound: glistening rounded lobules of deep yellow, thin pink septa, fine vessels, not the cut-face mosaic
    fatm = math_(nt, 'MULTIPLY', PS.band(nt, dz, 1.3, 1.7), math_(nt, 'SUBTRACT', 1., PS.band(nt, dz, 4.7, 5.1)))
    lob = S.voronoi(nt, v, 1.05); sep = S.voronoi(nt, v, 1.05, 'DISTANCE_TO_EDGE')      # the scale of b_palm's relief cells, so colour and bulge are the same lobules
    fc = ramp(nt, lob, [(.0, (1.0, .78, .22)), (.55, (.95, .60, .10)), (.9, (.82, .42, .06))])
    fc = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, sep, [(.0, WHT), (.035, BLK)]), .55), fc, (.86, .50, .40))
    vs = ramp(nt, noise(nt, stretch(nt, v, (1.2, 1.2, 1.2)), 2.2, 3, .5), [(.48, BLK), (.5, WHT), (.52, BLK)])
    fc = mix(nt, math_(nt, 'MULTIPLY', vs, .7), fc, (.55, .05, .05))
    t2 = mix(nt, math_(nt, 'MULTIPLY', fatm, .92), t2, fc)
    # the cut edge of the skin: a pale cream band of dermis under the epidermis, wet
    derm = math_(nt, 'MULTIPLY', PS.band(nt, dz, .04, .14), math_(nt, 'SUBTRACT', 1., PS.band(nt, dz, 1.2, 1.6)))      # all of b_palm's own cream dermis band, so no pale rim is left
    dc = ramp(nt, noise(nt, stretch(nt, v, (1., .5, 1.)), 1.2, 3, .5), [(.3, (.84, .58, .50)), (.7, (.92, .70, .62))])
    t2 = mix(nt, math_(nt, 'MULTIPLY', derm, .9), t2, dc)
    # the ligament's face as it is bared: pearly white with a faint blue-grey, its fibres running across the wound as fine glossy cords, a few fine vessels over it
    ligm = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', PS.band(nt, dz, 4.75, 5.15), math_(nt, 'SUBTRACT', 1., PS.band(nt, dz, 7.0, 7.5))), math_(nt, 'SUBTRACT', 1., PS.band(nt, attr(nt, 'slope'), .35, .9)))
    cords = ramp(nt, noise(nt, stretch(nt, v, (.03, .9, 1.7)), 1.0, 3, .5), [(.32, (.40, .41, .47)), (.46, (.68, .68, .71)), (.62, (.86, .85, .84))])      # off-white, so its glints read as glints
    cords = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, noise(nt, stretch(nt, v, (.08, 1., 2.)), .8, 3), [(.5, BLK), (.7, WHT)]), .25), cords, (.86, .72, .72))
    lv = ramp(nt, noise(nt, stretch(nt, v, (.25, 1., 1.)), 1.6, 3, .5), [(.485, BLK), (.5, WHT), (.515, BLK)])
    cords = mix(nt, math_(nt, 'MULTIPLY', lv, .6), cords, (.62, .10, .10))
    t2 = mix(nt, math_(nt, 'MULTIPLY', ligm, .85), t2, cords)
    t2 = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'fasc'), .88), t2, fib)
    t2 = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'blanch'), .45), t2, (.90, .80, .72))
    return t2


FRESH = ((.24, .006, .010), (.30, .03, .03), (.15, .004, .008), (.22, .005, .009))      # fresh blood on a hand under a theatre light: deep crimson, not brown-black


def b_wound(nt):
    """Open tissue has volume and a fluid film; the mosaic belongs only to a section.

    Keep the uncut skin identical to the rest of the hand. Inside the incision use
    broad lobular fat, lengthwise fascia and transverse collagen at separate scales.
    Blood is an irregular transparent film with a few opaque pools, never a red outline.
    """
    skin, skin_h, skin_r = b_hand_k(nt)
    v = coord(nt, 'obj'); dz = attr(nt, 'dz')
    band = lambda a, b: PS.band(nt, dz, a, b)
    tissue = band(.03, .18)
    fat = math_(nt, 'MULTIPLY', band(1.1, 1.6), math_(nt, 'SUBTRACT', 1., band(4.5, 4.85)))
    lig = math_(nt, 'MULTIPLY', band(4.5, 4.85), math_(nt, 'SUBTRACT', 1., band(7., 7.7)))
    syn = band(7., 7.7)
    broad = noise(nt, v, .33, 3, .6)
    fine = noise(nt, v, 5.2, 3, .55)
    dermis = ramp(nt, broad, [(.2, (.48, .20, .16)), (.55, (.72, .40, .33)), (.8, (.86, .61, .51))])
    # No high-contrast Voronoi outlines: pale septa are fine connective wisps between
    # the actual rounded shoulders in wrist.depth, not a stained-glass cell pattern.
    lob = S.voronoi(nt, v, .58)
    fatc = ramp(nt, lob, [(.05, (.90, .57, .20)), (.35, (.82, .43, .10)), (.8, (.54, .25, .055))])
    septa = ramp(nt, noise(nt, stretch(nt, v, (.55, 1.4, 1.1)), 2.0, 3), [(.56, BLK), (.68, WHT)])
    fatc = mix(nt, math_(nt, 'MULTIPLY', septa, .18), fatc, (.86, .66, .49))
    fibre = noise(nt, stretch(nt, v, (.045, 1.7, 3.6)), 1.5, 4, .62)
    bundle = noise(nt, stretch(nt, v, (.09, .45, 1.)), 1., 3, .6)
    collagen = ramp(nt, bundle, [(.2, (.29, .32, .34)), (.5, (.53, .55, .53)), (.8, (.74, .72, .65))])
    collagen = mix(nt, .30, collagen, ramp(nt, fibre, [(.25, (.32, .35, .37)), (.75, (.85, .82, .73))]))
    fascia = ramp(nt, noise(nt, stretch(nt, v, (4., 2., .05)), 1.7, 4), [(.2, (.49, .40, .32)), (.65, (.83, .76, .62))])
    base = mix(nt, tissue, skin, dermis)
    base = mix(nt, fat, base, fatc); base = mix(nt, lig, base, collagen)
    base = mix(nt, syn, base, ramp(nt, broad, [(.25, (.25, .18, .19)), (.7, (.57, .43, .39))]))
    base = mix(nt, attr(nt, 'fasc'), base, fascia)
    base = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'blanch'), .45), base, (.90, .80, .72))
    # Thin blood varies continuously with thickness. Hard colour ramps formerly
    # turned even a low blood value into a continuous dark-red band around the bed.
    blood = math_(nt, 'MAXIMUM', attr(nt, 'slit'), attr(nt, 'blood'))
    blood = math_(nt, 'MULTIPLY', blood, value(nt, 'bloodamt', 1.))
    blood = math_(nt, 'MULTIPLY', blood, math_(nt, 'ADD', .35, math_(nt, 'MULTIPLY', broad, .85)))
    base = mix(nt, math_(nt, 'MINIMUM', 1., math_(nt, 'MULTIPLY', blood, 1.3)), base, (.25, .022, .025), 'MULTIPLY')
    pool = PS.band(nt, blood, .64, .93)
    base = mix(nt, pool, base, (.095, .003, .006))
    # Small vessels over collagen, branching irregularly and disappearing beneath it.
    vessels = ramp(nt, noise(nt, stretch(nt, v, (.22, .5, 1.)), .7, 3), [(.485, BLK), (.5, WHT), (.515, BLK)])
    vessels = math_(nt, 'MULTIPLY', vessels, ramp(nt, broad, [(.48, BLK), (.7, WHT)]))
    base = mix(nt, math_(nt, 'MULTIPLY', vessels, math_(nt, 'MULTIPLY', lig, .38)), base, (.30, .048, .045))
    h = mix(nt, tissue, skin_h, math_(nt, 'MULTIPLY', fine, .20))
    h = mix(nt, fat, h, math_(nt, 'ADD', math_(nt, 'MULTIPLY', lob, -.55), math_(nt, 'MULTIPLY', fine, .1)))
    h = mix(nt, lig, h, math_(nt, 'ADD', math_(nt, 'MULTIPLY', fibre, .10), math_(nt, 'MULTIPLY', bundle, .16)))
    h = mix(nt, attr(nt, 'fasc'), h, math_(nt, 'MULTIPLY', noise(nt, stretch(nt, v, (4., 2., .05)), 1.7, 4), .48))
    h = mix(nt, pool, h, math_(nt, 'MULTIPLY', fine, .035))
    r = mix(nt, tissue, skin_r, math_(nt, 'ADD', .21, math_(nt, 'MULTIPLY', broad, .11)))
    r = mix(nt, fat, r, math_(nt, 'ADD', .16, math_(nt, 'MULTIPLY', broad, .07)))
    r = mix(nt, lig, r, math_(nt, 'ADD', .08, math_(nt, 'MULTIPLY', fibre, .07)))
    r = mix(nt, blood, r, (.13, .13, .13))
    wet = math_(nt, 'MAXIMUM', tissue, blood)
    n = nt.nodes.new('NodeReroute'); n.name = 'wet2'; nt.links.new(wet, n.inputs[0])
    return base, h, r


def b_nerve(nt):
    """The median nerve as it looks at operation: glistening ivory-yellow, its fascicles showing as fine lengthwise bands, two or three winding red vessels on its surface
    (vasa nervorum); blanched where it was pressed (value 'pallor', attribute 'cong' the congested swelling above), flushed as the pressure goes."""
    v = coord(nt, 'obj')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, sep.inputs[0])
    x, y, z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    base = ramp(nt, noise(nt, stretch(nt, v, (3., 3., .10)), 1.1, 4, .6), [(.3, (.86, .56, .14)), (.7, (.96, .76, .30))])
    bands = ramp(nt, noise(nt, stretch(nt, v, (5., 5., .045)), 1.4, 3, .5), [(.35, (.86, .84, .80, 1)), (.65, (1.06, 1.05, 1.02, 1))])
    c = mix(nt, 1., base, bands, 'MULTIPLY')
    c = mix(nt, math_(nt, 'MULTIPLY', value(nt, 'pallor', 1.), .40), c, (.95, .88, .70))
    c = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', 1., value(nt, 'pallor', 1.)), .25), c, (.96, .62, .44))
    for k, (ph, f1, amp, w) in enumerate(((0., .23, 1.0, .34), (2.1, .17, .8, .26), (4.4, .31, .6, .20))):
        path = math_(nt, 'ADD', math_(nt, 'MULTIPLY', math_(nt, 'SINE', math_(nt, 'ADD', math_(nt, 'MULTIPLY', z, f1), ph)), amp), (k - 1) * 1.1)      # object coordinates are mm here
        d = math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', math_(nt, 'SUBTRACT', x, value(nt, 'ncx', 0.)), path))
        ves = ramp(nt, math_(nt, 'DIVIDE', d, w), [(.0, WHT), (1., BLK)])
        c = mix(nt, math_(nt, 'MULTIPLY', ves, .9), c, (.55, .04, .05))
    c = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'cong'), .45), c, (.78, .30, .26))
    h = math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, stretch(nt, v, (5., 5., .045)), 1.4, 3), .35), math_(nt, 'MULTIPLY', noise(nt, v, 2., 3), .1))
    return c, h, math_(nt, 'ADD', .14, math_(nt, 'MULTIPLY', noise(nt, v, 2., 3), .06))


def b_nylon(nt):
    v = coord(nt, 'obj')
    c = ramp(nt, noise(nt, stretch(nt, v, (6, 6, .2)), 1., 2), [(.3, (.010, .020, .075)), (.7, (.025, .045, .14))])      # blue-black monofilament
    return c, math_(nt, 'MULTIPLY', noise(nt, v, 3., 2), .05), math_(nt, 'ADD', .14, math_(nt, 'MULTIPLY', noise(nt, v, 4., 2), .08))


def polished():
    """Polished instrument steel. The theatre is dark to the camera, so a plain mirror shows black; this steel carries the reflection of the room it would be in, looked up by the
    reflection vector (world +Y up): the bright lamp heads overhead, grey walls fading to the blue drape below, and a faint brushed grain; the lights and glint strips add the
    sharp highlights on top. Reads as bright polished steel from any side."""
    from bpy import data
    m = data.materials.new('Polished steel'); m.use_nodes = True; nt = m.node_tree; N_ = nt.nodes; p = N_['Principled BSDF']
    v = coord(nt, 'obj')
    tc = N_.new('ShaderNodeTexCoord'); sp = N_.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Reflection'], sp.inputs[0])
    rx, ry, rz = sp.outputs['X'], sp.outputs['Y'], sp.outputs['Z']
    room = ramp(nt, math_(nt, 'ADD', math_(nt, 'MULTIPLY', ry, .5), .5), [(.0, (.10, .13, .17)), (.42, (.22, .26, .30)), (.62, (.52, .54, .56)), (.80, (.80, .80, .80)), (1., (.95, .95, .95))])
    lamp = math_(nt, 'MULTIPLY', ramp(nt, ry, [(.72, BLK), (.86, WHT)]), ramp(nt, math_(nt, 'ABSOLUTE', math_(nt, 'SINE', math_(nt, 'MULTIPLY', rx, 5.))), [(.55, BLK), (.85, WHT)]))
    env = mix(nt, math_(nt, 'MULTIPLY', lamp, .9), room, (1.6, 1.58, 1.5))
    grain = ramp(nt, noise(nt, stretch(nt, v, (.25, .25, 14.)), 3., 3, .5), [(.3, (.84, .84, .85, 1)), (.7, (1.05, 1.05, 1.05, 1))])
    env = mix(nt, 1., env, grain, 'MULTIPLY')
    p.inputs['Metallic'].default_value = 1.; p.inputs['Base Color'].default_value = (.72, .75, .79, 1); p.inputs['Roughness'].default_value = .12
    nt.links.new(env, p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = .12
    # Very slight grinding curvature makes the reflected strip sweep across the
    # broad blade instead of giving one constant grey reflection on a perfect plane.
    tc2 = N_.new('ShaderNodeTexCoord'); pos = N_.new('ShaderNodeSeparateXYZ'); nt.links.new(tc2.outputs['Generated'], pos.inputs[0])
    bend = math_(nt, 'POWER', math_(nt, 'SUBTRACT', pos.outputs['X'], .5), 2.)
    bump = N_.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .32; bump.inputs['Distance'].default_value = .0009
    nt.links.new(bend, bump.inputs['Height']); nt.links.new(bump.outputs[0], p.inputs['Normal'])
    u = math_(nt, 'ADD', pos.outputs['X'], math_(nt, 'MULTIPLY', pos.outputs['Z'], .35))
    reflected_strip = ramp(nt, u, [(.0, (.10, .14, .18)), (.18, (.22, .27, .33)), (.33, (.65, .70, .76)), (.39, (2., 2.05, 2.10)),
                                    (.44, (.80, .87, .94)), (.54, (.14, .18, .23)), (.78, (.25, .31, .39)), (1., (1.05, 1.10, 1.14))])
    nt.links.new(mix(nt, .65, env, reflected_strip), p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = .45
    return m


def add(M):
    M['polished'] = polished()
    M['hand'] = material('Hand skin', None, rough=.5, sss=.8, sss_scale=1.3, coat=.2, coat_rough=.2, sheen=.25, build=b_hand_tingle, bump_strength=.6, bump_dist=.22)
    nt = M['hand'].node_tree; p = nt.nodes['Principled BSDF']
    nt.links.new(math_(nt, 'ADD', .18, math_(nt, 'MULTIPLY', nt.nodes['wet'].outputs[0], .8)), p.inputs['Coat Weight']); p.inputs['Coat Roughness'].default_value = .09
    glow(M['hand'])
    add_cut(M['hand'])
    M['wound'] = material('Wound tissue', None, rough=.5, sss=.8, sss_scale=1.3, coat=.2, coat_rough=.2, sheen=.25, build=b_wound, bump_strength=.6, bump_dist=.22)
    nt = M['wound'].node_tree; p = nt.nodes['Principled BSDF']
    nt.links.new(mix(nt, PS.band(nt, attr(nt, 'dz'), .05, .3), (.8, .8, .8), (.18, .18, .18)), p.inputs['Subsurface Weight'])
    p.inputs['Subsurface Scale'].default_value = .00065
    nt.links.new(math_(nt, 'ADD', .18, math_(nt, 'MULTIPLY', nt.nodes['wet2'].outputs[0], .8)), p.inputs['Coat Weight'])
    nt.links.new(mix(nt, PS.band(nt, attr(nt, 'dz'), .05, .3), (.09, .09, .09), (.035, .035, .035)), p.inputs['Coat Roughness'])
    glow(M['wound'])
    add_cut(M['wound'])
    M['nerve'] = material('Median nerve', None, rough=.2, sss=.45, sss_scale=.6, sss_radius=(1, .8, .5), coat=1., coat_rough=.06, build=b_nerve, bump_strength=.45, bump_dist=.1)
    add_cut(M['nerve'])
    M['tendon'] = material('Flexor tendon', None, rough=.16, sss=.35, sss_scale=.8, sss_radius=(1, .8, .6), coat=1., coat_rough=.07, build=PS.b_tendon, bump_strength=.7, bump_dist=.14)
    add_cut(M['tendon'])
    M['wrist'] = material('Wrist section', None, rough=.34, sss=0., coat=.7, coat_rough=.10, build=PS.b_wrist, bump_strength=.25, bump_dist=.2)
    nt = M['wrist'].node_tree; N_, L_ = nt.nodes, nt.links
    mx = N_.new('ShaderNodeMixShader'); tr = N_.new('ShaderNodeBsdfTransparent')
    gone = math_(nt, 'MAXIMUM', math_(nt, 'MAXIMUM', math_(nt, 'GREATER_THAN', attr(nt, 'out'), 0.), math_(nt, 'GREATER_THAN', attr(nt, 'cav'), 0.)), math_(nt, 'SUBTRACT', 1., value(nt, 'faceon', 1.)))
    L_.new(gone, mx.inputs[0]); L_.new(N_['Principled BSDF'].outputs[0], mx.inputs[1]); L_.new(tr.outputs[0], mx.inputs[2])
    L_.new(mx.outputs[0], N_['Material Output'].inputs['Surface'])
    M['nylon'] = material('Nylon suture', None, rough=.25, coat=.5, coat_rough=.12, build=b_nylon, bump_strength=.1, bump_dist=.05, spec=.5)
    M['wound_blood'] = material('Wound blood bead', (.12, .0025, .005), rough=.14, coat=.9, coat_rough=.07, sss=.04, sss_scale=.15)
    return M
