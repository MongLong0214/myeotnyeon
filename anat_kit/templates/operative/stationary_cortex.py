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


def curl_reflected_surface():
    from mathutils import Quaternion
    flap = bpy.data.objects['Attached buccal flap • deforming wound lip']
    key = flap.data.shape_keys.key_blocks['Buccal reflection, attached at base']
    thickness = flap.vertex_groups[flap.modifiers['Full mucoperiosteal thickness'].vertex_group]
    rest = [v.co.copy() for v in key.data]
    for j in range(1,88):
        # The cheekward hinge stays attached. The exposed return bends
        # between its attachment beside the inlet and the distal reflection.
        span = math.exp(-((j-43)/8.0)**2)-.72*math.exp(-((j-57)/7.3)**2)
        anchor = rest[21*89+j]
        tangent = (rest[21*89+j+1]-rest[21*89+j-1]).normalized()
        for i in range(21):
            index = i*89+j
            free = 1-i/21
            roll = Quaternion(tangent,math.radians(30)*span*free**1.2)
            key.data[index].co = anchor + roll@(rest[index]-anchor)
            old = thickness.weight(index)
            taper = .72+.24*math.cos((j-36)/6.7)
            thickness.add([index],old*(1-free*(1-taper)),'REPLACE')
    if spec.get('cut_face_base'):
        # Lay the exposed inner face toward its cheekward support. The opening
        # below the aspirator remains on the same fixed hinge and far margin.
        rest=[point.co.copy() for point in key.data]
        for j in range(1,88):
            span=math.exp(-((j-43)/13)**2)-.64*math.exp(-((j-58)/8.3)**2)
            anchor=rest[17*89+j]
            tangent=(rest[17*89+j+1]-rest[17*89+j-1]).normalized()
            for i in range(17):
                index=i*89+j
                turn=Quaternion(tangent,math.radians(-27)*span*(1-i/17)**1.45)
                key.data[index].co=anchor+turn@(rest[index]-anchor)


# The Boolean operand and the eight fitted cortical bands both have their own
# animation. The drill camera shows the last fractional pose of that sweep.
hold_shapes(track.data.shape_keys, last_drill)
bpy.app.handlers.frame_change_post.append(hold_shelf)
finish_fold()
if spec.get('wet_cuff'):
    curl_reflected_surface()
    from marginal_blood import coat_suction
    clocks=[row['source_frame'] for row in poses[spec['start']-1:spec['start']-1+spec['count']]]
    coat_suction(clocks)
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
    if spec.get('wet_cuff'):
        fields={}
        for name,attribute in [('Lingual gingiva • wound margin','Thin marginal blood on the lingual cuff'),
                ('Attached buccal flap • deforming wound lip','Blood wetting the flap below the inlet')]:
            samples=[]
            for f in spec['frames']:
                frame=clocks[f]
                scene.frame_set(math.floor(frame),subframe=frame%1)
                body=bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
                values=body.data.attributes[attribute].data
                samples.append(sum(v.value for v in values))
            if min(samples)<1:
                raise ValueError(('No blood on the registered tissue',name,samples))
            fields[name]=samples
        result['surface_blood']=fields
    path.write_text(json.dumps(result, ensure_ascii=False))
