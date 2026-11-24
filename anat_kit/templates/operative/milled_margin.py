"""Feather the measured lateral cortical lip into its attached bony substrate."""
import json
from pathlib import Path

import bpy
import numpy as np


def dress(cap):
    path=Path(__file__).with_name('evidence')/'lateral_cortical_margin.json'
    fit=json.loads(path.read_text())
    keys=cap.data.shape_keys
    basis=keys.reference_key
    nx,ny=fit['grid_xy']
    margin=np.asarray(fit['final_shave_mm']).reshape(ny,nx)*.001
    if len(basis.data)!=nx*ny*2:
        raise ValueError('Unknown cortical surface grid')
    # A strip reaches its final thickness behind the passing bur. Use its
    # existing time course, and advance one strip for the last distal station.
    for band in range(8):
        stroke=keys.key_blocks[f'Milled cortical window {band+1}']
        for j in range(ny):
            y=basis.data[j*nx].co.y*1000
            lane=np.clip((y+45.6)*7/10.2+.8,0,7)
            influence=max(0.,1-abs(lane-band))
            if influence:
                for i in range(nx):
                    stroke.data[j*nx+i].co.z-=float(influence*margin[j,i])
    cap['cortical_edge_relief_mm']=float(margin.max()*1000)
    bed=bpy.data.objects['Alveolar bed, cortical rim and contiguous vestibule']
    for material in (cap.data.materials[0],bed.data.materials[0]):
        cut_texture(material,cap)


def cut_texture(material, cap):
    """Carry the registered donor texture into the narrow exposed cortical edge."""
    tree=material.node_tree
    node,link=tree.nodes.new,tree.links.new
    # Both the shelf and the underlying periosteum use this same mineral branch.
    mineral=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED' and
                 abs(n.inputs['Subsurface Scale'].default_value-.00058)<.000001)
    finish=next(edge.to_node for edge in mineral.outputs[0].links if edge.to_node.type=='MIX_SHADER')
    margin=finish.inputs[0].links[0].from_node
    margin.inputs['From Min'].default_value=.87
    margin.inputs['From Max'].default_value=1.035
    color=mineral.inputs['Base Color'].links[0].from_socket
    exposure=color.node.inputs[0].links[0].from_socket
    normal=mineral.inputs['Normal'].links[0].from_socket
    density=normal.node.inputs['Height'].links[0].from_socket

    def multiply(a,b):
        val=node('ShaderNodeMath')
        val.operation='MULTIPLY'
        for socket,arg in zip(val.inputs,(a,b)):
            if isinstance(arg,float):
                socket.default_value=arg
            else:
                link(arg,socket)
        return val.outputs[0]

    def ramp(src,lo,hi,low,high):
        val=node('ShaderNodeMapRange')
        val.interpolation_type='SMOOTHERSTEP'
        for socket,arg in zip(list(val.inputs)[1:5],(lo,hi,low,high)):
            socket.default_value=arg
        link(src,val.inputs[0])
        return val.outputs[0]

    def tint(a,b,fraction):
        mix=node('ShaderNodeMixRGB')
        for socket,arg in zip(mix.inputs,(fraction,a,b)):
            if isinstance(arg,(float,tuple)):
                socket.default_value=arg
            else:
                link(arg,socket)
        return mix.outputs[0]

    coord=node('ShaderNodeTexCoord')
    coord.object=cap
    pit=node('ShaderNodeTexVoronoi')
    pit.inputs['Scale'].default_value=1710.
    link(coord.outputs['Object'],pit.inputs[0])
    pores=multiply(ramp(pit.outputs['Distance'],.095,.31,1.,0.),ramp(density,.12,.84,.96,.47))
    units=node('ShaderNodeVectorMath')
    units.operation='MULTIPLY'
    units.inputs[1].default_value=(1900,760,1620)
    link(coord.outputs['Object'],units.inputs[0])
    cut=node('ShaderNodeTexWave')
    cut.wave_type,cut.bands_direction='BANDS','Y'
    for key,value in [('Scale',1.7),('Distortion',5.4),('Detail Scale',.38),('Detail',2.)]:
        cut.inputs[key].default_value=value
    link(units.outputs[0],cut.inputs[0])
    striae=multiply(ramp(cut.outputs['Fac'],.57,.90,0.,1.),exposure)
    compact=tint((.64,.515,.365,1),(.83,.71,.56,1),density)
    grain=tint(color,compact,.52)
    # The lower attenuation recesses retain a little vascular pigment.
    vascular=multiply(ramp(density,.24,.45,.23,0.),exposure)
    damp=tint(grain,(.39,.14,.083,1),vascular)
    grooves=tint(damp,(.37,.26,.14,1),multiply(.125,striae))
    link(tint(grooves,(.25,.065,.037,1),multiply(.81,pores)),mineral.inputs['Base Color'])
    relief=node('ShaderNodeMath')
    relief.operation='SUBTRACT'
    link(multiply(.29,striae),relief.inputs[0])
    link(pores,relief.inputs[1])
    bump=node('ShaderNodeBump')
    bump.inputs['Distance'].default_value,bump.inputs['Strength'].default_value=.000095,.44
    link(relief.outputs[0],bump.inputs['Height'])
    link(normal,bump.inputs['Normal'])
    link(bump.outputs[0],mineral.inputs['Normal'])
    for key,value in [('Subsurface Weight',.029),('Roughness',.47),('Coat Weight',.12),('Coat Roughness',.27)]:
        mineral.inputs[key].default_value=value
