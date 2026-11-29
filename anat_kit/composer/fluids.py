"""Inside Blender: what every fluid material gets, so no fluid is a flat sheet of one colour (owner's draft of 29 Nov: the reflux surge).

    body(material, scale)   depth mottling in the colour, ripples that catch the lights, and a pale rim where the surface turns away

Both scene builders pass every fluid they make through here; a fluid made any other way is the defect.
A fluid that is blood is made with blood=True and carries material['blood'], which the blood gate (tagpass.py, gates/blood.py) measures.
"""
import bpy


def body(mat, scale=1., mottle=.45, ripple=.5, rim=.38, blood=False):
    nt = mat.node_tree; nodes = nt.nodes; link = nt.links.new
    bs = nodes.get('Principled BSDF')
    colour = bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
    coords = nodes.new('ShaderNodeTexCoord')
    deep = nodes.new('ShaderNodeTexNoise'); deep.inputs['Scale'].default_value = .09 / scale; deep.inputs['Detail'].default_value = 4; link(coords.outputs['Object'], deep.inputs['Vector'])
    shade = nodes.new('ShaderNodeMapRange'); link(deep.outputs['Fac'], shade.inputs[0]); shade.inputs['From Min'].default_value = .3; shade.inputs['From Max'].default_value = .7
    shade.inputs['To Min'].default_value = 1 - mottle; shade.inputs['To Max'].default_value = 1 + .35 * mottle
    dark = nodes.new('ShaderNodeMixRGB'); dark.blend_type = 'MULTIPLY'; dark.inputs[0].default_value = 1.
    if colour: link(colour, dark.inputs[1])
    else: dark.inputs[1].default_value = bs.inputs['Base Color'].default_value
    grey = nodes.new('ShaderNodeCombineColor'); [link(shade.outputs[0], grey.inputs[k]) for k in range(3)]; link(grey.outputs[0], dark.inputs[2])
    facing = nodes.new('ShaderNodeLayerWeight'); facing.inputs['Blend'].default_value = .35
    edge = nodes.new('ShaderNodeMath'); edge.operation = 'MULTIPLY'; link(facing.outputs['Facing'], edge.inputs[0]); edge.inputs[1].default_value = rim
    pale = nodes.new('ShaderNodeMixRGB'); link(edge.outputs[0], pale.inputs[0]); link(dark.outputs[0], pale.inputs[1]); pale.inputs[2].default_value = (1., .98, .86, 1)
    link(pale.outputs[0], bs.inputs['Base Color'])
    if bs.inputs['Emission Color'].is_linked: link(pale.outputs[0], bs.inputs['Emission Color'])
    wave = nodes.new('ShaderNodeTexNoise'); wave.inputs['Scale'].default_value = .32 / scale; wave.inputs['Detail'].default_value = 2.5; link(coords.outputs['Object'], wave.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = ripple; bump.inputs['Distance'].default_value = 1.4 * scale; link(wave.outputs['Fac'], bump.inputs['Height'])
    if bs.inputs['Normal'].is_linked: link(bs.inputs['Normal'].links[0].from_socket, bump.inputs['Normal'])
    link(bump.outputs[0], bs.inputs['Normal'])
    bs.inputs['Coat Weight'].default_value = max(bs.inputs['Coat Weight'].default_value, .9); bs.inputs['Roughness'].default_value = min(bs.inputs['Roughness'].default_value, .08)
    mat['fluid_body'] = True
    if blood: mat['blood'] = True        # read by tagpass.py: the screen share of blood is measured from this tag, not from colour
    return mat
