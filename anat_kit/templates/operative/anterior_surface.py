"""Optical transitions and the interproximal gingiva on the registered anterior teeth."""
import math

def vary_roughness(tree,shader,noise,minimum,maximum):
    bounds=tree.nodes.new('ShaderNodeMapRange')
    bounds.inputs['To Min'].default_value=minimum
    bounds.inputs['To Max'].default_value=maximum
    tree.links.new(noise.outputs['Fac'],bounds.inputs['Value'])
    tree.links.new(bounds.outputs[0],shader.inputs['Roughness'])


def shade_tooth_neck(tooth, textured=False, exposed_root=False):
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
    if textured:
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
        if name=='Base Color' and exposed_root:
            grain=node('ShaderNodeTexNoise')
            grain.inputs['Scale'].default_value=2.7
            grain.inputs['Detail'].default_value=2.5
            link(coordinate.outputs['Object'],grain.inputs['Vector'])
            ivory=node('ShaderNodeValToRGB')
            ivory.color_ramp.elements[0].color=(.48,.34,.19,1)
            ivory.color_ramp.elements[1].color=(.77,.63,.43,1)
            link(grain.outputs['Fac'],ivory.inputs[0])
            link(ivory.outputs[0],mix.inputs[2])
        link(zone.outputs[0],mix.inputs[0])
        link(mix.outputs[0],original)




def gingival_shader(gum, textured=False):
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
    if textured:
        vary_roughness(tree,bs,grain,.35,.55)
        bs.inputs['Coat Weight'].default_value=.12
    return mat



def seat_papilla(gum):
    # Continue the photographed facial gingiva into the scanned interproximal
    # space. The untreated underside forms a bright flat ledge between incisors.
    seated=gum.shape_key_add(name='Facial interdental papilla at the central incisors')
    for point in seated.data:
        x,y,z=point.co
        weight=math.exp(-((x+3.95)/1.12)**2-((y+.9)/2.6)**2-((z-.95)/3.1)**2)
        point.co.x-=.60*weight
        point.co.y-=.32*weight
        point.co.z-=1.20*weight
    seated.value=1.
