"""Carry a swaged strand through registered punctures on the moving gingiva."""
import heapq
import math

import bpy
from mathutils import Vector


def bind_puncture(body, point):
    local = body.matrix_world.inverted() @ point
    found, surface, normal, face = body.closest_point_on_mesh(local)
    if not found:
        raise ValueError('The needle did not reach the gingival surface')
    corners = tuple(body.data.polygons[face].vertices)
    for i in range(1, len(corners)-1):
        ids = (corners[0], corners[i], corners[i+1])
        a,b,c = [body.data.vertices[j].co for j in ids]
        u,v,w = b-a,c-a,surface-a
        uu,uv,vv = u.dot(u),u.dot(v),v.dot(v)
        denom = uu*vv - uv*uv
        if denom <= 1e-20:
            continue
        y = (vv*w.dot(u)-uv*w.dot(v))/denom
        z = (uu*w.dot(v)-uv*w.dot(u))/denom
        weights = (1-y-z,y,z)
        if min(weights) >= -.0001:
            return ids,weights
    raise ValueError('The suture attachment must lie inside a tissue triangle')


def attached(body, binding):
    ids,weights = binding
    local = sum((w*body.data.vertices[i].co for i,w in zip(ids,weights)),Vector((0,0,0)))
    return body.matrix_world @ local


def surface_route(body, binding, camera):
    """Lay the free tail along connected faces on the lingual side of the wound."""
    vertices = [body.matrix_world @ v.co for v in body.data.vertices]
    normals = [body.matrix_world.to_quaternion() @ v.normal for v in body.data.vertices]
    origin = attached(body,binding)
    start = min(binding[0],key=lambda i:(vertices[i]-origin).length)
    direction = Vector((-.45,-.89,.04)).normalized()
    edges = [[] for _ in vertices]
    for edge in body.data.edges:
        first,second = edge.vertices
        for a,b in ((first,second),(second,first)):
            delta = vertices[b]-vertices[a]
            facing = normals[b].dot((camera-vertices[b]).normalized())
            cost = delta.length*(1+2.4*max(0,-facing)+1.1*max(0,-delta.normalized().dot(direction)))
            edges[a].append((b,cost))
    lengths,parents,queue = {start:0.},{},[(0.,start)]
    while queue:
        length,i = heapq.heappop(queue)
        if length!=lengths[i]:
            continue
        for j,cost in edges[i]:
            new = length+cost
            if new < lengths.get(j,math.inf):
                lengths[j],parents[j] = new,i
                heapq.heappush(queue,(new,j))
    def endpoint_error(i):
        delta = vertices[i]-origin
        along = delta.dot(direction)
        return abs(along-.019)+.42*(delta-direction*along).length+.82*max(0,lengths[i]-delta.length)
    route = [min(lengths,key=endpoint_error)]
    while route[-1]!=start:
        route.append(parents[route[-1]])
    return list(reversed(route))


def indent(body, point, clocks, tensions):
    graph = bpy.context.evaluated_depsgraph_get()
    evaluated = body.evaluated_get(graph)
    matrix = evaluated.matrix_world.copy()
    surface = matrix.inverted() @ point
    found,_,normal,_ = evaluated.closest_point_on_mesh(surface)
    if not found:
        raise ValueError('Missing soft tissue at the loaded suture')
    if (matrix.to_quaternion() @ normal).z<0:
        normal.negate()
    keys = list(body.data.shape_keys.key_blocks)
    key = body.shape_key_add(name='Indentation at the thread puncture',from_mix=False)
    for i,vertex in enumerate(body.data.vertices):
        co = vertex.co.copy()
        for active in keys[1:]:
            if active.value and not active.mute:
                co += active.value*(active.data[i].co-active.relative_key.data[i].co)
        distance = (matrix @ co-point).length
        if distance<.001:
            key.data[i].co -= normal*(.00021*math.exp(-(distance/.00043)**2))
    for frame,tension in zip(clocks,tensions):
        key.value=tension
        key.keyframe_insert('value',frame=frame)


def cubic(a,b,c,d,t):
    return (1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d


def sample_length(points, count, pins):
    distances = [0.]
    for a,b in zip(points,points[1:]):
        distances.append(distances[-1]+(b-a).length)
    total = .035
    if distances[-1]<total:
        direction = (points[-1]-points[-4]).normalized()
        points.append(points[-1]+direction*(total-distances[-1]))
        distances.append(total)
    targets = [total*i/(count-1) for i in range(count)]
    slots = {}
    for name,index in pins.items():
        length = distances[index]
        slot = max(1,min(count-2,round(length*(count-1)/total)))
        targets[slot] = length
        slots[name] = slot
    if any(b<a for a,b in zip(targets,targets[1:])):
        raise ValueError('The registered bite points cross on the suture')
    j = 0
    samples = []
    for length in targets:
        while j<len(points)-2 and distances[j+1]<=length:
            j+=1
        fraction = (length-distances[j])/max(1e-12,distances[j+1]-distances[j])
        samples.append(points[j].lerp(points[j+1],fraction))
    return samples,slots


def make_strand(at, clocks, rows, near, far, camera, material, tensions):
    eyes = [r['eye'] for r in rows]
    entry = next(i for i,row in enumerate(rows) if i>25 and row['swage'][0]<0)
    exit_pose = 1+max(i for i,row in enumerate(rows) if i>=entry and row['swage'][1]<0)
    bindings = []
    for tissue,i in ((near,entry),(far,exit_pose)):
        at(clocks[i])
        body = tissue.evaluated_get(bpy.context.evaluated_depsgraph_get())
        binding = bind_puncture(body,eyes[i])
        indent(tissue,attached(body,binding),clocks,tensions)
        bindings.append(binding)
    at(clocks[entry])
    route = surface_route(near.evaluated_get(bpy.context.evaluated_depsgraph_get()),bindings[0],
                          camera.matrix_world.translation)
    curve = bpy.data.curves.new('Continuous swaged silk','CURVE')
    curve.dimensions,curve.bevel_depth,curve.bevel_resolution='3D',.000060,3
    curve.materials.append(material)
    strand = bpy.data.objects.new('Swaged thread through both native punctures',curve)
    bpy.context.scene.collection.objects.link(strand)
    spline = curve.splines.new('POLY')
    spline.points.add(159)
    outward = (eyes[exit_pose+1]-eyes[exit_pose-1]).normalized()
    attachment_slots = {}
    for f,frame in enumerate(clocks):
        at(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        lingual,buccal = near.evaluated_get(graph),far.evaluated_get(graph)
        a,z = attached(lingual,bindings[0]),attached(buccal,bindings[1])
        matrix = lingual.matrix_world
        rotation = matrix.to_quaternion()
        tail = [matrix @ lingual.data.vertices[i].co + rotation @ lingual.data.vertices[i].normal*.000067 for i in route]
        eye = eyes[f]
        track,pins = [eye],{}
        if f<entry:
            rest = tail[0]
            lift = min(.00065,(eye-rest).length*.1)
            track.extend(cubic(eye,eye+Vector((-.0011,0,.0001)),rest+Vector((-.00045,-.0001,lift)),rest,
                               j/12) for j in range(1,13))
        else:
            if f>=exit_pose:
                lift = min((eye-z).length*.35,.00096)
                track.extend(cubic(eye,eye.lerp(z,.37)+outward*(lift*.32),z+outward*lift,z,
                                   j/16) for j in range(1,17))
                pins['buccal'] = len(track)-1
            for j in reversed(range(entry,min(exit_pose,f))):
                u=(j-entry)/(exit_pose-entry)
                track.append(eyes[j]+(a-eyes[entry])*(1-u)+(z-eyes[exit_pose])*u)
            track.append(a)
            pins['lingual']=len(track)-1
        track.extend(tail)
        points,attachment_slots[f]=sample_length(track,len(spline.points),pins)
        for knot,point in zip(spline.points,points):
            knot.co=(*point,1)
            knot.keyframe_insert('co',frame=frame)
    return strand,bindings,attachment_slots
