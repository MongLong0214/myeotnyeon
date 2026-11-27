"""Build the Body Inside asset library and its fixed look-dev renders.

    blender -b --factory-startup -P build.py -- OUT [--lookdev] [--only id,id]

OUT receives body_inside_library.blend (every asset marked for the asset browser),
build.json (hash, measured bounds per asset) and lookdev/<asset>/vN.png. The repository
tracks text only, so OUT lives under the shared work folder.
"""
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'look'))
import instruments
import shading

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = Path(argv[0]).resolve()
ONLY = set(argv[argv.index('--only') + 1].split(',')) if '--only' in argv else None
CAT = json.loads((HERE / 'catalog.json').read_text())
WORK = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))
CHECKER = [(115, 82, 68), (194, 150, 130), (98, 122, 157), (87, 108, 67), (133, 128, 177), (103, 189, 170),
           (214, 126, 44), (80, 91, 166), (193, 90, 99), (94, 60, 108), (157, 188, 64), (224, 163, 46),
           (56, 61, 150), (70, 148, 73), (175, 54, 60), (231, 199, 31), (187, 86, 149), (8, 133, 161),
           (243, 243, 242), (200, 200, 200), (160, 160, 160), (122, 122, 121), (85, 85, 85), (52, 52, 52)]


def principled(name, **values):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes['Principled BSDF']
    for key, value in values.items():
        shader.inputs[key].default_value = value
    return mat, shader


def steel(name, color, rough, streak):
    """Machined steel: roughness streaks along the stock and fine scratches across it."""
    mat, shader = principled(name, **{'Base Color': (*color, 1), 'Metallic': 1., 'Roughness': rough, 'Anisotropic': .45})
    tree = mat.node_tree
    coords = tree.nodes.new('ShaderNodeTexCoord')
    mapping = tree.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = streak
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 3.
    noise.inputs['Detail'].default_value = 8.
    ramp = tree.nodes.new('ShaderNodeMapRange')
    ramp.inputs['To Min'].default_value, ramp.inputs['To Max'].default_value = rough * .65, rough * 1.5
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .06
    bump.inputs['Distance'].default_value = .02
    tree.links.new(coords.outputs['Object'], mapping.inputs['Vector'])
    tree.links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
    tree.links.new(noise.outputs['Fac'], ramp.inputs['Value'])
    tree.links.new(ramp.outputs['Result'], shader.inputs['Roughness'])
    tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    return mat


def diffusion_mm(optics):
    """Diffusion length per band from absorption and reduced scattering in 1/cm."""
    return tuple(10 / math.sqrt(3 * optics[band]['mua'] * (optics[band]['mua'] + optics[band]['musp']))
                 for band in ('red', 'green', 'blue'))


def tissue(name, color, optics, weight, rough, coat=0.):
    radius = diffusion_mm(optics)
    mat, shader = principled(name, **{'Base Color': (*color, 1), 'Roughness': rough, 'Subsurface Weight': weight,
                                      'Subsurface Radius': radius, 'Subsurface Scale': 1., 'Coat Weight': coat, 'Coat Roughness': .08})
    mat['diffusion_mm'] = radius
    return mat


def materials():
    assets = CAT['assets']
    return dict(steel=steel('Library satin steel', (.60, .61, .62), .26, (1.5, 1.5, 60)),
                ground=steel('Library ground edge', (.74, .75, .76), .14, (40, 40, 1.5)),
                grit=steel('Library diamond grit', (.50, .49, .46), .62, (30, 30, 30)),
                gingiva=tissue('Library gingiva', (.78, .36, .35), assets['tissue_gingiva']['optics_cm'], .36, .32, .5),
                dentin=tissue('Library dentin', (.86, .74, .52), assets['tissue_dentin']['optics_cm'], .4, .45),
                enamel=tissue('Library enamel', (.93, .90, .82), assets['tissue_dentin']['optics_cm'], .2, .12, .3),
                blood=principled('Library fresh blood', **{'Base Color': (.25, .005, .008, 1), 'Roughness': .05, 'Subsurface Weight': .6,
                                                           'Subsurface Radius': (.9, .12, .06), 'Coat Weight': 1.})[0])


def tooth(spec, mats):
    bpy.ops.import_scene.gltf(filepath=str(WORK / spec['source_file']))
    parts = [o for o in bpy.context.selected_objects if o.type == 'MESH']
    span = max((o.matrix_world @ Vector(c)).length for o in parts for c in o.bound_box) * 2
    out = []
    for obj in parts:
        key = obj.name.split('.')[0].lower()
        obj.data.materials.clear()
        obj.data.materials.append(mats.get(key, mats['blood']))
        obj.name = 'G30 ' + key
        out.append(obj)
    # The GLB is normalised upstream; its absolute size is not carried by the file.
    lo, hi = bounds(out)
    scale = Matrix.Scale(spec['nominal_length_mm'] / max(hi - lo), 4)
    for obj in out:
        obj.matrix_world = scale @ obj.matrix_world
    bpy.context.view_layer.update()
    return out


def bounds(objects):
    pts = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    lo = Vector(map(min, zip(*pts)))
    hi = Vector(map(max, zip(*pts)))
    return lo, hi


def lamp(name, pos, watts, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.size, data.color = watts, size, color
    obj = bpy.data.objects.new(name, data)
    obj.location = pos
    obj.rotation_euler = (-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(obj)
    return obj


DRAPES = ((.10, .34, .42), (.12, .40, .22), (.16, .30, .55), (.62, .64, .62), (.06, .25, .30), (.50, .56, .50), (.20, .42, .48), (.70, .66, .58))


def lookdev(built):
    """Each asset from eight views under the kit look: hard key, woven drape, worn steel, deep focus."""
    sc = bpy.context.scene
    spec = CAT['lookdev']
    look = shading.recipe()
    shading.engine(look, spec['size'])
    bpy.ops.mesh.primitive_grid_add(size=4000, x_subdivisions=160, y_subdivisions=160)
    table = bpy.context.object
    table.name = 'Look-dev drape'
    for v in table.data.vertices:     # soft folds so that the cloth is not a mathematical plane
        v.co.z = -1.5 + 1.4 * math.sin(v.co.x * .021 + 1.3) * math.cos(v.co.y * .017) + .6 * math.sin(v.co.x * .09 + v.co.y * .05)
    for poly in table.data.polygons:
        poly.use_smooth = True
    cloths = [shading.cloth(look, c, f'Look-dev drape {i}') for i, c in enumerate(DRAPES)]
    table.data.materials.append(cloths[0])
    for mat in bpy.data.materials:
        if mat.name.startswith('Library') and any(k in mat.name for k in ('steel', 'edge', 'grit')):
            shading.worn_steel(look, mat)
    pivot = bpy.data.objects.new('Light pivot', None)
    sc.collection.objects.link(pivot)
    for lamp_ in shading.rig(look, 0, up='Z'):
        lamp_.parent = pivot
    camera = bpy.data.cameras.new('Look-dev')
    cam = bpy.data.objects.new('Look-dev', camera)
    sc.collection.objects.link(cam)
    sc.camera = cam
    camera.lens, camera.clip_start, camera.clip_end = look['camera']['lens'], 1, 5000
    camera.dof.use_dof, camera.dof.aperture_fstop = bool(look['camera']['dof']), look['camera']['fstop']
    everything = [o for group in built.values() for o in group]
    for name, group in built.items():
        for obj in everything:
            obj.hide_render = obj not in group
        # Lay the instrument on the drape: thickness up, long axis across the frame.
        saved = [o.matrix_world.copy() for o in group]
        turn = Matrix.Rotation(math.radians(90), 4, 'X') if CAT['assets'][name]['kind'] == 'instrument' else Matrix.Identity(4)
        for obj, base in zip(group, saved):
            obj.matrix_world = turn @ base
        bpy.context.view_layer.update()
        lo, hi = bounds(group)
        for obj in group:
            obj.matrix_world = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z + .02)) @ obj.matrix_world
        bpy.context.view_layer.update()
        size = (hi - lo).length
        folder = OUT / 'lookdev' / name
        folder.mkdir(parents=True, exist_ok=True)
        for view in range(spec['views']):
            azimuth = math.radians(20 + view * 360 / spec['views'])
            table.data.materials[0] = cloths[view % len(cloths)]
            pivot.rotation_euler = (0, 0, math.radians(35 + view * 97))
            elevation = math.radians((62, 78, 50, 70)[view % 4])
            # Alternate the whole instrument with a close view of its working end.
            close = view % 2 == 1
            focus = Vector((0, 0, (hi.z - lo.z) / 2))
            if close and CAT['assets'][name]['kind'] == 'instrument':
                tips = [o.matrix_world.translation for o in group]
                focus = sum(tips, Vector()) / len(tips)
            print('LOOK', name, view, [round(v, 1) for v in focus], [round(v, 1) for v in lo], [round(v, 1) for v in hi])
            reach = size * (.42 if close else 1.25) / (2 * math.tan(camera.angle / 2))
            cam.location = focus + Vector((math.cos(azimuth) * math.cos(elevation), math.sin(azimuth) * math.cos(elevation), math.sin(elevation))) * reach
            cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
            camera.dof.focus_distance = reach
            sc.render.filepath = str(folder / f'v{view}.png')
            bpy.ops.render.render(write_still=True)
        for obj, base in zip(group, saved):
            obj.matrix_world = base
    for obj in everything:
        obj.hide_render = True
    for i, rgb in enumerate(CHECKER):
        bpy.ops.mesh.primitive_plane_add(size=38, location=((i % 6 - 2.5) * 42, (1.5 - i // 6) * 42, .5))
        chip, _ = principled(f'chip {i}', **{'Base Color': (*[(c / 255) ** 2.2 for c in rgb], 1), 'Roughness': .9})
        bpy.context.object.data.materials.append(chip)
    cam.location, cam.rotation_euler = (0, 0, 900), (0, 0, 0)
    sc.render.filepath = str(OUT / 'lookdev/calibration.png')
    bpy.ops.render.render(write_still=True)


for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
bpy.context.scene.unit_settings.scale_length = .001
mats = materials()
built = {}
for name, spec in CAT['assets'].items():
    if spec['status'] == 'missing' or (ONLY and name not in ONLY) or spec['kind'] == 'material':
        continue
    made = tooth(spec, mats) if name == 'tooth_g30' else instruments.BUILDERS[name](spec['dims'], mats)
    built[name] = made if isinstance(made, list) else [made]
report = {}
for name, group in built.items():
    lo, hi = bounds(group)
    for obj in group:
        obj.asset_mark()
        obj.asset_data.description = CAT['assets'][name]['provenance'][:240]
        obj['library_asset'], obj['library_version'] = name, CAT['version']
    report[name] = dict(objects=[o.name for o in group], vertices=sum(len(o.data.vertices) for o in group),
                        size_mm=[round(v, 3) for v in (hi - lo)])
for mat in mats.values():
    mat.asset_mark()
    mat.use_fake_user = True
OUT.mkdir(parents=True, exist_ok=True)
blend = OUT / 'body_inside_library.blend'
if not ONLY:
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
    (OUT / 'blender_assets.cats.txt').write_text('# Body Inside asset library\nVERSION 1\n')
    report['_blend_sha256'] = hashlib.sha256(blend.read_bytes()).hexdigest()
report['_version'] = CAT['version']
report['_diffusion_mm'] = {k: [round(v, 3) for v in mats[k]['diffusion_mm']] for k in ('gingiva', 'dentin')}
(OUT / 'build.json').write_text(json.dumps(report, indent=1) + '\n')
if '--lookdev' in argv:
    lookdev(built)
