"""Ingest a completed root-canal cut and pin its reusable source ranges."""
import argparse
import json
import subprocess
from pathlib import Path

from recipe import DB, LIB, WORK, digest, read, save

ENDODONTIC = {
    'S04':('access_canal','rotary bur','pulp chamber','37772327'),
    'S05':('remove_pulp','endodontic instrument','pulp chamber','37772327'),
    'S06':('file_canal','endodontic file','registered canals','37772327'),
    'S07':('irrigate_canal','side-vented cannula','prepared canals','2257832'),
    'S08':('fill_canal','gutta-percha and sealer','prepared canals','36508541'),
    'S09':('seat_crown','definitive crown','restored clinical crown','34378217'),
}


def catalog(movie):
    ep=movie.resolve().parent
    data=read(ep/'episode.json')
    gate=read(ep/'penetration_report.json')
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',movie]))
    picture=next(s for s in probe['streams'] if s['codec_type']=='video')
    frames=int(picture['nb_frames'])
    if data['fps']!=30 or picture['r_frame_rate']!='30/1' or frames!=round(data['duration']*30):
        raise ValueError('Incomplete native 30 fps movie')
    if not any(s['codec_type']=='audio' for s in probe['streams']):
        raise ValueError('Missing soundtrack')
    if (gate['ok'] is not True or gate['threshold_mm']>.2 or
        [r['frame'] for r in gate['frames']]!=list(range(frames)) or gate['max_depth_mm']>.2):
        raise ValueError('Incomplete root canal contact proof')
    steps={}
    for beat in data['beats']:
        if beat['id'] not in ENDODONTIC:
            continue
        name,tool,target,pmid=ENDODONTIC[beat['id']]
        lo,hi=(round(beat[k]*30) for k in ('t0','t1'))
        steps[name]=dict(tool=tool,target=target,source_pmids=[pmid],caption=''.join(s[0] for s in beat['cap']),
                         claims=beat['claims'],thumbnail=(lo+hi)//2,range_0based_half_open=[lo,hi],
                         sfx=beat['sfx'])
    if len(steps)!=len(ENDODONTIC):
        raise ValueError('Missing source procedure step')
    return dict(episode=data['id'],status='candidate',movie=movie.name,
                inputs={p.name:digest(p) for p in [movie,ep/'episode.json',ep/'rootcanal.blend',
                    ep/'penetration_report.json',ep/'ASSETS.md',ep/'SOURCES.md']},steps=steps)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('movie',type=Path)
    parser.add_argument('output',type=Path)
    a=parser.parse_args()
    save(a.output,catalog(a.movie))
