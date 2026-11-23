"""Recover the root registration table from the archived seated molar and patient CBCT."""
import fcntl
import hashlib
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from apical_profile import TABLE,rebuild
from canal_scan import restore_volume
from recipe import HERE,KIT,LIB,SCENE


def fingerprint(path):
    with np.load(path,allow_pickle=False) as data:
        return hashlib.sha256(b''.join(data[k].astype('<f8').tobytes() for k in sorted(data))).hexdigest()


def prepared(cache):
    expected = '699afaa79f9de18b9b3a31638e1498c1cc4e3ab3063959b880b0dfba834dbbdb'
    if TABLE.is_file() and fingerprint(TABLE)==expected:
        return TABLE
    source = LIB['clinical_cbct']
    restore_volume(cache.parent/'dentvoxel',HERE/source['file'],source['sha256'])
    with (cache/'apical-profile.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if TABLE.is_file() and fingerprint(TABLE)==expected:
            return TABLE
        with tempfile.TemporaryDirectory(dir=TABLE.parent) as temp:
            work = Path(temp)
            # Export the source vertices before any material or shot corrections.
            export = """import bpy, numpy as np, sys
bpy.context.scene.frame_set(471)
tooth = bpy.data.objects['ThirdMolar']
points = np.array([v.co[:] for v in tooth.data.vertices])
matrix = np.asarray(tooth.matrix_world)
np.save(sys.argv[-1],1000*(points@matrix[:3,:3].T+matrix[:3,3]))
"""
            subprocess.run([KIT/'blender/launch.py','-b','--factory-startup',SCENE,'-t','1',
                            '--python-exit-code','1','--python-expr',export,'--',work/'seated.npy'],check=True)
            result = work/TABLE.name
            rebuild(np.load(work/'seated.npy'),result)
            if fingerprint(result)!=expected:
                raise ValueError('The reconstructed root table differs from the measured registration')
            result.replace(TABLE)
    return TABLE
