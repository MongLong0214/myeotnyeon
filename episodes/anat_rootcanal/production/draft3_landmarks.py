"""Anchor both lesion callouts to the visible, animated surface in the packed scene."""
import json
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

def finish_landmarks(path):
    s=bpy.context.scene
    anchors=json.loads(Path(path).read_text())
    for key,a in list(anchors.items()):
        if a['label'] in ('다음 내원','크라운'):
            s.frame_set(int(key));graph=bpy.context.evaluated_depsgraph_get()
            cam=s.camera.evaluated_get(graph)
            crown=s.objects['Ceramic crown in section'].evaluated_get(graph)
            assert not crown.hide_render
            local_eye=crown.matrix_world.inverted()@cam.matrix_world.translation
            aim=Vector((1.95,1.35,7.62))
            hit,point,_,_=crown.ray_cast(local_eye,(aim-local_eye).normalized())
            if not hit:raise ValueError(f'No visible crown at frame {key}')
            uv=world_to_camera_view(s,cam,crown.matrix_world@point)
            a.update(label='크라운',x=round(540*uv.x,2),y=round(960*(1-uv.y),2))
            if a['y']<275:
                del anchors[key]
            continue
        if a['label'] not in ('뿌리 끝','치근단 농양','고름'):continue
        frame=int(key);s.frame_set(frame);graph=bpy.context.evaluated_depsgraph_get()
        o=s.objects['Apical pocket • exposed fluid'].evaluated_get(graph)
        hit,position,normal,idx=o.ray_cast((-.45,-5,-.24),(0,1,0))
        if not hit:raise ValueError(f'No exposed exudate at frame {frame}')
        target=o.matrix_world@position
        uv=world_to_camera_view(s,s.camera.evaluated_get(graph),target)
        a['x']=round(540*uv.x,2);a['y']=round(960*(1-uv.y),2)
        if frame>=99:a['label']='고름'
    Path(path).write_text(json.dumps(anchors,ensure_ascii=False))
    s.frame_set(0)

if __name__=='__main__':
    finish_landmarks(Path(__file__).resolve().parent/'.cache/d3/anchors.json')
