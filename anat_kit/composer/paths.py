"""Where the composer reads its sources and writes its work. No Blender import."""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
SRC = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))    # BodyParts3D, score, recordings, fonts
OUT = Path(os.environ.get('COMPOSER_WORK', KIT.parent / '.astra-work/composer/default'))    # one directory per plan
CACHE = OUT / 'cache'
PLAN = Path(os.environ.get('COMPOSER_PLAN', OUT / 'plan.json'))
MESHES = SRC / 'research/anatomy3d/bodyparts3d_4.0/obj/isa_BP3D_4.0_obj_99'
DEPS = SRC / 'episodes/anat_rootcanal/production'          # sections.py (scan-converted distance fields) and its packages
