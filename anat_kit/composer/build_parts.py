"""Build scene.blend for a part_set plan: the set's parts, the anatomy around them in section, every action's meshes frame by
frame, debris, drape, lights and camera. Millimetres, the set's own frame. Nothing here knows which parts they are.

    COMPOSER_WORK=DIR COMPOSER_PLAN=PLAN.json Blender -b --factory-startup -P build_parts.py

Meshes come from parts.py. The camera and the reddened spot are set per frame by render.py from pstate.py.
"""
import bpy, json, math, random, sys
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'warehouse'))
import paths
from state import State
WORK = paths.SRC; CACHE = paths.CACHE
ASSETS = WORK / 'episodes/anat_wisdom/astra_surgery/assets'
ST = State(); LM = ST.lm
D = bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.fps = 30; S.frame_start = 0; S.frame_end = ST.N + 29; S.unit_settings.system = 'METRIC'; S.unit_settings.scale_length = .001
S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'
S.cycles.max_bounces = 6; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 3; S.cycles.transmission_bounces = 4
S.render.resolution_x = 1080; S.render.resolution_y = 1920; S.render.resolution_percentage = 100
S.render.image_settings.file_format = 'PNG'; S.render.use_persistent_data = True
S.view_settings.view_transform = 'AgX'
rng = random.Random(907)
RIGHT, UP, TOWARD = Vector(LM['right']), Vector(LM['up']), Vector(LM['d'])     # screen right, screen up, from the subject to the camera
try:      # a set may say how its theatre is lit: a hard, small key over a dark room, as in the approved operative films (look: world strength, key size and strength, fill strength)
    import parts as _P
    LOOK = ((_P.record(json.loads(paths.PLAN.read_text())).get('need') or {}).get('view') or {}).get('look') or {}
except Exception: LOOK = {}
CENTRE = Vector(LM['centre']); K = LM['scales']['wide'][0] / 27.              # the dental scenes' rig, scaled to this subject
GRAIN = LM['scales']['macro'][1] / 26.                                        # texture size follows the closest view

# One reddened spot, shared by every tissue: render.py moves it and sets its strength from the plan.
heat = D.node_groups.new('Heat', 'ShaderNodeTree')
heat.interface.new_socket('Color', in_out='INPUT', socket_type='NodeSocketColor'); heat.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor')
hn, hl = heat.nodes, heat.links.new
gin, gout = hn.new('NodeGroupInput'), hn.new('NodeGroupOutput')
at = hn.new('ShaderNodeCombineXYZ'); at.name = 'heat_at'
radius = hn.new('ShaderNodeValue'); radius.name = 'heat_radius'; radius.outputs[0].default_value = 1.
amount = hn.new('ShaderNodeValue'); amount.name = 'heat_amount'; amount.outputs[0].default_value = 0.
geo = hn.new('ShaderNodeNewGeometry'); dist = hn.new('ShaderNodeVectorMath'); dist.operation = 'DISTANCE'; hl(geo.outputs['Position'], dist.inputs[0]); hl(at.outputs[0], dist.inputs[1])
ragged = hn.new('ShaderNodeTexNoise'); ragged.inputs['Scale'].default_value = .5 / GRAIN; hl(geo.outputs['Position'], ragged.inputs['Vector'])
near = hn.new('ShaderNodeMath'); near.operation = 'DIVIDE'; hl(dist.outputs['Value'], near.inputs[0]); hl(radius.outputs[0], near.inputs[1])
rough = hn.new('ShaderNodeMath'); rough.operation = 'MULTIPLY_ADD'; hl(ragged.outputs['Fac'], rough.inputs[0]); rough.inputs[1].default_value = .5; hl(near.outputs[0], rough.inputs[2])
fall = hn.new('ShaderNodeMapRange'); fall.interpolation_type = 'SMOOTHSTEP'; hl(rough.outputs[0], fall.inputs[0]); fall.inputs['From Min'].default_value = .45; fall.inputs['From Max'].default_value = 1.3
fall.inputs['To Min'].default_value = 1; fall.inputs['To Max'].default_value = 0
mask = hn.new('ShaderNodeMath'); mask.operation = 'MULTIPLY'; hl(fall.outputs[0], mask.inputs[0]); hl(amount.outputs[0], mask.inputs[1])
red = hn.new('ShaderNodeMixRGB'); hl(mask.outputs[0], red.inputs[0]); hl(gin.outputs[0], red.inputs[1]); red.inputs[2].default_value = (.60, .14, .11, 1)      # inflamed red, as the fold in the approved ingrown-toenail film
tint = hn.new('ShaderNodeMixRGB'); tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = .0; hl(red.outputs[0], tint.inputs[1]); hl(tint.outputs[0], gout.inputs[0])


def wall_mix(nt, colour, cut, vector=None):
    """A cut wall shows what is inside a tissue: the colour of a face that does not look along the cutter's axis changes to the inner layer.
    cut = dict(axis=(x, y, z) in the object's own frame, at=(x, y, z) or None for the whole object, reach=mm, inner=((r, g, b) dark, (r, g, b) light), cells=Voronoi scale): the wall mask is the
    object-space normal against the axis (a wall is a face whose normal is far from it), within `reach` of `at`; the inner layer is a Voronoi texture between its two colours (bone: the red spongy
    diploe between the two tables; scalp: pink dermis with yellow fat cells)."""
    nodes = nt.nodes; link = nt.links.new
    tc = nodes.new('ShaderNodeTexCoord'); dot = nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; link(tc.outputs['Normal'], dot.inputs[0]); dot.inputs[1].default_value = cut['axis']
    absd = nodes.new('ShaderNodeMath'); absd.operation = 'ABSOLUTE'; link(dot.outputs['Value'], absd.inputs[0])
    wall = nodes.new('ShaderNodeMapRange'); wall.interpolation_type = 'SMOOTHSTEP'; link(absd.outputs[0], wall.inputs[0])
    wall.inputs['From Min'].default_value = .62; wall.inputs['From Max'].default_value = .38; wall.inputs['To Min'].default_value = 0.; wall.inputs['To Max'].default_value = 1.
    mask = wall.outputs[0]
    if cut.get('at') is not None:
        near = nodes.new('ShaderNodeVectorMath'); near.operation = 'DISTANCE'; link(tc.outputs['Object'], near.inputs[0]); near.inputs[1].default_value = cut['at']
        local = nodes.new('ShaderNodeMapRange'); local.interpolation_type = 'SMOOTHSTEP'; link(near.outputs['Value'], local.inputs[0])
        local.inputs['From Min'].default_value = cut['reach']; local.inputs['From Max'].default_value = cut['reach'] + 3.; local.inputs['To Min'].default_value = 1.; local.inputs['To Max'].default_value = 0.
        both = nodes.new('ShaderNodeMath'); both.operation = 'MULTIPLY'; link(wall.outputs[0], both.inputs[0]); link(local.outputs[0], both.inputs[1]); mask = both.outputs[0]
    cells = nodes.new('ShaderNodeTexVoronoi'); cells.inputs['Scale'].default_value = cut.get('cells', .6); link(vector or tc.outputs['Object'], cells.inputs['Vector'])
    inner = nodes.new('ShaderNodeValToRGB'); r = inner.color_ramp; dark, light = cut.get('inner', ((.30, .07, .05), (.80, .46, .36)))
    r.elements[0].position = .18; r.elements[0].color = (*dark, 1); r.elements[1].position = .62; r.elements[1].color = (*light, 1)
    link(cells.outputs['Distance'], inner.inputs[0])
    mixed = nodes.new('ShaderNodeMixRGB'); link(mask, mixed.inputs[0]); link(colour, mixed.inputs[1]); link(inner.outputs[0], mixed.inputs[2])
    return mixed.outputs[0]


def shade(name, cols, rough, scale, relief=.3, coat=0, sss=0, imagefile=None, usage='bump', stretch=(1, 1, 1), warm=True, metal=0., glass=0., glow=0., vessels=0., cut=None, sulci=0., occlusion=0.):
    mat = D.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; nodes = nt.nodes; link = nt.links.new
    bs = nodes.get('Principled BSDF'); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
    bs.inputs['Coat Weight'].default_value = coat; bs.inputs['Coat Roughness'].default_value = min(.2, rough)
    bs.inputs['Subsurface Weight'].default_value = sss; bs.inputs['Subsurface Scale'].default_value = 1.6 * GRAIN
    bs.inputs['Transmission Weight'].default_value = glass
    tc = nodes.new('ShaderNodeTexCoord'); mp = nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; link(tc.outputs['Object'], mp.inputs['Vector'])
    noise = nodes.new('ShaderNodeTexNoise'); link(mp.outputs[0], noise.inputs['Vector']); noise.inputs['Scale'].default_value = scale / GRAIN; noise.inputs['Detail'].default_value = 3.8
    ramp = nodes.new('ShaderNodeValToRGB'); c = ramp.color_ramp; c.elements[0].position = .23; c.elements[0].color = (*cols[0], 1); c.elements[1].position = .76; c.elements[1].color = (*cols[-1], 1)
    if len(cols) == 3: c.elements.new(.49).color = (*cols[1], 1)
    link(noise.outputs['Fac'], ramp.inputs[0]); colour = ramp.outputs[0]
    bump = nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .5; bump.inputs['Distance'].default_value = relief * GRAIN
    fine = nodes.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = scale * 5.2 / GRAIN; fine.inputs['Detail'].default_value = 2
    link(mp.outputs[0], fine.inputs[0]); link(fine.outputs[0], bump.inputs['Height']); link(bump.outputs[0], bs.inputs['Normal'])
    groove = None
    if sulci:
        # Folds: the sulci are deep wandering grooves between the gyri. The ridges of a Voronoi texture whose coordinates are warped by a slow noise run as grooves; they cut into the height and darken the colour.
        warp = nodes.new('ShaderNodeTexNoise'); warp.inputs['Scale'].default_value = .14 / GRAIN; warp.inputs['Detail'].default_value = 3; link(mp.outputs[0], warp.inputs['Vector'])
        shift = nodes.new('ShaderNodeVectorMath'); shift.operation = 'MULTIPLY_ADD'; link(warp.outputs['Color'], shift.inputs[0]); shift.inputs[1].default_value = (5. * GRAIN / 2.3,) * 3; link(mp.outputs[0], shift.inputs[2])
        net = nodes.new('ShaderNodeTexNoise'); net.noise_dimensions = '3D'; net.inputs['Scale'].default_value = sulci / GRAIN; net.inputs['Detail'].default_value = 2.2; net.inputs['Roughness'].default_value = .55; link(shift.outputs[0], net.inputs['Vector'])
        level = nodes.new('ShaderNodeMath'); level.operation = 'SUBTRACT'; level.inputs[1].default_value = .5; link(net.outputs['Fac'], level.inputs[0])
        ridge = nodes.new('ShaderNodeMath'); ridge.operation = 'ABSOLUTE'; link(level.outputs[0], ridge.inputs[0])      # the contour lines of the noise wander, branch and close like sulci
        edge = nodes.new('ShaderNodeMapRange'); edge.interpolation_type = 'SMOOTHSTEP'; link(ridge.outputs[0], edge.inputs[0])
        edge.inputs['From Min'].default_value = 0.; edge.inputs['From Max'].default_value = .07; edge.inputs['To Min'].default_value = 1.; edge.inputs['To Max'].default_value = 0.
        groove = edge.outputs[0]
        cut_in = nodes.new('ShaderNodeMath'); cut_in.operation = 'MULTIPLY'; link(groove, cut_in.inputs[0]); cut_in.inputs[1].default_value = 5.
        deep = nodes.new('ShaderNodeMath'); deep.operation = 'SUBTRACT'; link(fine.outputs[0], deep.inputs[0]); link(cut_in.outputs[0], deep.inputs[1]); link(deep.outputs[0], bump.inputs['Height'])
    if imagefile:
        tex = nodes.new('ShaderNodeTexImage'); tex.image = D.images.load(str(ASSETS / imagefile), check_existing=True)
        tex.projection = 'BOX'; tex.projection_blend = .22
        size = nodes.new('ShaderNodeMapping'); size.inputs['Scale'].default_value = (.06 / GRAIN,) * 3; link(tc.outputs['Object'], size.inputs['Vector']); link(size.outputs[0], tex.inputs['Vector'])
        if usage == 'color':
            mix = nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = .45; link(colour, mix.inputs[1]); link(tex.outputs[0], mix.inputs[2]); colour = mix.outputs[0]
        else:
            tex.image.colorspace_settings.name = 'Non-Color'; extra = nodes.new('ShaderNodeBump'); extra.inputs['Distance'].default_value = relief * 1.1 * GRAIN; extra.inputs['Strength'].default_value = .8
            link(tex.outputs[0], extra.inputs['Height']); link(bump.outputs[0], extra.inputs['Normal']); link(extra.outputs[0], bs.inputs['Normal'])
            dark = nodes.new('ShaderNodeMixRGB'); dark.blend_type = 'MULTIPLY'; dark.inputs[0].default_value = .85; link(colour, dark.inputs[1]); link(tex.outputs[0], dark.inputs[2]); colour = dark.outputs[0]
    if occlusion:      # crevices are darker: the folds are in the geometry, the shading follows them
        ao = nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = occlusion; ao.samples = 8; link(colour, ao.inputs['Color'])
        dim = nodes.new('ShaderNodeMixRGB'); dim.blend_type = 'MULTIPLY'; dim.inputs[0].default_value = 1.; link(colour, dim.inputs[1]); link(ao.outputs['Color'], dim.inputs[2])
        dark_ = nodes.new('ShaderNodeMixRGB'); link(ao.outputs['AO'], dark_.inputs[0]); dark_.inputs[1].default_value = (.12, .04, .04, 1); link(dim.outputs[0], dark_.inputs[2]); colour = dark_.outputs[0]
    if groove is not None:
        dark = nodes.new('ShaderNodeMixRGB'); link(groove, dark.inputs[0]); link(colour, dark.inputs[1]); dark.inputs[2].default_value = (.22, .09, .09, 1); colour = dark.outputs[0]
    if vessels:
        # The surface vessels of a cortex: a fine network of bright arteries over broader, darker veins, each the thin ridge between the cells of a Voronoi texture, and a faint milky sheen of membrane between them.
        for fineness, width, tint, offset in ((1., .026, (.72, .04, .05, 1), .0), (.7, .036, (.30, .12, .34, 1), .08), (1.6, .018, (.66, .05, .05, 1), -.07)):
            net = nodes.new('ShaderNodeTexNoise'); net.inputs['Scale'].default_value = fineness * vessels / GRAIN * 1.3; net.inputs['Detail'].default_value = 1.5; link(mp.outputs[0], net.inputs['Vector'])
            level = nodes.new('ShaderNodeMath'); level.operation = 'SUBTRACT'; level.inputs[1].default_value = .5 + offset; link(net.outputs['Fac'], level.inputs[0])
            ridge = nodes.new('ShaderNodeMath'); ridge.operation = 'ABSOLUTE'; link(level.outputs[0], ridge.inputs[0])
            edge = nodes.new('ShaderNodeMapRange'); edge.interpolation_type = 'SMOOTHSTEP'; link(ridge.outputs[0], edge.inputs[0])
            edge.inputs['From Min'].default_value = 0.; edge.inputs['From Max'].default_value = width; edge.inputs['To Min'].default_value = 1.; edge.inputs['To Max'].default_value = 0.
            mix = nodes.new('ShaderNodeMixRGB'); link(edge.outputs[0], mix.inputs[0]); link(colour, mix.inputs[1]); mix.inputs[2].default_value = tint; colour = mix.outputs[0]
    if cut: colour = wall_mix(nt, colour, cut, mp.outputs[0])
    if warm:
        group = nodes.new('ShaderNodeGroup'); group.node_tree = heat; link(colour, group.inputs[0]); colour = group.outputs[0]
    link(colour, bs.inputs['Base Color'])
    if glow:
        link(colour, bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = glow
    return mat


TISSUE = dict(
    bone=dict(cols=[(.72, .62, .46), (.85, .77, .61), (.93, .88, .76)], rough=.5, scale=.9, relief=.35, coat=.08, sss=.12),
    tooth=dict(cols=[(.80, .76, .62), (.90, .87, .76), (.96, .94, .86)], rough=.2, scale=.4, relief=.1, coat=.5, sss=.2),
    cartilage=dict(cols=[(.62, .70, .74), (.76, .82, .85), (.88, .92, .93)], rough=.25, scale=.3, relief=.15, coat=.5, sss=.25),
    artery=dict(cols=[(.50, .04, .04), (.68, .09, .07), (.80, .16, .12)], rough=.3, scale=.4, relief=.2, coat=.4, sss=.2),
    vein=dict(cols=[(.13, .17, .38), (.20, .26, .52), (.30, .36, .60)], rough=.3, scale=.4, relief=.2, coat=.4, sss=.2),
    nerve=dict(cols=[(.74, .64, .30), (.86, .78, .44), (.93, .88, .60)], rough=.35, scale=.4, relief=.2, coat=.3, sss=.2),
    muscle=dict(cols=[(.34, .08, .07), (.55, .17, .14), (.72, .32, .26)], rough=.3, scale=.16, relief=.9, coat=.5, sss=.2, imagefile='leather_red_02_disp_1k.jpg', stretch=(1, 1, .25)),
    organ=dict(cols=[(.42, .13, .12), (.58, .24, .21), (.72, .36, .32)], rough=.25, scale=.22, relief=.35, coat=.5, sss=.3, imagefile='clinical_attached.png', usage='color'),
    brain=dict(cols=[(.58, .43, .39), (.74, .58, .52), (.85, .72, .64)], rough=.2, scale=.5, relief=1.4, coat=.9, sss=.4, vessels=.8, occlusion=3., warm=False),      # the heat that reddens a wound stays off the cortex: it is pink-grey and wet, not raw      # a wet, pink-grey cortex
    hair=dict(cols=[(.30, .20, .10), (.42, .29, .15), (.55, .40, .22)], rough=.35, scale=2., relief=.1, coat=.3, warm=False),      # a brown-blond hair: dark enough to read as hair, light enough to show against a cortex
    valve=dict(cols=[(.72, .56, .50), (.84, .70, .64), (.92, .82, .78)], rough=.3, scale=.3, relief=.2, coat=.4, sss=.3),
    fat=dict(cols=[(.50, .28, .06), (.76, .52, .18), (.92, .76, .38)], rough=.2, scale=1.1, relief=1.2, coat=.75, sss=.25, imagefile='coral_gravel_disp_1k.jpg'),
    skin=dict(cols=[(.62, .40, .34), (.74, .52, .45), (.84, .64, .56)], rough=.42, scale=1.6, relief=.4, coat=.25, sss=.3, imagefile='leather_red_02_disp_1k.jpg'),
)
# The approved ingrown-toenail master's materials (warehouse/fieldkit/shading.py), set to this scene's unit (1 Blender unit = 1 mm): its skin with pores, creases, wash
# and wet red edges, and its satin steel. A film that shows skin or a tool wears these, not a noise ramp (owner: three generic drafts had no skin texture and no instrument presence).
from fieldkit import shading as FIELD_SHADING
FIELD_SHADING.configure(1.0)
FIELD = FIELD_SHADING.build_materials(WORK / 'anat_kit/library/v0.2.0/body_inside_library.blend')
tissues = {name: shade(name.capitalize(), **spec) for name, spec in TISSUE.items()}
def b_scalp(nt):
    """The skin of a shaved scalp under the theatre light: pink-beige tone with faint capillary mottling and a trace of iodine wash, pores and fine creases as height."""
    S = FIELD_SHADING; v = S.coord(nt, 'obj')
    tone = S.ramp(nt, S.noise(nt, v, .05, 5, .65), [(.25, (.60, .38, .30)), (.5, (.72, .48, .39)), (.75, (.80, .58, .48))])
    red = S.ramp(nt, S.noise(nt, v, .35, 4, .7), [(.45, (0, 0, 0, 1)), (.75, (1, 1, 1, 1))])
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', red, .28), tone, (.66, .26, .22))
    wash = S.ramp(nt, S.noise(nt, v, .03, 4, .6), [(.30, (0, 0, 0, 1)), (.70, (1, 1, 1, 1))])
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', wash, .22), tone, (.55, .30, .10))
    stubble = S.ramp(nt, S.voronoi(nt, v, 9.0), [(.0, (1, 1, 1, 1)), (.16, (0, 0, 0, 1))])      # the dark stipple of the follicles on a shaved scalp
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', stubble, .20), tone, (.30, .20, .17))
    pores = S.voronoi(nt, v, 3.4); fine = S.noise(nt, v, 3.2, 4, .6)
    return tone, S.math_(nt, 'ADD', S.math_(nt, 'MULTIPLY', pores, .8), S.math_(nt, 'MULTIPLY', fine, .6))


def scalp_material(cut):
    mat = FIELD_SHADING.material('Scalp', None, rough=.46, sss=.8, sss_scale=1.3, coat=.25, coat_rough=.14, sheen=.25, build=b_scalp, bump_strength=.3, bump_dist=.12)
    nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']; source = bsdf.inputs['Base Color'].links[0].from_socket
    colour = wall_mix(nt, source, cut)
    group = nt.nodes.new('ShaderNodeGroup'); group.node_tree = heat; nt.links.new(colour, group.inputs[0]); nt.links.new(group.outputs[0], bsdf.inputs['Base Color'])
    return mat


_dr = FIELD['drape'].node_tree; _bsdf = _dr.nodes['Principled BSDF']; _src = _bsdf.inputs['Base Color'].links[0].from_socket if _bsdf.inputs['Base Color'].links else None      # the drape of an operating theatre under a hard light: a deep blue, not slate
if _src is not None:
    _dim = _dr.nodes.new('ShaderNodeMixRGB'); _dim.blend_type = 'MULTIPLY'; _dim.inputs[0].default_value = 1.; _dr.links.new(_src, _dim.inputs[1]); _dim.inputs[2].default_value = (.32, .42, .62, 1); _dr.links.new(_dim.outputs[0], _bsdf.inputs['Base Color'])
tissues['skin'] = scalp_material(dict(axis=(1, 0, 0), at=(1e6, 0, 0), reach=1., cells=1.))      # every part of the head's skin (the ears too) wears the scalp, not the toe
around = {name: shade('Around ' + name, **dict(spec, cols=[tuple(.78 * c for c in col) for col in spec['cols']])) for name, spec in TISSUE.items()}   # the surroundings sit a little under the subject
around['skin'] = FIELD['toe']
# What an added body is made of, read from the words of the action on the shelf.
ADDED = (('crystal|urate', dict(cols=[(.80, .82, .80), (.92, .93, .90), (1, 1, .98)], rough=.08, scale=1.2, relief=.05, coat=.9, warm=False, glow=.04)),
         ('gallstone|bile', dict(cols=[(.20, .26, .06), (.36, .40, .12), (.52, .50, .20)], rough=.3, scale=.9, relief=.4, coat=.4, warm=False)),
         ('stone|calcul|tartar', dict(cols=[(.42, .32, .14), (.62, .50, .26), (.78, .68, .42)], rough=.5, scale=1., relief=.6, coat=.15, warm=False)),
         ('plaque|pus', dict(cols=[(.74, .68, .40), (.86, .80, .54), (.93, .90, .70)], rough=.3, scale=.8, relief=.3, coat=.5, warm=False)),
         ('blood|bleed|perfus|hemorrh', dict(cols=[(.30, .0, .0), (.48, .02, .02), (.62, .05, .04)], rough=.06, scale=.3, relief=.05, coat=.9, warm=False, glass=.25)),
         ('urine|urin', dict(cols=[(.70, .56, .10), (.84, .72, .20), (.92, .84, .36)], rough=.05, scale=.3, relief=.05, coat=.9, warm=False, glass=.6)),
         ('acid|reflux|gastric', dict(cols=[(.34, .40, .02), (.44, .52, .04), (.56, .62, .10)], rough=.07, scale=.3, relief=.05, coat=.8, warm=False, glass=.5, glow=.06)),
         ('electrode', dict(cols=[(.60, .42, .10), (.88, .68, .20), (1., .86, .45)], rough=.22, scale=.3, relief=.02, coat=.4, warm=False, metal=.55, glow=.35)),      # amber polymer ribbon with gold contacts
         ('thread|suture', dict(cols=[(.04, .05, .12), (.07, .09, .20), (.12, .14, .28)], rough=.4, scale=2., relief=.1, warm=False)))
METAL = dict(cols=[(.52, .54, .58), (.66, .68, .72), (.80, .82, .85)], rough=.22, scale=.3, relief=.03, coat=.3, warm=False, metal=1., imagefile=None)
PLAIN = dict(deposit=dict(cols=[(.78, .74, .60), (.88, .85, .72), (.95, .93, .84)], rough=.3, scale=1., relief=.3, coat=.4, warm=False),
             flow=dict(cols=[(.78, .66, .40), (.86, .78, .54), (.93, .88, .70)], rough=.06, scale=.3, relief=.05, coat=.9, warm=False, glass=.5))
import re
import fluids
made = {}


def added(a):
    """Material of an action's own body."""
    if a.get('lining'): return tissues['organ']
    if a['family'] in ('insert', 'deploy', 'staple'): return FIELD['steel']
    else:
        hit = next(((pattern, s) for pattern, s in ADDED if re.search(pattern, a['words'], re.I)), None)
        spec, key = (hit[1], 'Added ' + hit[0].split('|')[0]) if hit else (PLAIN['flow' if a['family'] == 'flow' else 'deposit'], 'Added ' + a['family'])
    if key not in made:
        made[key] = shade(key, **spec)
        if spec.get('glass'): fluids.body(made[key], GRAIN, blood=key == 'Added blood')          # every fluid goes through fluids.body: never a flat sheet
    return made[key]


def mesh(name, v, f, mat):
    me = D.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
    ob = D.objects.new(name, me); S.collection.objects.link(ob); me.materials.append(mat)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); return ob


def stored(key, name, mat):
    from mesh_files import read
    data = read(CACHE, key)
    return None if data is None else mesh(name, *data, mat)


def key(o, prop, frame, val):
    setattr(o, prop, val); o.keyframe_insert(data_path=prop, frame=frame)


def visible(o, frames):
    """Show the object on exactly these scene frames."""
    frames = sorted(set(frames)); keys = {0: False}; run = None
    for f in frames + [None]:
        if run and (f is None or f != run[1] + 1): keys[run[0]] = True; keys[run[1] + 1] = False; run = None
        if f is not None: run = (run[0], f) if run else (f, f)
    for f, show in sorted(keys.items()):
        for k in ['hide_render', 'hide_viewport']: key(o, k, f, not show)


import os
ONLY = [int(f) for f in os.environ.get('COMPOSER_ONLY', '').split(',') if f]     # a look test: only these scene frames get their meshes, and the file is scene_preview.blend
SCENES = ONLY or range(ST.N + 30)
for kind in json.loads((CACHE / 'context.json').read_text())['tissues']:
    stored(f'ctx_{kind}', 'Around: ' + kind, around[kind])
# The set's own parts. A part an action reshapes shows that action's mesh while it runs and its end state afterwards.
for i, part in enumerate(LM['parts']):
    acts = [a for a in ST.actions if a.get('target') == i]
    covered = set()
    for a in acts:
        mat = tissues.get(part['slot'], tissues['organ']); k = a['index']
        final = [s for s in SCENES if ST.shown(a, s) == 'final' and not any(ST.shown(b, s) for b in acts if b['index'] > k)]
        o = stored(f'act{k}_final', f"{part['name']} after {a['name']}", mat)
        if o: visible(o, final)      # an empty run still hides it: an action that starts the frame its predecessor ends leaves no frame for the predecessor's end state, which must not stay on screen
        covered |= set(final)
        for s in SCENES:
            if ST.shown(a, s) == 'frame':
                o = stored(f'act{k}_{s:04d}', f"{part['name']} {a['name']} {s:04d}", mat)
                if o: visible(o, [s])
                covered.add(s)
    cuts = [a for a in acts if a['family'] == 'trephine']; material = tissues.get(part['slot'], tissues['organ']); worn = False
    if cuts and part['slot'] == 'bone':
        material = shade('Bone cut', **dict(TISSUE['bone'], cut=dict(axis=tuple(ST.d0), at=tuple(cuts[0]['at']), reach=float(cuts[0]['params'].get('radius_mm', 12)) + 2.5, cells=2.2 / GRAIN))); worn = True
    elif acts and part['slot'] == 'skin':      # a scalp that is cut: its own skin, and the dermis and fat in the wall of the wound
        reach = max(float(a['params'].get('radius_mm', a['params'].get('length_mm', 20) / 2)) for a in acts) + 3.
        material = scalp_material(dict(axis=tuple(ST.d0), at=tuple(acts[0]['at']), reach=reach, inner=((.55, .12, .10), (.93, .74, .50)), cells=.9 / GRAIN)); worn = True
    if worn:
        for ob in D.objects:
            if ob.type == 'MESH' and ob.name.startswith(part['name'] + ' '): ob.data.materials.clear(); ob.data.materials.append(material)
    o = stored(f'hero{i}', part['name'], material)
    if o and covered: visible(o, [s for s in SCENES if s not in covered])
    if part['slot'] == 'brain':          # the cortex rises and settles with each heartbeat (about 0.4 mm at 70 beats a minute; the surface is the thing that moves, so it is the surface that is scaled)
        for ob in [x for x in D.objects if x.type == 'MESH' and (x.name == part['name'] or x.name.startswith(part['name'] + ' '))]:
            for sc in SCENES:
                beat = (sc * 70. / 60. / 30.) % 1.; pulse = math.exp(-((beat - .12) / .07) ** 2) + .45 * math.exp(-((beat - .36) / .09) ** 2)
                key(ob, 'scale', sc, (1. + .0065 * pulse,) * 3)
# Bodies an action adds (deposits, streams, shafts, stitches).
for a in ST.actions:
    if a.get('target') is not None: continue
    if a.get('spares') or (a['family'] == 'insert' and a.get('instrument')): continue      # no body of its own: a removal that only takes a crust off, an instrument put in (the instrument is drawn below); parts.dynamic makes no mesh for them, and a missing mesh is a failed build
    mat = added(a); k = a['index']
    o = stored(f'act{k}_final', f"{a['name']} done", mat)
    if o: visible(o, [s for s in SCENES if ST.shown(a, s) == 'final'])
    for s in SCENES:
        if ST.shown(a, s) == 'frame':
            o = stored(f'act{k}_{s:04d}', f"{a['name']} {s:04d}", mat)
            if o: visible(o, [s])
for a in ST.actions:      # a human hair laid beside the threads, for scale, for as long as the thread action runs
    hair_file = CACHE / f"act{a['index']}_hair.npz"
    if a['family'] != 'thread' or not hair_file.exists(): continue
    d = np.load(hair_file); o = mesh('Human hair for scale', d['v'], d['f'], tissues['hair'])
    visible(o, [s_ for s_ in SCENES if a['start'] - (30 if a['step'] == 0 else 0) <= ST.film_clock(s_) < a['end']])
# Instruments: the warehouse's mesh for each action that names one, tip at the work, moved frame by frame along what the action does.
import pstate
from mathutils import Quaternion
steel = FIELD['steel']
drawn = {}
tools = pstate.instruments()
import warehouse as _W
for a in ST.actions:
    name = a.get('instrument')
    if not name or name not in tools: continue
    d = np.load(_W.STORE / tools[name]['files'][0]['path']); v = pstate.working_end(d['v'], (tools[name].get('normalised') or {}).get('tip_mm'))
    if a['family'] == 'trephine': v = v * (float(a['params'].get('radius_mm', 12)) + 1.) / float((tools[name].get('normalised') or {}).get('rim_mm', 12.))      # the cutter is the size of the window it cuts (its crown 1 mm outside the cut)
    o = mesh(f"Instrument: {name} for {a['name']}", v, d['f'], steel); o.rotation_mode = 'QUATERNION'
    for q in o.data.polygons: q.use_smooth = True
    # Machined steel: a fine bevel on every edge that catches the light, and normals weighted by face area so that flats stay flat and round parts stay round (the cuts leave sharp edges that rendered as a flat grey).
    bev = o.modifiers.new('Edge bevel', 'BEVEL'); bev.width = .03 * max(1., float(np.ptp(v, axis=0).max()) / 40.); bev.segments = 2; bev.limit_method = 'ANGLE'; bev.angle_limit = math.radians(30)
    wn_ = o.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL'); wn_.keep_sharp = True
    frames = []
    for s in SCENES:
        pose = ST.tool_pose(a, ST.film_clock(s))
        if pose is None: continue
        o.location = Vector(pose[0]); o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(pose[1]))
        o.keyframe_insert('location', frame=s); o.keyframe_insert('rotation_quaternion', frame=s); frames.append(s)
    if 'neural_implant' in name:      # an implant that has been seated stays in the opening to the end of the film: it is the thing the film is about
        pose = ST.tool_pose(a, a['end'] - 12)
        for s_ in SCENES:
            if ST.film_clock(s_) >= a['end'] - 11:
                o.location = Vector(pose[0]); o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(pose[1]))
                o.keyframe_insert('location', frame=s_); o.keyframe_insert('rotation_quaternion', frame=s_); frames.append(s_)
    if frames: visible(o, frames); drawn[a['index']] = o.name
(CACHE / 'instruments.json').write_text(json.dumps(drawn))
# The disc a trephine frees: it rests in its ring, then tips up and rises out of the opening (pstate.disc_pose). Bone: pale outer table, red diploe at the rim.
for a in ST.actions:
    if a['family'] != 'trephine' or not (CACHE / f"act{a['index']}_disc.npz").exists(): continue
    d = np.load(CACHE / f"act{a['index']}_disc.npz"); o = mesh(f"Bone disc cut by {a['name']}", d['v'], d['f'], shade('Bone disc', **dict(TISSUE['bone'], cut=dict(axis=(0, 0, 1), at=None, reach=0., cells=2.2 / GRAIN)))); o.rotation_mode = 'QUATERNION'
    toward = -Vector(a['into']); q0 = Vector((0, 0, 1)).rotation_difference(toward); frames = []
    for s_ in SCENES:
        pose = ST.disc_pose(a, ST.film_clock(s_))
        if pose is None: continue
        centre, tilt, spin = pose
        o.location = Vector(centre); o.rotation_quaternion = Quaternion(RIGHT, tilt) @ q0 @ Quaternion((0, 0, 1), spin)
        o.keyframe_insert('location', frame=s_); o.keyframe_insert('rotation_quaternion', frame=s_); frames.append(s_)
    if frames: visible(o, frames)
for a in ST.actions:      # a small warm lamp over the opening while threads go in, so that the fine work is lit as under the surgeon's own light (the hole is deep and the key light slants)
    if a['family'] != 'thread': continue
    lamp = D.lights.new('Thread lamp', 'POINT'); lamp.shadow_soft_size = 1.5; lamp.color = (1., .93, .82); lo = D.objects.new('Thread lamp', lamp); S.collection.objects.link(lo)
    lo.location = Vector(a['at']) + TOWARD * 16 + UP * 5
    for sc in SCENES:      # it comes up over 24 frames before the threads and goes down over the 12 after them: a lamp that switched on in one frame was a hard cut
        c = ST.film_clock(sc); on = min(1., max(0., (c - (a['start'] - 24)) / 24.)) * min(1., max(0., 1. - (c - a['end']) / 12.))
        lamp.energy = on * 2400. * K * K / 60.; lamp.keyframe_insert('energy', frame=sc)
# Debris: blood and chips leave an opened tissue, grains gather where a deposit forms, drops ride a stream.
water = fluids.body(shade('Water spray', [(.70, .80, .86), (.84, .91, .95), (.96, .98, 1.)], .03, .3, .03, coat=1., warm=False, glass=.9), GRAIN)
blood = fluids.body(shade('Blood', **ADDED[4][1]), GRAIN, blood=True); grain = shade('Grain', **ADDED[0][1])
chips = {}


def chip_of(slot):
    """What flies from a cut is the colour of what was cut: bone dust is pale, not pink."""
    if slot not in chips: chips[slot] = shade('Chip ' + slot, **dict(TISSUE.get(slot, TISSUE['organ']), warm=False))
    return chips[slot]


scene_of = lambda t: int(t) + ST.N + 30 if t < 0 else int(t)
hero_skin = {}; film_last = {}; film_low = {}
for spec in ST.debris() + ST.shards():
    if spec['kind'] == 'bead':          # blood at a cut edge: a glossy film that follows the edge (a tube between the points the blade or the knife has passed, closing up behind it), runs that follow gravity, a pool on the low side
        if spec['part'] not in hero_skin: hero_skin[spec['part']] = np.load(CACHE / f"hero{spec['part']}.npz")['v']
        v = hero_skin[spec['part']]; p0 = np.array(spec['at']); rel = v - p0; along = rel @ np.array(TOWARD); off = np.linalg.norm(rel - along[:, None] * np.array(TOWARD)[None], axis=1)
        near = np.where(off < 2.5)[0]
        if not len(near) or spec['end'] >= ST.N: continue
        top = v[near[along[near].argmax()]] + np.array(TOWARD) * .12
        first = scene_of(max(0, spec['start'])); last_frame = scene_of(spec['end']); r_ = .38 + .18 * spec['size']
        group = (spec['end'], spec['edge'])
        def grow(ob, f0, size0, size1, frames=18):
            key(ob, 'scale', f0, size0); key(ob, 'scale', f0 + frames, size1); key(ob, 'scale', last_frame, size1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, location=tuple(top)); joint = bpy.context.object; joint.name = 'Blood film'; joint.data.materials.append(blood)
        for q in joint.data.polygons: q.use_smooth = True
        visible(joint, range(first, last_frame + 1)); grow(joint, first, (.1, .1, .1), (r_ * 1.0, r_ * 1.0, r_ * .8))
        if group in film_last:      # the stretch of film from the last point of this edge to this one
            prev = film_last[group]; d = top - prev
            if 0 < np.linalg.norm(d) < 9.:
                bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=r_, depth=1., location=tuple((top + prev) / 2)); seg = bpy.context.object; seg.name = 'Blood film'; seg.data.materials.append(blood)
                for q in seg.data.polygons: q.use_smooth = True
                seg.rotation_mode = 'QUATERNION'; seg.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(d)); seg.scale = (1, 1, float(np.linalg.norm(d)))
                visible(seg, range(first, last_frame + 1)); key(seg, 'scale', first, (.05, .05, float(np.linalg.norm(d)))); key(seg, 'scale', first + 12, (1, 1, float(np.linalg.norm(d)))); key(seg, 'scale', last_frame, (1, 1, float(np.linalg.norm(d))))
        film_last[group] = top
        if spec.get('run'):      # a run: a long thin pool of blood that creeps down the skin under gravity (the screen's down) and stays
            L = spec['run'] * 1.4; bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, location=tuple(top)); run_ob = bpy.context.object; run_ob.name = 'Blood run'; run_ob.data.materials.append(blood)
            for q in run_ob.data.polygons: q.use_smooth = True
            visible(run_ob, range(first + 6, last_frame + 1))
            for f_, grown in ((first + 6, .02), (first + 6 + 160, 1.), (last_frame, 1.)):
                run_ob.location = Vector(top) - UP * (L * grown / 2) + TOWARD * .05; run_ob.scale = (.16, .55 * r_ + .15, max(L * grown / 2, .01))
                run_ob.keyframe_insert('location', frame=f_); run_ob.keyframe_insert('scale', frame=f_)
        low = film_low.get(spec['end'])
        if low is None or float(top @ np.array(UP)) < low[0]: film_low[spec['end']] = (float(top @ np.array(UP)), top, first, last_frame)
        continue
    mat = added(ST.actions[spec['deposit']]) if spec['kind'] == 'shard' else dict(blood=blood, chip=chip_of(spec.get('slot', 'organ')), grain=grain, water=water).get(spec['kind']) or added(next(a for a in ST.actions if a['family'] == 'flow' and a['path'][0] == spec['at']))
    at, way = Vector(spec['at']), Vector(spec['dir']).normalized()
    tool = next((a for a in ST.actions if a['index'] == spec.get('tool')), None)
    path = [Vector(p) for p in spec.get('path', [])]
    # Shards leave the very piece that is coming off, on the frame it goes: three for each piece of the deposit, from where parts.py put it.
    known = CACHE / f"act{spec.get('deposit')}_pieces.json"
    burst = []
    if spec['kind'] == 'shard' and known.exists():
        dep = ST.actions[spec['deposit']]
        for born, centre in json.loads(known.read_text()):
            gone = next((t for t in range(spec['start'], spec['end']) if (ST.progress(dep, t) or 0.) <= born), None)     # the first frame its share of the deposit is no longer drawn
            if gone is not None: burst += [(gone, Vector(centre))] * 3
    for i in range(len(burst) or spec['count']):
        f0 = rng.randint(spec['start'], max(spec['start'] + 1, spec['end'] - 10)); life = rng.randint(9, 20); r = spec['size'] * rng.uniform(.6, 1.5)
        shard = spec['kind'] == 'shard'
        if shard: f0 = rng.randint(spec['start'] + 14, max(spec['start'] + 15, spec['end'] - 13)); life = rng.randint(6, 12)      # while the tip is on the work
        if burst: f0, at = burst[i][0], burst[i][1]
        side = (RIGHT * rng.uniform(-1, 1) + UP * rng.uniform(-.6, 1) + way * rng.uniform(.2, 1)).normalized()
        travel = spec['reach'] * rng.uniform(.3, 1.)
        if tool is not None and not burst and ST.tool_pose(tool, f0) is not None: at = Vector(ST.tool_pose(tool, f0)[0])
        if f0 < -30 or f0 + life > ST.N - 1 or (ONLY and not any(f0 <= ST.film_clock(g) <= f0 + life for g in ONLY)): continue
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, location=at); o = bpy.context.object; o.name = 'Debris ' + spec['kind']; o.data.materials.append(mat)
        for q in o.data.polygons: q.use_smooth = spec['kind'] != 'shard'
        squash = (1., rng.uniform(.45, .8), rng.uniform(.25, .5)) if shard else (1., 1., 1.)      # a flake, not a ball
        spin = [rng.uniform(-9, 9) for _ in range(3)] if shard else None
        frames = [scene_of(f0 + round(life * u)) for u in (0., .5, 1.)]
        if frames != sorted(frames): bpy.data.objects.remove(o); continue            # a particle does not straddle the loop
        visible(o, range(frames[0], frames[-1] + 1))
        if path:
            s0 = rng.uniform(0, len(path) - 1.01); seg = int(s0); p0 = path[seg].lerp(path[seg + 1], s0 - seg); run = (path[min(seg + 1, len(path) - 1)] - path[seg]).normalized()
        for u, frame in zip((0., .5, 1.), frames):
            if path: p = p0 + run * travel * u + side * spec['size'] * 2
            elif spec.get('inward'): p = at + side * travel * (1 - u) ** 1.5
            else: p = at + side * travel * (u - .3 * u * u) - UP * travel * .35 * u * u
            if shard:                                               # thrown from the tip, then falling: it leaves the picture or washes down, it does not blink out
                p = at + side * travel * (u - .25 * u * u) - UP * travel * .9 * u * u
                key(o, 'rotation_euler', frame, tuple(w * u for w in spin))
            key(o, 'location', frame, tuple(p)); key(o, 'scale', frame, tuple(r * q * (1 - (.45 if not shard else .2) * u) for q in squash))
for _, (zlow, point, first_, last_) in film_low.items():      # where blood collects: the low side of the field
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=tuple(point)); pool = bpy.context.object; pool.name = 'Blood pool'; pool.data.materials.append(blood)
    for q in pool.data.polygons: q.use_smooth = True
    pool.location = Vector(point) - UP * 1.2 + TOWARD * .05; visible(pool, range(first_ + 40, last_ + 1))
    key(pool, 'scale', first_ + 40, (.1, .1, .1)); key(pool, 'scale', first_ + 200, (.35, 5., 1.8)); key(pool, 'scale', last_, (.35, 5., 1.8))
# Drape behind, world and lights of the dental scenes, scaled to this subject and turned to this view.
drape = shade('Backdrop', LOOK.get('backdrop_cols') or [(.02, .08, .11), (.06, .20, .25), (.14, .38, .44)], .55, .28, 3.5, coat=.15, warm=False, imagefile='leather_red_02_rough_1k.jpg')
far = 1.6 * LM['extent'] + 60
bpy.ops.mesh.primitive_plane_add(size=1); wall = bpy.context.object; wall.name = 'Drape'; wall.data.materials.append(drape)
wall.matrix_world = Matrix.Translation(CENTRE - TOWARD * far) @ Matrix((RIGHT, UP, TOWARD)).transposed().to_4x4() @ Matrix.Scale(60 * K * 27, 4)
if LOOK.get('drape'):      # the sterile drape: a blue cloth that closes round the neck and falls away over the shoulders, its edge the first thing round the field
    skin_part = next(p for p in LM['parts'] if p['slot'] == 'skin' and p['name'] == 'skin'); skin_v = np.load(CACHE / 'hero0.npz')['v'] if (CACHE / 'hero0.npz').exists() else None
    z_n = skin_part['lo'][2] + 8.; low = skin_v[skin_v[:, 2] < z_n + 12] if skin_v is not None else None
    cx, cy = (low[:, 0].mean(), low[:, 1].mean()) if low is not None and len(low) else (0., 0.); r0 = 46. if low is None or not len(low) else float(np.percentile(np.hypot(low[:, 0] - cx, low[:, 1] - cy), 60)) + 2.
    n_a, n_t = 120, 36; verts, faces = [], []
    for j in range(n_t + 1):
        t = j / n_t; z = z_n - 2. - 175. * t ** 1.3; r = r0 + (260. - r0) * t ** .75
        for i in range(n_a):
            th = 2 * math.pi * i / n_a; fold = 1. + .045 * math.sin(7 * th + 2.5 * t) * min(1., t * 3) + .02 * math.sin(17 * th + 5 * t) * min(1., t * 3)
            verts.append((cx + r * fold * math.cos(th), cy + r * fold * math.sin(th), z))
    for j in range(n_t):
        for i in range(n_a): faces.append((j * n_a + i, j * n_a + (i + 1) % n_a, (j + 1) * n_a + (i + 1) % n_a, (j + 1) * n_a + i))
    me = D.meshes.new('Drape'); me.from_pydata(verts, [], faces); me.update(); ob = D.objects.new('Sterile drape', me); S.collection.objects.link(ob); me.materials.append(FIELD['drape'])
    for q in me.polygons: q.use_smooth = True
world = D.worlds.new('Operating studio'); S.world = world; world.use_nodes = True; wn = world.node_tree
bg = wn.nodes['Background']; env = wn.nodes.new('ShaderNodeTexEnvironment'); env.image = D.images.load(str(WORK / 'anat_kit/assets/studio_small_09_2k.exr')); wn.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .45


def area(name, off, energy, size, color, size_y=None):
    light = D.lights.new(name, 'AREA'); light.energy = energy * K * K; light.shape = 'DISK' if size_y is None else 'RECTANGLE'; light.size = size * K
    if size_y: light.size_y = size_y * K
    light.color = color; o = D.objects.new(name, light); S.collection.objects.link(o)
    o.location = CENTRE + (RIGHT * off[0] + TOWARD * off[1] + UP * off[2]) * K; o.rotation_euler = (CENTRE - o.location).to_track_quat('-Z', 'Y').to_euler()


bg.inputs[1].default_value = LOOK.get('world', .45)
if LOOK.get('mirror'):      # the room is dark for the light that falls on things but bright for what a steel surface reflects: a surgical room, and a blade that shines instead of showing a grey slab
    lp = wn.nodes.new('ShaderNodeLightPath'); mixer = wn.nodes.new('ShaderNodeMath'); mixer.operation = 'MULTIPLY_ADD'; mixer.inputs[1].default_value = float(LOOK['mirror']); mixer.inputs[2].default_value = LOOK.get('world', .45)
    wn.links.new(lp.outputs['Is Glossy Ray'], mixer.inputs[0]); wn.links.new(mixer.outputs[0], bg.inputs[1])
area('Operatory softbox', (-12, 23, 26), 7200 * LOOK.get('key', 1.), LOOK.get('key_size', 13), (1, .925, .81))
area('Cool rim', (11, -4, 18), 3600, 7, (.73, .84, 1), 15)
area('Low fill', (8, 15, -9), 1500 * LOOK.get('fill', 1.), 12, (1, .78, .65))
cam = D.objects.new('Macro camera', D.cameras.new('Macro optics')); S.collection.objects.link(cam); S.camera = cam
cam.data.type = 'PERSP'; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 32; cam.data.clip_start = 1; cam.data.clip_end = 20 * ST.dist
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8; cam.data.dof.aperture_blades = 8
for action in D.actions:
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    if fc.data_path.endswith(('hide_render', 'hide_viewport')): continue
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
S.frame_set(0)
bpy.ops.file.pack_all(); bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(CACHE / ('scene_preview.blend' if ONLY else 'scene.blend')), compress=not ONLY)
print('BUILT', len(D.objects), 'objects')
