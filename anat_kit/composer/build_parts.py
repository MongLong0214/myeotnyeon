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


def shade(name, cols, rough, scale, relief=.3, coat=0, sss=0, imagefile=None, usage='bump', stretch=(1, 1, 1), warm=True, metal=0., glass=0., glow=0.):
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
    if warm:
        group = nodes.new('ShaderNodeGroup'); group.node_tree = heat; link(colour, group.inputs[0]); colour = group.outputs[0]
    link(colour, bs.inputs['Base Color'])
    if glow:
        link(colour, bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = glow
    return mat


TISSUE = dict(
    bone=dict(cols=[(.36, .26, .15), (.66, .55, .38), (.88, .82, .66)], rough=.32, scale=.9, relief=1.1, coat=.5, sss=.06, imagefile='coral_gravel_disp_1k.jpg'),
    tooth=dict(cols=[(.80, .76, .62), (.90, .87, .76), (.96, .94, .86)], rough=.2, scale=.4, relief=.1, coat=.5, sss=.2),
    cartilage=dict(cols=[(.62, .70, .74), (.76, .82, .85), (.88, .92, .93)], rough=.25, scale=.3, relief=.15, coat=.5, sss=.25),
    artery=dict(cols=[(.50, .04, .04), (.68, .09, .07), (.80, .16, .12)], rough=.3, scale=.4, relief=.2, coat=.4, sss=.2),
    vein=dict(cols=[(.13, .17, .38), (.20, .26, .52), (.30, .36, .60)], rough=.3, scale=.4, relief=.2, coat=.4, sss=.2),
    nerve=dict(cols=[(.74, .64, .30), (.86, .78, .44), (.93, .88, .60)], rough=.35, scale=.4, relief=.2, coat=.3, sss=.2),
    muscle=dict(cols=[(.34, .08, .07), (.55, .17, .14), (.72, .32, .26)], rough=.3, scale=.16, relief=.9, coat=.5, sss=.2, imagefile='leather_red_02_disp_1k.jpg', stretch=(1, 1, .25)),
    organ=dict(cols=[(.42, .13, .12), (.58, .24, .21), (.72, .36, .32)], rough=.25, scale=.22, relief=.35, coat=.5, sss=.3, imagefile='clinical_attached.png', usage='color'),
    valve=dict(cols=[(.72, .56, .50), (.84, .70, .64), (.92, .82, .78)], rough=.3, scale=.3, relief=.2, coat=.4, sss=.3),
    fat=dict(cols=[(.50, .28, .06), (.76, .52, .18), (.92, .76, .38)], rough=.2, scale=1.1, relief=1.2, coat=.75, sss=.25, imagefile='coral_gravel_disp_1k.jpg'),
    skin=dict(cols=[(.42, .22, .14), (.62, .38, .26), (.78, .54, .40)], rough=.42, scale=1.6, relief=.4, coat=.25, sss=.3, imagefile='leather_red_02_disp_1k.jpg'),
)
# The approved ingrown-toenail master's materials (warehouse/fieldkit/shading.py), set to this scene's unit (1 Blender unit = 1 mm): its skin with pores, creases, wash
# and wet red edges, and its satin steel. A film that shows skin or a tool wears these, not a noise ramp (owner: three generic drafts had no skin texture and no instrument presence).
from fieldkit import shading as FIELD_SHADING
FIELD_SHADING.configure(1.0)
FIELD = FIELD_SHADING.build_materials(WORK / 'anat_kit/library/v0.2.0/body_inside_library.blend')
tissues = {name: shade(name.capitalize(), **spec) for name, spec in TISSUE.items()}
tissues['skin'] = FIELD['toe']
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
        if o and final: visible(o, final)
        covered |= set(final)
        for s in SCENES:
            if ST.shown(a, s) == 'frame':
                o = stored(f'act{k}_{s:04d}', f"{part['name']} {a['name']} {s:04d}", mat)
                if o: visible(o, [s])
                covered.add(s)
    o = stored(f'hero{i}', part['name'], tissues.get(part['slot'], tissues['organ']))
    if o and covered: visible(o, [s for s in SCENES if s not in covered])
# Bodies an action adds (deposits, streams, shafts, stitches).
for a in ST.actions:
    if a.get('target') is not None: continue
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
for a in ST.actions:
    name = a.get('instrument')
    if not name or name not in tools: continue
    d = np.load(_W.STORE / tools[name]['files'][0]['path']); v = pstate.working_end(d['v'], (tools[name].get('normalised') or {}).get('tip_mm'))
    o = mesh(f"Instrument: {name} for {a['name']}", v, d['f'], steel); o.rotation_mode = 'QUATERNION'
    frames = []
    for s in SCENES:
        pose = ST.tool_pose(a, ST.film_clock(s))
        if pose is None: continue
        o.location = Vector(pose[0]); o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(pose[1]))
        o.keyframe_insert('location', frame=s); o.keyframe_insert('rotation_quaternion', frame=s); frames.append(s)
    if frames: visible(o, frames); drawn[a['index']] = o.name
(CACHE / 'instruments.json').write_text(json.dumps(drawn))
# Debris: blood and chips leave an opened tissue, grains gather where a deposit forms, drops ride a stream.
water = fluids.body(shade('Water spray', [(.70, .80, .86), (.84, .91, .95), (.96, .98, 1.)], .03, .3, .03, coat=1., warm=False, glass=.9), GRAIN)
blood = fluids.body(shade('Blood', **ADDED[4][1]), GRAIN, blood=True); chip = shade('Chip', **dict(TISSUE['organ'], warm=False)); grain = shade('Grain', **ADDED[0][1])
scene_of = lambda t: int(t) + ST.N + 30 if t < 0 else int(t)
for spec in ST.debris() + ST.shards():
    mat = added(ST.actions[spec['deposit']]) if spec['kind'] == 'shard' else dict(blood=blood, chip=chip, grain=grain, water=water).get(spec['kind']) or added(next(a for a in ST.actions if a['family'] == 'flow' and a['path'][0] == spec['at']))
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
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, location=at); o = bpy.context.object; o.name = 'Debris ' + spec['kind']; o.data.materials.append(mat)
        for q in o.data.polygons: q.use_smooth = spec['kind'] not in ('chip', 'shard')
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
# Drape behind, world and lights of the dental scenes, scaled to this subject and turned to this view.
drape = shade('Backdrop', [(.02, .08, .11), (.06, .20, .25), (.14, .38, .44)], .55, .28, 3.5, coat=.15, warm=False, imagefile='leather_red_02_rough_1k.jpg')
far = 1.6 * LM['extent'] + 60
bpy.ops.mesh.primitive_plane_add(size=1); wall = bpy.context.object; wall.name = 'Drape'; wall.data.materials.append(drape)
wall.matrix_world = Matrix.Translation(CENTRE - TOWARD * far) @ Matrix((RIGHT, UP, TOWARD)).transposed().to_4x4() @ Matrix.Scale(60 * K * 27, 4)
world = D.worlds.new('Operating studio'); S.world = world; world.use_nodes = True; wn = world.node_tree
bg = wn.nodes['Background']; env = wn.nodes.new('ShaderNodeTexEnvironment'); env.image = D.images.load(str(WORK / 'anat_kit/assets/studio_small_09_2k.exr')); wn.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .45


def area(name, off, energy, size, color, size_y=None):
    light = D.lights.new(name, 'AREA'); light.energy = energy * K * K; light.shape = 'DISK' if size_y is None else 'RECTANGLE'; light.size = size * K
    if size_y: light.size_y = size_y * K
    light.color = color; o = D.objects.new(name, light); S.collection.objects.link(o)
    o.location = CENTRE + (RIGHT * off[0] + TOWARD * off[1] + UP * off[2]) * K; o.rotation_euler = (CENTRE - o.location).to_track_quat('-Z', 'Y').to_euler()


area('Operatory softbox', (-12, 23, 26), 7200, 13, (1, .925, .81))
area('Cool rim', (11, -4, 18), 3600, 7, (.73, .84, 1), 15)
area('Low fill', (8, 15, -9), 1500, 12, (1, .78, .65))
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
