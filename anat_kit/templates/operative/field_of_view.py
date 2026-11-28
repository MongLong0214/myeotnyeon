"""Set a shot's camera before its scripts run: a wider field, or one fixed camera shared by a group of steps.

The archived macro cameras frame each instrument so closely, and change with every step, that the
picture is replaced many times a minute. A case can widen every camera, or give several steps one
fixed view so they read as one continuous action. This runs before the shot's own scripts, so their
entries, labels and visibility checks are planned with the camera that is rendered.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
scene = bpy.context.scene
for camera in bpy.data.cameras:
    camera.sensor_width *= spec.get('field_of_view', 1)
group = spec.get('group_camera')
if group:
    if 'pose' in group:
        # A pose recorded from a step's own scripted camera (surgery_case.json says which and how).
        from mathutils import Matrix
        held = group['pose']
        pose, lens, sensor = Matrix(held['matrix']), held['lens'], held['sensor']
        shift = held['shift_x'], held['shift_y'] + group.get('shift_y', 0)
        clip = held['clip_start'], held['clip_end']
    else:
        source = bpy.data.objects[group['camera']]
        scene.frame_set(math.floor(group['clock']), subframe=group['clock'] % 1)
        pose, lens, sensor = source.matrix_world.copy(), source.data.lens, source.data.sensor_width
        # A vertical shift keeps the group's subject clear of the caption band at the top of the frame.
        shift = source.data.shift_x, source.data.shift_y + group.get('shift_y', 0)
        clip = source.data.clip_start, source.data.clip_end
    shot_camera = bpy.data.objects[spec['camera']]

    def outside_the_set(field):
        """Whether a border ray of the widened frame leaves the modelled anatomy."""
        shot_camera.matrix_world = pose
        shot_camera.data.lens, shot_camera.data.sensor_width = lens, sensor * field
        shot_camera.data.shift_x, shot_camera.data.shift_y = shift
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        corners = shot_camera.data.view_frame(scene=scene)
        xs, ys, z = sorted({c.x for c in corners}), sorted({c.y for c in corners}), corners[0].z
        eye, turn = pose.translation, pose.to_quaternion()
        for u in (0.01, 0.5, 0.99):
            for v in (0.01, 0.5, 0.99):
                if (u, v) == (0.5, 0.5):
                    continue
                ray = turn @ Vector((xs[0] + u * (xs[-1] - xs[0]), ys[0] + v * (ys[-1] - ys[0]), z)).normalized()
                if not scene.ray_cast(graph, eye, ray, distance=0.5)[0]:
                    return True
        return False

    field = group['field']
    while field > 1 and outside_the_set(field):
        field = round(field - 0.05, 2)
    print('GROUP CAMERA FIELD', group['field'], '->', field, flush=True)

    def hold(scene, *_):
        # The step's own scripts may key or orbit their camera; the group view wins at every frame.
        shot_camera.matrix_world = pose
        shot_camera.data.lens, shot_camera.data.sensor_width = lens, sensor * field
        shot_camera.data.shift_x, shot_camera.data.shift_y = shift
        shot_camera.data.clip_start, shot_camera.data.clip_end = clip

    bpy.app.handlers.frame_change_post.append(hold)
    hold(scene)
