"""Carry a bur-cut groove from intact molar to elevator, delivery and specimen."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from contact import MeshCache, measure, use_render_modifiers
from root_surface import finish_roots

config = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text())
shot = config.get('catalog_shot', config['shot'])
travel_mm = config.get('milling_travel_mm', 4.15)
scene = bpy.context.scene
objects = bpy.data.objects
start = Vector((.0346, -.03557, .0341))
axis = Vector((.72, 0, .694)).normalized()
lateral = Vector((-.694, 0, .72)).normalized()
pieces = ('Crown', 'Root', 'Filler', 'Superior root segment', 'Inferior root segment')


def pose(seconds):
    frame = 1 + seconds * 20
    scene.frame_set(math.floor(frame), subframe=frame % 1)


def animate(obj, prop, seconds, value):
    setattr(obj, prop, value)
    obj.keyframe_insert(prop, frame=1 + seconds * 20)


def dentin(operand):
    mat = bpy.data.materials.new('Depth of dentin in ' + operand.name)
    mat.use_nodes = True
    tree = mat.node_tree
    node, link = tree.nodes.new, tree.links.new
    shader = tree.nodes.get('Principled BSDF')
    coord = node('ShaderNodeTexCoord')
    coord.object = operand
    depth = node('ShaderNodeVectorMath')
    depth.operation = 'SUBTRACT'
    depth.inputs[0].default_value = start
    link(coord.outputs['Object'], depth.inputs[1])
    dot = node('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = axis
    link(depth.outputs[0], dot.inputs[0])
    bounds = node('ShaderNodeMapRange')
    bounds.inputs['From Min'].default_value = -.0006
    bounds.inputs['From Max'].default_value = .0038
    link(dot.outputs['Value'], bounds.inputs['Value'])
    ramp = node('ShaderNodeValToRGB')
    stops = ramp.color_ramp.elements
    stops[0].color = (.78, .65, .42, 1)
    stops[1].color = (.11, .061, .028, 1)
    stops.new(.42).color = (.49, .33, .16, 1)
    stops.new(.7).color = (.43, .32, .17, 1)
    if config.get('fresh_dentin'):
        for stop, color in zip(stops, ((.81,.69,.49,1),(.65,.49,.29,1),(.55,.40,.23,1),(.37,.25,.14,1))):
            stop.color = color
    link(bounds.outputs[0], ramp.inputs[0])
    ao = node('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = .003
    ao.samples = 12
    shade = node('ShaderNodeMixRGB')
    shade.blend_type = 'MULTIPLY'
    shade.inputs[0].default_value = .27
    link(ramp.outputs[0], shade.inputs[1])
    link(ao.outputs['Color'], shade.inputs[2])
    link(shade.outputs[0], shader.inputs['Base Color'])
    grain = node('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 5900
    grain.inputs['Detail'].default_value = 2
    link(coord.outputs['Object'], grain.inputs['Vector'])
    bump = node('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .24
    bump.inputs['Distance'].default_value = .000037
    link(grain.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs[0], shader.inputs['Normal'])
    shader.inputs['Roughness'].default_value = .55
    shader.inputs['Coat Weight'].default_value = .06
    if config.get('clinical_detail'):
        from dentin_texture import bur_finish
        bur_finish(tree, coord.outputs['Object'], shader, shade.outputs[0], lateral, axis)
    operand.data.materials[0] = mat


def subtract(target, operand):
    mod = target.modifiers.new('Swept coronal groove', 'BOOLEAN')
    mod.object = operand
    mod.operation = 'DIFFERENCE'
    mod.solver = 'MANIFOLD'
    mod.double_threshold = .0000001
    mod.material_mode = 'TRANSFER'


def cut_channel():
    pose(19.22)
    passes = [(19.72, 0), (20.35, .23), (21.68, .72), (22.45, 1)]
    for name in pieces:
        operand = objects['Coronal section ' + name]
        # The existing cutter has a keyed axial feed. Extend its leading half
        # sideways, retaining the entry wall as the head moves across the tooth.
        inv = operand.matrix_world.inverted()
        origin = inv @ (start + Vector((0, 0, 1.5)))
        direction = inv.to_3x3() @ lateral
        side = direction.normalized()
        key = operand.shape_key_add(name='Lateral cutting pass')
        for point, vertex in zip(key.data, operand.data.vertices):
            offset = (vertex.co - origin).dot(side)
            fraction = min(1., max(0., (offset + .00015) / .00030))
            point.co = vertex.co + direction * (.001 * travel_mm * fraction)
        for t, value in [(0, 0), *passes, (48, 1)]:
            animate(key, 'value', t, value)
        dentin(operand)
    rig = objects['Surgical handpiece']
    travel = []
    for t, value in [(18.62, 0), *passes, (23.06, 1), (23.32, 0)]:
        pose(t)
        travel.append((t, rig.delta_location.copy() + lateral * (.001 * travel_mm * value)))
    for t, location in travel:
        animate(rig, 'delta_location', t, location)


def show_intact_until_split():
    whole = objects['ThirdMolar']
    subtract(whole, objects['Coronal section Crown'])
    for ob in [whole, *(objects[n] for n in ('Crown', 'Root', 'Filler'))]:
        ob.hide_set(False)
        action = ob.animation_data.action
        curves = action.layers[0].strips[0].channelbag(ob.animation_data.action_slot).fcurves
        for curve in list(curves):
            if curve.data_path == 'hide_render':
                curves.remove(curve)
        for t, intact in [(0, True), (23.742, True), (23.745, False), (48, False)]:
            animate(ob, 'hide_render', t, (not intact) if ob == whole else (intact or ob.name == 'Filler'))


def keep_specimen_cuts():
    # The tray pieces use the original fragment-local geometry in a new pose.
    # Freeze each fully travelled cutter in that same fragment-local transform.
    pose(23.50)
    graph = bpy.context.evaluated_depsgraph_get()
    for name in ('Crown', 'Superior root segment', 'Inferior root segment'):
        operand = objects['Coronal section ' + name]
        cut = objects.new('Specimen groove ' + name, bpy.data.meshes.new_from_object(operand.evaluated_get(graph)))
        scene.collection.objects.link(cut)
        laid = objects['Retrieved ' + name.lower()]
        cut.parent = laid
        cut.matrix_parent_inverse = objects[name].matrix_world.inverted() @ operand.matrix_world
        cut.hide_render = True
        cut.hide_set(True)
        dentin(cut)
        subtract(laid, cut)


def audit_channel():
    path = Path(config['out']) / 'geometry.json'
    data = json.loads(path.read_text())
    archive = json.loads(Path(config['audit']).read_text())
    changed = set(pieces) | {'ThirdMolar'}
    if shot == 'specimen':
        changed = {'Retrieved crown', 'Retrieved superior root segment', 'Retrieved inferior root segment'}
    moving = set(objects['Surgical handpiece'].children_recursive) if shot == 'section' else set()
    use_render_modifiers([objects[n] for n in set(archive['tools'] + archive['targets']) | changed])
    cache = MeshCache()
    for row in data['frames']:
        recorded = archive['frames'][row['original'] - 1]
        frame = recorded['source_frame']
        scene.frame_set(math.floor(frame), subframe=frame % 1)
        graph = bpy.context.evaluated_depsgraph_get()
        targets = changed | {archive['targets'][i] for i in recorded['targets']}
        targets = [objects[n] for n in targets if not objects[n].hide_render and n not in data['excluded']]
        row['depths'] = [d for d in row['depths'] if d[1] not in changed and objects.get(d[0]) not in moving]
        row['can_reuse'] = False
        min_gap = math.inf
        for i in recorded['tools']:
            tool = objects[archive['tools'][i]]
            if tool.hide_render:
                continue
            metal = cache.get(tool, graph, frame)
            for part in targets:
                if part.name not in changed and tool not in moving:
                    continue
                mineral = cache.get(part, graph, frame)
                depth, crossings = measure(metal, mineral, sheet=part.name == archive['targets'][0])
                if depth:
                    row['depths'].append([tool.name, part.name, round(depth, 6)])
                if part.name == 'ThirdMolar' and tool.name == 'Round cutting bur' and metal and mineral:
                    gap = 0. if crossings else min(mineral.tree.find_nearest(v)[3] for v in metal.points)
                    min_gap = min(min_gap, gap)
        if shot == 'section':
            row['intact_tooth'] = not objects['ThirdMolar'].hide_render
            if not row['intact_tooth']:
                raise ValueError('Coronal section changed to pre-separated fragments before the elevator')
            if min_gap < math.inf:
                row['bur_to_channel_mm'] = round(min_gap, 6)
            if 20.0 <= (frame-1)/20 <= 22.45 and min_gap > .2:
                raise ValueError(f'Bur leaves the channel during its lateral pass at {row["original"]}: {min_gap} mm')
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False))
    tmp.replace(path)


cut_channel()
if config.get('posterior_field'):
    from bur_sweep import register_sweep
    sweep = register_sweep(config,scene,objects,pieces,axis,lateral,start+Vector((0,0,1.5)))
if shot in ('section', 'separate', 'fracture'):
    show_intact_until_split()
if shot == 'specimen':
    keep_specimen_cuts()
if shot in ('section', 'separate'):
    objects[config['camera']].data.dof.use_dof = False
finish_roots()
base = 'shot_camera.py' if shot == 'fracture' else 'section_detail.py'
runpy.run_path(str(HERE / base), run_name='__main__')
if config['mode'] == 'audit':
    audit_channel()
    if config.get('posterior_field'):
        path = Path(config['out'])/'geometry.json'
        data = json.loads(path.read_text())
        data['carbide_sweep'] = sweep
        path.write_text(json.dumps(data,ensure_ascii=False))
