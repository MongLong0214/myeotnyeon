"""Carry the original tissue texture across the milled window and its supporting bed."""
import json
import runpy
import sys
from pathlib import Path
import math
import bpy
from mathutils import Vector,geometry
from mathutils.bvhtree import BVHTree
def smooth(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)
def apply(scene,*unused):
    cap=bpy.data.objects['Buccal cortical bone to be removed']
    if not cap.data.shape_keys or not cap.data.shape_keys.key_blocks.get('Buccal cortical shelf'):return
    bpy.app.handlers.frame_change_post.remove(apply)
    bed=bpy.data.objects['Alveolar bed, cortical rim and contiguous vestibule']
    mesh=cap.data
    b=bed.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    b.calc_loop_triangles()
    tris=[tuple(f.vertices) for f in b.loop_triangles]
    verts=[v.co.copy() for v in b.vertices]
    cast=BVHTree.FromPolygons(verts,tris,all_triangles=True)
    radial=mesh.attributes.new('Radial tissue layer','FLOAT','POINT')
    blend=mesh.attributes.new('Exposed cortical thickness','FLOAT','POINT')
    values=b.attributes['Radial tissue layer'].data
    n=len(mesh.vertices)//2
    # Interpolate the source tissue coordinate on the three surrounding bed vertices.
    for i,v in enumerate(mesh.vertices):
        x,y,z=v.co
        p,_,tri,_=cast.ray_cast(Vector((x,y,.08)),Vector((0,0,-1)))
        if p is None:raise ValueError('Missing cortical edge substrate')
        a,c,d=tris[tri]
        bc=geometry.barycentric_transform(p,verts[a],verts[c],verts[d],Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))
        radial.data[i].value=sum(w*values[k].value for k,w in zip((a,c,d),bc))
        h=(z-p.z)*1000
        edge=min(x*1000-31.2,38.9-x*1000,(y*1000+46.8)*.8,(-31.3-y*1000)*.8)
        blend.data[i].value=smooth((h-.22)/2.15)*smooth((edge-.01)/1.14) if i<n else 0
    uv=mesh.uv_layers.new(name='Clinical field (rest)')
    for loop in mesh.loops:
        x,y,z=mesh.vertices[loop.vertex_index].co*1000
        uv.data[loop.index].uv=((x-14+.10*z)/28,(y+50)/28)
    mesh.use_auto_texspace=False
    mesh.texspace_location=bed.data.texspace_location
    mesh.texspace_size=bed.data.texspace_size
    mat=bed.data.materials[0].copy();mat.name='Cortical window continuous with alveolar periosteum'
    nt=mat.node_tree
    node,link=nt.nodes.new,nt.links.new
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    tissue=out.inputs['Surface'].links[0].from_socket
    mineral=node('ShaderNodeBsdfPrincipled');mineral.inputs['Roughness'].default_value=.45
    mineral.inputs['Subsurface Weight'].default_value=.075;mineral.inputs['Subsurface Scale'].default_value=.00058
    mineral.inputs['Coat Weight'].default_value=.17;mineral.inputs['Coat Roughness'].default_value=.34
    coords=node('ShaderNodeTexCoord')
    grain=node('ShaderNodeTexNoise');link(coords.outputs['Object'],grain.inputs['Vector'])
    grain.inputs['Scale'].default_value=2890;grain.inputs['Detail'].default_value=2.5
    tint=node('ShaderNodeValToRGB')
    for e,(pos,col) in zip(tint.color_ramp.elements,((.18,(.29,.15,.083,1)),(.82,(.72,.56,.39,1)))):
        e.position,e.color=pos,col
    link(grain.outputs['Fac'],tint.inputs[0]);link(tint.outputs[0],mineral.inputs['Base Color'])
    bump=node('ShaderNodeBump');bump.inputs['Distance'].default_value=.000065;bump.inputs['Strength'].default_value=.18
    link(grain.outputs['Fac'],bump.inputs['Height']);link(bump.outputs[0],mineral.inputs['Normal'])
    centre=node('ShaderNodeVectorMath');centre.operation='SUBTRACT';link(coords.outputs['Object'],centre.inputs[0])
    centre.inputs[1].default_value=(.0354,-.0385,0)
    radius=node('ShaderNodeVectorMath');radius.operation='MULTIPLY';link(centre.outputs[0],radius.inputs[0])
    radius.inputs[1].default_value=(162,98,0)
    dist=node('ShaderNodeVectorMath');dist.operation='LENGTH';link(radius.outputs[0],dist.inputs[0])
    patches=node('ShaderNodeTexNoise');patches.inputs['Scale'].default_value=820;patches.inputs['Detail'].default_value=2.6;link(coords.outputs['Object'],patches.inputs[0])
    stagger=node('ShaderNodeMath');stagger.operation='MULTIPLY_ADD';link(patches.outputs[0],stagger.inputs[0]);stagger.inputs[1].default_value=.30;link(dist.outputs['Value'],stagger.inputs[2])
    field=node('ShaderNodeMapRange');link(stagger.outputs[0],field.inputs['Value'])
    field.interpolation_type='SMOOTHSTEP';field.inputs['From Min'].default_value=.76;field.inputs['From Max'].default_value=1.38
    field.inputs['To Min'].default_value=.96;field.inputs['To Max'].default_value=0
    bed.data.materials[0]=mat
    bpy.data.objects['Macro osteotomy'].data.dof.use_dof=False
    mix=node('ShaderNodeMixShader')
    link(field.outputs[0],mix.inputs[0]);link(tissue,mix.inputs[1]);link(mineral.outputs[0],mix.inputs[2]);link(mix.outputs[0],out.inputs['Surface'])
    mat=mat.copy()
    mat.name='Milled cortex with a continuous periosteal edge'
    nt=mat.node_tree;node,link=nt.nodes.new,nt.links.new
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    finish=out.inputs['Surface'].links[0].from_socket
    coverage=node('ShaderNodeAttribute');coverage.attribute_name=blend.name
    transition=node('ShaderNodeMixShader');link(coverage.outputs['Fac'],transition.inputs[0])
    link(node('ShaderNodeBsdfTransparent').outputs[0],transition.inputs[1]);link(finish,transition.inputs[2])
    link(transition.outputs[0],out.inputs['Surface'])
    for i in range(len(mesh.materials)):mesh.materials[i]=mat
    for mod in cap.modifiers:
        if mod.type=='BOOLEAN' and mod.object:
            for i in range(len(mod.object.data.materials)):mod.object.data.materials[i]=mat
    if spec.get('cut_face_base'):
        from cortical_cut import install
        install(cap,(bed.data.materials[0],mat))

spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
bpy.app.handlers.frame_change_post.append(apply)
runpy.run_path(str(Path(__file__).with_name(spec['cortex_base'])),run_name='__main__')
if apply in bpy.app.handlers.frame_change_post:
    raise ValueError('Cortical and alveolar materials were not registered')
if spec['mode']=='audit':
    path=Path(spec['out'])/'geometry.json'
    result=json.loads(path.read_text())
    archive=json.loads(Path(spec['audit']).read_text())
    sys.path.insert(0,str(Path(__file__).parent))
    from contact import MeshCache
    cache=MeshCache()
    cap=bpy.data.objects['Buccal cortical bone to be removed']
    for row in result['frames']:
        row['can_reuse']=False
        if 'bur_gap_mm' not in row:continue
        frame=archive['frames'][row['original']-1]['source_frame']
        bpy.context.scene.frame_set(math.floor(frame),subframe=frame%1)
        graph=bpy.context.evaluated_depsgraph_get()
        ob=cap.evaluated_get(graph)
        mesh=ob.data
        mesh.calc_loop_triangles()
        alpha=mesh.attributes['Exposed cortical thickness'].data
        faces=[tuple(t.vertices) for t in mesh.loop_triangles if min(alpha[j].value for j in t.vertices)>=.75]
        hard=BVHTree.FromPolygons([ob.matrix_world@v.co*1000 for v in mesh.vertices],faces,all_triangles=True)
        gaps=[]
        for name in archive['tools']:
            if name=='Round cutting bur' or name.startswith('Cutting flute'):
                tool=cache.get(bpy.data.objects[name],graph,frame)
                gaps.append(0. if hard.overlap(tool.tree) else min(hard.find_nearest(p)[3] for p in tool.points.tolist()))
        gap=round(min(gaps),6)
        if gap>.2:
            raise ValueError(('Bur misses visible cortex',row['original'],gap))
        row['visible_bur_gap_mm']=gap
    result['cortical_support']='Interpolated radial material and continuous registered clinical UV field.'
    path.write_text(json.dumps(result,ensure_ascii=False))
