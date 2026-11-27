"""Tissue, blood, cloth and light for any Body Inside scene (runs inside Blender, scene units are mm).

Everything reads recipe.json. `change` overrides single values so that one variable can be
tested at a time; a template never sets a look value of its own.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent


def recipe(change=None):
    """recipe.json with dotted overrides, e.g. {'camera.fstop': 4, 'surface.micro': 0}."""
    out = json.loads((HERE / 'recipe.json').read_text())
    for key, value in (change or {}).items():
        group, name = key.split('.')
        out[group][name] = value
    return out


# ---------------------------------------------------------------- node helpers
def coord(nt, kind='obj'):
    return nt.nodes.new('ShaderNodeTexCoord').outputs['UV' if kind == 'uv' else 'Object']


def stretch(nt, v, s):
    n = nt.nodes.new('ShaderNodeVectorMath')
    n.operation = 'MULTIPLY'
    nt.links.new(v, n.inputs[0])
    n.inputs[1].default_value = s
    return n.outputs[0]


def noise(nt, v, scale, detail=4, rough=.55):
    n = nt.nodes.new('ShaderNodeTexNoise')
    nt.links.new(v, n.inputs['Vector'])
    n.inputs['Scale'].default_value, n.inputs['Detail'].default_value, n.inputs['Roughness'].default_value = scale, detail, rough
    return n.outputs['Fac']


def voronoi(nt, v, scale, feature='F1'):
    n = nt.nodes.new('ShaderNodeTexVoronoi')
    n.feature = feature
    nt.links.new(v, n.inputs['Vector'])
    n.inputs['Scale'].default_value = scale
    return n.outputs['Distance']


def ramp(nt, fac, stops):
    n = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(fac, n.inputs['Fac'])
    cr = n.color_ramp
    cr.elements.remove(cr.elements[1])
    for k, (p, c) in enumerate(stops):
        e = cr.elements[0] if k == 0 else cr.elements.new(p)
        e.position, e.color = p, ((*c, 1) if len(c) == 3 else c)
    return n.outputs['Color']


def mask(nt, fac, lo, hi):
    return ramp(nt, fac, [(lo, (0, 0, 0)), (hi, (1, 1, 1))])


def mix(nt, fac, a, b, mode='MIX'):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type, n.blend_type = 'RGBA', mode
    for sock, val in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if hasattr(val, 'is_output'):
            nt.links.new(val, sock)
        elif isinstance(val, (int, float)):
            sock.default_value = val
        else:
            sock.default_value = (*val, 1)
    return n.outputs[2]


def attr(nt, name):
    n = nt.nodes.new('ShaderNodeAttribute')
    n.attribute_name = name
    return n.outputs['Fac']


def math_(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    for sock, val in ((n.inputs[0], a), (n.inputs[1], b)):
        if val is None:
            continue
        if hasattr(val, 'is_output'):
            nt.links.new(val, sock)
        else:
            sock.default_value = val
    return n.outputs[0]


def axis(nt, v, name):
    n = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(v, n.inputs[0])
    return n.outputs[name]


def material(name, look, color=None, rough=.4, sss=0., radius=(1, .35, .2), coat=0., coat_rough=.07,
             metal=0., sheen=0.):
    """A Principled material and its inputs; finish_material() wires colour and relief."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    inp = nt.nodes['Principled BSDF'].inputs
    for key, val in (('Roughness', rough), ('Metallic', metal), ('Subsurface Weight', sss), ('Subsurface Scale', 1.),
                     ('Coat Weight', coat), ('Coat Roughness', coat_rough), ('Sheen Weight', sheen)):
        inp[key].default_value = val
    inp['Subsurface Radius'].default_value = radius
    return m, nt, inp


def finish_material(nt, inp, look, color, height, rough_tex=None, bump=1., distance=.25):
    if hasattr(color, 'is_output'):
        nt.links.new(color, inp['Base Color'])
    else:
        inp['Base Color'].default_value = (*color, 1)
    if rough_tex is not None:
        nt.links.new(rough_tex, inp['Roughness'])
    if height is not None and look['surface']['micro'] > 0:
        b = nt.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = look['surface']['bump'] * bump
        b.inputs['Distance'].default_value = distance * look['surface']['micro']
        nt.links.new(height, b.inputs['Height'])
        nt.links.new(b.outputs[0], inp['Normal'])
        nt.links.new(b.outputs[0], inp['Coat Normal'])


# ---------------------------------------------------------------- tissue
TONES = {'light': ((.66, .45, .36), (.78, .57, .46)), 'medium': ((.52, .33, .24), (.64, .43, .32)), 'deep': ((.30, .17, .11), (.40, .24, .16))}


def skin(look, tone='medium', prep=.8, line=0., stain=.5):
    """Intact skin: tone mottling, capillary red, antiseptic stain, pores, creases and vellus hair.
    `line` draws the skin marker along the planned incision (local Z) when > 0."""
    m, nt, inp = material('Skin', look, None, rough=.42, sss=.3, radius=look['optics_mm']['skin'], coat=.12, coat_rough=.3)
    v = coord(nt)
    lo, hi = TONES[tone]
    c = ramp(nt, noise(nt, v, .05, 5), [(.3, lo), (.7, hi)])
    c = mix(nt, math_(nt, 'MULTIPLY', mask(nt, noise(nt, v, .2, 3), .45, .75), .34), c, (.66, .26, .22))
    x, z = axis(nt, v, 'X'), axis(nt, v, 'Z')
    r2 = math_(nt, 'ADD', math_(nt, 'POWER', math_(nt, 'DIVIDE', z, 46.), 2), math_(nt, 'POWER', math_(nt, 'DIVIDE', x, 30.), 2))
    painted = ramp(nt, math_(nt, 'ADD', r2, math_(nt, 'MULTIPLY', noise(nt, v, .06, 3), .5)), [(.75, (1, 1, 1)), (1.25, (0, 0, 0))])
    c = mix(nt, math_(nt, 'MULTIPLY', painted, prep), c, (.62, .30, .035))
    c = mix(nt, math_(nt, 'MULTIPLY', ramp(nt, voronoi(nt, v, .3), [(0, (1, 1, 1)), (.1, (0, 0, 0))]), .3), c, (.36, .20, .13))
    k = max(look['surface']['micro'], 1e-3)
    pores, fine = voronoi(nt, v, 2.2 / k), noise(nt, v, 1.1 / k, 6, .7)
    crease = noise(nt, stretch(nt, v, (.35, .35, 2.6)), 1.5 / k, 3)
    hair = mask(nt, noise(nt, stretch(nt, v, (7, 7, .22)), 1.0, 2, .4), .60, .68)
    c = mix(nt, math_(nt, 'MULTIPLY', hair, .10), c, (.80, .68, .52))
    # Blood wiped across the skin beside the wound, and the marker line.
    smear = math_(nt, 'MULTIPLY', mask(nt, math_(nt, 'ADD', noise(nt, stretch(nt, v, (.3, 1, 1)), .11, 4, .65),
                  math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', 14., math_(nt, 'ABSOLUTE', x)), .012)), .60, .70), stain)
    c = mix(nt, smear, c, look['blood']['color'])
    if line:
        ink = math_(nt, 'MULTIPLY', math_(nt, 'LESS_THAN', math_(nt, 'ABSOLUTE', math_(nt, 'ADD', x, math_(nt, 'MULTIPLY', noise(nt, v, .08, 2), .5))), .42),
                    math_(nt, 'MULTIPLY', mask(nt, noise(nt, v, 1.4, 3), .3, .5), line))
        c = mix(nt, ink, c, (.16, .09, .30))
    h = math_(nt, 'ADD', math_(nt, 'ADD', math_(nt, 'MULTIPLY', pores, .9), math_(nt, 'MULTIPLY', hair, .35)),
              math_(nt, 'ADD', math_(nt, 'MULTIPLY', fine, .6), math_(nt, 'MULTIPLY', crease, .6)))
    rt = math_(nt, 'SUBTRACT', math_(nt, 'ADD', .32, math_(nt, 'MULTIPLY', noise(nt, v, 1.3, 4, .6), .25)), math_(nt, 'MULTIPLY', smear, .22))
    finish_material(nt, inp, look, c, h, rt, distance=.22)
    return m


def wound(look, name='Wound', flat=False):
    """Cut tissue coloured by the vertex attribute `lay` (mm below the skin): epidermis, dermis, fat, fascia, muscle.
    `flat` is the planar face of a cutaway: no pooled blood, crisper layers."""
    wet = look['wet']
    m, nt, inp = material(name, look, None, rough=.3, sss=.35, radius=look['optics_mm']['gingiva'], coat=wet['coat'],
                          coat_rough=wet['coat_roughness'])
    v = coord(nt)
    lay = math_(nt, 'ADD', math_(nt, 'DIVIDE', attr(nt, 'lay'), 20.), math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', noise(nt, v, .22, 3), .5), .03))
    c = ramp(nt, lay, [(0, (.50, .30, .22)), (.012, (.88, .66, .58)), (.10, (.84, .52, .46)), (.125, (.93, .70, .28)),
                       (.42, (.88, .58, .20)), (.47, (.86, .76, .70)), (.50, (.52, .07, .06)), (1, (.36, .04, .04))])
    fat = math_(nt, 'MULTIPLY', mask(nt, lay, .10, .13), math_(nt, 'SUBTRACT', 1, mask(nt, lay, .44, .48)))
    cell = voronoi(nt, v, .38, 'SMOOTH_F1')
    c = mix(nt, math_(nt, 'MULTIPLY', fat, mask(nt, cell, .25, .8)), c, (.70, .32, .16))
    septa = math_(nt, 'MULTIPLY', fat, mask(nt, noise(nt, v, .16, 4), .56, .64))
    c = mix(nt, math_(nt, 'MULTIPLY', septa, .7), c, (.86, .72, .66))
    muscle = mask(nt, lay, .47, .51)
    fibre = noise(nt, stretch(nt, v, (2.4, 2.4, .06)), 1, 5, .6)
    c = mix(nt, math_(nt, 'MULTIPLY', muscle, mask(nt, fibre, .35, .7)), c, (.62, .13, .10))
    vessel = mask(nt, noise(nt, v, .45, 3), .62, .66)
    c = mix(nt, math_(nt, 'MULTIPLY', vessel, .55), c, (.38, .02, .03))
    ooze = mask(nt, math_(nt, 'ADD', noise(nt, v, .13, 4, .6), math_(nt, 'MULTIPLY', lay, .0 if flat else .35)), .58, .70)
    c = mix(nt, math_(nt, 'MULTIPLY', ooze, .35 if flat else look['blood']['pool']), c, look['blood']['color'])
    h = math_(nt, 'ADD', math_(nt, 'MULTIPLY', fat, math_(nt, 'SUBTRACT', 1, cell)),
              math_(nt, 'ADD', math_(nt, 'MULTIPLY', muscle, fibre), math_(nt, 'MULTIPLY', noise(nt, v, 2.5, 3), .25)))
    rt = math_(nt, 'ADD', .16, math_(nt, 'MULTIPLY', noise(nt, v, 1.3, 4, .6), .22))
    finish_material(nt, inp, look, c, h, rt, bump=1.4, distance=.35)
    return m


def blood(look, name='Pooled blood'):
    b = look['blood']
    m, nt, inp = material(name, look, None, rough=.04, sss=.15, radius=(.5, .06, .03), coat=1., coat_rough=b['coat_roughness'])
    v = coord(nt)
    c = mix(nt, mask(nt, noise(nt, v, .3, 3), .4, .7), tuple(x * .6 for x in b['color']), b['color'])
    finish_material(nt, inp, look, c, noise(nt, v, .4, 2), None, bump=.25, distance=.3)
    return m


def cloth(look, color=(.10, .34, .42), name='Drape', threads=14., stain=0.):
    """Woven surgical drape or swab: thread relief, slubs and a soft sheen; `stain` soaks part of it in blood."""
    m, nt, inp = material(name, look, None, rough=.78, sheen=.35)
    v = coord(nt)
    k = max(look['surface']['micro'], 1e-3)
    warp, weft = math_(nt, 'SINE', math_(nt, 'MULTIPLY', axis(nt, v, 'X'), threads / k)), math_(nt, 'SINE', math_(nt, 'MULTIPLY', axis(nt, v, 'Z'), threads / k))
    weave = math_(nt, 'MULTIPLY', warp, weft)
    slub = noise(nt, stretch(nt, v, (.05, 1, 1.6)), 1.2, 3)
    c = mix(nt, mask(nt, noise(nt, v, .03, 4), .3, .7), tuple(x * .78 for x in color), tuple(min(1, x * 1.18) for x in color))
    c = mix(nt, math_(nt, 'MULTIPLY', mask(nt, weave, -.2, .8), .22), c, tuple(min(1, x * 1.5 + .04) for x in color))
    if stain:
        c = mix(nt, math_(nt, 'MULTIPLY', mask(nt, noise(nt, v, .07, 4, .6), .5, .58), stain), c, tuple(x * 2.2 for x in look['blood']['color']))
    h = math_(nt, 'ADD', math_(nt, 'MULTIPLY', weave, .5), math_(nt, 'MULTIPLY', slub, .6))
    finish_material(nt, inp, look, c, h, None, bump=1.2, distance=.18)
    return m


def worn_steel(look, mat):
    """Add hairline scratches and fingerprints to a library steel material, in place."""
    if look['surface']['micro'] <= 0 or mat.get('look_worn'):
        return mat
    nt = mat.node_tree
    inp = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED').inputs
    v = coord(nt)
    scratch = mask(nt, noise(nt, stretch(nt, v, (22, 22, .5)), 1.0, 4, .7), .55, .75)
    smudge = mask(nt, noise(nt, v, .12, 3), .5, .75)
    base = inp['Roughness'].default_value
    old = inp['Roughness'].links[0].from_socket if inp['Roughness'].is_linked else base
    rt = math_(nt, 'ADD', math_(nt, 'ADD', old, math_(nt, 'MULTIPLY', scratch, .10)), math_(nt, 'MULTIPLY', smudge, .14))
    nt.links.new(rt, inp['Roughness'])
    mat['look_worn'] = True
    return mat


# ---------------------------------------------------------------- light and camera
def lamp(name, spec, direction, target=(0, 0, 0)):
    light = bpy.data.lights.new(name, 'AREA')
    light.shape, light.size, light.energy, light.color = 'DISK', spec['size'], spec['watts'], spec['color']
    obj = bpy.data.objects.new(name, light)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(target) + Vector(direction).normalized() * spec['distance']
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    return obj


def polar(azimuth, elevation, up='Y'):
    """Unit vector at an elevation above the field; the field's up axis is Y in template scenes, Z on a table."""
    a, e = math.radians(azimuth), math.radians(elevation)
    flat = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e))
    return (flat[0], math.sin(e), flat[1]) if up == 'Y' else (flat[0], flat[1], math.sin(e))


def rig(look, azimuth=35, up='Y', target=(0, 0, 0), hdri=None, lens=None):
    """Hard operating key, broad fill opposite, cool rim behind; a dim room for reflections.
    With rig.flash the key sits beside the lens (direction `lens`), as an on-camera flash does."""
    sc = bpy.context.scene
    r = look['rig']
    key = lamp('Key', r['key'], lens if (r['flash'] and lens) else polar(azimuth, r['key']['elevation'], up), target)
    fill = lamp('Fill', r['fill'], polar(azimuth + 150, 35, up), target)
    back = lamp('Rim', r['rim'], polar(azimuth + 205, 28, up), target)
    world = bpy.data.worlds.new('Operating room')
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Strength'].default_value = r['world_strength']
    if hdri and Path(hdri).is_file():
        env = world.node_tree.nodes.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(str(hdri))
        world.node_tree.links.new(env.outputs[0], bg.inputs['Color'])
    else:
        bg.inputs['Color'].default_value = (.55, .57, .6, 1)
    sc.world = world
    sc.view_settings.view_transform = r['view_transform']
    sc.view_settings.exposure = r['exposure']
    try:
        sc.view_settings.look = r['look']
    except TypeError:
        pass
    return key, fill, back


def camera(look, location, target, name='Camera'):
    sc = bpy.context.scene
    data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    c = look['camera']
    data.lens, data.sensor_fit, data.sensor_height, data.clip_start, data.clip_end = c['lens'], 'VERTICAL', 36, 1, 5000
    aim(look, cam, location, target)
    return cam


def aim(look, cam, location, target):
    cam.location = location
    cam.rotation_euler = (Vector(target) - Vector(location)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.use_dof = bool(look['camera']['dof'])
    cam.data.dof.aperture_fstop = look['camera']['fstop']
    cam.data.dof.focus_distance = (Vector(target) - Vector(location)).length


def engine(look, size, samples=None):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples or look['render']['samples']
    sc.cycles.use_denoising = bool(look['render']['denoise'])
    if sc.cycles.use_denoising:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.refresh_devices()
    if any(d.type == 'METAL' for d in prefs.devices):
        for d in prefs.devices:
            d.use = d.type == 'METAL'
        sc.cycles.device = 'GPU'
