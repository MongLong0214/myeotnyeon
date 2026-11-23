"""Build the repaired surgery reference on verified source poses and audit it once."""
import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image
from recipe import HERE, KIT, LIB, RECORDINGS, SCENE, WISDOM, assets, digest, read, save
from compose import assemble, compose_frame, mix_audio
from render import intact
from trial import audit_once

# First source pose (draft 5, one-based), count, camera, caption, stage, source cue.
CUT = {
    'fracture':(1,60,'fracture','사랑니가|갈라진다',None,[(574752,.43,3.84,.3)]),
    'inject':(73,45,'anaesthesia','먼저|국소 마취',1,[(456772,.30,1.39,.23)]),
    'incise_wisdom':(129,60,'access','잇몸을|절개한다',2,[(593682,.24,5.74,.37)]),
    'reflect':(200,45,'access','잇몸을|젖힌다',2,[(211605,.38,5.25,.30)]),
    'drill':(253,68,'osteotomy','치아를 덮은|뼈를 간다',3,[(728347,.01,.34,2.15),(680616,.22,4.30,1.45)]),
    'suction':(331,40,'aspiration','고인 피를|흡입한다',3,[(707321,.02,3.39,1.23)]),
    'section':(376,65,'section','치아에|홈을 낸다',4,[(728347,.015,3.88,2.02)]),
    'separate':(448,44,'section','홈을 따라|가른다',4,[(574752,.42,7.66,.35)]),
    'elevate':(498,44,'delivery','치관부터|꺼낸다',5,[(211605,.36,2.20,.30)]),
    'deliver_root':(640,53,'delivery','나눈 뿌리를|꺼낸다',5,[(211605,.43,6.38,.30)]),
    'irrigate':(749,52,'socket','식염수로|씻는다',6,[(680616,.01,108.98,1.60)]),
    'suture':(854,65,'closure','잇몸을|꿰맨다',7,[(456772,.32,6,.23),(155913,.73,2.89,.25)]),
    'specimen':(986,49,'specimen','꺼낸 치아|조각들',None,[(155913,.34,5.57,.25)]),
}
STAGES=['마취','절개','골 삭제','분할','발치','세척','봉합']


class ArchiveShots:
    size=(360,640)

    def __init__(self,root):
        self.root=root
        self.root.mkdir(parents=True,exist_ok=True)
        self.audit=WISDOM/'penetration_report.json'
        self.inputs={}
        for name,expected in LIB['archive'].items():
            path=WISDOM/name
            if digest(path)!=expected:
                raise ValueError('Source drift: '+name)
            self.inputs[name]=expected
        if not read(self.audit)['ok']:
            raise ValueError('Source contact gate failed')

    def load(self,shot,count,mode,frames):
        start,expected,camera,*_=CUT[shot]
        if count!=expected:
            raise ValueError('Unexpected registered range')
        key=hashlib.sha256(json.dumps([shot,CUT[shot],self.inputs,digest(HERE/'archive_scene.py'),
                    digest(HERE/'contact.py')],sort_keys=True).encode()).hexdigest()
        out=self.root/key
        out.mkdir(exist_ok=True)
        geometry=out/'geometry.json'
        with (self.root/'blender.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if mode=='audit':
                missing=[] if geometry.exists() else list(range(count))
            else:
                missing=[]
                rows=read(geometry)['frames']
                for f in frames:
                    path=out/f'{f:04}.png'
                    if intact(path):
                        continue
                    if rows[f]['can_reuse']:
                        original=SCENE.parent/'renders'/f'f_{start+f:04}.png'
                        with Image.open(original) as image:
                            image.convert('RGB').resize(self.size,Image.Resampling.LANCZOS).save(path)
                    else:
                        missing.append(f)
            if missing:
                spec=out/(mode+'.json')
                save(spec,dict(shot=shot,start=start,out=str(out),audit=str(self.audit),
                               camera='Macro '+camera,frames=missing,mode=mode))
                with (out/(mode+'.log')).open('a') as log:
                    subprocess.run([KIT/'blender/launch.py',
                    '-b','--factory-startup',SCENE,'-t','4','--python-exit-code','1','-P',HERE/'archive_scene.py','--',spec],
                    stdout=log,stderr=subprocess.STDOUT,check=True)
            return out,len(missing)


def build(root,edition):
    folder=root/edition
    gates=folder/'gates'
    gates.mkdir(parents=True,exist_ok=True)
    shots=ArchiveShots(root/'cache')
    assets('crown_lengthening')
    specs={k:dict(frames=v[1],sfx=v[-1]) for k,v in CUT.items()}
    for v in specs.values():
        for i,*_ in v['sfx']:
            if digest(RECORDINGS/f'{i}.mp3')!=LIB['audio'][str(i)]['sha256']:
                raise ValueError('Unaudited recording')
    segments=[]
    for k,(_,n,_,caption,stage,_) in CUT.items():
        segments.append((k,24 if k=='fracture' else 0,n,caption,
                         (stage,7,STAGES[stage-1]) if stage else None))
    segments.append(('fracture',0,24,CUT['fracture'][3],None))
    plan=[]
    errors=[]
    for shot,start,end,caption,stage in segments:
        count=specs[shot]['frames']
        path,_=shots.load(shot,count,'audit',[])
        rows=read(path/'geometry.json')['frames']
        if len(rows)!=count:
            raise ValueError('Incomplete repaired geometry')
        errors.extend([dict(shot=shot,frame=r['original'],hits=r['depths']) for r in rows[start:end]
                       if any(d[-1]>.2 for d in r['depths'])])
        f=(start+end)//2
        shots.load(shot,count,'render',[f])
        compose_frame(path,f,count,caption,stage,rows[f]['leader'],{}).save(gates/(shot+'.jpg'))
        plan.append((shot,start,end,caption,stage,count,path,rows))
    save(gates/'preflight.json',dict(tag='surgery',errors=errors,pass_stills=not errors))
    if errors:
        raise ValueError(f'{len(errors)} repaired poses failed penetration; see preflight')
    audio=folder/'mix.wav'
    save(folder/'audio.json',mix_audio(audio,segments,specs))
    movie=assemble(folder,'surgery',plan,shots,{},audio)
    save(folder/'episode.json',dict(id='wisdom_operative',fps=30,duration=sum(s[2]-s[1] for s in segments)/30,
         layout=dict(band_y=0,band_h=1920),steps=segments))
    credits=('BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International. '
             'Adjacent teeth and gingiva registered and surfaced. Project-authored third molar, instruments, '
             'mucosal flap, radial socket bed, cortical cover and fluid effects. Studio Small 09, Leather Red 02 '
             'and Coral Gravel (Poly Haven CC0), Metal 032 (ambientCG CC0), gingival texture by Mohamed Hamze '
             '(public domain), clot material by Paco Salas (Blendkit Royalty Free), Black Han Sans and Pretendard (OFL). '
             'Freesound CC0 recordings and Earshot score. Original 3D-COSI instrument adaptations as credited below.\n')
    source=(WISDOM/'SOURCES.md').read_text()
    references='\n'.join(line for line in source.splitlines() if 'Willinger' in line or 'Langenbeck' in line)[:1800]
    clinical='Impacted mandibular third molar requiring sectioning in this case. PMID 36508551, PMID 33854724.\n'
    for name in ('description.txt','SOURCES.md'):
        (folder/name).write_text(clinical+credits+references+'\nhttps://pubmed.ncbi.nlm.nih.gov/33854724/\nhttps://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html\n')
    shutil.copyfile(WISDOM/'LICENCE_AUDIT.md',folder/'LICENCE_AUDIT.md')
    (folder/'SOURCES_AUDIO.md').write_text('\n'.join(str(LIB['audio'][str(i)]) for i in sorted({
        i for step in specs.values() for i,*_ in step['sfx']}))+'\nContinuous Earshot D minor score.\n')
    save(folder/'assets.json',dict(source_digests=shots.inputs,derivations=credits,
         excluded_geometry=read(plan[0][-2]/'geometry.json')['excluded'],
         proof=[dict(shot=r[0],geometry=str(r[-2]/'geometry.json')) for r in plan]))
    audit=audit_once(folder,'surgery')
    return dict(movie=str(movie),audit=str(gates/'surgery_review_fable.json'),sha256=digest(movie),
                score=audit['final'],passed=audit['pass'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=Path('.astra-work/operative'))
    parser.add_argument('--edition',default='surgery_repair1')
    args=parser.parse_args()
    root=args.work.resolve()
    result=build(root,args.edition)
    save(root/args.edition/'reference.json',result)
    print(result)
