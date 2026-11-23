"""Rest the superior root obliquely on the gauze to show its apex and section together."""
import math
from pathlib import Path
import runpy

import bpy
from mathutils import Quaternion,Vector


def footprint(mesh,rotation):
    points = [rotation@v.co for v in mesh.vertices]
    return Vector(((min(p.x for p in points)+max(p.x for p in points))*.5,
                   (min(p.y for p in points)+max(p.y for p in points))*.5,min(p.z for p in points)))


def place():
    objects = bpy.data.objects
    upper = objects['Retrieved superior root segment']
    lower = objects['Retrieved inferior root segment']
    seated = lower.rotation_quaternion@Quaternion((0,1,0),math.radians(160))
    tilt = Quaternion((0,1,0),math.radians(130))@Quaternion((1,0,0),math.radians(28))
    rest = objects.new('Oblique presentation on the gauze',None)
    bpy.context.scene.collection.objects.link(rest)
    rest.rotation_mode,rest.rotation_quaternion = 'QUATERNION',tilt
    rest.location = footprint(upper.data,seated)-footprint(upper.data,seated@tilt)
    attitude = upper.constraints.new('COPY_ROTATION')
    attitude.target,attitude.owner_space,attitude.target_space = rest,'LOCAL','LOCAL'
    attitude.mix_mode = 'AFTER'
    support = upper.parent.constraints.new('COPY_LOCATION')
    support.target,support.owner_space,support.target_space = rest,'LOCAL','LOCAL'
    support.use_offset = True


place()
runpy.run_path(str(Path(__file__).with_name('posterior_field.py')),run_name='__main__')
