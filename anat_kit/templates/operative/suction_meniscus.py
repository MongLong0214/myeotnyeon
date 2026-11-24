"""Carry a rounded meniscus from the registered blood pool over the inner bevel."""
import heapq
import math

import bpy
import numpy as np
from mathutils import Vector



def contact_path(scene,flap,rig,first,last):
    """Follow one face of the folded mucosa as the inlet clears the pool."""
    endpoints=[]
    for clock,offset in ((first,(.00155,.00036,-.00247)),(last,(0.,0.,0.))):
        scene.frame_set(math.floor(clock),subframe=clock%1)
        tissue=flap.evaluated_get(bpy.context.evaluated_depsgraph_get())
        probe=rig.matrix_world.translation+Vector(offset)
        found,point,_,face=tissue.closest_point_on_mesh(tissue.matrix_world.inverted()@probe)
        if not found:
            raise ValueError('Missing tissue at the aspirated pool')
        vertex=min(tissue.data.polygons[face].vertices,key=lambda k:(tissue.data.vertices[k].co-point).length)
        endpoints.append(vertex)
        if len(endpoints)==1:
            wet_side=tissue.data.polygons[face].material_index
    # A straight spatial interpolation can jump across a fold to its reverse
    # side. Trace the shortest connected edge path once in the evaluated mesh.
    mesh=tissue.data
    # The blood recedes on the wet face of the flap. The nearest point on
    # its reverse face can be only a few tenths of a millimetre away in
    # space while lying several millimetres away along the mucosa.
    network=[set() for _ in mesh.vertices]
    for poly in mesh.polygons:
        if poly.material_index==wet_side:
            for a,b in poly.edge_keys:
                network[a].add(b)
                network[b].add(a)
    start,opposite=endpoints
    coords=np.asarray([tissue.matrix_world@v.co for v in mesh.vertices])
    direction=coords[opposite]-coords[start]
    chord=np.linalg.norm(direction)
    direction/=max(chord,1e-9)
    delta=coords-coords[start]
    axial=delta@direction
    lateral=np.linalg.norm(delta-np.outer(axial,direction),axis=1)
    corridor=(lateral<=.00105)&(axial>=-.00050)&(axial<=chord+.00030)
    queue=[(0.,start)]
    previous={start:None}
    best={start:0.}
    while queue:
        distance,here=heapq.heappop(queue)
        if distance>best[here]:
            continue
        for other in network[here]:
            travel=distance+float(np.linalg.norm(coords[here]-coords[other]))
            if corridor[other] and travel<=chord*1.85 and travel<best.get(other,math.inf):
                best[other]=travel
                previous[other]=here
                heapq.heappush(queue,(travel,other))
    end=min(best,key=lambda j:np.linalg.norm(coords[j]-coords[opposite])+.06*best[j])
    if end==start:
        raise ValueError('No continuous wetted surface toward the suction inlet')
    path=[]
    while end is not None:
        path.append(end)
        end=previous[end]
    return list(reversed(path))


def draw_meniscus(liquid, flap, rig, clocks, material):
    scene = bpy.context.scene
    tip = bpy.data.objects['Suction bevel and annular steel wall']
    rings, sides = 34, 24
    faces = [(i*sides+j, i*sides+(j+1)%sides, (i+1)*sides+(j+1)%sides, (i+1)*sides+j)
             for i in range(rings-1) for j in range(sides)]
    faces.extend([tuple(reversed(range(sides))), tuple(range((rings-1)*sides, rings*sides))])
    mesh = bpy.data.meshes.new('Capillary surface from the sulcus into the Frazier bevel')
    mesh.from_pydata([(0,0,0)]*(rings*sides), [], faces)
    mesh.update()
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    surface = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(surface)
    for ray in ('camera','shadow','glossy','transmission','diffuse','volume_scatter'):
        setattr(surface,'visible_'+ray,False)
    surface.shape_key_add(name='Resting meniscus')
    keys = mesh.shape_keys
    keys.use_relative = False
    start_clock = scene.frame_current_final
    shader = material.node_tree.nodes['Principled BSDF']
    for prop,value in [('Base Color',(.22,.020,.012,1)),('Transmission Weight',.48),
                       ('IOR',1.345),('Roughness',.115),('Coat Weight',.38)]:
        shader.inputs[prop].default_value = value

    # The narrow operatory reflection stays on the curved liquid surface.
    # Its apparent motion follows the bulge and the camera rather than a decal.
    receiver=bpy.data.collections.new('Aspirated fluid at the inner bevel')
    receiver.objects.link(liquid)
    lamp=bpy.data.lights.new('Operatory reflection across the meniscus','AREA')
    lamp.shape='RECTANGLE'
    lamp.size,lamp.size_y=.0042,.009
    lamp.energy,lamp.diffuse_factor,lamp.color=.016,.21,(1.,.94,.88)
    reflection=bpy.data.objects.new(lamp.name,lamp)
    scene.collection.objects.link(reflection)
    reflection.light_linking.receiver_collection=receiver
    path=contact_path(scene,flap,rig,clocks[0],clocks[-1])
    for i,clock in enumerate(clocks):
        scene.frame_set(math.floor(clock),subframe=clock%1)
        graph = bpy.context.evaluated_depsgraph_get()
        tissue = flap.evaluated_get(graph)
        inlet = rig.matrix_world.translation
        aim=inlet+Vector((.0008,.0003,-.0007))
        reflection.location=aim+scene.camera.matrix_world.to_quaternion()@Vector((-.003,-.005,.009))
        reflection.rotation_euler=(aim-reflection.location).to_track_quat('-Z','Y').to_euler()
        reflection.keyframe_insert('location',frame=clock)
        reflection.keyframe_insert('rotation_euler',frame=clock)
        shaft = tip.matrix_world.to_quaternion()@Vector((0,0,1))
        drain = min(1.,i/(len(clocks)-4))
        drain *= drain*(3-2*drain)
        trace=np.asarray([tissue.data.vertices[j].co[:] for j in path])
        arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(trace,axis=0),axis=1))]
        station=arc[-1]*drain
        probe=Vector(tuple(np.interp(station,arc,xyz) for xyz in trace.T))
        found, near, normal, _ = tissue.closest_point_on_mesh(probe)
        if not found:
            raise ValueError('No wet mucosa below the inner Frazier bevel')
        source = tissue.matrix_world@near
        normal = (tissue.matrix_world.inverted().transposed().to_3x3()@normal).normalized()
        rim = [tip.matrix_world@v.co for v in list(tip.data.vertices)[160:200]]
        # Only the low quadrant lifts liquid. The centre and high side of the
        # lumen stay open as the assistant withdraws the cannula.
        low=min((p-inlet).dot(shaft) for p in rim)
        mouth=[p for p in rim if (p-inlet).dot(shaft)<=low+.00025]
        lip=min(mouth,key=lambda p:(p-source).length+.30*(p-inlet).length)
        lip_axis = inlet+shaft*(lip-inlet).dot(shaft)
        wet_lip = lip.lerp(lip_axis,.19)
        end = wet_lip.lerp(lip_axis,.53)+shaft*.00053
        outside = wet_lip.lerp(source,.34)-shaft*.00038
        shoulder = source.lerp(wet_lip,.37)+normal*.00015
        # Calibrate the flowing radius against the actual evaluated FLIP surface.
        native = liquid.evaluated_get(graph)
        raw = np.asarray([native.matrix_world@v.co for v in native.data.vertices])
        amplitude = float(np.clip(np.quantile(np.linalg.norm(raw-np.median(raw,axis=0),axis=1),.8)*.35,.00030,.00058))
        stations=[]
        for j in range(rings):
            u=j/(rings-1)
            if u<.72:
                t=u/.72
                centre=(1-t)**3*source+3*t*(1-t)**2*shoulder+3*t*t*(1-t)*outside+t**3*wet_lip
            else:
                t=(u-.72)/.28
                start_tangent=wet_lip+(wet_lip-outside).normalized()*.00023
                end_tangent=end-shaft*.00022
                centre=(1-t)**3*wet_lip+3*t*(1-t)**2*start_tangent+3*t*t*(1-t)*end_tangent+t**3*end
            stations.append(centre)
        coords=[]
        for j,centre in enumerate(stations):
            u=j/(rings-1)
            tangent=(stations[min(j+1,rings-1)]-stations[max(0,j-1)]).normalized()
            side=tangent.cross(shaft)
            if side.length<.12:
                side=tangent.cross(normal)
            side.normalize()
            if j and side.dot(previous)<0:
                side.negate()
            previous=side
            across=tangent.cross(side).normalized()
            # A pulse travels from the outer shoulder to the inner opening.
            pulse=math.exp(-((u-(.12+.059*i))/.18)**2)
            wet=.53+.47*(1-drain)
            radius=(amplitude*(.30+.42*(1-u)**2+.96*pulse)*wet)*(1-.91*drain**6)
            radius=min(radius,.00026) if u>=.74 else radius
            cap=.12+.88*min(1.,math.sqrt(max(0.,min(u/.065,(1-u)/.075))))
            width=radius*cap
            depth=width*(.35+.60*math.sin(math.pi*min(1.,u*1.35)/2))
            for k in range(sides):
                a=math.tau*k/sides
                coords.append(centre+width*math.cos(a)*side+depth*math.sin(a)*across)
        key=surface.shape_key_add(name=f'Meniscus at aspiration pose {i}',from_mix=False)
        key.interpolation='KEY_LINEAR'
        key.data.foreach_set('co',np.ascontiguousarray(coords,'f4').ravel())
        keys.eval_time=key.frame
        keys.keyframe_insert('eval_time',frame=clock)

    # Replace the coarse FLIP boundary on the registered fluid actor. The
    # renderer and all native contact/width measurements see the same mesh.
    group=bpy.data.node_groups.new('Rounded free surface of the aspirated fluid','GeometryNodeTree')
    for io in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    info=group.nodes.new('GeometryNodeObjectInfo')
    info.transform_space='RELATIVE'
    info.inputs['Object'].default_value=surface
    group.links.new(info.outputs['Geometry'],group.nodes.new('NodeGroupOutput').inputs[0])
    liquid.modifiers.new('Wet free surface entering the hollow bevel','NODES').node_group=group
    scene.frame_set(math.floor(start_clock),subframe=start_clock%1)
