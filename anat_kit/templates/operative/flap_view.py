"""Show the leading edge of the raspatory taking the buccal flap."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
scene = bpy.context.scene
camera = bpy.data.objects[spec['camera']]
tool = bpy.data.objects['Periosteal elevator']
# The source nerve remains available to the contact checks. Its cutaway display
# extends beyond the covered mandible at the edge of the reflection camera.
submerged = [obj for obj in scene.objects if obj.name == 'Nerve2'
             or obj.name.startswith('Longitudinal fibres on canal contents')]
for obj in submerged:
    for ray in ('camera','diffuse','glossy','transmission','shadow','volume_scatter'):
        setattr(obj,'visible_'+ray,False)
source = json.loads(Path(spec['audit']).read_text())['frames']
poses = []
for i, row in enumerate(source[spec['start']-1:spec['start']-1+spec['count']]):
    clock = row['source_frame']
    scene.frame_set(math.floor(clock), subframe=clock%1)
    move = min(1., max(0., (i-14)/27))
    remaining = 1-move*move*(3-2*move)
    side = camera.rotation_quaternion @ Vector((1,0,0))
    orbit = Quaternion((0,0,1),math.radians(-36)*remaining) @ Quaternion(side,math.radians(-12)*remaining)
    pivot = tool.matrix_world.translation
    poses.append((clock,pivot+orbit@(camera.matrix_world.translation-pivot),
                  orbit@camera.matrix_world.to_quaternion(),camera.data.lens*(1-.17*remaining)))
for marker in scene.timeline_markers:
    marker.camera = None
scene.camera = camera
camera.animation_data_clear()
camera.data.animation_data_clear()
camera.data.dof.use_dof = False
for clock, location, rotation, lens in poses:
    camera.location, camera.rotation_quaternion, camera.data.lens = location, rotation, lens
    camera.keyframe_insert('location',frame=clock)
    camera.keyframe_insert('rotation_quaternion',frame=clock)
    camera.data.keyframe_insert('lens',frame=clock)
runpy.run_path(str(Path(__file__).with_name('cortical_margin.py')),run_name='__main__')

if spec['mode']=='audit':
    if not submerged or any(obj.visible_camera for obj in submerged):
        raise ValueError('The covered nerve appears outside the reflection field')
    path = Path(spec['out'])/'geometry.json'
    audit = json.loads(path.read_text())
    audit['reflection_field'] = {'covered_canal_structures': [obj.name for obj in submerged],
                                 'native_poses': len(audit['frames'])}
    path.write_text(json.dumps(audit,ensure_ascii=False))
