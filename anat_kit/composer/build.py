"""Build scene.blend for a tube_into_body plan: wall and mucosa in section, contents that slosh, a sphincter that relaxes,
a surge climbing the tube, and mucosa that reddens and breaks. Millimetres. Nothing here knows which organs they are.

    COMPOSER_WORK=DIR COMPOSER_PLAN=PLAN.json Blender -b --factory-startup -P build.py

Per-frame meshes come from geometry.py. The camera, burn and acidity are set per frame by render.py from state.py.
"""
import bpy, math, random, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths
from state import State
WORK = paths.SRC; CACHE = paths.CACHE
ASSETS = WORK / 'episodes/anat_wisdom/astra_surgery/assets'
ST = State(); LM = ST.lm
LES = np.array(LM['junction']); AXIS = np.array(LM['axis']); Z0 = float(LES[2]); BODY = np.array(LM['body'])
D = bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.fps = 30; S.frame_start = 0; S.frame_end = ST.N + 29; S.unit_settings.system = 'METRIC'; S.unit_settings.scale_length = .001
S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'
S.cycles.max_bounces = 6; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 3; S.cycles.transmission_bounces = 4
S.render.resolution_x = 1080; S.render.resolution_y = 1920; S.render.resolution_percentage = 100
S.render.image_settings.file_format = 'PNG'; S.render.use_persistent_data = True
S.view_settings.view_transform = 'AgX'
rng = random.Random(907); tau = 2 * math.pi


def shade(name, cols, rough, scale, relief=.3, coat=0, sss=0, imagefile=None, usage='bump', stretch=(1, 1, 1)):
    mat = D.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; nodes = nt.nodes; link = nt.links.new
    bs = nodes.get('Principled BSDF'); bs.inputs['Roughness'].default_value = rough
    bs.inputs['Coat Weight'].default_value = coat; bs.inputs['Coat Roughness'].default_value = min(.2, rough)
    bs.inputs['Subsurface Weight'].default_value = sss; bs.inputs['Subsurface Scale'].default_value = 1.6
    tc = nodes.new('ShaderNodeTexCoord'); mp = nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; link(tc.outputs['Object'], mp.inputs['Vector'])
    noise = nodes.new('ShaderNodeTexNoise'); link(mp.outputs[0], noise.inputs['Vector']); noise.inputs['Scale'].default_value = scale; noise.inputs['Detail'].default_value = 3.8; noise.inputs['Roughness'].default_value = .65
    ramp = nodes.new('ShaderNodeValToRGB'); c = ramp.color_ramp; c.elements[0].position = .23; c.elements[0].color = (*cols[0], 1); c.elements[1].position = .76; c.elements[1].color = (*cols[-1], 1)
    if len(cols) == 3: c.elements.new(.49).color = (*cols[1], 1)
    link(noise.outputs['Fac'], ramp.inputs[0]); link(ramp.outputs[0], bs.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .3; bump.inputs['Distance'].default_value = relief
    fine = nodes.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = scale * 5.2; fine.inputs['Detail'].default_value = 2
    link(mp.outputs[0], fine.inputs[0]); link(fine.outputs[0], bump.inputs['Height']); link(bump.outputs[0], bs.inputs['Normal'])
    if imagefile:
        tex = nodes.new('ShaderNodeTexImage'); tex.image = D.images.load(str(ASSETS / imagefile), check_existing=True)
        tex.projection = 'BOX'; tex.projection_blend = .22; link(tc.outputs['Generated'], tex.inputs['Vector'])
        if usage == 'color':
            mix = nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = .3; link(ramp.outputs[0], mix.inputs[1]); link(tex.outputs[0], mix.inputs[2]); link(mix.outputs[0], bs.inputs['Base Color'])
        else:
            tex.image.colorspace_settings.name = 'Non-Color'; extra = nodes.new('ShaderNodeBump'); extra.inputs['Distance'].default_value = relief * 1.1; extra.inputs['Strength'].default_value = .28; link(tex.outputs[0], extra.inputs['Height']); link(bump.outputs[0], extra.inputs['Normal']); link(extra.outputs[0], bs.inputs['Normal'])
    return mat


# Muscular wall on the cut face: pale, fibrous along the organ.
muscle = shade('Muscularis in section', [(.36, .10, .09), (.58, .22, .18), (.74, .38, .31)], .42, .16, .5, coat=.15, sss=.2, imagefile='leather_red_02_disp_1k.jpg', stretch=(1, 1, .25))
# Mucosa: pink and wet everywhere; in the oesophagus it reddens up to `reach` mm above the sphincter and breaks into erosions.
mucosa = shade('Mucosa', [(.62, .30, .27), (.80, .48, .44), (.90, .62, .57)], .22, .22, .35, coat=.55, sss=.3, imagefile='clinical_attached.png', usage='color')
nt = mucosa.node_tree; n = nt.nodes; L = nt.links.new; bs = n.get('Principled BSDF')
tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])


def value(name, start):
    v = n.new('ShaderNodeValue'); v.name = name; v.outputs[0].default_value = start; return v


def math_node(op, a, b=None, c=None):
    m = n.new('ShaderNodeMath'); m.operation = op
    for i, k in enumerate((a, b, c)):
        if k is None: continue
        if isinstance(k, (int, float)): m.inputs[i].default_value = k
        else: L(k, m.inputs[i])
    return m.outputs[0]


reach, erosion = value('reach', 20.), value('erosion', 0.)
height = math_node('SUBTRACT', sep.outputs['Z'], Z0)                      # mm above the sphincter
ragged = n.new('ShaderNodeTexNoise'); ragged.inputs['Scale'].default_value = .16; ragged.inputs['Detail'].default_value = 4; L(tc.outputs['Object'], ragged.inputs['Vector'])
front = math_node('SUBTRACT', math_node('MULTIPLY_ADD', ragged.outputs['Fac'], 16., reach.outputs[0]), height)   # > 0 where acid has reached
burnt = n.new('ShaderNodeMapRange'); burnt.interpolation_type = 'SMOOTHSTEP'; L(front, burnt.inputs[0]); burnt.inputs['From Min'].default_value = 0; burnt.inputs['From Max'].default_value = 14
above = n.new('ShaderNodeMapRange'); above.interpolation_type = 'SMOOTHSTEP'; L(height, above.inputs[0]); above.inputs['From Min'].default_value = -7; above.inputs['From Max'].default_value = 2
gastric = n.new('ShaderNodeMapRange'); gastric.interpolation_type = 'SMOOTHSTEP'; L(sep.outputs['X'], gastric.inputs[0]); gastric.inputs['From Min'].default_value = float(LES[0]) + 10; gastric.inputs['From Max'].default_value = float(LES[0]) + 18
gastric.inputs['To Min'].default_value = 1; gastric.inputs['To Max'].default_value = 0                        # the fundus beside the cardia is gastric mucosa and does not burn
mask = math_node('MULTIPLY', math_node('MULTIPLY', burnt.outputs[0], above.outputs[0]), gastric.outputs[0])
streak_map = n.new('ShaderNodeMapping'); streak_map.inputs['Scale'].default_value = (1, 1, .12); L(tc.outputs['Object'], streak_map.inputs['Vector'])   # breaks run along the oesophagus
streak = n.new('ShaderNodeTexNoise'); streak.inputs['Scale'].default_value = .55; streak.inputs['Detail'].default_value = 2; L(streak_map.outputs[0], streak.inputs['Vector'])
edge = math_node('MULTIPLY_ADD', erosion.outputs[0], -.24, .80)                                             # more of the noise turns into a break as erosion rises
broken = n.new('ShaderNodeMapRange'); broken.interpolation_type = 'SMOOTHSTEP'; L(streak.outputs['Fac'], broken.inputs[0]); L(edge, broken.inputs['From Min']); L(math_node('ADD', edge, .05), broken.inputs['From Max'])
breaks = math_node('MULTIPLY', math_node('MULTIPLY', broken.outputs[0], mask), math_node('GREATER_THAN', erosion.outputs[0], .02))
slough = n.new('ShaderNodeMapRange'); slough.interpolation_type = 'SMOOTHSTEP'; L(streak.outputs['Fac'], slough.inputs[0]); L(math_node('ADD', edge, .09), slough.inputs['From Min']); L(math_node('ADD', edge, .14), slough.inputs['From Max'])
base = bs.inputs['Base Color'].links[0].from_socket
red = n.new('ShaderNodeMixRGB'); L(mask, red.inputs[0]); L(base, red.inputs[1]); red.inputs[2].default_value = (.50, .035, .03, 1)
raw = n.new('ShaderNodeMixRGB'); L(breaks, raw.inputs[0]); L(red.outputs[0], raw.inputs[1]); raw.inputs[2].default_value = (.16, .008, .008, 1)
pale = n.new('ShaderNodeMixRGB'); L(math_node('MULTIPLY', slough.outputs[0], breaks), pale.inputs[0]); L(raw.outputs[0], pale.inputs[1]); pale.inputs[2].default_value = (.80, .68, .40, 1)   # fibrin in the floor of a break
L(pale.outputs[0], bs.inputs['Base Color'])
pit = n.new('ShaderNodeBump'); pit.invert = True; pit.inputs['Distance'].default_value = .5; pit.inputs['Strength'].default_value = .9; L(breaks, pit.inputs['Height']); L(bs.inputs['Normal'].links[0].from_socket, pit.inputs['Normal']); L(pit.outputs[0], bs.inputs['Normal'])
# Contents: cloudy yellow-green; `acidity` 1 = strong acid, 0 = suppressed.
acid = D.materials.new('Gastric acid'); acid.use_nodes = True; an = acid.node_tree; ab = an.nodes.get('Principled BSDF')
acidity = an.nodes.new('ShaderNodeValue'); acidity.name = 'acidity'; acidity.outputs[0].default_value = 1.
tint = an.nodes.new('ShaderNodeMixRGB'); an.links.new(acidity.outputs[0], tint.inputs[0]); tint.inputs[1].default_value = (.50, .47, .26, 1); tint.inputs[2].default_value = (.42, .50, .02, 1)
an.links.new(tint.outputs[0], ab.inputs['Base Color']); an.links.new(tint.outputs[0], ab.inputs['Emission Color'])
glow = an.nodes.new('ShaderNodeMath'); glow.operation = 'MULTIPLY_ADD'; an.links.new(acidity.outputs[0], glow.inputs[0]); glow.inputs[1].default_value = .07; glow.inputs[2].default_value = .02; an.links.new(glow.outputs[0], ab.inputs['Emission Strength'])
ab.inputs['Roughness'].default_value = .07; ab.inputs['Transmission Weight'].default_value = .55; ab.inputs['IOR'].default_value = 1.34; ab.inputs['Coat Weight'].default_value = .6
ab.inputs['Subsurface Weight'].default_value = .35; ab.inputs['Subsurface Scale'].default_value = 3.
import fluids
fluids.body(acid)                                          # depth, ripples and rim: the surge read as a flat green sheet in the first draft
bubble = shade('Gas bubble', [(.80, .86, .45), (.97, 1., .80)], .05, .5, .02, coat=.8)
bubble.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value = .8
oral = shade('Body cavity', [(.16, .05, .05), (.34, .12, .11), (.52, .22, .19)], .38, .035, 2.2, coat=.2, sss=.15, imagefile='leather_red_02_rough_1k.jpg')


def mesh(name, v, f, mat):
    me = D.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
    ob = D.objects.new(name, me); S.collection.objects.link(ob); me.materials.append(mat)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); return ob


def stored(key, name, mat):
    d = np.load(CACHE / (key + '.npz')); return mesh(name, d['v'], d['f'], mat)


def key(o, prop, frame, val):
    setattr(o, prop, val); o.keyframe_insert(data_path=prop, frame=frame)


def visible(o, ranges):
    keys = {0: False}
    for a, b in ranges: keys[a] = True; keys[b + 1] = False
    for f, show in sorted(keys.items()):
        for k in ['hide_render', 'hide_viewport']: key(o, k, f, not show)


def ball(name, loc, r, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=loc); o = bpy.context.object; o.name = name
    o.scale = (r, r, r); o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return o


stored('wall', 'Wall in section', muscle)
stored('mucosa', 'Mucosa', mucosa)
# One mesh per frame for everything that flows. Scene frames N..N+29 (900-929 for a 30 s film) hold the loop pre-roll (-30..-1).
closed = None
clock = ST.film_clock
SCENE = ST.N + 30
for f in range(SCENE):
    visible(stored('contents%04d' % f, 'Contents %04d' % f, acid), [(f, f)])
    if (CACHE / ('surge%04d.npz' % f)).exists(): visible(stored('surge%04d' % f, 'Surge %04d' % f, acid), [(f, f)])
    if ST.opening(clock(f)) > .02: visible(stored('sphincter%04d' % f, 'Sphincter %04d' % f, mucosa), [(f, f)])
    elif closed is None: closed = stored('sphincter%04d' % f, 'Sphincter • closed', mucosa)
runs, start = [], None
for f in range(SCENE + 1):
    shut = f < SCENE and ST.opening(clock(f)) <= .02
    if shut and start is None: start = f
    if not shut and start is not None: runs.append((start, f - 1)); start = None
visible(closed, runs)
# Gas rising through the contents, all film long.
for i in range(280):
    f0 = rng.randint(-30, ST.N); life = rng.randint(22, 44); r = rng.uniform(.6, 2.1)
    x = BODY[0] + rng.uniform(-34, 32); z0 = LM['level'] - rng.uniform(12, 44); z1 = LM['level'] + rng.uniform(-1, 2); y = ST.cut_y(x, z0) + rng.uniform(1.5, 9)
    lo, hi = max(0, f0), min(SCENE - 1, f0 + life)
    if hi <= lo: continue
    o = ball('Gas bubble', (x, y, z0), r, bubble); visible(o, [(lo, hi)])
    for u in (0., .5, 1.):
        ff = f0 + round(life * u); key(o, 'location', ff, (x + 1.5 * math.sin(i + 6 * u), y, z0 + (z1 - z0) * u)); key(o, 'scale', ff, (r * (1 + .5 * u),) * 3)
# Droplets and froth thrown up the tube each time the sphincter gives way.
for a, p, c, h in ST.episodes:
    for i in range(72):
        f0 = a + 5 + int((p - a) * rng.random() ** 1.3); life = rng.randint(7, 13); r = rng.uniform(.35, 1.0)
        s0 = rng.uniform(-3, 8); travel = rng.uniform(10, 34) * h / 70.; side = rng.uniform(-2.2, 2.2)
        scene0 = f0 + SCENE if f0 < 0 else f0
        o = ball('Droplet', tuple(LES), r, acid if i % 4 else bubble); visible(o, [(scene0, min(SCENE - 1, scene0 + life))])
        for u in (0., .5, 1.):
            s = s0 + travel * (u - .35 * u * u); q = LES + AXIS * s
            key(o, 'location', scene0 + round(life * u), (q[0] + side * (.4 + u), q[1] + .9, q[2])); key(o, 'scale', scene0 + round(life * u), (r * (1 - .5 * u),) * 3)
# Body cavity behind, world and lights of the dental scenes, scaled to this subject (about eleven times larger).
for name, loc, sc in [('Posterior body wall', (BODY[0], BODY[1] + 290, BODY[2] + 70), (800, 60, 500)), ('Fold', (BODY[0] + 100, BODY[1] + 330, BODY[2] + 190), (500, 50, 60))]:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=loc); o = bpy.context.object; o.name = name; o.scale = sc; o.data.materials.append(oral)
    for q in o.data.polygons: q.use_smooth = True
world = D.worlds.new('Operating studio'); S.world = world; world.use_nodes = True; wn = world.node_tree
bg = wn.nodes['Background']; env = wn.nodes.new('ShaderNodeTexEnvironment'); env.image = D.images.load(str(WORK / 'anat_kit/assets/studio_small_09_2k.exr')); wn.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .8
C = Vector(((LES[0] + BODY[0]) / 2, LES[1], (LES[2] + BODY[2]) / 2 + 30)); K = 11.


def area(name, off, energy, size, color, size_y=None):
    light = D.lights.new(name, 'AREA'); light.energy = energy * K * K; light.shape = 'DISK' if size_y is None else 'RECTANGLE'; light.size = size * K
    if size_y: light.size_y = size_y * K
    light.color = color; o = D.objects.new(name, light); S.collection.objects.link(o); o.location = C + Vector(off) * K; o.rotation_euler = (C - o.location).to_track_quat('-Z', 'Y').to_euler()


area('Operatory softbox', (-12, -23, 26), 17000, 13, (1, .925, .81))
area('Cool rim', (11, 4, 18), 7200, 7, (.73, .84, 1), 15)
area('Low fill', (8, -15, -9), 4200, 12, (1, .78, .65))
cam = D.objects.new('Macro camera', D.cameras.new('Macro optics')); S.collection.objects.link(cam); S.camera = cam
cam.data.type = 'PERSP'; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 32; cam.data.clip_start = 1; cam.data.clip_end = 6000
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = .22; cam.data.dof.aperture_blades = 8
for action in D.actions:
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    if fc.data_path.endswith(('hide_render', 'hide_viewport')): continue
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
S.frame_set(0)
bpy.ops.file.pack_all(); bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(CACHE / 'scene.blend'), compress=True)
print('BUILT', len(D.objects), 'objects')
