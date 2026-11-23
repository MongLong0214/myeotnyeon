"""Construct the accumulating section from the registered carbide and its feed."""
import math

import bpy
import numpy as np


def cut_profile(rig):
    graph = bpy.context.evaluated_depsgraph_get()
    inverse = np.asarray(rig.matrix_world.inverted())
    edges = []
    for obj in rig.children_recursive:
        if not obj.name.startswith(('Round cutting bur','Cutting flute','Polished cutting land')):
            continue
        body = obj.evaluated_get(graph)
        mesh = body.to_mesh()
        try:
            co = np.empty(3*len(mesh.vertices),np.float32)
            mesh.vertices.foreach_get('co',co)
            transform = inverse @ np.asarray(body.matrix_world)
            points = 1000*(co.reshape(-1,3)@transform[:3,:3].T+transform[:3,3])
            indices = np.empty(2*len(mesh.edges),np.int32)
            mesh.edges.foreach_get('vertices',indices)
            edges.extend(points[indices.reshape(-1,2)])
        finally:
            body.to_mesh_clear()
    a,b = np.asarray(edges).transpose(1,0,2)
    bottom,top = min(a[:,2].min(),b[:,2].min()),max(a[:,2].max(),b[:,2].max())
    heights = np.linspace(bottom+.0001,top-.0001,110)
    radii = []
    for z in heights:
        crossing = (a[:,2]-z)*(b[:,2]-z)<0
        aa,bb = a[crossing],b[crossing]
        p = aa+(bb-aa)*((z-aa[:,2])/(bb[:,2]-aa[:,2]))[:,None]
        radii.append(np.linalg.norm(p[:,:2],axis=1).max())
    return heights,np.asarray(radii)


def boundary(points,profile):
    heights,radii = profile
    nz,nt = 49,64
    angle = np.arange(nt)*math.tau/nt
    cosine,upper = np.cos(angle),np.sin(angle)>=0
    rings = []
    for z in np.linspace(points[:,2].min()+heights[0],1.8,nz):
        h = z-points[:,2]
        occupied = (h>=heights[0]-1e-6)&(h<=heights[-1])
        centres = points[occupied,:2]
        if not len(centres):
            raise ValueError(('The registered head did not sweep the section',z))
        r = np.interp(h[occupied],heights,radii)+.018
        left,right = min(centres[:,0]-r),max(centres[:,0]+r)
        x = (left+right)/2+cosine*(right-left)/2
        chord = r[:,None]**2-(x-centres[:,0,None])**2
        valid = chord>=-1e-10
        d = np.sqrt(np.maximum(0,chord))
        y = np.where(upper,np.max(np.where(valid,centres[:,1,None]+d,-np.inf),axis=0),
                           np.min(np.where(valid,centres[:,1,None]-d,np.inf),axis=0))
        if not np.isfinite(y).all():
            raise ValueError(('Disconnected cutting head at axial depth in millimetres',round(z,3)))
        rings.append(np.stack((x,y,np.full(nt,z)),axis=1))
    return np.concatenate(rings),nz,nt


def finish_feed(rig,lateral,origin):
    from mathutils import Vector
    # The first pass carries the active head through the neck of the slot.
    # The return descends through the existing cut, ready for the elevator.
    path=[(19.69,0),(19.82,.26),(20.04,.72),(20.32,1.43),(20.65,2.12),(20.95,2.61),(21.24,1.91),(21.55,1.02),(21.78,.73),(22.04,1.47),(22.4,2.60),(22.46,2.65)]
    times=np.array([a for a,b in path]);side=np.array([b for a,b in path])
    action=rig.animation_data.action
    channels=action.layers[0].strips[0].channelbag(rig.animation_data.action_slot).fcurves
    curves=[[channels.find(prop,index=i) for i in range(3)] for prop in ('location','delta_location')]
    frames=np.unique(np.r_[np.arange(374,469,.4),*[p.co.x for c in curves[1] for p in c.keyframe_points if 374<=p.co.x<=469]])
    sampled=[]
    for f in frames:
        seconds=(f-1)/20
        base,extra=[Vector([c.evaluate(f) for c in group]) for group in curves]
        local=(base+extra-origin)*1000
        if times[0]<=seconds<=times[-1]:
            want=np.interp(seconds,times,side)
            extra+=lateral*(.001*want-.001*local.dot(lateral))
        if 19.2<=seconds<=23.25:
            extra.y-=local.y*.001
        sampled.append((float(f),extra))
    for f,extra in sampled:
        rig.delta_location=extra;rig.keyframe_insert('delta_location',frame=f)
    for curve in curves[1]:
        for key in curve.keyframe_points:
            if 374<=key.co.x<=469:key.interpolation='LINEAR'


def register_sweep(config,scene,objects,pieces,axis,lateral,origin):
    rig = objects['Surgical handpiece']
    # In a narrow slot the handpiece makes two shallow transverse strokes.
    # Record those strokes on the instrument before sampling the cutting volume.
    anchors = [(18.55,0),(19.35,0),(19.94,.33),(20.36,.48),(21.00,-.16),
               (21.67,-.33),(22.30,.15),(22.57,.23),(23.06,.23),(23.32,0)]
    def at(frame):
        scene.frame_set(math.floor(frame),subframe=frame%1)
    original = []
    for seconds,_ in anchors:
        at(1+20*seconds)
        original.append(rig.delta_location.y)
    for (seconds,offset),base in zip(anchors,original):
        rig.delta_location.y = base+offset*.001
        rig.keyframe_insert('delta_location',index=1,frame=1+20*seconds)
    if config.get('clinical_finish'):
        finish_feed(rig,lateral,origin)
    at(1+20*19.35)
    profile = cut_profile(rig)
    basis = np.stack((lateral,axis.cross(lateral),axis),axis=1)
    # These time samples integrate the tool motion between displayed poses.
    # The Blender action carries a world-space translation on an unparented rig.
    action = rig.animation_data.action
    channels = action.layers[0].strips[0].channelbag(rig.animation_data.action_slot).fcurves
    move = [[channels.find(prop,index=i) for i in range(3)] for prop in ('location','delta_location')]
    frames = np.arange(378.,463.,.24)
    import json
    from pathlib import Path
    archive = json.loads(Path(config['audit']).read_text())['frames']
    displayed = [r['source_frame'] for r in archive[375:440]]
    frames = np.unique(np.r_[frames,displayed])
    positions = np.array([[sum(group[i].evaluate(f) for group in move) for i in range(3)] for f in frames])
    origin = np.asarray(origin)
    path = (positions-origin)@basis*1000
    operands = [objects['Coronal section '+p] for p in pieces]
    material = [ob.data.materials[0] for ob in operands]
    for mat in material:
        tree = mat.node_tree
        for node in tree.nodes:
            if node.type=='GAMMA':
                node.inputs['Gamma'].default_value = 1.12
            elif node.type=='AMBIENT_OCCLUSION':
                node.inputs['Distance'].default_value = .004
                for link in node.outputs['Color'].links:
                    if link.to_node.type=='MIX_RGB':
                        link.to_node.inputs[0].default_value = .57
    local = np.asarray(operands[0].matrix_world.inverted())
    distinct = displayed if config['catalog_shot']=='section' else []
    times = [*distinct,frames[-1]]
    mesh = bpy.data.meshes.new('Registered carbide and flute sweep')
    for idx,t in enumerate(times):
        samples = path[frames<=t]
        profile_points,nz,nt = boundary(samples,profile)
        world = profile_points@basis.T*.001+origin
        co = np.ascontiguousarray((world@local[:3,:3].T+local[:3,3]).astype(np.float32))
        if idx==0:
            faces = [(j*nt+k,j*nt+(k+1)%nt,(j+1)*nt+(k+1)%nt,(j+1)*nt+k)
                     for j in range(nz-1) for k in range(nt)]
            faces.extend((tuple(reversed(range(nt))),tuple(range((nz-1)*nt,nz*nt))))
            mesh.from_pydata(co.tolist(),[],faces)
            mesh.update()
            mesh.materials.append(material[0])
            for ob,mat in zip(operands,material):
                ob.data = mesh
                ob.material_slots[0].link = 'OBJECT'
                ob.material_slots[0].material = mat
            if not distinct:
                break
        key = operands[0].shape_key_add(name='Carbide pass %.3f'%t,from_mix=False)
        key.data.foreach_set('co',co.ravel())
        key.interpolation = 'KEY_LINEAR'
        mesh.shape_keys.use_relative = False
        mesh.shape_keys.eval_time = key.frame
        mesh.shape_keys.keyframe_insert('eval_time',frame=t)
    if distinct:
        keys = mesh.shape_keys
        curves = keys.animation_data.action.layers[0].strips[0].channelbag(keys.animation_data.action_slot).fcurves
        for curve in curves:
            for k in curve.keyframe_points:
                k.interpolation = 'LINEAR'
    return dict(cutting_parts=9,rotating_profile_sections=len(profile[0]),integration_samples=len(frames),
                swept_poses=len(times),maximum_radius_mm=round(float(max(profile[1])),5))
