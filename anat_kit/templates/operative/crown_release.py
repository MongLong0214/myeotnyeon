"""Clear the archived free-standing blood column from the crown delivery field."""
import runpy
from pathlib import Path

import bpy

# The archived simulation object has keyed render visibility. Cycles restores
# it on the fractional pose clock even after the older viewport exclusion.
column = bpy.data.objects['FLIP crown • 1']
for ray in ('camera', 'shadow', 'diffuse', 'glossy', 'transmission', 'volume_scatter'):
    setattr(column, 'visible_' + ray, False)
runpy.run_path(str(Path(__file__).with_name('elevator_purchase.py')), run_name='__main__')
