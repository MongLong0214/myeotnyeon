"""Grind the two faces of the existing No. 15 cutting edge inside its steel envelope."""
import bpy
import bmesh
from mathutils import Vector


def install(scene, *unused):
    broad = bpy.data.materials.get('Ground surgical steel No. 15 blade')
    ground = bpy.data.materials.get('Ground surgical steel Ground bevel')
    if not (broad and ground):
        return
    blade = bpy.data.objects['No. 15 blade']
    old = blade.data
    if len(old.vertices)!=20:
        raise ValueError('Unregistered No. 15 outline')
    outline = [v.co.copy() for v in old.vertices[:10]]
    half = abs(outline[0].y)
    # Use the original ten-point working outline. Inboard rails meet the
    # unground blade face. The cutting edge keeps its original x-z silhouette.
    width = [.000075,.00036,.00044,.00045,.00038,.00014]
    vertices,faces,slots = [],[],[]
    def face(indices,slot):
        faces.append(indices)
        slots.append(slot)
    for sign in (-1,1):
        for i,p in enumerate(outline):
            y = sign*(.000026 if i<5 else half if i>5 else .000095)
            vertices.append((p.x,y,p.z))
        for i,w in enumerate(width):
            p=outline[i]
            vertices.append((p.x+w,sign*half,p.z+(.00022 if i==0 else -.00012 if i==5 else 0.)))
        start = 0 if sign==-1 else 16
        face([start+i for i in (10,11,12,13,14,15,6,7,8,9)],0)
        for i in range(5):
            face([start+i,start+i+1,start+11+i,start+10+i],1)
        face([start+15,start+5,start+6],1)
        face([start+9,start,start+10],1)
    for i in range(10):
        j=(i+1)%10
        face([i,j,16+j,16+i],1 if i<5 else 0)
    mesh = bpy.data.meshes.new('No. 15 blade with opposed ground facets')
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(broad)
    mesh.materials.append(ground)
    mesh.polygons.foreach_set('material_index',slots)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    if any(not edge.is_manifold for edge in bm.edges):
        raise ValueError('The ground edge must close against both blade faces')
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    blade.data = mesh
    blade.modifiers['Ground edges'].width = .000018
    foil = bpy.data.objects['Ground bevel']
    for flag in ('camera','shadow','diffuse','glossy','transmission','volume_scatter'):
        setattr(foil,'visible_'+flag,False)
    for mat,color,r in ((broad,(.34,.37,.39,1),.21),(ground,(.68,.71,.73,1),.15)):
        shader = mat.node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value = color
        shader.inputs['Roughness'].default_value = r
        for socket in shader.inputs:
            if socket.name in ('Anisotropy','Anisotropic','Anisotropic IOR Level'):
                socket.default_value = .43

    # Rake the bevel with a narrow rectangular reflection from the camera's
    # side. Parent it to the tool so the highlight follows the working edge.
    camera = scene.camera
    centre = (Vector(vertices[2])+Vector(vertices[12]))*.5
    to_eye = (blade.matrix_world.inverted() @ camera.matrix_world.translation-centre).normalized()
    normal = (Vector(vertices[3])-Vector(vertices[2])).cross(Vector(vertices[12])-Vector(vertices[2])).normalized()
    if to_eye.y>0:
        normal.y *= -1
        centre.y *= -1
    if normal.dot(to_eye)<0:
        normal.negate()
    incoming = 2*normal.dot(to_eye)*normal-to_eye
    lamp = bpy.data.lights.new('Long reflection on the ground edge','AREA')
    lamp.energy,lamp.shape,lamp.size,lamp.size_y = .052,'RECTANGLE',.0016,.015
    card = bpy.data.objects.new(lamp.name,lamp)
    scene.collection.objects.link(card)
    card.parent = blade
    card.location = centre+incoming*.019
    card.rotation_euler = (-incoming).to_track_quat('-Z','Y').to_euler()
    pieces = bpy.data.collections.new('Machined steel edge')
    pieces.objects.link(blade)
    card.light_linking.receiver_collection = pieces
    # A fixed black flag appears only in reflections. The moving broad face
    # crosses its edge while the tool-mounted light continues to pick out the bevel.
    centre = Vector((.039612,-.036763,1.545003))
    along = Vector((-.156803,-.605308,.780394))*.012
    across = Vector((.433066,-.752293,-.496496))*.0018
    flag_mesh = bpy.data.meshes.new('Operatory reflection flag')
    flag_mesh.from_pydata([centre+x*along+y*across for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))],
                          [],[(0,1,2,3)])
    flag = bpy.data.objects.new(flag_mesh.name,flag_mesh)
    scene.collection.objects.link(flag)
    for ray in ('camera','diffuse','shadow','transmission','volume_scatter'):
        setattr(flag,'visible_'+ray,False)
    fabric = bpy.data.materials.new('Black flag for steel reflections')
    fabric.use_nodes = True
    fabric.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.006,.008,.009,1)
    fabric.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .99
    flag_mesh.materials.append(fabric)
    bpy.app.handlers.frame_change_pre.remove(install)


def soften_mobile_lining(scene, *unused):
    tissue = bpy.data.objects.get('Gingiva with a continuous pre-incision surface')
    if not tissue:
        return
    mesh = tissue.data
    tree = mesh.materials[0].node_tree
    shader = tree.nodes.get('Principled BSDF')
    if not shader or not shader.inputs['Normal'].is_linked:
        return
    rows,columns = 33,89
    if len(mesh.vertices)!=2*rows*columns:
        raise ValueError('Unknown surfaces on the joined gingival lining')
    wet = mesh.attributes.new('Saliva on the mobile buccal lining','FLOAT','POINT')
    for i,point in enumerate(wet.data):
        row = i//columns
        phase = min(1.,max(0.,(row-2)/9)) if row<rows else 0.
        point.value = .76*phase*phase*(3-2*phase)

    node,link = tree.nodes.new,tree.links.new
    field = node('ShaderNodeAttribute')
    field.attribute_name = wet.name
    mask = field.outputs['Fac']
    # Retain the native normal at the edge the instrument parts. The film on
    # the mobile side follows the broad fold and softens its finer relief.
    actual = node('ShaderNodeNewGeometry').outputs['Normal']
    for socket in ('Normal','Coat Normal'):
        dest = shader.inputs[socket]
        if dest.is_linked:
            mix = node('ShaderNodeMix')
            mix.data_type = 'VECTOR'
            link(mask,mix.inputs[0])
            link(dest.links[0].from_socket,mix.inputs[4])
            link(actual,mix.inputs[5])
            link(mix.outputs[1],dest)
    for socket,value in [('Roughness',.39),('Coat Weight',.105),('Coat Roughness',.34),('Specular IOR Level',.32)]:
        dest = shader.inputs[socket]
        mix = node('ShaderNodeMix')
        link(mask,mix.inputs[0])
        if dest.is_linked:
            link(dest.links[0].from_socket,mix.inputs[2])
        else:
            mix.inputs[2].default_value = dest.default_value
        mix.inputs[3].default_value = value
        link(mix.outputs[0],dest)
    bpy.app.handlers.frame_change_post.remove(soften_mobile_lining)


def check_edge(spec):
    import json
    import math
    from pathlib import Path
    from contact import MeshCache,measure,use_render_modifiers
    path = Path(spec['out'])/'geometry.json'
    result = json.loads(path.read_text())
    archive = json.loads(Path(spec['audit']).read_text())
    blade = bpy.data.objects['No. 15 blade']
    hard = [bpy.data.objects[n] for n in archive['targets']]
    use_render_modifiers([blade,*hard])
    cache = MeshCache()
    maximum = 0.
    for row in result['frames']:
        pose = archive['frames'][row['original']-1]
        clock = pose['source_frame']
        bpy.context.scene.frame_set(math.floor(clock),subframe=clock%1)
        graph = bpy.context.evaluated_depsgraph_get()
        surface = cache.get(blade,graph,clock)
        row['depths'] = [item for item in row['depths'] if item[0]!=blade.name]
        for i in pose['targets']:
            target = hard[i]
            if target.hide_render or target.name in result['excluded']:
                continue
            depth,_ = measure(surface,cache.get(target,graph,clock),sheet=i==0)
            maximum = max(maximum,depth)
            if depth:
                row['depths'].append([blade.name,target.name,round(depth,6)])
    result['ground_blade'] = dict(hard_contact_poses=len(result['frames']),maximum_depth_mm=round(maximum,6),
                                  ground_faces=sum(p.material_index==1 for p in blade.data.polygons))
    path.write_text(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    import runpy
    import json
    import sys
    from pathlib import Path
    bpy.app.handlers.frame_change_pre.append(install)
    bpy.app.handlers.frame_change_post.append(soften_mobile_lining)
    runpy.run_path(str(Path(__file__).with_name('intact_mucosa.py')),run_name='__main__')
    if install in bpy.app.handlers.frame_change_pre or soften_mobile_lining in bpy.app.handlers.frame_change_post:
        raise ValueError('Ground facets and their reflection were not installed')
    spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    if spec['mode']=='audit':
        check_edge(spec)
