"""Summarize the evaluated geometry used by the cut for its independent reviewer."""
from pathlib import Path

from recipe import digest, read, save


def contact_receipt(folder,tag):
    gates=folder/'gates'
    if not (folder/'assets.json').exists():
        return None
    assets=read(folder/'assets.json')
    if 'proof' in assets:
        paths=[Path(entry['geometry']) for entry in assets['proof']]
    else:
        state=read(folder/'trial.json')
        draft=state['drafts'][-1]['tag'] if tag=='terminal' else tag
        paths=[Path(path) for path in read(gates/(draft+'_preflight.json'))['geometry']]
    shots=[]
    for path in dict.fromkeys(paths):
        rows=read(path)['frames']
        shot=read(path.with_name('audit.json'))['shot']
        depths=[hit[-1] for row in rows for hit in row['depths']]
        gaps=[row['tissue_gap'] for row in rows if row['tissue_gap'] is not None]
        sampled=rows[-1:] if shot=='grasp' else rows
        jaws=[gap for row in sampled for gap in row['gaps']] if shot in (
            'grasp','luxate','deliver_whole','extraction_hook') else []
        shots.append(dict(shot=shot,poses=len(rows),maximum_penetration_mm=max(depths,default=0),
                     maximum_scalpel_gingiva_gap_mm=max(gaps,default=None),
                     maximum_forceps_tooth_gap_mm=max(jaws,default=None),
                     visible_enamel_leader_poses=sum(row['leader'] is not None for row in rows),
                     geometry_sha256=digest(path)))
    ledger=read(gates/(tag+'_assembly.json'))
    if sum(s['poses'] for s in shots)!=ledger['frames'] or digest(folder/(tag+'.mp4'))!=ledger['sha256']:
        raise ValueError('Geometry evidence does not match the assembled cut')
    path=gates/(tag+'_geometry.json')
    save(path,dict(movie_sha256=ledger['sha256'],frames=ledger['frames'],hard_tissue_limit_mm=.2,shots=shots))
    return path
