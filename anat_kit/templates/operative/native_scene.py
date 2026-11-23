"""Apply delivery resolution to the registered native scene before it renders."""
import json
import runpy
import struct
import sys
from pathlib import Path

import bpy

config = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text())
width, height = config['size']


def set_format(scene, *unused):
    if (scene.render.resolution_x, scene.render.resolution_y) != (width, height):
        scene.render.resolution_x, scene.render.resolution_y = width, height
    if scene.cycles.samples != config['samples']:
        scene.cycles.samples = config['samples']


# The isolated CT set builds a new scene, while the surgical shots reevaluate
# the archived scene on its pose clock. Both update the graph before exposure.
bpy.app.handlers.depsgraph_update_post.append(set_format)
bpy.app.handlers.frame_change_pre.append(set_format)
runpy.run_path(str(Path(__file__).with_name(config['entry'])), run_name='__main__')
for f in config['frames']:
    path = Path(config['out']) / f'{f:04}.png'
    with path.open('rb') as stream:
        header = stream.read(24)
    if header[:8] != b'\x89PNG\r\n\x1a\n' or struct.unpack('>II', header[16:24]) != (width, height):
        path.unlink()
        raise ValueError('Blender returned a different format for ' + str(path))
