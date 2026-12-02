"""Compose the registered captions and contact recordings on a native 30 fps clock."""
import fcntl
import hashlib
import inspect
import itertools
import json
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

from recipe import FONTS, FPS, KIT, LIB, MUSIC, RECORDINGS, digest, read, save, music_path

sys.path.insert(0,str(KIT/'layout'))
from operative_captions import OperativeCaptions, caption_alpha, schedule, schedule_misses

STYLE = OperativeCaptions(FONTS/'Pretendard-Bold.otf',FONTS/'BlackHanSans-Regular.ttf')
RATE=48000


def compare_surface(base, before, frame, count, marker):
    ref_path,ref_marker=before
    if marker is None or ref_marker is None:
        raise ValueError('Registered comparison needs a visible common enamel landmark')
    with Image.open(ref_path) as image:
        old=image.convert('RGBA')
    w,h=base.size
    dx=(ref_marker['x']-marker['x'])*w/540
    dy=(ref_marker['y']-marker['y'])*h/960
    old=old.transform(base.size,Image.Transform.AFFINE,(1,0,dx,0,1,dy),Image.Resampling.BICUBIC)
    u=frame/max(1,count-1)
    fraction=max(0,min(1,(u-.14)/.64))
    edge=round(w*(1-fraction*fraction*(3-2*fraction)))
    if edge:
        base.alpha_composite(old.crop((0,0,edge,h)))
    if 0<edge<w:
        ImageDraw.Draw(base).line((edge,0,edge,h),fill=(255,223,163,255),width=max(1,w//270))
    return base


def comparison_frames(shots,shot,count,frames,settings):
    if not settings.get(shot,{}).get('compare_margin'):
        return {}
    ref_count=LIB['steps']['inspect_margin']['frames']
    indices={f:round(f*(ref_count-1)/(count-1)) for f in frames}
    path,_=shots.load('inspect_margin',ref_count,'audit',[])
    rows=read(path/'geometry.json')['frames']
    shots.load('inspect_margin',ref_count,'render',set(indices.values()))
    return {f:(path/f'{r:04}.png',rows[r]['leader']) for f,r in indices.items()}


def caption_spans(segments):
    """Carry one caption clock through adjacent cuts, including the loop join."""
    spans=[{} for _ in segments]
    if len(segments)<2:
        return spans
    cues=[(s[3],s[4]) for s in segments]
    start=next((i for i,cue in enumerate(cues) if cue!=cues[i-1]),0)
    order=[(start+i)%len(segments) for i in range(len(segments))]
    for _,group in itertools.groupby(order,key=cues.__getitem__):
        indices=list(group)
        if len(indices)<2:
            continue
        duration=sum(segments[i][2]-segments[i][1] for i in indices)
        elapsed=0
        for i in indices:
            first,last=segments[i][1:3]
            spans[i]={'caption_clock':(elapsed-first,duration)}
            elapsed+=last-first
    return spans


def compose_frame(folder, f, count, caption, stage, marker, settings, before=None):
    with Image.open(folder/f'{f:04}.png') as im:
        base = im.convert('RGBA')
    insert=settings.get('secured_knot')
    if insert and f>=insert['start']:
        w,h=base.size
        x,y,scale=insert['crop']
        box=tuple(round(v) for v in (x*w,y*h,(x+scale)*w,(y+scale)*h))
        base=base.crop(box).resize((w,h),Image.Resampling.LANCZOS)
    if before:
        base=compare_surface(base,before,f,count,marker)
    lines = caption.split('|')
    offset,duration=settings.get('caption_clock',(0,count))
    elapsed=f+offset
    overlay = STYLE.overlay(lines, lines[-1], elapsed/FPS, (duration-elapsed)/FPS, stage, None)
    scale = settings.get('caption_scale',1.)
    if scale != 1:
        box = overlay.getbbox()
        tile = overlay.crop(box)
        tile = tile.resize((round(tile.width*scale),round(tile.height*scale)),Image.Resampling.LANCZOS)
        overlay=Image.new('RGBA',overlay.size)
        overlay.alpha_composite(tile,((540-tile.width)//2,box[1]))
    if marker:
        STYLE.callout(overlay,marker)
    box=overlay.getbbox()
    if not box or box[0]<8 or box[1]<90 or box[2]>532 or box[3]>750:
        raise ValueError(('caption or leader outside safe zone',box))
    base.alpha_composite(overlay.resize(base.size,Image.Resampling.LANCZOS))
    return base.convert('RGB')


def paint_frame(folder,f,count,caption,stage,marker,settings,before=None):
    crop=settings.get('camera_crop')
    if not crop:
        return compose_frame(folder,f,count,caption,stage,marker,settings,before)
    from tempfile import TemporaryDirectory
    x,y,scale=crop
    with TemporaryDirectory() as work:
        plates=Path(work)
        name=f'{f:04}.png'
        with Image.open(folder/name) as source:
            w,h=source.size
            box=tuple(round(v) for v in (x*w,y*h,(x+scale)*w,(y+scale)*h))
            source.convert('RGBA').crop(box).resize((w,h),Image.Resampling.LANCZOS).save(plates/name)
        if marker:
            marker=dict(marker,x=(marker['x']-540*x)/scale,y=(marker['y']-960*y)/scale)
        return compose_frame(plates,f,count,caption,stage,marker,settings,before)


def mix_audio(path, segments, steps):
    frames=sum(end-start for _,start,end,*_ in segments)
    length=frames*(RATE//FPS)
    bed,sr=sf.read(music_path(MUSIC),dtype='float32',always_2d=True)
    width=RATE//2
    if sr!=RATE or len(bed)<length+width:
        raise ValueError('Score stem does not cover edit')
    out=bed[:length].copy()
    weight=(.5-.5*np.cos(np.linspace(0,np.pi,width)))[:,None]
    out[:width]=bed[length:length+width]*(1-weight)+out[:width]*weight
    score=out.copy()
    envelope=np.ones(length,dtype='f4')
    cues=[]
    index=0
    for shot,start,end,*_ in segments:
        for ident,phase,offset,duration in steps.get(shot,{}).get('sfx',[]):
            count=steps[shot]['frames']
            local=round(phase*(count-1))
            if not start<=local<end:
                continue
            pos=(index+local-start)*(RATE//FPS)
            cmd=['ffmpeg','-v','error','-ss',str(offset),'-i',RECORDINGS/f'{ident}.mp3',
                 '-t',str(duration),'-ar',str(RATE),'-ac','2','-f','f32le','pipe:1']
            pcm=np.frombuffer(subprocess.check_output(cmd),dtype='<f4').reshape(-1,2).copy()
            if len(pcm)<round(duration*RATE)-64 or np.max(abs(pcm))<1e-5:
                raise ValueError(f'Missing recording at {ident} offset {offset}')
            if ident not in steps[shot].get('wrap_recordings',()):
                pcm=pcm[:length-pos]
            if len(pcm)>length:
                raise ValueError('Recording exceeds the full loop')
            fade=min(RATE//80,len(pcm)//2)
            pcm[:fade]*=np.linspace(0,1,fade)[:,None]
            pcm[-fade:]*=np.linspace(1,0,fade)[:,None]
            pcm *= .24/max(.02,float(np.max(abs(pcm))))
            before_wrap=min(length-pos,len(pcm))
            out[pos:pos+before_wrap] += pcm[:before_wrap]
            cue=dict(recording=ident,frame=index+local-start,source_in=offset,duration=duration)
            if before_wrap<len(pcm):
                remainder=len(pcm)-before_wrap
                out[:remainder] += pcm[before_wrap:]
                cue['wrapped_samples']=remainder
            duck=steps[shot].get('release_duck_db',{}).get(ident)
            if duck:
                start_sample=max(0,pos-round(.046*RATE))
                end_sample=min(length,pos+len(pcm)+round(.1*RATE))
                gain=10**(-duck/20)
                phase=np.interp(np.arange(start_sample,end_sample),
                    [start_sample,pos,pos+len(pcm),end_sample],[0.,1.,1.,0.])
                level=1-(1-gain)*phase**2*(3-2*phase)
                envelope[start_sample:end_sample]=np.minimum(envelope[start_sample:end_sample],level)
                cue['score_duck_db']=duck
            cues.append(cue)
        index+=end-start
    out+=score*(envelope[:,None]-1)
    power=[float(np.sqrt(np.mean(a*a))) for a in np.array_split(score*envelope[:,None],math.ceil(frames/3))]
    if min(power)<1e-5:
        raise ValueError('Missing music bed')
    sf.write(path,out,RATE,subtype='PCM_24')
    return dict(cues=cues,minimum_music_rms=min(power),narration=False,samples=length,
                music_sha256=digest(MUSIC))


def geometry_errors(shot, rows):
    errors=[]
    for row in rows:
        f=row['f']
        if any(d[-1]>.2 for d in row['depths']):
            errors.append(f'{shot} f{f}: tool penetrates hard tissue beyond 0.2 mm')
        if shot in ('incise','crown_hook') and (row['tissue_gap'] is None or row['tissue_gap']>.2):
            errors.append(f'{shot} f{f}: scalpel misses gingiva')
        if shot in ('luxate','deliver_whole','extraction_hook') and (
                len(row['gaps'])!=2 or max(row['gaps'])>.2):
            errors.append(f'{shot} f{f}: forceps contact lost')
    if shot=='grasp' and rows and (len(rows[-1]['gaps'])!=2 or max(rows[-1]['gaps'])>.2):
        errors.append('grasp: either forceps beak misses its seated contact')
    from occlusion import errors as occlusion_errors
    errors.extend(occlusion_errors(shot,rows))
    return errors


def preflight(folder,tag,segments,shots,settings):
    from thresholds import T
    stills=folder/'gates'/(tag+'_stills')
    stills.mkdir(exist_ok=True,parents=True)
    errors=[]
    plan=[]
    cursor=0
    for (shot,start,end,caption,stage),span in zip(segments,caption_spans(segments),strict=True):
        spec=LIB['steps'].get(shot,{})
        count=spec.get('frames',60)
        path,_=shots.load(shot,count,'audit',[])
        rows=read(path/'geometry.json')['frames']
        errors.extend(geometry_errors(shot,rows[start:end]))
        if shot=='margin_payoff' and settings.get(shot,{}).get('gingival_excision'):
            # Each side of the wipe follows the same camera arc. Rounding to the
            # nearest before-frame must preserve three non-collinear incisal points.
            previous={item[0]:item[-1] for item in plan}
            before=previous['inspect_margin']
            pairs=[(row,before[round(i*(len(before)-1)/(len(rows)-1))]) for i,row in enumerate(rows)]
            pairs.append((rows[0],previous['expose_crown'][-1]))
            for after,old in pairs:
                anchors=after.get('incisal_edge',[])
                old_anchors=old.get('incisal_edge',[])
                if len(anchors)!=3 or len(old_anchors)!=3 or any(
                    math.hypot((u-x)*shots.size[0],(v-y)*shots.size[1])>1
                    for (u,v),(x,y) in zip(anchors,old_anchors)):
                    errors.append('The three incisal landmarks do not register across the comparison')
                    break
        cps=len(caption.replace('|','').replace(' ',''))/(count/FPS)
        wording=T['media_checks']['on_screen_wording']['banned']
        if cps>T['media_checks']['caption_reading_speed']['max_cps'] or any(w in caption for w in wording):
            errors.append(f'{shot}: caption violates reading or wording limit')
        samples=sorted({start,(start+end)//2,end-1,max(start,min(end-1,spec.get('thumbnail',start)))})
        shots.load(shot,count,'render',samples)
        comparison=comparison_frames(shots,shot,count,samples,settings)
        for f in samples:
            im=paint_frame(path,f,count,caption,stage,rows[f]['leader'],settings.get(shot,{})|span,comparison.get(f))
            im.save(stills/f'f_{cursor+f-start:04}.jpg',quality=95)
        plan.append((shot,start,end,caption,stage,count,path,rows))
        cursor+=end-start
    result=dict(tag=tag,errors=errors,frames=cursor,pass_stills=not errors,
                geometry=[str(p/'geometry.json') for *_,p,_ in plan])
    save(folder/'gates'/(tag+'_preflight.json'),result)
    return plan,result


def chunk_key(start,end,caption,stage,settings):
    # Audio fixes must preserve finished picture ranges.
    paint=inspect.getsource(compose_frame)+inspect.getsource(compare_surface)+inspect.getsource(comparison_frames)
    if settings.get('camera_crop') or settings.get('dissolve'):
        paint+=inspect.getsource(paint_frame)+inspect.getsource(assemble)
    values=[start,end,caption,stage,settings,paint,digest(KIT/'layout/operative_captions.py')]
    return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()


def seam_master(audio, shoulder=512):
    """Retain the music across the wrap while removing the codec's edge step."""
    pcm,rate=sf.read(audio,dtype='float32',always_2d=True)
    if rate!=RATE:
        raise ValueError('Unexpected source sample rate')
    # Offset the local waveform to a shared zero crossing. This keeps the
    # oscillation and synth bed audible on both sides of the splice.
    span=round(.012*RATE)
    taper=(.5+.5*np.cos(np.linspace(0,np.pi,span)))[:,None]
    pcm[:span]-=pcm[0].copy()*taper
    pcm[-span:]-=pcm[-1].copy()*taper[::-1]
    # Smooth each encoded edge while retaining both the bed and the decay
    # outside the shoulder. The returning fracture uses 13.3 ms at 48 kHz.
    rise=(.5-.5*np.cos(np.linspace(0,np.pi,shoulder)))[:,None]
    pcm[:shoulder]*=rise
    pcm[-shoulder:]*=rise[::-1]
    output=audio.with_name(audio.stem+'_seam.wav')
    sf.write(output,pcm,RATE,subtype='PCM_24')
    proc=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',output,'-af',
        'loudnorm=I=-14:TP=-1.8:LRA=9:print_format=json','-f','null','-'],capture_output=True,text=True,check=True)
    measurements,_=json.JSONDecoder().raw_decode(proc.stderr[proc.stderr.rindex('{'):])
    gain=min(-14-float(measurements['input_i']),-1.8-float(measurements['input_tp']))
    return output,f'volume={gain:.4f}dB'


def declare_cuts(folder,tag):
    """Write MOVIE.cuts.json: the frames where this edit starts a new picture range.

    gates/continuity.py treats a lasting one-frame change anywhere else as a defect.
    """
    movie=folder/(tag+'.mp4')
    ledger=read(folder/'gates'/(tag+'_assembly.json'))
    ends=list(itertools.accumulate(r['frames'] for r in ledger['ranges']))
    save(movie.with_suffix('.cuts.json'),dict(sha256=ledger['sha256'],frames=ends[:-1],source='gates/'+tag+'_assembly.json ranges',
        schedule=read(folder/'gates'/(tag+'_schedule.json'))))


def caption_schedule(plan,settings):
    """What the cut puts on screen, frame by frame, as layout/operative_captions.schedule reads it."""
    rows=[]
    for (shot,start,end,caption,stage,count,path,marks),span in zip(plan,caption_spans(plan),strict=True):
        offset,duration=(settings.get(shot,{})|span).get('caption_clock',(0,count))
        for f in range(start,end):
            leader=marks[f]['leader']
            rows.append((caption,caption_alpha((f+offset)/FPS,(duration-f-offset)/FPS),leader['label'] if leader else None,leader.get('opacity',1.) if leader else 0.))
    return schedule(rows,FPS)


def assemble(folder,tag,plan,shots,settings,audio):
    movie=folder/(tag+'.mp4')
    ledger=folder/'gates'/(tag+'_assembly.json')
    # Owner, 29 November 2026: no caption or label under 1.5 s at full opacity, no label shown twice. Refused before a frame is painted.
    shown=caption_schedule(plan,settings)
    save(folder/'gates'/(tag+'_schedule.json'),shown)
    short=schedule_misses(shown)
    if short:
        raise ValueError('Caption schedule is not allowed on screen: '+'; '.join(short))
    signature=hashlib.sha256(json.dumps({
        'shots':[(shot,start,end,caption,stage,str(path)) for shot,start,end,caption,stage,_,path,_ in plan],
        'settings':settings,'audio':digest(audio),'compositor':digest(Path(__file__)),
        'layout':digest(KIT/'layout/operative_captions.py')},sort_keys=True).encode()).hexdigest()
    previous=read(ledger) if ledger.is_file() else {}
    if previous.get('signature')==signature and movie.is_file() and digest(movie)==previous['sha256']:
        declare_cuts(folder,tag)
        return movie
    chunks=[]
    receipt=[]
    picture=settings.get('_picture',{})
    half=picture.get('dissolve',0)//2
    joined={tuple(pair) for pair in picture.get('continuous',[])}
    entries=[]
    for (shot,start,end,caption,stage,count,path,rows),span in zip(plan,caption_spans(plan),strict=True):
        style=settings.get(shot,{})|span
        entries.append(dict(shot=shot,start=start,end=end,caption=caption,stage=stage,count=count,path=path,rows=rows,style=style,
                            comparison=comparison_frames(shots,shot,count,range(start,end),settings)))
    def changes_view(a,b):
        # Consecutive ranges of one shot and pairs the case names share a camera and a clock.
        return not ((a['shot']==b['shot'] and a['end']==b['start']) or (a['shot'],b['shot']) in joined)
    def paint(e,f):
        return paint_frame(e['path'],f,e['count'],e['caption'],e['stage'],e['rows'][f]['leader'],e['style'],e['comparison'].get(f))
    for i,e in enumerate(entries):
        shot,start,end,caption,stage,count,path,style=(e[k] for k in ('shot','start','end','caption','stage','count','path','style'))
        before=entries[i-1] if half and i and changes_view(entries[i-1],e) else None
        after=entries[i+1] if half and i+1<len(entries) and changes_view(e,entries[i+1]) else None
        if before or after:
            # A change of view is a dissolve across the boundary: each side keeps moving on its own
            # frames while the other side's nearest frame fades through it.
            style=style|{'dissolve':[half,[str(before['path']),before['end']-1,before['caption']] if before else None,
                                     [str(after['path']),after['start'],after['caption']] if after else None]}
        _,rendered=shots.load(shot,count,'render',range(start,end))
        for other in (before,after):
            if other:
                edge=other['end']-1 if other is before else other['start']
                shots.load(other['shot'],other['count'],'render',range(edge,edge+1))
        # The labels drawn are part of the picture: a relabelled range must not reuse the chunk painted with the old label.
        key=chunk_key(start,end,caption,stage,style|{'labels':[(e['rows'][f]['leader'] or {}).get('label') for f in range(start,end)]})
        chunk=path/(key+'.mp4')
        with chunk.with_suffix('.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if not chunk.exists():
                temp=chunk.with_suffix('.partial.mp4')
                w,h=shots.size
                cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}',
                     '-framerate','30','-i','pipe:0','-an','-c:v','libx264','-crf','16',
                     '-pix_fmt','yuv420p','-threads','3',temp]
                with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
                    for f in range(start,end):
                        im=paint(e,f)
                        if before and f-start<half and end-start>=2*half:
                            im=Image.blend(paint(before,before['end']-1),im,.5+.5*(f-start+.5)/half)
                        if after and end-f<=half and end-start>=2*half:
                            im=Image.blend(paint(after,after['start']),im,.5+.5*(end-f-.5)/half)
                        enc.stdin.write(im.tobytes())
                    enc.stdin.close()
                    if enc.wait():
                        raise RuntimeError('Shot encode failed')
                temp.replace(chunk)
        chunks.append(chunk.resolve())
        receipt.append(dict(shot=shot,frames=end-start,rendered=rendered,range_sha256=digest(chunk)))
    concat=folder/(tag+'.ffconcat')
    concat.write_text(''.join("file '"+str(p).replace("'","'\\''")+"'\n" for p in chunks))
    movie=folder/(tag+'.mp4')
    temp=movie.with_suffix('.partial.mp4')
    frames=sum(r['frames'] for r in receipt)
    tone='loudnorm=I=-14:TP=-1.8:LRA=9'
    if settings.get('_audio',{}).get('phase_lock'):
        audio,tone=seam_master(audio,settings['_audio'].get('loop_shoulder_samples',512))
    audio_filter=f'{tone},aresample={RATE},atrim=end_sample={frames*(RATE//FPS)},asetpts=N/SR/TB'
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',concat,'-i',audio,
                    '-map','0:v','-map','1:a','-c:v','copy','-af',audio_filter,
                    '-ar',str(RATE),'-c:a','aac','-b:a','192k','-movflags','+faststart',temp],check=True)
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',temp]))
    video,aac=info['streams']
    if video['r_frame_rate']!='30/1' or int(video['nb_frames'])!=frames or abs(float(aac['duration'])-frames/FPS)>.035:
        raise ValueError('Encoded clock or coverage changed')
    # The native terminal render is batched differently from the drafts, so
    # every assembled picture is scanned for a frame that leaves and returns.
    sys.path.insert(0,str(KIT/'gates'))
    from continuity import scan
    pops=scan(temp)
    if pops:
        save(folder/'gates'/(tag+'_continuity.json'),pops)
        raise ValueError('Picture pops at frames '+', '.join(str(p['frame']) for p in pops))
    from surface_look import scan as surface_scan
    spans,cursor=[],0
    for shot,start,end,*_ in plan:
        # Every library case is staged on the intact anterior gingiva; the
        # open socket and the posterior surgery field carry blood and bone.
        if getattr(shots,'case',None) in LIB['cases'] and shot!='socket_payoff':
            spans.append((cursor,cursor+end-start))
        cursor+=end-start
    dry=surface_scan(temp,spans=spans)
    if dry:
        save(folder/'gates'/(tag+'_surface.json'),dry)
        raise ValueError('Gingival surface: '+dry[0]+f' ({len(dry)} sampled frames)')
    temp.replace(movie)
    prior=previous.get('ranges') or []
    # A sound-only remux keeps the edition's original plate counts when all
    # encoded picture ranges are byte-identical.
    if len(prior)==len(receipt) and all(
            (a.get('shot'),a.get('frames'),a.get('range_sha256'))==(b['shot'],b['frames'],b['range_sha256'])
            for a,b in zip(prior,receipt)):
        receipt=prior
    save(ledger,dict(signature=signature,sha256=digest(movie),frames=frames,ranges=receipt))
    declare_cuts(folder,tag)
    return movie
