"""Rest the superior root obliquely on the gauze to show its apex and section together."""
import json
import math
import sys

import numpy as np
from pathlib import Path
import runpy

import bpy
from mathutils import Quaternion,Vector


def footprint(mesh,rotation):
    points = [rotation@v.co for v in mesh.vertices]
    return Vector(((min(p.x for p in points)+max(p.x for p in points))*.5,
                   (min(p.y for p in points)+max(p.y for p in points))*.5,min(p.z for p in points)))


def place():
    objects = bpy.data.objects
    upper = objects['Retrieved superior root segment']
    lower = objects['Retrieved inferior root segment']
    seated = lower.rotation_quaternion@Quaternion((0,1,0),math.radians(160))
    tilt = Quaternion((0,1,0),math.radians(130))@Quaternion((1,0,0),math.radians(28))
    rest = objects.new('Oblique presentation on the gauze',None)
    bpy.context.scene.collection.objects.link(rest)
    rest.rotation_mode,rest.rotation_quaternion = 'QUATERNION',tilt
    rest.location = footprint(upper.data,seated)-footprint(upper.data,seated@tilt)
    attitude = upper.constraints.new('COPY_ROTATION')
    attitude.target,attitude.owner_space,attitude.target_space = rest,'LOCAL','LOCAL'
    attitude.mix_mode = 'AFTER'
    support = upper.parent.constraints.new('COPY_LOCATION')
    support.target,support.owner_space,support.target_space = rest,'LOCAL','LOCAL'
    support.use_offset = True


def seat_and_frame(spec):
    objects,scene = bpy.data.objects,bpy.context.scene
    upper = objects['Retrieved superior root segment'].parent
    lower = objects['Retrieved inferior root segment'].parent
    # Measured against both actual cotton plies after the archived seating roll.
    # The lower forceps and its fragment share the same placement transform.
    # The oblique tray view extends beyond the original 86 by 98 mm drape.
    # Widen its plane in the gauze chart while keeping the real weave scale.
    drape=objects['Operatory drape']
    for point in drape.data.vertices:
        point.co.x*=4
        point.co.y*=4
    drape.data.update()
    original_clock=scene.frame_current,scene.frame_subframe
    for holder,offset in ((upper,-.00221),(lower,.00027)):
        contact=objects.new('Cotton support under '+holder.name,None)
        scene.collection.objects.link(contact)
        contact.location.z=offset
        settled=holder.constraints.new('COPY_LOCATION')
        settled.target,settled.use_offset=contact,True
    source = json.loads(Path(spec['audit']).read_text())['frames']
    clocks = [row['source_frame'] for row in source[spec['start']-1:spec['start']-1+68]]
    clock = clocks[54]
    scene.frame_set(math.floor(clock),subframe=clock%1)
    camera = objects[spec['camera']]
    pivot = sum((sum((objects['Retrieved '+name].matrix_world@Vector(v)
                      for v in objects['Retrieved '+name].bound_box),Vector())/8
                 for name in ('crown','superior root segment','inferior root segment')),Vector())/3
    poses = []
    for clock in clocks:
        scene.frame_set(math.floor(clock),subframe=clock%1)
        matrix = camera.matrix_world.copy()
        q = matrix.to_quaternion()
        turn = Quaternion(q@Vector((0,1,0)),math.radians(27))@Quaternion(q@Vector((1,0,0)),math.radians(27))
        poses.append((clock,pivot+turn@(matrix.translation-pivot),turn@q,.9016*camera.data.lens,
                      .90*camera.data.dof.focus_distance))
    camera.rotation_mode = 'QUATERNION'
    for clock,position,rotation,lens,focus_distance in poses:
        camera.location,camera.rotation_quaternion,camera.data.lens = position,rotation,lens
        camera.keyframe_insert('location',frame=clock)
        camera.keyframe_insert('rotation_quaternion',frame=clock)
        camera.data.keyframe_insert('lens',frame=clock)
        # The right-hand fragment is closest (24.7–36.2 mm at pose 49).
        # Bring the focal plane forward and include the crown and both roots.
        camera.data.dof.focus_distance=focus_distance
        camera.data.dof.aperture_fstop=140.
        camera.data.keyframe_insert('dof.focus_distance',frame=clock)
        camera.data.keyframe_insert('dof.aperture_fstop',frame=clock)
    scene.frame_set(original_clock[0],subframe=original_clock[1])


def support_gaps(spec):
    scene,objects = bpy.context.scene,bpy.data.objects
    source = json.loads(Path(spec['audit']).read_text())['frames']
    up = objects['Specimen gauze coordinates'].matrix_world.to_quaternion()@Vector((0,0,1))
    result = {}
    for f in (23,39,54,64):
        clock = source[spec['start']-1+f]['source_frame']
        scene.frame_set(math.floor(clock),subframe=clock%1)
        graph = bpy.context.evaluated_depsgraph_get()
        cloth = [objects['Plain weave cotton ply '+str(i)].evaluated_get(graph) for i in (1,2)]
        rays = [(ob,ob.matrix_world.inverted()) for ob in cloth]
        row = {}
        for name in ('Retrieved crown','Retrieved superior root segment','Retrieved inferior root segment'):
            ob = objects[name].evaluated_get(graph)
            coords = np.empty(3*len(ob.data.vertices),'f4')
            ob.data.vertices.foreach_get('co',coords)
            matrix = np.asarray(ob.matrix_world)
            world = coords.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]
            height = world@np.array(up)
            gaps = []
            for vertex in world[height<height.min()+.0012]:
                p = Vector(vertex)
                for ply,inverse in rays:
                    hit,near,_,_ = ply.ray_cast(inverse@(p+.004*up),inverse.to_3x3()@-up)
                    if hit:
                        gaps.append(1000*(p-ply.matrix_world@near).dot(up))
            if not gaps or abs(min(gaps))>.2:
                raise ValueError(('Specimen is unsupported or embedded in gauze',f,name,min(gaps,default=None)))
            row[name] = dict(minimum_yarn_gap_mm=round(min(gaps),5),ray_hits=len(gaps))
        result[f] = row
    return result



def lay_roots():
    from mathutils import Matrix
    chart = bpy.data.objects['Specimen gauze coordinates'].matrix_world.copy()
    # Present the first retrieved root on the left with its tapered apex in
    # profile. Seat the second root on its other face so the fracture and
    # apex are both visible. The placements are fitted to the two cotton plies.
    fits = (
        ('superior',(-9.4806999,-5.8736540,10.9150987),(.3433384001,-.8021485209,.4231626093,.2441514730)),
        ('inferior',(3.129619837, -5.765766144, -1.064859986),(0.3116577864, -0.5453925729, 0.6935239434, -0.3527618647)),
    )
    for name,translation,rotation in fits:
        guide = bpy.data.objects.new('Supported lateral root profile '+name,None)
        bpy.context.scene.collection.objects.link(guide)
        local = Matrix.Translation(Vector(translation)*.001)@Quaternion(rotation).to_matrix().to_4x4()
        guide.matrix_world = chart@local@chart.inverted()
        body = bpy.data.objects['Retrieved '+name+' root segment']
        support = body.parent.constraints.new('CHILD_OF')
        support.target,support.inverse_matrix = guide,Matrix.Identity(4)

spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
place()
if spec.get('apical_profile'):
    seat_and_frame(spec)
    lay_roots()
runpy.run_path(str(Path(__file__).with_name('posterior_field.py')),run_name='__main__')
if spec.get('apical_profile') and spec['mode']=='audit':
    path = Path(spec['out'])/'geometry.json'
    result = json.loads(path.read_text())
    result['gauze_support'] = support_gaps(spec)
    path.write_text(json.dumps(result,ensure_ascii=False))
