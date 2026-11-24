"""Show the operative molar and nerve in a cut section with clinical CT attenuation."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
EXCLUDED = ['Mandible','RimOut','RimRam','M2Septum','GumLayer','CanalPlug']


def material(name,rgb,roughness,coat):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    shader = m.node_tree.nodes['Principled BSDF']
    for prop,value in [('Base Color',(*rgb,1)),('Roughness',roughness),('Coat Weight',coat)]:
        shader.inputs[prop].default_value = value
    return m,shader


def field_color(material,shader,name,palette):
    tree = material.node_tree
    src = tree.nodes.new('ShaderNodeAttribute')
    src.attribute_name = name
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'EASE'
    for stop,rgb in palette:
        stops = ramp.color_ramp.elements
        entry = stops[0] if stop==0 else stops[-1] if stop==1 else stops.new(stop)
        entry.color = (*rgb,1)
    tree.links.new(src.outputs['Fac'],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],shader.inputs['Base Color'])
    return src,ramp


def new_field(mesh,name,values):
    field = mesh.attributes.new(name,'FLOAT','POINT')
    field.data.foreach_set('value',np.ascontiguousarray(values,dtype='f4'))


def longitudinal_bundles(mesh,tree,y,z,original,normal):
    node,link=tree.nodes.new,tree.links.new

    def multiply(a,b):
        mix=node('ShaderNodeMath')
        mix.operation='MULTIPLY'
        link(a,mix.inputs[0])
        link(b,mix.inputs[1])
        return mix.outputs[0]

    def band(level,phase,width,intervals):
        # Interpolate the signed gap to each bundle first. A width sampled
        # only at the native vertices disappears between adjacent triangles.
        centre=level+.135*np.sin(.48*(y+35)+phase)+.085*np.sin(.91*(y+35)-phase)
        transverse='Signed distance to sheath bundle '+str(level)
        new_field(mesh,transverse,z-centre)
        gap=node('ShaderNodeAttribute')
        gap.attribute_name=transverse
        absolute=node('ShaderNodeMath')
        absolute.operation='ABSOLUTE'
        link(gap.outputs['Fac'],absolute.inputs[0])
        edge=node('ShaderNodeMapRange')
        edge.interpolation_type='SMOOTHERSTEP'
        edge.inputs['From Min'].default_value,edge.inputs['From Max'].default_value=.015,width
        edge.inputs['To Min'].default_value,edge.inputs['To Max'].default_value=1.,0.
        link(absolute.outputs[0],edge.inputs[0])
        window='Visible length of sheath bundle '+str(level)
        exposure=np.maximum.reduce([np.exp(-1.9*((y-station)/span)**2) for station,span in intervals])
        new_field(mesh,window,exposure)
        visible=node('ShaderNodeAttribute')
        visible.attribute_name=window
        return multiply(edge.outputs[0],visible.outputs['Fac'])

    bands=[band(-.40,1.2,.23,[(-48.,2.3),(-32.8,1.8),(-23.,2.4)]),
           band(.075,-.5,.19,[(-42.,2.8),(-29.,2.2),(-17.,2.4)]),
           band(.49,3.7,.225,[(-49.5,1.9),(-37.,2.7),(-22.7,2.6)])]
    bundles=bands[0]
    for surface in bands[1:]:
        peak=node('ShaderNodeMath')
        peak.operation='MAXIMUM'
        link(bundles,peak.inputs[0])
        link(surface,peak.inputs[1])
        bundles=peak.outputs[0]
    fibre=node('ShaderNodeMixRGB')
    link(bundles,fibre.inputs[0])
    fibre.inputs[1].default_value,fibre.inputs[2].default_value=(.43,.23,.14,1),(.81,.63,.42,1)
    vessel=node('ShaderNodeMixRGB')
    link(band(.29,.45,.055,[(-35.,3.1),(-20.,1.9)]),vessel.inputs[0])
    link(fibre.outputs[0],vessel.inputs[1])
    vessel.inputs[2].default_value=(.35,.095,.075,1)
    sheath=node('ShaderNodeMixRGB')
    sheath.inputs[0].default_value=.74
    link(original,sheath.inputs[1])
    link(vessel.outputs[0],sheath.inputs[2])
    relief=node('ShaderNodeBump')
    relief.inputs['Distance'].default_value,relief.inputs['Strength'].default_value=.000074,.095
    link(bundles,relief.inputs['Height'])
    link(normal,relief.inputs['Normal'])
    cover='Connective tissue over the exposed fascicles'
    new_field(mesh,cover,.18+.53*(.5+.5*np.sin(.47*y+.86*np.sin(.22*y)))**1.45)
    mask=node('ShaderNodeAttribute')
    mask.attribute_name=cover
    stain=node('ShaderNodeMixRGB')
    stain.blend_type='MULTIPLY'
    stain.inputs[2].default_value=(.69,.49,.43,1)
    link(mask.outputs['Fac'],stain.inputs[0])
    link(sheath.outputs[0],stain.inputs[1])
    return stain.outputs[0],relief.outputs[0]


def epineurium(mesh,world,material,shader):
    # Follow the native longitudinal axis. A smoothly varying circumferential
    # texture breaks the uninterrupted stripe on the cylindrical source mesh.
    fit = json.loads((HERE/'evidence/mandibular_section_fit.json').read_text())
    stations = np.asarray(fit['native_canal_stations_mm'])
    y = world[:,1]
    cx,cz = (np.interp(y,stations[:,0],stations[:,i]) for i in (1,2))
    relative = world[:,[0,2]]-np.column_stack((cx,cz))
    scale = np.maximum(np.linalg.norm(relative,axis=1),.01)
    angle=np.arctan2(relative[:,1],relative[:,0])+.21*np.sin(y*.61)+.11*np.sin(y*.26)
    coordinates = np.column_stack((np.cos(angle)*2.5,y*.085,np.sin(angle)*2.5))
    field = mesh.attributes.new('Nerve sheath coordinates','FLOAT_VECTOR','POINT')
    field.data.foreach_set('vector',coordinates.astype('f4').ravel())
    node,link = material.node_tree.nodes.new,material.node_tree.links.new
    uv = node('ShaderNodeAttribute')
    uv.attribute_name = field.name
    fibres = node('ShaderNodeTexNoise')
    fibres.inputs['Scale'].default_value = 2.3
    fibres.inputs['Detail'].default_value = 2.1
    link(uv.outputs['Vector'],fibres.inputs['Vector'])
    tint = node('ShaderNodeValToRGB')
    tint.color_ramp.elements[0].position,tint.color_ramp.elements[0].color = .34,(.40,.218,.107,1)
    tint.color_ramp.elements[1].position,tint.color_ramp.elements[1].color = .63,(.57,.374,.208,1)
    link(fibres.outputs['Fac'],tint.inputs[0])
    # An obliquely exposed sheath shows overlapping longitudinal bundles.
    # Their ends taper into the surrounding tissue along the native canal.
    exposure = np.zeros_like(y)
    for station,span,azimuth,sweep in [(-51.,6.3,.25,.055),(-39.6,4.8,.72,-.067),
                                       (-32.1,5.4,-.12,.09),(-20.2,7.1,.53,-.048)]:
        along = (y-station)/span
        visible = np.exp(-along**2-2.9*(1-np.cos(angle-azimuth-sweep*(y-station))))
        exposure = np.maximum(exposure,visible)
    new_field(mesh,'External fascicular relief',exposure)
    fascicle = node('ShaderNodeAttribute')
    fascicle.attribute_name = 'External fascicular relief'
    envelope = node('ShaderNodeMixRGB')
    link(fascicle.outputs['Fac'],envelope.inputs[0])
    link(tint.outputs[0],envelope.inputs[1])
    envelope.inputs[2].default_value = (.68,.475,.288,1)
    # Narrow vasa nervorum are visible through short portions of the sheath.
    # Interpolate signed transverse distance first so their apparent diameter
    # stays submillimetric on the native triangulation.
    course=.17+.35*np.sin(.35*y+.6)+.13*np.sin(.83*y)
    transverse=relative[:,1]*np.cos(course)-relative[:,0]*np.sin(course)
    new_field(mesh,'Transverse epineurial distance',transverse)
    windows=np.maximum(np.exp(-((y+40.)/5.8)**2),.86*np.exp(-((y+25.3)/4.2)**2))
    new_field(mesh,'Visible epineurial vessel',windows*np.clip(relative[:,0]/scale,0,1))
    cross=node('ShaderNodeAttribute')
    cross.attribute_name='Transverse epineurial distance'
    absolute=node('ShaderNodeMath')
    absolute.operation='ABSOLUTE'
    link(cross.outputs['Fac'],absolute.inputs[0])
    narrow=node('ShaderNodeMapRange')
    narrow.interpolation_type='SMOOTHERSTEP'
    narrow.inputs['From Max'].default_value=.092
    narrow.inputs['To Min'].default_value=.65
    narrow.inputs['To Max'].default_value=0.
    link(absolute.outputs[0],narrow.inputs[0])
    visible=node('ShaderNodeAttribute')
    visible.attribute_name='Visible epineurial vessel'
    strength=node('ShaderNodeMath')
    strength.operation='MULTIPLY'
    link(visible.outputs['Fac'],strength.inputs[0])
    link(narrow.outputs[0],strength.inputs[1])
    vessel=node('ShaderNodeMixRGB')
    link(strength.outputs[0],vessel.inputs[0])
    link(envelope.outputs[0],vessel.inputs[1])
    vessel.inputs[2].default_value=(.31,.112,.077,1)
    link(vessel.outputs[0],shader.inputs['Base Color'])
    gloss = node('ShaderNodeMapRange')
    gloss.inputs['From Min'].default_value,gloss.inputs['From Max'].default_value = .31,.67
    gloss.inputs['To Min'].default_value,gloss.inputs['To Max'].default_value = .81,.54
    link(fibres.outputs['Fac'],gloss.inputs[0])
    link(gloss.outputs[0],shader.inputs['Roughness'])
    bump = node('ShaderNodeBump')
    bump.inputs['Strength'].default_value,bump.inputs['Distance'].default_value = .19,.000049
    link(fibres.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs[0],shader.inputs['Normal'])
    surface,relief=longitudinal_bundles(mesh,material.node_tree,y,relative[:,1],vessel.outputs[0],bump.outputs[0])
    # An oblique superficial vessel passes over a short exposed stretch.
    # Interpolate distance before thresholding to retain its fine calibre.
    along=y+34.8
    new_field(mesh,'Distance across a superficial vessel',relative[:,1]-.09+.24*along+.085*np.sin(1.4*along))
    new_field(mesh,'Length of the superficial vessel',np.exp(-(along/2.2)**2)*np.clip(relative[:,0]/scale,0,1))
    cross=node('ShaderNodeAttribute')
    cross.attribute_name='Distance across a superficial vessel'
    absolute=node('ShaderNodeMath')
    absolute.operation='ABSOLUTE'
    link(cross.outputs['Fac'],absolute.inputs[0])
    edge=node('ShaderNodeMapRange')
    edge.interpolation_type='SMOOTHERSTEP'
    edge.inputs['From Max'].default_value=.135
    edge.inputs['To Min'].default_value,edge.inputs['To Max'].default_value=.88,0.
    link(absolute.outputs[0],edge.inputs[0])
    span=node('ShaderNodeAttribute')
    span.attribute_name='Length of the superficial vessel'
    pigment=node('ShaderNodeMath')
    pigment.operation='MULTIPLY'
    link(span.outputs['Fac'],pigment.inputs[0])
    link(edge.outputs[0],pigment.inputs[1])
    branch=node('ShaderNodeMixRGB')
    branch.inputs[2].default_value=(.30,.07,.05,1)
    link(pigment.outputs[0],branch.inputs[0])
    link(surface,branch.inputs[1])
    # At short oblique stretches a deeper face of the sheath catches the light.
    # Shade these from the same cross-section as the relief below.
    theta=np.arctan2(relative[:,1],relative[:,0])
    crescent=np.maximum.reduce([
        np.exp(-((y-centre)/length)**2-((np.sin(theta)-slope*(y-centre)-level)/.41)**2)
        for centre,length,slope,level in ((-42.,2.5,.21,.35),(-37.7,1.35,-.28,-.27),
                                         (-31.9,2.15,-.23,.11),(-27.1,2.35,.23,-.13))])
    weight=.79*crescent*np.clip(relative[:,0]/scale+.23,0,1)
    new_field(mesh,'Adherent oblique epineurium',weight)
    adherent=node('ShaderNodeAttribute')
    adherent.attribute_name='Adherent oblique epineurium'
    veil=node('ShaderNodeMixRGB')
    veil.inputs[2].default_value=(.245,.138,.084,1)
    link(adherent.outputs['Fac'],veil.inputs[0])
    link(branch.outputs[0],veil.inputs[1])
    # Several curved fascicles share one sheath. Their dividing sulci change
    # both the surface normal and the pigment where the bundles separate.
    sulci=np.zeros_like(y)
    for level,phase in ((-.76,.4),(-.08,2.6),(.61,-.8),(1.63,1.4),(-1.83,-1.1)):
        course=level+.23*np.sin(.44*y+phase)+.12*np.sin(.79*y-phase)
        distance=np.arctan2(np.sin(theta-course),np.cos(theta-course))
        width=.18+.075*(.5+.5*np.cos(.48*y+phase))
        depth=.32+.68*(.5+.5*np.sin(.56*y+2*phase))
        sulci=np.maximum(sulci,depth*np.exp(-(distance/width)**2))
    new_field(mesh,'Visible fascicular sulci',sulci)
    groove=node('ShaderNodeAttribute')
    groove.attribute_name='Visible fascicular sulci'
    septum=node('ShaderNodeMixRGB')
    link(groove.outputs['Fac'],septum.inputs[0])
    link(veil.outputs[0],septum.inputs[1])
    septum.inputs[2].default_value=(.33,.16,.096,1)
    collagen=node('ShaderNodeMixRGB')
    collagen.blend_type='SCREEN'
    collagen.inputs[0].default_value=.36
    collagen.inputs[2].default_value=(.48,.45,.31,1)
    link(septum.outputs[0],collagen.inputs[1])
    contact=node('ShaderNodeAmbientOcclusion')
    contact.inputs['Distance'].default_value=.0013
    contact.samples=12
    shade=node('ShaderNodeMixRGB')
    shade.blend_type='MULTIPLY'
    shade.inputs[0].default_value=.65
    link(collagen.outputs[0],shade.inputs[1])
    link(contact.outputs['Color'],shade.inputs[2])
    # The translucent sheath scatters more ochre light at its far shoulder.
    # Follow the curved surface normal through the cutaway camera's orbit.
    angle=node('ShaderNodeLayerWeight')
    angle.inputs['Blend'].default_value=.45
    link(relief,angle.inputs['Normal'])
    shoulder=node('ShaderNodeValToRGB')
    stops=shoulder.color_ramp.elements
    for position,color in ((0.,(.89,.77,.50)),(.29,(1.,.92,.70)),
                           (.64,(.78,.54,.29)),(1.,(.51,.35,.22))):
        stop=stops[0] if position==0 else stops[-1] if position==1 else stops.new(position)
        stop.color=(*color,1.)
    link(angle.outputs['Facing'],shoulder.inputs[0])
    colour=node('ShaderNodeMixRGB')
    colour.blend_type='MULTIPLY'
    colour.inputs[0].default_value=.90
    link(shade.outputs[0],colour.inputs[1])
    link(shoulder.outputs[0],colour.inputs[2])
    link(colour.outputs[0],shader.inputs['Base Color'])
    link(relief,shader.inputs['Normal'])
    shader.inputs['Specular IOR Level'].default_value = .28
    shader.inputs['Coat Weight'].default_value = .12
    shader.inputs['Coat Roughness'].default_value = .23
    # Local flattening exposes alternating shoulders of the sheath. All
    # displacements are inward so the original pathway stays inside the canal.
    upper=.5+.5*np.cos(2*theta+.24*y)
    septal_depth=.088*(.30+.70*(.5+.5*np.sin(.73*y+.62*np.sin(.33*y))))
    radius=.012+.044*upper*(.5+.5*np.sin(.65*y+1.))+.040*weight+septal_depth*sulci
    return -(relative/scale[:,None])*radius[:,None]


def round_root_outline(mesh, world, matrix, cervical):
    # Average the registered surface over a physical neighbourhood. The source
    # has dense and sparse patches; each occupied voxel gets one equal vote.
    spacing=.30
    origin=world.min(0)-1.5
    cells=np.floor((world-origin)/spacing).astype(int)
    shape=tuple(cells.max(0)+6)
    count=np.zeros(shape)
    sums=np.zeros((*shape,3))
    index=tuple(cells.T)
    np.add.at(count,index,1.)
    np.add.at(sums,index,world)
    present=count>0
    centres=np.divide(sums,count[...,None],out=np.zeros_like(sums),where=present[...,None])
    weights=np.zeros(shape)
    values=np.zeros_like(sums)
    for a in range(-4,5):
        for b in range(-4,5):
            for c in range(-4,5):
                square=a*a+b*b+c*c
                if square>16:
                    continue
                offset=(a,b,c)
                w=np.exp(-square/8.)
                weights+=w*np.roll(present,offset,axis=(0,1,2))
                values+=w*np.roll(centres,offset,axis=(0,1,2))
    # The offset field is trilinear so no voxel edge appears on the skin.
    shifts=np.divide(values,weights[...,None],out=np.zeros_like(sums),where=(weights>0)[...,None])
    grid=origin+(np.indices(shape).transpose(1,2,3,0)+.5)*spacing
    shifts-=grid
    gridpos=(world-origin)/spacing-.5
    lo=np.floor(gridpos).astype(int)
    fraction=gridpos-lo
    delta=np.zeros_like(world)
    for offset in np.ndindex(2,2,2):
        index=tuple((lo+offset).T)
        blend=np.prod(np.where(offset,fraction,1-fraction),axis=1)
        delta+=shifts[index]*blend[:,None]
    strength=np.clip(1.15-cervical,0,1)
    delta*=np.minimum(1,.42/np.maximum(.001,np.linalg.norm(delta,axis=1)))[:,None]*strength[:,None]
    points=np.array([v.co[:] for v in mesh.vertices])+(delta*.001)@np.linalg.inv(matrix[:3,:3]).T
    mesh.vertices.foreach_set('co',np.ascontiguousarray(points,'f4').ravel())
    mesh.update()


def native_actors(scene,archive):
    graph = bpy.context.evaluated_depsgraph_get()
    enamel,shader = material('Enamel to cervical cementum',(.51,.46,.32),.32,.19)
    zone,_ = field_color(enamel,shader,'Distance from cervical margin',
                         [(0,(.38,.278,.167)),(.38,(.46,.351,.243)),
                          (.66,(.62,.549,.432)),(1,(.75,.733,.652))])
    tree = enamel.node_tree
    # Cementum scatters the broad operatory light. The enamel cap retains the
    # narrow wet reflection as it curves around the occlusal cusps.
    for socket,root_value,crown_value in [('Roughness',.61,.225),('Coat Weight',.025,.32),
                                         ('Coat Roughness',.41,.14),('Specular IOR Level',.27,.49)]:
        finish = tree.nodes.new('ShaderNodeMapRange')
        finish.interpolation_type = 'SMOOTHERSTEP'
        finish.inputs['From Min'].default_value,finish.inputs['From Max'].default_value = .18,.92
        finish.inputs['To Min'].default_value,finish.inputs['To Max'].default_value = root_value,crown_value
        tree.links.new(zone.outputs['Fac'],finish.inputs[0])
        tree.links.new(finish.outputs[0],shader.inputs[socket])
    neural,shader = material('Inferior alveolar nerve',(.57,.39,.19),.67,.035)
    shader.inputs['Subsurface Weight'].default_value = .055
    shader.inputs['Subsurface Scale'].default_value = .00043
    for name in ('ThirdMolar','Lower second molar tooth.l','Lower first molar tooth.l','Nerve2'):
        src = archive.objects[name].evaluated_get(graph)
        m = bpy.data.meshes.new_from_object(src,preserve_all_data_layers=True,depsgraph=graph)
        ob = bpy.data.objects.new('Section · '+name,m)
        scene.collection.objects.link(ob)
        ob.matrix_world = src.matrix_world.copy()
        data = np.empty(3*len(m.vertices),dtype='f4')
        m.vertices.foreach_get('co',data)
        mx = np.asarray(src.matrix_world)
        world = 1000*(data.reshape(-1,3)@mx[:3,:3].T+mx[:3,3])
        m.materials.clear()
        if name=='Nerve2':
            # Refine the actual registered triangles in place. Keep the
            # unrefined source vertices for the independent provenance check.
            import bmesh
            vertices=world.copy()
            topology=bmesh.new()
            topology.from_mesh(m)
            bmesh.ops.subdivide_edges(topology,edges=list(topology.edges),cuts=3,use_grid_fill=True)
            topology.to_mesh(m)
            topology.free()
            data=np.empty(3*len(m.vertices),dtype='f4')
            m.vertices.foreach_get('co',data)
            world=1000*(data.reshape(-1,3)@mx[:3,:3].T+mx[:3,3])
            change=epineurium(m,world,neural,shader)
            ob['maximum_sheath_relief_mm']=float(np.max(np.linalg.norm(change,axis=1)))
            ob.shape_key_add(name='Native registered nerve')
            sheath=ob.shape_key_add(name='External sheath contour',from_mix=False)
            delta=np.zeros_like(world)
            delta[:,[0,2]]=change
            local_offset=(delta*.001)@np.linalg.inv(mx[:3,:3]).T
            sheath.data.foreach_set('co',np.ascontiguousarray(data.reshape(-1,3)+local_offset,dtype='f4').ravel())
            sheath.value=1.
            m.materials.append(neural)
            nerve = ob
        else:
            if name=='ThirdMolar':
                x,y,z=world.T
                angle=np.arctan2(z-1531.75,x-30.1)
                junction=-36.8+1.12*np.sin(angle+.7)+.72*np.cos(2*angle-.45)
                cervical=(junction-y)/6.8+.5
                round_root_outline(m,world,mx,cervical)
            else:
                x,y,z=world.T
                angle=np.arctan2(y-np.median(y),x-np.median(x))
                junction=(1531.5 if 'second' in name else 1526.)+.73*np.cos(2*angle-.38)
                cervical=(z-junction)/4.7+.5
                rounded=ob.modifiers.new('Round the scanned external root contours','SUBSURF')
                rounded.levels=rounded.render_levels=2
            new_field(m,'Distance from cervical margin',np.clip(cervical,0,1))
            m.materials.append(enamel)
        for face in m.polygons:
            face.material_index = 0
            face.use_smooth = True
    return nerve,vertices


def canal_lining(scene, nerve, section, stations):
    """Carry the CT canal lip onto the curved epineurium at its actual depth."""
    from mathutils.bvhtree import BVHTree
    points=nerve.data.shape_keys.key_blocks['External sheath contour'].data
    skin=BVHTree.FromPolygons([nerve.matrix_world@p.co*1000 for p in points],
                              [tuple(p.vertices) for p in nerve.data.polygons])
    bone=BVHTree.FromPolygons(section['vertices'].tolist(),section['faces'].tolist(),all_triangles=True)
    vertices,faces,coverage,opacity=[],[],[],[]
    for side,folds in ((-1,((-48.1,2.4),(-39.6,2.95),(-29.,2.15),(-20.5,2.35))),
                       (1,((-45.2,2.7),(-32.4,2.8),(-25.6,2.3),(-16.3,3.0)))):
        previous=None
        for y in np.arange(-52.,-12.,.10):
            cx,cz=(np.interp(y,stations[:,0],stations[:,i]) for i in (1,2))
            def surface(tree,z):
                return tree.ray_cast((cx+6.,y,z),(-1,0,0),12.)[0]
            outline=[p for z in np.arange(cz-2.45,cz+2.45,.055) if (p:=surface(skin,z)) is not None]
            if len(outline)<5:
                previous=None
                continue
            lo,hi=min(p.z for p in outline),max(p.z for p in outline)
            edge=lo if side<0 else hi
            # Refine the silhouette between the two bracketing rays. The nerve is
            # curved, so using the last occupied row prints a staircase along it.
            inside,outside=edge,edge+side*.055
            for _ in range(8):
                middle=.5*(inside+outside)
                if surface(skin,middle) is None:
                    outside=middle
                else:
                    inside=middle
            edge=inside
            anchor=next((p for du in np.arange(.055,2.8,.065)
                         if (p:=surface(bone,edge+side*du)) is not None and p.x>cx-.38),None)
            if anchor is None:
                previous=None
                continue
            # Continue a short distance into the mineral. This hides the overlap
            # and lets the original section form the outside edge of the lining.
            inner_bone,outer_bone=anchor.z-side*.065,anchor.z
            for _ in range(7):
                middle=.5*(outer_bone+inner_bone)
                lip=surface(bone,middle)
                if lip is not None and lip.x>cx-.38:
                    outer_bone=middle
                else:
                    inner_bone=middle
            lip=surface(bone,outer_bone+side*.105)
            if lip is not None:
                anchor=lip.copy()
                anchor.x-=.065
            fold=max(np.exp(-1.8*((y-where)/width)**2) for where,width in folds)
            marker=1-.73*np.exp(-((y+35)/1.35)**2)
            fraction=.045+marker*fold*(.25+.085*(.5+.5*np.cos(1.1*y+side)))
            inner=edge-side*fraction*(hi-lo)
            contact=surface(skin,inner)
            roof=surface(bone,inner)
            if contact is None or (roof is not None and roof.x>contact.x+.03):
                previous=None
                continue
            first=len(vertices)
            for t in np.linspace(0,1,13):
                z=anchor.z+t*(inner-anchor.z)
                native=surface(skin,z)
                x=(1-t)*anchor.x+t*contact.x
                if native is not None:
                    x=max(x,native.x+.012)
                x+=.049*fold*np.sin(np.pi*t)**2
                vertices.append((x*.001,y*.001,z*.001))
                coverage.append(t*t*(3-2*t)*(.42+.43*fold))
                opacity.append(min(1.,max(.04,(1-t)*4))*(.67+.30*fold))
            if previous is not None:
                for i in range(12):
                    face=(previous+i,previous+i+1,first+i+1,first+i)
                    faces.append(face if side>0 else face[::-1])
            previous=first
    if not faces:
        raise ValueError('No lining could be seated against the native nerve and canal')
    mesh=bpy.data.meshes.new('Illustrated connective tissue at the unroofed canal')
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    ob=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(ob)
    mat,shader=material('Connective tissue seated between the canal wall and nerve',(.35,.21,.14),.58,.052)
    tree=mat.node_tree
    node,link=tree.nodes.new,tree.links.new
    grain=node('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value,grain.inputs['Detail'].default_value=2400.,2.2
    link(node('ShaderNodeNewGeometry').outputs['Position'],grain.inputs[0])
    tone=node('ShaderNodeValToRGB')
    tone.color_ramp.elements[0].color=(.165,.084,.057,1)
    tone.color_ramp.elements[1].color=(.37,.218,.136,1)
    link(grain.outputs['Fac'],tone.inputs[0])
    new_field(mesh,'Epineurial edge of the canal lining',coverage)
    field=node('ShaderNodeAttribute')
    field.attribute_name='Epineurial edge of the canal lining'
    tint=node('ShaderNodeMixRGB')
    link(field.outputs['Fac'],tint.inputs[0])
    link(tone.outputs[0],tint.inputs[1])
    tint.inputs[2].default_value=(.395,.262,.179,1)
    link(tint.outputs[0],shader.inputs['Base Color'])
    shader.inputs['Subsurface Weight'].default_value=.085
    shader.inputs['Subsurface Scale'].default_value=.00026
    pores=node('ShaderNodeBump')
    pores.inputs['Distance'].default_value=.000096
    pores.inputs['Strength'].default_value=.22
    link(grain.outputs['Fac'],pores.inputs['Height'])
    link(pores.outputs[0],shader.inputs['Normal'])
    new_field(mesh,'Feathered connective tissue margin',opacity)
    alpha=node('ShaderNodeAttribute')
    alpha.attribute_name='Feathered connective tissue margin'
    edge=node('ShaderNodeMixShader')
    link(alpha.outputs['Fac'],edge.inputs[0])
    link(node('ShaderNodeBsdfTransparent').outputs[0],edge.inputs[1])
    link(shader.outputs[0],edge.inputs[2])
    link(edge.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth=True
    return ob


def bone_section(scene,section):
    m = bpy.data.meshes.new('Registered DentVoxel mandibular section')
    m.from_pydata((section['vertices']*.001).tolist(),[],section['faces'].tolist())
    m.update()
    scene.collection.objects.link(bpy.data.objects.new(m.name,m))
    shell,shader = material('Cortical and trabecular bone',(.44,.35,.24),.59,.035)
    density = np.clip((section['signal']-300)/1700,0,1)
    new_field(m,'CBCT attenuation',density)
    stations = np.asarray(json.loads((HERE/'evidence/mandibular_section_fit.json').read_text())['native_canal_stations_mm'])
    vertices = section['vertices']
    centre = np.column_stack([np.interp(vertices[:,1],stations[:,0],stations[:,i]) for i in (1,2)])
    distance = np.linalg.norm(vertices[:,[0,2]]-centre,axis=1)
    canal = np.clip((3.5-distance)/1.7,0,1)
    # Follow the CT values into the unroofed canal. Its irregular inner wall
    # previously received the uniform outer cortical colour.
    new_field(m,'Section surface',np.maximum(section['section'],canal))
    new_field(m,'Canal wall mineral',canal*np.clip((density-.23)/.63,0,1))
    sig,ramp = field_color(shell,shader,'CBCT attenuation',[(0,(.10,.040,.029)),(.34,(.22,.125,.08)),
            (.57,(.38,.23,.128)),(.78,(.48,.365,.22)),(1,(.59,.50,.352))])
    tree = shell.node_tree
    cut = tree.nodes.new('ShaderNodeAttribute')
    cut.attribute_name = 'Section surface'
    mix = tree.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = (.49,.40,.29,1)
    tree.links.new(cut.outputs['Fac'],mix.inputs[0])
    tree.links.new(ramp.outputs[0],mix.inputs[2])
    wall = tree.nodes.new('ShaderNodeAttribute')
    wall.attribute_name = 'Canal wall mineral'
    chalk = tree.nodes.new('ShaderNodeMixRGB')
    chalk.inputs[2].default_value = (.61,.46,.33,1)
    tree.links.new(wall.outputs['Fac'],chalk.inputs[0])
    tree.links.new(mix.outputs[0],chalk.inputs[1])
    tree.links.new(chalk.outputs[0],shader.inputs['Base Color'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .00012
    bump.inputs['Strength'].default_value = .36
    tree.links.new(sig.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],shader.inputs['Normal'])
    m.materials.append(shell)
    for face in m.polygons:
        face.use_smooth = True


def main():
    cfg = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    output = Path(cfg['out'])
    archive = bpy.context.scene
    archive.frame_set(471)
    if cfg.get('apical_profile'):
        sys.path.insert(0,str(HERE))
        from apical_profile import install
        install()
    section = np.load(cfg['section_asset'],allow_pickle=False)
    fit = json.loads((HERE/'evidence/mandibular_section_fit.json').read_text())
    scene = bpy.data.scenes.new('Operative molar and inferior alveolar nerve')
    nerve,vertices = native_actors(scene,archive)
    fingerprint = hashlib.sha256(vertices.astype('<f4').tobytes()).hexdigest()
    if fingerprint!=fit['nerve_vertex_sha256']:
        raise ValueError('The section does not contain the fitted operative nerve')
    bone_section(scene,section)
    lining=canal_lining(scene,nerve,section,np.asarray(fit['native_canal_stations_mm']))
    world = bpy.data.worlds.new('Section field')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.066,.043,.047,1)
    world.node_tree.nodes['Background'].inputs[1].default_value = .31
    scene.world = world
    focus = Vector((.030,-.0358,1.5254))
    # Broad incident light and the warmer lateral bounce reveal the matte
    # connective tissue between the intermittently exposed bundles.
    dentition = bpy.data.collections.new('Sectioned bone and dentition')
    for actor in scene.objects:
        if actor.type=='MESH' and actor!=nerve:
            dentition.objects.link(actor)
    sheath = bpy.data.collections.new('Exposed inferior alveolar nerve')
    sheath.objects.link(nerve)
    for name,pos,watts,size,color in [
            ('Operatory softbox',(.092,-.117,1.606),.53,.05,(1,.88,.76)),
            ('Lateral fill',(.09,.04,1.55),.19,.06,(.77,.87,1)),
            ('Distal rim',(-.03,-.029,1.57),.48,.035,(1,.85,.69)),
            ('Oblique illumination of the external sheath',(.042,-.0378,1.5185),.00928,.0075,(1.,.92,.82)),
            ('Gingival bounce on the sheath',(.076,-.018,1.511),.003,.056,(1.,.87,.79))]:
        lamp = bpy.data.lights.new(name,'AREA')
        lamp.energy,lamp.size,lamp.color = watts,size,color
        if name=='Gingival bounce on the sheath':
            lamp.shape='DISK'
        light = bpy.data.objects.new(name,lamp)
        scene.collection.objects.link(light)
        light.location = pos
        light.light_linking.receiver_collection = sheath if name in ('Oblique illumination of the external sheath','Gingival bounce on the sheath') else dentition
        aim=Vector((.030,-.0358,1.5225)) if name=='Oblique illumination of the external sheath' else focus
        light.rotation_euler = (aim-light.location).to_track_quat('-Z','Y').to_euler()
    cam = bpy.data.objects.new('Lateral view of the operative tooth',bpy.data.cameras.new('Section lens'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type,cam.data.clip_start = 'PERSP',.0001
    cam.data.sensor_fit,cam.data.sensor_height = 'VERTICAL',32.
    bpy.context.window.scene = scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples,scene.cycles.use_denoising = max(32,cfg.get('samples',12)),True
    w,h = cfg.get('size',[360,640])
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage = w,h,100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.exposure = -.72
    station = min(fit['native_canal_stations_mm'],key=lambda p:abs(p[0]+35.))
    centre = Vector((station[1],station[0],station[2]))*.001
    rows = []
    for f in cfg['frames']:
        u = f/(cfg['count']-1)
        push=min(1.,u/.70)
        push=push*push*(3-2*push)
        direction=Vector((1,.32+.185*push+.055*u,.22+.055*push+.015*u)).normalized()
        distance=.065-.007*push
        target=Vector((.030,-.0358+.00043*push+.00027*u,1.5294-.0004*push))
        cam.location=target+direction*distance
        cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=cam.data.sensor_height*distance/(.048-.005*push)
        bpy.context.view_layer.update()
        if cfg['mode']=='render':
            scene.render.filepath = str(output/f'working-{f}.png')
            bpy.ops.render.render(write_still=True,scene=scene.name)
            Path(scene.render.filepath).replace(output/f'{f:04}.png')
            continue
        uv = world_to_camera_view(scene,cam,centre)
        graph = bpy.context.evaluated_depsgraph_get()
        def visible(point,actor,offset=(0,0)):
            depth=(cam.location-point).dot(direction)
            step=depth*cam.data.sensor_height/cam.data.lens/h
            shift=cam.matrix_world.to_quaternion()@Vector((*offset,0))*step
            ray=(point+shift-cam.location).normalized()
            hit,_,_,_,obj,_=scene.ray_cast(graph,cam.location,ray,distance=.15)
            if not hit or obj!=actor:
                raise ValueError(('Section landmark is occluded',f,actor.name,offset,obj))
        for offset in ((0,0),(2,0),(-2,0),(0,2),(0,-2)):
            visible(centre,nerve,offset)
        # Two native dentin landmarks just inside the separate terminal contours.
        apices=[]
        molar=scene.objects['Section · ThirdMolar']
        for anchor in ((30.65,-28.96,1533.49),(30.75,-29.90,1529.88)):
            point=Vector(anchor)*.001
            visible(point,molar)
            pos=world_to_camera_view(scene,cam,point)
            apices.append((round(pos.x*w,2),round((1.-pos.y)*h,2)))
        marker = dict(label='아래이틀신경',side='right',x=uv.x*540,y=(1-uv.y)*960)
        rows.append(dict(f=f,original=471,can_reuse=False,depths=[],gaps=[],tissue_gap=None,leader=marker,molar_apices_px=apices))
    if cfg['mode']=='audit':
        receipt = dict(native_nerve_sha256=fingerprint,source_frame=471,visible_native_nerve_poses=len(rows),
                       section_asset_sha256=cfg['section_sha256'],jacobian_range=section['jacobian_range'].tolist(),
                       clinical_source='DentVoxel v4 case 0008. Label 2 and raw CBCT attenuation, adapted to the operative anatomy.',
                       max_outline_adjustment_mm=float(section['max_outline_adjustment_mm']),
                       illustrated_canal_lining_faces=len(lining.data.polygons),
                       external_sheath_relief_bound_mm=math.ceil(1000*nerve['maximum_sheath_relief_mm'])/1000,
                       illustrated_sheath_vertices=len(nerve.data.vertices),dot_surface_probes_per_pose=5,
                       sheath_material='Illustrated epineurial fibres and superficial vessels follow the registered native centreline.')
        (output/'geometry.json').write_text(json.dumps(dict(frames=rows,excluded=EXCLUDED,nerve_section=receipt),ensure_ascii=False))


if __name__=='__main__':
    main()
