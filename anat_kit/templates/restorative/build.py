"""Build cache/cavity.blend: the sectioned lower first molar of the root-canal episode with a fissure cavity,
its removal, etching, bonding, two composite increments, light curing and finishing. One scene unit is a millimetre.

    Blender -b --factory-startup -P build.py

Materials, lights, world and instrument meshes are the published root-canal scene's (anat_rootcanal/production/build.py).
The camera and everything that depends on the shot are set per frame by render.py from shots.py, so a dissolve can
render the incoming shot on the outgoing shot's frames.
"""
import bpy, math, random, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths
WORK = paths.SRC; CACHE = paths.CACHE
RC = paths.ROOTCANAL / '.cache'
ASSETS = WORK / 'episodes/anat_wisdom/astra_surgery/assets'
sys.path.insert(0, str(HERE))
from motion import bur_tip, CUT, X0, Y0, LESION_D, LESION_E
import shots as SH
D = bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.fps = 30; S.frame_start = 0; S.frame_end = 899; S.unit_settings.system = 'METRIC'; S.unit_settings.scale_length = .001
S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'
S.cycles.max_bounces = 5; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 3; S.cycles.transmission_bounces = 3
S.render.resolution_x = 1080; S.render.resolution_y = 1920; S.render.resolution_percentage = 100
S.render.image_settings.file_format = 'PNG'; S.render.use_persistent_data = True
S.view_settings.view_transform = 'AgX'
rng = random.Random(396); tau = 2 * math.pi
materials = {}


def shade(name, cols, rough, scale, relief=.025, metal=0, coat=0, sss=0, imagefile=None, usage='bump'):
    mat = D.materials.new(name); mat.use_nodes = True; materials[name] = mat
    nt = mat.node_tree; nodes = nt.nodes; link = nt.links.new
    bs = nodes.get('Principled BSDF'); bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal; bs.inputs['Coat Weight'].default_value = coat; bs.inputs['Coat Roughness'].default_value = min(.24, rough)
    bs.inputs['Subsurface Weight'].default_value = sss; bs.inputs['Subsurface Scale'].default_value = .15
    tc = nodes.new('ShaderNodeTexCoord'); noise = nodes.new('ShaderNodeTexNoise'); link(tc.outputs['Object'], noise.inputs['Vector']); noise.inputs['Scale'].default_value = scale; noise.inputs['Detail'].default_value = 3.8; noise.inputs['Roughness'].default_value = .65
    ramp = nodes.new('ShaderNodeValToRGB'); c = ramp.color_ramp; c.elements[0].position = .23; c.elements[0].color = (*cols[0], 1); c.elements[1].position = .76; c.elements[1].color = (*cols[-1], 1)
    if len(cols) == 3: c.elements.new(.49).color = (*cols[1], 1)
    link(noise.outputs['Fac'], ramp.inputs[0]); link(ramp.outputs[0], bs.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .29; bump.inputs['Distance'].default_value = relief
    fine = nodes.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = scale * 5.2; fine.inputs['Detail'].default_value = 2
    link(tc.outputs['Object'], fine.inputs[0]); link(fine.outputs[0], bump.inputs['Height']); link(bump.outputs[0], bs.inputs['Normal'])
    if imagefile:
        tex = nodes.new('ShaderNodeTexImage'); tex.image = D.images.load(str(ASSETS / imagefile), check_existing=True)
        tex.projection = 'BOX'; tex.projection_blend = .22; link(tc.outputs['Generated'], tex.inputs['Vector'])
        if usage == 'rough':
            tex.image.colorspace_settings.name = 'Non-Color'
            mapper = nodes.new('ShaderNodeMapRange'); link(tex.outputs[0], mapper.inputs[0]); mapper.inputs['To Min'].default_value = rough * .6; mapper.inputs['To Max'].default_value = rough * 1.4; link(mapper.outputs[0], bs.inputs['Roughness'])
        elif usage == 'color':
            mix = nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = .32; link(ramp.outputs[0], mix.inputs[1]); link(tex.outputs[0], mix.inputs[2]); link(mix.outputs[0], bs.inputs['Base Color'])
        else:
            tex.image.colorspace_settings.name = 'Non-Color'; extra = nodes.new('ShaderNodeBump'); extra.inputs['Distance'].default_value = relief * 1.15; extra.inputs['Strength'].default_value = .28; link(tex.outputs[0], extra.inputs['Height']); link(bump.outputs[0], extra.inputs['Normal']); link(extra.outputs[0], bs.inputs['Normal'])
    return mat


def M(n, a, b, r=.32, s=1, d=.025, **kw): return shade(n, [a, b], r, s, d, **kw)


def tooth_pair(suffix=''):
    ivory = M('Hydrated enamel' + suffix, (.49, .45, .35), (.93, .86, .71), .24, .83, .012, coat=.28, sss=.12)
    dentin = M('Tubular dentin' + suffix, (.37, .213, .095), (.78, .56, .30), .34, 1.4, .045, sss=.11, imagefile='coral_gravel_disp_1k.jpg')
    return ivory, dentin


ivory, dentin = tooth_pair(); ivory_p, dentin_p = tooth_pair(' • carious')
with D.libraries.load(str(WORK / 'episodes/anat_wisdom/wisdom_draft34.blend')) as (a, b): b.materials = ['Enamel3', 'Dentin']
# The published scene carries the earlier enamel and cut-face closures at a calibrated strength; keep that look.
for targets, old in [((ivory, ivory_p), D.materials['Enamel3']), ((dentin, dentin_p), D.materials['Dentin'])]:
    grp = D.node_groups.new('Wisdom look • ' + old.name, 'ShaderNodeTree'); grp.interface.new_socket(name='Surface', in_out='OUTPUT', socket_type='NodeSocketShader')
    legacy = grp.nodes.new('ShaderNodeBsdfPrincipled'); legacy_bs = next(n for n in old.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for i in legacy_bs.inputs:
        other = legacy.inputs.get(i.name)
        if other and hasattr(i, 'default_value') and not i.is_linked:
            try: other.default_value = i.default_value
            except (TypeError, ValueError): pass
    gout = grp.nodes.new('NodeGroupOutput'); grp.links.new(legacy.outputs[0], gout.inputs[0])
    for target in targets:
        nt = target.node_tree; bs = nt.nodes.get('Principled BSDF'); node = nt.nodes.new('ShaderNodeGroup'); node.node_tree = grp
        mix = nt.nodes.new('ShaderNodeMixShader'); mix.inputs[0].default_value = .09; nt.links.new(bs.outputs[0], mix.inputs[1]); nt.links.new(node.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], nt.nodes.get('Material Output').inputs[0])


def caries_group():
    """Lesion mask in object space (= millimetres): two ellipsoids whose reach is set per frame by render.py (nodes gD, gE)."""
    g = D.node_groups.new('Caries front', 'ShaderNodeTree')
    for name in ('Mask', 'Core'): g.interface.new_socket(name=name, in_out='OUTPUT', socket_type='NodeSocketFloat')
    n = g.nodes; L = g.links.new
    tc = n.new('ShaderNodeTexCoord'); out = n.new('NodeGroupOutput')

    def reach(centre, radii, name, start):
        sub = n.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; L(tc.outputs['Object'], sub.inputs[0]); sub.inputs[1].default_value = centre
        div = n.new('ShaderNodeVectorMath'); div.operation = 'DIVIDE'; L(sub.outputs[0], div.inputs[0]); div.inputs[1].default_value = radii
        ln = n.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(div.outputs[0], ln.inputs[0])
        val = n.new('ShaderNodeValue'); val.name = name; val.outputs[0].default_value = start
        q = n.new('ShaderNodeMath'); q.operation = 'DIVIDE'; L(ln.outputs['Value'], q.inputs[0]); L(val.outputs[0], q.inputs[1]); return q
    a = reach(LESION_D[0], LESION_D[1], 'gD', 1.); b = reach(LESION_E[0], LESION_E[1], 'gE', 1.)
    mn = n.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; L(a.outputs[0], mn.inputs[0]); L(b.outputs[0], mn.inputs[1])
    noise = n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 2.6; noise.inputs['Detail'].default_value = 4; L(tc.outputs['Object'], noise.inputs['Vector'])
    add = n.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; L(noise.outputs['Fac'], add.inputs[0]); add.inputs[1].default_value = .30; L(mn.outputs[0], add.inputs[2])
    for sock, lo, hi in (('Mask', .98, 1.12), ('Core', .70, 1.06)):
        mr = n.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; L(add.outputs[0], mr.inputs[0])
        mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi; mr.inputs['To Min'].default_value = 1; mr.inputs['To Max'].default_value = 0
        L(mr.outputs[0], out.inputs[sock])
    return g


front = caries_group()
for mat in (ivory_p, dentin_p):
    nt = mat.node_tree; bs = nt.nodes.get('Principled BSDF'); L = nt.links.new
    g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = front
    ramp = nt.nodes.new('ShaderNodeValToRGB'); c = ramp.color_ramp
    c.elements[0].position = 0; c.elements[0].color = (.40, .20, .05, 1); c.elements[1].position = 1; c.elements[1].color = (.006, .003, .002, 1)
    c.elements.new(.30).color = (.11, .042, .012, 1); c.elements.new(.62).color = (.018, .008, .004, 1)
    L(g.outputs['Core'], ramp.inputs[0])
    base = bs.inputs['Base Color'].links[0].from_socket
    mix = nt.nodes.new('ShaderNodeMixRGB'); L(g.outputs['Mask'], mix.inputs[0]); L(base, mix.inputs[1]); L(ramp.outputs[0], mix.inputs[2]); L(mix.outputs[0], bs.inputs['Base Color'])
    ro = nt.nodes.new('ShaderNodeMapRange'); L(g.outputs['Mask'], ro.inputs[0]); ro.inputs['To Min'].default_value = bs.inputs['Roughness'].default_value; ro.inputs['To Max'].default_value = .82
    for l in list(bs.inputs['Roughness'].links): nt.links.remove(l)
    L(ro.outputs[0], bs.inputs['Roughness'])
    cw = nt.nodes.new('ShaderNodeMapRange'); L(g.outputs['Mask'], cw.inputs[0]); cw.inputs['To Min'].default_value = bs.inputs['Coat Weight'].default_value; cw.inputs['To Max'].default_value = .0       # a glossy black wall mirrors the softbox and reads as metal; rot is dull
    L(cw.outputs[0], bs.inputs['Coat Weight'])

pdl = M('Periodontal ligament', (.19, .069, .054), (.49, .26, .20), .31, 3, .045, sss=.16)
pulp = M('Vital pulp', (.33, .060, .055), (.66, .20, .17), .25, 2, .05, coat=.34, sss=.22)
bone = shade('Exposed cancellous bone', [(.23, .117, .061), (.44, .265, .15), (.67, .48, .30)], .46, .76, .16, imagefile='coral_gravel_disp_1k.jpg')
marrow = M('Cut marrow', (.145, .049, .031), (.39, .155, .089), .35, .93, .065, sss=.17)
gum = M('Moist attached gingiva', (.32, .080, .081), (.70, .26, .23), .29, .65, .085, coat=.32, sss=.30, imagefile='clinical_attached.png', usage='color')
metal = M('Satin instrument steel', (.40, .45, .48), (.78, .80, .79), .235, 3, .009, metal=.94, imagefile='Metal032_1K-JPG_Roughness.jpg', usage='rough')
bright = M('Polished flute edge', (.61, .67, .7), (.84, .9, .94), .15, 3, .006, metal=.98)
dark = M('Instrument recess', (.025, .036, .04), (.12, .16, .18), .3, 2, metal=.82)
comp = M('Composite resin', (.80, .77, .66), (.97, .94, .84), .30, 2.4, .012, coat=.12, sss=.06)
plastic = M('Syringe tip plastic', (.012, .03, .12), (.03, .08, .26), .33, 3, .01, coat=.3)
white = M('Applicator handle', (.62, .64, .66), (.86, .88, .90), .36, 3, .012, coat=.2)
fibre = M('Applicator fibres', (.32, .52, .10), (.62, .80, .22), .7, 9, .09)
guide = M('Light guide', (.012, .012, .014), (.05, .05, .06), .22, 3, .006, coat=.5)
oral = M('Defocused oral lining', (.056, .017, .022), (.23, .062, .060), .34, .23, .11, coat=.28, sss=.17, imagefile='leather_red_02_rough_1k.jpg', usage='rough')


def film(name, colour, alpha, rough, transmission):
    """Thin layer revealed from the cavity floor upwards: render.py sets `level` (mm) and `amount` per frame."""
    mat = D.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; L = nt.links.new
    bs = nt.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value = (*colour, 1); bs.inputs['Roughness'].default_value = rough
    bs.inputs['Transmission Weight'].default_value = transmission; bs.inputs['Coat Weight'].default_value = .6; bs.inputs['IOR'].default_value = 1.4
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 1.8; L(tc.outputs['Object'], noise.inputs['Vector'])
    wav = nt.nodes.new('ShaderNodeMath'); wav.operation = 'MULTIPLY_ADD'; L(noise.outputs['Fac'], wav.inputs[0]); wav.inputs[1].default_value = .5; L(sep.outputs['Z'], wav.inputs[2])
    level = nt.nodes.new('ShaderNodeValue'); level.name = 'level'; level.outputs[0].default_value = 0
    amount = nt.nodes.new('ShaderNodeValue'); amount.name = 'amount'; amount.outputs[0].default_value = alpha
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; L(wav.outputs[0], lt.inputs[0]); L(level.outputs[0], lt.inputs[1])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L(lt.outputs[0], mul.inputs[0]); L(amount.outputs[0], mul.inputs[1])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    L(mul.outputs[0], mix.inputs[0]); L(tr.outputs[0], mix.inputs[1]); L(bs.outputs[0], mix.inputs[2]); L(mix.outputs[0], nt.nodes.get('Material Output').inputs[0])
    return mat


gel = film('Etchant gel', (.02, .16, .78), .93, .16, .25)
bond = film('Adhesive film', (.95, .88, .62), .55, .05, .85)


def mesh(name, v, f, mat=None, smooth=True):
    me = D.meshes.new(name); me.from_pydata(v.tolist() if isinstance(v, np.ndarray) else v, [], f.tolist() if isinstance(f, np.ndarray) else f); me.update()
    ob = D.objects.new(name, me); S.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    return ob


def stored(key, name, mat, cache=CACHE):
    d = np.load(cache / (key + '.npz')); return mesh(name, d['v'], d['f'], mat)


def empty(name):
    o = D.objects.new(name, None); S.collection.objects.link(o); return o


def key(o, prop, frame, val):
    setattr(o, prop, val); o.keyframe_insert(data_path=prop, frame=frame)


def visible(o, ranges):
    keys = {0: False}
    for a, b in ranges: keys[a] = True; keys[b + 1] = False
    for f, show in sorted(keys.items()):
        for k in ['hide_render', 'hide_viewport']: key(o, k, f, not show)


def ball(name, loc, scale, mat, organic=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=loc); o = bpy.context.object; o.name = name
    if organic:
        seed = rng.uniform(0, 6)
        for v in o.data.vertices:
            x, y, z = v.co; v.co *= 1 + organic * (.55 * math.sin(x * 6 + 2 * z + seed) * math.sin(y * 4 - z * 3) + .30 * math.sin(z * 7 - 3 * x + seed) + .15 * math.cos(x * 13 + y * 7))
    o.scale = scale; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return o


def tube(name, pts, radii, mat, sides=16):
    p = np.array(pts, float); tan = np.gradient(p, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]
    ref = np.tile([0., 1., 0.], (len(p), 1)); ref[np.abs(tan[:, 1]) > .94] = [1., 0, 0]
    n = np.cross(tan, ref); n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(tan, n)
    ang = np.arange(sides) * tau / sides; v = p[:, None, :] + np.broadcast_to(radii, (len(p),))[:, None, None] * (n[:, None, :] * np.cos(ang)[None, :, None] + b[:, None, :] * np.sin(ang)[None, :, None])
    f = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(len(p) - 1) for i in range(sides)]
    f += [tuple(range(sides - 1, -1, -1)), tuple(range((len(p) - 1) * sides, len(p) * sides))]
    return mesh(name, v.reshape(-1, 3), f, mat)


def smooth_path(pts, n=28):
    """Resample a polyline through a Catmull-Rom curve so bent instruments have no facets."""
    p = np.array(pts, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(len(p) - 1):
        for t in np.linspace(0, 1, n // (len(p) - 1), endpoint=False):
            a, b, c, d = q[i:i + 4]; out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(p[-1]); return np.array(out)


def parent(o, p): o.parent = p; return o


section, exterior, tools, hard = [], [], [], []
# Sectioned tooth (never keyed: render.py shows it or the restored exterior by shot).
for k, n, m in [('m1', 'M1 • section with prepared cavity', dentin), ('enamel', 'M1 • enamel mantle', ivory), ('ligament', 'M1 • periodontal ligament', pdl), ('pulp', 'Vital pulp in chamber and canals', pulp)]:
    o = stored(k, n, m); section.append(o); hard.append(o)
for k, n, m in [('full', 'Restored M1 • exterior', dentin), ('full_enamel', 'Restored M1 • enamel', ivory), ('fill_full', 'Composite restoration • exterior', M('Composite resin • exterior', (.50, .45, .31), (.70, .64, .47), .46, 2.4, .012))]:
    o = stored(k, n, m); exterior.append(o); hard.append(o)
jaw = stored('jaw', 'FJ3289 • mandibular section', marrow); ging = stored('gingiva', 'FJ1253 • attached gingiva', gum)
trab = stored('trabecula', 'Alveolar trabeculae', bone); hard.append(trab); section += [jaw, ging, trab]
exterior += [stored('jaw_full', 'FJ3289 • mandible', bone), stored('gingiva_full', 'FJ1253 • gingiva', gum)]
# The plug's bump map must land where the body's does: the body samples it in its own bounding box (Generated coordinates).
bb = np.array([v.co[:] for v in section[0].data.vertices]); lo, size = bb.min(0), bb.max(0) - bb.min(0)
nt = dentin_p.node_tree; tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); tc = next(n for n in nt.nodes if n.type == 'TEX_COORD')
sub = nt.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; nt.links.new(tc.outputs['Object'], sub.inputs[0]); sub.inputs[1].default_value = lo.tolist()
div = nt.nodes.new('ShaderNodeVectorMath'); div.operation = 'DIVIDE'; nt.links.new(sub.outputs[0], div.inputs[0]); div.inputs[1].default_value = size.tolist()
nt.links.new(div.outputs[0], tex.inputs['Vector'])
for k in ['p2', 'm2']: hard.append(stored(k, k.upper() + ' • registered neighbor', ivory))
# The lesion and the tooth the bur removes with it: one mesh per cutting frame, enamel shell over each.
a, b = CUT
for f in range(a - 1, b + 1):
    span = [(0, a - 1)] if f == a - 1 else [(f, f)]
    for k, m in (('plug', dentin_p), ('plugen', ivory_p)):
        o = stored('%s%03d' % (k, f), ('Carious plug %03d' if k == 'plug' else 'Carious enamel %03d') % f, m); visible(o, span); hard.append(o)
        if f == a - 1: o['opening'] = True          # the loop pre-roll shows this one again
# What flies while the bur is engaged (owner, 29 Nov: debris and water spray, decay breaking out).
rot = M('Carious debris', (.006, .004, .003), (.085, .036, .012), .45, 6, .05, coat=.3)
spray = M('Coolant spray', (.60, .78, .82), (.92, .98, 1.), .08, 3, .004, coat=.5)
spray.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value = .85; spray.node_tree.nodes.get('Principled BSDF').inputs['IOR'].default_value = 1.333


def fling(name, f, life, r, mat, reach, rise, organic=0., spin=0.):
    """One particle thrown from the bur head: out and up, then falling, mostly towards the open side of the section."""
    x, y, z = bur_tip(f); z += .45; ang = rng.uniform(0, tau); side = rng.uniform(.5, 1.) * reach
    dx, dy = side * math.cos(ang), -abs(side * math.sin(ang)) * .9 - .25
    o = ball(name, (x, y, z), (r, r * .8, r * .7), mat, organic); visible(o, [(f, f + life)])
    for u in (0., .35, .7, 1.):
        ff = f + round(life * u); sc = 1. if u < .7 else .55
        key(o, 'location', ff, (x + dx * u, y + dy * u, z + rise * (4 * u * (1 - u)) + rise * .35 * u - (1.6 * rise * max(0, u - .6) ** 2)))
        key(o, 'scale', ff, (r * sc, r * .8 * sc, r * .7 * sc))
        if spin: key(o, 'rotation_euler', ff, (spin * u, spin * .6 * u, spin * 1.4 * u))


for i in range(420):   # coolant: fast and short-lived
    fling('Coolant droplet', int(rng.uniform(a, b)), rng.randint(4, 7), rng.uniform(.035, .10), spray, rng.uniform(1.6, 4.2), rng.uniform(.8, 3.0))
for i in range(150):   # dark slurry, thickest while the bur is still in the lesion
    fling('Carious slurry', int(a + (b - a) * rng.random() ** 1.6), rng.randint(5, 9), rng.uniform(.05, .15), rot, rng.uniform(1.0, 3.2), rng.uniform(.6, 2.2), .25)
for i in range(16):    # pieces of softened dentin and undermined enamel breaking out
    fling('Carious chunk' if i % 4 else 'Enamel chip', int(a + 4 + (b - a - 30) * (i / 16.) ** 1.3 + rng.uniform(-3, 3)), rng.randint(12, 17), rng.uniform(.22, .46), rot if i % 4 else ivory_p, rng.uniform(2.2, 4.6), rng.uniform(1.8, 3.4), .38, rng.uniform(3, 9))
# Handpiece (root-canal scene meshes). Two visits: cutting 196-376, finishing 762-824.
dr = empty('High-speed handpiece'); rot = parent(empty('Bur rotor'), dr)
for i in range(10):
    o = stored('bur_' + str(i), ['Round bur', 'Handpiece head', 'Handpiece handle', 'Head retainer'][i] if i < 4 else 'Machined flute', bright if i == 0 else dark if i >= 3 else metal, RC)
    parent(o, rot if i == 0 or i >= 4 else dr); visible(o, [(196, 376), (760, 812)]); tools.append(o)
for k, (px, py) in enumerate([(1.5, .5), (1.5, -.5), (-1.4, .4)]):   # coolant jets from the head to the bur
    jet = parent(tube('Coolant jet', [(px, py, 6.6), (px * .45, py * .45, 3.4), (.12 * px, .12 * py, 1.0)], [.07, .055, .03], spray, 8), dr); visible(jet, [(a - 6, b + 4)])
dr.scale = (.82,) * 3
for f in range(196, 378): key(dr, 'location', f, bur_tip(f)); key(rot, 'rotation_euler', f, (0, 0, (f - 196) * 1.13))
for f in range(760, 814):
    u = (f - 760) / 52.; lift = 7.5 * (1 - min(1, u / .12)) ** 2 + 8 * max(0, (u - .9) / .1) ** 2
    key(dr, 'location', f, (X0 + .85 * math.cos(u * 9), Y0 + .55 * math.sin(u * 9) - .2, 7.30 + .04 * math.sin(u * 31) + lift)); key(rot, 'rotation_euler', f, (0, 0, (f - 196) * 1.13))


def instrument(name, pieces, keys, span):
    """Rigid instrument: an empty at the working tip, keyed through (frame, x, y, z)."""
    rig = empty(name)
    for o in pieces: parent(o, rig); visible(o, [span]); tools.append(o)
    for f, x, y, z in keys: key(rig, 'location', f, (x, y, z))
    return rig


def ring(f0, f1, n, radius, z0, z1, phase=0., turns=1.):
    """Keys that walk the cavity wall from depth z0 to z1."""
    return [(round(f0 + (f1 - f0) * i / (n - 1)), X0 + radius * math.cos(phase + tau * turns * i / (n - 1)), Y0 + radius * .8 * math.sin(phase + tau * turns * i / (n - 1)) - .15, z0 + (z1 - z0) * i / (n - 1)) for i in range(n)]


# Etchant: blunt bent tip, gel film on the walls, then suction.
tip = tube('Etchant syringe tip', smooth_path([(0, 0, 0), (0, 0, 1.6), (.5, .1, 3.0), (2.6, .5, 5.2), (6.5, 1.2, 8.6)]), np.linspace(.17, .30, 29), plastic)
hub = tube('Etchant syringe hub', smooth_path([(6.5, 1.2, 8.6), (9.5, 1.8, 11.2), (17, 3.2, 17.6)], 12), np.linspace(.9, 1.5, 13), plastic, 24)
instrument('Etchant syringe', [tip, hub], [(402, X0 + 1, Y0, 15.), (412, X0 + .9, Y0 - .1, 4.75)] + ring(414, 458, 10, .95, 4.75, 6.5, 0, 1.6) + [(462, X0, Y0, 7.6), (472, X0 + 2, Y0, 16.)], (402, 472))
wall = stored('gel', 'Etchant on enamel and dentin', gel); visible(wall, [(410, 500)])
suct = empty('Suction tip')
for i in range(2):
    o = stored('suction_' + str(i), 'Aspirator ' + str(i), metal, RC); parent(o, suct); visible(o, [(468, 508)]); tools.append(o)
o = tube('Aspiration taper', [(0, 0, 0), (.08, 0, .6), (.09, .13, 3.7), (0, .29, 7.95)], [.28, .35, .53, .71], metal); parent(o, suct); visible(o, [(468, 508)]); tools.append(o)
o = ball('Aspirator opening', (0, -.18, .08), (.22, .15, .07), dark); parent(o, suct); visible(o, [(468, 508)])
suct.scale = (.70,) * 3
for f, x, z in [(468, 1.6, 15.), (478, .55, 5.6), (488, -.9, 5.2), (497, .2, 5.5), (508, 1.5, 15.5)]: key(suct, 'location', f, (X0 + x, Y0 - .1, z))
# Adhesive: micro-applicator, clear film, first light cure.
shaft = tube('Micro-applicator shaft', smooth_path([(0, 0, .3), (0, 0, 2.0), (.8, .2, 3.4), (4.0, .9, 6.6), (14, 2.4, 14.5)]), np.linspace(.16, .46, 29), white)
tuft = ball('Micro-applicator tuft', (0, 0, .28), (.42, .42, .5), fibre, .22)
instrument('Micro-applicator', [shaft, tuft], [(512, X0 + 1.5, Y0, 15.), (521, X0 + .8, Y0 - .1, 4.7)] + ring(523, 552, 8, .9, 4.7, 6.6, 1., 1.4) + [(556, X0, Y0, 8.), (564, X0 + 2, Y0, 16.)], (512, 564))
coat = stored('gel', 'Adhesive on the cavity walls', bond); coat.scale = (.995,) * 3; visible(coat, [(519, 640)])
# Curing light: black guide, lit face, blue spot on the tooth. Three exposures.
CURE = [(560, 596), (644, 678), (720, 756)]
lamp = empty('Curing light')
g1 = parent(tube('Curing light guide', smooth_path([(0, 0, 0), (0, 0, 3.0), (1.2, .6, 7.0), (5.0, 2.4, 13.0), (12, 5.5, 20.0)]), np.linspace(1.7, 2.2, 29), guide, 28), lamp); tools.append(g1)
face = D.materials.new('Curing light face'); face.use_nodes = True; fb = face.node_tree.nodes.get('Principled BSDF')
fb.inputs['Base Color'].default_value = (.05, .12, .5, 1); fb.inputs['Emission Color'].default_value = (.0, .10, 1., 1)
g2 = parent(ball('Curing light face', (0, 0, -.02), (1.5, 1.5, .12), face), lamp)
spot = D.lights.new('Curing light beam', 'SPOT'); spot.color = (.0, .12, 1.); spot.spot_size = 1.5; spot.spot_blend = .5; spot.shadow_soft_size = 1.5
beam = D.objects.new('Curing light beam', spot); S.collection.objects.link(beam); parent(beam, lamp); beam.location = (0, 0, -.35)
spill_l = D.lights.new('Curing light spill', 'POINT'); spill_l.color = (.0, .12, 1.); spill_l.shadow_soft_size = 3.0
spill = D.objects.new('Curing light spill', spill_l); S.collection.objects.link(spill); spill.location = (X0, -4.2, 8.4)   # blue reaching the cut face
lamp.rotation_euler = (math.radians(-22), math.radians(14), 0)        # tilted so the guide leaves towards the lingual side, behind the cut
for o in (g1, g2): visible(o, CURE)
for a0, b0 in CURE:
    rest = (X0 + .5, Y0 + 1.1, 9.6)
    for f, lift in [(a0, 9.), (a0 + 8, 0.), (b0 - 7, 0.), (b0, 10.)]: key(lamp, 'location', f, (rest[0] + lift * .3, rest[1] + lift * .5, rest[2] + lift))
    for f, e in [(a0 + 4, 0.), (a0 + 16, 1.), (b0 - 16, 1.), (b0 - 5, 0.)]:      # the lamp comes up over 12 frames: a 3-frame switch read as a one-frame change in the bar
        key(spot, 'energy', f, 9000. * e); key(spill_l, 'energy', f, 4200. * e); key(fb.inputs['Emission Strength'], 'default_value', f, 2.2 * e)
key(spot, 'energy', 0, 0.); key(spill_l, 'energy', 0, 0.); key(fb.inputs['Emission Strength'], 'default_value', 0, 0.)
# Composite in two increments, each packed with a plugger. Scale is keyed, visibility is not (render.py hides them in the exterior shot).
LAYERS = [('fill1', 'Composite • first increment', 606, 640, 4.45), ('fill2', 'Composite • second increment', 682, 716, 5.62)]
for k, n, f0, f1, floor in LAYERS:
    o = stored(k, n, comp); o['increment'] = True; section.append(o)
    for f, sz in [(0, .001), (f0, .001), (f0 + 1, .06), (f0 + 12, .45), (f0 + 24, .86), (f1, 1.)]:
        key(o, 'scale', f, (1, 1, sz) if sz > .01 else (.001, .001, .001)); key(o, 'location', f, (0, 0, floor * (1 - sz)) if sz > .01 else (X0, Y0, floor))
stem = tube('Composite plugger shaft', smooth_path([(0, 0, .25), (0, 0, 2.4), (.7, .2, 3.8), (3.6, .9, 6.8), (13, 2.3, 14.2)]), np.linspace(.2, .5, 29), metal)
nib = ball('Composite plugger nib', (0, 0, .3), (.55, .55, .34), bright)
for k, n, f0, f1, floor in LAYERS:
    top = floor + (1.25 if k == 'fill1' else 1.65)
    keys = [(f0 - 4, X0 + 1.5, Y0, 15.)] + [(f0 + 4 + 5 * i, X0 + .9 * math.cos(i * 2.1), Y0 - .15 + .6 * math.sin(i * 2.1), floor + (top - floor) * min(1, (i + 1) / 5.) + (.28 if i % 2 else 0)) for i in range(6)] + [(f1 + 2, X0 + 1.5, Y0, 15.5)]
    if k == 'fill1': rig = instrument('Composite plugger', [stem, nib], keys, (f0 - 4, f1 + 2))
    else:
        for f, x, y, z in keys: key(rig, 'location', f, (x, y, z))
        for o in (stem, nib): visible(o, [(602, 642), (f0 - 4, f1 + 2)])
# Intraoral background, world and lights of the published scene.
ball('Buccal background fold', (0, 24, -2), (73, 10, 20), oral, .08); ball('Posterior fold', (15, 30, 17), (48, 7, 5.6), oral, .12)
world = D.worlds.new('Operating studio'); S.world = world; world.use_nodes = True; nt = world.node_tree
bg = nt.nodes['Background']; env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = D.images.load(str(WORK / 'anat_kit/assets/studio_small_09_2k.exr')); nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .36


def area(name, xyz, energy, size, color, target, size_y=None):
    light = D.lights.new(name, 'AREA'); light.energy = energy; light.shape = 'DISK' if size_y is None else 'RECTANGLE'; light.size = size
    if size_y: light.size_y = size_y
    light.color = color; o = D.objects.new(name, light); S.collection.objects.link(o); o.location = xyz; o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    return o


room = [area('Operatory softbox', (-12, -23, 26), 10000, 13, (1, .925, .81), (0, 0, 0)), area('Cool lingual rim', (11, 4, 18), 7200, 7, (.73, .84, 1), (0, 0, 2), 15)]
# The room dims while the lamp is on, so the cure reads blue instead of clipping to white (owner, 29 Nov).
for o in room:
    full = o.data.energy; key(o.data, 'energy', 0, full)
    for a0, b0 in CURE:
        for f, e in [(a0 + 2, 1.), (a0 + 16, .30), (b0 - 16, .30), (b0 - 3, 1.)]: key(o.data, 'energy', f, full * e)
area('Narrow steel reflection', (-13, -7, 3), 1500, 2.5, (.78, .92, 1), (0, 0, 1), 13)
area('Apical fill', (8, -15, -9), 1850, 12, (1, .78, .65), (-1, 0, -8))
cam = D.objects.new('Clinical macro camera', D.cameras.new('Macro optics')); S.collection.objects.link(cam); S.camera = cam
cam.data.type = 'PERSP'; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 32; cam.data.clip_start = .1; cam.data.clip_end = 450
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = .19; cam.data.dof.aperture_blades = 8
for action in D.actions:
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    if fc.data_path.endswith(('hide_render', 'hide_viewport')): continue
                    smooth = fc.data_path == 'location' and not action.name.startswith(('High-speed', 'Wet'))
                    for kp in fc.keyframe_points: kp.interpolation = 'BEZIER' if smooth else 'LINEAR'
for o in section: o['set'] = 'section'
for o in exterior: o['set'] = 'exterior'
for o in set(tools): o['instrument'] = True
for o in set(hard): o['mineralized'] = True
for f, name in SH.MARKERS: S.timeline_markers.new(name, frame=f)
S.frame_set(0)
bpy.ops.file.pack_all(); bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(CACHE / 'cavity.blend'), compress=True)
print('BUILT', len(D.objects), 'objects')
