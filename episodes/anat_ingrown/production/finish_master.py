"""After the HQ plates exist: set the finish from the plates, encode the master, judge it against the approved bar
(anat_kit/gates/approved_bar.py), correct tone or sharpening and re-encode at most twice, then write the checks.
python finish_master.py            -> ../ingrown_master_v1.mp4, bar.json, master_checks.json, RESULT.json"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent; EP = HERE.parent
PY = sys.executable
KIT = Path('/Users/isaac/worktrees/verdict-kr/anat-kit-pipeline')
BAR = KIT / 'anat_kit/gates/approved_bar.py'
LIMITS = json.loads((KIT / 'anat_kit/gates/approved_bar.json').read_text())['limits']
MASTER = EP / (os.environ.get('INGROWN_NAME', 'ingrown_master_v2') + '.mp4')
GRADE = HERE / 'grade.json'
ENV = dict(os.environ, PYTHONPATH=str(KIT / '.astra-work/kit-deps'))
mid = lambda k: (LIMITS[k]['min'] + LIMITS[k]['max']) / 2

def tone(g):
    """Light and contrast, read the way the bar reads them, on 60 composited frames with finish g."""
    code = ("import json,sys,cv2,numpy as np,compose\n"
            "compose.GRADE.update(json.loads(sys.argv[1])); P=compose.Program('final'); r=[]\n"
            "for f in range(7,900,15):\n"
            "    b=np.asarray(P.frame(f))[...,::-1]\n"
            "    l=cv2.cvtColor(cv2.resize(b,(135,240),interpolation=cv2.INTER_AREA).astype('float32')/255,cv2.COLOR_BGR2Lab)\n"
            "    r.append((float(l[...,0].mean()),float(l[...,0].std())))\n"
            "print(json.dumps(np.mean(r,0).tolist()))\n")
    out = subprocess.run([PY, '-c', code, json.dumps(g)], cwd=HERE, capture_output=True, text=True, check=True).stdout
    return json.loads(out.strip().splitlines()[-1])

def calibrate(g, light_target, contrast_target, log):
    for _ in range(6):
        light, contrast = tone(g); log.append(dict(grade=dict(g), light=round(light, 2), contrast=round(contrast, 2)))
        if abs(contrast - contrast_target) < .25 and abs(light - light_target) < 3.5: break
        g['contrast'] = float(np.clip(g['contrast'] + (contrast_target - contrast) * .22, -.5, 1.6))
        g['gain'] = float(np.clip(g['gain'] * (1 + (light_target - light) * .006), .8, 1.3))
    return g

def judge():
    run = subprocess.run([PY, str(BAR), 'judge', str(MASTER)], env=ENV, capture_output=True, text=True)
    return json.loads(run.stdout.strip().splitlines()[-1])

def main():
    log = []
    g = dict(gain=1.0, gamma=1.10, contrast=.6, sat=.95, sharp=.75)
    lt, ct = 48.0, mid('contrast')
    g = calibrate(g, lt, ct, log)
    for attempt in range(3):
        GRADE.write_text(json.dumps(g, indent=1))
        subprocess.run([PY, 'compose.py', 'final'], cwd=HERE, check=True)
        verdict = judge(); row = verdict['row']
        log.append(dict(attempt=attempt + 1, row=row, misses=verdict['misses']))
        (HERE / 'bar.json').write_text(json.dumps(dict(verdict, limits=LIMITS, finish=g, history=log), ensure_ascii=False, indent=1))
        if verdict['pass']: break
        # The bar reads the encoded file; move the finish by the measured error and encode again.
        g['contrast'] = float(np.clip(g['contrast'] + (ct - row['contrast']) * .22, -.5, 1.6))
        g['gain'] = float(np.clip(g['gain'] * (1 + (lt - row['light']) * .006), .8, 1.3)) if any(m.startswith('light') for m in verdict['misses']) else g['gain']
        if any(m.startswith('detail') for m in verdict['misses']): g['sharp'] += .5
        if any(m.startswith('chroma') for m in verdict['misses']): g['sat'] *= 1.1 if row['chroma'] < LIMITS['chroma']['min'] else .9
    if 'INGROWN_NAME' in os.environ: print('REHEARSAL', verdict['pass'], verdict['misses'], g); return
    subprocess.run([PY, 'post_master.py'], cwd=HERE, capture_output=True)
    sha = hashlib.sha256(MASTER.read_bytes()).hexdigest()
    cap = cv2.VideoCapture(str(MASTER)); first = [float(cv2.cvtColor(cap.read()[1], cv2.COLOR_BGR2GRAY).mean() / 255) for _ in range(30)]; cap.release()
    (EP / 'RESULT.json').write_text(json.dumps(dict(master=str(MASTER), sha256=sha, bytes=MASTER.stat().st_size, bar_pass=verdict['pass'], bar_row=verdict['row'],
                                                    bar_misses=verdict['misses'], finish=g, attempts=attempt + 1,
                                                    first_second_gray=dict(frame0=round(first[0], 3), lowest=round(min(first), 3), target=.46)), ensure_ascii=False, indent=1))
    print('RESULT', sha, verdict['pass'], verdict['misses'])

if __name__ == '__main__': main()
