"""What happens in the scene on one frame of the master's clock: the strip lifted behind the elevator, the kerf behind the splitter, the roll and pull in the
hemostat, the skin's shape keys and material values, and each instrument posed with its tip on the tissue (episodes/anat_ingrown/production/anim.py, state() and
strip_shape(), unchanged except that the view mode comes from the caller). Needs bpy.

    apply(frame, mode)   mode is 'ext', 'sect', 'surg' or 'sect2'; returns the timeline dict
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from . import geo as K
from .geo import sstep
from .timeline import tl, ramp, path, L, ysurf, unit, STRIP_C, SEAM_Y, A_EL, A_SP, A_HE, A_AP, D_A, D_B, P_A, P_B

MM = .001
S = bpy.context.scene
O = bpy.data.objects


def keyv(name, key, v):
    O[name].data.shape_keys.key_blocks[key].value = v

def hide(ob, h):
    ob.hide_render = h
    for c in ob.children_recursive: c.hide_render = h

def set_coll(name, hidden):
    for ob in bpy.data.collections[name].objects: ob.hide_render = hidden

def nodeval(mat_name, name, v):
    bpy.data.materials[mat_name].node_tree.nodes[name].outputs[0].default_value = v

def pose(tip, zdir, hint=(0, 1, 0), xdir=None, spin=0.):
    """4x4 placing a tool whose tip is its origin and whose long axis is +Z. hint is the wanted +Y, or xdir the wanted +X."""
    z = unit(zdir)
    if xdir is not None:
        x = np.asarray(xdir, float); x = unit(x - x.dot(z) * z); y = np.cross(z, x)
    else:
        x = unit(np.cross(hint, z)); y = np.cross(z, x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    return Matrix.Translation(V(tip) * MM) @ m @ Matrix.Rotation(spin, 4, 'Z')

def about_z(angle, cx, cy):
    c = V((cx, cy, 0)) * MM
    return Matrix.Translation(c) @ Matrix.Rotation(angle, 4, 'Z') @ Matrix.Translation(-c)

# ------------------------------------------------------------------ state
_BASE = {}
def strip_shape(name, t, f):
    """Lift behind the elevator, the kerf behind the splitter, then the roll and pull in the hemostat."""
    ob = O[name]; me = ob.data
    if name not in _BASE:
        a = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a); _BASE[name] = a.reshape(-1, 3).astype(float) / MM
    P = _BASE[name].copy(); x, y, z = P[:, 0].copy(), P[:, 1].copy(), P[:, 2]
    if name.endswith('section'):
        ang = math.radians(-2.2) * t['pulse']
    else:
        lifted = sstep(t['el_z'] - 1.5, t['el_z'] + 2.5, z) * t['lift'] * (1 - .45 * ramp(f, 390, 404))
        ang = math.radians(8.) * lifted * (1 - ramp(f, 578, 590))
    dx, dy = x - K.SEAM, y - SEAM_Y
    x = K.SEAM + dx * np.cos(ang) - dy * np.sin(ang); y = SEAM_Y + dx * np.sin(ang) + dy * np.cos(ang)
    if not name.endswith('section'):
        k = sstep(t['cut_z'], t['cut_z'] + 1.6, z) if f >= 441 else 0.
        gap = .30 + .22 * ramp(f, 446, 520)
        x = x + gap * k; y = y - .10 * k
        y = y - .30 * t['bite'] * np.exp(-((z - t['sp_z'] - 3.5) / 3.5) ** 2) * (405 <= f < 538)   # the plate gives under the closing blade
        if f >= 578:
            a = t['rock']; dx, dy = x - STRIP_C[0], y - STRIP_C[1]
            x = STRIP_C[0] + dx * math.cos(a) - dy * math.sin(a); y = STRIP_C[1] + dx * math.sin(a) + dy * math.cos(a)
            y = y + 1.4 * ramp(f, 578, 600) + 16 * t['pull']; z = z + 60 * t['pull']; x = x + 6 * t['pull']
    me.vertices.foreach_set('co', (np.stack([x, y, z], 1) * MM).astype('f').ravel()); me.update()

def apply(f, mode):
    t = tl(f)
    field = mode in ('ext', 'surg')
    set_coll('FIELD', not field); set_coll('SECT', field); set_coll('TOOLS', True)
    O['Distal phalanx (BodyParts3D FJ3182)'].hide_render = True
    # The skin's shader values belong to the frame, not to the frames rendered before it in this Blender session: the cut views show the same skin,
    # so a dissolve's incoming plate (a fresh session) and the plate that takes over from it (after the field frames) must agree.
    nodeval('Prepared toe skin', 'ooze', t['ooze']); nodeval('Prepared toe skin', 'blood', t['blood']); nodeval('Prepared toe skin', 'phenol', t['phenol'])
    if not field:
        O['Nail strip section'].hide_render = mode == 'sect2'
        strip_shape('Nail strip section', t, f)
        nodeval('Transverse section of the toe', 'throb', .72 + .28 * t['pulse'] if mode == 'sect' else .62)
        return t
    after = f >= 810
    for k in ('press', 'cuticle', 'tent', 'tentcut', 'wheal1', 'wheal2', 'settle'): keyv('Toe', k, t[k])
    nodeval('Nail plate', 'cutz', t['cut_z'] if f >= 441 else 99.); nodeval('Nail plate', 'cutblood', t['cutblood']); nodeval('Prepared toe skin', 'ooze', t['ooze']); nodeval('Prepared toe skin', 'blood', t['blood']); nodeval('Prepared toe skin', 'phenol', t['phenol'])
    strip_shape('Nail strip', t, f); O['Nail strip'].hide_render = f >= 650
    # elevator
    el = O['Elevator']
    if f < 70:
        tip = np.array((8.75 + .9 * t['hook_press'], ysurf(8.6, 3.) + 1.5 - .5 * t['hook_press'], 3.2))
        off = 62 * (1 - ramp(f, 0, 11)) + 70 * ramp(f, 52, 66)
        el.matrix_world = pose(tip + A_EL * off, A_EL); hide(el, False)
    elif 294 <= f < 404:
        ysul = lambda z: float(K.bed_y(8.3, z)) + .25
        tip = path(f, [(308, (3.0, ysurf(3.0, -6.2) + .9, float(K.z_prox(3.0)) + .5)), (330, (7.9, ysurf(7.9, -5.2) + .7, float(K.z_prox(7.9)) + .5)),
                       (342, (8.35, ysul(7.0) + .2, 7.0)), (385, (8.35, ysul(-5.0), -5.0))])
        if f < 308: tip = tip + A_EL * 70 * (1 - ramp(f, 294, 308))
        if f >= 385: tip = tip + A_EL * 80 * ramp(f, 385, 402) + np.array((0, 3 * ramp(f, 385, 392), 0))
        el.matrix_world = pose(tip, A_EL); hide(el, False)
    # syringe
    sy = O['Syringe']
    if 180 <= f < 294:
        if f < 250:
            tip = P_A - D_A * 6 * (ramp(f, 196, 206) - ramp(f, 238, 248)) + D_A * 95 * (1 - ramp(f, 181, 196)); d = D_A
        else:
            u = ramp(f, 248, 262); d = unit(L(D_A, D_B, u))
            tip = L(P_A, P_B, u) + np.array((0, 9 * math.sin(math.pi * u), 0)) - d * 6 * (ramp(f, 260, 267) - ramp(f, 281, 286)) + d * 130 * ramp(f, 283, 294)
        sy.matrix_world = pose(tip, d); hide(sy, False)
        O['Plunger'].matrix_local = Matrix.Translation((0, 0, (54 - t['plunger']) * MM))
    # nail splitter
    sp = O['Splitter']
    if 405 <= f < 538:
        z = t['sp_z']; zc = min(z, K.Z_FREE)
        tip = np.array((K.SEAM, float(K.bed_y(K.SEAM, max(zc, -7.))) + .13 + .03 * max(z - K.Z_FREE, 0), z))
        sp.matrix_world = pose(tip, A_SP); hide(sp, False)
        O['Splitter blade pivot'].matrix_local = Matrix.Translation((0, 0, 21.5 * MM)) @ Matrix.Rotation(math.radians(t['sp_open']), 4, 'X')
    # hemostat
    he = O['Hemostat']
    if 544 <= f < 650:
        tip = np.array((STRIP_C[0] + .1, STRIP_C[1] + .25, .8)) + A_HE * 85 * (1 - ramp(f, 544, 566))
        m = pose(tip, A_HE, xdir=(-.12, 1, 0))
        if f >= 578:
            lift = V((6 * t['pull'], 1.4 * ramp(f, 578, 600) + 16 * t['pull'], 60 * t['pull'])) * MM
            m = Matrix.Translation(lift) @ about_z(t['rock'], *STRIP_C) @ m
        he.matrix_world = m; hide(he, False)
        for nm, sgn in (('near', 1), ('far', -1)):
            O['Hemostat ' + nm].matrix_local = Matrix.Translation((0, 0, 22 * MM)) @ Matrix.Rotation(sgn * math.radians(t['he_open'] / 2), 4, 'Y')
    # phenol applicator
    ap = O['Applicator']
    if 662 <= f < 792:
        z = t['ap_z']; x = 6.5
        tip = np.array((x, float(K.bed_y(x, max(z, -7.))) + 2.1, z)) + A_AP * (95 * (1 - ramp(f, 662, 682)) + 110 * ramp(f, 764, 790))
        ap.matrix_world = pose(tip, A_AP, spin=math.radians(4.5 * max(0, f - 700))); hide(ap, False)
    return t

