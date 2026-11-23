"""Register the intact enamel and cementum to the surfaces of the retrieved pieces."""
import json
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from root_surface import finish_roots
from wound_fold import finish_fold

spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
if spec.get('catalog_shot',spec['shot']) in ('fracture','section','separate','elevate','divide_roots'):
    finish_fold()
objects = bpy.data.objects
scene = bpy.context.scene
scene.frame_set(471)  # Last seated pose before elevator separation.
whole, crown, root = (objects[n] for n in ('ThirdMolar','Crown','Root'))
finish_roots()
skin = whole.data.materials[0].copy()
skin.name = 'Registered crown enamel'
cusp = skin.copy()
cusp.name = 'Registered cusp enamel on retrieved crown'
cementum = whole.data.materials[1].copy()
cementum.name = 'Registered external root tissue'
for material in (skin, cusp, cementum):
    tree = material.node_tree
    for node in list(tree.nodes):
        if node.type != 'TEX_COORD' or node.object is not None:
            continue
        for name, attribute in [('Object','Molar rest coordinate'),('Generated','Molar rest bounds')]:
            links = list(node.outputs[name].links)
            if links:
                reference = tree.nodes.new('ShaderNodeAttribute')
                reference.attribute_name = attribute
                for link in links:
                    tree.links.new(reference.outputs['Vector'], link.to_socket)


def rest_points(obj, matrix):
    xyz = np.empty(len(obj.data.vertices)*3, np.float32)
    obj.data.vertices.foreach_get('co', xyz)
    transform = np.asarray(matrix)
    return xyz.reshape(-1,3)@transform[:3,:3].T+transform[:3,3]


def face_centres(obj, matrix):
    xyz = np.empty(len(obj.data.polygons)*3, np.float32)
    obj.data.polygons.foreach_get('center', xyz)
    transform = np.asarray(matrix)
    return xyz.reshape(-1,3)@transform[:3,:3].T+transform[:3,3]


def slots(obj):
    indices = np.empty(len(obj.data.polygons), np.int32)
    obj.data.polygons.foreach_get('material_index', indices)
    return indices


if spec.get('clinical_finish'):
    from occlusal_enamel import align_retrieved_roots,resolve_fissures
    if spec['catalog_shot']=='specimen':
        align_retrieved_roots()
    for enamel in (skin,cusp):
        resolve_fissures(enamel)

origin = whole.matrix_world.translation
all_points = rest_points(whole,whole.matrix_world)
low, high = all_points.min(axis=0), all_points.max(axis=0)
# Use the occlusal side of the actual cusped fragment, away from its fracture
# plane. The tapering root may face the camera while the tooth is still intact.
crown_y = face_centres(crown,crown.matrix_world)[:,1]
limit = np.quantile(crown_y[slots(crown)==0], .55)
vertices, faces, tissues = [], [], []
for obj in (crown, root):
    offset = len(vertices)
    vertices.extend(rest_points(obj,obj.matrix_world).tolist())
    centres = face_centres(obj,obj.matrix_world)
    for face in obj.data.polygons:
        if face.material_index>1:
            continue
        faces.append(tuple(offset+i for i in face.vertices))
        is_cusp = obj==crown and centres[face.index,1]<=limit
        tissues.append(1 if face.material_index==1 else (3 if is_cusp else 0))
reference = BVHTree.FromPolygons(vertices,faces)
members = ('ThirdMolar','Crown','Root','Filler','Superior root segment','Inferior root segment',
           'Retrieved crown','Retrieved superior root segment','Retrieved inferior root segment')
for name in members:
    obj = objects[name]
    equivalent = name.removeprefix('Retrieved ').capitalize() if name.startswith('Retrieved ') else name
    matrix = objects[equivalent].matrix_world
    points = rest_points(obj,matrix)
    for attr_name,values in [('Molar rest coordinate',points-np.asarray(origin)),('Molar rest bounds',(points-low)/(high-low))]:
        attr = obj.data.attributes.new(attr_name, 'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector', values.astype(np.float32).ravel())
    obj.data.materials[0] = skin
    obj.data.materials[1] = cementum
    cusp_slot = len(obj.data.materials)
    obj.data.materials.append(cusp)
    material_indices = slots(obj)
    centres = face_centres(obj,matrix)
    if obj==whole:
        material_indices = np.array([tissues[reference.find_nearest(Vector(p))[2]] for p in centres],np.int32)
        material_indices[material_indices==3] = cusp_slot
    elif equivalent=='Crown':
        material_indices[(material_indices==0)&(centres[:,1]<=limit)] = cusp_slot
    obj.data.polygons.foreach_set('material_index',material_indices)
    obj.data.update()
whole_tissues = slots(whole)
seen = {whole.data.materials[i].name:int((whole_tissues==i).sum()) for i in np.unique(whole_tissues)}
if len(seen)!=3:
    raise ValueError(('The intact molar must carry its registered cusp, enamel and root', seen))
runpy.run_path(str(HERE/'section_channel.py'),run_name='__main__')
if spec['mode']=='audit':
    path = Path(spec['out'])/'geometry.json'
    data = json.loads(path.read_text())
    data['molar_surfaces'] = dict(intact_faces=seen, cusp_source=crown.name, rest_cutoff_y_mm=round(float(limit*1000),5))
    path.write_text(json.dumps(data,ensure_ascii=False))
