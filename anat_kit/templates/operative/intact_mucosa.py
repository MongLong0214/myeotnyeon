"""Join the native gingival surfaces until the working scalpel parts their margins."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np


def smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)


spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
scene = bpy.context.scene
objects = bpy.data.objects
flap = objects['Attached buccal flap • deforming wound lip']
bank = objects['Lingual gingiva • wound margin']
scalpel = objects['No. 15 blade']
sources = (flap, bank)
across, along = 33, 89
count = across*along
if any(len(ob.data.vertices) != count or ob.matrix_world != flap.matrix_world for ob in sources):
    raise ValueError('The two registered wound surfaces must share a local coordinate frame')

# Use both animated tissue cages, including the needle compression. The final
# mesh supplies one subdivision surface before the blade reaches each point.
for ob in sources:
    for mod in ob.modifiers:
        mod.show_render = mod.show_viewport = False
# Sample the same registered cuff that the underlying section scene applies.
# Its original surfaces remain the reference for the molar-support checks.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gingival_collar import expose_neighbour
collar_name = 'Lingual cuff registered to the adjacent crown'
expose_neighbour()
temporary_cuffs = [ob for ob in scene.objects if ob.type=='MESH' and ob.data.shape_keys
                   and ob.data.shape_keys.key_blocks.get(collar_name)]
inverse = flap.matrix_world.inverted()
source = json.loads(Path(spec['audit']).read_text())['frames']
indices = sorted(spec['frames'])
is_incision = spec['shot'] == 'incise_wisdom'
weights = np.maximum(0, 1-np.arange(across)/5.)[:,None,None]**2
coordinates = []
continuity = []
for f in indices:
    clock = source[spec['start']+f-1]['source_frame']
    scene.frame_set(math.floor(clock), subframe=clock%1)
    graph = bpy.context.evaluated_depsgraph_get()
    sides = []
    for ob in sources:
        cage = ob.evaluated_get(graph).data
        xyz = np.empty(count*3, dtype=np.float32)
        cage.vertices.foreach_get('co', xyz)
        sides.append(xyz.reshape(across, along, 3))
    centre = (sides[0][4]+sides[1][4])*.5
    keep_closed = np.ones((along,1))
    if is_incision:
        y = centre[:,1]
        tip_y = (inverse @ scalpel.matrix_world.translation).y
        reached = smooth((tip_y-y)/.00085) * smooth((y+.0440)/.00065)
        keep_closed[:,0] -= reached
    for side in sides:
        side += weights * (centre-side[0]).copy()[None,:,:] * keep_closed
    separation = np.linalg.norm(sides[0][0]-sides[1][0], axis=1)*1000
    closed = keep_closed[:,0]>=.99999
    opened = keep_closed[:,0]<.01
    continuity.append(dict(f=f, uncut_samples=int(closed.sum()),
                           maximum_uncut_gap_mm=round(float(separation[closed].max(initial=0)), 6),
                           released_samples=int(opened.sum()),
                           maximum_released_gap_mm=round(float(separation[opened].max(initial=0)), 5)))
    coordinates.append((clock,np.concatenate(sides).reshape(-1,3)))
for ob in temporary_cuffs:
    ob.shape_key_remove(ob.data.shape_keys.key_blocks[collar_name])
if not coordinates:
    raise ValueError('No native tissue samples requested')

mesh = bpy.data.meshes.new('Gingiva with a continuous pre-incision surface')
faces = [tuple(v+index*count for v in face.vertices)
         for index, ob in enumerate(sources) for face in ob.data.polygons]
mesh.from_pydata(coordinates[0][1].tolist(), [], faces)
mesh.update()
for name in (layer.name for layer in flap.data.uv_layers):
    layer = mesh.uv_layers.new(name=name)
    uv = []
    for ob in sources:
        original = ob.data.uv_layers[name]
        values = np.empty(len(original.data)*2, dtype=np.float32)
        original.data.foreach_get('uv', values)
        uv.append(values)
    layer.data.foreach_set('uv', np.concatenate(uv))
mesh.materials.append(flap.data.materials[0])
mesh.materials.append(flap.data.materials[1])
for face in mesh.polygons:
    face.use_smooth = True
surface = objects.new(mesh.name, mesh)
scene.collection.objects.link(surface)
surface.matrix_world = flap.matrix_world.copy()
surface.shape_key_add(name='Intact tissue')
for index,(clock,xyz) in enumerate(coordinates[1:], start=1):
    key = surface.shape_key_add(name=f'Procedure pose {indices[index]}')
    key.data.foreach_set('co', xyz.ravel())
    key.value = 0
    key.keyframe_insert('value',frame=coordinates[index-1][0])
    key.value = 1
    key.keyframe_insert('value',frame=clock)
    if index+1<len(coordinates):
        key.value = 0
        key.keyframe_insert('value',frame=coordinates[index+1][0])
weld = surface.modifiers.new('Continuous at the uncut margin', 'WELD')
weld.merge_threshold = .000010
shell = surface.modifiers.new('Mucoperiosteal thickness', 'SOLIDIFY')
shell.thickness, shell.offset = .00089, -1
shell.material_offset = shell.material_offset_rim = 1
sub = surface.modifiers.new('Smooth mucosal surface', 'SUBSURF')
sub.levels = sub.render_levels = 1
for ob in (*sources, objects['Continuous epithelium ahead of scalpel']):
    for ray in ('camera','shadow','glossy','diffuse','transmission','volume_scatter'):
        setattr(ob,'visible_'+ray, False)
runpy.run_path(str(Path(__file__).with_name(spec.get('mucosa_base','section_detail.py'))), run_name='__main__')

if spec['mode']=='audit':
    if any(row['uncut_samples']==0 or row['maximum_uncut_gap_mm']>.002 for row in continuity):
        raise ValueError('The uncut tissue must be continuous ahead of the instrument')
    if is_incision and max(row['maximum_released_gap_mm'] for row in continuity)<.25:
        raise ValueError('No opening follows the moving scalpel')
    path = Path(spec['out'])/'geometry.json'
    data = json.loads(path.read_text())
    data['mucosal_continuity'] = dict(surface=surface.name, poses=continuity)
    path.write_text(json.dumps(data, ensure_ascii=False))
