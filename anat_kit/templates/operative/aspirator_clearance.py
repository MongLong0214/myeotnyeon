"""End the bur coolant with the motor and draw a narrow film into the Frazier inlet."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from contact import MeshCache, measure, use_render_modifiers

spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
archive = json.loads(Path(spec['audit']).read_text())
source = archive['frames'][spec['start']-1:spec['start']-1+spec['count']]
objects, scene = bpy.data.objects, bpy.context.scene
handpiece = objects['Surgical handpiece']
# The suction beat starts after the motor cue ends. The assistant aspirates
# the remaining fluid while the bur withdraws along its existing shank.
motions = []
for i,row in enumerate(source):
    frame = row['source_frame']
    scene.frame_set(math.floor(frame), subframe=frame%1)
    axis = handpiece.matrix_world.to_quaternion() @ Vector((0,0,1))
    phase = min(i/6,1)
    rise = phase*phase*(3-2*phase)
    travel=axis*(.0011+.0054*rise)
    if spec.get('cut_face_base'):
        # Lift the complete rigid tool over the reflected lip as it withdraws.
        # At its old angle the intervening flap concealed just the shank.
        lift=min(1.,(i+1.25)/4.2)
        travel.z+=.00155+.00225*lift*lift*(3-2*lift)
    if handpiece.parent:
        travel = handpiece.parent.matrix_world.inverted().to_3x3() @ travel
    motions.append((frame,handpiece.delta_location+travel))
for frame, location in motions:
    handpiece.delta_location=location
    handpiece.keyframe_insert('delta_location',frame=frame)
for spray in scene.objects:
    if spray.name.startswith(('FLIP bur •','Slurry gathered around cutting head')):
        spray.visible_camera=False

# Retain the time-varying fluid cache. Narrow its cross-section at the opening;
# the outer film is fitted to mucosa by the aspiration scene below.
liquid = objects['FLIP suction • 1']
group = bpy.data.node_groups.new('Effluent entering the lower part of the lumen','GeometryNodeTree')
for direction in ('INPUT','OUTPUT'):
    group.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
node, link = group.nodes.new, group.links.new
scale = node('ShaderNodeVectorMath')
scale.operation = 'MULTIPLY'
link(node('GeometryNodeInputPosition').outputs[0],scale.inputs[0])
scale.inputs[1].default_value = (.32,1,.44)
offset = node('ShaderNodeVectorMath')
offset.operation = 'ADD'
link(scale.outputs[0],offset.inputs[0])
offset.inputs[1].default_value = (.019,0,-.016)
move = node('GeometryNodeSetPosition')
link(node('NodeGroupInput').outputs[0],move.inputs['Geometry'])
link(offset.outputs[0],move.inputs['Position'])
link(move.outputs[0],node('NodeGroupOutput').inputs[0])
liquid.modifiers.new('Taper the aspirated rivulet','NODES').node_group=group
runpy.run_path(str(HERE/'aspiration_view.py'),run_name='__main__')
if spec['mode']=='audit':
    path = Path(spec['out'])/'geometry.json'
    data = json.loads(path.read_text())
    moving = set(handpiece.children_recursive)
    cache = MeshCache()
    use_render_modifiers([objects[n] for n in set(archive['tools']+archive['targets'])])
    for row in data['frames']:
        recorded = source[row['f']]
        frame = recorded['source_frame']
        scene.frame_set(math.floor(frame),subframe=frame%1)
        graph = bpy.context.evaluated_depsgraph_get()
        row['depths'] = [d for d in row['depths'] if objects[d[0]] not in moving]
        for i in recorded['tools']:
            tool = objects[archive['tools'][i]]
            if tool not in moving or tool.hide_render:
                continue
            metal = cache.get(tool,graph,frame)
            for j in recorded['targets']:
                tissue = objects[archive['targets'][j]]
                if tissue.hide_render or tissue.name in data['excluded']:
                    continue
                surface = cache.get(tissue,graph,frame)
                depth,_ = measure(metal,surface,sheet=j==0)
                if depth:
                    row['depths'].append([tool.name,tissue.name,round(depth,6)])
    data['aspiration']['visible_bur_coolant']=False
    path.write_text(json.dumps(data,ensure_ascii=False))
