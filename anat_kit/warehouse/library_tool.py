"""An instrument of the library (library/instruments.py, built in Blender from catalog.json's dimensions) as a mesh file on the warehouse shelf.

    python anat_kit/warehouse/library_tool.py scalpel_15 OUT.npz     # runs Blender headless; writes v (mm, working tip at the origin, long axis +Z) and f

The shelf's `scalpel` entry pointed at the catalogue and had no mesh, so a scene that asked for it was refused and any plan drew a smooth rod instead of the No. 15 blade
on its No. 3 handle (7 Dec 2026). This is the export that gives such an entry its file: the library's own builder, its bevel and grind modifiers applied, nothing modelled here.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
SCRIPT = """
import sys, json
import bpy, numpy as np
sys.path.insert(0, %(library)r)
import instruments
cat = json.load(open(%(catalog)r))['assets'][%(name)r]
class Mats(dict):
    def __missing__(self, key):
        self[key] = bpy.data.materials.new(key); return self[key]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
made = instruments.BUILDERS[%(name)r](cat['dims'], Mats())
group = made if isinstance(made, list) else [made]
deps = bpy.context.evaluated_depsgraph_get(); vs, fs, n = [], [], 0
for o in group:
    me = o.evaluated_get(deps).to_mesh(); me.calc_loop_triangles(); m = o.matrix_world
    v = np.array([m @ p.co for p in me.vertices]); f = np.array([t.vertices[:] for t in me.loop_triangles])
    if len(f): vs.append(v); fs.append(f + n); n += len(v)
np.savez_compressed(%(out)r, v=np.concatenate(vs).astype('f'), f=np.concatenate(fs).astype('i'))
print('EXPORTED', n)
"""


def export(name, out, blender='/Applications/Blender.app/Contents/MacOS/Blender'):
    """Build library instrument `name` and write its mesh to `out`; returns the vertices' size in mm. Raises RuntimeError when Blender or the builder fails."""
    code = SCRIPT % dict(library=str(KIT / 'library'), catalog=str(KIT / 'library/catalog.json'), name=name, out=str(out))
    run = subprocess.run([blender, '-b', '--factory-startup', '--python-expr', code], capture_output=True, text=True)
    if 'EXPORTED' not in run.stdout: raise RuntimeError(f'export of {name} failed: ' + (run.stdout + run.stderr)[-500:])
    return [round(float(c), 2) for c in np.ptp(np.load(out)['v'], axis=0)]


if __name__ == '__main__':
    print(export(sys.argv[1], Path(sys.argv[2])))
