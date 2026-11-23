"""Blend the distal mucosal fold and carry marginal blood on the native gingiva."""
import math
import bpy

from marginal_blood import coat


def shape_retromolar_fold():
    pad = bpy.data.objects['Retromolar mucosal fold']
    matrix = pad.matrix_world
    inverse = matrix.inverted()
    # The distal end encloses the incision. Its lateral end ran through the
    # overlying cheek at the first extraction camera and exposed polygon edges.
    for vertex in pad.data.vertices:
        point = matrix @ vertex.co
        t = min(1.,max(0.,(point.x-.032)/.005))
        point.z -= .0023*t*t*(3-2*t)
        vertex.co = inverse @ point
    pad.data.update()


def lay_reflected_flap():
    flap = bpy.data.objects['Attached buccal flap • deforming wound lip']
    key = flap.data.shape_keys.key_blocks['Buccal reflection, attached at base']
    if len(key.data)!=33*89:
        raise ValueError('Unregistered reflected flap grid')
    # The old cross-section doubled back across itself at rows 10–18. Keep
    # the faces, free edge and attachment while easing the folded profile.
    for j in range(89):
        s = j/88
        free, attached = key.data[j].co.copy(), key.data[24*89+j].co.copy()
        blend = .67*math.sin(math.pi*s)**.62
        for i in range(1,24):
            u = i/24
            point = free.lerp(attached,u)
            point.z += .0007*math.sin(math.pi*u)*(.63+.36*math.sin(math.tau*s+.8))
            vertex = key.data[i*89+j]
            vertex.co = vertex.co.lerp(point,blend)


def coat_margins():
    objects = bpy.data.objects
    for name,indices in [('Lingual gingiva • wound margin',range(6,10)),
                         ('Attached buccal flap • deforming wound lip',range(1,6))]:
        tissue = objects[name]
        liquids = [objects[f'FLIP margin • {i}'] for i in indices]
        meniscus = objects.get('Moving blood meniscus on '+name)
        if meniscus:
            liquids.append(meniscus)
        sources = []
        for wet in liquids:
            # The downstream conformity modifier reads the gum itself. Sample
            # the original fluid cache here to keep the dependency one-way.
            raw = wet.copy()
            raw.name = 'Original marginal fluid for '+wet.name
            bpy.context.scene.collection.objects.link(raw)
            sources.append(raw)
            for obj in (wet,raw):
                for ray in ('camera','shadow','glossy','transmission','diffuse','volume_scatter'):
                    setattr(obj,'visible_'+ray,False)
        coat(tissue,sources,'Marginal blood on '+name,.00057)


def clear_specimen():
    # Both jaws keep their measured purchase through placement. Shorten the
    # retraction after release so the clear count occupies most of the shot.
    for suffix in ('','.001'):
        arm = bpy.data.objects['Specimen forceps articulating arm'+suffix]
        ad = arm.animation_data
        curves = ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
        release = 1+20*45.68
        for curve in curves:
            if curve.data_path != 'location':
                continue
            for key in curve.keyframe_points:
                if key.co.x <= release+.001:
                    continue
                for coord in (key.co,key.handle_left,key.handle_right):
                    coord.x = release+.49*(coord.x-release)
            curve.update()
