"""Materials of the carpal-tunnel field, in the vocabulary of shading.py (the approved master's own helpers): the palm's wound (skin that goes down through cut dermis, wet yellow
fat and the white fibrous ligament to the canal's glistening lining), the median nerve with its small surface vessels, the tendons, and the wrist's cut face. Needs bpy.

    add(M)     adds 'palm', 'nerve', 'tendon', 'wrist' (and the retractor steel's alias) to the dict build_materials returned
"""
import bpy
from . import shading as S
from .shading import (coord, stretch, noise, voronoi, ramp, mix, attr, math_, value, material, nodes)

BLK, WHT = (0, 0, 0, 1), (1, 1, 1, 1)


def band(nt, x, a, b):
    """0 at a, 1 at b, clamped between (colour ramps only take positions in 0-1, so the value is rescaled first)."""
    t = math_(nt, 'DIVIDE', math_(nt, 'SUBTRACT', x, a), b - a)
    return ramp(nt, t, [(0., BLK), (1., WHT)])


def vcomb(nt, x, y):
    n = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(x, n.inputs[0]); nt.links.new(y, n.inputs[1])
    return n.outputs[0]


def vshift(nt, v, k):
    """The vector v moved by an amount that depends on the value k (so nine copies of one texture differ)."""
    sx = math_(nt, 'MULTIPLY', k, 7.31); sy = math_(nt, 'MULTIPLY', k, 3.17)
    n = nt.nodes.new('ShaderNodeVectorMath'); n.operation = 'ADD'; nt.links.new(v, n.inputs[0]); nt.links.new(vcomb(nt, sx, sy), n.inputs[1])
    return n.outputs[0]


def b_palm(nt, base=None, layers=None, blood=None):
    """Palm skin (the master's own prepared skin) with the wound cut into it: everything is chosen by the depth below the skin line (attribute dz) and by how steep the surface is.
    `base` replaces the skin (shading.b_toe) with another builder of (tone, height, rough); `layers(nt, colour, dz, v)` adds tissue over the cut layers, under the blood;
    `blood` gives the four blood colours (slit, film multiply, pooled, beads) in place of this field's own."""
    BL = blood or ((.16, .004, .007), (.19, .014, .014), (.075, .002, .004), (.11, .002, .005))
    v = coord(nt, 'obj')
    tone, height, rough = (base or S.b_toe)(nt)
    dz = attr(nt, 'dz'); slope = attr(nt, 'slope'); wetn = nt.nodes['wet'].outputs[0]
    wall = band(nt, slope, .35, .9)
    # layers by depth: cut dermis (pale, with a bead of blood at its edge), fat, the ligament's face and its cut edge, the canal's lining
    derm = math_(nt, 'MULTIPLY', band(nt, dz, .06, .30), math_(nt, 'SUBTRACT', 1., band(nt, dz, 1.2, 1.6)))
    fat = math_(nt, 'MULTIPLY', band(nt, dz, 1.3, 1.7), math_(nt, 'SUBTRACT', 1., band(nt, dz, 4.7, 5.1)))
    liga = math_(nt, 'MULTIPLY', band(nt, dz, 4.75, 5.15), math_(nt, 'SUBTRACT', 1., band(nt, dz, 7.0, 7.5)))
    syn = band(nt, dz, 7.0, 7.6)
    ligtop = math_(nt, 'MULTIPLY', liga, math_(nt, 'SUBTRACT', 1., wall))
    ligcut = math_(nt, 'MULTIPLY', liga, wall)
    # --- dermis: pale pink-cream, finer white strands, wet
    dc = ramp(nt, noise(nt, stretch(nt, v, (1, .4, 1)), .9, 4, .6), [(.3, (.84, .64, .52)), (.7, (.92, .78, .66))])
    dermis = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, noise(nt, stretch(nt, v, (3, .25, 3)), 1.2, 3), [(.5, BLK), (.72, WHT)]), .45), dc, (.96, .88, .80))
    # --- fat: yellow lobules separated by pale septa, speckled with capillaries
    cells = voronoi(nt, v, 1.05, 'DISTANCE_TO_EDGE'); septa = ramp(nt, cells, [(.0, WHT), (.065, BLK)])
    fc = ramp(nt, noise(nt, v, .35, 3), [(.3, (.74, .36, .04)), (.7, (.90, .56, .10))])
    lob = ramp(nt, voronoi(nt, v, 1.05), [(.0, (.80, .80, .80, 1)), (.55, (1.08, 1.08, 1.08, 1))])
    fatc = mix(nt, 1., fc, lob, 'MULTIPLY')
    fatc = mix(nt, math_(nt, 'MULTIPLY', septa, .7), fatc, (.96, .88, .72))
    cap = ramp(nt, voronoi(nt, v, 2.6), [(.0, WHT), (.08, BLK)])
    fatc = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', cap, noise(nt, v, .5, 3)), .8), fatc, (.55, .05, .05))
    # --- ligament: glistening white, fibres running across the wound (along x); cut edge: chopped fibre ends
    fib = ramp(nt, noise(nt, stretch(nt, v, (.06, 5.5, 2.2)), 2.6, 6, .66), [(.22, (.55, .52, .50)), (.60, (.98, .97, .94))])
    fib2 = ramp(nt, noise(nt, stretch(nt, v, (.03, 14, 6)), 1.0, 3, .5), [(.35, (.86, .84, .86)), (.7, (1.08, 1.08, 1.04))])
    lig = mix(nt, 1., fib, fib2, 'MULTIPLY')
    lig = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'tension'), .45), lig, (.99, .98, .96))
    cutc = ramp(nt, voronoi(nt, stretch(nt, v, (1, 1, .35)), 3.6), [(.0, (.82, .79, .74)), (.45, (.95, .93, .88))])
    # --- the canal's lining (tenosynovium): bluish-white, wet, with a faint pink
    synov = ramp(nt, noise(nt, v, .5, 4, .6), [(.3, (.70, .72, .76)), (.7, (.88, .82, .82))])
    synov = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, noise(nt, stretch(nt, v, (.4, 1, 4)), 1.0, 3), [(.55, BLK), (.8, WHT)]), .35), synov, (.76, .35, .32))
    t2 = mix(nt, derm, tone, dermis)
    t2 = mix(nt, fat, t2, fatc)
    t2 = mix(nt, ligtop, t2, lig)
    t2 = mix(nt, ligcut, t2, cutc)
    t2 = mix(nt, syn, t2, synov)
    net = ramp(nt, voronoi(nt, stretch(nt, v, (.35, 1., 1.)), .55, 'DISTANCE_TO_EDGE'), [(.0, WHT), (.022, BLK)])
    netm = ramp(nt, noise(nt, v, .6, 3), [(.55, BLK), (.75, WHT)])
    t2 = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', net, netm), math_(nt, 'MAXIMUM', ligtop, fat)), t2, (.55, .07, .07))
    strand = ramp(nt, noise(nt, stretch(nt, v, (.025, 14., 2.)), 1.0, 2, .5), [(.56, BLK), (.64, WHT)])
    t2 = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', strand, ligtop), .55), t2, (1., .99, .96))
    if layers: t2 = layers(nt, t2, dz, v)
    # --- blood: always dark red, never pink. A thin film (the tissue seen through it, darkened and reddened: a multiply) lies in the wound bed and thickens into dark pooled blood where it is deep;
    # beads stand along the cut skin edges; a line of fresh blood follows the blade (slit). Matte-glossy: wet, but not a mirror.
    slit = attr(nt, 'slit')
    t2 = mix(nt, math_(nt, 'MULTIPLY', slit, .9), t2, BL[0])
    bead = ramp(nt, voronoi(nt, v, 1.5), [(.0, WHT), (.26, WHT), (.34, BLK)])
    edge = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', band(nt, dz, .05, .2), math_(nt, 'SUBTRACT', 1., band(nt, dz, .9, 1.9))), value(nt, 'bloodamt', 1.))
    beads = math_(nt, 'MULTIPLY', bead, math_(nt, 'MULTIPLY', edge, ramp(nt, noise(nt, v, .5, 3), [(.3, (.55, .55, .55, 1)), (.6, WHT)])))
    nz = ramp(nt, noise(nt, v, .45, 3, .6), [(.28, (.22, .22, .22, 1)), (.60, WHT)])
    amt = math_(nt, 'MULTIPLY', attr(nt, 'blood'), nz)
    cover = band(nt, amt, .12, .26); thick = band(nt, amt, .62, .85)
    t2 = mix(nt, cover, t2, BL[1], 'MULTIPLY')
    t2 = mix(nt, thick, t2, BL[2])
    t2 = mix(nt, math_(nt, 'MULTIPLY', beads, .97), t2, BL[3])
    bl = math_(nt, 'MAXIMUM', math_(nt, 'MAXIMUM', beads, math_(nt, 'MULTIPLY', cover, .85)), thick)
    # --- height and gloss
    hf = math_(nt, 'ADD', math_(nt, 'MULTIPLY', ramp(nt, cells, [(.0, (.0, .0, .0, 1)), (.22, WHT)]), 2.6), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', 1., math_(nt, 'MULTIPLY', voronoi(nt, v, 1.05), 1.3)), 1.4))
    hl = math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, stretch(nt, v, (.1, 3.2, 1.6)), 1.6, 4), 1.5), math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, v, .22, 3), 3.0), math_(nt, 'MULTIPLY', noise(nt, v, 3., 3), .25)))
    hc = math_(nt, 'MULTIPLY', voronoi(nt, stretch(nt, v, (1, 1, .35)), 3.6), 1.1)
    h2 = math_(nt, 'ADD', math_(nt, 'MULTIPLY', height, math_(nt, 'SUBTRACT', 1., math_(nt, 'MAXIMUM', fat, math_(nt, 'MAXIMUM', liga, syn)))),
               math_(nt, 'ADD', math_(nt, 'MULTIPLY', hf, fat), math_(nt, 'ADD', math_(nt, 'MULTIPLY', hl, ligtop), math_(nt, 'MULTIPLY', hc, ligcut))))
    wet = math_(nt, 'MAXIMUM', wetn, math_(nt, 'MAXIMUM', math_(nt, 'MULTIPLY', derm, .8), math_(nt, 'MAXIMUM', math_(nt, 'MULTIPLY', fat, .95), math_(nt, 'MAXIMUM', math_(nt, 'MULTIPLY', liga, .75), math_(nt, 'MAXIMUM', syn, math_(nt, 'MULTIPLY', bl, 1.0))))))
    r2 = math_(nt, 'SUBTRACT', rough, math_(nt, 'MULTIPLY', math_(nt, 'MAXIMUM', math_(nt, 'MAXIMUM', fat, derm), liga), .22))
    r2 = math_(nt, 'MULTIPLY', r2, math_(nt, 'SUBTRACT', 1., math_(nt, 'MULTIPLY', math_(nt, 'MAXIMUM', bl, syn), .72)))
    nt.nodes.new('NodeReroute').name = 'wet2'; nt.links.new(wet, nt.nodes['wet2'].inputs[0])
    return t2, h2, r2


def b_nerve(nt):
    """Median nerve: pale yellow, longitudinal striations, a few fine red vessels (vasa nervorum) running along it; blanched where it is pressed (value 'pallor'), pinker when relaxed."""
    v = coord(nt, 'obj')
    base = ramp(nt, noise(nt, stretch(nt, v, (3.5, 3.5, .14)), .9, 4, .6), [(.3, (.94, .68, .13)), (.7, (1.0, .84, .30))])
    pal = mix(nt, math_(nt, 'MULTIPLY', value(nt, 'pallor', 1.), .26), (.92, .48, .26), (.99, .80, .26))      # relaxed: the pink of a living nerve; pressed: the white of an ischaemic one
    c = mix(nt, .5, base, pal)
    stri = ramp(nt, noise(nt, stretch(nt, v, (9, 9, .08)), 1., 3, .5), [(.3, (.93, .93, .93, 1)), (.7, (1.03, 1.03, 1.03, 1))])
    c = mix(nt, 1., c, stri, 'MULTIPLY')
    ves = ramp(nt, noise(nt, stretch(nt, math_vec_shift(nt, v), (16, 16, .035)), 1.3, 2, .4), [(.58, BLK), (.63, WHT)])
    c = mix(nt, math_(nt, 'MULTIPLY', ves, .95), c, (.50, .03, .035))
    c = mix(nt, math_(nt, 'MULTIPLY', attr(nt, 'cong'), .55), c, (.62, .20, .20))
    h = math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, stretch(nt, v, (8, 8, .1)), 1., 3), .18), math_(nt, 'MULTIPLY', ves, .2))
    return c, h, math_(nt, 'ADD', .2, math_(nt, 'MULTIPLY', noise(nt, v, 2., 3), .08))


def math_vec_shift(nt, v):
    n = nt.nodes.new('ShaderNodeVectorMath'); n.operation = 'ADD'; nt.links.new(v, n.inputs[0]); n.inputs[1].default_value = (3.1, 7.7, 0.)
    return n.outputs[0]


def b_tendon(nt):
    v = coord(nt, 'obj')
    base = ramp(nt, noise(nt, stretch(nt, v, (6, 6, .07)), .9, 4, .6), [(.3, (.84, .80, .70)), (.7, (.95, .92, .84))])
    fib = ramp(nt, noise(nt, stretch(nt, v, (26, 26, .035)), 1., 4, .55), [(.3, (.80, .78, .74, 1)), (.7, (1.04, 1.04, 1.04, 1))])
    c = mix(nt, 1., base, fib, 'MULTIPLY')
    c = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, noise(nt, v, .35, 3), [(.5, BLK), (.8, WHT)]), .35), c, (.80, .62, .60))     # the pink of the tenosynovium's thin vessels
    return c, math_(nt, 'MULTIPLY', noise(nt, stretch(nt, v, (26, 26, .035)), 1., 4), 1.1), math_(nt, 'ADD', .16, math_(nt, 'MULTIPLY', noise(nt, v, 2., 3), .08))


def b_wrist(nt):
    """The wrist cut across the canal, shaded from signed distances (mm, negative inside) of each structure: skin bands, fat with septa, muscle, vessels, bone with cortex and trabeculae,
    the roof ligament, nine tendons with fascicles, the nerve with its fascicles. A crisp edge wherever a distance crosses zero."""
    v = coord(nt, 'obj')
    inside = lambda name, w=.03: band(nt, attr(nt, name), w, -w)
    cells = voronoi(nt, v, .85, 'DISTANCE_TO_EDGE'); septa = ramp(nt, cells, [(.0, WHT), (.06, BLK)])
    fat = ramp(nt, noise(nt, v, .3, 3), [(.3, (.62, .34, .07)), (.7, (.80, .52, .16))])
    col = mix(nt, math_(nt, 'MULTIPLY', septa, .55), fat, (.88, .76, .56))
    dsk = math_(nt, 'MULTIPLY', attr(nt, 'out'), -1.)
    col = mix(nt, band(nt, dsk, 2.1, 1.55), col, (.91, .66, .56))                  # dermis
    col = mix(nt, band(nt, dsk, .22, .14), col, (.78, .58, .46))                   # epidermis
    # canal lining between the tendons
    canal = inside('canal')
    syn = ramp(nt, noise(nt, v, .8, 4, .6), [(.3, (.62, .36, .26)), (.7, (.80, .56, .42))])
    col = mix(nt, canal, col, syn)
    # muscle: dark red fibres cut across, a pale network of perimysium
    mus = ramp(nt, noise(nt, v, 1.4, 4, .65), [(.3, (.46, .06, .05)), (.7, (.64, .12, .09))])
    peri = ramp(nt, voronoi(nt, v, 1.6, 'DISTANCE_TO_EDGE'), [(.0, WHT), (.05, BLK)])
    mus = mix(nt, math_(nt, 'MULTIPLY', peri, .55), mus, (.90, .74, .66))
    col = mix(nt, inside('musc'), col, mus)
    # ulnar artery and vein beside the hook: a red lumen in a pale wall
    wall = inside('ves', .0); lum = band(nt, attr(nt, 'ves'), -.2, -.28)
    col = mix(nt, inside('ves'), col, (.80, .66, .60)); col = mix(nt, lum, col, (.42, .02, .03))
    # extensor tendons on the back
    col = mix(nt, inside('ext'), col, (.90, .88, .83))
    # the roof
    fibr = ramp(nt, noise(nt, stretch(nt, v, (.12, 2.4, 2.4)), 1.6, 5, .6), [(.3, (.76, .74, .70)), (.65, (.96, .95, .92))])
    sw = value(nt, 'sweep', 0.); sep_ = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, sep_.inputs[0])
    xm = math_(nt, 'MULTIPLY', sep_.outputs['X'], 1000. / 12.)                               # object x in units of 12 mm
    glint = math_(nt, 'MULTIPLY', ramp(nt, math_(nt, 'SUBTRACT', 1., math_(nt, 'MINIMUM', 1., math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', xm, math_(nt, 'SUBTRACT', math_(nt, 'MULTIPLY', sw, 2.6), 1.3))))), [(.0, BLK), (1., WHT)]), math_(nt, 'MULTIPLY', sw, 0.))
    fibr = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, math_(nt, 'SUBTRACT', 1., math_(nt, 'MINIMUM', 1., math_(nt, 'MULTIPLY', math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', xm, math_(nt, 'SUBTRACT', math_(nt, 'MULTIPLY', sw, 2.8), 1.4))), 2.2))), [(.0, BLK), (1., WHT)]), math_(nt, 'MULTIPLY', math_(nt, 'MINIMUM', 1., math_(nt, 'MULTIPLY', sw, 50.)), .65)), fibr, (1., .96, .86))
    # a soft dark halo outside each structure (the shadow of the cut's relief and the lining's depth), so the structures stand off the face
    for nm_, wd_, k_ in (('ten', .7, .62), ('bone', .5, .45), ('nrv', .6, .55), ('tcl', .6, .5)):
        d_ = attr(nt, nm_)
        col = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', 1., band(nt, d_, 0., wd_)), math_(nt, 'MULTIPLY', band(nt, d_, 0., .04), k_)), col, (.16, .06, .04))
    col = mix(nt, inside('tcl'), col, fibr)
    # bone: cortex rim, cancellous interior (the master's own pattern)
    canc = ramp(nt, voronoi(nt, v, 1.0, 'DISTANCE_TO_EDGE'), [(.0, (.86, .76, .56)), (.14, (.40, .09, .07))])
    cort = band(nt, attr(nt, 'bone'), -.55, -.38)
    col = mix(nt, inside('bone'), col, canc)
    col = mix(nt, math_(nt, 'MULTIPLY', inside('bone'), cort), col, (.94, .90, .80))
    # nine tendons, each a cut cable: an ivory face of fascicles (round bundles with fine dark seams, one ring of strands under the rim), a bluish sheath at its edge that
    # catches the light, a fine dark outline; each tendon with its own tint and its own pattern (tid), the face domed a little so that it holds a highlight
    tid = attr(nt, 'tid')
    hid = math_(nt, 'FRACT', math_(nt, 'MULTIPLY', math_(nt, 'SINE', math_(nt, 'MULTIPLY', tid, 12.9898)), 43758.5453))
    tv = vshift(nt, vcomb(nt, attr(nt, 'tlx'), attr(nt, 'tly')), tid)
    seam = voronoi(nt, tv, 2.6, 'DISTANCE_TO_EDGE', .8); dots = voronoi(nt, tv, 2.6, 'F1', .8)
    face = ramp(nt, seam, [(.0, (.74, .62, .46)), (.04, (.90, .82, .66)), (.10, (1.0, .975, .89))])      # fine seams between fascicle bundles
    face = mix(nt, 1., face, ramp(nt, dots, [(.0, (.80, .74, .64, 1)), (.10, (.84, .78, .68, 1)), (.20, (1., 1., 1., 1))]), 'MULTIPLY')      # the cut end of each bundle: a small pore at its middle
    face = mix(nt, 1., face, ramp(nt, hid, [(.0, (.95, .97, 1.0, 1)), (1., (1.04, 1.0, .93, 1))]), 'MULTIPLY')
    ring = band(nt, attr(nt, 'ten'), -.42, -.58); ring = math_(nt, 'MULTIPLY', ring, math_(nt, 'SUBTRACT', 1., band(nt, attr(nt, 'ten'), -.62, -.80)))
    face = mix(nt, math_(nt, 'MULTIPLY', ring, .5), face, (.70, .58, .42))
    sheath = ramp(nt, noise(nt, tv, 2.2, 3), [(.3, (.74, .79, .85)), (.7, (.93, .95, .97))])
    # a glossy crescent where the face is lit: toward the upper left, just inside the sheath
    lit = math_(nt, 'MULTIPLY', math_(nt, 'MAXIMUM', 0., math_(nt, 'SUBTRACT', math_(nt, 'MULTIPLY', attr(nt, 'tly'), .85), math_(nt, 'MULTIPLY', attr(nt, 'tlx'), .5))), 1.1)
    glint = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', band(nt, attr(nt, 'ten'), -.18, -.32), math_(nt, 'SUBTRACT', 1., band(nt, attr(nt, 'ten'), -.55, -.85))), math_(nt, 'MINIMUM', 1., lit))
    face = mix(nt, math_(nt, 'MULTIPLY', glint, .9), face, (1., 1., .98))
    ten = mix(nt, band(nt, attr(nt, 'ten'), -.20, -.09), face, sheath)
    ten = mix(nt, band(nt, attr(nt, 'ten'), -.07, -.015), ten, (.22, .15, .12))
    col = mix(nt, inside('ten'), col, ten)
    # the nerve: round fascicles in yellow epineurium, a pale rim, one fine red vessel on its surface and a fainter one; yellow all through, a little paler where it is held flat
    press = value(nt, 'press', 0.)
    nv = vcomb(nt, math_(nt, 'MULTIPLY', attr(nt, 'nlx'), 2.7), math_(nt, 'MULTIPLY', attr(nt, 'nly'), 1.3))
    nseam = voronoi(nt, nv, 1.5, 'DISTANCE_TO_EDGE'); ndots = voronoi(nt, nv, 1.5)
    yel = mix(nt, math_(nt, 'MULTIPLY', press, .45), (.98, .66, .07), (.99, .84, .38))
    yel = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', 1., press), .22), yel, (.97, .56, .26))      # the flush of a nerve with blood in it
    nerve = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, nseam, [(.0, WHT), (.16, BLK)]), .55), yel, (.70, .38, .03))      # darker yellow-orange between the fascicles
    nerve = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, ndots, [(.0, WHT), (.30, BLK)]), .28), nerve, (1.0, .90, .50))      # each fascicle a paler dot
    nerve = mix(nt, band(nt, attr(nt, 'nrv'), -.30, -.13), nerve, (.99, .80, .26))
    nerve = mix(nt, band(nt, attr(nt, 'nrv'), -.08, -.015), nerve, (.50, .26, .02))
    dv1 = math_(nt, 'SUBTRACT', math_(nt, 'ADD', math_(nt, 'POWER', math_(nt, 'SUBTRACT', attr(nt, 'nlx'), .52), 2.), math_(nt, 'POWER', math_(nt, 'SUBTRACT', attr(nt, 'nly'), .50), 2.)), .028)
    dv2 = math_(nt, 'SUBTRACT', math_(nt, 'ADD', math_(nt, 'POWER', math_(nt, 'SUBTRACT', attr(nt, 'nlx'), -.46), 2.), math_(nt, 'POWER', math_(nt, 'SUBTRACT', attr(nt, 'nly'), -.38), 2.)), .016)
    nerve = mix(nt, band(nt, dv1, .008, -.008), nerve, (.60, .05, .05)); nerve = mix(nt, math_(nt, 'MULTIPLY', band(nt, dv2, .006, -.006), .7), nerve, (.72, .16, .12))
    col = mix(nt, inside('nrv'), col, nerve)
    dome = lambda name, depth: math_(nt, 'POWER', band(nt, attr(nt, name), 0., -depth), .6)
    h = math_(nt, 'ADD', math_(nt, 'ADD', noise(nt, v, 1.5, 4), math_(nt, 'MULTIPLY', cells, 1.2)), math_(nt, 'ADD', math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', dome('ten', .9), inside('ten')), 6.), math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', dome('nrv', .8), inside('nrv')), 6.)))
    rough = math_(nt, 'SUBTRACT', .36, math_(nt, 'MAXIMUM', math_(nt, 'MULTIPLY', inside('ten'), .27), math_(nt, 'MULTIPLY', inside('nrv'), .22)))
    return col, h, rough


def add_clipz(m):
    """Transparent where the surface lies nearer the camera than the cut plane: object z above the value 'clipz' (metres; 1000 = never)."""
    nt = m.node_tree; N_, L_ = nt.nodes, nt.links
    out = N_['Material Output']; src = out.inputs['Surface'].links[0].from_socket
    tc = N_.new('ShaderNodeTexCoord'); sp = N_.new('ShaderNodeSeparateXYZ'); L_.new(tc.outputs['Object'], sp.inputs[0])
    mx = N_.new('ShaderNodeMixShader'); tr = N_.new('ShaderNodeBsdfTransparent')
    L_.new(S.math_(nt, 'GREATER_THAN', sp.outputs['Z'], value(nt, 'clipz', 1000.)), mx.inputs[0]); L_.new(src, mx.inputs[1]); L_.new(tr.outputs[0], mx.inputs[2])
    L_.new(mx.outputs[0], out.inputs['Surface'])


def add(M):
    M['palm'] = material('Palm tissue', None, rough=.5, sss=.5, sss_scale=1.3, coat=.2, coat_rough=.2, sheen=.25, build=b_palm, bump_strength=.6, bump_dist=.22)
    nt = M['palm'].node_tree; p = nt.nodes['Principled BSDF']
    nt.links.new(math_(nt, 'ADD', .10, math_(nt, 'MULTIPLY', nt.nodes['wet2'].outputs[0], .5)), p.inputs['Coat Weight'])
    p.inputs['Coat Roughness'].default_value = .07
    add_clipz(M['palm'])
    M['nerve'] = material('Median nerve', None, rough=.22, sss=.7, sss_scale=1.0, sss_radius=(1, .7, .4), coat=.9, coat_rough=.08, build=b_nerve, bump_strength=.4, bump_dist=.1)
    M['tendon'] = material('Flexor tendon', None, rough=.16, sss=.35, sss_scale=.8, sss_radius=(1, .8, .6), coat=1., coat_rough=.07, build=b_tendon, bump_strength=.7, bump_dist=.14)
    M['wrist'] = material('Wrist section', None, rough=.34, sss=0., coat=.7, coat_rough=.10, build=b_wrist, bump_strength=.25, bump_dist=.2)
    nt = M['wrist'].node_tree; N_, L_ = nt.nodes, nt.links
    mx = N_.new('ShaderNodeMixShader'); tr = N_.new('ShaderNodeBsdfTransparent')
    L_.new(math_(nt, 'GREATER_THAN', attr(nt, 'out'), 0.), mx.inputs[0]); L_.new(N_['Principled BSDF'].outputs[0], mx.inputs[1]); L_.new(tr.outputs[0], mx.inputs[2])
    L_.new(mx.outputs[0], N_['Material Output'].inputs['Surface'])
    return M
