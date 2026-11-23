"""Show the posterior mandibular landmark on the isolated G21 CT surface."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

here = Path(__file__).resolve().parent
args = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
out = Path(args['out'])
info = json.loads((here/'library.json').read_text())['ct_mandible']
mesh_file = here/info['mesh']
if hashlib.sha256(mesh_file.read_bytes()).hexdigest() != info['mesh_sha256']:
    raise ValueError('CT mandible derivative changed')
scene = bpy.data.scenes.new('Posterior mandibular landmark')
bpy.context.window.scene = scene


def material(name, color, roughness, pore_scale=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color,1)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Subsurface Weight'].default_value=.07
    shader.inputs['Subsurface Scale'].default_value=.0007
    if pore_scale:
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = pore_scale
        tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['Object'],noise.inputs['Vector'])
        tint=tree.nodes.new('ShaderNodeValToRGB')
        for element,level in zip(tint.color_ramp.elements,(.62,1.17)):
            element.color=(*(v*level for v in color),1)
        tree.links.new(noise.outputs['Fac'],tint.inputs[0])
        tree.links.new(tint.outputs[0],shader.inputs['Base Color'])
        bump = tree.nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value = .00016
        bump.inputs['Strength'].default_value = .25
        tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs[0],shader.inputs['Normal'])
    return mat


with np.load(mesh_file, allow_pickle=False) as mesh:
    points = (mesh['vertices']+[0,89,72])*.001
    data = bpy.data.meshes.new('G21 registered segmentation')
    data.from_pydata(points.tolist(), [], mesh['faces'].tolist())
    data.update()
jaw = bpy.data.objects.new('Mandible • Abdi CT v2', data)
scene.collection.objects.link(jaw)
data.materials.append(material('External cortical surface',(.52,.35,.21),.52,3850))
for face in data.polygons:
    face.use_smooth = True

# Locate the near cortical surface at the registered posterior molar region.
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update()
surface=BVHTree.FromObject(jaw,bpy.context.evaluated_depsgraph_get())
anchor,_,_,_=surface.ray_cast(Vector((.09,-.039,1.532)),Vector((-1,0,0)))
if anchor is None:
    raise ValueError('The posterior CT landmark is outside the mandible')
focus=Vector((.005,-.041,1.535))

scene.world = bpy.data.worlds.new('Dark operative backdrop')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.033,.018,.024,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value = .45
for name,offset,power,size,color in (
    ('Softbox',(.082,-.055,.115),.90,.084,(1.,.86,.72)),
    ('Reflector',(.030,.085,.065),.24,.10,(.78,.88,1.)),
    ('Rim',(-.061,.069,.096),1.05,.073,(1.,.77,.62))):
    lamp = bpy.data.lights.new(name,'AREA')
    lamp.energy, lamp.shape, lamp.size, lamp.color = power,'DISK',size,color
    light = bpy.data.objects.new(name,lamp)
    scene.collection.objects.link(light)
    light.location = focus+Vector(offset)
    light.rotation_euler = (-Vector(offset)).to_track_quat('-Z','Y').to_euler()
lens = bpy.data.cameras.new('Section lens')
cam = bpy.data.objects.new('Lateral CT camera',lens)
scene.collection.objects.link(cam)
scene.camera = cam
lens.type = 'ORTHO'
lens.clip_start = .0001
scene.render.engine = 'CYCLES'
scene.cycles.samples = 10
scene.cycles.use_denoising = True
scene.cycles.device = 'CPU'
scene.render.use_persistent_data = True
scene.render.resolution_x,scene.render.resolution_y = 360,640
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
rows = []
for f in args['frames']:
    phase = f/38
    ease = phase*phase*(3-2*phase)
    pivot = focus.lerp(anchor,.12+.43*ease)
    offset = Vector((.145+.033*ease,-.120+.058*ease,.084))
    cam.location = pivot+offset
    cam.rotation_euler = (-offset).to_track_quat('-Z','Y').to_euler()
    lens.ortho_scale = .205-.060*ease
    bpy.context.view_layer.update()
    if args['mode']=='render':
        scene.render.filepath = str(out/f'{f:04}.partial.png')
        bpy.ops.render.render(write_still=True,scene=scene.name)
        Path(scene.render.filepath).replace(out/f'{f:04}.png')
        continue
    corners = lens.view_frame(scene=scene)
    left,right = min(v.x for v in corners),max(v.x for v in corners)
    bottom,top = min(v.y for v in corners),max(v.y for v in corners)
    direction = cam.matrix_world.to_quaternion() @ Vector((0,0,-1))
    visible = {}
    for iy in range(36):
        for ix in range(24):
            u,v = (ix+.5)/24,(iy+.5)/36
            origin = cam.matrix_world @ Vector((left+u*(right-left),top-v*(top-bottom),0))
            hit,_,_,_,obj,_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(),origin,direction,distance=.45)
            if hit:
                visible[obj.name]=visible.get(obj.name,0)+1
    if visible.get(jaw.name,0)<30:
        raise ValueError(f'CT jaw obscured at {f}')
    hit,point,_,_,obj,_=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),anchor-direction*.30,direction,distance=.32)
    if not hit or obj!=jaw or (point-anchor).length>.00008:
        raise ValueError(f'Posterior mandibular landmark is occluded at {f}')
    projected=world_to_camera_view(scene,cam,anchor)
    marker=dict(label='아래턱뼈',side='left',x=round(projected.x*540,2),y=round((1-projected.y)*960,2))
    if f==19:
        scene.render.filepath=str(out/'0019.png')
        bpy.ops.render.render(write_still=True,scene=scene.name)
    rows.append(dict(f=f,original=args['start'],can_reuse=False,depths=[],gaps=[],tissue_gap=None,
                     leader=marker,visible_samples=visible))
if args['mode']=='audit':
    (out/'geometry.json').write_text(json.dumps(dict(frames=rows,ct_mandible=info['mesh_sha256'],
        excluded=['Mandible','GumLayer','RimOut','RimRam','M2Septum','CanalPlug'],
        visible_meshes=[obj.name for obj in scene.objects if obj.type=='MESH']),ensure_ascii=False))
