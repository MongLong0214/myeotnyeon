"""Expose the surgical socket through the surrounding intact gingival atlas."""
import json
import math
from collections import Counter
from pathlib import Path
import runpy
import sys

import bmesh
import bpy
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from field_visibility import first_hit


def open_atlas():
    gum = bpy.data.objects['Lower gingiva BP3D']
    bounds = ((.031,.0398),(-.050,-.038),(1.524,1.5385))
    mesh = bmesh.new()
    mesh.from_mesh(gum.data)
    removed = []
    for face in mesh.faces:
        points = [gum.matrix_world @ v.co for v in face.verts]
        if all(min(p[i] for p in points)<=hi and max(p[i] for p in points)>=lo
               for i,(lo,hi) in enumerate(bounds)):
            removed.append(face)
    count = len(removed)
    bmesh.ops.delete(mesh,geom=removed,context='FACES')
    mesh.to_mesh(gum.data)
    mesh.free()
    gum.data.update()
    return count


def roll_wound_margin():
    bank = bpy.data.objects['Lingual gingiva • wound margin']
    key = bank.shape_key_add(name='Lingual margin in the open socket',from_mix=False)
    if len(key.data)!=33*89:
        raise ValueError('Unknown lingual gingival grid')
    local = bank.matrix_world.inverted().to_3x3()
    thickness = bank.vertex_groups.new(name='Taper at the exposed lingual edge')
    for i in range(33):
        u = i/32
        for j in range(89):
            s = j/88
            index = i*89+j
            middle = math.sin(math.pi*s)**1.25
            distal = math.exp(-((s-.32)/.18)**2)
            opening = (1-u)**2.4*middle
            key.data[index].co += local @ Vector((-(.0015+.0009*distal)*opening,
                                                  .00030*distal*opening,
                                                  -(.0013+.0010*distal)*opening))
            thickness.add([index],1-.65*middle*(1-u)**4,'REPLACE')
    solid = bank.modifiers['Full mucoperiosteal thickness']
    solid.vertex_group = thickness.name
    solid.thickness_vertex_group = 0.
    key.value = 1.


def drape_ligament():
    for j,obj in enumerate(sorted((o for o in bpy.context.scene.objects if
                                   o.name.startswith('Periodontal tuft ')),key=lambda o:o.name)):
        root = obj.parent
        spline = obj.data.splines[0]
        points = spline.bezier_points
        base = points[0].co.copy()
        found,_,normal,_ = root.closest_point_on_mesh(base)
        if not found:
            raise ValueError(('Missing native ligament attachment',obj.name))
        # The remnants follow the local root tangent at their existing insertion.
        turn = .78*math.sin(j*2.39996)
        length = .28+.22*(.5+.5*math.sin(j*1.618+1))
        for k,point in enumerate(list(points)[1:],1):
            t = k/(len(points)-1)
            offset = point.co-base
            tangent = offset-normal*offset.dot(normal)
            point.co = (base+length*(Quaternion(normal,turn*t)@tangent)
                        +normal*(.3*offset.dot(normal)+.000024*math.sin(math.pi*t)))
        obj.data.bevel_depth *= .74


def wet_cementum(scene,*unused):
    material = bpy.data.materials.get('Registered external root tissue')
    if not material or material.get('damp_surface'):
        return
    tree = material.node_tree
    shader = tree.nodes['Principled BSDF']
    location = tree.nodes.new('ShaderNodeAttribute')
    location.attribute_name = 'Molar rest coordinate'
    grain = tree.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 1250
    grain.inputs['Detail'].default_value = 2.5
    tree.links.new(location.outputs['Vector'],grain.inputs['Vector'])
    roughness = tree.nodes.new('ShaderNodeMapRange')
    roughness.inputs['To Min'].default_value = .26
    roughness.inputs['To Max'].default_value = .48
    tree.links.new(grain.outputs['Fac'],roughness.inputs['Value'])
    tree.links.new(roughness.outputs[0],shader.inputs['Roughness'])
    for name,value in [('Coat Weight',.29),('Coat Roughness',.24),('Specular IOR Level',.38),
                       ('Subsurface Weight',.15),('Subsurface Scale',.00046)]:
        socket = shader.inputs[name]
        for link in list(socket.links):
            tree.links.remove(link)
        socket.default_value = value
    material['damp_surface'] = True


def exposed_wall(scene,camera):
    graph = bpy.context.evaluated_depsgraph_get()
    corners = camera.data.view_frame(scene=scene)
    xmin,xmax = min(p.x for p in corners),max(p.x for p in corners)
    ymin,ymax = min(p.y for p in corners),max(p.y for p in corners)
    counts = Counter()
    for y in range(208,310,3):
        for x in range(19,91,3):
            local = Vector((xmin+x/360*(xmax-xmin),ymax-y/640*(ymax-ymin),corners[0].z))
            ray = camera.matrix_world.to_quaternion() @ local.normalized()
            counts[first_hit(scene,graph,camera,ray)] += 1
    if None in counts or 'Lower gingiva BP3D' in counts or not counts['Alveolar bed, cortical rim and contiguous vestibule']:
        raise ValueError(('Atlas tissue or empty space interrupts the surgical wall',counts))
    return dict(counts)


def main():
    spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    shot = spec['catalog_shot']
    if spec.get('apical_profile'):
        from apical_profile import install
        install()
    if shot!='specimen':
        removed = open_atlas()
        roll_wound_margin()
    if spec.get('clinical_finish'):
        from clinical_field import specimen_profiles,terminal_margin
        if shot=='specimen':
            specimen_profiles()
        else:
            terminal_margin()
        if spec.get('root_density'):
            from root_section_material import attach
            attach(spec['root_density'])
    drape_ligament()
    bpy.app.handlers.frame_change_pre.append(wet_cementum)
    runpy.run_path(str(HERE/'surface_scene.py'),run_name='__main__')
    if spec['mode']=='audit' and spec.get('root_density'):
        path=Path(spec['out'])/'geometry.json'
        data=json.loads(path.read_text())
        faces={}
        for name in ('Root','Superior root segment','Inferior root segment','Retrieved superior root segment','Retrieved inferior root segment'):
            mesh=bpy.data.objects[name].data
            slots={i for i,m in enumerate(mesh.materials) if m and m.get('patient_attenuation')}
            faces[name]=sum(face.material_index in slots for face in mesh.polygons)
        if min(faces.values())==0:
            raise ValueError(('Patient attenuation missing on the native root sections',faces))
        data['root_section_materials']=dict(registered_faces=faces)
        path.write_text(json.dumps(data,ensure_ascii=False))
    if spec['mode']=='audit' and shot=='deliver_first_root':
        scene = bpy.context.scene
        camera = bpy.data.objects[spec['camera']]
        source = json.loads(Path(spec['audit']).read_text())['frames']
        views = {}
        for index in (27,56,65,68):
            clock = source[spec['start']-1+index]['source_frame']
            scene.frame_set(math.floor(clock),subframe=clock%1)
            hidden = json.loads((Path(spec['out'])/'geometry.json').read_text())['excluded']
            for name in hidden:
                if obj := bpy.data.objects.get(name):
                    obj.hide_render = True
            bpy.context.view_layer.update()
            views[index] = exposed_wall(scene,camera)
        path = Path(spec['out'])/'geometry.json'
        data = json.loads(path.read_text())
        data['exposed_socket_wall'] = dict(removed_atlas_faces=removed,visible_surfaces=views)
        path.write_text(json.dumps(data,ensure_ascii=False))


if __name__=='__main__':
    main()
