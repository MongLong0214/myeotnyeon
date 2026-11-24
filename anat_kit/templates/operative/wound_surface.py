"""Fit simulated marginal bleeding to the flap, and close the exposed socket floor."""
import json
import math
import random
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector, geometry

scene = bpy.context.scene
objects = bpy.data.objects


sys.path.insert(0, str(Path(__file__).resolve().parent))
from wound_film import fit_film


def continuous_floor(bed, points):
    count = 128
    edge = [points[2*count+i].co.copy() for i in range(count)]
    centre = sum((points[i].co for i in range(count)),Vector())/count
    centre.z -= .00022
    def surface(i,r):
        rim = edge[i]
        v = centre.lerp(rim,r)
        theta = i*math.tau/count
        v.z = centre.z+(rim.z-centre.z)*r**1.85
        v.z += .000095*math.sin(3*theta+.8)*r*r*(1-r)
        return v
    # Fit the two underlying rings to the underside of the lining. The third
    # ring remains the actual bony boundary all the way around the socket.
    backing = bed.shape_key_add(name='Support under the recessed alveolar lining',from_mix=False)
    for ring in (0,1):
        for i in range(count):
            j = ring*count+i
            r = (points[j].co.xy-centre.xy).length/(edge[i].xy-centre.xy).length
            backing.data[j].co.z += surface(i,r).z-.00014-points[j].co.z
    backing.value = 1.
    vertices = [centre]
    faces = []
    for row in range(1,19):
        for i in range(count):
            r = row/18
            v = surface(i,r)
            v.z += .000025*r**5
            vertices.append(v)
            a = 1+(row-1)*count+i
            b = 1+(row-1)*count+(i+1)%count
            faces.append((0,a,b) if row==1 else (a-count,a,b,b-count))
    return vertices,faces


def socket_floor(bed, conform=False):
    # Meet the actual undulating wall between its second and third rings.
    points = bed.data.shape_keys.key_blocks['Continuous buccal wall under elevator purchase'].data
    if conform:
        vertices,faces = continuous_floor(bed,points)
    else:
        edge = []
        for i in range(0, 128, 2):
            angle = i * math.tau / 128
            fraction = .32 + .18*math.sin(3*angle+.5) + .12*math.cos(2*angle) + .08*math.sin(7*angle)
            edge.append(points[128+i].co.lerp(points[256+i].co, fraction)*1000)
        centre = sum(edge, Vector()) / len(edge)
        coords = [Vector((p.x, p.y)) for p in edge]
        heights = [p.z-.14 for p in edge]
        rng = random.Random(308)
        for _ in range(520):
            x, y = rng.uniform(-1, 1), rng.uniform(-1, 1)
            radius = math.hypot(x, y)
            if radius >= .99:
                continue
            index = (math.atan2(y, x) % math.tau) * len(edge) / math.tau
            rim = edge[int(index)].lerp(edge[(int(index)+1) % len(edge)], index % 1)
            p = centre.lerp(rim, radius)
            height = centre.z-1 + .25*math.sin(3*p.x+1.7*p.y) + .1*math.cos(5.9*p.y-1.5*p.x)
            heights.append(height + (rim.z-.12-height)*radius**3)
            coords.append(Vector((p.x, p.y)))
        boundary = [(i, (i+1) % len(edge)) for i in range(len(edge))]
        xy, _, faces, indices, *_ = geometry.delaunay_2d_cdt(coords, boundary, [list(range(len(edge)))], 2, .00001)
        vertices = [(p.x/1000, p.y/1000, heights[ids[0]]/1000) for p, ids in zip(xy, indices)]
    mesh = bpy.data.meshes.new('Irregular posterior socket floor')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    floor = objects.new(mesh.name, mesh)
    scene.collection.objects.link(floor)
    floor.matrix_world = bed.matrix_world.copy()
    for face in mesh.polygons:
        face.use_smooth = True
    material = bpy.data.materials.new('Vascular lining deep in socket')
    material.use_nodes = True
    tree = material.node_tree
    node, link = tree.nodes.new, tree.links.new
    grain = node('ShaderNodeTexNoise')
    link(node('ShaderNodeTexCoord').outputs['Object'], grain.inputs['Vector'])
    grain.inputs['Scale'].default_value = 2550
    grain.inputs['Detail'].default_value = 4
    tint = node('ShaderNodeValToRGB')
    for e, (pos, col) in zip(tint.color_ramp.elements, ((.18, (.038,.003,.002,1)), (.84, (.34,.092,.041,1)))):
        e.position, e.color = pos, col
    tint.color_ramp.elements.new(.52).color = (.181,.03,.014,1)
    link(grain.outputs[0], tint.inputs[0])
    shader = tree.nodes['Principled BSDF']
    link(tint.outputs[0], shader.inputs['Base Color'])
    bump = node('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .0001
    bump.inputs['Strength'].default_value = .25
    link(grain.outputs[0], bump.inputs['Height'])
    link(bump.outputs[0], shader.inputs['Normal'])
    shader.inputs['Roughness'].default_value = .38
    shader.inputs['Coat Weight'].default_value = .12
    if conform:
        for stop,color in zip(tint.color_ramp.elements,((.038,.006,.004,1),(.115,.023,.015,1),(.225,.062,.035,1))):
            stop.color=color
        shader.inputs['Roughness'].default_value=.48
        shader.inputs['Specular IOR Level'].default_value=.28
        shader.inputs['Coat Weight'].default_value=.07
    mesh.materials.append(material)
    return floor


def light_rinse(bed, liquid):
    tree = bed.data.materials[0].node_tree
    node, link = tree.nodes.new, tree.links.new
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    mix = shader.inputs['Base Color'].links[0].from_node
    tint = mix.inputs[2].links[0].from_node
    for e, color in zip(tint.color_ramp.elements, ((.082,.011,.012,1),(.255,.07,.054,1),(.48,.226,.167,1))):
        e.color = color
    if spec.get('clinical_finish'):
        # A thin residual stain preserves the extracted socket's vascular pigment.
        mask = mix.inputs[0].links[0].from_socket
        amount = node('ShaderNodeMath')
        amount.operation = 'MULTIPLY'
        amount.inputs[1].default_value = .085
        link(mask,amount.inputs[0])
        link(amount.outputs[0],mix.inputs[0])
    grain = tint.inputs[0].links[0].from_node
    grain.inputs['Scale'].default_value = 2300
    bump = node('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .17
    bump.inputs['Distance'].default_value = .000072
    link(grain.outputs[0], bump.inputs['Height'])
    normal = node('ShaderNodeMix')
    normal.data_type = 'VECTOR'
    link(mix.inputs[0].links[0].from_socket, normal.inputs[0])
    link(shader.inputs['Normal'].links[0].from_socket, normal.inputs[4])
    link(bump.outputs[0], normal.inputs[5])
    for socket in ('Normal', 'Coat Normal'):
        link(normal.outputs[1], shader.inputs[socket])
    for pos, size, energy in (((.012,-.021,1.544),(.0018,.014),.055), ((.047,-.020,1.535),(.0015,.009),.022)):
        lamp = bpy.data.lights.new('Rinse strip reflection', 'AREA')
        lamp.energy, lamp.shape = energy, 'RECTANGLE'
        lamp.size, lamp.size_y = size
        lamp.diffuse_factor, lamp.spread = 0, 2.8
        ob = objects.new(lamp.name, lamp)
        scene.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (Vector((.030,-.035,1.530))-ob.location).to_track_quat('-Z','Y').to_euler()
    tree = liquid.data.materials[0].node_tree
    link, node = tree.links.new, tree.nodes.new
    surface = tree.nodes['Material Output'].inputs['Surface']
    original = surface.links[0].from_socket
    height = node('ShaderNodeSeparateXYZ')
    link(node('ShaderNodeTexCoord').outputs['Object'], height.inputs[0])
    jet = node('ShaderNodeMapRange')
    link(height.outputs['Z'], jet.inputs['Value'])
    jet.inputs['From Min'].default_value, jet.inputs['From Max'].default_value = -.38, -.10
    jet.inputs['To Max'].default_value = .048 if spec.get('clinical_finish') else .085
    wet = node('ShaderNodeBsdfPrincipled')
    for key, value in {'Base Color':(.68,.81,.86,1), 'Roughness':.055, 'Metallic':.15,
                       'Transmission Weight':.44, 'IOR':1.333}.items():
        wet.inputs[key].default_value = value
    if spec.get('clinical_finish'):
        wet.inputs['Roughness'].default_value=.16
    catch = node('ShaderNodeMixShader')
    link(jet.outputs['Result'], catch.inputs[0])
    link(original, catch.inputs[1])
    link(wet.outputs[0], catch.inputs[2])
    link(catch.outputs[0], surface)


spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
films = []
continuous_lingual = spec.get('clinical_finish') and spec.get('posterior_field') and (spec.get('exposed_socket') or spec['shot']=='irrigate')
for film in scene.objects:
    if film.name.startswith('FLIP margin •'):
        lingual = int(film.name.split()[-1]) >= 6
        target = objects['Lingual gingiva • wound margin' if lingual else 'Attached buccal flap • deforming wound lip']
        if continuous_lingual and lingual:
            target = objects['Alveolar bed, cortical rim and contiguous vestibule']
        elif spec.get('clinical_finish') and lingual:
            fit_film(film,target,thickness=.055)
        else:
            fit_film(film,target)
        films.append((film, target))
if len(films) != 9:
    raise ValueError('Expected nine registered wound-edge fluid caches')
floor = None
if spec['shot'] == 'irrigate' or spec.get('exposed_socket'):
    bed = objects['Alveolar bed, cortical rim and contiguous vestibule']
    if spec.get('clinical_finish'):
        from retrieval_margin import shape_open_margin
        shape_open_margin(bed)
    floor = socket_floor(bed,conform=spec.get('clinical_finish',False))
    if spec['shot']=='irrigate':
        light_rinse(bed, objects['FLIP socket • 1'])
    else:
        from root_delivery import light_socket
        light_socket(floor, bed, objects['FLIP socket • 1'])
        if spec.get('clinical_finish'):
            from root_delivery import spread_socket_pool
            spread_socket_pool(objects['FLIP socket • 1'],floor)
if continuous_lingual:
    from retromolar_fold import fit_fold,coat_released_margin
    fit_fold(bed)
    coat_released_margin(bed,films)
runpy.run_path(str(Path(__file__).with_name(spec['wound_base'])), run_name='__main__')

if spec['mode'] == 'audit':
    path = Path(spec['out'])/'geometry.json'
    data = json.loads(path.read_text())
    source = json.loads(Path(spec['audit']).read_text())['frames']
    max_gap = 0.
    checked = 0
    for row in data['frames']:
        frame = source[row['original']-1]['source_frame']
        scene.frame_set(math.floor(frame), subframe=frame%1)
        graph = bpy.context.evaluated_depsgraph_get()
        for film, target in films:
            if film.hide_render:
                continue
            sim = film.evaluated_get(graph)
            tissue = target.evaluated_get(graph)
            verts = sim.data.vertices
            for i in range(0, len(verts), max(1,len(verts)//32)):
                point = sim.matrix_world @ verts[i].co
                hit, near, _, _ = tissue.closest_point_on_mesh(tissue.matrix_world.inverted() @ point)
                if not hit:
                    raise ValueError('Missing simulated-blood contact surface')
                max_gap = max(max_gap, (point-tissue.matrix_world@near).length*1000)
                checked += 1
        row['can_reuse'] = False
    if not checked or max_gap > .35:
        raise ValueError(('Marginal bleeding is detached from the tissue', checked, max_gap))
    data['wound_margin'] = dict(sampled_vertices=checked, maximum_distance_mm=round(max_gap,6),
                                films=len(films), socket_floor=floor.name if floor else None)
    path.write_text(json.dumps(data, ensure_ascii=False))
