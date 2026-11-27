"""Seat library instruments in the operative set, in the frames the step code already poses.

The step library poses a blade whose tip is at local (0.1, 0, 0) with its length along +Z,
and two forceps jaws that separate along local X. Library instruments keep their tip at
the origin with the length along +Z, so one fixed transform per part is enough.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'library'))
import load

CASE_ASSETS = {'crown_lengthening': ['scalpel_15', 'tissue_forceps_adson']}


def seat(target, name, path, matrix):
    import bpy
    source = load.append([name], path)[0]
    mesh = source.data
    mesh.transform(matrix)
    target.data = mesh
    target.modifiers.clear()
    target['library_asset'] = name
    bpy.data.objects.remove(source, do_unlink=True)


def install(spec, blade, forceps):
    from mathutils import Matrix
    cat = load.catalog()
    if spec['library'] != cat['version']:
        raise ValueError('The shot asks for another library version')
    path, _ = load.blend(cat)
    names = {key: cat['assets'][key]['objects'] for key in CASE_ASSETS[spec['case']]}
    seat(blade, names['scalpel_15'][0], path, Matrix.Translation((.1, 0, 0)))
    for jaw, name in zip(forceps, names['tissue_forceps_adson']):
        seat(jaw, name, path, Matrix.Rotation(-math.pi / 2, 4, 'Z'))
