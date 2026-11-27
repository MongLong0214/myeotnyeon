"""One operative field on the body: skin, an incision through its layers, blood, drape and instruments.

    blender -b --factory-startup -P field.py -- JOBS.json

JOBS.json is a list of {shot, seed, u, push, out, size, samples, look, library}. Shot types:
exterior (prepared skin), incision (blade opening the skin), cut (retracted wound),
contact (forceps on the wound edge) and section (cutaway through the layers).
Every look value comes from anat_kit/look; this file owns geometry and staging only.
Units are millimetres: +Y out of the body, +Z along the incision, +X across it.
Each job also writes <out>.json with the instrument contact gap and deepest penetration.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
sys.path.insert(0, str(KIT / 'look'))
sys.path.insert(0, str(KIT / 'library'))
import load
import shading

HALF, SPAN, THICK = 22., 95., 30.   # incision half-length, half-extent of the modelled skin, slab thickness
NX, NZ = 150, 180
SHOTS = {'exterior': dict(open=0., reach=0., cam=(190, 58, 0)), 'incision': dict(open=.10, reach=.55, cam=(125, 42, 25)),
         'cut': dict(open=1., reach=1., cam=(105, 62, -15)), 'contact': dict(open=.85, reach=1., cam=(78, 36, 40)),
         'section': dict(open=.9, reach=1., cam=(100, 12, 0))}


def variant(seed, spread=0.):
    """What differs between cases: the patient, the room and the photographer.
    `spread` widens the range to that of unrelated photographers: framing, exposure, flash, swab."""
    wide = np.random.default_rng(5000 + seed)
    extra = dict(scale=float(np.exp(wide.uniform(-.75, .75) * spread)), exposure=float(wide.normal(0, .6) * spread),
                 flash=bool(wide.random() < .35 * spread), gauze=bool(wide.random() < .5 * spread),
                 key_elevation=float(wide.uniform(-22, 22) * min(spread, 1.)), pale=float(wide.uniform(0, .55) * min(spread, 1.)))
    rng = np.random.default_rng(seed)
    return dict(extra, tone=('light', 'medium', 'deep', 'light', 'medium')[seed % 5],
                drape=((.10, .34, .42), (.12, .40, .22), (.16, .30, .55), (.42, .55, .52), (.06, .25, .30))[seed % 5],
                key_azimuth=float(rng.uniform(0, 360)), width=float(rng.uniform(8, 13)), depth=float(rng.uniform(9, 15)),
                cam_azimuth=float(rng.uniform(-18, 18)), cam_elevation=float(rng.uniform(-6, 8)), cam_distance=float(rng.uniform(.88, 1.2)),
                curve=float(rng.uniform(.0012, .004)), prep=float(rng.uniform(.3, .9)), stain=float(rng.uniform(.25, .8)),
                aim=(float(rng.uniform(-4, 4)), float(rng.uniform(-6, 6))), phase=float(rng.uniform(0, 50)))


def lattice(phase, x, z, scale):
    """Smooth value noise in -1..1, the same for a given phase on every run."""
    out = np.zeros_like(x)
    for octave, weight in ((1, .6), (2.1, .3), (4.3, .1)):
        out += weight * np.sin(x * scale * octave + phase * octave) * np.cos(z * scale * octave * 1.31 + phase * 1.7 + octave)
    return out


class Field:
    def __init__(self, v, open_, reach, cut_z=None):
        self.v, self.open, self.cut_z = v, open_, cut_z
        self.tip = -HALF + 2 * HALF * reach            # the blade has reached z = tip

    def half_width(self, z):
        inside = np.clip(1 - (z / HALF) ** 2, 0, 1) ** .75 * (z < self.tip + 1e-6)
        taper = np.clip((self.tip - z) / 5., 0, 1) ** .6   # the wound closes onto the blade
        return self.v['width'] * self.open * inside * taper

    def depth(self, z):
        return self.v['depth'] * np.clip(1 - (z / HALF) ** 4, 0, 1) * np.clip((self.tip - z) / 3., 0, 1) * min(1., .35 + self.open)

    def body(self, x, z):
        return -self.v['curve'] * x * x - self.v['curve'] * .4 * z * z + .5 * lattice(self.v['phase'], x, z, .035)

    def surface(self, x, z):
        """Height of the tissue surface at (x, z): skin outside the wound, walls and floor inside."""
        a, d = self.half_width(z), self.depth(z)
        q = np.clip(np.abs(x) / np.maximum(a, 1e-6), 0, 1)
        inside = (np.abs(x) < a)
        rough = lattice(self.v['phase'] + 9, x * 3, z, .4) * .5
        hole = -d * (1 - q ** 3) + rough * (1 - q ** 3) * np.clip(d / 4, 0, 1)
        lip = .7 * self.open * np.exp(-np.maximum(np.abs(x) - a, 0) / 2.2) * (a > .05)
        return self.body(x, z) + np.where(inside, hole, lip)

    def grid(self):
        """Columns crowd the wound edge so that steep walls stay smooth."""
        z = np.linspace(self.cut_z if self.cut_z is not None else -SPAN, SPAN, NZ)
        w = np.linspace(-1, 1, NX)
        Z, W = np.meshgrid(z, w, indexing='ij')
        a = self.half_width(Z)
        inner = np.abs(W) < .5
        q = np.abs(W) / .5
        x_in = a * (1 - (1 - q) ** 2)
        x_out = a + (SPAN - a) * np.clip((np.abs(W) - .5) / .5, 0, 1) ** 2.2
        X = np.sign(W) * np.where(inner, x_in, x_out)
        Y = self.surface(X, Z)
        lay = np.where(np.abs(X) < a - 1e-6, self.body(X, Z) - Y, -1.)
        return X, Y, Z, lay


def mesh(name, X, Y, Z, lay, mats, face_mat):
    n, m = X.shape
    me = bpy.data.meshes.new(name)
    verts = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i = np.arange(n * m).reshape(n, m)
    faces = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    for mat in mats:
        me.materials.append(mat)
    quad_lay = (lay[:-1, :-1] + lay[:-1, 1:] + lay[1:, 1:] + lay[1:, :-1]) / 4
    me.polygons.foreach_set('material_index', np.asarray(face_mat(quad_lay), dtype='int32').ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
    att = me.attributes.new('lay', 'FLOAT', 'POINT')
    att.data.foreach_set('value', np.maximum(lay, 0).ravel().astype('float32'))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build_tissue(f, look, line):
    X, Y, Z, lay = f.grid()
    mats = [shading.skin(look, f.v['tone'], f.v['prep'], line, f.v['stain'] * min(1., f.open * 3)), shading.wound(look)]
    mesh('Tissue', X, Y, Z, lay, mats, lambda q: q > .12)
    a, d = float(f.half_width(np.array(0.))), float(f.depth(np.array(0.)))
    if f.open > 0:
        # Blood lies level in the deepest part of the wound; in a fresh slit it fills the cut to the brim.
        z = np.linspace(max(-HALF, f.cut_z or -HALF), min(f.tip, HALF), 90)
        w = np.linspace(-1, 1, 24)
        Zb, Wb = np.meshgrid(z, w, indexing='ij')
        Xb = Wb * f.half_width(Zb) * (.98 if f.open < .3 else .8)
        level = f.body(0 * Zb, Zb) - f.depth(Zb) * (.12 if f.open < .3 else .93 if f.cut_z is not None else .86)
        level += (1 - Wb ** 2) * .25 + .12 * lattice(f.v['phase'] + 3, Xb, Zb, .5)
        keep = level > f.surface(Xb, Zb) - .05
        mesh('Blood', Xb, np.where(keep, level, f.surface(Xb, Zb) - .4), Zb, np.zeros_like(Xb), [shading.blood(look)], lambda q: q * 0)
    if f.cut_z is not None:
        # Cutaway face: the layers in profile under the true surface outline.
        x = np.unique(np.concatenate([X[0], np.linspace(-SPAN, SPAN, 240)]))
        t = np.linspace(0, 1, 90) ** 1.6
        Xc, Tc = np.meshgrid(x, t, indexing='ij')
        zc = np.full_like(Xc, f.cut_z)
        top = f.surface(Xc, zc)
        Yc = top + (-THICK - top) * Tc
        mesh('Section', Xc, Yc, zc, f.body(Xc, zc) - Yc, [shading.wound(look, 'Section face', flat=True)], lambda q: q * 0)


def build_gauze(f, look):
    """A folded swab lying beside the wound, as in most operative photographs."""
    side = 1 if f.v['aim'][0] >= 0 else -1
    u = np.linspace(-1, 1, 60)
    U, W = np.meshgrid(u, u, indexing='ij')
    X = side * (f.v['width'] + 19 + 13 * U) + 2 * lattice(f.v['phase'] + 40, U * 30, W * 30, .09)
    Z = -8 + 17 * W + 2 * lattice(f.v['phase'] + 41, W * 30, U * 30, .08)
    Y = f.surface(X, Z) + 1.2 + 1.1 * (1 + lattice(f.v['phase'] + 42, X, Z, .35)) * np.clip(1 - np.maximum(np.abs(U), np.abs(W)) ** 6, 0, 1)
    mesh('Gauze', X, Y, Z, np.zeros_like(X), [shading.cloth(look, (.86, .86, .82), 'Gauze', threads=9., stain=.9)], lambda q: q * 0)


def build_drape(f, look):
    """A fenestrated drape: rings run outward from a rounded opening, so its edge is smooth."""
    theta = np.linspace(0, 2 * np.pi, 220)
    t = np.linspace(0, 1, 70)
    T, A = np.meshgrid(t, theta, indexing='ij')
    c, s_ = np.cos(A), np.sin(A)
    d = look['dressing']
    edge = (np.abs(c / 34.) ** 4 + np.abs(s_ / 52.) ** 4) ** -.25 * (1 + .03 * np.sin(3 * A + f.v['phase'])) * d['opening']
    R = edge + 280 * T ** 1.7
    X, Z = R * c, R * s_
    Y = f.body(np.clip(X, -SPAN, SPAN), np.clip(Z, -SPAN, SPAN)) + .5 + 2.2 * np.clip(T * 12, 0, 1)
    Y += d['folds'] * np.clip(T * 6, 0, 1) * (2.5 * lattice(f.v['phase'] + 20, X, Z, .03) + 1.2 * lattice(f.v['phase'] + 31, X * .2, Z, .11))
    mesh('Drape', X, Y, Z, np.zeros_like(X), [shading.cloth(look, tuple(c + (.78 - c) * f.v['pale'] for c in f.v['drape']))], lambda q: q * 0)


def place(obj, tip, direction, roll=0.):
    """Library instruments have the tip at the origin and the length along +Z."""
    d = Vector(direction).normalized()
    obj.matrix_world = Matrix.Translation(tip) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')


def instruments(f, shot, look, library):
    """Return the placed objects and the point each one is meant to touch."""
    cat = load.catalog()
    path = load.blend(cat)[0] if library else None
    placed = []
    if shot == 'incision' and path:
        z = f.tip
        tip = Vector((0, float(f.surface(np.array(0.), np.array(z - .6))) + .05, z))
        blade = load.append(cat['assets']['scalpel_15']['objects'], path)
        for ob in blade:
            bpy.context.scene.collection.objects.link(ob)
            place(ob, tip, (0, math.sin(math.radians(38)), math.cos(math.radians(38))), math.radians(90))
        placed.append(('scalpel_15', blade, tip))
    if shot == 'contact' and path:
        a = float(f.half_width(np.array(2.)))
        edge = Vector((a, float(f.surface(np.array(a + .4), np.array(2.))), 2.))
        leaves = load.append(cat['assets']['tissue_forceps_adson']['objects'], path)
        length = cat['assets']['tissue_forceps_adson']['dims']['overall_length']
        for ob in leaves:
            bpy.context.scene.collection.objects.link(ob)
            pts = np.array([v.co[:] for v in ob.data.vertices])
            near = pts[pts[:, 2] < 2.]
            side = int(np.argmax(np.abs(near.mean(0)[:2])))           # the axis along which the leaves spring apart
            off = near.mean(0)[side]
            close = math.atan2(off - math.copysign(1.1, off), length)   # close each leaf about the heel onto 2.2 mm of tissue
            hinge = Matrix.Translation((0, 0, length)) @ Matrix.Rotation(close if side == 1 else -close, 4, 'X' if side == 1 else 'Y') @ Matrix.Translation((0, 0, -length))
            ob.data.transform(hinge)
            place(ob, edge + Vector((0, .2, 0)), (.62, .70, .35), math.radians(90 if side == 1 else 0))
        placed.append(('tissue_forceps_adson', leaves, edge))
    for _, group, _ in placed:
        for ob in group:
            for slot in ob.material_slots:
                if slot.material:
                    shading.worn_steel(look, slot.material)
    return placed


def contact_report(f, placed):
    """Gap between each instrument and the point it works on, and how far any vertex sinks into tissue."""
    rows = {}
    bpy.context.view_layer.update()
    for name, group, point in placed:
        pts = np.array([(ob.matrix_world @ v.co)[:] for ob in group for v in ob.data.vertices])
        below = f.surface(pts[:, 0], pts[:, 2]) - pts[:, 1]
        # A blade works inside its own cut, down to the planned depth; anything else rests on the surface.
        rows[name] = dict(contact_gap_mm=round(float(np.linalg.norm(pts - np.array(point[:]), axis=1).min()), 3),
                          penetration_mm=round(float(max(below.max(), 0.)), 3),
                          allowed_mm=round(f.v['depth'], 3) if name.startswith('scalpel') else .5)
    return rows


def render(job):
    for block in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.worlds):
        for item in list(block):
            block.remove(item)
    sc = bpy.context.scene
    sc.unit_settings.scale_length = .001
    look = shading.recipe(job.get('look'))
    v = variant(job.get('seed', 0), look['cases']['spread'])
    shot = job['shot']
    look['rig']['exposure'] += v['exposure']
    look['rig']['flash'] = look['rig']['flash'] or v['flash']
    look['rig']['key'] = dict(look['rig']['key'], elevation=look['rig']['key']['elevation'] + v['key_elevation'])
    look['dressing']['gauze'] = look['dressing']['gauze'] or v['gauze']
    stage, u = SHOTS[shot], job.get('u', 1.)
    opened = stage['open'] * (u if shot == 'cut' else 1.)
    reach = stage['reach'] * (.25 + .75 * u if shot == 'incision' else 1.)
    f = Field(v, opened, reach, cut_z=0. if shot == 'section' else None)
    build_tissue(f, look, line=.8 if shot in ('exterior', 'incision') else 0.)
    build_drape(f, look)
    if look['dressing']['gauze'] and shot != 'exterior':
        build_gauze(f, look)
    placed = instruments(f, shot, look, job.get('library', True))
    distance, elevation, azimuth = stage['cam']
    target = Vector((v['aim'][0] * .5, -4 if shot in ('cut', 'section') else 0, v['aim'][1] if shot != 'section' else 0))
    if shot == 'incision':
        target.z += f.tip - 6
    if shot == 'contact':
        target += Vector((float(f.half_width(np.array(2.))), 0, 2))
    direction = Vector(shading.polar(azimuth - 90 + v['cam_azimuth'] * (.4 if shot == 'section' else 1), elevation + v['cam_elevation']))
    beside_lens = (direction + Vector((.08, .10, 0))).normalized()
    shading.rig(look, v['key_azimuth'], target=target, hdri=load.WORK / 'anat_kit/assets/studio_small_09_2k.exr', lens=tuple(beside_lens))
    size = job.get('size', (540, 960))
    shading.engine(look, [round(n * look['render']['supersample']) for n in size], job.get('samples'))
    shading.camera(look, target + direction * distance * v['cam_distance'] * v['scale'] * job.get('push', 1.), target)
    sc.render.filepath = job['out']
    bpy.ops.render.render(write_still=True)
    Path(job['out']).with_suffix('.json').write_text(json.dumps(dict(shot=shot, seed=job.get('seed', 0), u=u, instruments=contact_report(f, placed))))


if __name__ == '__main__':
    for job in json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text()):
        if not Path(job['out']).is_file():
            render(job)
