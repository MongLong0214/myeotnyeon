"""Realistic 3D test (Ulsan bar revenge case): bar interior, two MPFB humans, three shots, keyframed poses.
Run: blender -b --python src/scene.py -- [--still F,F,...] [CYC_FRAME=F env] [--video]
Writes out/scene.blend, stills to out/still_FFFF.png, frames to out/frames/."""
import bpy, sys, os, math, time
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'out'); sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
import humans

S = bpy.context.scene
FPS, N = 30, 300
S.render.fps = FPS; S.frame_start = 0; S.frame_end = N - 1
S.render.resolution_x, S.render.resolution_y = 1080, 1920

# ---------------- materials ----------------
def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, alpha=1.0, transmission=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if transmission: b.inputs['Transmission Weight'].default_value = transmission
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    return m

def box(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m)
    bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object, 'shade_auto_smooth') else None
    return o

def cyl(name, loc, r, h, m, verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    o = bpy.context.object; o.name = name; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

WALL = mat('wall', (0.09, 0.07, 0.065), 0.85)
FLOOR = mat('floor', (0.05, 0.035, 0.03), 0.35)
WOOD = mat('wood', (0.16, 0.07, 0.035), 0.3)
TOP = mat('countertop', (0.03, 0.025, 0.02), 0.15, 0.0)
GLASS = [mat('glass%d' % i, c, 0.05, 0, None, 0, 1, 0.9) for i, c in enumerate([(0.35, 0.18, 0.05), (0.1, 0.25, 0.12), (0.5, 0.45, 0.4), (0.25, 0.05, 0.05)])]
SHELF_GLOW = mat('shelfglow', (1, 0.6, 0.3), 0.5, 0, (1.0, 0.55, 0.25), 6.0)
NEON = mat('neon', (1, 0.1, 0.2), 0.5, 0, (1.0, 0.08, 0.15), 18.0)
BULB = mat('bulb', (1, 0.8, 0.5), 0.5, 0, (1.0, 0.7, 0.4), 40.0)
DOOR = mat('door', (0.12, 0.1, 0.09), 0.4, 0.3)
STREET = mat('street', (0.2, 0.25, 0.35), 0.5, 0, (0.35, 0.45, 0.7), 2.5)

# ---------------- room: man enters from -Y (door wall y=-3), counter front edge y=0.95, back bar y=2.6 ----------------
box('floor', (0, 0, -0.05), (10, 10, 0.1), FLOOR)
box('ceiling', (0, 0, 3.0), (10, 10, 0.1), WALL)
box('backwall', (0, 3.0, 1.5), (10, 0.1, 3), WALL)
box('wallL', (-3.5, 0, 1.5), (0.1, 10, 3), WALL); box('wallR', (3.5, 0, 1.5), (0.1, 10, 3), WALL)
# door wall with a 1.0 m opening at x=0.6
box('frontwall_a', (-2.0, -3.0, 1.5), (3.0, 0.15, 3), WALL); box('frontwall_b', (2.55, -3.0, 1.5), (1.9, 0.15, 3), WALL)
box('frontwall_top', (0.6, -3.0, 2.6), (1.1, 0.15, 0.8), WALL)
sg = box('street_glow', (0.6, -4.6, 1.3), (3, 0.1, 3), STREET); sg.visible_camera = False
bpy.ops.object.empty_add(location=(0.1, -3.0, 0)); hinge = bpy.context.object; hinge.name = 'door_hinge'
door = box('door', (0.6, -3.0, 1.1), (0.95, 0.06, 2.2), DOOR); door.parent = hinge; door.location = (0.5, 0, 1.1)
handle = cyl('handle', (0.9, -3.05, 1.05), 0.02, 0.3, mat('steel', (0.6, 0.6, 0.6), 0.25, 1)); handle.parent = door
handle.location = (0.38, -0.05, -0.05)
# counter
box('counter_body', (0, 1.25, 0.5), (4.2, 0.6, 1.0), WOOD)
box('counter_top', (0, 1.2, 1.03), (4.4, 0.75, 0.06), TOP)
# back bar shelves with bottles
for zi, z in enumerate((1.25, 1.65, 2.05)):
    box('shelf%d' % zi, (0, 2.85, z), (4.0, 0.3, 0.03), WOOD)
    box('shelfglow%d' % zi, (0, 2.95, z + 0.02), (4.0, 0.02, 0.02), SHELF_GLOW)
    for k in range(18):
        x = -1.8 + k * 0.21 + 0.03 * math.sin(k * 7 + zi)
        h = 0.26 + 0.06 * math.sin(k * 3.1 + zi)
        cyl('bottle%d_%d' % (zi, k), (x, 2.82, z + h / 2 + 0.02), 0.038, h, GLASS[(k + zi) % 4], 16)
# neon sign + pendant lamps over the counter
box('neon', (-1.4, 2.93, 2.45), (0.9, 0.03, 0.05), NEON)
for i, x in enumerate((-1.2, 0.0, 1.2)):
    cyl('cord%d' % i, (x, 1.1, 2.6), 0.005, 0.8, WALL, 6)
    cyl('shade%d' % i, (x, 1.1, 2.15), 0.14, 0.12, mat('shade%d' % i, (0.05, 0.05, 0.05), 0.4, 0.6), 24)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(x, 1.1, 2.07)); bpy.context.object.data.materials.append(BULB)
    bpy.ops.object.light_add(type='SPOT', location=(x, 1.1, 2.05)); L = bpy.context.object
    L.data.energy = 220; L.data.color = (1.0, 0.72, 0.45); L.data.spot_size = math.radians(85); L.data.spot_blend = 0.6
    L.data.shadow_soft_size = 0.06
# cool fill from the door, red bounce from the neon, warm back-bar rim
bpy.ops.object.light_add(type='AREA', location=(1.6, -4.9, 2.2), rotation=(math.radians(70), 0, math.radians(20))); L = bpy.context.object
L.data.energy = 70; L.data.size = 1.0; L.data.color = (0.55, 0.65, 1.0)
bpy.ops.object.light_add(type='POINT', location=(-1.4, 2.6, 2.3)); L = bpy.context.object; L.data.energy = 60; L.data.color = (1, 0.1, 0.2)
bpy.ops.object.light_add(type='AREA', location=(0, 2.7, 1.8), rotation=(math.radians(-90), 0, 0)); L = bpy.context.object
L.data.energy = 25; L.data.size = 3.5; L.data.color = (1.0, 0.6, 0.3)
# hard top-side key over the man at the counter: brow and eye sockets fall into shadow
bpy.ops.object.light_add(type='SPOT', location=(0.75, 0.55, 2.55)); L = bpy.context.object
L.data.energy = 260; L.data.color = (1.0, 0.75, 0.5); L.data.spot_size = math.radians(40); L.data.spot_blend = 0.4; L.data.shadow_soft_size = 0.12
L.rotation_euler = (math.radians(12), math.radians(14), 0)
# faint cool rim on the man's back in shot 1 so the silhouette reads
bpy.ops.object.light_add(type='SPOT', location=(1.4, -1.8, 2.4)); L = bpy.context.object
L.data.energy = 30; L.data.color = (0.6, 0.7, 1.0); L.data.spot_size = math.radians(30); L.rotation_euler = (math.radians(-125), math.radians(-25), 0)

# haze
W = bpy.data.worlds.new('world'); S.world = W; W.use_nodes = True
W.node_tree.nodes['Background'].inputs['Color'].default_value = (0.002, 0.002, 0.003, 1)
vol = W.node_tree.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = 0.0025
vol.inputs['Color'].default_value = (0.9, 0.85, 0.8, 1); vol.inputs['Anisotropy'].default_value = 0.4
W.node_tree.links.new(vol.outputs['Volume'], W.node_tree.nodes['World Output'].inputs['Volume'])

# ---------------- humans ----------------
man_b, man = humans.make('man', 1.0, 0.42, 'young_asian_male', 'short02', ['male_casualsuit05', 'shoes01'], 'eyebrow006', muscle=0.62, weight=0.55, height=0.6)
emp_b, emp = humans.make('emp', 0.85, 0.3, 'young_asian_male', 'short04', ['male_casualsuit01', 'shoes02'], 'eyebrow002', height=0.45, weight=0.4)
for o in bpy.data.objects:  # dark hair (asset default reads grey under warm light)
    if '.short0' in o.name or 'casualsuit05' in o.name:
        for m in o.data.materials:
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED':
                        for l in list(n.inputs['Base Color'].links): m.node_tree.links.remove(l)
                        n.inputs['Base Color'].default_value = (0.012, 0.009, 0.007, 1) if '.short0' in o.name else (0.025, 0.028, 0.026, 1)
man.rotation_euler = (0, 0, math.pi)  # faces +Y (into the bar); MPFB humans face -Y
EMP0 = Vector((0.2, 1.9, 0))

# ---------------- posing: world-space aim / rotate, solved parent-first ----------------
VL = bpy.context.view_layer
def upd(): VL.update()
def P(rig, n): b = rig.pose.bones[n]; b.rotation_mode = 'QUATERNION'; return b
def _apply(rig, b, R):
    upd(); W = (rig.matrix_world @ b.matrix).to_3x3().normalized(); Rl = b.rotation_quaternion.to_matrix()
    A = W @ Rl.inverted(); b.rotation_quaternion = ((A.inverted() @ R @ A) @ Rl).to_quaternion()
def rotw(rig, n, axis, deg): _apply(rig, P(rig, n), Matrix.Rotation(math.radians(deg), 3, Vector(axis)))
def aim(rig, n, d):
    b = P(rig, n); upd(); cur = ((rig.matrix_world @ b.matrix).to_3x3() @ Vector((0, 1, 0))).normalized()
    _apply(rig, b, cur.rotation_difference(Vector(d).normalized()).to_matrix())
def wpos(rig, n, tail=False): upd(); b = rig.pose.bones[n]; return rig.matrix_world @ (b.tail if tail else b.head)
def blen(rig, a, b): return (rig.data.bones[b].tail_local - rig.data.bones[a].head_local).length
def arm(rig, s, hand, pole):
    """two-bone solve: shoulder -> elbow -> hand target, elbow bent toward pole (world vector)"""
    sh = wpos(rig, 'upperarm01.' + s); L1 = blen(rig, 'upperarm01.' + s, 'upperarm02.' + s); L2 = blen(rig, 'lowerarm01.' + s, 'lowerarm02.' + s)
    v = Vector(hand) - sh; d = min(v.length, (L1 + L2) * 0.999); u = v.normalized()
    a = (L1 * L1 + d * d - L2 * L2) / (2 * d); h = math.sqrt(max(0.0, L1 * L1 - a * a))
    pv = Vector(pole) - u * Vector(pole).dot(u); pv = pv.normalized() if pv.length > 1e-6 else Vector((0, 0, -1))
    el = sh + u * a + pv * h
    aim(rig, 'upperarm01.' + s, el - sh); aim(rig, 'lowerarm01.' + s, Vector(hand) - wpos(rig, 'lowerarm01.' + s))
def reset(rig):
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0)
KEYED = ['root', 'spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01', 'neck02', 'head'] + \
    [p + s for s in ('.L', '.R') for p in ('clavicle', 'upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist', 'upperleg01', 'lowerleg01', 'foot')]
def key(rig, f):
    for n in KEYED:
        if n in rig.pose.bones: P(rig, n).keyframe_insert('rotation_quaternion', frame=f)
    rig.keyframe_insert('location', frame=f)
def lerp(a, b, t): return a + (b - a) * t
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def side(rig, s):  # world direction of the character's own left/right
    fwd = rig.matrix_world.to_3x3() @ Vector((0, -1, 0)); left = rig.matrix_world.to_3x3() @ Vector((1, 0, 0))
    return left if s == 'L' else -left
def relaxed_arms(rig, f, ph=0.0, out=0.16):
    fwd = rig.matrix_world.to_3x3() @ Vector((0, -1, 0))
    for s in ('L', 'R'):
        sh = wpos(rig, 'upperarm01.' + s); sw = 0.02 * math.sin(f / 17 + ph + (s == 'R'))
        hand = sh + side(rig, s) * out + fwd * (0.06 + sw) + Vector((0, 0, -0.55))
        arm(rig, s, hand, -fwd + Vector((0, 0, -0.2)))
def breathe(rig, f, amp=1.0, ph=0.0):
    a = amp * math.sin(2 * math.pi * f / 100 + ph); rotw(rig, 'spine02', side(rig, 'L'), a); rotw(rig, 'neck01', side(rig, 'L'), -0.6 * a)

def pose_man(f):
    reset(man); fwd = Vector((0, 1, 0)); right = Vector((1, 0, 0))  # his right side is world +X
    if f < 105:
        t = ease((f - 26) / 79)
        man.location = (0.6, lerp(-3.75, -2.1, t), 0)
        walking = 1.0 if 26 < f < 105 else 0.0
        ph = (f - 26) / 79 * math.pi * 3
        for s, sg in (('L', 1), ('R', -1)):
            sw = sg * math.sin(ph) * walking
            rotw(man, 'upperleg01.' + s, right, 16 * sw)
            rotw(man, 'lowerleg01.' + s, right, -14 * max(0.0, -sw) - 4 * walking)
        rotw(man, 'spine03', right, -3)  # slight forward hunch
        breathe(man, f)
        relaxed_arms(man, f, out=0.14)
        push = ease((f - 6) / 18) * (1 - ease((f - 50) / 22))
        if push > 0.01:  # right hand flat on the door at the handle, follows the swing
            sh = wpos(man, 'upperarm01.R'); door_pt = Vector((0.92, -3.0 + 0.35 * ease((f - 12) / 28), 1.08))
            rest = sh + right * 0.16 + fwd * 0.06 + Vector((0, 0, -0.55))
            arm(man, 'R', rest.lerp(door_pt, push), Vector((0.6, -0.2, -1.0)))
        rotw(man, 'head', Vector((0, 0, 1)), 6 * math.sin(f / 31))
    else:
        man.location = (0.38, 0.38, 0)
        lean = ease((f - 106) / 26)
        rotw(man, 'spine04', right, -9 * lean); rotw(man, 'spine03', right, -10 * lean); rotw(man, 'spine02', right, -6 * lean)
        breathe(man, f, 0.8)
        for s, x in (('L', -0.3), ('R', 0.3)):
            sh = wpos(man, 'upperarm01.' + s); rest = sh + side(man, s) * 0.14 + fwd * 0.06 + Vector((0, 0, -0.55))
            hand = Vector((0.38 + x, 0.9, 1.07))
            arm(man, s, rest.lerp(hand, lean), side(man, s) * 0.8 + Vector((0, -0.3, -0.4)))
        rotw(man, 'neck01', right, -8 * lean)
        rotw(man, 'head', right, 7 * ease((f - 150) / 30))  # chin up toward the employee after the lean
        rotw(man, 'head', Vector((0, 0, 1)), 16 * ease((f - 130) / 40) - 10 * ease((f - 215) / 40) + 2.0 * math.sin(f / 21))

def pose_emp(f):
    reset(emp); back = ease((f - 222) / 28)
    emp.location = EMP0 + Vector((0, 0.42 * back, 0))
    fwd = Vector((0, -1, 0)); right = Vector((-1, 0, 0))
    rotw(emp, 'spine03', right, 7 * back); rotw(emp, 'spine02', right, 4 * back)
    breathe(emp, f, 1.2 + 1.8 * back, 1.3)
    relaxed_arms(emp, f, 0.7, out=0.12)
    if back > 0.01:
        for s in ('L', 'R'):
            sh = wpos(emp, 'upperarm01.' + s); rest = sh + side(emp, s) * 0.12 + fwd * 0.06 + Vector((0, 0, -0.55))
            guard = sh + fwd * 0.3 + side(emp, s) * 0.02 + Vector((0, 0, -0.18))
            arm(emp, s, rest.lerp(guard, back), Vector((0, 0, -1)) + side(emp, s) * 0.5)
    rotw(emp, 'head', right, 9 * back)
    rotw(emp, 'head', Vector((0, 0, 1)), (2.5 * math.sin(f * 1.7) * back) + 4 * math.sin(f / 27))

t0 = time.time()
for f in range(0, N, 3):
    S.frame_set(f); pose_man(f); key(man, f); pose_emp(f); key(emp, f)
print('POSED', round(time.time() - t0, 1), 's')
# door swing: opens 0..80 deg between f 12 and 40
for f, a in ((0, 0), (12, 0), (40, 78), (299, 82)):
    hinge.rotation_euler = (0, 0, math.radians(a)); hinge.keyframe_insert('rotation_euler', frame=f)

# ---------------- cameras (one per shot, bound with markers) ----------------
def cam(name, f0, f1, loc0, loc1, look0, look1, lens, fstop, focus0, focus1=None):
    bpy.ops.object.camera_add(); c = bpy.context.object; c.name = name
    c.data.lens = lens; c.data.sensor_width = 24; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop
    bpy.ops.object.empty_add(); tgt = bpy.context.object; tgt.name = name + '_look'
    tr = c.constraints.new('TRACK_TO'); tr.target = tgt; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    bpy.ops.object.empty_add(); fo = bpy.context.object; fo.name = name + '_focus'; c.data.dof.focus_object = fo
    for f, lo, lk, fc in ((f0, loc0, look0, focus0), (f1, loc1, look1, focus1 or focus0)):
        c.location = lo; c.keyframe_insert('location', frame=f)
        tgt.location = lk; tgt.keyframe_insert('location', frame=f)
        fo.location = fc; fo.keyframe_insert('location', frame=f)
    m = S.timeline_markers.new(name, frame=f0); m.camera = c
    return c, fo

cam('shot1', 0, 104, (0.95, -5.6, 1.55), (0.85, -4.4, 1.62), (0.55, -2.6, 1.45), (0.5, -1.5, 1.5), 32, 2.0, (0.6, -3.4, 1.4), (0.6, -2.4, 1.45))
# shot 2: low angle from behind the counter (employee side), looking up at the man; face half in shadow
cam('shot2', 105, 209, (-0.5, 1.8, 1.1), (-0.4, 1.75, 1.08), (0.38, 0.55, 1.52), (0.38, 0.58, 1.5), 45, 1.8, (0.38, 0.6, 1.5))
# shot 3: over the man's shoulder toward the employee; focus racks from her (f 215..245) to his shoulder (f 255..299)
c3, f3 = cam('shot3', 210, 299, (0.75, -0.35, 1.6), (0.7, -0.2, 1.58), (0.1, 2.2, 1.45), (0.1, 2.3, 1.45), 55, 1.6, (0.15, 2.1, 1.5))
for f, p in ((210, (0.15, 2.1, 1.5)), (246, (0.15, 2.3, 1.5)), (262, (0.4, 0.5, 1.55)), (299, (0.4, 0.5, 1.55))):
    f3.location = p; f3.keyframe_insert('location', frame=f)
S.camera = bpy.data.objects['shot1']

# ---------------- render settings ----------------
eng = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
S.render.engine = eng
ee = S.eevee
for k, v in (('taa_render_samples', 48), ('use_raytracing', True), ('volumetric_tile_size', '2'), ('volumetric_samples', 128), ('volumetric_shadow_samples', 32),
             ('use_shadows', True), ('volumetric_end', 12.0), ('shadow_ray_count', 2), ('shadow_step_count', 8), ('shadow_resolution_scale', 1.0)):
    try: setattr(ee, k, v)
    except Exception as e: print('eevee setting', k, e)
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [i.identifier for i in S.view_settings.bl_rna.properties['look'].enum_items] else 'None'
S.view_settings.exposure = 0.3
S.render.film_transparent = False
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT, 'scene.blend')))

def still(f, path, engine=None):
    if engine: S.render.engine = engine
    S.frame_set(f); S.render.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); return time.time() - t

if '--still' in argv:
    for f in map(int, argv[argv.index('--still') + 1].split(',')):
        print('STILL', f, round(still(f, os.path.join(OUT, 'still_%04d.png' % f)), 2), 's')
if os.environ.get('CYC_FRAME'):
    f = int(os.environ['CYC_FRAME']); S.cycles.samples = 256; S.cycles.device = 'GPU'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.get_devices()
        for d in prefs.devices: d.use = True
    except Exception as e: print('cycles device', e)
    S.cycles.use_denoising = True
    print('CYCLES', f, round(still(f, os.path.join(OUT, 'compare_cycles.png'), 'CYCLES'), 2), 's')
    S.render.engine = eng
if '--video' in argv:
    os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
    S.render.filepath = os.path.join(OUT, 'frames', 'f_'); S.render.image_settings.file_format = 'PNG'
    t = time.time(); bpy.ops.render.render(animation=True); dt = time.time() - t
    print('VIDEO', N, 'frames', round(dt, 1), 's', round(dt / N, 2), 's/frame')
