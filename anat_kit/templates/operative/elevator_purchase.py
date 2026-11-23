"""Seat the elevator in the measured carbide kerf and check the entire moving instrument."""
import json
import math
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from contact import MeshCache, measure, use_render_modifiers

ELEVATOR = ('Straight elevator spatula', 'Straight elevator stem and grip')
CROWN = ('ThirdMolar', 'Crown')
PATH = HERE/'evidence'/'coronal_elevator_path.json'


def place(path):
    rig = bpy.data.objects['Straight elevator']
    # Add the measured translation in world space. The original rig continues
    # to supply its approach, roll, rotation with the fragment and withdrawal.
    offset = bpy.data.objects.new('Coronal elevator purchase adjustment', None)
    bpy.context.scene.collection.objects.link(offset)
    for frame, delta in path:
        offset.location = Vector(delta)*.001
        offset.keyframe_insert('location', frame=frame)
    action = offset.animation_data.action
    channels = action.layers[0].strips[0].channelbag(offset.animation_data.action_slot).fcurves
    for curve in channels:
        for point in curve.keyframe_points:
            point.interpolation = 'LINEAR'
    lock = rig.constraints.new('COPY_LOCATION')
    lock.target = offset
    lock.use_offset = True


def verify(spec):
    path = Path(spec['out'])/'geometry.json'
    data = json.loads(path.read_text())
    source = json.loads(Path(spec['audit']).read_text())
    objects = bpy.data.objects
    scene = bpy.context.scene
    excluded = set(data['excluded'])
    use_render_modifiers([objects[n] for n in {*ELEVATOR, *CROWN, *source['targets']}])
    cache = MeshCache()
    for row in data['frames']:
        original = source['frames'][row['original']-1]
        clock = original['source_frame']
        scene.frame_set(math.floor(clock), subframe=clock%1)
        graph = bpy.context.evaluated_depsgraph_get()
        targets = set(CROWN) | {source['targets'][i] for i in original['targets']}
        targets.update(('Root','Filler','Superior root segment','Inferior root segment'))
        targets.difference_update(excluded)
        visible = [objects[n] for n in sorted(targets) if not objects[n].hide_render]
        row['depths'] = [item for item in row['depths'] if item[0] not in ELEVATOR]
        tools = {source['tools'][i] for i in original['tools']}
        for name in ELEVATOR:
            if name not in tools or objects[name].hide_render:
                continue
            tool = cache.get(objects[name],graph,clock)
            for target in visible:
                tissue = cache.get(target,graph,clock)
                depth,crossings = measure(tool,tissue,sheet=target.name==source['targets'][0])
                if depth:
                    row['depths'].append([name,target.name,round(depth,6)])
                if name==ELEVATOR[0] and target.name in CROWN and tool and tissue:
                    gap = 0. if crossings else min(tissue.tree.find_nearest(p)[3] for p in tool.points)
                    row['elevator_to_crown_mm'] = round(gap,6)
        if 476.0<=clock<=534.15 and row.get('elevator_to_crown_mm',math.inf)>.2:
            raise ValueError(('Elevator lost its bearing during coronal delivery',row['original'],row.get('elevator_to_crown_mm')))
    data['elevator_purchase'] = {'instruments': ELEVATOR,'contact_target': list(CROWN),
                                 'engaged_archive_frames': [476.0,534.15]}
    path.write_text(json.dumps(data,ensure_ascii=False))


if __name__=='__main__':
    config = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    path=PATH.with_name('finished_elevator_path.json') if config.get('clinical_finish') else PATH
    place(json.loads(path.read_text())['world_offsets_mm'])
    runpy.run_path(str(HERE/'posterior_field.py'),run_name='__main__')
    if config['mode']=='audit':
        verify(config)
