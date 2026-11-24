"""Feather the measured lateral cortical lip into its attached bony substrate."""
import json
from pathlib import Path

import numpy as np


def dress(cap):
    path=Path(__file__).with_name('evidence')/'lateral_cortical_margin.json'
    fit=json.loads(path.read_text())
    keys=cap.data.shape_keys
    basis=keys.reference_key
    nx,ny=fit['grid_xy']
    margin=np.asarray(fit['final_shave_mm']).reshape(ny,nx)*.001
    if len(basis.data)!=nx*ny*2:
        raise ValueError('Unknown cortical surface grid')
    # A strip reaches its final thickness behind the passing bur. Use its
    # existing time course, and advance one strip for the last distal station.
    for band in range(8):
        stroke=keys.key_blocks[f'Milled cortical window {band+1}']
        for j in range(ny):
            y=basis.data[j*nx].co.y*1000
            lane=np.clip((y+45.6)*7/10.2+.8,0,7)
            influence=max(0.,1-abs(lane-band))
            if influence:
                for i in range(nx):
                    stroke.data[j*nx+i].co.z-=float(influence*margin[j,i])
    cap['cortical_edge_relief_mm']=float(margin.max()*1000)
