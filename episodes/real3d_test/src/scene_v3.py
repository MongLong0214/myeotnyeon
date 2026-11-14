"""Realistic 3D test v3, faceless directing (Ulsan bar revenge case): v2 set, CMU mocap and film look, 20 s, 8 shots in which
no face is readable (backs, floor, hands, chest-down over-the-shoulder, silhouettes), cap on the man, soft mirror, 720p EEVEE.
Run: blender -b --python src/scene_v3.py -- [--still F,F] [--video]. Writes out/scene_v3.blend, out/v3_still_FFFF.png, out/frames_v3/."""
import bpy, sys, os, math, time, random
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'out'); MOC = os.path.join(HERE, '..', 'mocap')
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils
addon_utils.enable('io_anim_bvh', default_set=True)
import humans, retarget
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.services.faceservice import FaceService
random.seed(7)
S = bpy.context.scene; FPS, N = 30, 600
S.render.fps = FPS; S.frame_start = 0; S.frame_end = N - 1
S.render.resolution_x, S.render.resolution_y = 720, 1280
VL = bpy.context.view_layer

# ================= materials =================
def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, transmission=0.0, coat=0.0):
    m = bpy.data.materials.new(name); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if transmission: b.inputs['Transmission Weight'].default_value = transmission
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    return m

def grunge(m, scale=40.0, amt=0.25):
    """roughness variation + micro bump so surfaces stop looking CG-clean"""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs['To Min'].default_value = b.inputs['Roughness'].default_value * (1 - amt)
    mp.inputs['To Max'].default_value = min(1, b.inputs['Roughness'].default_value * (1 + amt))
    nt.links.new(nz.outputs['Fac'], mp.inputs['Value']); nt.links.new(mp.outputs['Result'], b.inputs['Roughness'])
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.08
    nt.links.new(nz.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m

def box(name, loc, size, m, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2); bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m)
    if bevel:
        bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = bevel; bv.segments = 3
    return o

def cyl(name, loc, r, h, m, verts=32, cap=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, end_fill_type='NGON' if cap else 'NOTHING')
    o = bpy.context.object; o.name = name; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

WALL = grunge(mat('wall', (0.08, 0.06, 0.055), 0.85), 6, 0.3)
FLOOR = grunge(mat('floor', (0.045, 0.032, 0.026), 0.3), 18, 0.5)
WOOD = grunge(mat('wood', (0.15, 0.065, 0.03), 0.32), 30, 0.4)
TOP = grunge(mat('countertop', (0.025, 0.02, 0.017), 0.12, coat=0.6), 60, 0.6)
STEEL = grunge(mat('steel', (0.6, 0.6, 0.62), 0.22, 1.0), 80, 0.4)
GLASS_CLEAR = mat('glass_clear', (0.9, 0.95, 0.95), 0.02, 0, None, 0, 1.0)
BOTTLE = [mat('bottle%d' % i, c, 0.04, 0, None, 0, 0.92) for i, c in enumerate([(0.35, 0.16, 0.04), (0.08, 0.22, 0.1), (0.55, 0.5, 0.42), (0.28, 0.05, 0.05), (0.1, 0.1, 0.12)])]
LABEL = [grunge(mat('label%d' % i, c, 0.6), 200, 0.2) for i, c in enumerate([(0.8, 0.75, 0.6), (0.1, 0.1, 0.1), (0.6, 0.12, 0.08), (0.85, 0.8, 0.7), (0.15, 0.2, 0.35), (0.7, 0.55, 0.2)])]
SHELF_GLOW = mat('shelfglow', (1, 0.6, 0.3), 0.5, 0, (1.0, 0.55, 0.25), 7.0)
NEON = mat('neon', (1, 0.1, 0.2), 0.5, 0, (1.0, 0.06, 0.12), 25.0)
NEON2 = mat('neon2', (0.2, 0.6, 1), 0.5, 0, (0.15, 0.55, 1.0), 18.0)
BULB = mat('bulb', (1, 0.8, 0.5), 0.5, 0, (1.0, 0.7, 0.4), 45.0)
DOOR = grunge(mat('door', (0.03, 0.025, 0.022), 0.4, 0.3), 25, 0.4)
STREET = mat('street', (0.2, 0.25, 0.35), 0.5, 0, (0.35, 0.45, 0.7), 2.0)
LEATHER = grunge(mat('leather', (0.05, 0.02, 0.015), 0.45), 120, 0.4)
ICE = mat('ice', (0.9, 0.95, 1.0), 0.15, 0, None, 0, 0.8)
WHISKY = mat('whisky', (0.6, 0.25, 0.04), 0.05, 0, None, 0, 0.7)

# ================= room =================
box('floor', (0, -2, -0.05), (10, 14, 0.1), FLOOR)
box('ceiling', (0, 0, 3.0), (10, 10, 0.1), WALL)
box('backwall', (0, 3.0, 1.5), (10, 0.1, 3), WALL)
box('wallL', (-3.5, 0, 1.5), (0.1, 10, 3), WALL); box('wallR', (3.5, 0, 1.5), (0.1, 10, 3), WALL)
box('frontwall_a', (-2.0, -3.0, 1.5), (3.0, 0.15, 3), WALL); box('frontwall_b', (2.55, -3.0, 1.5), (1.9, 0.15, 3), WALL)
box('frontwall_top', (0.6, -3.0, 2.6), (1.1, 0.15, 0.8), WALL)
sg = box('street_glow', (3.2, -6.5, 1.5), (0.1, 6, 3), STREET); sg.visible_camera = False
box('street_wall', (-2.0, -7.5, 1.5), (6, 0.2, 3), WALL)
bpy.ops.object.empty_add(location=(0.1, -3.0, 0)); hinge = bpy.context.object; hinge.name = 'door_hinge'
door = box('door', (0, 0, 0), (0.95, 0.06, 2.2), DOOR, bevel=0.005); door.parent = hinge; door.location = (0.5, 0, 1.1)
hd = cyl('handle', (0, 0, 0), 0.016, 0.3, STEEL, 16); hd.parent = door; hd.location = (0.38, -0.06, -0.05)
box('door_window', (0, 0, 0), (0.5, 0.065, 0.35), GLASS_CLEAR).parent = door
bpy.data.objects['door_window'].location = (0, 0, 0.55)
# counter, brass foot rail, stools
box('counter_body', (0, 1.25, 0.5), (4.2, 0.6, 1.0), WOOD, bevel=0.01)
box('counter_top', (0, 1.2, 1.03), (4.4, 0.75, 0.06), TOP, bevel=0.012)
rail = cyl('footrail', (0, 0.88, 0.18), 0.022, 4.0, STEEL, 16); rail.rotation_euler = (0, math.radians(90), 0)
for i, x in enumerate((-1.6, -0.9, 1.3)):
    cyl('stoolpole%d' % i, (x, 0.55, 0.38), 0.025, 0.75, STEEL, 12); cyl('stoolseat%d' % i, (x, 0.55, 0.78), 0.19, 0.06, LEATHER, 32)
# back bar: shelves, labelled bottles, mirror strip, glow
mirror = box('mirror', (0, 2.94, 1.75), (4.0, 0.01, 1.1), mat('mirror', (0.5, 0.5, 0.5), 0.38, 1.0))
for zi, z in enumerate((1.25, 1.65, 2.05)):
    box('shelf%d' % zi, (0, 2.82, z), (4.0, 0.3, 0.03), WOOD)
    box('shelfglow%d' % zi, (0, 2.93, z + 0.02), (4.0, 0.02, 0.02), SHELF_GLOW)
    for k in range(20):
        x = -1.85 + k * 0.19 + random.uniform(-0.03, 0.03); h = random.uniform(0.22, 0.32); r = random.uniform(0.032, 0.045)
        bm = BOTTLE[random.randrange(5)]
        cyl('b%d_%d' % (zi, k), (x, 2.8, z + h / 2 + 0.02), r, h, bm, 20)
        cyl('bn%d_%d' % (zi, k), (x, 2.8, z + h + 0.05), r * 0.35, 0.07, bm, 12)
        cyl('bl%d_%d' % (zi, k), (x, 2.8, z + h * 0.45), r * 1.03, h * random.uniform(0.25, 0.4), LABEL[random.randrange(6)], 20)
        cyl('bc%d_%d' % (zi, k), (x, 2.8, z + h + 0.095), r * 0.38, 0.02, LABEL[1], 12)
# counter clutter: glasses with whisky + ice, bottle, ice bucket, ashtray, coasters, beer taps
def tumbler(name, x, y, fill=True):
    g = cyl(name, (x, y, 1.105), 0.038, 0.09, GLASS_CLEAR, 32, cap=False); s = g.modifiers.new('solid', 'SOLIDIFY'); s.thickness = 0.003
    cyl(name + '_base', (x, y, 1.064), 0.038, 0.008, GLASS_CLEAR, 32)
    if fill:
        cyl(name + '_liq', (x, y, 1.085), 0.034, 0.035, WHISKY, 32)
        for k in range(2):
            bpy.ops.mesh.primitive_cube_add(size=0.026, location=(x + random.uniform(-0.01, 0.01), y + random.uniform(-0.01, 0.01), 1.1 + 0.012 * k),
                                            rotation=(random.random(), random.random(), random.random()))
            bpy.context.object.data.materials.append(ICE); bpy.context.object.name = name + '_ice%d' % k
    cyl(name + '_coaster', (x, y, 1.061), 0.05, 0.004, LABEL[0], 24)
for i, (x, y) in enumerate(((0.05, 1.05), (0.95, 1.12), (-0.55, 1.3), (1.25, 0.98))):
    tumbler('glass%d' % i, x, y, fill=i != 2)
cyl('counter_bottle', (-1.3, 1.3, 1.2), 0.04, 0.24, BOTTLE[0], 24); cyl('counter_bottle_neck', (-1.3, 1.3, 1.36), 0.014, 0.08, BOTTLE[0], 12)
cyl('counter_bottle_label', (-1.3, 1.3, 1.17), 0.0412, 0.09, LABEL[2], 24)
bk = cyl('icebucket', (-0.85, 1.3, 1.15), 0.1, 0.16, STEEL, 32, cap=False); bk.modifiers.new('s', 'SOLIDIFY').thickness = 0.004
for k in range(6):
    bpy.ops.mesh.primitive_cube_add(size=0.035, location=(-0.85 + random.uniform(-0.05, 0.05), 1.3 + random.uniform(-0.05, 0.05), 1.2 + random.uniform(0, 0.03)),
                                    rotation=(random.random(), random.random(), random.random())); bpy.context.object.data.materials.append(ICE)
cyl('ashtray', (1.55, 1.05, 1.075), 0.06, 0.025, mat('ashglass', (0.3, 0.3, 0.35), 0.1, 0, None, 0, 0.6), 32)
for i, x in enumerate((-1.6, -1.45)):
    cyl('tap%d' % i, (x, 1.45, 1.25), 0.02, 0.4, STEEL, 16); cyl('taph%d' % i, (x, 1.42, 1.5), 0.012, 0.12, LEATHER, 12)
# neon: sign text + tube
bpy.ops.object.text_add(location=(-2.2, 2.9, 2.35), rotation=(math.radians(90), 0, 0)); t = bpy.context.object
t.data.body = 'BAR 24'; t.data.size = 0.32; t.data.extrude = 0.01; t.data.materials.append(NEON)
box('neon_tube', (1.4, 2.93, 2.45), (1.0, 0.03, 0.04), NEON2)
# pendants + lights (volume_factor makes the beams read in the haze)
def spot(loc, energy, color, size_deg, rot=None, blend=0.5, soft=0.05, vol=3.0):
    bpy.ops.object.light_add(type='SPOT', location=loc); L = bpy.context.object
    L.data.energy = energy; L.data.color = color; L.data.spot_size = math.radians(size_deg); L.data.spot_blend = blend
    L.data.shadow_soft_size = soft; L.data.volume_factor = vol
    if rot: L.rotation_euler = rot
    return L
for i, x in enumerate((-1.2, 0.0, 1.2)):
    cyl('cord%d' % i, (x, 1.1, 2.6), 0.004, 0.8, WALL, 6)
    cyl('shade%d' % i, (x, 1.1, 2.15), 0.14, 0.12, mat('shade%d' % i, (0.05, 0.05, 0.05), 0.4, 0.6), 24)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(x, 1.1, 2.07)); bpy.context.object.data.materials.append(BULB)
    spot((x, 1.1, 2.05), 200 if x != 0.0 else 25, (1.0, 0.7, 0.42), 70)
K = spot((1.35, 0.95, 1.95), 260, (1.0, 0.72, 0.48), 30, None, 0.3, 0.03, 4.0)   # hard side-top key: half the face in shadow
tk = K.constraints.new('TRACK_TO'); bpy.ops.object.empty_add(location=(0.33, 0.84, 1.33)); tk.target = bpy.context.object
spot((1.5, -1.6, 2.5), 60, (0.55, 0.68, 1.0), 26, (math.radians(-125), math.radians(-28), 0), 0.4, 0.05, 2.0)  # cool rim from behind
bpy.ops.object.light_add(type='AREA', location=(2.0, -5.5, 2.4), rotation=(math.radians(65), 0, math.radians(30))); L = bpy.context.object
L.data.energy = 45; L.data.size = 1.5; L.data.color = (0.55, 0.65, 1.0)
bpy.ops.object.light_add(type='POINT', location=(-1.4, 2.6, 2.3)); L = bpy.context.object; L.data.energy = 50; L.data.color = (1, 0.1, 0.2)
bpy.ops.object.light_add(type='AREA', location=(0, 2.7, 1.8), rotation=(math.radians(-90), 0, 0)); L = bpy.context.object
L.data.energy = 25; L.data.size = 3.5; L.data.color = (1.0, 0.6, 0.3)
W = bpy.data.worlds.new('world'); S.world = W
W.node_tree.nodes['Background'].inputs['Color'].default_value = (0.002, 0.002, 0.003, 1)
vol = W.node_tree.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = 0.004
vol.inputs['Color'].default_value = (0.9, 0.85, 0.8, 1); vol.inputs['Anisotropy'].default_value = 0.55
W.node_tree.links.new(vol.outputs['Volume'], W.node_tree.nodes['World Output'].inputs['Volume'])

# ================= humans =================
man_b, man = humans.make('man', 1.0, 0.42, 'young_asian_male', 'short02', ['male_casualsuit05', 'shoes01'], 'eyebrow006', muscle=0.62, weight=0.55, height=0.6)
emp_b, emp = humans.make('emp', 0.85, 0.3, 'young_asian_male', 'short04', ['male_casualsuit01', 'shoes02'], 'eyebrow002', height=0.45, weight=0.4)

def principled(o):
    for m in o.data.materials:
        if m and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': yield m, n

for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    if 'casualsuit05' in o.name:  # dark jacket, keep the normal map
        for m, n in principled(o):
            for l in list(n.inputs['Base Color'].links): m.node_tree.links.remove(l)
            n.inputs['Base Color'].default_value = (0.022, 0.025, 0.023, 1)
    if '.high-poly' in o.name:  # wet, specular eyes
        for m, n in principled(o):
            n.inputs['Roughness'].default_value = 0.02; n.inputs['Coat Weight'].default_value = 1.0; n.inputs['Coat Roughness'].default_value = 0.0
    if o.name in ('man', 'emp'):  # skin: pore/stubble micro-normal + roughness variation on top of the MPFB SSS skin
        for m in o.data.materials:
            if not (m and m.node_tree): continue
            nt = m.node_tree
            for n in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:
                nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0; nz.inputs['Detail'].default_value = 4
                bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.18 if o.name == 'man' else 0.1
                bm.inputs['Distance'].default_value = 0.0005
                old = n.inputs['Normal'].links[0].from_socket if n.inputs['Normal'].links else None
                nt.links.new(nz.outputs['Fac'], bm.inputs['Height'])
                if old: nt.links.new(old, bm.inputs['Normal'])
                nt.links.new(bm.outputs['Normal'], n.inputs['Normal'])
                r = n.inputs['Roughness']
                if not r.links:
                    mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs['To Min'].default_value = 0.32; mp.inputs['To Max'].default_value = 0.55
                    nz2 = nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 60.0
                    nt.links.new(nz2.outputs['Fac'], mp.inputs['Value']); nt.links.new(mp.outputs['Result'], r)

# hair: particle strands on the deforming MPFB hair proxy scatter (tested 11-15, hair tips landed metres away), so the
# textured card stays, darkened by a multiply instead of replacing its alpha-textured colour, with a sheen/coat for strand highlights
for nm in ('man.short02', 'emp.short04'):
    o = bpy.data.objects[nm]
    for m, n in principled(o):
        nt = m.node_tree; src = n.inputs['Base Color'].links[0].from_socket if n.inputs['Base Color'].links else None
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        mx.inputs['B'].default_value = (0.12, 0.1, 0.09, 1)
        if src: nt.links.new(src, mx.inputs['A'])
        else: mx.inputs['A'].default_value = n.inputs['Base Color'].default_value
        nt.links.new(mx.outputs['Result'], n.inputs['Base Color'])
        n.inputs['Roughness'].default_value = 0.5; n.inputs['Coat Weight'].default_value = 0.08; n.inputs['Coat Roughness'].default_value = 0.35

# v3: faces are never on screen, so no expression units. The man wears a cap so the card hair never reads as a helmet.
CAPM = grunge(mat('cap', (0.018, 0.02, 0.026), 0.75), 300, 0.3)
def add_cap(base, rig):
    VL.update(); dg = bpy.context.evaluated_depsgraph_get(); eb = base.evaluated_get(dg); em = eb.to_mesh()   # evaluated: helper geometry masked out
    vs = [base.matrix_world @ v.co for v in em.vertices]; eb.to_mesh_clear(); top = max(v.z for v in vs)
    hv = [v for v in vs if v.z > top - 0.13]
    cx = sum(v.x for v in hv) / len(hv); cy = sum(v.y for v in hv) / len(hv)
    rx = (max(v.x for v in hv) - min(v.x for v in hv)) / 2 * 1.2; ry = (max(v.y for v in hv) - min(v.y for v in hv)) / 2 * 1.16
    z0 = top - 0.075
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(0, 0, 0)); c = bpy.context.object; c.name = 'cap'
    me = c.data; import bmesh; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS'); bm.to_mesh(me); bm.free()
    c.scale = (rx, ry, 0.1); c.location = (cx, cy, z0); bpy.ops.object.transform_apply(scale=True)
    c.modifiers.new('solid', 'SOLIDIFY').thickness = 0.006; c.data.materials.append(CAPM); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=0.008, location=(cx, cy - ry * 0.95, z0 + 0.005)); br = bpy.context.object
    br.name = 'cap_brim'; br.scale = (rx * 0.92, ry * 0.75, 1); br.rotation_euler = (math.radians(-10), 0, 0); br.data.materials.append(CAPM)
    # bone parenting drifted in background renders (cap ended up at the floor), so the cap is keyed to the head bone each frame
    VL.update(); hm = rig.matrix_world @ rig.pose.bones['head'].matrix
    return [(o, hm.inverted() @ o.matrix_world) for o in (c, br)]
CAPS = add_cap(man_b, man)
def key_caps(f):
    VL.update(); hm = man.matrix_world @ man.pose.bones['head'].matrix
    for o, off in CAPS:
        o.rotation_mode = 'QUATERNION'; o.matrix_world = hm @ off
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f); o.keyframe_insert('scale', frame=f)

# ================= posing helpers =================
def P(rig, n): b = rig.pose.bones[n]; b.rotation_mode = 'QUATERNION'; return b
def _apply(rig, b, R):
    VL.update(); Wm = (rig.matrix_world @ b.matrix).to_3x3().normalized(); Rl = b.rotation_quaternion.to_matrix()
    A = Wm @ Rl.inverted(); b.rotation_quaternion = ((A.inverted() @ R @ A) @ Rl).to_quaternion()
def rotw(rig, n, axis, deg): _apply(rig, P(rig, n), Matrix.Rotation(math.radians(deg), 3, Vector(axis)))
def aim(rig, n, d):
    b = P(rig, n); VL.update(); cur = ((rig.matrix_world @ b.matrix).to_3x3() @ Vector((0, 1, 0))).normalized()
    _apply(rig, b, cur.rotation_difference(Vector(d).normalized()).to_matrix())
def wpos(rig, n, tail=False): VL.update(); b = rig.pose.bones[n]; return rig.matrix_world @ (b.tail if tail else b.head)
def blen(rig, a, b): return (rig.data.bones[b].tail_local - rig.data.bones[a].head_local).length
def arm(rig, s, hand, pole):
    sh = wpos(rig, 'upperarm01.' + s); L1 = blen(rig, 'upperarm01.' + s, 'upperarm02.' + s); L2 = blen(rig, 'lowerarm01.' + s, 'lowerarm02.' + s)
    v = Vector(hand) - sh; d = min(v.length, (L1 + L2) * 0.999); u = v.normalized()
    a = (L1 * L1 + d * d - L2 * L2) / (2 * d); h = math.sqrt(max(0.0, L1 * L1 - a * a))
    pv = Vector(pole) - u * Vector(pole).dot(u); pv = pv.normalized() if pv.length > 1e-6 else Vector((0, 0, -1))
    el = sh + u * a + pv * h
    aim(rig, 'upperarm01.' + s, el - sh); aim(rig, 'upperarm02.' + s, el - sh)
    aim(rig, 'lowerarm01.' + s, Vector(hand) - wpos(rig, 'lowerarm01.' + s)); aim(rig, 'lowerarm02.' + s, Vector(hand) - wpos(rig, 'lowerarm01.' + s))
def flat_hand(rig, s, fwd):
    aim(rig, 'wrist.' + s, Vector(fwd) + Vector((0, 0, -0.15)))
KEYED = ['root', 'pelvis.L', 'pelvis.R', 'spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01', 'neck02', 'neck03', 'head'] + \
    [p + s for s in ('.L', '.R') for p in ('clavicle', 'shoulder01', 'upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist',
                                            'upperleg01', 'upperleg02', 'lowerleg01', 'lowerleg02', 'foot')]
def key(rig, f):
    for n in KEYED:
        if n in rig.pose.bones: P(rig, n).keyframe_insert('rotation_quaternion', frame=f)
    rig.keyframe_insert('location', frame=f); rig.keyframe_insert('rotation_euler', frame=f)
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t

# ================= mocap =================
STEP = 2  # key every 2nd frame
man_frames = list(range(0, N, STEP))
WALK_SPEED = 0.78  # src frames per dest frame = 4 * speed (CMU is 120 fps)
walk_src = {f: 1 + round(4 * WALK_SPEED * f) for f in man_frames if f < 106}
def lean_src(f):  # 22_18 played backwards 91 -> 63 (stand -> lean in), then a slow breathing oscillation in the lean
    if f < 140: return round(lerp(91, 81, ease((f - 105) / 35)))
    return round(81 + 3 * (1 - math.cos((f - 140) / 40.0)))
lean_srcs = {f: lean_src(f) for f in man_frames if f >= 105}
def emp_src(f):  # 76_11: idle 61..91 ping-pong, startle at 225 -> quick steps back 91..181, settle 181..200
    if f < 395: return round(76 + 14 * math.sin(f / 37.0))
    if f < 420: return round(lerp(91, 181, ease((f - 395) / 25) * 0.6 + (f - 395) / 25 * 0.4))
    return round(min(200, 181 + (f - 420) * 0.4))
emp_srcs = {f: emp_src(f) for f in man_frames}
t0 = time.time()
walk = retarget.sample(os.path.join(MOC, '08_11.bvh'), walk_src.values())
lean = retarget.sample(os.path.join(MOC, '22_18.bvh'), list(lean_srcs.values()) + [91, 211])
back = retarget.sample(os.path.join(MOC, '76_11.bvh'), list(emp_srcs.values()) + [91])
print('SAMPLED', round(time.time() - t0, 1), 's')
ROOTZ = man.data.bones['root'].head_local.z; EROOTZ = emp.data.bones['root'].head_local.z
walk_clip = retarget.Clip(walk, 1, (0, 1), (0.62, -4.75, 0), ROOTZ / walk[1]['pos']['Hips'].z)
lean_clip = retarget.Clip(lean, 91, (0, 1), (0.36, 0.3, 0), ROOTZ / lean[211]['pos']['Hips'].z)
back_clip = retarget.Clip(back, 91, (0, -1), (0.2, 1.95, 0), EROOTZ / back[91]['pos']['Hips'].z)

MP, EP, MH, EH = {}, {}, {}, {}
DOOR_PT = Vector((0.9, -3.0, 1.12))
for f in man_frames:
    S.frame_set(f)
    if f < 106:
        hips, dirs, left, hands = walk_clip.world(walk_src[f])
        retarget.apply(man, aim, wpos, hips, dirs, left)
        push = ease((f - 30) / 14) * (1 - ease((f - 62) / 18))
        if push > 0.01:  # right palm on the door, following its swing
            sw = math.radians(78 * ease((f - 38) / 24)); p = Vector((0.1 + 0.8 * math.cos(sw), -3.0 + 0.8 * math.sin(sw), 1.12))
            hr = hands['Right'].lerp(p, push); arm(man, 'R', hr, Vector((0.7, -0.3, -0.6))); flat_hand(man, 'R', Vector((0, 1, 0)))
    else:
        hips, dirs, left, hands = lean_clip.world(lean_srcs[f])
        retarget.apply(man, aim, wpos, hips, dirs, left)
        w = ease((f - 108) / 26)
        lift = ease((f - 316) / 10) * (1 - ease((f - 329) / 3))   # raise ... then SLAM at f 330-332
        for s, x in (('L', 0.08), ('R', 0.66)):
            plant = Vector((x, 0.98, 1.075))
            if s == 'R': plant = plant + Vector((0, -0.12 * lift, 0.32 * lift))
            target = hands['Left' if s == 'L' else 'Right'].lerp(plant, w)
            arm(man, s, target, (Vector((-1, -0.4, -0.5)) if s == 'L' else Vector((1, -0.4, -0.5))))
            flat_hand(man, s, Vector((0, 1, 0)))
        # look: down at the counter, then up and into the employee/camera after the slam
        look = ease((f - 332) / 14)
        rotw(man, 'neck01', Vector((1, 0, 0)), -6 * w + 12 * look)
        rotw(man, 'head', Vector((1, 0, 0)), 20 * look - 4 * w)
        rotw(man, 'head', Vector((0, 0, 1)), 13 * look - 9 * ease((f - 390) / 30))
    key(man, f); key_caps(f); MP[f] = wpos(man, 'root').copy(); MH[f] = wpos(man, 'head').copy()
    hips, dirs, left, hands = back_clip.world(emp_srcs[f])
    retarget.apply(emp, aim, wpos, hips, dirs, left)
    g = ease((f - 396) / 10)
    if g > 0.01:  # hands come up in front of the chest
        for s, sg in (('L', -1), ('R', 1)):
            sh = wpos(emp, 'upperarm01.' + s); tgt = sh + Vector((0.07 * sg, -0.3, -0.16))
            arm(emp, s, hands['Left' if s == 'L' else 'Right'].lerp(tgt, g), Vector((0.6 * sg, 0.3, -0.8)))
        rotw(emp, 'head', Vector((1, 0, 0)), -8 * g)
    rotw(emp, 'head', Vector((0, 0, 1)), 2.0 * math.sin(f * 1.9) * g)
    key(emp, f); EP[f] = wpos(emp, 'root').copy(); EH[f] = wpos(emp, 'head').copy()
print('POSED', round(time.time() - t0, 1), 's')
for f, a in ((0, 0), (36, 0), (62, 80), (299, 84)):
    hinge.rotation_euler = (0, 0, math.radians(a)); hinge.keyframe_insert('rotation_euler', frame=f)
# the slam rattles the glasses and the ice
for o in [o for o in bpy.data.objects if o.name.startswith(('glass', 'icebucket'))]:
    z0 = o.location.z; o.keyframe_insert('location', frame=330)
    o.location.z = z0 + 0.008; o.keyframe_insert('location', frame=332); o.location.z = z0; o.keyframe_insert('location', frame=335)

# ================= cameras: 35 / 50 / 85 mm, handheld noise, slam kick =================
from bpy_extras import anim_utils
def fcurves(ob):
    ad = ob.animation_data; act = ad.action
    if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])): return list(act.fcurves)
    cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
    return list(cb.fcurves) if cb else []
def cam(name, f0, f1, loc0, loc1, look0, look1, lens, fstop, focus_keys, shake=0.004):
    bpy.ops.object.camera_add(); c = bpy.context.object; c.name = name
    c.data.lens = lens; c.data.sensor_width = 36; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop; c.data.dof.aperture_blades = 7
    bpy.ops.object.empty_add(); tgt = bpy.context.object; tgt.name = name + '_look'
    tr = c.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    bpy.ops.object.empty_add(); fo = bpy.context.object; fo.name = name + '_focus'; c.data.dof.focus_object = fo
    for f, lo, lk in ((f0, loc0, look0), (f1, loc1, look1)):
        c.location = lo; c.keyframe_insert('location', frame=f); tgt.location = lk; tgt.keyframe_insert('location', frame=f)
    for f, p in focus_keys: fo.location = p; fo.keyframe_insert('location', frame=f)
    for ob, amp in ((tgt, shake), (c, shake * 0.35)):
        for fc in fcurves(ob):
            nm = fc.modifiers.new('NOISE'); nm.scale = 22; nm.strength = amp * 2; nm.phase = random.uniform(0, 100)
    m = S.timeline_markers.new(name, frame=f0); m.camera = c
    return c, tgt
# v3 shot list: no readable face anywhere. Backs, floor, hands, a chest-down over-the-shoulder and silhouettes.
def track(name, f0, f1, loc, look, lens, fstop, focus, shake=0.004):
    """camera keyed every 2 frames from callables of f (man/employee root positions are known per frame)"""
    bpy.ops.object.camera_add(); c = bpy.context.object; c.name = name
    c.data.lens = lens; c.data.sensor_width = 36; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop; c.data.dof.aperture_blades = 7
    bpy.ops.object.empty_add(); tgt = bpy.context.object; tgt.name = name + '_look'
    tr = c.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    bpy.ops.object.empty_add(); fo = bpy.context.object; fo.name = name + '_focus'; c.data.dof.focus_object = fo
    for f in list(range(f0, f1, STEP)) + [f1]:
        c.location = loc(f); c.keyframe_insert('location', frame=f); tgt.location = look(f); tgt.keyframe_insert('location', frame=f)
        fo.location = focus(f); fo.keyframe_insert('location', frame=f)
    for ob, amp in ((tgt, shake), (c, shake * 0.35)):
        for fc in fcurves(ob):
            nm = fc.modifiers.new('NOISE'); nm.scale = 22; nm.strength = amp * 2; nm.phase = random.uniform(0, 100)
    m = S.timeline_markers.new(name, frame=f0); m.camera = c
    return c, tgt
def _k(f): return min(N - 1 - (N - 1) % STEP, max(0, f - f % STEP))
def mp(f): p = MP[_k(f)]; return V((p.x, p.y, 0.0))   # ground point under the man (root bone sits at the hips)
def ep(f): p = EP[_k(f)]; return V((p.x, p.y, 0.0))
def mh(f): return MH[_k(f)].copy()                     # head bone base, about chin height
def eh(f): return EH[_k(f)].copy()
def lin(a, b, f0, f1): return lambda f: Vector(a).lerp(Vector(b), ease((f - f0) / (f1 - f0)))
def below(cam_loc, look_pt, lens, heads, margin=0.06):
    """lower look_pt until the top edge of the frame passes under every chin in heads (portrait: 36 mm sensor is the height)"""
    a = math.atan(18 / lens); c = V(cam_loc); lk = V(look_pt); dl = (lk - c).xy.length
    th = math.atan2(lk.z - c.z, dl)
    for h in heads:
        d = (h - c).xy.length
        if d < 0.05: continue
        th = min(th, math.atan2(h.z - margin - c.z, d) - a)
    return V((lk.x, lk.y, c.z + dl * math.tan(th)))
V = Vector
# 1 (0-74) 35 mm back follow through the door (kept from v2)
track('shot1', 0, 74, lin((0.95, -6.3, 1.62), (0.84, -3.75, 1.64), 0, 104), lin((0.62, -3.0, 1.45), (0.58, -1.3, 1.45), 0, 104), 35, 2.0,
      lambda f: mp(f) + V((0, 0, 1.4)), 0.012)
# 2 (75-111) 24 mm on the floor: shoes and the long shadow from the street light
track('shot2', 75, 111, lambda f: mp(f) + V((0.95, -0.9, 0.22)), lambda f: below(mp(f) + V((0.95, -0.9, 0.22)), mp(f) + V((-0.1, 0.25, 0.25)), 24, [mh(f)]),
      24, 2.8, lambda f: mp(f) + V((0, 0, 0.15)), 0.006)
# 3 (112-179) 50 mm high over his left shoulder looking down: both palms land flat on the counter among the glasses
C3 = lin((-0.3, -0.05, 1.86), (-0.22, 0.02, 1.84), 112, 179)
track('shot3', 112, 179, C3, lambda f: below(C3(f), (0.38, 0.98, 1.08), 50, [eh(f)], 0.2), 50, 2.6, lambda f: V((0.37, 0.98, 1.09)), 0.003)
# 4 (180-289) 24 mm high in the back-bar corner looking down: the employee's back and the man's cap brim, the counter between them
track('shot4', 180, 289, lin((1.05, 2.62, 2.72), (0.95, 2.55, 2.66), 180, 289), lambda f: V((0.3, 1.1, 1.0)), 24, 4.0,
      lambda f: V((0.3, 1.2, 1.2)), 0.004)
# 5 (290-349) 50 mm high over his right shoulder looking down at the counter: the right hand rises and SLAMS at 330-332
C5 = lin((0.95, 0.05, 1.85), (0.92, 0.12, 1.82), 290, 349)
c5, t5 = track('shot5', 290, 349, C5, lambda f: below(C5(f), (0.62, 0.95, 1.18), 50, [eh(f)], 0.2), 50, 2.6, lambda f: V((0.66, 0.96, 1.2)), 0.004)
zc = [fc for fc in fcurves(t5) if fc.data_path == 'location' and fc.array_index == 2][0]
for f, dz in ((329, 0.0), (331, -0.05), (334, 0.016), (338, 0.0)):
    zc.keyframe_points.insert(f, zc.evaluate(f) + dz)
# behind-the-man line: on the employee->man line, low enough that the ray over his head clears the employee's head top
def behind(f, dist):
    m, e = mp(f), ep(f); d = V((m.x - e.x, m.y - e.y, 0)); E = d.length; d = d.normalized()
    mt, et = mh(f).z + 0.24, eh(f).z + 0.3
    cz = min(mh(f).z + 0.05, (mt * (dist + E) - et * dist) / E - 0.04)
    return m + d * dist + V((0, 0, cz))
# 6 (350-394) 50 mm on his back after the slam; the employee stays hidden behind him
track('shot6', 350, 394, lambda f: behind(f, 1.25 - 0.15 * ease((f - 350) / 44)), lambda f: mh(f) + V((0, 0, 0.05)), 50, 2.0, lambda f: mh(f), 0.004)
# 7 (395-469) 28 mm on the floor behind the bar: the employee's feet stumble back
track('shot7', 395, 469, lambda f: V((-1.15, 2.55, 0.2)), lambda f: below(V((-1.15, 2.55, 0.2)), ep(f) + V((0, 0, 0.3)), 28, [eh(f)]), 28, 2.4,
      lambda f: ep(f) + V((0, 0, 0.1)), 0.006)
# 8 (470-599) 40 mm slow push on his silhouette against the back-bar glow
track('shot8', 470, 599, lambda f: behind(f, 2.6 - 0.9 * ease((f - 470) / 129)), lambda f: mh(f) + V((0, 0, 0.05)), 40, 2.2, lambda f: mh(f), 0.005)
S.camera = bpy.data.objects['shot1']

# ================= render =================
S.render.engine = 'BLENDER_EEVEE'
ee = S.eevee
for k, v in (('taa_render_samples', 32), ('use_raytracing', True), ('volumetric_tile_size', '2'), ('volumetric_samples', 64),
             ('volumetric_shadow_samples', 32), ('volumetric_end', 14.0), ('use_shadows', True), ('shadow_ray_count', 3),
             ('shadow_step_count', 12), ('shadow_resolution_scale', 1.0)):
    try: setattr(ee, k, v)
    except Exception as e: print('eevee setting', k, e)
try: ee.ray_tracing_options.resolution_scale = '1'
except Exception as e: print('rt opt', e)
S.render.use_motion_blur = True; S.render.motion_blur_shutter = 0.5
S.view_settings.view_transform = 'AgX'
looks = [i.identifier for i in S.view_settings.bl_rna.properties['look'].enum_items]
S.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in looks else 'None'
S.view_settings.exposure = 0.35
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT, 'scene_v3.blend')))

def still(f, path):
    S.frame_set(f); S.render.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); return time.time() - t
if '--still' in argv:
    for f in map(int, argv[argv.index('--still') + 1].split(',')):
        print('STILL', f, round(still(f, os.path.join(OUT, 'v3_still_%04d.png' % f)), 2), 's')
if os.environ.get('CYC_FRAME'):
    f = int(os.environ['CYC_FRAME']); S.render.engine = 'CYCLES'; S.cycles.samples = 256; S.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
        for d in pr.devices: d.use = True
        S.cycles.device = 'GPU'
    except Exception as e: print('cycles device', e)
    print('CYCLES', f, round(still(f, os.path.join(OUT, 'compare_cycles_v3.png')), 2), 's'); S.render.engine = 'BLENDER_EEVEE'
if '--video' in argv:
    os.makedirs(os.path.join(OUT, 'frames_v3'), exist_ok=True)
    S.render.filepath = os.path.join(OUT, 'frames_v3', 'f_'); S.render.image_settings.file_format = 'PNG'
    t = time.time(); bpy.ops.render.render(animation=True); dt = time.time() - t
    print('VIDEO', N, 'frames', round(dt, 1), 's', round(dt / N, 2), 's/frame')
