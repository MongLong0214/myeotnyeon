"""Resolve the coronal coolant into individual droplets at the actual spray port."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector

spec = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text())
scene = bpy.context.scene
objects = bpy.data.objects
rig = objects['Surgical handpiece']
port = objects['External saline spray port']
objects['FLIP bur • 1'].visible_camera = False
source = json.loads(Path(spec['audit']).read_text())['frames']
poses = source[spec['start']-1:spec['start']-1+spec['count']]

source_name = 'Osseous' if spec['shot']=='drill' else 'Coronal'
water = bpy.data.materials.new(source_name+' bur saline droplets')
water.use_nodes = True
shader = water.node_tree.nodes.get('Principled BSDF')
for key, value in [('Base Color', (.92,.97,.98,1)), ('Roughness', .09),
                   ('Transmission Weight', .88), ('IOR', 1.333), ('Coat Weight', .22)]:
    shader.inputs[key].default_value = value
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
seed = bpy.context.object
seed.name = source_name+' saline droplet'
seed.data.materials.append(water)
for face in seed.data.polygons:
    face.use_smooth = True
drops = [seed]
for index in range(1, 16):
    drop = objects.new(f'{source_name} saline droplet {index}', seed.data)
    scene.collection.objects.link(drop)
    drops.append(drop)
for drop in drops:
    drop.parent = rig
    drop.rotation_mode = 'QUATERNION'

def smooth(x):
    u = min(1., max(0., x))
    return u*u*(3-2*u)

amounts = []
for f, pose in enumerate(poses):
    frame = pose['source_frame']
    scene.frame_set(math.floor(frame), subframe=frame % 1)
    nozzle = rig.matrix_world.inverted() @ (port.matrix_world @ port.data.splines[0].bezier_points[-1].co)
    impact = Vector((.00055, .00010, .00108))
    flow = smooth((f+1)/4) * smooth((len(poses)-1-f)/12)
    amounts.append(round(flow, 5))
    for i, drop in enumerate(drops):
        rebounds = i >= 10
        period = 4.8 + (i % 5)*.37 if rebounds else 5.3 + (i % 3)*.41
        u = (f/period + i*.61803399) % 1
        theta = i*2.399963
        spread = Vector((math.cos(theta), math.sin(theta), 0))
        if rebounds:
            direction = spread*.00125 + Vector((0,0,.00053))
            position = impact + u*direction + Vector((0,0,.00052*u*(1-u)))
        else:
            direction = impact - nozzle
            position = nozzle.lerp(impact,u) + spread*(.00019*u*u)
        # Each bead tapers in and out of its own short flight. Its highlight
        # disappears progressively at impact and as the released bur lifts.
        radius = (.000055+.000012*(i % 4))*flow*smooth(u/.14)*smooth((1-u)/.19)
        drop.location = position
        drop.rotation_quaternion = direction.to_track_quat('Z','Y')
        drop.scale = (radius,radius,radius*(1.27 if rebounds else 1.78))
        for prop in ('location','rotation_quaternion','scale'):
            drop.keyframe_insert(prop,frame=frame)
runpy.run_path(str(Path(__file__).with_name(spec.get('spray_base','cusp_view.py'))),run_name='__main__')
if spec['mode']=='audit':
    path = Path(spec['out'])/'geometry.json'
    report = json.loads(path.read_text())
    report[spec['shot']+'_coolant'] = dict(port=port.name,droplets=len(drops),largest_radius_mm=.091,
                                     diffuse_sheet_visible=objects['FLIP bur • 1'].visible_camera,
                                     flow_per_pose=amounts)
    path.write_text(json.dumps(report,ensure_ascii=False))
