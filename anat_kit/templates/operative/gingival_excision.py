"""Excise and retrieve a continuous facial gingival collar in the crown-lengthening case."""
import json
import math
import runpy
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

here=Path(__file__).resolve().parent
config=Path(sys.argv[sys.argv.index('--')+1])
spec=json.loads(config.read_text())
if spec['case']!='crown_lengthening':
    raise ValueError('A facial gingival collar belongs to the crown-lengthening illustration')
# Build the existing registered set once. This variant poses the collar and
# measures both instruments together before composing the same caption tracks.
with tempfile.TemporaryDirectory(dir=spec['out']) as scratch:
    empty=Path(scratch)/'set.json'
    empty.write_text(json.dumps(dict(spec,frames=[],mode='render',out=scratch)))
    where=sys.argv.index('--')+1
    sys.argv[where]=str(empty)
    try:
        ctx=runpy.run_path(str(here/'scene.py'),run_name='__main__')
    finally:
        sys.argv[where]=str(config)

scene=bpy.context.scene
gum,tooth,blade=ctx['gum'],ctx['target'],ctx['blade']
setup=ctx['setup']
for band in ctx['bands']:
    band.value=0
setup.__globals__['bands']=[]
bpy.context.view_layer.update()
mesh=ctx['mesh']
ease=ctx['ease']
V=Vector


def vary_roughness(tree,shader,noise,minimum,maximum):
    bounds=tree.nodes.new('ShaderNodeMapRange')
    bounds.inputs['To Min'].default_value=minimum
    bounds.inputs['To Max'].default_value=maximum
    tree.links.new(noise.outputs['Fac'],bounds.inputs['Value'])
    tree.links.new(bounds.outputs[0],shader.inputs['Roughness'])


def shade_tooth_neck():
    # Face-centre material assignment made the cervical transition follow
    # triangle edges. Grade the original enamel continuously in tooth space.
    enamel=tooth.data.materials[0].copy()
    enamel.name='Graded enamel at the clinical crown'
    tooth.data.materials[0]=enamel
    tooth.data.materials[1]=enamel
    tree=enamel.node_tree
    node,link=tree.nodes.new,tree.links.new
    shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    coordinate=node('ShaderNodeTexCoord')
    if spec.get('tissue_surface'):
        grain=node('ShaderNodeTexNoise')
        grain.inputs['Scale'].default_value=3.2
        grain.inputs['Detail'].default_value=3
        link(coordinate.outputs['Object'],grain.inputs['Vector'])
        vary_roughness(tree,shader,grain,.22,.39)
    xyz=node('ShaderNodeSeparateXYZ')
    link(coordinate.outputs['Object'],xyz.inputs[0])
    zone=node('ShaderNodeMapRange')
    zone.interpolation_type='SMOOTHSTEP'
    zone.inputs['From Min'].default_value=1.65
    zone.inputs['From Max'].default_value=3.05
    link(xyz.outputs['Z'],zone.inputs[0])
    for name,value in [('Base Color',(.58,.405,.24,1)),('Roughness',(.48,.48,.48,1))]:
        original=shader.inputs[name]
        mix=node('ShaderNodeMixRGB')
        if original.is_linked:
            link(original.links[0].from_socket,mix.inputs[1])
        elif name=='Base Color':
            mix.inputs[1].default_value=original.default_value
        else:
            v=original.default_value
            mix.inputs[1].default_value=(v,v,v,1)
        mix.inputs[2].default_value=value
        link(zone.outputs[0],mix.inputs[0])
        link(mix.outputs[0],original)


shade_tooth_neck()
def front(obj,x,z):
    hit,point,_,_=obj.ray_cast(V((x,-50,z)),V((0,1,0)))
    return point.y if hit else 99.


def edge_height(x):
    lo,hi=-3.,3.8
    for _ in range(14):
        z=(lo+hi)/2
        if front(gum,x,z)<front(tooth,x,z):
            hi=z
        else:
            lo=z
    if front(tooth,x,hi)>90 or front(gum,x,hi)>90:
        raise ValueError(('Lost registered gingival margin',x,hi))
    return hi


def gingival_shader():
    mat=gum.data.materials[0]
    tree=mat.node_tree
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    coord=tree.nodes.new('ShaderNodeTexCoord')
    grain=tree.nodes.new('ShaderNodeTexNoise')
    tree.links.new(coord.outputs['Object'],grain.inputs['Vector'])
    grain.inputs['Scale'].default_value=3.6
    grain.inputs['Detail'].default_value=3
    relief=tree.nodes.new('ShaderNodeBump')
    relief.inputs['Distance'].default_value=.045
    relief.inputs['Strength'].default_value=.22
    tree.links.new(grain.outputs['Fac'],relief.inputs['Height'])
    tree.links.new(relief.outputs['Normal'],bs.inputs['Normal'])
    tree.links.new(relief.outputs['Normal'],bs.inputs['Coat Normal'])
    for key,value in (('Roughness',.43),('Coat Weight',.18),('Coat Roughness',.30)):
        for link in list(bs.inputs[key].links):
            tree.links.remove(link)
        bs.inputs[key].default_value=value
    if spec.get('tissue_surface'):
        vary_roughness(tree,bs,grain,.35,.55)
        bs.inputs['Coat Weight'].default_value=.12
    return mat


mucosa=gingival_shader()
raw=bpy.data.materials.new('Freshly exposed gingival connective tissue')
raw.use_nodes=True
bs=raw.node_tree.nodes['Principled BSDF']
bs.inputs['Base Color'].default_value=(.275,.033,.041,1)
bs.inputs['Roughness'].default_value=.34
bs.inputs['Coat Weight'].default_value=.33
sections=73
profiles=[(0.,.12),(.11,.40),(.48,.62),(.85,.51),(1.,.31),(1.,.02),(.52,.025),(.10,.028)]
width=len(profiles)
points=[]
edge=[]
faces=[]
for i in range(sections):
    t=i/(sections-1)
    x=-3.25+t*6.5
    top=edge_height(x)
    envelope=math.sin(t*math.pi)**.72
    height=.025+1.84*envelope
    skin=front(gum,x,top+.065)
    edge.append(V((x,skin-.023,top+.025)))
    for h,thickness in profiles:
        z=top+.14-h*height
        tooth_y=front(tooth,x,z)
        # Blend into the original lip superiorly and seat the lower edge on enamel.
        face_y=tooth_y-(.08+thickness)*max(.1,envelope)
        overlap=ease(max(0.,1-h*3))
        y=face_y*(1-overlap)+(min(skin,front(gum,x,z))+.035)*overlap
        points.append(V((x,y,z)))
    if i:
        for j in range(width):
            a=(i-1)*width+j
            b=(i-1)*width+(j+1)%width
            faces.append((a,b,b+width,a+width))
faces.extend([tuple(reversed(range(width))),tuple(range(len(points)-width,len(points)))])
strip=mesh('Excised facial gingival collar',points,faces,mucosa)
strip.data.materials.append(raw)
for poly in strip.data.polygons:
    if poly.index%width>=5:
        poly.material_index=1

cut=bpy.data.curves.new('Cut edge along original gingival margin','CURVE')
cut.dimensions='3D'
cut.resolution_u=2
cut.bevel_depth=.10
cut.bevel_resolution=3
line=cut.splines.new('POLY')
line.points.add(sections-1)
for i,p in enumerate(edge):
    line.points[i].co=(p.x,p.y-.13,p.z-.035,1)
    line.points[i].radius=(.28+.7*math.sin(i/(sections-1)*math.pi)**.6)*(.87+.13*math.cos(i*.83))
wound=bpy.data.objects.new('Fresh bleeding at cut margin',cut)
scene.collection.objects.link(wound)
cut.materials.append(raw)

forceps=[]
for side in (-1,1):
    jaw=ctx['section']('Fine tissue forceps '+str(side),
        [(side*.065,0,0,.052,.06),(side*.09,-.05,.38,.07,.11),(side*.31,-.30,1.7,.12,.15),
         (side*.52,-.52,3.6,.15,.20),(side*.68,-.84,7.1,.22,.26),
         (side*.81,-1.6,17,.36,.32),(side*.46,-4.2,50,.54,.55)],ctx['metal']('Turned surgical steel'))
    jaw.rotation_euler=(math.radians(62),math.radians(-52),math.radians(6))
    forceps.append(jaw)


def pose(shot,u):
    setup(shot,u)
    if shot in ('inspect_margin','margin_payoff','expose_crown'):
        # Return from the close exposure view to the exact comparison camera.
        # Before and after follow the same small arc around the incisal edge.
        cam=ctx['cam']
        pivot=V((-.2,0,1.3))
        eye=V((10+4*ease(u),-65,-8))
        if shot=='expose_crown':
            eye=V((16,-50,-8)).lerp(V((10,-65,-8)),ease(u))
        angle=math.radians(spec.get('azimuth',0))
        eye.x,eye.y=eye.x*math.cos(angle)-eye.y*math.sin(angle),eye.x*math.sin(angle)+eye.y*math.cos(angle)
        cam.location=pivot+eye*spec.get('distance',1.)
        cam.rotation_euler=(pivot-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.dof.focus_distance=(cam.location-pivot).length
    # The separate collar begins under the uncut margin. One end is lifted as
    # the scalpel advances, then the forceps take the completely released strip.
    time={'inspect_margin':0.,'incise':u,'expose_crown':1.,'margin_payoff':1.}.get(shot,.40+.59*u)
    progress=ease(time/.77)
    retrieval=ease((time-.76)/.23)
    for i in range(sections):
        along=i/(sections-1)
        free=max(0,progress-along)
        offset=V((-1.18*free-.48*free*free,-2.9*free**1.4,-.9*free**1.5))
        offset+=V((-19,-6,6))*retrieval
        for j in range(width):
            idx=i*width+j
            strip.data.vertices[idx].co=points[idx]+offset
    strip.data.update()
    wound.hide_render=progress<.002
    cut.bevel_factor_end=progress
    tools=[]
    operating=shot in ('incise','crown_hook')
    blade.hide_render=not operating
    blade.rotation_euler=V((-.54,-1.8,.69)).to_track_quat('Z','Y').to_euler()
    if operating:
        pos=progress*(sections-1)
        anchor=edge[int(pos)].lerp(edge[min(sections-1,int(pos)+1)],pos%1)
        anchor.z+=.04
        anchor.y=min(front(gum,anchor.x,anchor.z),front(tooth,anchor.x,anchor.z))-.105
        blade.location=anchor-(blade.rotation_euler.to_matrix()@V((.1,0,0)))
        tools.append(blade)
    grip=strip.data.vertices[width+2].co.copy()
    for jaw in forceps:
        jaw.hide_render=not operating
        if operating:
            jaw.location=grip+V((0,-.17,0))
            tools.append(jaw)
    bpy.context.view_layer.update()
    return tools,progress,retrieval


cache=ctx['MeshCache']()
out=Path(spec['out'])
rows=[]
for f in spec['frames']:
    tools,progress,retrieval=pose(spec['shot'],f/max(1,spec['count']-1))
    if spec['mode']=='render':
        scene.render.filepath=str(out/f'working-{f}.png')
        bpy.ops.render.render(write_still=True)
        Path(scene.render.filepath).replace(out/f'{f:04}.png')
        continue
    graph=bpy.context.evaluated_depsgraph_get()
    hits=[]
    for tool in tools:
        working=cache.get(tool,graph,f)
        for hard in ctx['teeth']:
            depth,_=ctx['measure'](working,cache.get(hard,graph,f))
            if depth:
                hits.append([tool.name,hard.name,round(depth,6)])
    tip=blade.matrix_world@V((.1,0,0))
    gap=None
    if blade in tools:
        hit,p,_,_=gum.closest_point_on_mesh(tip,depsgraph=graph)
        if not hit:raise ValueError('Missing gingival cutting surface')
        gap=round((tip-p).length,4)
    marker=ctx['leader']()
    if marker:
        anchor=tooth.matrix_world@V((-.8,ctx['surface_y'](-.8,-3.9,-1),-3.9))
        eye=ctx['cam'].matrix_world.translation
        ray=(anchor-eye).normalized()
        for obj in [strip,wound,*forceps]:
            if obj.hide_render:continue
            inv=obj.matrix_world.inverted()
            evaluated=obj.evaluated_get(graph)
            hit,p,_,_=evaluated.ray_cast(inv@eye,inv.to_3x3()@ray)
            if hit and (obj.matrix_world@p-eye).length<(anchor-eye).length:
                marker=None
                break
    visible=sum(0<=xy.x<=1 and 0<=xy.y<=1 and xy.z>0
                for i in range(0,len(strip.data.vertices),width)
                for xy in [world_to_camera_view(scene,ctx['cam'],strip.matrix_world@strip.data.vertices[i].co)])
    incisal=[]
    for x in (-2.,0.,2.):
        hit,p,_,_=tooth.ray_cast(V((x,2,-30)),V((0,0,1)))
        if not hit:
            raise ValueError('Missing incisal registration landmark')
        xy=world_to_camera_view(scene,ctx['cam'],tooth.matrix_world@p)
        incisal.append([round(xy.x,7),round(xy.y,7)])
    rows.append(dict(f=f,depths=hits,gaps=[],tissue_gap=gap,leader=marker,incisal_edge=incisal,visible_collar_sections=visible,
                     excision_progress=round(progress,5),retrieval=round(retrieval,5),
                     blade_engaged=blade in tools))
if spec['mode']=='audit':
    (out/'geometry.json').write_text(json.dumps(dict(inputs=ctx['inputs'],frames=rows,
         excised_tissue=strip.name,remaining_edge=wound.name,grasping_tools=[t.name for t in forceps]),ensure_ascii=False))
