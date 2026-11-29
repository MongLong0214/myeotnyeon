"""The master's operating-theatre light rig (episodes/anat_ingrown/production build.py lights() and anim.py apply_camera(), unchanged): a world that lights
the subject from a studio HDRI but shows the camera a near-black room, three small disc area lights (key, rim, fill) placed from the camera's own axes and
changed per view mode, and the vertical-fit camera. Needs bpy.

    build(scene, collections, hdri)                            once
    place(mode, aim_mm, right, up, back, lens_height_mm)       per frame: 'surg', 'ext' or anything else (the section views); right, up, back are unit vectors
"""
import bpy
import numpy as np
from mathutils import Matrix, Vector as V

MM = .001
LOOK = dict(aperture=.060, gain=1.15, key_size=.035)
S = None


def build(scene, collections, hdri):
    global S
    S = scene
    w = bpy.data.worlds.new('OR'); S.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; L = nt.links
    bg = N['Background']; env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(str(hdri))
    L.new(env.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = .07
    dark = N.new('ShaderNodeBackground'); dark.inputs['Color'].default_value = (.012, .006, .008, 1); dark.inputs['Strength'].default_value = 1
    lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader')
    L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(dark.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N['World Output'].inputs['Surface'])
    for nm, size, col in (('Key', .16, (1, .95, .87)), ('Rim', .10, (.80, .90, 1)), ('Fill', .30, (1, .93, .88))):
        d = bpy.data.lights.new(nm, 'AREA'); d.size = size; d.color = col; d.shape = 'DISK'
        o = bpy.data.objects.new(nm, d); collections['RIG'].objects.link(o)
    cam = bpy.data.cameras.new('Camera'); co = bpy.data.objects.new('Camera', cam); collections['RIG'].objects.link(co); S.camera = co
    cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 36; cam.clip_start = .01; cam.clip_end = 5
    cam.dof.use_dof = True
    S.render.engine = 'CYCLES'
    S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
    S.render.fps = 30; S.frame_start = 0; S.frame_end = 929


def place(mode, tg, r, u_, back, dist=320., height=40., nodof=True):
    """Camera and lights for one frame. tg: aim in mm; r, u_, back: the camera's right, up and (aim to camera) axes."""
    O = bpy.data.objects
    tg = np.asarray(tg, float); r, u_, back = (np.asarray(v, float) for v in (r, u_, back))
    cam = O['Camera']; pos = V(tg + back * dist) * MM
    fwd = -V(back); right = V(r); upv = V(u_)
    cam.matrix_world = Matrix.Translation(pos) @ Matrix((right, upv, -fwd)).transposed().to_4x4()
    cam.data.lens = 36 * dist / height
    cam.data.dof.focus_distance = dist * MM
    cam.data.dof.aperture_fstop = cam.data.lens / (LOOK['aperture'] * height); cam.data.dof.use_dof = not nodof

    def lamp(name, offs, watts, size=None):
        o = O[name]; p = tg + offs[0] * r + offs[1] * u_ + offs[2] * back
        dirv = V(tg - p).normalized()
        o.matrix_world = Matrix.Translation(V(p) * MM) @ dirv.to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        o.data.energy = watts * LOOK['gain']
        if size: o.data.size = size
    k = LOOK['key_size']
    if mode == 'surg': lamp('Key', (-38, 70, 210), .69, k); lamp('Rim', (210, -70, 40), .45); lamp('Fill', (30, -40, 300), .05)
    elif mode == 'ext': lamp('Key', (-62, 118, 200), .86, k); lamp('Rim', (220, -40, 20), .5); lamp('Fill', (40, -60, 300), .05)
    else: lamp('Key', (84, 147, 161), .88, k); lamp('Rim', (-230, 60, -60), .55); lamp('Fill', (-60, -120, 280), .12)
