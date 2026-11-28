"""Cache the projection of one enamel patch against the visible tissues in each macro."""
import fcntl
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from recipe import HERE,KIT,SCENE,read,save,digest


def project_range(path,shot,rows,base):
    inputs=dict(geometry=digest(path/'geometry.json'),script=digest(HERE/'track_enamel.py'),scene_base=base)
    key=hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).hexdigest()
    target=path/('enamel-'+key+'.json')
    with target.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not target.exists():
            count=len(rows)
            if shot=='fracture':
                # The opening has its own title and the elevator crosses the exposed enamel.
                # Keep the anatomical callout for the later, unobstructed crown views.
                track=dict(shot=shot,markers=[None]*count,object='Crown',local_coordinate=None,clearance_pixels=6)
            else:
                cfg=read(path/'audit.json')
                with tempfile.TemporaryDirectory(dir=path) as scratch:
                    out=Path(scratch)
                    spec=out/'spec.json'
                    save(spec,dict(cfg,shot=shot,count=count,out=str(out),scene_base=base))
                    with target.with_suffix('.log').open('w') as log:
                        # The landmark is projected through the camera the shot was audited with.
                        widen=['-P',HERE/'field_of_view.py'] if cfg.get('field_of_view') or cfg.get('group_camera') else []
                        subprocess.run([KIT/'blender/launch.py','-b','--factory-startup',SCENE,'-t','1',
                                '--python-exit-code','1',*widen,'-P',HERE/'track_enamel.py','--',spec],
                                stdout=log,stderr=subprocess.STDOUT,check=True)
                    track=read(out/'track.json')
            if len(track['markers'])!=count or track['shot']!=shot:
                raise ValueError('Incomplete enamel projection')
            save(target,dict(track,**inputs))
    track=read(target)
    return target,[dict(row,leader=m) for row,m in zip(rows,track['markers'],strict=True)]
