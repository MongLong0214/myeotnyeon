"""Roll the exterior of the released root into view while its elevator stays lateral."""
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path

from mathutils import Matrix,Quaternion,Vector


def view_rotation(camera):
    # Direct the real longitudinal axis toward the bottom left of the field.
    # Turn the cut shoulder partly away so the convex cementum and apex remain visible.
    view = camera.matrix_world.to_quaternion()
    angle = math.radians(-125)
    axis = view@Vector((math.cos(angle),math.sin(angle),.24)).normalized()
    eye = view@Vector((0,0,1))
    normal = Quaternion(axis,math.radians(-55))@(eye-axis*eye.dot(axis)).normalized()
    return Matrix((axis.cross(normal),axis,normal)).transposed().to_quaternion()


@lru_cache(maxsize=1)
def fitted_offsets():
    path = Path(__file__).with_name('evidence')/'lateral_root_purchase.json'
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='27f556548d5e5f057e37bf2274a8366b7f39567473bee38ba0e4577f6cb8ac57':
        raise ValueError('The lateral root purchase changed')
    return dict(json.loads(raw)['native_clock_world_offsets_mm'])


def carry(camera,clock,weight,original,handle,legacy,shift,root):
    current = original.to_quaternion()
    rotation = current.slerp(view_rotation(camera),weight)
    pivot = handle.translation
    centre = sum((Vector(v) for v in root.bound_box),Vector())/8
    seated = original@centre
    destination = pivot+legacy@(seated-pivot)+shift
    location = destination-rotation@centre
    # The full spatula and stem were fitted together in world millimetres.
    # The normal delivery preflight remeasures the contact on every rendered pose.
    adjustment = Vector(fitted_offsets()[clock])*.001
    return (clock,location,rotation),(clock,pivot+shift+adjustment,legacy@handle.to_quaternion())
