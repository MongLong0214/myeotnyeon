"""Expose the recessed alveolar bed beneath the cannula's registered saline simulation."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
if spec['shot']!='irrigate':
    raise ValueError('Socket wash requires the registered irrigation shot')
scene=bpy.context.scene
objects=bpy.data.objects
bed=objects['Alveolar bed, cortical rim and contiguous vestibule']
liquid=objects['FLIP socket • 1']
if spec.get('surface_base')=='socket_irrigation.py':
    # The registered intact tooth arch projects a small tetrahedral corner
    # through the reflected flap at the mesial end of the operative window.
    gum=objects['Lower gingiva BP3D']
    matrix=gum.matrix_world.copy()
    inverse=matrix.inverted()
    for vertex in gum.data.vertices:
        pt=matrix@vertex.co
        x,y=pt.x*1000,pt.y*1000
        distance=((x-35.5)/2.95)**4+((y+44.6)/3.0)**4
        pt.z-=.0042*math.exp(-distance)
        vertex.co=inverse@pt
    gum.data.update()
# The source contains both the moving liquid cache and a second filled disk.
# Retain the simulated efflux. Remove its overlapping presentation surface.
proxy='Rising blood conforming to the socket wall'
for obj in list(scene.objects):
    if obj.name in (proxy,'Nerve2') or obj.name.startswith('Longitudinal fibres on canal contents'):
        bpy.data.objects.remove(obj,do_unlink=True)

# Retain the depth, texture and silhouette of the authored socket. The first
# concentric rings span its recessed floor and inner walls in the source mesh.
weight=bed.data.attributes.new('Irrigated inner socket','FLOAT','POINT')
for vertex in bed.data.vertices:
    ring=vertex.index//128
    weight.data[vertex.index].value=max(0.,min(1.,(7-ring)/3))
tree=bed.data.materials[0].node_tree
shader=next(node for node in tree.nodes if node.type=='BSDF_PRINCIPLED')
base=shader.inputs['Base Color']
original=base.links[0].from_socket
noise=tree.nodes.new('ShaderNodeTexNoise')
coords=tree.nodes.new('ShaderNodeTexCoord')
tree.links.new(coords.outputs['Object'],noise.inputs['Vector'])
noise.inputs['Scale'].default_value=3100
noise.inputs['Detail'].default_value=3.5
ramp=tree.nodes.new('ShaderNodeValToRGB')
for e,(position,color) in zip(ramp.color_ramp.elements,((.22,(.056,.008,.005,1)),(.82,(.43,.20,.12,1)))):
    e.position=position
    e.color=color
ramp.color_ramp.elements.new(.51).color=(.24,.066,.038,1)
tree.links.new(noise.outputs['Fac'],ramp.inputs[0])
attr=tree.nodes.new('ShaderNodeAttribute')
attr.attribute_name=weight.name
mix=tree.nodes.new('ShaderNodeMixRGB')
tree.links.new(attr.outputs['Fac'],mix.inputs[0])
tree.links.new(original,mix.inputs[1])
tree.links.new(ramp.outputs[0],mix.inputs[2])
tree.links.new(mix.outputs[0],base)

# Keep the baked jet, splashes and thinning liquid at their source coordinates.
water=bpy.data.materials.new('Saline over socket floor')
water.use_nodes=True
tree=water.node_tree
shader=tree.nodes.new('ShaderNodeBsdfGlass')
shader.inputs['Color'].default_value=(.99,.965,.96,1)
shader.inputs['Roughness'].default_value=.045
shader.inputs['IOR'].default_value=1.333
clear=tree.nodes.new('ShaderNodeBsdfTransparent')
mix=tree.nodes.new('ShaderNodeMixShader')
mix.inputs[0].default_value=.52
tree.links.new(shader.outputs[0],mix.inputs[1])
tree.links.new(clear.outputs[0],mix.inputs[2])
shadow=tree.nodes.new('ShaderNodeMixShader')
tree.links.new(tree.nodes.new('ShaderNodeLightPath').outputs['Is Shadow Ray'],shadow.inputs[0])
tree.links.new(mix.outputs[0],shadow.inputs[1])
tree.links.new(clear.outputs[0],shadow.inputs[2])
tree.links.new(shadow.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
liquid.data.materials.clear()
liquid.data.materials.append(water)

# Lower the fluid level during outflow. The upper stream stays registered to
# the moving cannula. Below the waterline the substrate occludes the drain.
group=bpy.data.node_groups.new('Receding rinse level','GeometryNodeTree')
for side in ('INPUT','OUTPUT'):
    group.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
def connect(source,destination):
    group.links.new(source,destination)
nodes=group.nodes
position=nodes.new('GeometryNodeInputPosition')
height=nodes.new('ShaderNodeSeparateXYZ')
connect(position.outputs[0],height.inputs[0])
falloff=nodes.new('ShaderNodeMapRange')
connect(height.outputs['Z'],falloff.inputs['Value'])
# Cache coordinates are in centimetres at this object's 0.01 scale.
falloff.inputs['From Min'].default_value=-.30
falloff.inputs['From Max'].default_value=.05
falloff.inputs['To Min'].default_value=1
falloff.inputs['To Max'].default_value=0
drain=nodes.new('ShaderNodeMath')
drain.operation='MULTIPLY'
connect(falloff.outputs['Result'],drain.inputs[0])
for t,level in ((33.9,0),(34.48,-.03),(35.35,-.16),(36.18,-.31)):
    drain.inputs[1].default_value=level
    drain.inputs[1].keyframe_insert('default_value',frame=1+20*t)
shift=nodes.new('ShaderNodeCombineXYZ')
connect(drain.outputs[0],shift.inputs['Z'])
displace=nodes.new('GeometryNodeSetPosition')
connect(shift.outputs[0],displace.inputs['Offset'])
connect(nodes.new('NodeGroupInput').outputs[0],displace.inputs['Geometry'])
connect(displace.outputs[0],nodes.new('NodeGroupOutput').inputs[0])
liquid.modifiers.new('Drain inside the cavity','NODES').node_group=group

if spec.get('clinical_finish'):
    # Cache topology changes with every FLIP sample. Compute a continuous normal
    # from its current connected neighbourhood after the native drainage motion.
    polish=bpy.data.node_groups.new('Saline shading across the moving meniscus','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        polish.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    node,link=polish.nodes.new,polish.links.new
    smooth=node('GeometryNodeSetShadeSmooth')
    link(node('NodeGroupInput').outputs['Geometry'],smooth.inputs['Geometry'])
    blur=node('GeometryNodeBlurAttribute')
    blur.data_type='FLOAT_VECTOR'
    blur.inputs['Iterations'].default_value=9
    link(node('GeometryNodeInputNormal').outputs[0],blur.inputs['Value'])
    field=node('GeometryNodeStoreNamedAttribute')
    field.data_type,field.domain='FLOAT_VECTOR','POINT'
    field.inputs['Name'].default_value='Meniscus shading normal'
    link(smooth.outputs[0],field.inputs['Geometry'])
    link(blur.outputs['Value'],field.inputs['Value'])
    link(field.outputs[0],node('NodeGroupOutput').inputs[0])
    liquid.modifiers.new('Continuous reflected saline surface','NODES').node_group=polish

# An oblique softbox illuminates the bottom independently of the wet rim.
lamp=bpy.data.lights.new('Socket operating light','AREA')
lamp.energy=.016
lamp.shape='DISK'
lamp.size=.0085
lamp.color=(1.,.94,.89)
fill=bpy.data.objects.new(lamp.name,lamp)
scene.collection.objects.link(fill)
fill.location=(.033,-.038,1.550)
focus=Vector((.030,-.035,1.525))
fill.rotation_euler=(focus-fill.location).to_track_quat('-Z','Y').to_euler()
cam=objects[spec['camera']]
cam.data.dof.use_dof=False

runpy.run_path(str(Path(__file__).with_name(spec.get('scene_base','archive_scene.py'))),run_name='__main__')

if spec['mode']=='audit':
    path=Path(spec['out'])/'geometry.json'
    result=json.loads(path.read_text())
    source=json.loads(Path(spec['audit']).read_text())['frames']
    level=[]
    exposure=[]
    for row in result['frames']:
        frame=source[row['original']-1]['source_frame']
        scene.frame_set(math.floor(frame),subframe=frame%1)
        if objects.get(proxy) or liquid.hide_render:
            raise ValueError('Missing simulated rinse or overlapping proxy')
        graph=bpy.context.evaluated_depsgraph_get()
        sim=liquid.evaluated_get(graph)
        verts=np.empty(len(sim.data.vertices)*3,dtype=np.float32)
        sim.data.vertices.foreach_get('co',verts)
        xyz=verts.reshape(-1,3)
        # Measure the upper surface in the central pool excluding the inlet column.
        central=xyz[(xyz[:,0]**2+xyz[:,1]**2<.30**2)&(xyz[:,2]<-.15)]
        if not len(central):
            raise ValueError('The registered rinse cache has no recessed liquid')
        high=float(np.quantile(central[:,2],.93))
        level.append(round((sim.matrix_world@Vector((0,0,high))).z*1000,3))
        corners=cam.data.view_frame(scene=scene)
        x0,x1=min(p.x for p in corners),max(p.x for p in corners)
        y0,y1=min(p.y for p in corners),max(p.y for p in corners)
        seen={'liquid':0,'bed':0}
        for sy in (.39,.46,.53,.60,.67):
            for sx in (.24,.34,.44,.54,.64,.74):
                ray=cam.matrix_world.to_quaternion()@Vector((x0+sx*(x1-x0),y1-sy*(y1-y0),corners[0].z)).normalized()
                origin=cam.matrix_world.translation.copy()
                for _ in range(32):
                    hit,p,_,_,ob,_=scene.ray_cast(graph,origin,ray,distance=.12)
                    if not hit: break
                    if ob.hide_render or not ob.visible_camera:
                        origin=p+ray*.000015
                        continue
                    if ob==liquid: seen['liquid']+=1
                    if ob==bed: seen['bed']+=1
                    break
        exposure.append(seen)
        row['can_reuse']=False
    if any(not r['liquid'] or not r['bed'] for r in exposure) or level[-1]>=level[0]:
        raise ValueError(('Rinse must show fluid, exposed wall and a receding level',exposure,level))
    result['irrigation']={'liquid':liquid.name,'bed':bed.name,'overlay_removed':True,
                          'surface_elevation_mm':level,'visible_samples':exposure}
    path.write_text(json.dumps(result,ensure_ascii=False))
