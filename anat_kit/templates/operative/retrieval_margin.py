"""Keep the reflected lingual cuff curved and soften the adjacent socket crest."""
import math

import bpy
from mathutils import Vector
from lingual_attachment import seat_margin


def shape_open_margin(bed):
    bank = bpy.data.objects['Lingual gingiva • wound margin']
    shape = bank.data.shape_keys.key_blocks['Lingual margin in the open socket']
    thickness = bank.vertex_groups['Taper at the exposed lingual edge']
    # Turn the first two millimetres back toward the inner wound, with a
    # shallower bend near the distal end where the cuff remains attached.
    for j in range(1,88):
        s=j/88
        span=math.sin(math.pi*s)**.95
        roll=span*(.71+.25*math.cos(math.tau*s-.6))
        for i in range(14):
            u=i/32
            index=89*i+j
            free=math.exp(-(u/.16)**2)
            arch=math.exp(-((u-.103)/.074)**2)
            shape.data[index].co += Vector((-.00062*roll*free,.00023*free*span*math.sin(3*math.pi*s),
                                           roll*(.00123*arch-.00102*free)))
            taper=1-free*span*(.33+.24*math.sin(3*math.pi*s-.7))
            thickness.add([index],thickness.weight(index)*taper,'REPLACE')
    backbone=bed.data.shape_keys.reference_key
    if len(backbone.data)!=128*15:
        raise ValueError('Unknown ring topology on the posterior alveolar crest')
    crest=bed.shape_key_add(name='Rounded exposed alveolar crest',from_mix=False)
    # Keep the tool-bearing floor and basal rings in their native positions.
    # Lower only short peaks. All underlying support points keep their XY.
    for row in range(3,11):
        weight=math.sin(math.pi*(row-2)/9)
        for j in range(128):
            index=128*row+j
            z=backbone.data[index].co.z
            around=sum(w*backbone.data[row*128+(j+k)%128].co.z
                       for k,w in ((-4,.09),(-2,.24),(0,.34),(2,.24),(4,.09)))
            crest.data[index].co.z += weight*min(0,max(-.00026,around-z))
    crest.value=1.
    seat_margin(bank, bed)
