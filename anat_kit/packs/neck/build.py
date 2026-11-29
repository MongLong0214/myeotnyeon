# Stage C (fast, every draft): rig + materials + animation + camera + light. usage: Blender -b neck_solids.blend -P build.py  -> neck.blend
import sys, os, json, math
sys.path.insert(0, '/Users/isaac/projects/verdict-kr/work/anat_kit/blender')
import bpy
from kit import *; from kit_spine import *
HERE = os.path.dirname(bpy.data.filepath); EP = json.load(open(HERE + '/episode.json')); INFO = json.load(open(HERE + '/disc_info.json'))
sc = bpy.context.scene; FPS = EP['fps']; NF = int(FPS * EP['duration']); sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1
X_CUT = 0.001
BODIES = ['Vertebra T1', 'Vertebra C7', 'Vertebra C6', 'Vertebra C5', 'Vertebra C4', 'Vertebra C3', 'Axis (C2)', 'Atlas (C1)', 'Skull']
B = [D.objects[n] for n in BODIES]
# ---------------- materials
for o in D.objects:
    if o.type == 'MESH':
        for i, m in enumerate(o.data.materials):
            if m and m.name.startswith('BoneBase'): pass
# cord / roots / muscles
def tissue(name, col, rough=0.45, sss=0.25, ghost=False):
    m, nt, out, p = newmat(name); p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = rough
    p.inputs['Subsurface Weight'].default_value = sss; p.inputs['Subsurface Scale'].default_value = 0.002; p.inputs['Subsurface Radius'].default_value = (1.0, 0.5, 0.3)
    p.inputs['Coat Weight'].default_value = 0.25; p.inputs['Coat Roughness'].default_value = 0.2
    noise_bump(nt, p, 1200, 0.1, 0.0001)
    em = nt.nodes.new('ShaderNodeValue'); em.name = 'Emit'; nt.links.new(em.outputs[0], p.inputs['Emission Strength']); p.inputs['Emission Color'].default_value = HIGHLIGHT
    g = ghostable(nt, out, p.outputs[0], 'Ghost', 0.0, 1.0) if ghost else None
    if not ghost: nt.links.new(p.outputs[0], out.inputs['Surface'])
    return m, em
mCord, _ = tissue('Cord', (0.93, 0.89, 0.72, 1), 0.5, 0.2, ghost=True)
fadeC = add_fade(mCord)
mRoot, eRoot = tissue('RootMat', (1.0, 0.78, 0.12, 1), 0.4, 0.1)
mMus, eMus = tissue('Muscle', (0.52, 0.12, 0.10, 1), 0.38, 0.35, ghost=True)
mLine, nt, out, p = newmat('CurveLineMat'); p.inputs['Base Color'].default_value = HIGHLIGHT; p.inputs['Emission Color'].default_value = HIGHLIGHT
eLine = nt.nodes.new('ShaderNodeValue'); eLine.outputs[0].default_value = 1.6; nt.links.new(eLine.outputs[0], p.inputs['Emission Strength'])
ghostable(nt, out, p.outputs[0], 'Ghost', 0.0, 1.0); fadeL = add_fade(mLine)
for f, v in ((0, 1.0), (470, 1.0), (500, 0.0), (740, 0.0), (775, 1.0)): vkey(fadeL, f, v)
fLine = add_fade_simple = None
for n in ('SpinalCord',): setmat(D.objects[n], mCord)
for n in ('SpinalRoots', 'SpinalGanglia'): setmat(D.objects[n], mRoot)
MUS = [o for o in D.objects if o.type == 'MESH' and any(k in o.name for k in ('Splenius', 'Semispinalis', 'Levator', 'trapezius', 'Spinalis', 'Longus', 'Sternocleido', 'Rhomboid'))]
fadeM = add_fade(mMus)
for o in MUS: setmat(o, mMus); o.hide_render = False
# hook: the cervical cut faces glow amber at the start (the C-curve is the subject), fading out by f110
mTC, vTC = tint_material(D.materials['Trabecular'], name='TrabC')
for n in ('Axis (C2)', 'Vertebra C3', 'Vertebra C4', 'Vertebra C5', 'Vertebra C6', 'Vertebra C7'):
    o = D.objects[n]; i = [m.name if m else '' for m in o.data.materials].index('Trabecular'); o.data.materials[i] = mTC
for f, v in ((0, 0.9), (45, 0.9), (110, 0.0)): vkey(vTC, f, v)
# ---------------- rig
jp = [Vector((0, INFO[t]['yc'], INFO[t]['zm'])) for t in ('C7T1', 'C6C7', 'C5C6', 'C4C5', 'C3C4', 'C2C3')] + [Vector((0, 0.012, 1.5335)), Vector((0, 0.015, 1.5535))]
chain = FKChain(B, jp)
for o in D.objects:
    if o.name.startswith('Rim_'):
        nm = o.name[4:].replace('_', ' '); tgt = [b for b in B if b.name.replace(' ', '_') == o.name[4:]]
        if tgt: FKChain._parent(o, tgt[0])
        elif nm == 'Mandible': FKChain._parent(o, D.objects['Skull'])
FKChain._parent(D.objects['Mandible'], D.objects['Skull'])
for o in D.objects:
    if o.name.startswith('Rim_Mandible'): FKChain._parent(o, D.objects['Skull'])
# discs: hooks to the vertebra above / below, weights from the ray-measured height inside the gap
up_lo = {'C2C3': ('Axis (C2)', 'Vertebra C3'), 'C3C4': ('Vertebra C3', 'Vertebra C4'), 'C4C5': ('Vertebra C4', 'Vertebra C5'), 'C5C6': ('Vertebra C5', 'Vertebra C6'), 'C6C7': ('Vertebra C6', 'Vertebra C7'), 'C7T1': ('Vertebra C7', 'Vertebra T1')}
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
BULGE = {}
for tag, (un, ln) in up_lo.items():
    U, L = D.objects[un], D.objects[ln]; bu, bl = world_bvh(U), world_bvh(L); zm = INFO[tag]['zm']; yc = INFO[tag]['yc']
    for pre in ('Disc_', 'Nuc_'):
        o = D.objects[pre + tag]; gt = o.vertex_groups.new(name='wt'); gb = o.vertex_groups.new(name='wb')
        o.shape_key_add(name='Basis'); sk = o.shape_key_add(name='Bulge')
        for v in o.data.vertices:
            p = v.co
            hu = bu.ray_cast(p, Vector((0, 0, 1)), 0.01); hl = bl.ray_cast(p, Vector((0, 0, -1)), 0.01)
            if hu[0] is not None and hl[0] is not None: t = (p.z - hl[0].z) / max(hu[0].z - hl[0].z, 1e-5)
            else: t = 1.0 if p.z > zm else 0.0
            t = max(0.0, min(1.0, t)); gt.add([v.index], t, 'REPLACE'); gb.add([v.index], 1 - t, 'REPLACE')
            mid = math.sin(math.pi * t); u = (p.y - yc) / 0.008; lat = 1 + 0.9 * max(0.0, min(1.0, (p.x - 0.003) / 0.007))
            post = max(0.0, min(1.0, (u - 0.1) / 0.8)); ant = max(0.0, min(1.0, (-u - 0.1) / 0.8))
            amp = 1.0 if tag == 'C5C6' else 0.45
            if pre == 'Disc_': d = Vector((0.0004 * post * lat * mid * amp * 0.0 + 0.0003 * post * mid * amp * max(0, lat - 1), (0.0032 * post * lat * mid - 0.0008 * ant * mid) * amp, 0))
            else: d = Vector((0, 0.0013 * amp * (0.4 + 0.6 * (1 - abs(t - 0.5) * 2)), 0))
            sk.data[v.index].co = p + d
        for nm, grp, bd in (('hu', 'wt', U), ('hl', 'wb', L)):
            h = o.modifiers.new(nm, 'HOOK'); h.object = bd; h.vertex_group = grp; h.strength = 1.0; h.falloff_type = 'NONE'; h.matrix_inverse = bd.matrix_world.inverted()
        BULGE.setdefault(tag, []).append(sk)
# soft tissue skinned to the chain by height
zc = [(lambda bb: (bb[0].z + bb[1].z) / 2)(world_bbox(b)) for b in B]
zc[-1] = 1.56
for n in ('SpinalCord', 'SpinalRoots', 'SpinalGanglia'): skin_to_bodies(D.objects[n], B, zc, spread=0.75)
for o in MUS: skin_to_bodies(o, B, zc)
# curve line along the anterior vertebral bodies
def catmull(P, n=14):
    out = []
    Pp = [P[0]] + P + [P[-1]]
    for i in range(1, len(Pp) - 2):
        p0, p1, p2, p3 = Pp[i - 1], Pp[i], Pp[i + 1], Pp[i + 2]
        for k in range(n): t = k / n; out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1]); return out
pts = []
for n in ('Axis (C2)', 'Vertebra C3', 'Vertebra C4', 'Vertebra C5', 'Vertebra C6', 'Vertebra C7'):
    o = D.objects[n]; vs = [v.co for v in o.data.vertices if abs(v.co.x - X_CUT) < 0.0015]; ymn = min(v.y for v in vs); zs = [v.z for v in vs if v.y < ymn + 0.003]
    pts.append(Vector((X_CUT - 0.0005, ymn - 0.0028, sum(zs) / len(zs))))
import numpy as _np
_c = _np.polyfit([q.z for q in pts], [q.y for q in pts], 3); _zz = _np.linspace(pts[0].z + 0.004, pts[-1].z - 0.004, 70)
LINE = tube_from_points('CurveLine', [Vector((X_CUT - 0.0005, float(_np.polyval(_c, z)), float(z))) for z in _zz], 0.0016, mLine, res=12)   # smooth cubic through the anterior body points
sel_only(LINE); bpy.ops.object.convert(target='MESH'); LINE = bpy.context.active_object; LINE.name = 'CurveLine'; LINE['src'] = 'own'
skin_to_bodies(LINE, B, zc, spread=0.5)   # the hook blend kinks between bodies; smooth the centreline
# ---------------- posture timeline
fa = [.07, .12, .15, .15, .14, .11, .08, .18]; S = lambda d: [x * d for x in fa]
TURTLE = [8, 10, 10, 8, 4, -4, -14, -22]; Z0 = [0] * 8
P = Posture([(0, Z0), (125, Z0), (165, S(15)), (195, S(15)), (240, S(30)), (265, S(30)), (300, S(60)), (325, S(60)), (405, TURTLE), (735, TURTLE), (855, TURTLE), (930, Z0), (NF, Z0)])
_at = P.at
P.at = lambda f: [a + (1.8 * math.sin(2 * math.pi * f / 70) if i == 7 else 0.9 * math.sin(2 * math.pi * f / 96 + 1.0) if i == 1 else 0.0) for i, a in enumerate(_at(f))]   # breathing: the neck is never perfectly still
P.bake(chain, 0, NF - 1)
for tag, sks in BULGE.items():
    for sk in sks:
        for f, v in ((0, 0), (470, 0), (600, 1), (735, 1), (855, 1), (930, 0)): sk.value = v; sk.keyframe_insert('value', frame=f)
# disc beat: the cord turns translucent so the root and the bulging disc can be seen behind it; the root pulses
for f, v in ((0, 1.0), (500, 1.0), (530, 0.18), (720, 0.18), (750, 1.0)): vkey(fadeC, f, v)
pulse(eRoot, [610, 650, 690], base=0.0, peak=4.0, width=10)
# muscles / line fades
for f, v in ((0, 0.0), (722, 0.0), (760, 1.0), (850, 1.0), (880, 0.0)): vkey(fadeM, f, v)
for o in MUS: vis(o, [(722, 882)])
for f, v in ((0, 0.0), (20, 2.5), (60, 2.5)): pass
# ---------------- anchors for the 2D label layer
def anchor(name, parent, p):
    e = D.objects.new(name, None); link(e); e.location = p; FKChain._parent(e, parent); return e
anchor('A_Head', D.objects['Skull'], Vector((0, 0.012, 1.60))); anchor('A_C56', D.objects['Vertebra C5'], Vector((0, INFO['C5C6']['yc'], INFO['C5C6']['zm'])))
_g = [v.co for v in D.objects['SpinalGanglia'].data.vertices if abs(v.co.z - INFO['C5C6']['zm'] + 0.0012) < 0.0025]
anchor('A_Root', D.objects['Vertebra C6'], sum(_g, Vector()) / len(_g))
# ---------------- camera
cam = CameraPath(lens=70, fstop=11)
def dirn(az, el=0.03): return Vector((-math.cos(math.radians(az)), math.sin(math.radians(az)), el))
N0 = Vector((0, 0.012, 1.545)); DC = Vector((0.004, INFO['C5C6']['yc'], INFO['C5C6']['zm']))
for f, tg, d, dist in ((0, Vector((0, 0.012, 1.49)), dirn(-4), 0.55), (60, Vector((0, 0.012, 1.50)), dirn(0), 0.70), (120, N0, dirn(2), 0.95), (165, Vector((0, 0.0, 1.54)), dirn(4), 1.12),
                       (330, Vector((-0.012, 0.0, 1.54)), dirn(-3), 1.25), (465, Vector((-0.012, 0.0, 1.53)), dirn(3), 1.18),
                       (600, DC + Vector((0.0, 0.004, 0.0)), Vector((-1, 0.22, 0.10)), 0.20), (720, DC + Vector((0.004, 0.006, 0.0)), Vector((-1, 0.30, 0.12)), 0.15),
                       (780, Vector((0, 0.03, 1.51)), dirn(0), 0.9), (885, Vector((-0.01, 0.02, 1.53)), dirn(-4), 1.2), (930, N0, dirn(3), 1.1), (NF - 1, N0, dirn(-2), 0.98)):
    cam.key(f, tg, d, dist)
# ---------------- light + render
t = link(D.objects.new('LightTarget', None)); t.location = N0
def area(name, off, energy, size, color):
    d = D.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = color
    o = link(D.objects.new(name, d)); o.location = Vector(N0) + Vector(off)
    c = o.constraints.new('TRACK_TO'); c.target = t; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
area('Key', (-0.55, -0.35, 0.45), 9, 0.35, (1.0, 0.94, 0.86)); area('Fill', (-0.6, 0.3, -0.1), 1.5, 0.5, (0.8, 0.88, 1.0))
area('Rim', (0.25, 0.45, 0.35), 25, 0.2, (0.75, 0.88, 1.0)); area('Rim2', (0.2, -0.4, 0.3), 8, 0.2, (1.0, 0.85, 0.7))
w = D.worlds.new('W'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
env = w.node_tree.nodes.new('ShaderNodeTexEnvironment'); env.image = D.images.load(KIT + '/assets/studio_small_09_2k.exr'); w.node_tree.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.14
render_settings(*EP['render']['res'], spp=EP['render']['spp'], blur=0)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -0.6
sc.render.use_persistent_data = True
bpy.ops.wm.save_as_mainfile(filepath=HERE + '/neck.blend'); print('SAVED')
