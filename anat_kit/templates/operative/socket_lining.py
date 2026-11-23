"""Fit the anterior alveolar wall to the extracted incisor on the registered DBCLS maxilla."""
import hashlib
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


def fit_socket(config):
    source=Path(config['db'])/'obj/isa_BP3D_4.0_obj_99/FJ3269.obj'
    expected=json.loads(Path(__file__).with_name('library.json').read_text())['dbcls']['FJ3269']
    if hashlib.sha256(source.read_bytes()).hexdigest()!=expected:
        raise ValueError('The left maxillary source differs from the registered atlas')
    scene=bpy.context.scene
    origin=Vector((4,-181,1461))
    pts=[]
    faces=[]
    for line in source.read_text().splitlines():
        parts=line.split()
        if parts[:1]==['v']:
            pts.append(Vector(tuple(map(float,parts[1:4])))-origin)
        if parts[:1]==['f']:
            faces.append(tuple(int(v.split('/')[0])-1 for v in parts[1:]))
    mesh=bpy.data.meshes.new('FJ3269 left maxilla')
    mesh.from_pydata(pts,[],faces)
    mesh.update()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.008)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    bone=bpy.data.objects.new('Alveolar wall • left maxilla FJ3269',mesh)
    scene.collection.objects.link(bone)
    mat=bpy.data.materials.new('Hydrated alveolar bone')
    mat.use_nodes=True
    tree=mat.node_tree
    shader=tree.nodes.get('Principled BSDF')
    coords=tree.nodes.new('ShaderNodeTexCoord')
    grain=tree.nodes.new('ShaderNodeTexNoise')
    tree.links.new(coords.outputs['Object'],grain.inputs['Vector'])
    grain.inputs['Scale'].default_value=3.8
    grain.inputs['Detail'].default_value=2.5
    tint=tree.nodes.new('ShaderNodeValToRGB')
    for stop,(pos,color) in zip(tint.color_ramp.elements,((.24,(.12,.038,.020,1)),(.70,(.53,.30,.17,1)))):
        stop.position=pos
        stop.color=color
    tree.links.new(grain.outputs['Fac'],tint.inputs[0])
    # The porous wall darkens where it meets the fresh blood at depth.
    height=tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(coords.outputs['Object'],height.inputs[0])
    stain=tree.nodes.new('ShaderNodeMapRange')
    tree.links.new(height.outputs['Z'],stain.inputs['Value'])
    stain.inputs['From Min'].default_value=5.1
    stain.inputs['From Max'].default_value=9.2
    stain.inputs['To Max'].default_value=.78
    blend=tree.nodes.new('ShaderNodeMixRGB')
    tree.links.new(stain.outputs['Result'],blend.inputs[0])
    tree.links.new(tint.outputs['Color'],blend.inputs[1])
    blend.inputs[2].default_value=(.14,.020,.016,1)
    tree.links.new(blend.outputs[0],shader.inputs['Base Color'])
    relief=tree.nodes.new('ShaderNodeBump')
    relief.inputs['Distance'].default_value=.05
    relief.inputs['Strength'].default_value=.19
    tree.links.new(grain.outputs['Fac'],relief.inputs['Height'])
    tree.links.new(relief.outputs['Normal'],shader.inputs['Normal'])
    shader.inputs['Roughness'].default_value=.38
    bone.data.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth=True
    # A registered Boolean already opens the soft tissue. The narrower bony
    # socket sits inside the gingival cuff and preserves the incisor profile.
    cutter=bpy.data.objects['Registered socket cavity'].copy()
    cutter.data=cutter.data.copy()
    cutter.name='Seated incisor • alveolar socket negative'
    scene.collection.objects.link(cutter)
    cutter.scale=(1.025,1.025,1.01)
    cutter.data.materials.clear()
    cutter.data.materials.append(mat)
    cut=bone.modifiers.new('Registered incisor alveolus','BOOLEAN')
    cut.operation='DIFFERENCE'
    cut.solver='EXACT'
    cut.object=cutter
    bpy.context.view_layer.update()
    # Intersect the seated tooth with a transverse plane below the alveolar
    # crest. The wet surface follows that contour; its centre is recessed.
    level=8.9
    perimeter={}
    for e in cutter.data.edges:
        a,b=[cutter.matrix_world@cutter.data.vertices[i].co for i in e.vertices]
        if (a.z<level)==(b.z<level):continue
        p=a.lerp(b,(level-a.z)/(b.z-a.z))
        perimeter[tuple(round(v,4) for v in p)]=p
    if len(perimeter)<8:raise ValueError('No registered root cross-section for the fluid')
    centre=sum(perimeter.values(),Vector())/len(perimeter)
    rim=sorted(perimeter.values(),key=lambda p:math.atan2(p.y-centre.y,p.x-centre.x))
    segments=len(rim)
    verts=[centre+Vector((0,0,.43))]
    polys=[]
    for j in range(1,9):
        r=j/8
        for i,edge in enumerate(rim):
            p=centre.lerp(edge,r*1.025)
            p.z+=.43*(1-r*r)+.075*math.sin(i/segments*math.tau*4+r*2)*r
            verts.append(p)
            k=1+(j-1)*segments+i
            n=1+(j-1)*segments+(i+1)%segments
            polys.append((0,n,k) if j==1 else (k-segments,n-segments,n,k))
    surface=bpy.data.meshes.new('Subcrestal blood surface')
    surface.from_pydata(verts,[],polys)
    surface.update()
    wet=bpy.data.objects.new('Fresh blood in the extracted socket',surface)
    scene.collection.objects.link(wet)
    blood=bpy.data.materials.new('Fresh socket blood')
    blood.use_nodes=True
    shader=blood.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(.14,.005,.009,1)
    shader.inputs['Roughness'].default_value=.27
    shader.inputs['Coat Weight'].default_value=.48
    shader.inputs['Coat Roughness'].default_value=.15
    tree=blood.node_tree
    grain=tree.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value=2.3
    tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['Object'],grain.inputs['Vector'])
    relief=tree.nodes.new('ShaderNodeBump')
    relief.inputs['Distance'].default_value=.042
    relief.inputs['Strength'].default_value=.24
    tree.links.new(grain.outputs['Fac'],relief.inputs['Height'])
    tree.links.new(relief.outputs['Normal'],shader.inputs['Normal'])
    surface.materials.append(blood)
    for face in surface.polygons:face.use_smooth=True
    lamp=bpy.data.lights.new('Anterior socket operating light','AREA')
    lamp.energy=4000
    lamp.shape='DISK'
    lamp.size=12
    light=bpy.data.objects.new(lamp.name,lamp)
    scene.collection.objects.link(light)
    light.location=(2,-5,-23)
    light.rotation_euler=(centre-light.location).to_track_quat('-Z','Y').to_euler()
    field=bpy.data.collections.new('Exposed alveolar surfaces')
    for ob in (bone,wet):field.objects.link(ob)
    light.light_linking.receiver_collection=field
    return bone,wet


def visible_surfaces(scene,cam,targets):
    corners=cam.data.view_frame(scene=scene)
    x0,x1=min(p.x for p in corners),max(p.x for p in corners)
    y0,y1=min(p.y for p in corners),max(p.y for p in corners)
    graph=bpy.context.evaluated_depsgraph_get()
    counts={name:0 for name in targets.values()}
    for px in range(20,77,4):
        for py in range(39,65,3):
            pos=Vector((x0+.01*px*(x1-x0),y1-.01*py*(y1-y0),corners[0].z))
            ray=cam.matrix_world.to_quaternion()@pos.normalized()
            eye=cam.matrix_world.translation.copy()
            for _ in range(24):
                ok,point,_,_,obj,_=scene.ray_cast(graph,eye,ray,distance=250)
                if not ok:break
                if obj.hide_render or not obj.visible_camera:
                    eye=point+ray*.005
                    continue
                if obj in targets:counts[targets[obj]]+=1
                break
    return counts


if __name__=='__main__':
    spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    if (spec['case'],spec['shot'],spec.get('empty_socket'))!=('simple_extraction','socket_payoff',True):
        raise ValueError('The bony socket requires a completed simple extraction')
    if spec['mode']=='render':
        def install(scene,*unused):
            bpy.app.handlers.render_pre.remove(install)
            fit_socket(spec)
            bpy.context.view_layer.update()
        bpy.app.handlers.render_pre.append(install)
        base='tissue_surface.py' if spec.get('tissue_surface') else 'socket_view.py'
        runpy.run_path(str(Path(__file__).with_name(base)),run_name='__main__')
    else:
        context=runpy.run_path(str(Path(__file__).with_name('scene.py')),run_name='__main__')
        scene=bpy.context.scene
        bone,blood=fit_socket(spec)
        path=Path(spec['out'])/'geometry.json'
        audit=json.loads(path.read_text())
        # The original pass measures the withdrawn tooth and both jaws. The
        # production payoff hides all three and uses no enamel leader.
        for row in audit['frames']:
            context['setup'](spec['shot'],row['f']/(spec['count']-1))
            for obj in [context['target'],*context['beaks']]:
                obj.hide_render=True
            bpy.context.view_layer.update()
            counts=visible_surfaces(scene,scene.camera,{bone:'alveolar_wall',blood:'blood',context['gum']:'gingival_cuff'})
            if min(counts.values())==0:
                raise ValueError(('Missing extraction socket surface',row['f'],counts))
            row.update(leader=None,socket_surfaces=counts)
        audit['inputs']['FJ3269']=hashlib.sha256((Path(spec['db'])/'obj/isa_BP3D_4.0_obj_99/FJ3269.obj').read_bytes()).hexdigest()
        path.write_text(json.dumps(audit,ensure_ascii=False))
