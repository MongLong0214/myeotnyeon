"""Resolve library assets for a template. Production accepts certified assets only."""
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))


def catalog():
    return json.loads((HERE / 'catalog.json').read_text())


def folder(cat=None):
    return WORK / 'anat_kit/library' / ('v' + (cat or catalog())['version'])


def blend(cat=None):
    """The library file, refused when it differs from the build the catalogue certifies."""
    cat = cat or catalog()
    path = folder(cat) / 'body_inside_library.blend'
    with path.open('rb') as stream:
        found = hashlib.file_digest(stream, 'sha256').hexdigest()
    if found != cat.get('build', {}).get('blend_sha256'):
        raise ValueError(f'Library file differs from the catalogued build: {path}')
    return path, found


def require(ids, measure=False):
    """Return (assets, uncertified). Raises on uncertified assets unless this is a measurement run."""
    cat = catalog()
    unknown = [i for i in ids if i not in cat['assets']]
    if unknown:
        raise ValueError(f'Not in the asset library: {unknown}')
    uncertified = [i for i in ids if cat['assets'][i]['status'] != 'certified']
    if uncertified and not measure:
        raise PermissionError(f'Production assembles certified assets only; uncertified: {uncertified}')
    return {i: cat['assets'][i] for i in ids}, uncertified


def append(names, path):
    """Inside Blender: copy named objects out of the library file."""
    import bpy
    with bpy.data.libraries.load(str(path), link=False) as (source, target):
        missing = [n for n in names if n not in source.objects]
        if missing:
            raise ValueError(f'Library has no object {missing}')
        target.objects = list(names)
    return list(target.objects)
