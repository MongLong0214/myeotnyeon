"""Seat the rigid handpiece and its connected spray port on the distal cortical bevel."""
import json
import math
from pathlib import Path

import bpy

STROKE = Path(__file__).resolve().parent/'evidence/osseous_bur_stroke.json'


def place(spec):
    archive = json.loads(Path(spec['audit']).read_text())['frames']
    fitted = json.loads(STROKE.read_text())
    start,end = fitted['first_archive_frame'],fitted['last_archive_frame']
    offsets = fitted['world_z_offsets_mm']
    if [frame for frame,_ in offsets] != [row['source_frame'] for row in archive[start-1:end]]:
        raise ValueError('The fitted bur stroke and native pose clock disagree')

    # The aspirator enters as the handpiece withdraws. Ease the handpiece back
    # to the unmodified world trajectory over the first twelve aspiration poses.
    final_offset = offsets[-1][1]
    for i,row in enumerate(archive[end:end+19],start=1):
        phase = min(1.,i/12)
        offsets.append((row['source_frame'],final_offset*(1-phase**2*(3-2*phase))))

    guide = bpy.data.objects.new('Bur seated on the distal cortical bevel',None)
    bpy.context.scene.collection.objects.link(guide)
    for frame,offset in [(1,0.),*offsets]:
        guide.location.z = offset*.001
        guide.keyframe_insert('location',frame=frame)
    support = bpy.data.objects['Surgical handpiece'].constraints.new('COPY_LOCATION')
    support.target,support.use_offset = guide,True


def verify(spec,result):
    from contact import MeshCache,measure,use_render_modifiers

    archive = json.loads(Path(spec['audit']).read_text())
    scene,objects = bpy.context.scene,bpy.data.objects
    moved = {actor.name for actor in objects['Surgical handpiece'].children_recursive}
    use_render_modifiers([objects[name] for name in set(archive['tools']+archive['targets'])])
    first = json.loads(STROKE.read_text())['first_archive_frame']
    cache = MeshCache()
    checked = []
    maximum = 0.
    for row in result['frames']:
        if row['original'] < first:
            continue
        pose = archive['frames'][row['original']-1]
        frame = pose['source_frame']
        scene.frame_set(math.floor(frame),subframe=frame%1)
        graph = bpy.context.evaluated_depsgraph_get()
        row['depths'] = [hit for hit in row['depths'] if hit[0] not in moved]
        for i in pose['tools']:
            tool = objects[archive['tools'][i]]
            if tool.name not in moved or tool.hide_render:
                continue
            metal = cache.get(tool,graph,frame)
            for j in pose['targets']:
                body = objects[archive['targets'][j]]
                if body.hide_render or body.name in result['excluded']:
                    continue
                depth,_ = measure(metal,cache.get(body,graph,frame),sheet=j==0)
                if depth>.2:
                    raise ValueError(('Steel crosses hard tissue at the distal bevel',row['original'],tool.name,body.name,depth))
                if depth:
                    row['depths'].append([tool.name,body.name,round(depth,6)])
                    maximum = max(maximum,depth)
        checked.append(row['original'])
    result['distal_bur_stroke'] = dict(remeasured_archive_frames=checked,maximum_hard_penetration_mm=round(maximum,6))
