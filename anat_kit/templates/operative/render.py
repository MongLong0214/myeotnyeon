"""Render and audit individual shots once, under a shared low-priority Blender lock."""
import fcntl
import hashlib
import json
import os
import subprocess
from pathlib import Path

from PIL import Image

from recipe import DB, HERE, LIB, SCENE, digest, read, save


def intact(path):
    try:
        with Image.open(path) as image:
            image.verify()
        return True
    except (OSError, SyntaxError):
        return False


class Shots:
    def __init__(self, cache, case, settings, size=(270,480)):
        self.root = cache
        self.case = case
        self.settings = settings
        self.size = size
        self.root.mkdir(exist_ok=True, parents=True)
        self.version = [digest(HERE / x) for x in ('scene.py','contact.py')]
        self.version += [LIB['archive'][str(SCENE.relative_to(SCENE.parents[2]))], LIB['dbcls']]

    def load(self, shot, count, mode, frames):
        args = dict(shot=shot, count=count, case=self.case, size=self.size,
                    **{k:v for k,v in self.settings.get(shot, {}).items() if k != 'caption_scale'})
        key = hashlib.sha256(json.dumps([self.version,args],sort_keys=True).encode()).hexdigest()
        folder = self.root / key
        folder.mkdir(exist_ok=True)
        # Serialise both the cache update and renderer across concurrent topics.
        with (self.root / 'blender.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            geometry = folder / 'geometry.json'
            if mode == 'audit':
                try:
                    cached = read(geometry)
                    complete = [row['f'] for row in cached['frames']] == list(range(count))
                except (OSError, ValueError, KeyError, TypeError):
                    complete = False
                needed = [] if complete else list(range(count))
            else:
                needed = [f for f in frames if not intact(folder / f'{f:04}.png')]
            if needed:
                spec = dict(args, mode=mode, frames=needed, out=str(folder.resolve()),
                            scene=str(SCENE), db=str(DB))
                config = folder / (mode+'.json')
                save(config, spec)
                launcher = HERE.parents[1]/'blender/launch.py'
                with (folder/(mode+'.log')).open('a') as log:
                    subprocess.run([launcher,'-b','--factory-startup','-t','4',
                                    '--python-exit-code','1','-P',HERE/'scene.py','--',config],
                                   stdout=log, stderr=subprocess.STDOUT, check=True)
            if mode == 'audit':
                result = read(geometry)
                if [r['f'] for r in result['frames']] != list(range(count)):
                    raise ValueError('Incomplete geometry for '+shot)
                if not result['inputs'] or any(LIB['dbcls'].get(k)!=v for k,v in result['inputs'].items()):
                    raise ValueError('Unregistered source mesh')
            return folder, len(needed)
