"""Keep the registered operative lens active across the source edit's camera markers."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
scene=bpy.context.scene
camera=bpy.data.objects[spec['camera']]
for marker in scene.timeline_markers:
    marker.camera=None
scene.camera=camera
if spec['shot']=='fracture':
    source=json.loads(Path(spec['audit']).read_text())['frames']
    # A side view shows the depth of the coronal slot beside the elevator.
    # Rotate about each original focus point to preserve the existing macro move.
    orbit=Quaternion((0,0,1),math.radians(-23))
    keys=[]
    for pose in source[spec['start']-1:spec['start']-1+60]:
        frame=pose['source_frame']
        scene.frame_set(math.floor(frame),subframe=frame%1)
        rotation=camera.rotation_quaternion.copy()
        pivot=camera.location+rotation@Vector((0,0,-camera.data.dof.focus_distance))
        keys.append((frame,pivot+orbit@(camera.location-pivot),orbit@rotation))
    camera.animation_data_clear()
    for frame,position,rotation in keys:
        camera.location=position
        camera.rotation_quaternion=rotation
        camera.keyframe_insert('location',frame=frame)
        camera.keyframe_insert('rotation_quaternion',frame=frame)
runpy.run_path(str(Path(__file__).with_name('section_detail.py')),run_name='__main__')
if scene.camera!=camera:
    raise ValueError('The registered operative lens changed during the shot')
