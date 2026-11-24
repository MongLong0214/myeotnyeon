"""Continue the registered socket wall beneath the two archived molar roots."""
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent


def coordinates(points):
    values = np.empty(len(points)*3, dtype='f4')
    points.foreach_get('co', values)
    return values.reshape(-1,3).astype(float)


def smoothstep(value):
    t = np.clip(value,0,1)
    return t*t*(3-2*t)


def sample(field, u, v):
    height,width = field.shape
    u,v = np.clip(u,0,width-1.00001),np.clip(v,0,height-1.00001)
    x,y = u.astype(int),v.astype(int)
    dx,dy = u-x,v-y
    return ((1-dy)*((1-dx)*field[y,x]+dx*field[y,x+1])
            +dy*((1-dx)*field[y+1,x]+dx*field[y+1,x+1]))


def close_aperture(wall, floor, ring):
    # Meet the subdivision limit of the native basal opening around its full
    # circumference. Only the small opening receives a separate patch.
    edge = (np.roll(ring,1,axis=0)+4*ring+np.roll(ring,-1,axis=0))/6
    centre = edge.mean(axis=0)
    centre[2] -= .00011
    vertices = np.vstack([centre,*[centre+(edge-centre)*j/18 for j in range(1,19)]])
    floor.data.vertices.foreach_set('co',vertices.astype('f4').ravel())
    floor.data.materials[0] = wall.data.materials[0]
    for name in ('Radial tissue layer','Irrigated inner socket'):
        source = wall.data.attributes.get(name)
        if source is None:
            continue
        values = np.array([p.value for p in source.data[:128]])
        attr = floor.data.attributes.new(name,'FLOAT','POINT')
        attr.data.foreach_set('value',np.r_[values.mean(),np.tile(values,18)].astype('f4'))
    source_uv = wall.data.uv_layers.active
    if source_uv:
        # Extend the edge chart across the patch in the same orientation.
        loop_ids = np.array([loop.vertex_index for loop in wall.data.loops])
        uv = np.array([loop.uv[:] for loop in source_uv.data])
        boundary = np.array([uv[loop_ids==i].mean(axis=0) for i in range(128)])
        middle = boundary.mean(axis=0)
        chart = np.vstack([middle,*[middle+(boundary-middle)*j/18 for j in range(1,19)]])
        dest = floor.data.uv_layers.new(name=source_uv.name)
        ids = [loop.vertex_index for loop in floor.data.loops]
        dest.data.foreach_set('uv',np.ascontiguousarray(chart[ids],dtype='f4').ravel())
    floor.data.update()


def fit_floor(wall, floor):
    keys = wall.data.shape_keys
    backing = keys.key_blocks['Support under the recessed alveolar lining']
    basis = coordinates(keys.reference_key.data)
    current = basis.copy()
    for key in list(keys.key_blocks)[1:]:
        if key!=backing and key.value:
            current += key.value*(coordinates(key.data)-coordinates(key.relative_key.data))
    rings = current.reshape(15,128,3)
    transform = np.array(wall.matrix_world)
    world = (rings@transform[:3,:3].T+transform[:3,3])*1000
    centre = world[0,:,:2].mean(axis=0)
    radius = np.linalg.norm(world[:5,:,:2]-centre,axis=2)/np.linalg.norm(world[5,:,:2]-centre,axis=1)
    rim = world[5,:,2]
    shoulder = sum(w*np.roll(rim,j) for j,w in ((-4,.07),(-2,.23),(0,.40),(2,.23),(4,.07)))
    x,y = world[:5,:,0],world[:5,:,1]
    # The archive's two seated radicular fragments supplied 1,763 triangle
    # intersections on a 0.14-mm grid before the first root left the socket.
    fit = json.loads((HERE/'evidence/seated_root_underside.json').read_text())
    u,v = (x-fit['origin_mm'][0])/fit['spacing_mm'],(y-fit['origin_mm'][1])/fit['spacing_mm']
    distance = .01*sample(np.asarray(fit['distance_centi_mm']),u,v)
    underside = .01*sample(np.asarray(fit['height_centi_mm']),u,v)+fit['height_datum_mm']-.39
    influence = 1-smoothstep(distance/2.35)
    base = 1524.55+(.29*np.sin((y+35)*.7)+.12*np.cos((x-30)*1.1))*np.clip(radius,0,1)
    inner = base+.62*influence*(underside-base)
    height = inner+(shoulder-inner)*smoothstep((radius-.34)/.66)
    height -= np.maximum(0,height-underside)*influence
    # Leave a basal recess below the seated apices. The registered simulation
    # drains 2.764 mm and retains a shallow film through withdrawal.
    height -= 1.45*np.array([1.,.99,.93,.62,.22])[:,None]
    delta = np.zeros_like(rings)
    vertical = np.array(wall.matrix_world.inverted().to_3x3()@Vector((0,0,.001)))
    delta[:5] = (height-world[:5,:,2])[:,:,None]*vertical
    backing.data.foreach_set('co',(basis+delta.reshape(-1,3)).astype('f4').ravel())
    backing.value = 1.
    wall.data.update()
    close_aperture(wall,floor,rings[0]+delta[0])


def match_rinse_view(spec):
    # The preceding release shot ends at this measured orbit and 56-mm lens.
    # Retain part of the moving rinse camera's own obliquity so the inlet and
    # the lining remain visible together.
    release = Matrix(((-.10187441,-.98538333,.13653420,.036074642),
                      (.99477148,-.10189871,.00682953,-.034492444),
                      (.00718294,.13651606,.99061179,1.568757534),(0,0,0,1)))
    pivot = Vector((.03005,-.03565,1.525))
    scene = bpy.context.scene
    camera = bpy.data.objects[spec['camera']]
    frames = json.loads(Path(spec['audit']).read_text())['frames']
    clocks = [f['source_frame'] for f in frames[spec['start']-1:spec['start']-1+52]]
    old = scene.frame_current,scene.frame_subframe
    poses = []
    for t in clocks:
        scene.frame_set(math.floor(t),subframe=t%1)
        m = camera.matrix_world.copy()
        a,b = m.translation-pivot,release.translation-pivot
        blend = .53
        arm = a.normalized().slerp(b.normalized(),blend)*(a.length*(1-blend)+b.length*blend)
        poses.append((t,pivot+arm,m.to_quaternion().slerp(release.to_quaternion(),blend),
                      camera.data.lens*(1-blend)+56*blend))
    camera.rotation_mode = 'QUATERNION'
    for t,position,rotation,lens in poses:
        camera.location,camera.rotation_quaternion,camera.data.lens = position,rotation,lens
        camera.keyframe_insert('location',frame=t)
        camera.keyframe_insert('rotation_quaternion',frame=t)
        camera.data.keyframe_insert('lens',frame=t)
    scene.frame_set(old[0],subframe=old[1])
