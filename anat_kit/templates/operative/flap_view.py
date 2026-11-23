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
