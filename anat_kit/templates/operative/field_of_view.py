"""Widen every camera of the archived scene before a shot's scripts run.

The archived macro cameras frame each instrument so closely that its ordinary movement replaces
half the picture several times a shot. A case can ask for a wider field; the shot's own scripts
then plan their entries, labels and visibility checks with the camera they will be rendered with.
"""
import json
import sys
from pathlib import Path

import bpy

spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
for camera in bpy.data.cameras:
    camera.sensor_width *= spec['field_of_view']
