"""Describe bur tracks and freshly exposed dentin in tooth-local metres."""
photograph = None


def bur_finish(tree, position, shader, color, lateral, feed):
    if photograph is not None:
        from photographic_dentin import apply_photo
        apply_photo(tree,position,shader,color,photograph)
        return
    node, link = tree.nodes.new, tree.links.new
    grain = node('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 1950
    grain.inputs['Detail'].default_value = 3
    link(position, grain.inputs['Vector'])
    # The same cutter follows the contact path. Slight changes in feed and
    # depth leave overlapping arcs across the sidewall, spaced about 0.24 mm.
    along = node('ShaderNodeVectorMath')
    along.operation = 'DOT_PRODUCT'
    along.inputs[1].default_value = lateral
    link(position, along.inputs[0])
    axial = node('ShaderNodeVectorMath')
    axial.operation = 'DOT_PRODUCT'
    axial.inputs[1].default_value = feed
    link(position, axial.inputs[0])
    bend = node('ShaderNodeMath')
    bend.operation = 'MULTIPLY'
    bend.inputs[1].default_value = 3200
    link(axial.outputs['Value'], bend.inputs[0])
    arc = node('ShaderNodeMath')
    arc.operation = 'SINE'
    link(bend.outputs[0], arc.inputs[0])
    phase = node('ShaderNodeMath')
    phase.operation = 'MULTIPLY_ADD'
    phase.inputs[1].default_value = 26000
    link(along.outputs['Value'], phase.inputs[0])
    link(arc.outputs[0], phase.inputs[2])
    jitter = node('ShaderNodeMath')
    jitter.operation = 'MULTIPLY_ADD'
    jitter.inputs[1].default_value = 3.1
    link(grain.outputs['Fac'], jitter.inputs[0])
    link(phase.outputs[0], jitter.inputs[2])
    furrow = node('ShaderNodeMath')
    furrow.operation = 'COSINE'
    link(jitter.outputs[0], furrow.inputs[0])
    height = node('ShaderNodeMath')
    height.operation = 'MULTIPLY_ADD'
    height.inputs[1].default_value = .23
    link(furrow.outputs[0], height.inputs[0])
    link(grain.outputs['Fac'], height.inputs[2])
    # Retain the parent material's depth shading and any real canal mask.
    tint = node('ShaderNodeValToRGB')
    stops = tint.color_ramp.elements
    stops[0].position, stops[0].color = .18, (.48, .39, .26, 1)
    stops[1].position, stops[1].color = .78, (.99, .94, .83, 1)
    link(height.outputs[0], tint.inputs[0])
    mix = node('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = .76
    link(color, mix.inputs[1])
    link(tint.outputs[0], mix.inputs[2])
    link(mix.outputs[0], shader.inputs['Base Color'])
    bump = node('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .36
    bump.inputs['Distance'].default_value = .000055
    link(height.outputs[0], bump.inputs['Height'])
    for socket in ('Normal', 'Coat Normal'):
        link(bump.outputs[0], shader.inputs[socket])
    shader.inputs['Roughness'].default_value = .51
