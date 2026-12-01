"""Build scene.blend for an operative_field plan: the field named by subject.field (the great-toe nail unit of the approved ingrown-toenail master, or the fingertip
pulp), its section, the drape, the instruments and the theatre light rig (warehouse/fieldkit). Nothing here depends on the plan's timing: render_field.py poses the
scene per frame.

    COMPOSER_WORK=DIR COMPOSER_PLAN=PLAN.json Blender -b --factory-startup -P build_field.py
"""
import json
import os
import sys
from pathlib import Path
import bpy
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'warehouse')); sys.path.insert(0, str(HERE.parent / 'library'))
import paths
from fieldkit import shading, meshes, tools, rig, geo as K
FIELD = json.loads(Path(os.environ['COMPOSER_PLAN']).read_text())['subject']['field']

LIB = paths.SRC / 'anat_kit/library/v0.2.0/body_inside_library.blend'
HDRI = paths.SRC / 'anat_kit/assets/studio_small_09_2k.exr'
PHALANX = paths.MESHES / 'FJ3182.obj'          # BodyParts3D 4.0 distal phalanx of the right big toe (CC BY 4.0), the bone in the section

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = {}
for n in ('FIELD', 'SECT', 'COMMON', 'TOOLS', 'RIG'):
    COL[n] = bpy.data.collections.new(n); S.collection.children.link(COL[n])
shading.configure(.001)
M = shading.build_materials(LIB)
meshes.setup(M, COL, S, PHALANX)
if FIELD == 'great_toe_nail_unit':
    # the master's own materials for the toe's shader values that render_field.py drives by name
    meshes.toe('Toe', 'FIELD')
    meshes.nail('Nail plate', -K.NAIL_W - .25, K.SEAM, 'FIELD')
    meshes.nail('Nail strip', K.SEAM, K.NAIL_EDGE, 'FIELD')
    ob, outline = meshes.toe('Toe section', 'SECT', zmax=K.ZS, keys=False)
    meshes.section_face(outline, meshes.bone_section())
    meshes.nail('Nail plate section', -K.NAIL_W - .25, K.SEAM, 'SECT', zmax=K.ZS + .04)   # just proud of the section face, so the two never share a plane
    meshes.nail('Nail strip section', K.SEAM, K.NAIL_EDGE, 'SECT', zmax=K.ZS + .04)
    meshes.drape()
else:
    from fieldkit import finger_meshes, finger as FG
    finger_meshes.finger('Finger', 'FIELD'); finger_meshes.nail('Finger nail', 'FIELD')
    if FIELD == 'subungual_nail': finger_meshes.section_sag('Finger section', 'SECT')      # lengthwise: plate, blood lens, bed, bone
    else: finger_meshes.section('Finger section', 'SECT')
    meshes.drape(); bpy.data.objects['Surgical drape'].location.y = 4.2 * .001      # the toe's drape, lifted to the finger's underside
tools.tools(M, LIB, COL)
if FIELD == 'subungual_nail':      # the lengthwise section stands over the blue drape like the masters' sections: a drape hung behind it
    import numpy as _np
    from fieldkit import meshes as _H
    _P = [(-9., -60., -120.), (-9., 60., -120.), (-9., 60., 90.), (-9., -60., 90.)]
    _bm = M['drape'].copy(); _bm.name = 'Backdrop drape'      # the drape's own pattern, lit up: a wall seen at a grazing light would otherwise read black
    for _n in _bm.node_tree.nodes:
        if _n.type == 'VALTORGB':
            for _e in _n.color_ramp.elements: _e.color = (*[min(1., v * 2.3) for v in _e.color[:3]], 1)
    _H.make('Backdrop', _np.array(_P), [(0, 3, 2, 1)], [_bm], [0], 'SECT', uv=[(p[1] / 100, p[2] / 100) for p in _P])
if FIELD == 'subungual_nail':      # a pink, less glassy plate: the fingertip is seen close and obliquely
    pn = M['nail'].node_tree.nodes['Principled BSDF']; pn.inputs['Coat Weight'].default_value = .2; pn.inputs['Subsurface Weight'].default_value = .5
if FIELD == 'fingertip_pulp': tools.fishhook(M, COL); tools.wire_cutter(M, COL); tools.droplets(M, COL)
if FIELD == 'subungual_nail': tools.cautery(M, COL); tools.blood_pool(M, COL); tools.droplets(M, COL, n=24, fine=True)
rig.build(S, COL, HDRI)
bpy.context.preferences.filepaths.save_version = 0
paths.CACHE.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(paths.CACHE / 'scene.blend'), compress=True)
print('BUILT', {c: len(COL[c].objects) for c in COL})
