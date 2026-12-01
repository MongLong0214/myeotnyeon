"""Inside Blender: how much of the picture is blood, measured from the scene itself rather than guessed from colour.

    Blender -b scene.blend -P tagpass.py -- OUT.json [--every 10] [--frames F F ...]

Every material is swapped for a flat emitter: white when the material library tagged it blood (material['blood'], set by
fluids.body(..., blood=True)), black otherwise, so a rendered pixel is white exactly where blood is the nearest surface.
135 x 240, one sample. Writes {frames: {frame: share}, share: mean, peak: max}. Run by make.py after the plates.
"""
import json, sys
from pathlib import Path
import bpy
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
args = sys.argv[sys.argv.index('--') + 1:]
out = Path(args[0]); every = int(args[args.index('--every') + 1]) if '--every' in args else 10
only = [int(f) for f in args[args.index('--frames') + 1:]] if '--frames' in args else None
S = bpy.context.scene; D = bpy.data


def flat(mat, value):
    mat.use_nodes = True; nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (value, value, value, 1); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])


tagged = [m.name for m in D.materials if m.get('blood')]
for m in D.materials: flat(m, 1. if m.get('blood') else 0.)
if S.world and S.world.use_nodes: S.world.node_tree.nodes['Background'].inputs[1].default_value = 0
for o in D.objects:
    if o.type == 'LIGHT': o.hide_render = True
S.render.engine = 'CYCLES'; S.cycles.samples = 1; S.cycles.use_denoising = False; S.cycles.device = 'CPU'; S.cycles.max_bounces = 0
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 135, 240, 100
S.view_settings.view_transform = 'Standard'; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'BW'
S.camera.data.dof.use_dof = False
shares = {}
try:
    from state import State
    ST = State(); state = True
except Exception:
    state = False                                   # a bare test scene: frames are the scene's own
frames = only or list(range(0, ST.N if state else 900, every))
for f in frames:
    if state:
        from mathutils import Vector, Matrix
        shot, t = ST.shot_of(f); S.frame_set(ST.scene_frame(t)); aim, d, height = ST.camera(shot, t); aim, d = Vector(aim), Vector(d).normalized()
        right = (-d).cross(Vector(ST.basis[2])).normalized(); up = right.cross(-d)
        S.camera.matrix_world = Matrix.Translation(aim + ST.dist * d) @ Matrix((right, up, d)).transposed().to_4x4(); S.camera.data.lens = 32 * ST.dist / height
    else: S.frame_set(f)
    S.render.filepath = str(out.with_suffix('.png')); bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(S.render.filepath); px = np.array(img.pixels[:]).reshape(-1, 4)[:, 0]; bpy.data.images.remove(img)
    shares[f] = round(float((px > .5).mean()), 4)
values = list(shares.values())
out.write_text(json.dumps(dict(tagged=tagged, frames=shares, share=round(float(np.mean(values)), 4), peak=round(float(np.max(values)), 4))))
out.with_suffix('.png').unlink(missing_ok=True)
print('TAGPASS', out)
