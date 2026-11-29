"""Inside Blender: render the frames of a smoke job at 270 x 480 on a transparent film. Run by warehouse.smoke_render.

    Blender -b --factory-startup -P smoke.py -- JOB.json
JOB = {out, res, spp, lo, hi, view, frames: [[{file: npz with v and f, tissue, image?}, ...], ...]}. CPU only, so it never takes the GPU from a production render.
"""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

JOB = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text())
COLOURS = dict(bone=(.82, .76, .62), cartilage=(.72, .80, .86), tooth=(.90, .88, .80), artery=(.70, .10, .09), vein=(.16, .22, .55), nerve=(.88, .78, .30),
               muscle=(.55, .16, .13), valve=(.86, .70, .62), organ=(.74, .36, .33), deposit=(.96, .96, .92), fluid=(.80, .72, .20), instrument=(.60, .62, .66))
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = JOB.get('spp', 16); S.cycles.use_denoising = True
S.render.resolution_x, S.render.resolution_y = JOB['res']; S.render.resolution_percentage = 100
S.render.film_transparent = True; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
S.render.threads_mode = 'FIXED'; S.render.threads = 4
world = bpy.data.worlds.new('w'); S.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (.5, .5, .55, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .35

lo, hi, d = Vector(JOB['lo']), Vector(JOB['hi']), Vector(JOB['view']).normalized()
centre = (lo + hi) / 2
camera = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); S.collection.objects.link(camera); S.camera = camera
camera.data.type = 'ORTHO'; camera.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
bpy.context.view_layer.update()
right, up = camera.matrix_world.to_3x3() @ Vector((1, 0, 0)), camera.matrix_world.to_3x3() @ Vector((0, 1, 0))
corners = [Vector((x, y, z)) - centre for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
wide, tall = max(abs(c @ right) for c in corners) * 2, max(abs(c @ up) for c in corners) * 2
camera.data.ortho_scale = 1.3 * max(tall, wide * JOB['res'][1] / JOB['res'][0])
reach = (hi - lo).length + 50
camera.location = centre - d * reach; camera.data.clip_end = 4 * reach
for name, offset, energy in (('key', -d + .6 * right + .8 * up, 4.0), ('fill', -d - .8 * right + .1 * up, 1.2)):
    light = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN')); S.collection.objects.link(light)
    light.data.energy = energy; light.data.angle = .3; light.rotation_euler = (-offset).to_track_quat('-Z', 'Y').to_euler()


def material(entry):
    name = entry.get('image') or entry['tissue']
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    made = bpy.data.materials.new(name); made.use_nodes = True
    shader = made.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (*COLOURS.get(entry['tissue'], COLOURS['organ']), 1); shader.inputs['Roughness'].default_value = .45
    if entry.get('image'):
        picture = made.node_tree.nodes.new('ShaderNodeTexImage'); picture.image = bpy.data.images.load(entry['image']); picture.projection = 'BOX'
        coords = made.node_tree.nodes.new('ShaderNodeTexCoord'); scale = made.node_tree.nodes.new('ShaderNodeMapping'); scale.inputs['Scale'].default_value = (.03, .03, .03)
        made.node_tree.links.new(coords.outputs['Object'], scale.inputs['Vector']); made.node_tree.links.new(scale.outputs['Vector'], picture.inputs['Vector'])
        made.node_tree.links.new(picture.outputs['Color'], shader.inputs['Base Color'])
    return made


for number, frame in enumerate(JOB['frames']):
    for old in [o for o in S.objects if o.type == 'MESH']:
        bpy.data.meshes.remove(old.data)
    for index, entry in enumerate(frame):
        data = np.load(entry['file'])
        mesh = bpy.data.meshes.new(f'm{index}'); mesh.from_pydata(data['v'].tolist(), [], data['f'].tolist()); mesh.update()
        mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons)); mesh.materials.append(material(entry))
        S.collection.objects.link(bpy.data.objects.new(f'o{index}', mesh))
    S.render.filepath = str(Path(JOB['out']) / f'{number:04d}.png')
    bpy.ops.render.render(write_still=True)
    print('SMOKE', number, flush=True)
