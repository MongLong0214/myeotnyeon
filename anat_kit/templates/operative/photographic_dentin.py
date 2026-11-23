"""Sample the exposed dentin of Ahmed's longitudinal tooth section in object space."""
import bpy
import numpy as np


def sampled_patch(path, bounds):
    name = 'Ahmed dentin · luminance and surface detail'
    existing = bpy.data.images.get(name)
    if existing:
        return existing
    source = bpy.data.images.load(path, check_existing=True)
    source.colorspace_settings.name = 'Non-Color'
    width, height = source.size
    pixels = np.empty(width*height*4, np.float32)
    source.pixels.foreach_get(pixels)
    x0,y0,x1,y1 = bounds
    rgb = pixels.reshape(height,width,4)[height-y1:height-y0,x0:x1,:3]
    light = rgb @ np.array([.2126,.7152,.0722], np.float32)
    low,high = np.percentile(light,[3,97])
    if high-low < .05:
        raise ValueError('No photographic detail in the registered dentin sample')
    pigment = np.clip((light-low)/(high-low),0,1)
    padded = np.pad(pigment,2,mode='edge')
    ny,nx = pigment.shape
    average = sum(padded[y:y+ny,x:x+nx] for y in range(5) for x in range(5))/25
    channels = np.ones((ny,nx,4),np.float32)
    channels[:,:,0] = pigment
    channels[:,:,1] = np.clip(.5+2*(pigment-average),0,1)
    image = bpy.data.images.new(name,nx,ny,float_buffer=True,is_data=True)
    image.pixels.foreach_set(channels.ravel())
    image.update()
    return image


def apply_photo(tree, position, shader, color, image):
    node, link = tree.nodes.new, tree.links.new
    scale = node('ShaderNodeVectorMath')
    scale.operation = 'SCALE'
    scale.inputs['Scale'].default_value = 330
    link(position,scale.inputs[0])
    sample = node('ShaderNodeTexImage')
    sample.image, sample.extension = image, 'MIRROR'
    sample.projection, sample.projection_blend = 'BOX', .32
    link(scale.outputs[0],sample.inputs['Vector'])
    channels = node('ShaderNodeSeparateColor')
    link(sample.outputs['Color'],channels.inputs[0])
    # Preserve the dark registered canal and the depth of the swept groove.
    lift = node('ShaderNodeGamma')
    lift.inputs['Gamma'].default_value = .60
    link(color,lift.inputs['Color'])
    mineral = node('ShaderNodeHueSaturation')
    mineral.inputs['Saturation'].default_value = .60
    link(lift.outputs[0],mineral.inputs['Color'])
    ivory = node('ShaderNodeValToRGB')
    ivory.color_ramp.elements[0].color = (.61,.53,.39,1)
    ivory.color_ramp.elements[1].color = (.98,.95,.85,1)
    link(channels.outputs['Red'],ivory.inputs[0])
    tint = node('ShaderNodeMixRGB')
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = .76
    link(mineral.outputs[0],tint.inputs[1])
    link(ivory.outputs[0],tint.inputs[2])
    link(tint.outputs[0],shader.inputs['Base Color'])
    bump = node('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .25
    bump.inputs['Distance'].default_value = .000047
    link(channels.outputs['Green'],bump.inputs['Height'])
    for socket in ('Normal','Coat Normal'):
        link(bump.outputs[0],shader.inputs[socket])
    for name,value in [('Roughness',.39),('Coat Weight',.17),('Coat Roughness',.23),
                       ('Subsurface Weight',.16),('Subsurface Scale',.00056)]:
        shader.inputs[name].default_value = value
