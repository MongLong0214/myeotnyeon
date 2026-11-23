"""Measure the cheek surface and the specimen silhouettes in the programme cameras."""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

from contact import MeshCache, measure


def first_hit(scene, graph, camera, direction):
    p = camera.matrix_world.translation.copy()
    for _ in range(60):
        hit,point,_,_,obj,_ = scene.ray_cast(graph,p,direction,distance=.35)
        if not hit:
            return None
        if obj.visible_camera and not obj.hide_render:
            return obj.name
        p = point+direction*.000004
    return None


def cheek_window(scene,camera):
    graph = bpy.context.evaluated_depsgraph_get()
    corners = camera.data.view_frame(scene=scene)
    x0,x1 = min(v.x for v in corners),max(v.x for v in corners)
    y0,y1 = min(v.y for v in corners),max(v.y for v in corners)
    counts = {}
    for y in range(520,586,5):
        for x in range(280,347,5):
            local = Vector((x0+x/360*(x1-x0),y1-y/640*(y1-y0),corners[0].z))
            seen = first_hit(scene,graph,camera,camera.matrix_world.to_quaternion()@local.normalized())
            counts[seen] = counts.get(seen,0)+1
    if counts!={'Attached buccal flap • deforming wound lip':196}:
        raise ValueError(('Cheek surface is interrupted inside the original patch',counts))
    return counts


def tray_release(result,scene,camera,source):
    cache = MeshCache()
    jaws = [bpy.data.objects['Specimen forceps jaw'+suffix] for suffix in ('','.001')]
    pieces = [bpy.data.objects['Retrieved '+name] for name in ('crown','superior root segment','inferior root segment')]
    poses = {}
    archive = json.loads(Path(result['pose_report']).read_text())
    jaw_names = {jaw.name for jaw in jaws}
    for row in result['frames']:
        clock = source[row['original']-1]['source_frame']
        scene.frame_set(math.floor(clock),subframe=clock%1)
        graph = bpy.context.evaluated_depsgraph_get()
        row['depths'] = [d for d in row['depths'] if d[0] not in jaw_names]
        for j in source[row['original']-1]['targets']:
            target = bpy.data.objects[archive['targets'][j]]
            if target.hide_render or target.name in result['excluded']:
                continue
            surface = cache.get(target,graph,clock)
            for jaw in jaws:
                if not jaw.hide_render:
                    depth,_ = measure(cache.get(jaw,graph,clock),surface,sheet=j==0)
                    if depth:
                        row['depths'].append([jaw.name,target.name,round(depth,6)])
        if row['f'] not in (23,32,39,54,64):
            continue
        view = {}
        for piece in pieces:
            ob = piece.evaluated_get(graph)
            faces = ob.data.polygons
            counts = {'visible':0,'behind_forceps':0}
            for i in range(0,len(faces),max(1,len(faces)//128)):
                ray = (ob.matrix_world@faces[i].center-camera.matrix_world.translation).normalized()
                seen = first_hit(scene,graph,camera,ray)
                counts['visible'] += int(seen==piece.name)
                counts['behind_forceps'] += int(bool(seen and seen.startswith('Specimen forceps')))
            if row['f']>=39 and (counts['visible']<20 or counts['behind_forceps']):
                raise ValueError(('Incomplete three-piece reveal',row['f'],piece.name,counts))
            view[piece.name] = counts
        poses[row['f']] = view
    return poses
