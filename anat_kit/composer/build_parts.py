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
import dress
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
PULSE = .00012     # how much the cortex swells with each heartbeat: a scale about the set's origin, which for a BodyParts3D head lies at the feet (about 1.6 m away), so .00012 is 0.2 mm at the cortex, 1.5 % of the 12 mm close shot. Run 10 had .0065: 10 mm, the whole close shot thrown a quarter of its height twice a beat (18 hard cuts, 3 pops)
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
    if cut.get('layers'):
        inner_colour = layered(nt, cut['layers'], vector or tc.outputs['Object'])
    else:
        cells = nodes.new('ShaderNodeTexVoronoi'); cells.inputs['Scale'].default_value = cut.get('cells', .6); link(vector or tc.outputs['Object'], cells.inputs['Vector'])
        inner = nodes.new('ShaderNodeValToRGB'); r = inner.color_ramp; dark, light = cut.get('inner', ((.30, .07, .05), (.80, .46, .36)))
        r.elements[0].position = .18; r.elements[0].color = (*dark, 1); r.elements[1].position = .62; r.elements[1].color = (*light, 1)
        link(cells.outputs['Distance'], inner.inputs[0]); inner_colour = inner.outputs[0]
    mixed = nodes.new('ShaderNodeMixRGB'); link(mask, mixed.inputs[0]); link(colour, mixed.inputs[1]); link(inner_colour, mixed.inputs[2])
    return mixed.outputs[0]


def layered(nt, kind, vector):
    """What a cut wall shows by depth: the mesh attribute `depth` is the distance (mm) from the nearest original surface of the layer, so both faces of a plate read alike and its middle is deepest.
    scalp: pale dermis at the skin and the galea, yellow fat lobules between; bone: ivory compact tables, red spongy diploe between them."""
    nodes = nt.nodes; link = nt.links.new
    attr = nodes.new('ShaderNodeAttribute'); attr.attribute_name = 'depth'
    cells = nodes.new('ShaderNodeTexVoronoi'); link(vector, cells.inputs['Vector'])
    fine = nodes.new('ShaderNodeTexNoise'); link(vector, fine.inputs['Vector']); fine.inputs['Scale'].default_value = 5.; fine.inputs['Detail'].default_value = 3.
    ramp = nodes.new('ShaderNodeValToRGB'); c = ramp.color_ramp
    if kind == 'scalp':
        cells.inputs['Scale'].default_value = 1.1; span = 2.3
        stops = [(0., (.88, .62, .54)), (.30, (.84, .56, .47)), (.46, (.93, .72, .30)), (1., (.97, .79, .38))]; edge, pit = (.74, .45, .16), None
    else:
        cells.inputs['Scale'].default_value = 2.4; span = 2.0
        stops = [(0., (.94, .89, .77)), (.20, (.91, .85, .72)), (.34, (.80, .38, .30)), (1., (.62, .16, .11))]; edge, pit = None, (.26, .04, .03)
    math_ = nodes.new('ShaderNodeMath'); math_.operation = 'DIVIDE'; math_.inputs[1].default_value = span; link(attr.outputs['Fac'], math_.inputs[0])
    wob = nodes.new('ShaderNodeMath'); wob.operation = 'MULTIPLY_ADD'; wob.inputs[1].default_value = .12; link(fine.outputs['Fac'], wob.inputs[0]); link(math_.outputs[0], wob.inputs[2])
    for k, (pos, col) in enumerate(stops):
        if k < 2: e = c.elements[k]; e.position = pos; e.color = (*col, 1)
        else: c.elements.new(pos).color = (*col, 1)
    link(wob.outputs[0], ramp.inputs[0]); colour = ramp.outputs[0]
    deep = nodes.new('ShaderNodeMapRange'); deep.interpolation_type = 'SMOOTHSTEP'; deep.inputs['From Min'].default_value = .26; deep.inputs['From Max'].default_value = .40; link(wob.outputs[0], deep.inputs[0])
    if edge:       # fat lobules: darker seams between cells, only where there is fat
        seam = nodes.new('ShaderNodeMapRange'); seam.interpolation_type = 'SMOOTHSTEP'; seam.inputs['From Min'].default_value = .35; seam.inputs['From Max'].default_value = .75; link(cells.outputs['Distance'], seam.inputs[0])
        w = nodes.new('ShaderNodeMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = .55; link(seam.outputs[0], w.inputs[0])
        w2 = nodes.new('ShaderNodeMath'); w2.operation = 'MULTIPLY'; link(w.outputs[0], w2.inputs[0]); link(deep.outputs[0], w2.inputs[1])
        mix = nodes.new('ShaderNodeMixRGB'); link(w2.outputs[0], mix.inputs[0]); link(colour, mix.inputs[1]); mix.inputs[2].default_value = (*edge, 1); colour = mix.outputs[0]
    if pit:        # spongy bone: dark marrow cavities at the cell centres, only in the diploe
        hole = nodes.new('ShaderNodeMapRange'); hole.interpolation_type = 'SMOOTHSTEP'; hole.inputs['From Min'].default_value = .10; hole.inputs['From Max'].default_value = .36
        hole.inputs['To Min'].default_value = 1.; hole.inputs['To Max'].default_value = 0.; link(cells.outputs['Distance'], hole.inputs[0])
        w2 = nodes.new('ShaderNodeMath'); w2.operation = 'MULTIPLY'; link(hole.outputs[0], w2.inputs[0]); link(deep.outputs[0], w2.inputs[1])
        mix = nodes.new('ShaderNodeMixRGB'); link(w2.outputs[0], mix.inputs[0]); link(colour, mix.inputs[1]); mix.inputs[2].default_value = (*pit, 1); colour = mix.outputs[0]
    return colour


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
    bone=dict(cols=[(.78, .68, .50), (.88, .80, .64), (.94, .88, .74)], rough=.36, scale=.9, relief=.4, coat=.3, sss=.12, warm=False),      # ivory compact bone, wet from the field
    tooth=dict(cols=[(.80, .76, .62), (.90, .87, .76), (.96, .94, .86)], rough=.2, scale=.4, relief=.1, coat=.5, sss=.2),
    cartilage=dict(cols=[(.62, .70, .74), (.76, .82, .85), (.88, .92, .93)], rough=.25, scale=.3, relief=.15, coat=.5, sss=.25),
    artery=dict(cols=[(.50, .04, .04), (.68, .09, .07), (.80, .16, .12)], rough=.3, scale=.4, relief=.2, coat=.4, sss=.2),
    vein=dict(cols=[(.13, .17, .38), (.20, .26, .52), (.30, .36, .60)], rough=.3, scale=.4, relief=.2, coat=.4, sss=.2),
    nerve=dict(cols=[(.74, .64, .30), (.86, .78, .44), (.93, .88, .60)], rough=.35, scale=.4, relief=.2, coat=.3, sss=.2),
    muscle=dict(cols=[(.34, .08, .07), (.55, .17, .14), (.72, .32, .26)], rough=.3, scale=.16, relief=.9, coat=.5, sss=.2, imagefile='leather_red_02_disp_1k.jpg', stretch=(1, 1, .25)),
    organ=dict(cols=[(.42, .13, .12), (.58, .24, .21), (.72, .36, .32)], rough=.25, scale=.22, relief=.35, coat=.5, sss=.3, imagefile='clinical_attached.png', usage='color'),
    brain=dict(cols=[(.66, .50, .46), (.80, .65, .59), (.90, .78, .71)], rough=.32, scale=.5, relief=1.4, coat=.5, sss=.4, vessels=.45, occlusion=1.2, warm=False),      # the heat that reddens a wound stays off the cortex: it is pink-grey and wet, not raw      # a wet, pink-grey cortex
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
    tone = S.ramp(nt, S.noise(nt, v, .05, 5, .65), [(.25, (.50, .27, .20)), (.5, (.63, .37, .29)), (.75, (.73, .47, .37))])
    red = S.ramp(nt, S.noise(nt, v, .35, 4, .7), [(.45, (0, 0, 0, 1)), (.75, (1, 1, 1, 1))])
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', red, .28), tone, (.66, .26, .22))
    wash = S.ramp(nt, S.noise(nt, v, .03, 4, .6), [(.30, (0, 0, 0, 1)), (.70, (1, 1, 1, 1))])
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', wash, .22), tone, (.55, .30, .10))
    stubble = S.ramp(nt, S.voronoi(nt, v, 9.0), [(.0, (1, 1, 1, 1)), (.16, (0, 0, 0, 1))])      # the dark stipple of the follicles on a shaved scalp
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', stubble, .20), tone, (.30, .20, .17))
    pores = S.voronoi(nt, v, 3.4); fine = S.noise(nt, v, 3.2, 4, .6)
    return tone, S.math_(nt, 'ADD', S.math_(nt, 'MULTIPLY', pores, .8), S.math_(nt, 'MULTIPLY', fine, .6))


def raw_underside(nt, colour):
    """The face of a turned flap that was against the skull: raw, wet, pearly pink-white fascia with red blood-stained patches. It is the face whose object-space normal looks away from the camera."""
    nodes = nt.nodes; link = nt.links.new
    tc = nodes.new('ShaderNodeTexCoord'); dot = nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; link(tc.outputs['Normal'], dot.inputs[0]); dot.inputs[1].default_value = tuple(ST.d0)
    inner = nodes.new('ShaderNodeMapRange'); inner.interpolation_type = 'SMOOTHSTEP'; link(dot.outputs['Value'], inner.inputs[0])
    inner.inputs['From Min'].default_value = .35; inner.inputs['From Max'].default_value = -.10; inner.inputs['To Min'].default_value = 0.; inner.inputs['To Max'].default_value = 1.      # the cut wall round the flap is raw too: with only the far face raw, the freed scalp was a clean pink puck (brain-implant stills, 8 Dec)
    n1 = nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = .35; n1.inputs['Detail'].default_value = 4.; link(tc.outputs['Object'], n1.inputs['Vector'])
    pearly = nodes.new('ShaderNodeValToRGB'); r = pearly.color_ramp; r.elements[0].position = .35; r.elements[0].color = (.74, .30, .27, 1); r.elements[1].position = .62; r.elements[1].color = (.94, .80, .74, 1)
    link(n1.outputs['Fac'], pearly.inputs[0])
    n2 = nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = .55; n2.inputs['Detail'].default_value = 3.; link(tc.outputs['Object'], n2.inputs['Vector'])
    stain = nodes.new('ShaderNodeMapRange'); stain.interpolation_type = 'SMOOTHSTEP'; stain.inputs['From Min'].default_value = .52; stain.inputs['From Max'].default_value = .66; link(n2.outputs['Fac'], stain.inputs[0])
    soft = nodes.new('ShaderNodeMath'); soft.operation = 'MULTIPLY'; soft.inputs[1].default_value = .55; link(stain.outputs[0], soft.inputs[0])
    blot = nodes.new('ShaderNodeMixRGB'); link(soft.outputs[0], blot.inputs[0]); link(pearly.outputs[0], blot.inputs[1]); blot.inputs[2].default_value = (.46, .035, .03, 1)
    mixed = nodes.new('ShaderNodeMixRGB'); link(inner.outputs[0], mixed.inputs[0]); link(colour, mixed.inputs[1]); link(blot.outputs[0], mixed.inputs[2])
    return mixed.outputs[0]


def scalp_material(cut, raw=False):
    mat = FIELD_SHADING.material('Scalp', None, rough=.46, sss=.8, sss_scale=1.3, coat=.25, coat_rough=.14, sheen=.25, build=b_scalp, bump_strength=.7, bump_dist=.22)
    nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']; source = bsdf.inputs['Base Color'].links[0].from_socket
    colour = wall_mix(nt, source, cut)
    if raw: colour = raw_underside(nt, colour); bsdf.inputs['Roughness'].default_value = .3; bsdf.inputs['Coat Weight'].default_value = .6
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
         ('blood|bleed|perfus|hemorrh', dict(cols=[(.24, .004, .004), (.38, .009, .008), (.52, .028, .022)], rough=.07, scale=.3, relief=.03, coat=1., warm=False)),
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


FIELD_OF = {}


def add_depth(o, i):
    """Mesh attribute `depth`: the original field of part i (distance in mm from its nearest surface, positive inside) at each vertex, read by the layered cut walls (layered()). Trilinear on the part's grid."""
    if o is None: return o
    if i not in FIELD_OF:
        path = CACHE / f'herofield{i}.npz'; d = np.load(path) if path.exists() else None
        FIELD_OF[i] = None if d is None else ([np.asarray(d[k], float) for k in 'xyz'], np.asarray(d['f'], float))
    if FIELD_OF[i] is None: return o
    axes, f = FIELD_OF[i]; me = o.data; n = len(me.vertices); v = np.zeros(n * 3); me.vertices.foreach_get('co', v); v = v.reshape(n, 3)
    h = float(axes[0][1] - axes[0][0]); g = np.stack([(v[:, k] - axes[k][0]) / h for k in range(3)], 1); i0 = np.floor(g).astype(int); t = g - i0
    out = np.zeros(n)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                idx = [np.clip(i0[:, k] + dd, 0, f.shape[k] - 1) for k, dd in enumerate((dx, dy, dz))]
                w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                out += w * f[idx[0], idx[1], idx[2]]
    attr = me.attributes.new('depth', 'FLOAT', 'POINT'); attr.data.foreach_set('value', np.clip(out, 0., 6.).astype('f'))
    return o


def stored(key, name, mat):
    from mesh_files import read
    if os.environ.get('COMPOSER_PLATES') == 'draft' and (CACHE / (key + '_lo.npz')).exists(): key += '_lo'      # parts.DRAFT_VERTS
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
        o = add_depth(stored(f'act{k}_final', f"{part['name']} after {a['name']}", mat), i)
        if o: visible(o, final)      # an empty run still hides it: an action that starts the frame its predecessor ends leaves no frame for the predecessor's end state, which must not stay on screen
        covered |= set(final)
        for s in SCENES:
            if ST.shown(a, s) == 'frame':
                o = add_depth(stored(f'act{k}_{s:04d}', f"{part['name']} {a['name']} {s:04d}", mat), i)
                if o: visible(o, [s])
                covered.add(s)
    cuts = [a for a in acts if a['family'] == 'trephine']; material = tissues.get(part['slot'], tissues['organ']); worn = False
    if cuts and part['slot'] == 'bone':
        material = shade('Bone cut', **dict(TISSUE['bone'], cut=dict(axis=tuple(ST.d0), at=tuple(cuts[0]['at']), reach=float(cuts[0]['params'].get('radius_mm', 12)) + 2.5, layers='bone'))); worn = True
    elif acts and part['slot'] == 'skin':      # a scalp that is cut: its own skin, and the dermis and fat in the wall of the wound
        reach = max(float(a['params'].get('radius_mm', a['params'].get('length_mm', 20) / 2)) for a in acts) + 3.
        material = scalp_material(dict(axis=tuple(ST.d0), at=tuple(acts[0]['at']), reach=reach, layers='scalp')); worn = True
    if worn:
        for ob in D.objects:
            if ob.type == 'MESH' and ob.name.startswith(part['name'] + ' '): ob.data.materials.clear(); ob.data.materials.append(material)
    o = add_depth(stored(f'hero{i}', part['name'], material), i)
    if o and covered: visible(o, [s for s in SCENES if s not in covered])
    if part['slot'] == 'brain':          # the cortex rises and settles with each heartbeat (about 0.4 mm at 70 beats a minute; the surface is the thing that moves, so it is the surface that is scaled)
        for ob in [x for x in D.objects if x.type == 'MESH' and (x.name == part['name'] or x.name.startswith(part['name'] + ' '))]:
            for sc in SCENES:
                beat = (sc * 70. / 60. / 30.) % 1.; pulse = math.exp(-((beat - .14) / .1) ** 2) + .4 * math.exp(-((beat - .40) / .12) ** 2)
                key(ob, 'scale', sc, (1. + PULSE * pulse,) * 3)
# Bodies an action adds (deposits, streams, shafts, stitches).
for a in ST.actions:
    if a.get('target') is not None: continue
    if a.get('spares') or (a['family'] in ('insert', 'thread') and (a.get('instrument') or a['family'] == 'thread')): continue      # no body of its own: a removal that only takes a crust off, an instrument put in (the instrument is drawn below); parts.dynamic makes no mesh for them, and a missing mesh is a failed build
    mat = added(a); k = a['index']
    o = stored(f'act{k}_final', f"{a['name']} done", mat)
    if o: visible(o, [s for s in SCENES if ST.shown(a, s) == 'final'])
    for s in SCENES:
        if ST.shown(a, s) == 'frame':
            o = stored(f'act{k}_{s:04d}', f"{a['name']} {s:04d}", mat)
            if o: visible(o, [s])
# Instruments: the warehouse's mesh for each action that names one, tip at the work, moved frame by frame along what the action does.
import pstate
from mathutils import Quaternion
steel = FIELD['steel']
drawn = {}
tools = pstate.instruments()
import warehouse as _W
micro_needles = []
for a in ST.actions:
    name = a.get('instrument')
    if not name or name not in tools: continue
    if 'needle' in name and ST.steps[a['step']]['view'].startswith('micro'): micro_needles.append(a); continue      # the fine needle of micro.py takes its place in a close shot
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
    visible(o, frames)
    if frames: drawn[a['index']] = o.name
SAMPLE = sorted(SCENES) if ONLY else sorted(set(list(range(0, ST.N + 30, 3)) + [0, ST.N - 1, ST.N, ST.N + 29]))      # frames a keyed value is written on (it is piecewise linear in between)


def track(owner, prop, fn, frames=None):
    for sc in (frames if frames is not None else SAMPLE): key(owner, prop, sc, fn(ST.film_clock(sc)))


def state_of(a, t):
    """How far an action has run on film frame t: its progress while it runs, 1 after it, 0 before."""
    u = ST.progress(a, t)
    return (1. if t >= a['end'] else 0.) if u is None else u


pulse = D.objects.new('Cortex pulse', None); S.collection.objects.link(pulse)      # everything laid on the cortex or the dura rises and settles with it
for sc in SCENES:
    beat = (sc * 70. / 60. / 30.) % 1.; pl = math.exp(-((beat - .14) / .1) ** 2) + .4 * math.exp(-((beat - .40) / .12) ** 2); key(pulse, 'scale', sc, (1. + PULSE * pl,) * 3)
# ---- parts that belong to shots of one scale. render.py shows a collection only while the camera's field is within its field_min .. field_max (mm).
# During a dissolve one film frame is rendered twice, with the outgoing camera and with the incoming one, from the same scene: a part that must be in one of the two
# pictures only cannot be switched by frame, it pops in the other (brain-implant runs 11, 13, 14: the close-up cortex and vessels in the macro shot, the scalp's blood across the close shot).
close_c = wide_c = S.collection
_close = [ST.camera(*ST.shot_of(b0 + 20))[2] for x, b0 in zip(ST.steps, ST.starts) if str(x.get('view', '')).startswith('micro')]
if _close:
    close_c = D.collections.new('Close shots only'); close_c['field_max'] = 3. * max(_close); S.collection.children.link(close_c)
    wide_c = D.collections.new('Wider shots only'); wide_c['field_min'] = 3. * max(_close); S.collection.children.link(wide_c)


def to_collection(ob, c):
    """Move an object the builder linked to the scene into `c`."""
    if c is not S.collection:
        for old in list(ob.users_collection): old.objects.unlink(ob)
        c.objects.link(ob)


# ---- close work on the cortex: the threads lowered one by one by a fine needle, the dimple, the glow of the contacts
thread_actions = [a for a in ST.actions if a['family'] == 'thread' and (CACHE / f"thr{a['index']}.npz").exists()]
if thread_actions:
    import micro
    a = thread_actions[0]; k = a['index']; data = np.load(CACHE / f'thr{k}.npz'); n_thr = sum(1 for key_ in data.files if key_.startswith('p'))
    into = Vector(a['into']).normalized(); at_c = Vector(a['at']); cortex_i = a['on'] if a.get('on') is not None else next(i for i, p_ in enumerate(LM['parts']) if p_['slot'] == 'brain')
    spikes = micro.spikes_group(n_thr); Wc = lambda t: min(1., max(0., t))

    def with_spikes(mat):
        g = mat.node_tree.nodes.new('ShaderNodeGroup'); g.node_tree = spikes; return g

    def principled(name, base, rough, metal=0., coat=0.):
        m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .05
        return m, b

    def glow_into(mat, bsdf, strength_socket, colour=(.30, .72, 1.)):
        nt = mat.node_tree; nt.links.new(strength_socket, bsdf.inputs['Emission Strength']); bsdf.inputs['Emission Color'].default_value = (*colour, 1)

    def math_node(nt, op, a_=None, b_=None, c_=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for k_, v_ in enumerate((a_, b_, c_)):
            if v_ is None: continue
            if hasattr(v_, 'is_output'): nt.links.new(v_, n.inputs[k_])
            else: n.inputs[k_].default_value = v_
        return n.outputs[0]

    ent_pts = [np.asarray(data[f'p{i}'][8], float) for i in range(n_thr)]
    # the pial surface: wet, pale pink-grey, a clear sheen over it
    pial = shade('Pial surface', cols=[(.50, .26, .23), (.64, .38, .33), (.76, .52, .46)], rough=.14, scale=7., relief=.03, coat=.7, warm=False)
    pb = pial.node_tree.nodes['Principled BSDF']; ng = with_spikes(pial); tcn = pial.node_tree.nodes.new('ShaderNodeTexCoord'); total = None
    for i, e in enumerate(ent_pts):
        dist_ = pial.node_tree.nodes.new('ShaderNodeVectorMath'); dist_.operation = 'DISTANCE'; pial.node_tree.links.new(tcn.outputs['Object'], dist_.inputs[0]); dist_.inputs[1].default_value = tuple(e)
        near_ = math_node(pial.node_tree, 'DIVIDE', dist_.outputs['Value'], .4); sq_ = math_node(pial.node_tree, 'POWER', near_, 2.); fall_ = math_node(pial.node_tree, 'EXPONENT', math_node(pial.node_tree, 'MULTIPLY', sq_, -1.))
        term = math_node(pial.node_tree, 'MULTIPLY', fall_, ng.outputs[f'p{i}']); total = term if total is None else math_node(pial.node_tree, 'ADD', total, term)
    glow_into(pial, pb, math_node(pial.node_tree, 'MULTIPLY', total, 3.))
    artery, _ = principled('Pial artery', (.50, .018, .016), .32, 0., 0.); vein, _ = principled('Pial vein', (.17, .035, .09), .34, 0., 0.)
    amber, ab = principled('Thread polymer', (.78, .46, .10), .22, 0., .6)
    nt_ = amber.node_tree; ng2 = with_spikes(amber); tc2 = nt_.nodes.new('ShaderNodeTexCoord'); hgt = nt_.nodes.new('ShaderNodeVectorMath'); hgt.operation = 'DOT_PRODUCT'; nt_.links.new(tc2.outputs['Object'], hgt.inputs[0]); hgt.inputs[1].default_value = tuple(ST.d0)
    above = math_node(nt_, 'SUBTRACT', hgt.outputs['Value'], float(at_c @ Vector(ST.d0)))      # height over the cortex surface at the threads
    wave_ = math_node(nt_, 'MULTIPLY', math_node(nt_, 'POWER', math_node(nt_, 'MULTIPLY_ADD', math_node(nt_, 'SINE', math_node(nt_, 'MULTIPLY', math_node(nt_, 'SUBTRACT', math_node(nt_, 'MULTIPLY', above, .55), math_node(nt_, 'MULTIPLY', ng2.outputs['clock'], 1.5)), 2 * math.pi)), .5, .5), 10.), ng2.outputs['wave'])
    mask_ = nt_.nodes.new('ShaderNodeMapRange'); nt_.links.new(above, mask_.inputs[0]); mask_.inputs['From Min'].default_value = -.1; mask_.inputs['From Max'].default_value = .8
    glow_into(amber, ab, math_node(nt_, 'MULTIPLY', math_node(nt_, 'MULTIPLY', wave_, mask_.outputs[0]), 5.))
    pad_mats = []
    for i in range(n_thr):
        gm, gb = principled(f'Contact {i}', (1., .74, .28), .2, 1., 0.); gg = with_spikes(gm); glow_into(gm, gb, math_node(gm.node_tree, 'ADD', math_node(gm.node_tree, 'MULTIPLY', gg.outputs[f'p{i}'], 10.), .0), (.45, .85, 1.)); pad_mats.append(gm)
    coll = close_c; centre_c = np.array(a['at'], float); half = 8.
    brain_v, brain_f, off_ = [], [], 0
    for i_, p_ in enumerate(LM['parts']):      # the whole cortex under the window: the gyri are separate meshes and the window spans their joins
        if p_['slot'] != 'brain': continue
        z_ = np.load(CACHE / f'hero{i_}.npz'); brain_v.append(z_['v']); brain_f.append(z_['f'] + off_); off_ += len(z_['v'])
    hv = dict(v=np.concatenate(brain_v), f=np.concatenate(brain_f))
    pat, info = micro.patch(coll, 'Pial window', hv['v'], hv['f'], centre_c, np.array(TOWARD), np.array(RIGHT), np.array(UP), half, .05, pial, ent_pts)
    pat.parent = pulse
    window = lambda t: t >= a['start'] - 20      # before the dissolve into the close shot begins; these parts are in the close shots' collection, so a wider shot never shows them
    pn_ = pial.node_tree; pval = pn_.nodes.new('ShaderNodeValue'); pval.name = 'fade'; pn_.links.new(pval.outputs[0], pn_.nodes['Principled BSDF'].inputs['Alpha'])
    for sc in SAMPLE:      # the close window takes over from the macro cortex over the dissolve
        pval.outputs[0].default_value = min(1., max(0., (ST.film_clock(sc) - (a['start'] - 20)) / 17.)); pn_.keyframe_insert(data_path='nodes["fade"].outputs[0].default_value', frame=sc)
    visible(pat, [sc for sc in SCENES if window(ST.film_clock(sc))])
    for i in range(n_thr):
        sk = pat.data.shape_keys.key_blocks[f'Dimple {i}']
        for sc in (SCENES if ONLY else [x for x in range(0, ST.N + 30) if window(ST.film_clock(x))]):
            sk.value = ST.dimple(a, i, ST.film_clock(sc)); sk.keyframe_insert('value', frame=sc)
    patch_surf = dress.Surface(np.array([pp.co[:] for pp in pat.data.vertices]), np.array([list(q.vertices) for q in pat.data.polygons]), TOWARD)
    for ob in micro.vessels(coll, np.random.default_rng(5), patch_surf, centre_c, np.array(RIGHT), np.array(UP), np.array(TOWARD), half, ent_pts, artery, vein):
        ob.parent = pulse; visible(ob, [sc for sc in SCENES if window(ST.film_clock(sc))])
    if a['params'].get('hair'):      # a human hair (70 micrometres) lies on the cortex in front of the threads, for scale
        cam_aim, cam_d, _ = ST.camera(*ST.shot_of(a['start'] + 100)); r_, u_ = ST.frame_up(np.array(cam_d), getattr(ST, '_roll', 0.)); plumb_ = np.array(TOWARD)
        tan_up = u_ - (u_ @ plumb_) * plumb_; tan_up /= np.linalg.norm(tan_up); tan_r = r_ - (r_ @ plumb_) * plumb_; tan_r /= np.linalg.norm(tan_r)
        c_h = centre_c - tan_up * 1.0; pts_h = []
        for sh in np.linspace(-2.6, 2.6, 70):
            q = c_h + tan_r * sh + tan_up * .22 * math.sin(sh * 1.5); hit = patch_surf.snap(q, lift=.03); pts_h.append(hit[0] if hit else q)
        hv_, hf_ = micro.tube_arrays(micro.chaikin(np.array(pts_h), 1), .035, 8); hair_ob = mesh('Human hair for scale', hv_, hf_, tissues['hair']); hair_ob.parent = pulse; to_collection(hair_ob, close_c)
        visible(hair_ob, [sc for sc in SCENES if window(ST.film_clock(sc))])
    rake = D.lights.new('Micro raking light', 'SPOT'); rake.shadow_soft_size = 1.2; rake.color = (1., .95, .88); rake.spot_size = math.radians(40); rake.spot_blend = .6
    cam_aim, cam_d, _ = ST.camera(*ST.shot_of(a['start'] + 100)); side_ = np.cross(np.array(cam_d), np.array(TOWARD)); side_ /= np.linalg.norm(side_ + 1e-9)
    rake_o = D.objects.new('Micro raking light', rake); S.collection.objects.link(rake_o); rake_o.location = Vector(centre_c) + TOWARD * 2.5 + Vector(side_) * 11.
    rake_o.rotation_euler = (Vector(centre_c) + TOWARD * 1.5 - rake_o.location).to_track_quat('-Z', 'Y').to_euler()
    for sc in SCENES:      # it comes up with the close shot (a lamp that switched on in a frame would be a cut)
        t = ST.film_clock(sc); rake.energy = 2600. * min(1., max(0., (t - (a['start'] - 24)) / 24.)); rake.keyframe_insert('energy', frame=sc)
    signals_step = next((i_ for i_, x in enumerate(ST.steps) if x['id'] == 'signals'), a['step'] + 1)
    after = ST.starts[signals_step + 1] if signals_step + 1 < len(ST.starts) else ST.N      # the step that follows the close work: a macro view, where the threads are drawn at their macro width
    for variant, draw in (('micro', 1.), ('macro', pstate.DRAWN['macro'])):
        for i, (tob, pads, path, entry) in enumerate(micro.threads(close_c if variant == 'micro' else wide_c, data, draw, amber, pad_mats)):
            tob.parent = pulse; frames = []
            for sc in SCENES:
                t = ST.film_clock(sc); t0 = ST.thread_clock(a, i)
                # both widths from the thread's arrival: each is in the collection of the shots that draw it
                if not (t0 - pstate.ARRIVE <= t): continue
                tob.location = -into * ST.thread_lift(a, i, t) if variant == 'micro' else Vector((0, 0, 0)); tob.keyframe_insert('location', frame=sc); frames.append(sc)
            visible(tob, frames); visible(pads, frames)
    nv, nf = micro.needle_mesh(); needle_mat, _ = principled('Fine needle steel', (.80, .82, .86), .24, .8, 0.); needle = mesh('Insertion needle (fine)', nv, nf, needle_mat); needle.rotation_mode = 'QUATERNION'; needle.parent = pulse; frames = []
    for sc in SCENES:
        t = ST.film_clock(sc); i = ST.needle_thread(a, t)
        if i is None or t >= after + 16: continue
        lift = ST.needle_lift(a, i, t)
        if lift >= .999 * pstate.HIGH and t > ST.thread_clock(a, n_thr - 1): continue
        tip = Vector(data[f'p{i}'][-1]) - into * lift; needle.location = tip; needle.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(data[f'p{i}'][8]) - Vector(data[f'p{i}'][-1]))      # along the thread's shank, through the entry
        needle.keyframe_insert('location', frame=sc); needle.keyframe_insert('rotation_quaternion', frame=sc); frames.append(sc)
    visible(needle, frames)
    for b_ in micro_needles: drawn[b_['index']] = needle.name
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
    visible(o, frames)
for a in ST.actions:      # a small warm lamp over the opening while threads go in, so that the fine work is lit as under the surgeon's own light (the hole is deep and the key light slants)
    if a['family'] != 'thread': continue
    # The lamp is on from the moment the cortex is first seen: where a dura is opened before the threads, from a third of the way into that cut. Lit only from the
    # threads on, the cortex under the folded dura was a dark hole in the shot that shows it for the first time (brain-implant run 17, f700-770).
    opened = [b for b in ST.actions if 'dura' in str(b.get('name', '')) and b['start'] < a['start']]
    LAMP_ON = (opened[0]['start'] + (opened[0]['end'] - opened[0]['start']) // 3) if opened else a['start']
    lamp = D.lights.new('Thread lamp', 'POINT'); lamp.shadow_soft_size = 1.5; lamp.color = (1., .93, .82); lo = D.objects.new('Thread lamp', lamp); S.collection.objects.link(lo)
    lo.location = Vector(a['at']) + TOWARD * 16 + UP * 5
    for sc in SCENES:      # it comes up over 24 frames before the threads and goes down over the 12 after them: a lamp that switched on in one frame was a hard cut
        c = ST.film_clock(sc); on = min(1., max(0., (c - (LAMP_ON - 24)) / 24.)) * min(1., max(0., 1. - (c - a['end']) / 12.))
        lamp.energy = on * 2400. * K * K / 60.; lamp.keyframe_insert('energy', frame=sc)
# ---- the flap an excise leaves hinged, and the blood at every cut of the skin
blood = fluids.body(shade('Blood', **ADDED[4][1]), GRAIN, mottle=.45, ripple=.7, rim=.03, blood=True)
_bb = blood.node_tree.nodes['Principled BSDF']; _bb.inputs['Roughness'].default_value = .2; _bb.inputs['Coat Weight'].default_value = .45; _bb.inputs['Coat Roughness'].default_value = .12      # wet, but its highlight is a glint, not a white sheet
UNIT = lambda v: Vector(v).normalized()
for a in ST.actions:      # the flap: the solid the cut frees, turned back about its hinge chord (primitives.FLAP_HINGE below the landmark)
    flap_file = CACHE / f"act{a['index']}_flap.npz"
    if a['family'] != 'excise' or not a['params'].get('flap') or not flap_file.exists(): continue
    d = np.load(flap_file); R = float(a['params'].get('radius_mm', 7)); axis = np.array(a['axis'], float); axis /= np.linalg.norm(axis)
    hinge = np.array(a['at'], float) - axis * pstate.FLAP_HINGE * R; side = Vector(np.cross(axis, np.array(a['into'], float))).normalized()
    flap_mat = scalp_material(dict(axis=tuple(ST.d0), at=tuple(a['at']), reach=R + 6., layers='scalp'), raw=True)
    o = add_depth(mesh(f"Scalp flap turned back by {a['name']}", d['v'], d['f'], flap_mat), a['target'])
    o.data.transform(Matrix.Translation(-Vector(hinge))); o.location = Vector(hinge); o.rotation_mode = 'QUATERNION'; frames = []
    for sc in SCENES:
        ang = ST.flap_angle(a, ST.film_clock(sc))
        if ang is None: continue
        o.rotation_quaternion = Quaternion(side, -ang); o.keyframe_insert('rotation_quaternion', frame=sc); frames.append(sc)
    if frames: o.keyframe_insert('location', frame=frames[0])
    visible(o, frames)
cuts_seen = {}
for a in ST.actions:      # blood: a wet film on each lip of a cut skin, the cut filled, a few runs over the skin, a pool on the low side
    if a['family'] not in ('incise', 'excise') or not a.get('instrument') or a.get('on') is None or LM['parts'][a['on']]['slot'] != 'skin': continue
    part = a['on']
    if part not in cuts_seen:
        hv = np.load(CACHE / f'hero{part}.npz'); cuts_seen[part] = dress.Surface(hv['v'], hv['f'], TOWARD)
    skin_surface = cuts_seen[part]; rng_ = np.random.default_rng(31 + a['index']); coll = wide_c      # blood on the skin is not in the close shots: the rim's lay between that camera and the cortex as a dark red bar (run 11)
    later = [b for b in ST.actions if b.get('target') == a.get('target') and b['index'] > a['index']]
    stop_clock = min([b['start'] + ((b['end'] - b['start']) // 2 if b['params'].get('flap') else 0) for b in later] or [ST.N + 400])      # what a later cut of the same skin replaces goes with it
    L_ = float(a['params'].get('length_mm', 22))

    def when(fn, level):
        """First film frame at which fn(t) reaches level (the action's end when it never does before)."""
        t0 = a['start'] - (ST.preroll if a['step'] == 0 else 0)
        return next((t for t in range(t0, a['end'] + 1) if fn(t) >= level), a['end'])

    def smear_on(ob, fn, until=None):
        """Show a ribbon as far as fn(film frame) says (0..1) on every sampled frame; hidden while nothing of it is there or after `until`."""
        shown = []
        for sc in SAMPLE:
            t = ST.film_clock(sc); g = fn(t)
            if g > .004 and (until is None or t < until): dress.grow(ob, sc, g); shown.append(sc)
        visible(ob, [sc for sc in SCENES if (fn(ST.film_clock(sc)) > .004) and (until is None or ST.film_clock(sc) < until)])

    def run_from(point, length, born, width, ob_name='Blood run', until=None):
        pts, nrm = dress.run_path(skin_surface, point, np.array(UP), np.array(RIGHT), length, rng_); n = len(pts)
        pts = dress.smooth_path(pts); widths = width * (.75 + .5 * np.abs(dress.wobble(n, rng_, .5, 3))) * np.concatenate([np.linspace(.9, 1., n // 3 + 1), np.linspace(1., .7, n - n // 3 - 1)])
        widths[-4:] *= np.array([1.15, 1.5, 1.7, .6]); heights = .22 + .34 * widths / width * .5
        ob = dress.ribbon(coll, ob_name, pts, nrm, widths, heights, blood); smear_on(ob, lambda t: min(1., max(0., (t - born) / 130.)) ** .55, until)

    if a['family'] == 'incise':
        (left, right_), (nl, nr) = dress.lips(skin_surface, a, rng_); front = lambda t: state_of(a, t)
        grown = lambda t: max(0., min(1., (L_ * front(t) - 1.2) / L_)); n_ = len(left); gap_ = float(a['params'].get('gap_mm', 2))
        for pts, nrm in ((left, nl), (right_, nr)):      # a glossy film over each lip
            taper_ = np.clip(np.sin(np.pi * (np.arange(n_) + .5) / n_) ** .5, .12, 1.)      # a film that thins out to nothing where the cut closes at its ends
            ob = dress.ribbon(coll, 'Blood film', pts, nrm, dress.film_radii(n_, rng_, .9) * taper_, [.4] * n_, blood); smear_on(ob, grown, stop_clock)
        mid = [(np.array(p) + np.array(q)) / 2 for p, q in zip(left, right_)]; nmid = [(np.array(p) + np.array(q)) / 2 for p, q in zip(nl, nr)]
        span = [float(np.linalg.norm(np.array(p) - np.array(q))) for p, q in zip(left, right_)]
        ob = dress.ribbon(coll, 'Blood in the cut', [m - np.array(n) * 1.5 for m, n in zip(mid, nmid)], nmid, [max(.2, .9 * w) for w in span], [.10] * n_, blood); smear_on(ob, grown, stop_clock)      # blood lies in the floor of the cut and leaves its walls to be seen: filled to the brim it read as a red jelly capsule (run 10)
        for y, length, width in ((.03, 15., 1.7), (.2, 9., 1.2), (.46, 6., 1.0)):      # runs from the low end of the cut and from two points of its lips
            k = int(y * (n_ - 1)); start = (left if k % 2 == 0 else right_)[k]
            run_from(start, length, when(grown, y), width, until=stop_clock)      # a run on skin that a later cut takes away goes with that skin: it hung in the air over the skull opening and crossed the close shot as a dark red bar (run 11)
        low = skin_surface.snap(np.array(a['at']) - np.array(a['axis']) * (L_ / 2 + 2.0), lift=0.)
    else:
        pts, nrm = dress.ring(skin_surface, a); n_ = len(pts); psi0 = math.acos(-.8)
        arc = lambda t: min(1., state_of(a, t) / .5)
        ob = dress.ribbon(coll, 'Blood film', pts, nrm, dress.film_radii(n_, rng_, 1.1), [.45] * n_, blood); smear_on(ob, arc)
        for psi, length, width in ((-1.57, 11., 1.3), (-2.35, 7., 1.1), (1.2, 8.5, 1.1), (2.4, 13., 1.6), (-.8, 9., 1.2), (.4, 10., 1.4), (-.2, 7., 1.0), (1.9, 9., 1.2)):      # runs leave the sides and the low ends of the arc and go on down the skin outside the opening
            k = int(round((psi + psi0) / (2 * psi0) * (n_ - 1))); k = max(0, min(n_ - 1, k)); out = np.array(pts[k]) + (np.array(pts[k]) - np.array(a['at'])) / (np.linalg.norm(np.array(pts[k]) - np.array(a['at'])) + 1e-9) * .6
            if float((np.array(pts[k]) - np.array(a['at'])) @ np.array(UP)) > -.25 * float(np.linalg.norm(np.array(pts[k]) - np.array(a['at']))): continue      # only from the low side: a run that starts above the opening would cross it
            run_from(out, length, when(arc, (psi + psi0) / (2 * psi0)), width)
        low = skin_surface.snap(np.array(pts[0]) + (np.array(pts[0]) - np.array(a['at'])) * .12 - np.array(UP) * 2.6, lift=0.)
    if low is not None:      # the pool: blood that has run to the lowest place and spread flat
        pool = dress.puddle(coll, 'Blood pool', low[0], skin_surface, np.array(RIGHT), np.array(UP), 3.4, 1.9, .55, rng_, blood)
        t_pool = a['start'] - (ST.preroll if a['step'] == 0 else 0) + (a['end'] - a['start']) * .45; fade = ST.N + 800 if a['family'] == 'incise' else ST.N + 400
        track(pool, 'scale', lambda t: (lambda g: (.05 + .95 * g, .05 + .95 * g, .3 + .7 * g))(min(1., max(0., (t - t_pool) / 140.)) ** .7)); visible(pool, [sc for sc in SCENES if t_pool <= ST.film_clock(sc) < fade])

# ---- the dura under the bone disc: a pale membrane over the cortex that is cut across and folded back in four petals
trephines = [a for a in ST.actions if a['family'] == 'trephine']
dura_cuts = [a for a in ST.actions if a['family'] == 'insert' and a.get('instrument') and 'scalpel' in a['instrument'] and ST.steps[a['step']]['id'] == 'dura_open']
if trephines and dura_cuts:
    t_a, cut_a = trephines[0], dura_cuts[0]; R_d = float(t_a['params'].get('radius_mm', 12)) - .35; c_d = np.array(t_a['at'], float)
    brain_v, brain_f, off_ = [], [], 0
    for i_, p_ in enumerate(LM['parts']):
        if p_['slot'] != 'brain': continue
        z_ = np.load(CACHE / f'hero{i_}.npz'); brain_v.append(z_['v']); brain_f.append(z_['f'] + off_); off_ += len(z_['v'])
    cortex = dress.Surface(np.concatenate(brain_v), np.concatenate(brain_f), TOWARD)
    dura_mat = shade('Dura', cols=[(.66, .60, .56), (.80, .74, .68), (.90, .86, .80)], rough=.3, scale=4., relief=.15, coat=.7, vessels=.5, warm=False)
    dn_ = dura_mat.node_tree; dval = dn_.nodes.new('ShaderNodeValue'); dval.name = 'fade'; dn_.links.new(dval.outputs[0], dn_.nodes['Principled BSDF'].inputs['Alpha'])
    rings, per = 16, 22; ax_r, ax_u = np.array(RIGHT), np.array(UP)
    lay_ = {}
    def dura_point(r, th):
        q = c_d + (math.cos(th) * ax_r + math.sin(th) * ax_u) * r; hit = cortex.snap(q, lift=.5)
        return hit[0] if hit else q
    t_open = lambda t: min(1., max(0., (state_of(cut_a, t) - .35) / .45))
    t_show = t_a['start'] + .55 * (t_a['end'] - t_a['start'])
    for sc in SAMPLE:      # it shows through the opening as the disc comes away, not in one frame
        dval.outputs[0].default_value = .94 * min(1., max(0., (ST.film_clock(sc) - t_show) / 22.)); dn_.keyframe_insert(data_path='nodes["fade"].outputs[0].default_value', frame=sc)
    for k in range(4):
        th0, th1 = k * math.pi / 2 + .012, (k + 1) * math.pi / 2 - .012; mid = (th0 + th1) / 2
        radial = math.cos(mid) * ax_r + math.sin(mid) * ax_u; hinge = c_d + radial * R_d; hinge_p = dura_point(R_d, mid)
        rows = [[dura_point(R_d * (j / rings) ** .9, th0 + (th1 - th0) * i / per) for i in range(per + 1)] for j in range(rings + 1)]
        V = np.array([p_ for row in rows for p_ in row]) - hinge_p; F = []
        for j in range(rings):
            for i in range(per): a_ = j * (per + 1) + i; F += [(a_, a_ + 1, a_ + per + 2), (a_, a_ + per + 2, a_ + per + 1)]
        o = mesh(f'Dura petal {k}', V, np.array(F), dura_mat); sol = o.modifiers.new('Thickness', 'SOLIDIFY'); sol.thickness = .3; sol.offset = -1.; o.location = Vector(hinge_p); o.rotation_mode = 'QUATERNION'; o.parent = pulse
        axis_ = Vector(np.cross(np.array(TOWARD), radial)).normalized(); frames = []
        for sc in SCENES:
            t = ST.film_clock(sc)
            if t < t_show: continue
            ang = 1.7 * (3 * min(1., max(0., t_open(t) * 1.0 - k * .05)) ** 2 - 2 * min(1., max(0., t_open(t) * 1.0 - k * .05)) ** 3)
            gone = min(1., max(0., (t - (cut_a['end'] - 10)) / 26.)); sc_ = max(.001, 1. - (3 * gone ** 2 - 2 * gone ** 3))      # the surgeon draws the folded petals aside, out of the field
            if gone >= 1.: continue
            o.rotation_quaternion = Quaternion(axis_, ang); o.scale = (sc_,) * 3; o.keyframe_insert('rotation_quaternion', frame=sc); o.keyframe_insert('scale', frame=sc); frames.append(sc)
        visible(o, frames)
# Debris: blood and chips leave an opened tissue, grains gather where a deposit forms, drops ride a stream.
water = fluids.body(shade('Water spray', [(.70, .80, .86), (.84, .91, .95), (.96, .98, 1.)], .03, .3, .03, coat=1., warm=False, glass=.9), GRAIN)
grain = shade('Grain', **ADDED[0][1])
chips = {}


def chip_of(slot):
    """What flies from a cut is the colour of what was cut: bone dust is pale, not pink."""
    if slot not in chips: chips[slot] = shade('Chip ' + slot, **dict(TISSUE.get(slot, TISSUE['organ']), warm=False))
    return chips[slot]


scene_of = lambda t: int(t) + ST.N + 30 if t < 0 else int(t)
for spec in ST.debris() + ST.shards():
    mat = added(ST.actions[spec['deposit']]) if spec['kind'] == 'shard' else dict(blood=blood, chip=chip_of(spec.get('slot', 'organ')), grain=grain, water=water).get(spec['kind']) or added(next(a for a in ST.actions if a['family'] == 'flow' and a['path'][0] == spec['at']))
    at, way = Vector(spec['at']), Vector(spec['dir']).normalized()
    tool = next((a for a in ST.actions if a['index'] == spec.get('tool')), None)
    path = [Vector(p) for p in spec.get('path', [])]
    # Shards leave the very piece that is coming off, on the frame it goes: three for each piece of the deposit, from where parts.py put it.
    known = CACHE / f"act{spec.get('deposit')}_pieces.json"
    burst = []
    if spec['kind'] == 'shard' and known.exists() and not spec.get('wash'):
        dep = ST.actions[spec['deposit']]
        for born, centre in json.loads(known.read_text()):
            gone = next((t for t in range(spec['start'], spec['end']) if (ST.progress(dep, t) or 0.) <= born), None)     # the first frame its share of the deposit is no longer drawn
            if gone is not None: burst += [(gone, Vector(centre))] * 3
    for i in range(len(burst) or spec['count']):
        f0 = rng.randint(spec['start'], max(spec['start'] + 1, spec['end'] - 10)); life = rng.randint(9, 20); r = spec['size'] * rng.uniform(.6, 1.5)
        shard = spec['kind'] == 'shard'
        if shard: f0 = rng.randint(spec['start'] + 14, max(spec['start'] + 15, spec['end'] - 13)); life = rng.randint(6, 12)      # while the tip is on the work
        if burst: f0, at = burst[i][0], burst[i][1]
        if spec.get('wash'):      # a stone broken by shock waves: its grains part where it was, once it has cracked, and wash slowly down the tube (no throw: nothing struck it from close by)
            span = spec['end'] - spec['start']; life = rng.randint(28, 46); f0 = rng.randint(spec['start'] + int(.34 * span), max(spec['start'] + int(.34 * span) + 1, spec['end'] - life))
            at = Vector(spec['at']) + Vector([rng.gauss(0, 1) for _ in range(3)]) * spec['size'] * 1.2
        side = (RIGHT * rng.uniform(-1, 1) + UP * rng.uniform(-.6, 1) + way * rng.uniform(.2, 1)).normalized()
        travel = spec['reach'] * rng.uniform(.3, 1.)
        if tool is not None and not burst and not spec.get('wash') and ST.tool_pose(tool, f0) is not None: at = Vector(ST.tool_pose(tool, f0)[0])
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
                p = at + way * travel * u ** 1.3 + side * spec['size'] * .8 * u if spec.get('wash') else at + side * travel * (u - .25 * u * u) - UP * travel * .9 * u * u
                key(o, 'rotation_euler', frame, tuple(w * u for w in spin))
            key(o, 'location', frame, tuple(p)); key(o, 'scale', frame, tuple(r * q * (1 - (.45 if not shard else .2) * u) for q in squash))
# Shock waves: each pulse leaves the head's cushion as a wide faint ring and closes on the stone in 9 frames, where it meets (pstate.pulses). The rings are what shows that the head, outside the body, aims at the stone.
for pulse in ST.pulses():
    out, stone = Vector(pulse['out']).normalized(), Vector(pulse['at']); head = stone + out * pulse['standoff']; turn = Vector((0, 0, 1)).rotation_difference(out)
    for t0 in range(pulse['start'], pulse['end'] - 10, pulse['every']):
        frames = [scene_of(t0 + k) for k in range(0, 10, 3)]
        if frames != sorted(frames) or (ONLY and not any(t0 <= ST.film_clock(g) <= t0 + 9 for g in ONLY)): continue
        bpy.ops.mesh.primitive_torus_add(major_radius=1., minor_radius=.035, major_segments=48, minor_segments=6, location=head); o = bpy.context.object; o.name = 'Shock wave'; o.data.materials.append(water)
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = turn
        visible(o, range(frames[0], frames[-1] + 1))
        for k, frame in zip(range(0, 10, 3), frames):
            u = k / 9.; ring = max(.8, .42 * pulse['standoff'] * (1 - u))
            key(o, 'location', frame, tuple(head.lerp(stone, u))); key(o, 'scale', frame, (ring, ring, ring))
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
if LOOK.get('spot'):      # a surgeon's light: a hard pool of light on the site that falls off into the dark of the room (look: spot = radius in mm of the lit field on the subject)
    site = Vector(ST.actions[0]['at']) if ST.actions else CENTRE; key_pos = CENTRE + (RIGHT * -12 + TOWARD * 23 + UP * 26) * K; throw = (site - key_pos).length
    sp = D.lights.new('Operatory spot', 'SPOT'); sp.energy = 4. * 7200 * LOOK.get('key', 1.) * K * K; sp.shadow_soft_size = LOOK.get('key_size', 13) * K / 2.; sp.color = (1, .925, .81)
    sp.spot_size = 2 * math.atan(float(LOOK['spot']) / throw); sp.spot_blend = LOOK.get('spot_blend', .85)
    so = D.objects.new('Operatory spot', sp); S.collection.objects.link(so); so.location = key_pos; so.rotation_euler = (site - key_pos).to_track_quat('-Z', 'Y').to_euler()
else: area('Operatory softbox', (-12, 23, 26), 7200 * LOOK.get('key', 1.), LOOK.get('key_size', 13), (1, .925, .81))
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
