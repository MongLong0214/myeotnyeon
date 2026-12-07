"""Contact and clearance between two meshes, asked of a local Forma binary (GPL-3.0-or-later tool, run as a separate process; none of its code is in this repository).

    clearance(a_path, b_path) -> {'state': 'CLEAR'|'INTERSECTING', 'min_dist': float}

Meshes are .obj/.glb/.stl in the units both share. The binary comes from FORMA_BIN; build it from a pinned source commit (RUNBOOK).
Exact, about 0.3 s for a 120 000-triangle tissue surface and an instrument. It says whether they touch or interpenetrate and how far apart they are;
it does not give the depth of an overlap.
"""
import os
import re
import subprocess


def binary():
    path = os.environ.get('FORMA_BIN', '')
    return path if path and os.access(path, os.X_OK) else None


def clearance(a_path, b_path, timeout=120):
    exe = binary()
    if not exe:
        raise FileNotFoundError('FORMA_BIN is not set to an executable Forma binary')
    for path in (a_path, b_path):
        if '"' in str(path) or '\n' in str(path): raise ValueError(f'unsafe path {path!r}')
    script = f'a = load("{a_path}")\nb = load("{b_path}")\nclearance(a, b)\n'
    run = subprocess.run([exe, 'eval', '--no-strict'], input=script, capture_output=True, text=True, timeout=timeout)
    found = re.search(r'query: clearance\(a, b\): (CLEAR|INTERSECTING)(?: min_dist=([0-9.eE+-]+))?', run.stdout)
    if not found:
        raise RuntimeError('Forma gave no clearance answer: ' + (run.stdout + run.stderr)[-400:])
    dist = float(found.group(2)) if found.group(2) else 0.0
    return {'state': found.group(1), 'min_dist': dist}
