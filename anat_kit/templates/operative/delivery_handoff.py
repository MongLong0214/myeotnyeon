"""Return the elevator around the first fragment and expose the native bleeding socket."""
import hashlib
import json
import math
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Quaternion, Vector


def exclude_detached_fluids(scene):
    # Cycles re-evaluates keyed render visibility after the viewport audit.
    # These legacy pull caches are separate from the wall films and socket pool.
    for ob in scene.objects:
        if not ob.name.startswith(('FLIP root', 'FLIP crown', 'Impact droplets', 'Saliva filament')):
            continue
        anim = ob.animation_data
        if anim and anim.action:
            # Some archived objects share an action. Change only this instance.
            anim.action = anim.action.copy()
            for layer in anim.action.layers:
                for strip in layer.strips:
                    bag = strip.channelbag(anim.action_slot)
                    if bag:
                        curve = bag.fcurves.find('hide_render')
                        if curve:
                            bag.fcurves.remove(curve)
        ob.hide_render = True
        ob.visible_camera = ob.visible_shadow = False


def bind_delivery(obj, poses, start, end):
    guide = bpy.data.objects.new('Root delivery roll · '+obj.name,None)
    bpy.context.scene.collection.objects.link(guide)
    guide.rotation_mode = 'QUATERNION'
    for clock,location,rotation in poses:
        guide.location,guide.rotation_quaternion = location,rotation
        for prop in ('location','rotation_quaternion'):
            guide.keyframe_insert(prop,frame=clock)
    lock = obj.constraints.new('COPY_TRANSFORMS')
    lock.target = guide
    for frame,weight in ((start,0.),(poses[0][0],1.),(poses[-1][0],1.),(end,0.)):
        lock.influence = weight
        lock.keyframe_insert('influence',frame=frame,group='Present the delivered root')


def align_bearing(cache,blade,root,clock):
    graph = bpy.context.evaluated_depsgraph_get()
    metal,tissue = cache.get(blade,graph,clock),cache.get(root,graph,clock)
    if not metal or not tissue or metal.tree.overlap(tissue.tree):
        return Vector()
    gap,contact,nearest = min(((hit[3],Vector(p),hit[0]) for p in metal.points
                               for hit in [tissue.tree.find_nearest(p)]),key=lambda row:row[0])
    return (nearest-contact)*(.001*max(0.,gap-.025)/max(gap,.000001))


def present_first_root(scene, camera, clocks):
    root = bpy.data.objects['Superior root segment']
    poses = []
    for f in range(22,66):
        clock = clocks[f]
        scene.frame_set(math.floor(clock),subframe=clock % 1)
        original = root.matrix_world
        basis = original.to_quaternion()
        u = min(1.,max(0.,(f-22)/24))
        weight = u*u*(3-2*u)
        # Follow the delivery toward the side of the lens so the cervical
        # plane and the taper remain legible until the fragment leaves frame.
        departure = max(0.,min(1.,(f-49)/15))
        offset = camera.matrix_world.to_quaternion()@Vector((
            -.009*departure**2*(3-2*departure),0,-.005*weight))
        rotation = (basis @ Quaternion((0,1,0),math.radians(94)*weight)
                    @ Quaternion((1,0,0),math.radians(39)*weight))
        poses.append((clock,original.translation+offset,rotation))
    bind_delivery(root,poses,clocks[21],clocks[66])
    # The bearing moves over the cut face. The measured shaft poses preserve
    # purchase without sweeping the handle through the bony rim.
    path = Path(__file__).with_name('evidence')/'rolling_root_elevator.json'
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='b725dbbe6877bfeb8cb0e90ba545c5be4a377480fb541c058663cc6dbd2ccd37':
        raise ValueError('The measured elevator poses have changed')
    steel = json.loads(raw)['native_clock_world_poses']
    if [p[0] for p in steel]!=clocks[22:58]:
        raise ValueError('The measured elevator path does not match these source poses')
    elevator = bpy.data.objects['Straight elevator']
    bind_delivery(elevator,steel,clocks[21],clocks[58])
    from contact import MeshCache,use_render_modifiers
    blade = bpy.data.objects['Straight elevator spatula']
    use_render_modifiers([root,blade,bpy.data.objects['Straight elevator stem and grip']])
    cache = MeshCache()
    piece,shaft = [],[]
    for f in range(22,58):
        clock = clocks[f]
        scene.frame_set(math.floor(clock),subframe=clock%1)
        matrix,handle = root.matrix_world.copy(),elevator.matrix_world.copy()
        def ease(t):
            t=max(0.,min(1.,t))
            return t*t*(3-2*t)
        w = ease((f-33)/15)*(1-ease((f-52)/5))
        q = matrix.to_quaternion()
        turn = q@Quaternion((0,1,0),math.radians(36)*w)@Quaternion((1,0,0),math.radians(12)*w)@q.inverted()
        pivot = handle.translation
        shift = camera.matrix_world.to_quaternion()@Vector((.00125*w,0,0))
        if w>0:
            from lateral_root import carry
            tooth_pose,tool_pose=carry(camera,clock,w,matrix,handle,turn,shift,root)
        else:
            tooth_pose=(clock,matrix.translation.copy(),q)
            tool_pose=(clock,pivot+align_bearing(cache,blade,root,clock),handle.to_quaternion())
        piece.append(tooth_pose)
        shaft.append(tool_pose)
    for actor,series in ((root,piece),(elevator,shaft)):
        bind_delivery(actor,series,clocks[21],clocks[58])


def returning_elevator(scene, camera, clocks):
    rig = bpy.data.objects['Straight elevator']
    approach = bpy.data.objects.new('Return around the departing superior root', None)
    scene.collection.objects.link(approach)
    approach.rotation_mode = 'QUATERNION'

    def sample(f):
        clock = clocks[f]
        scene.frame_set(math.floor(clock), subframe=clock % 1)
        return rig.matrix_world.copy()

    retreat, receipt = sample(57), sample(67)
    # The spatula tip is the world-space origin of the archived rig. While the
    # root clears the lens, carry the tip back from the left along an open arc.
    screen = [(-.49, 1.02), (-.18, .97), (.018, .91), (.116, .839),
              (.202, .773), (.279, .712), (.346, .658), (.399, .608), (.438, .567)]
    for i, f in enumerate(range(57, 68)):
        native = sample(f)
        t = i / 10
        blend = t*t*(3-2*t)
        if f in (57, 67):
            position = native.translation
        else:
            u, v = screen[i-1]
            corners = camera.data.view_frame(scene=scene)
            left, right = min(p.x for p in corners), max(p.x for p in corners)
            low, high = min(p.y for p in corners), max(p.y for p in corners)
            depth0 = world_to_camera_view(scene, camera, retreat.translation).z
            depth1 = world_to_camera_view(scene, camera, receipt.translation).z
            depth = depth0 + blend*(depth1-depth0)
            axis = Vector((left+u*(right-left), low+v*(high-low), corners[0].z))
            position = camera.matrix_world @ (axis * (-depth/axis.z))
        approach.location = position
        approach.rotation_quaternion = retreat.to_quaternion().slerp(receipt.to_quaternion(), blend)
        for prop in ('location', 'rotation_quaternion'):
            approach.keyframe_insert(prop, frame=clocks[f])

    constraint = rig.constraints.new('COPY_TRANSFORMS')
    constraint.target = approach
    for f, weight in ((56,0.), (57,1.), (67,1.), (68,0.)):
        constraint.influence = weight
        constraint.keyframe_insert('influence', frame=clocks[f], group='Elevator return')


def present_second_root(scene, clocks):
    from contact import MeshCache, use_render_modifiers
    root = bpy.data.objects['Inferior root segment']
    elevator = bpy.data.objects['Straight elevator']
    blade = bpy.data.objects['Straight elevator spatula']
    use_render_modifiers([blade,root])
    cache = MeshCache()
    piece,shaft = [],[]
    for f in range(23,len(clocks)):
        clock = clocks[f]
        scene.frame_set(math.floor(clock),subframe=clock%1)
        fragment,steel = root.matrix_world.copy(),elevator.matrix_world.copy()
        u = min(1.,(f-23)/18)
        weight = u*u*(3-2*u)
        orientation = fragment.to_quaternion()
        turn = (orientation @ Quaternion((0,1,0),math.radians(42)*weight) @
                Quaternion((1,0,0),math.radians(14)*weight) @ orientation.inverted())
        centre = steel.translation
        piece.append((clock,centre+turn@(fragment.translation-centre),turn@orientation))
        bearing = turn@align_bearing(cache,blade,root,clock)
        shaft.append((clock,centre+bearing,turn@steel.to_quaternion()))
    for obj,poses in ((root,piece),(elevator,shaft)):
        bind_delivery(obj,poses,clocks[22],clocks[-1]+1)


def check_return(scene, camera, clocks, source, result, first=True):
    from contact import MeshCache, measure, use_render_modifiers
    objects = bpy.data.objects
    steel = [objects['Straight elevator '+suffix] for suffix in ('spatula','stem and grip')]
    tissues = sorted((set(source['targets']) |
                      {'Root','Superior root segment','Inferior root segment'}) - set(result['excluded']))
    use_render_modifiers([*steel, *(objects[n] for n in tissues)])
    cache = MeshCache()
    trace,engaged = [],[]
    root = objects['Superior root segment' if first else 'Inferior root segment']
    max_depth = 0.
    for f in (range(22,68) if first else range(23,len(clocks))):
        clock = clocks[f]
        scene.frame_set(math.floor(clock), subframe=clock % 1)
        graph = bpy.context.evaluated_depsgraph_get()
        row = result['frames'][f]
        original = source['frames'][row['original']-1]
        targets = {source['targets'][i] for i in original['targets']}
        targets.update(('Root','Superior root segment','Inferior root segment'))
        for name in sorted(targets.intersection(tissues)):
            tissue = objects[name]
            if tissue.hide_render:
                continue
            moving = [*steel,root] if (not first or f<=56) and tissue!=root else steel
            names = {ob.name for ob in moving}
            row['depths'] = [pair for pair in row['depths'] if pair[0] not in names or pair[1]!=name]
            for tool in moving:
                depth, _ = measure(cache.get(tool, graph, clock),cache.get(tissue, graph, clock),
                                   sheet=name==source['targets'][0])
                if depth:
                    row['depths'].append([tool.name,name,round(depth,6)])
                max_depth = max(max_depth,depth)
                if depth>.2:
                    raise ValueError(('Root or elevator crosses hard tissue during delivery', f, tool.name, name, depth))
        if f<=52:
            blade = cache.get(steel[0],graph,clock)
            tissue = cache.get(root,graph,clock)
            gap = (0. if blade.tree.overlap(tissue.tree)
                   else min(tissue.tree.find_nearest(p)[3] for p in blade.points))
            if gap>.2:
                raise ValueError(('Elevator loses the displayed root during the roll',f,gap))
            engaged.append([f,round(gap,6)])
        if not first or f<57:
            continue
        tip = steel[0].evaluated_get(graph).matrix_world.translation
        uv = world_to_camera_view(scene, camera, tip)
        trace.append([f, *[round(c, 6) for c in uv[:2]], *[round(c*1000, 5) for c in tip]])
    for a,b in zip(trace[3:],trace[4:]):
        if not 0<b[1]-a[1]<.12 or not -.11<b[2]-a[2]<0:
            raise ValueError(('Spatula does not enter progressively in projection', a,b))
    return dict(return_trace=trace,rolling_purchase_mm=engaged,maximum_penetration_mm=round(max_depth,6))
