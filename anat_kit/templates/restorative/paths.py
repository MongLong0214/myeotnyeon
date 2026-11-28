"""Where the restorative template reads its sources and writes its work. No Blender import."""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
SRC = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))   # source project: BodyParts3D, root-canal meshes, recordings, fonts
OUT = Path(os.environ.get('RESTORATIVE_WORK', KIT.parent / '.astra-work/restorative'))   # one work directory; its cache is shared by every edition
CACHE = OUT / 'cache'
ROOTCANAL = SRC / 'episodes/anat_rootcanal/production'
