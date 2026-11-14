"""Direction-matching retarget of CMU BVH (cgspeed conversion) onto an MPFB 'default' rig.
Each mapped MPFB bone is aimed along the world direction of its CMU bone; body yaw comes from the hip line, root
position from the CMU hips. Twist is not transferred (CMU twist is noisy anyway). Feet are re-grounded per frame."""
import bpy, math
from mathutils import Vector, Matrix

MAP = [('LowerBack', ['root', 'spine05', 'spine04']), ('Spine', ['spine03', 'spine02']), ('Spine1', ['spine01']),
       ('Neck', ['neck01', 'neck02']), ('Neck1', ['neck03']), ('Head', ['head'])]
for s, S in (('L', 'Left'), ('R', 'Right')):
    MAP += [(s + 'HipJoint', ['pelvis.' + s]), (S + 'UpLeg', ['upperleg01.' + s, 'upperleg02.' + s]),
            (S + 'Leg', ['lowerleg01.' + s, 'lowerleg02.' + s]), (S + 'Foot', ['foot.' + s]),
            (S + 'Shoulder', ['clavicle.' + s]), (S + 'Arm', ['upperarm01.' + s, 'upperarm02.' + s]),
            (S + 'ForeArm', ['lowerarm01.' + s, 'lowerarm02.' + s]), (S + 'Hand', ['wrist.' + s])]
SRC = sorted({m[0] for m in MAP} | {'Hips', 'LeftUpLeg', 'RightUpLeg', 'LeftHand', 'RightHand'})
UP = Vector((0, 0, 1))


def sample(path, frames):
    """-> {src_frame: {'dir': {bone: Vector}, 'pos': {bone: Vector}}} in source world space (z up)"""
    bpy.ops.import_anim.bvh(filepath=path, axis_forward='-Z', axis_up='Y', rotate_mode='NATIVE', update_scene_fps=False, use_fps_scale=False)
    a = bpy.context.object; S = bpy.context.scene; out = {}
    keep = S.frame_current
    for sf in sorted(set(frames)):
        S.frame_set(int(sf)); d, p = {}, {}
        for n in SRC:
            b = a.pose.bones[n]; h = a.matrix_world @ b.head; t = a.matrix_world @ b.tail
            d[n] = (t - h).normalized(); p[n] = h
        out[sf] = {'dir': d, 'pos': p}
    S.frame_set(keep)
    bpy.data.objects.remove(a, do_unlink=True)
    return out


def facing(smp):
    left = (smp['pos']['LeftUpLeg'] - smp['pos']['RightUpLeg']); left.z = 0; left.normalize()
    return left.cross(UP), left


class Clip:
    """a sampled source range mapped to world: rotate so the source facing at ref matches `face`, scale, place hips at `at`"""
    def __init__(self, data, ref, face, at, scale):
        self.d = data; f0, _ = facing(data[ref]); a = math.atan2(face[1], face[0]) - math.atan2(f0.y, f0.x)
        self.R = Matrix.Rotation(a, 3, 'Z'); self.s = scale; self.h0 = data[ref]['pos']['Hips'].copy(); self.at = Vector(at)

    def world(self, sf):
        smp = self.d[sf]; R = self.R
        hips = self.at + R @ ((smp['pos']['Hips'] - self.h0) * self.s); hips.z = smp['pos']['Hips'].z * self.s
        dirs = {n: (R @ v).normalized() for n, v in smp['dir'].items()}
        _, left = facing(smp); left = R @ left
        hands = {s: self.at + R @ ((smp['pos'][s + 'Hand'] - self.h0) * self.s) for s in ('Left', 'Right')}
        for s in hands: hands[s].z = smp['pos'][s + 'Hand'].z * self.s
        return hips, dirs, left, hands


def apply(rig, aim, wpos, hips, dirs, left, ground=0.075):
    """pose `rig` (MPFB default) from world-space source data; returns nothing, leaves rig posed (not keyed)"""
    VL = bpy.context.view_layer
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0)
    yaw = math.atan2(left.y, left.x); rig.rotation_euler = (0, 0, yaw)
    root_rest = rig.data.bones['root'].head_local
    rig.location = hips - Matrix.Rotation(yaw, 3, 'Z') @ root_rest
    VL.update()
    for src, dst in MAP:
        for n in dst:
            if n in rig.pose.bones: aim(rig, n, dirs[src])
    # re-ground: lowest foot head sits at `ground`
    VL.update()
    lo = min(wpos(rig, 'foot.L').z, wpos(rig, 'foot.R').z)
    rig.location.z += ground - lo
    VL.update()
