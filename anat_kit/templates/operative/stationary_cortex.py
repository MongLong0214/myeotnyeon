"""Hold the milled cortex at the last bur pose while the assistant aspirates."""
import hashlib
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wound_fold import finish_fold

spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
poses = json.loads(Path(spec['audit']).read_text())['frames']
last_drill = poses[spec['start']-2]['source_frame']
scene = bpy.context.scene
cap = bpy.data.objects['Buccal cortical bone to be removed']
track = cap.modifiers['Buccal milling track'].object
neighbour = bpy.data.objects['Lower second molar tooth.l']


def hold_shapes(keys, frame):
    action = keys.animation_data
    curves = action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    for curve in curves:
        key = next(k for k in keys.key_blocks if k.path_from_id('value') == curve.data_path)
        value = curve.evaluate(frame)
        curve.mute = True
        key.value = value


def hold_shelf(scene, *unused):
    keys = cap.data.shape_keys
    if keys and keys.key_blocks.get('Buccal cortical shelf'):
        hold_shapes(keys, last_drill)
        bpy.app.handlers.frame_change_post.remove(hold_shelf)


def molar_relative_surface(frame):
    scene.frame_set(math.floor(frame), subframe=frame%1)
    graph = bpy.context.evaluated_depsgraph_get()
    bone = cap.evaluated_get(graph)
    if bone.hide_render or not bone.visible_camera:
        raise ValueError('The stationary cortex is hidden')
    mesh = bone.data
    coords = np.empty(3*len(mesh.vertices), np.float32)
    mesh.vertices.foreach_get('co', coords)
    face_indices = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get('vertex_index', face_indices)
    matrix = np.asarray(neighbour.evaluated_get(graph).matrix_world.inverted() @ bone.matrix_world)
    points = coords.reshape(-1,3) @ matrix[:3,:3].T + matrix[:3,3]
    return points*1000, face_indices


# The Boolean operand and the eight fitted cortical bands both have their own
# animation. The drill camera shows the last fractional pose of that sweep.
hold_shapes(track.data.shape_keys, last_drill)
bpy.app.handlers.frame_change_post.append(hold_shelf)
finish_fold()
runpy.run_path(str(HERE/'aspirator_clearance.py'), run_name='__main__')
if hold_shelf in bpy.app.handlers.frame_change_post:
    raise ValueError('Missing cortical bands at the suction cut')
if spec['mode'] == 'audit':
    target, faces = molar_relative_surface(last_drill)
    movement = []
    for i in spec['frames']:
        frame = poses[spec['start']-1+i]['source_frame']
        actual, indices = molar_relative_surface(frame)
        if actual.shape != target.shape or not np.array_equal(indices, faces):
            raise ValueError(('Cortical topology changed after drilling', i))
        movement.append(float(np.linalg.norm(actual-target, axis=1).max()))
    if max(movement) > .001:
        raise ValueError(('Cortex moved relative to the second molar during suction', max(movement)))
    path = Path(spec['out'])/'geometry.json'
    result = json.loads(path.read_text())
    result['stationary_cortex'] = dict(last_drill_archive_pose=spec['start']-1,
        last_drill_source_frame=last_drill, reference=neighbour.name, vertices=len(target),
        mesh_sha256=hashlib.sha256(np.round(target,5).tobytes()+faces.tobytes()).hexdigest(),
        maximum_vertex_displacement_mm=movement)
    path.write_text(json.dumps(result, ensure_ascii=False))
