"""Seat the lingual wound margin below the adjacent molar's occlusal table."""
import math

import bpy
import numpy as np


def smooth(value):
    value=max(0.,min(1.,value))
    return value*value*(3-2*value)


def expose_neighbour():
    molar=bpy.data.objects['Lower second molar tooth.l']
    tooth=np.array([molar.matrix_world@v.co for v in molar.data.vertices])*1000
    low,high=tooth.min(axis=0),tooth.max(axis=0)
    centre=(low+high)/2
    radii=(high-low)/2
    cervix=high[2]-.33*(high[2]-low[2])
    def weight(x,y):
        radial=math.hypot((x-centre[0])/radii[0],(y-centre[1])/radii[1])
        # Keep the buccal incision and distal support outside the depression.
        return smooth((1.18-radial)/.45)*smooth((28.85-x)/1.25)*smooth((-41.0-y)/1.30)
    bed=bpy.data.objects['Alveolar bed, cortical rim and contiguous vestibule']
    bounds=[]
    for name in (bed.name,'Lingual gingiva • wound margin','Continuous epithelium ahead of scalpel',
                 'Attached buccal flap • deforming wound lip'):
        obj=bpy.data.objects[name]
        if not obj.data.shape_keys:
            obj.shape_key_add(name='Basis',from_mix=False)
        basis=obj.data.shape_keys.reference_key
        collar=obj.shape_key_add(name='Lingual cuff registered to the adjacent crown',from_mix=False)
        inverse=obj.matrix_world.inverted()
        for src,dst in zip(basis.data,collar.data):
            dst.co=src.co
            point=obj.matrix_world@src.co
            x,y,z=point*1000
            drop=weight(x,y)*max(0.,z-cervix)
            if drop<=.001:
                continue
            if obj==bed:
                bounds.append(list(point*1000))
            point.z-=drop*.001
            dst.co=inverse@point
            if obj==bed:
                bounds.append(list(point*1000))
        collar.value=1.
    if not bounds:
        raise ValueError('The occlusal cuff did not intersect the authored socket')
    region=np.array(bounds)
    return (bed,region.min(axis=0)-2,region.max(axis=0)+2),weight
