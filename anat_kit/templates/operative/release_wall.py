"""Carry the reflected vestibular tissue over the buccal crest during delivery."""
import json
import math
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Quaternion

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def release_wall(scene,*unused):
    wall=bpy.data.objects['Alveolar bed, cortical rim and contiguous vestibule']
    keys=wall.data.shape_keys
    if not keys or 'Distal alveolar ridge fitted to the direct second molar' not in keys.key_blocks:
        return
    bpy.app.handlers.frame_change_post.remove(release_wall)
    from vestibular_attachment import fit_buccal_margin
    fit_buccal_margin(wall)
    flap=bpy.data.objects['Attached buccal flap • deforming wound lip']
    drape=flap.data.shape_keys.key_blocks['Settled buccal attachment on the outer crest']
    # Follow the same changing attachment in the moist pigment on each side.
    wetness=[]
    for obj in (flap,wall):
        tree=obj.data.materials[0].node_tree
        field=next(n for n in tree.nodes if n.type=='ATTRIBUTE' and n.attribute_name=='Joined vestibular mucosa')
        destination=field.outputs['Fac'].links[0].to_socket
        amount=tree.nodes.new('ShaderNodeMath')
        amount.operation='MULTIPLY'
        tree.links.new(field.outputs['Fac'],amount.inputs[0])
        tree.links.new(amount.outputs[0],destination)
        wetness.append(amount.inputs[1])
    # The tissue covers different heights of the fixed bone as the instrument
    # leaves. At the end it is in the same fitted pose used by irrigation.
    if spec['catalog_shot']=='deliver_first_root':
        settling=((0,0.),(26,0.),(42,.40),(55,.78),(71,.82))
    else:
        settling=((0,.82),(27,.82),(39,.91),(49,1.),(52,1.))
    for idx,fraction in settling:
        drape.value=fraction
        drape.keyframe_insert('value',frame=clocks[idx])
        for amount in wetness:
            amount.default_value=fraction
            amount.keyframe_insert('default_value',frame=clocks[idx])


def reveal_outer_root(scene,*unused):
    root=bpy.data.objects['Inferior root segment']
    tool=bpy.data.objects['Straight elevator']
    # The original bearing is solved first. Rotate the registered pair about
    # that bearing once it clears the deeper portion of the alveolus.
    items=(root,tool)
    if not all(any(c.type=='COPY_TRANSFORMS' and c.target and
                   c.target.name.startswith('Root delivery roll') for c in ob.constraints) for ob in items):
        return
    bpy.app.handlers.frame_change_post.remove(reveal_outer_root)
    from delivery_handoff import bind_delivery
    original=scene.frame_current,scene.frame_subframe
    piece,shaft=[],[]
    for f in range(31,len(clocks)):
        clock=clocks[f]
        scene.frame_set(math.floor(clock),subframe=clock%1)
        fragment,steel=(ob.matrix_world.copy() for ob in items)
        u=min(1.,(f-31)/10)
        w=u*u*(3-2*u)
        q=fragment.to_quaternion()
        turn=q@Quaternion((0,1,0),math.radians(12)*w)@Quaternion((1,0,0),math.radians(-54)*w)@q.inverted()
        bearing=steel.translation
        piece.append((clock,bearing+turn@(fragment.translation-bearing),turn@q))
        shaft.append((clock,bearing,turn@steel.to_quaternion()))
    for ob,poses in zip(items,(piece,shaft)):
        bind_delivery(ob,poses,clocks[30],clocks[-1]+1)
    scene.frame_set(original[0],subframe=original[1])


if __name__=='__main__':
    spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    archive=json.loads(Path(spec['audit']).read_text())['frames']
    clocks=[r['source_frame'] for r in archive[spec['start']-1:spec['start']-1+spec['count']]]
    bpy.app.handlers.frame_change_post.append(release_wall)
    if spec['catalog_shot']=='deliver_root':
        bpy.app.handlers.frame_change_post.append(reveal_outer_root)
    runpy.run_path(str(HERE/spec.get('release_base','fracture_margin.py')),run_name='__main__')
    if any(handler in bpy.app.handlers.frame_change_post for handler in (release_wall,reveal_outer_root)):
        raise ValueError('The cheek-side attachment was not fitted to the released socket')
    if spec['mode']=='audit':
        from buccal_cuff import check_edge
        check_edge(spec)
