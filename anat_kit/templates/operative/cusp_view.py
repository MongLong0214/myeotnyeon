"""Keep the cutting bur and the occlusal surface of its future crown fragment in view."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

spec = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text())
scene = bpy.context.scene
cam = bpy.data.objects[spec['camera']]
source = json.loads(Path(spec['audit']).read_text())['frames']
# The registered entry point of the coronal cutter, in the archive's world frame.
pivot = Vector((.0346, -.03557, 1.5341))
keys = []
for row in source[spec['start'] - 1:spec['start'] - 1 + spec['count']]:
    frame = row['source_frame']
    scene.frame_set(math.floor(frame), subframe=frame % 1)
    rot = cam.matrix_world.to_quaternion()
    orbit = Quaternion((0, 0, 1), math.radians(-130))
    rotation = orbit @ rot
    location = pivot + orbit @ (cam.matrix_world.translation - pivot) + rotation @ Vector((-.0014, 0, 0))
    if spec.get('dentin_image'):
        relative = location-pivot
        axis = Vector((.72,0,.694)).normalized()
        view = relative.normalized().lerp(axis,.34).normalized()
        rotation = relative.rotation_difference(view) @ rotation
        location = pivot+relative.length*view
    keys.append((frame, location, rotation))
for marker in scene.timeline_markers:
    marker.camera = None
scene.camera = cam
# The nerve and its fine longitudinal fibres are exposed only in the archive's
# cutaway. In an oral-surface view they belong behind the mandibular cortex.
for obj in scene.objects:
    if obj.name == 'Nerve2' or obj.name.startswith('Longitudinal fibres on canal contents'):
        obj.visible_camera = False
cam.animation_data_clear()
for frame, location, rotation in keys:
    cam.location = location
    cam.rotation_quaternion = rotation
    cam.keyframe_insert('location', frame=frame)
    cam.keyframe_insert('rotation_quaternion', frame=frame)
runpy.run_path(str(Path(__file__).with_name('tooth_continuity.py')), run_name='__main__')
