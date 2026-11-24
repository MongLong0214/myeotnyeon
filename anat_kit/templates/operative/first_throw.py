"""Carry both native punctures through an instrument tie and the scissor bite."""
import json
import math
from pathlib import Path
import runpy
import sys
import tempfile

import bpy
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import suture_thread
from contact import MeshCache, measure, use_render_modifiers

UP = Vector((0,0,1))


def ease(t):
    u = min(1,max(0,t))
    return u*u*(3-2*u)


def at(scene,time):
    scene.frame_set(math.floor(time),subframe=time%1)


def distances(points):
    length = [0.]
    for a,b in zip(points,points[1:]):
        length.append(length[-1]+(b-a).length)
    return length


def sample(points,span,count):
    positions = distances(points)
    if span>positions[-1]:
        end = points[-1]+(points[-1]-points[-2]).normalized()*(span-positions[-1])
        points = [*points,end]
        positions.append(span)
    result = []
    i = 0
    for j in range(count):
        distance = span*j/(count-1)
        while i<len(points)-2 and positions[i+1]<distance:
            i+=1
        mix = (distance-positions[i])/max(1e-12,positions[i+1]-positions[i])
        result.append(points[i].lerp(points[i+1],mix))
    return result


def smooth(points):
    result = []
    for i,(a,b) in enumerate(zip(points,points[1:])):
        before = points[max(0,i-1)]
        after = points[min(len(points)-1,i+2)]
        c,d = a+(b-before)/6,b-(after-a)/6
        result.extend(suture_thread.cubic(a,c,d,b,k/8) for k in range(8))
    return [*result,points[-1]]


def strand(name,count,material):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions,data.bevel_depth,data.bevel_resolution = '3D',.000070,3
    data.materials.append(material)
    spline = data.splines.new('POLY')
    spline.points.add(count-1)
    obj = bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def set_points(obj,points):
    for p,co in zip(obj.data.splines[0].points,points,strict=True):
        p.co=(*co,1)


def closing_faces(jaw):
    # The original needle-holder tips meet at a point. Give each tying jaw
    # a short plane that bears on the silk on the opposite side of its axis.
    profile = ((.018,-.13),(.018,.85),(.32,2.80),(.66,4.95),(.96,4.85),(.54,1.48),(.155,-.08))
    jaw.data = jaw.data.copy()
    if len(jaw.data.vertices)!=2*len(profile):
        raise ValueError('Unknown tying jaw profile')
    sign = -1 if jaw.data.vertices[0].co.x<0 else 1
    for point in jaw.data.vertices:
        x,z = profile[point.index%len(profile)]
        thickness = .13 if z<1. else .24
        point.co = (sign*x*.001,math.copysign(thickness*.001,point.co.y),z*.001)
    jaw.modifiers['Ground edges'].width = .000039
    jaw.data.update()
    jaw['closing_side'] = sign


def held_tool(source,name,locking):
    rig = bpy.data.objects.new(name,None)
    bpy.context.scene.collection.objects.link(rig)
    for child in source.children:
        copy = child.copy()
        copy.animation_data_clear()
        copy.parent = rig
        copy.name = name+' '+child.name
        if locking and 'gripping jaw' in child.name:
            closing_faces(copy)
        copy.delta_location = (0,0,0)
        copy.hide_viewport = copy.hide_render = False
        copy.visible_camera = True
        bpy.context.scene.collection.objects.link(copy)
    rig.rotation_mode = 'QUATERNION'
    return rig


def spline_points(obj,graph):
    ev = obj.evaluated_get(graph)
    spline = ev.data.splines[0]
    knots = spline.points if spline.type=='POLY' else spline.bezier_points
    return [ev.matrix_world @ p.co.to_3d() for p in knots]


def loaded_scene(spec):
    captured = []
    original = suture_thread.make_strand
    def remember(*args):
        result = original(*args)
        captured.append(result)
        return result
    suture_thread.make_strand = remember
    arg = sys.argv.index('--')+1
    saved = sys.argv[arg]
    try:
        with tempfile.TemporaryDirectory(dir=spec['out']) as tmp:
            nested = Path(tmp)/'suture.json'
            setup = dict(spec,shot='suture',catalog_shot='suture',mode='render',frames=[],out=tmp,
                         scene_base='tied_stitch.py',stitch_base='needle_pass.py',draw_base='section_detail.py',follow_bite=True)
            nested.write_text(json.dumps(setup))
            sys.argv[arg] = str(nested)
            runpy.run_path(str(HERE/'needle_withdrawal.py'),run_name='__main__')
    finally:
        sys.argv[arg] = saved
        suture_thread.make_strand = original
    return captured[0]


def puncture(tissue):
    # Retain the indentation made by the needle while the stitch bears load.
    keys = tissue.data.shape_keys
    dent = keys.key_blocks['Indentation at the thread puncture']
    animation = keys.animation_data
    curves = animation.action.layers[0].strips[0].channelbag(animation.action_slot).fcurves
    for curve in list(curves):
        if curve.data_path==dent.path_from_id('value'):
            curves.remove(curve)
    dent.value = 1.
    marker = bpy.data.objects.new('Needle puncture on '+tissue.name,None)
    bpy.context.scene.collection.objects.link(marker)
    material = tissue.data.materials[0].copy()
    tissue.data.materials[0] = material
    tree = material.node_tree
    shader = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    base = shader.inputs['Base Color']
    color = base.links[0].from_socket if base.is_linked else None
    coord = tree.nodes.new('ShaderNodeTexCoord')
    coord.object = marker
    dist = tree.nodes.new('ShaderNodeVectorMath')
    dist.operation = 'LENGTH'
    tree.links.new(coord.outputs['Object'],dist.inputs[0])
    rim = tree.nodes.new('ShaderNodeMapRange')
    rim.interpolation_type = 'SMOOTHERSTEP'
    rim.inputs['From Min'].default_value,rim.inputs['From Max'].default_value = .000072,.00032
    tree.links.new(dist.outputs['Value'],rim.inputs['Value'])
    layer = tree.nodes.new('ShaderNodeMixRGB')
    layer.inputs[1].default_value = (.125,.014,.018,1)
    if color:
        tree.links.new(color,layer.inputs[2])
    else:
        layer.inputs[2].default_value = base.default_value
    tree.links.new(rim.outputs[0],layer.inputs[0])
    tree.links.new(layer.outputs[0],base)
    return marker


def throw_path(origin,normal,centre,across,forward,sign,u,clip,offcut,arm_length):
    crossed = ease((u-.16)/.27)
    tension = ease((u-.39)/.17)
    second = ease((u-.49)/.20)
    seated = ease((u-.67)/.13)
    release = ease((u-.77)/.14)
    radius = .00088*(1-tension)+.00014*tension
    width = .00112*(1-tension)+.00029*tension
    coil = []
    for i in range(33):
        t = i/32
        along = (1-2*t*crossed)*sign
        angle = (1-along)*math.pi*.67
        arc = sign*(math.cos(angle)*forward+math.sin(angle)*UP)
        coil.append(centre+across*width*along+radius*arc+UP*(.00072*(1-tension)+.00017))
    shoulder = origin.lerp(coil[0],.52)+UP*.00032
    path = smooth([origin,origin+normal*.00026,shoulder,coil[0]])+coil[1:]
    # The second pass turns in the opposite direction above the tightened
    # first throw. Both tails remain continuous through the crossing.
    start = coil[-1]
    second_radius = .00014+.00055*second*(1-seated)
    second_width = .00028+.00066*second*(1-seated)
    theta = (1+sign)*math.pi*.67
    for i in range(1,29):
        t = i/28*second
        angle = theta-2*math.pi*.69*sign*t
        delta = (2*sign*t*second_width*across+
                 sign*second_radius*((math.cos(angle)-math.cos(theta))*forward+
                                     (math.sin(angle)-math.sin(theta))*UP)+UP*(.00028*t))
        path.append(start+delta)
    if second:
        coil = [path[-1]]
    # Opposed traction seats the first turn. The instruments then lay the
    # paired tails into the same native scissor bite used by the trim.
    away = (-sign*across*.88+forward*.30+UP*.30).normalized()
    grip = coil[-1]+away*(.0019+.0021*tension)+UP*.0008
    pulled = smooth([coil[-1],coil[-1].lerp(grip,.46)+UP*.00025,grip])
    dressed = smooth([coil[-1],*clip[1:]])
    n = 36
    moving = sample(pulled,distances(pulled)[-1],n)
    seated = sample(dressed,distances(dressed)[-1],n)
    tip = [a.lerp(b,release) for a,b in zip(moving,seated)]
    reach = arm_length-distances(path)[-1]-.00065
    if reach<=0:
        raise ValueError(('Suture arm too short for the loop',sign,u,reach))
    if distances(tip)[-1]>reach:
        if release==1:
            raise ValueError('The secured tail does not reach the scissor bite')
        tip = sample(tip,reach,len(tip))
    # After the blades close this independent endpoint follows the actual
    # removed offcut while the bite-to-blade part remains on the wound.
    suffix = [tip[-1]+away*.001,tip[-1]+away*.004,tip[-1]+away*.009]
    natural = smooth(offcut)
    raised = [tip[-1],*suffix]
    raw = sample(raised,.019,60)
    final = sample(natural,.019,60)
    return path+tip[1:],[a.lerp(b,release) for a,b in zip(raw,final)],radius


def blade_adjustment(scene,clock,tails,scissors):
    # Lay each silk arm between the closing edges. The archive's first tail
    # sat beside one blade, close enough to look engaged in the macro.
    from itertools import product
    at(scene,clock)
    graph = bpy.context.evaluated_depsgraph_get()
    cache = MeshCache()
    blades = [o for o in scissors.children if o.name.startswith('Curved trimming blade')]
    if len(blades)!=2:
        raise ValueError('Expected two working scissor blades')
    trees = [cache.get(o,graph,clock).tree for o in blades]
    offsets = sorted((Vector(c)*.035 for c in product(range(-9,10),repeat=3)),key=lambda v:v.length_squared)
    fit = []
    for tail in tails:
        target = spline_points(tail,graph)[-1]*1000
        for offset in offsets:
            if max(tree.find_nearest(target+offset)[3] for tree in trees)<=.067:
                fit.append(offset*.001)
                break
        else:
            raise ValueError('Native scissor edges cannot reach the suture')
    return fit


def main():
    spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    locking = spec.get('locking_throw',False)
    tie_poses = 79 if locking else 46
    path_for_arm = throw_path
    if locking:
        from locking_throw import relax_span,reverse_throw
        path_for_arm = reverse_throw
    output,objects,scene = Path(spec['out']),bpy.data.objects,bpy.context.scene
    original,bindings,indices = loaded_scene(spec)
    source = json.loads(Path(spec['audit']).read_text())['frames']
    clocks = [r['source_frame'] for r in source[spec['start']-1:spec['start']-1+119]]
    at(scene,clocks[72])
    source_camera = scene.camera = objects[spec['camera']]
    def view():
        return source_camera.matrix_world.translation.copy(),source_camera.matrix_world.to_quaternion(),source_camera.data.lens
    initial_view = view()
    start = spline_points(original,bpy.context.evaluated_depsgraph_get())
    b,a = indices[72]['buccal'],indices[72]['lingual']
    arms = [list(reversed(start[:b+1])),start[a:]]
    underground = start[b:a+1]
    lengths = [distances(arm)[-1] for arm in arms]
    initial = []
    for arm,size in zip(arms,lengths):
        prefix = sample(arm,.0034,72)
        tail = [prefix[-1],*sample(arm,size,220)[round(.0034/size*219)+1:]]
        initial.append((prefix,sample(tail,size-.0034,85)))
    at(scene,clocks[80])
    final_view = view()
    camera = source_camera.copy()
    camera.data = source_camera.data.copy()
    camera.animation_data_clear()
    camera.data.animation_data_clear()
    camera.name = 'Macro of the first throw and trim'
    scene.collection.objects.link(camera)
    for marker in scene.timeline_markers:
        marker.camera = None
    scene.camera = camera
    camera.rotation_mode = 'QUATERNION'
    camera.data.dof.use_dof = False
    needle_holder = objects['Needle holder']
    clamps = [held_tool(needle_holder,n,locking) for n in ('Buccal tying holder','Lingual tying holder')]
    left,right = objects['Lingual gingiva • wound margin'],objects['Attached buccal flap • deforming wound lip']
    dimples = [puncture(right),puncture(left)]
    knot = objects['Tied suture knot']
    tails = sorted((o for o in scene.objects if o.name.startswith('Free suture end tightening')),key=lambda o:o.name)
    scraps = sorted((o for o in scene.objects if o.name.startswith('Trimmed violet free end')),key=lambda o:o.name)
    overwritten = [*tails,*scraps,knot,original,objects['Suture drawing the incision together'],
                   objects['Braided thread trailing the curved needle'],objects['3/8-circle stainless suture needle'],
                   *needle_holder.children]
    hidden = ['Mandible','RimOut','RimRam','M2Septum','GumLayer','CanalPlug']
    # Keep the original keyed curves evaluable for attachment and offcut
    # transforms. Cycles must never draw their pre-tied replacement geometry.
    for ob in [*overwritten,*(objects[n] for n in hidden)]:
        for ray in ('camera','shadow','diffuse','glossy','transmission','volume_scatter'):
            setattr(ob,'visible_'+ray,False)
    surface = original.data.materials[0]
    first = [strand('Rooted suture from '+side,72,surface) for side in ('buccal bite','lingual bite')]
    free = [strand('Free silk at '+side,85,surface) for side in ('buccal blade','lingual blade')]
    bridge = strand('Continuous silk between the two native bites',len(underground),surface)
    hard = [objects[n] for n in ['Alveolar bed, cortical rim and contiguous vestibule','Buccal cortical bone to be removed',
                                  'Lower first molar tooth.l','Lower second molar tooth.l']]
    scissors = objects['Iris scissors · trim pivot']
    metal = [o for rig in clamps for o in rig.children]+list(scissors.children_recursive)
    use_render_modifiers([*metal,*hard,left,right])
    offsets = blade_adjustment(scene,clocks[101],tails,scissors)
    cache,rows,samples = MeshCache(),[],[]
    for f in spec['frames']:
        u = min(1,f/(tie_poses-1))
        clock = clocks[72]+(clocks[80]-clocks[72])*u if f<tie_poses else clocks[80+f-tie_poses]
        at(scene,clock)
        for ob in [*overwritten,*(objects[n] for n in hidden)]:
            ob.hide_render = True
        if f<tie_poses:
            k = ease((u-.42)/.58)
            camera.location = initial_view[0].lerp(final_view[0],k)
            camera.rotation_quaternion = initial_view[1].slerp(final_view[1],k)
            camera.data.lens = (initial_view[2]*(1-k)+final_view[2]*k)*(1+.19*k)
        else:
            position,rotation,lens = view()
            camera.location,camera.rotation_quaternion,camera.data.lens = position,rotation,lens*1.19
        camera.data.dof.use_dof = False
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        attachments = [suture_thread.attached(o.evaluated_get(graph),binding)
                       for o,binding in ((right,bindings[1]),(left,bindings[0]))]
        normals = []
        for tissue,binding,marker,origin in zip((right,left),(bindings[1],bindings[0]),dimples,attachments):
            body = tissue.evaluated_get(graph)
            ids,weights = binding
            local = sum((w*body.data.vertices[i].normal for i,w in zip(ids,weights)),Vector())
            normal = (body.matrix_world.to_quaternion()@local).normalized()
            if normal.dot(camera.location-origin)<0:
                normal.negate()
            marker.location = origin
            normals.append(normal)
        span = (attachments[0]-attachments[1]).normalized()
        across = (span-UP*span.dot(UP)).normalized()
        forward = UP.cross(across)
        native_knot = spline_points(knot,graph)
        centre = sum(native_knot[:-1],Vector())/(len(native_knot)-1)
        focus = ease((u-.10)/.24) if locking else ease((u-.12)/.34)
        measured = dict(pose=f,source_frame=clock,arms=[])
        for j,(origin,tip,cut,base,clamp) in enumerate(zip(attachments,first,free,initial,clamps)):
            sign = (1,-1)[j]
            native_tail = spline_points(tails[j],graph)
            main_points = [p+offsets[j]*ease(k/(len(native_tail)-1)) for k,p in enumerate(native_tail)]
            offcut = [p+offsets[j] for p in spline_points(scraps[j],graph)]
            if clock<=827.4:
                offcut = [v+main_points[-1]-offcut[0] for v in offcut]
            route,long,radius = path_for_arm(origin,normals[j],centre,across,forward,sign,u,main_points,offcut,lengths[j])
            planned = sample(route,distances(route)[-1],len(base[0]))
            roots = [p.lerp(q,focus) for p,q in zip(base[0],planned)]
            roots[0] = origin
            rounding=ease((u-.035)/.10)*(1-ease((u-.34)/.11)) if locking else 0.
            if rounding:
                roots=relax_span(roots,centre,rounding,rooted=True)
            root_length = distances(roots)[-1]
            original_free = [p+roots[-1]-base[0][-1] for p in base[1]]
            desired = sample(long,max(.0001,lengths[j]-root_length),len(base[1]))
            free_points = [p.lerp(q,focus) for p,q in zip(original_free,desired)]
            if clock<=827.4:
                offset = roots[-1]-free_points[0]
                free_points = [p+offset for p in free_points]
            if rounding:
                free_points=relax_span(free_points,centre,rounding,rooted=False)
            free_points = sample(free_points,max(.0001,lengths[j]-root_length),len(base[1]))
            set_points(tip,roots)
            set_points(cut,free_points)
            entry = 1-ease(u/.15)
            withdraw = ease((u-.91)/.09)
            q = camera.rotation_quaternion
            rake = 0.
            if locking and sign<0:
                # Swing the handle laterally about its fixed bite while the
                # first throw seats. The jaws continue gripping the same silk.
                rake = ease((u-.20)/.09)*(1-ease((u-.435)/.10))
            direction = q @ Vector((sign*(.74+.73*rake),.58-.37*rake,.38-.13*rake)).normalized()
            pos = roots[-1]
            clamp.location = pos+direction*(.019*entry+.013*withdraw)
            jaw_axis = direction.cross((camera.location-pos).normalized()).normalized()
            clamp.rotation_quaternion = Matrix([jaw_axis,direction.cross(jaw_axis),direction]).transposed().to_quaternion()
            jaws = sorted((o for o in clamp.children if 'gripping jaw' in o.name),key=lambda o:o.name)
            for side,jaw in zip((1,-1),jaws):
                jaw.delta_location.x = jaw.get('closing_side',side)*.00031*(entry+withdraw)
            for child in clamp.children:
                child.hide_render = f>=tie_poses
            xy = world_to_camera_view(scene,camera,origin)
            grip_uv = world_to_camera_view(scene,camera,pos)
            measured['arms'].append(dict(bite_to_tail_mm=round(1000*(root_length+distances(free_points)[-1]),4),
                bite_uv=[round(xy.x,4),round(xy.y,4)],cut_gap_mm=round(1000*(roots[-1]-free_points[0]).length,5),
                grip_uv=[round(grip_uv.x,5),round(grip_uv.y,5)],
                signed_grip_span_mm=round(1000*(pos-centre).dot(across),4),loop_radius_mm=round(1000*radius,4),grip=pos))
        between = [p+(attachments[0]-underground[0])*(1-k/(len(underground)-1))+
                   (attachments[1]-underground[-1])*k/(len(underground)-1) for k,p in enumerate(underground)]
        set_points(bridge,between)
        bpy.context.view_layer.update()
        if spec['mode']=='render':
            scene.render.filepath = str(output/f'working-{f}.png')
            bpy.ops.render.render(write_still=True)
            Path(scene.render.filepath).replace(output/f'{f:04}.png')
            continue
        graph = bpy.context.evaluated_depsgraph_get()
        hits = []
        for obj in metal:
            if obj.hide_render or obj.type not in ('MESH','CURVE'):
                continue
            tool = cache.get(obj,graph,f)
            for target in hard:
                if not target.hide_render:
                    depth,_ = measure(tool,cache.get(target,graph,f),sheet=target==hard[0])
                    if depth>.2:
                        raise ValueError(('Tying instrument crosses hard tissue',obj.name,target.name,f,depth))
                    if depth:
                        hits.append([obj.name,target.name,round(depth,6)])
        for j,(rig,data) in enumerate(zip(clamps,measured['arms'])):
            grip = data.pop('grip')
            if abs(data['bite_to_tail_mm']-1000*lengths[j])>.25:
                raise ValueError(('Visible strand changes length',f,data['bite_to_tail_mm'],1000*lengths[j]))
            if f==tie_poses+21:
                blades = [o for o in scissors.children if o.name.startswith('Curved trimming blade')]
                data['scissor_surface_gap_mm'] = [round(cache.get(o,graph,f).tree.find_nearest(grip*1000)[3],5)
                                                  for o in blades]
                if len(data['scissor_surface_gap_mm'])!=2 or max(data['scissor_surface_gap_mm'])>.070:
                    raise ValueError(('Silk outside the blade contact at shear',f,data))
            jaws = [o for o in rig.children if 'gripping jaw' in o.name]
            gap = [cache.get(o,graph,f).tree.find_nearest(grip*1000)[3] for o in jaws]
            if .15<=u<=.91 and (len(gap)!=2 or max(gap)>.070):
                raise ValueError(('Both jaws must hold their suture arm during the throw',f,gap))
            data['jaw_surface_gap_mm'] = [round(v,5) for v in gap]
            if locking and .15<=u<=.91:
                # Check the same opposing faces half a millimetre behind their
                # bite. Separated pointed ends cannot pass this measurement.
                inside = grip+rig.matrix_world.to_quaternion()@Vector((0,0,.00055))
                pads = [cache.get(jaw,graph,f).tree.find_nearest(inside*1000)[3] for jaw in jaws]
                if max(pads)>.070:
                    raise ValueError(('Tying jaw faces diverge behind the silk',f,pads))
                data['opposing_face_gaps_mm'] = [round(value,5) for value in pads]
            if clock<=827.4 and data['cut_gap_mm']>.012:
                raise ValueError(('Free strand breaks before the scissor bite',f,data))
        rows.append(dict(f=f,original=spec['start']+(72 if f<tie_poses else 80+f-tie_poses),can_reuse=False,
                         depths=hits,gaps=[],tissue_gap=None,leader=None))
        samples.append(measured)
    if spec['mode']=='audit':
        if len(rows)!=tie_poses+39 or min(v['cut_gap_mm'] for v in samples[-1]['arms'])<2:
            raise ValueError('Missing tied poses or incomplete removal of the two offcuts')
        joined = [r for r in samples if r['source_frame']<=827.4]
        trim = dict(two_joined_ends_poses=len(joined),cut_source_frame=827.4,post_cut_poses=len(samples)-len(joined),
                    max_pre_cut_gap_mm=max(a['cut_gap_mm'] for r in joined for a in r['arms']),
                    last_offcut_gap_mm=[a['cut_gap_mm'] for a in samples[-1]['arms']],
                    blade_surface_gaps_mm=[a['scissor_surface_gap_mm'] for a in samples[tie_poses+21]['arms']])
        (output/'geometry.json').write_text(json.dumps(dict(frames=rows,excluded=hidden,pose_report=spec['audit'],suture_trim=trim,
                 first_throw=dict(trim_adjustment_mm=[round(v.length*1000,5) for v in offsets],source_arm_lengths_mm=[1000*v for v in lengths],cut_source_frame=827.4,samples=samples))))


if __name__=='__main__':
    main()
