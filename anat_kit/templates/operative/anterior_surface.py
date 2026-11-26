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
    # Incisal third: thinner enamel reads cooler and slightly grey against the
    # warmer body. Faint horizontal perikymata break the uniform ceramic gloss.
    low=min(v.co.z for v in tooth.data.vertices)
    edge=node('ShaderNodeMapRange')
    edge.interpolation_type='SMOOTHSTEP'
    edge.inputs['From Min'].default_value=low+2.6
    edge.inputs['From Max'].default_value=low+.2
    link(xyz.outputs['Z'],edge.inputs[0])
    amount=node('ShaderNodeMath')
    amount.operation='MULTIPLY'
    amount.inputs[1].default_value=.34
    link(edge.outputs[0],amount.inputs[0])
    cool=node('ShaderNodeMixRGB')
    cool.inputs[2].default_value=(.60,.63,.66,1)
    colour=shader.inputs['Base Color']
    link(colour.links[0].from_socket,cool.inputs[1])
    link(amount.outputs[0],cool.inputs[0])
    link(cool.outputs[0],colour)
    lines=node('ShaderNodeTexWave')
    lines.wave_type='BANDS'
    lines.bands_direction='Z'
    lines.inputs['Scale'].default_value=2.4
    lines.inputs['Distortion'].default_value=4.5
    lines.inputs['Detail'].default_value=2
    link(coordinate.outputs['Object'],lines.inputs['Vector'])
    growth=node('ShaderNodeBump')
    growth.inputs['Distance'].default_value=.02
    growth.inputs['Strength'].default_value=.03
    link(lines.outputs['Fac'],growth.inputs['Height'])
    normal=shader.inputs['Normal']
    if normal.is_linked:
        link(normal.links[0].from_socket,growth.inputs['Normal'])
    link(growth.outputs['Normal'],normal)




def gingival_shader(gum, textured=False):
    """Wet keratinised gingiva: matte stippled epithelium under a smooth saliva film.

    The inherited relief put broad creases under a satin coat, which read as dry
    leather. Stipple is now sub-millimetre, the film has its own smooth normal so
    highlights stay small and sharp, and colour runs from a pale free margin
    through coral attached gingiva to redder alveolar mucosa.
    """
    mat=gum.data.materials[0]
    tree=mat.node_tree
    node,link=tree.nodes.new,tree.links.new
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    coord=node('ShaderNodeTexCoord')
    def detach(key):
        for old in list(bs.inputs[key].links):
            tree.links.remove(old)
    # Orange-peel stipple, about 0.35 mm across, fading into smooth mucosa.
    cells=node('ShaderNodeTexVoronoi')
    cells.feature='SMOOTH_F1'
    cells.inputs['Scale'].default_value=2.3
    cells.inputs['Smoothness'].default_value=.6
    link(coord.outputs['Object'],cells.inputs['Vector'])
    grain=node('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value=.55
    grain.inputs['Detail'].default_value=4
    link(coord.outputs['Object'],grain.inputs['Vector'])
    xyz=node('ShaderNodeSeparateXYZ')
    link(coord.outputs['Object'],xyz.inputs[0])
    attached=node('ShaderNodeMapRange')          # 1 on attached gingiva, 0 on mucosa
    attached.interpolation_type='SMOOTHSTEP'
    attached.inputs['From Min'].default_value=9.5
    attached.inputs['From Max'].default_value=6.0
    link(xyz.outputs['Z'],attached.inputs[0])
    depth=node('ShaderNodeMath')
    depth.operation='MULTIPLY'
    depth.inputs[1].default_value=.55
    link(attached.outputs[0],depth.inputs[0])
    stipple=node('ShaderNodeBump')
    stipple.invert=True
    stipple.inputs['Distance'].default_value=.07
    link(depth.outputs[0],stipple.inputs['Strength'])
    link(cells.outputs['Distance'],stipple.inputs['Height'])
    swell=node('ShaderNodeBump')
    swell.inputs['Distance'].default_value=.12
    swell.inputs['Strength'].default_value=.16
    link(grain.outputs['Fac'],swell.inputs['Height'])
    link(swell.outputs['Normal'],stipple.inputs['Normal'])
    detach('Normal')
    link(stipple.outputs['Normal'],bs.inputs['Normal'])
        # The saliva film bridges most of each dimple, so its highlight breaks into
    # small glints without turning into a mirror of the softbox.
    film=node('ShaderNodeBump')
    film.invert=True
    film.inputs['Distance'].default_value=.07
    film.inputs['Strength'].default_value=.22
    link(cells.outputs['Distance'],film.inputs['Height'])
    link(swell.outputs['Normal'],film.inputs['Normal'])
    detach('Coat Normal')
    link(film.outputs['Normal'],bs.inputs['Coat Normal'])
    for key,value in (('Roughness',.50),('Coat Weight',.30),('Coat Roughness',.15),('Coat IOR',1.34),
                      ('Subsurface Weight',.36)):
        detach(key)
        bs.inputs[key].default_value=value
    bs.inputs['Subsurface Radius'].default_value=(1.0,.36,.2)
    vary_roughness(tree,bs,grain,.44,.60)
    # Zonal colour over the inherited mottling.
    base=bs.inputs['Base Color']
    inherited=base.links[0].from_socket if base.is_linked else None
    zone=node('ShaderNodeValToRGB')
    zone.color_ramp.elements[0].color=(.34,.045,.05,1)     # alveolar mucosa
    zone.color_ramp.elements[1].color=(.50,.135,.13,1)       # attached gingiva
    link(attached.outputs[0],zone.inputs[0])
    mottled=node('ShaderNodeMixRGB')
    mottled.blend_type='MULTIPLY'
    mottled.inputs[0].default_value=.55
    link(zone.outputs[0],mottled.inputs[1])
    if inherited:
        link(inherited,mottled.inputs[2])
    else:
        mottled.inputs[2].default_value=base.default_value
    lift=node('ShaderNodeMixRGB')
    lift.blend_type='MIX'
    lift.inputs[0].default_value=.30
    link(mottled.outputs[0],lift.inputs[1])
    link(zone.outputs[0],lift.inputs[2])
    detach('Base Color')
    link(lift.outputs[0],base)
    return mat



def mucosal_lining(obj):
    """Smooth wet lip and vestibular mucosa in place of the inherited coarse relief."""
    mat=obj.data.materials[0]
    tree=mat.node_tree
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    for key in ('Normal','Coat Normal','Roughness','Coat Weight','Coat Roughness'):
        for old in list(bs.inputs[key].links):
            tree.links.remove(old)
    coord=tree.nodes.new('ShaderNodeTexCoord')
    fold=tree.nodes.new('ShaderNodeTexNoise')
    fold.inputs['Scale'].default_value=.22
    fold.inputs['Detail'].default_value=3
    tree.links.new(coord.outputs['Object'],fold.inputs['Vector'])
    relief=tree.nodes.new('ShaderNodeBump')
    relief.inputs['Distance'].default_value=.25
    relief.inputs['Strength'].default_value=.18
    tree.links.new(fold.outputs['Fac'],relief.inputs['Height'])
    tree.links.new(relief.outputs['Normal'],bs.inputs['Normal'])
    tree.links.new(relief.outputs['Normal'],bs.inputs['Coat Normal'])
    vary_roughness(tree,bs,fold,.36,.50)
    bs.inputs['Coat Weight'].default_value=.38
    bs.inputs['Coat Roughness'].default_value=.12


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
