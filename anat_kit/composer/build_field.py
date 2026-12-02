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
if FIELD == 'carpal_tunnel_palm':
    from fieldkit import palm_shading, palm_meshes as PM
    palm_shading.add(M); meshes.M.update(M)
    PM.hand('FIELD'); PM.nerve('FIELD'); PM.tendons('FIELD'); PM.wrist_face('SECT'); PM.drape()
    PM.tools(M, LIB, COL)
elif FIELD == 'carpal_tunnel_hand':      # the palm field set into the whole hand (fieldkit/wrist_build.py): hand, wound patch, nerve, tendons, cut face, drape, instruments
    from fieldkit import wrist_build
    wrist_build.build(S, COL, M, LIB)
elif FIELD == 'great_toe_nail_unit':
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
if FIELD not in ('carpal_tunnel_palm', 'carpal_tunnel_hand'): tools.tools(M, LIB, COL)
if FIELD == 'fingertip_pulp': tools.fishhook(M, COL); tools.wire_cutter(M, COL); tools.droplets(M, COL)
if FIELD == 'subungual_nail': tools.cautery(M, COL); tools.blood_pool(M, COL)
rig.build(S, COL, HDRI)
from state import film_frames
S.frame_end = film_frames(json.loads(Path(os.environ['COMPOSER_PLAN']).read_text())) + 29      # the film's frames and the 30 pre-roll frames (rig.build's 929 is a 30 s film's)
bpy.context.preferences.filepaths.save_version = 0
paths.CACHE.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(paths.CACHE / 'scene.blend'), compress=True)
print('BUILT', {c: len(COL[c].objects) for c in COL})
