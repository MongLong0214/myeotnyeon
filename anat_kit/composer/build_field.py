"""Build scene.blend for an operative_field plan: the great-toe nail unit and its section, the drape, the instruments and the theatre light rig, all from the
approved ingrown-toenail master (warehouse/fieldkit). Nothing here depends on the plan's timing: render_field.py poses the scene per frame.

    COMPOSER_WORK=DIR COMPOSER_PLAN=PLAN.json Blender -b --factory-startup -P build_field.py
"""
import sys
from pathlib import Path
import bpy
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'warehouse')); sys.path.insert(0, str(HERE.parent / 'library'))
import paths
from fieldkit import shading, meshes, tools, rig, geo as K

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
# the master's own materials for the toe's shader values that render_field.py drives by name
meshes.toe('Toe', 'FIELD')
meshes.nail('Nail plate', -K.NAIL_W - .25, K.SEAM, 'FIELD')
meshes.nail('Nail strip', K.SEAM, K.NAIL_EDGE, 'FIELD')
ob, outline = meshes.toe('Toe section', 'SECT', zmax=K.ZS, keys=False)
meshes.section_face(outline, meshes.bone_section())
meshes.nail('Nail plate section', -K.NAIL_W - .25, K.SEAM, 'SECT', zmax=K.ZS + .04)   # just proud of the section face, so the two never share a plane
meshes.nail('Nail strip section', K.SEAM, K.NAIL_EDGE, 'SECT', zmax=K.ZS + .04)
meshes.drape()
tools.tools(M, LIB, COL)
rig.build(S, COL, HDRI)
bpy.context.preferences.filepaths.save_version = 0
paths.CACHE.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(paths.CACHE / 'scene.blend'), compress=True)
print('BUILT', {c: len(COL[c].objects) for c in COL})
