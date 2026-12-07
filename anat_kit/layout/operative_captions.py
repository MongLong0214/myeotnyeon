"""Phone-safe Korean procedural captions, stage markers and tracked anatomical labels.

At the design resolution of 540 × 960, pass a caption with lines and keyword,
an optional (current, total, stage name) and a projected callout {label, side, x, y}.
Call overlay() at the display frame rate with elapsed and remaining cue times.
For an episode, use CaptionTrack.from_files(cues, tracks, fps, frame_count).
Cues are [start_seconds, [line1, line2], highlighted_word, [step,total,name] or null].
Tracks map a one-based frame to {label,side,x,y} at the 540 × 960 design resolution.
The CLI emits this transparent RGBA overlay as rawvideo to stdout for FFmpeg.
"""
import bisect
import json
import math
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

S=3
WHITE='#FFF9ED'
AMBER='#FFCA6B'
INK='#21191A'

# Text the owner has ruled out of the picture. The renderer refuses it, so no master can be composited with it.
BANNED=('시간 압축',   # owner, 28 Nov 2026: no time-compression line or badge on screen
        '한 사례', '다음 편', '다음 영상', '구독', '좋아요', '알림 설정')     # owner, 29 Nov 2026: no scope line ("복합레진 충전 · 한 사례") in the picture; the case disclaimer lives in description.txt

def refuse_banned(*texts):
    """Raise when any caption text contains a banned phrase, however it is spaced."""
    for text in texts:
        squeezed=''.join(str(text).split())
        for phrase in BANNED:
            if ''.join(phrase.split()) in squeezed:
                raise ValueError(f'Caption text is not allowed on screen: {phrase!r} in {text!r}')

# Owner, 29 Nov 2026, on a label that came back for under a second: "이런건 절대 허용하면안돼".
# A caption or label stays at full opacity for at least HOLD seconds, and a label text is shown once in an episode.
HOLD=1.5
FADE_IN,FADE_OUT=.17,.105   # seconds; `caption_alpha` and `overlay` share them

def caption_alpha(elapsed,remaining):
    """Opacity of a caption `elapsed` seconds after its cue and `remaining` seconds before the next."""
    q=min(1,max(0,elapsed/FADE_IN));out=min(1,max(0,remaining/FADE_OUT))
    return (.48+.52*(1-(1-q)**3))*(.44+.56*out)

def schedule(frames,fps):
    """Runs of what is on screen. `frames` holds, per output frame, (caption text, caption opacity, label text or None, label opacity).

    Returns dict(captions=[[text,first,last,hold_s]],labels=[...]): `hold_s` is the time the run spends at full opacity.
    A film that loops joins a caption on its last frame to the same caption on its first.
    """
    out=dict(captions=[],labels=[])
    for kind,ti,ai in (('captions',0,1),('labels',2,3)):
        run=None
        for f,row in enumerate(frames):
            text=row[ti]
            if run and text!=run[0]:
                out[kind].append(run);run=None
            if text is None:continue
            if not run:run=[text,f,f,0]
            run[2]=f;run[3]+=row[ai]>=.995
        if run:out[kind].append(run)
    caps=out['captions']
    if len(caps)>1 and caps[0][0]==caps[-1][0] and caps[0][1]==0 and caps[-1][2]==len(frames)-1:
        last=caps.pop();caps[0]=[caps[0][0],last[1]-len(frames),caps[0][2],caps[0][3]+last[3]]
    for kind in out:
        out[kind]=[[t,a,b,round(n/fps,3)] for t,a,b,n in out[kind]]
    return out

def schedule_misses(sched,minimum=HOLD):
    """Why a schedule may not be composited or published: a short hold, or a label that comes back."""
    found=[]
    for kind,name in (('captions','caption'),('labels','label')):
        for text,first,last,hold in sched[kind]:
            if hold<minimum:
                found.append(f'{name} {text!r} holds {hold:.2f} s at full opacity from frame {first} (minimum {minimum} s)')
    seen={}
    for text,first,*_ in sched['labels']:
        seen.setdefault(text,[]).append(first)
    found+=[f'label {text!r} appears {len(v)} times (frames {", ".join(map(str,v))}); a label is shown once' for text,v in seen.items() if len(v)>1]
    return found

def refuse_schedule(frames,fps,minimum=HOLD):
    """The schedule of a film about to be composited; raises on any miss."""
    sched=schedule(frames,fps);found=schedule_misses(sched,minimum)
    if found:
        raise ValueError('Caption schedule is not allowed on screen: '+'; '.join(found))
    return dict(sched,minimum=minimum)

def draw_outlined(img,items,stroke,ink=INK):
    """Draw text with a dark outline, every outline first and every fill after, so no run's outline lands on another run's fill.

    `items` is a list of (xy, text, colour, font, anchor). The outline is the glyphs' own coverage grown by `stroke` pixels,
    not FreeType's stroker: that stroker leaves a glyph without its outline when the font's contour for a part of it runs
    the other way (BlackHanSans: 62 syllables such as 군, 는, 아, 안, 하; owner, 1 Dec 2026: yellow words with no outline).
    The picture must have `stroke` pixels of margin around the text.
    """
    cover=[]
    for xy,text,colour,font,anchor in items:
        mask=Image.new('L',img.size,0)
        ImageDraw.Draw(mask).text(xy,text,font=font,fill=255,anchor=anchor)
        cover.append((mask,colour))
    grown=Image.new('L',img.size,0)
    union=Image.new('L',img.size,0)
    for mask,_ in cover:union=ImageChops.lighter(union,mask)
    for dy in range(-stroke,stroke+1):
        for dx in range(-stroke,stroke+1):
            if dx*dx+dy*dy<=stroke*stroke+1:
                moved=Image.new('L',img.size,0);moved.paste(union,(dx,dy))
                grown=ImageChops.lighter(grown,moved)
    halo=Image.new('RGBA',img.size,ink);halo.putalpha(grown)
    img.alpha_composite(halo)
    for mask,colour in cover:
        fill=Image.new('RGBA',img.size,colour);fill.putalpha(mask)
        img.alpha_composite(fill)

def _near(rgb,colour,tolerance=40):
    import numpy as np
    return np.abs(rgb-np.array([int(colour[i:i+2],16) for i in (1,3,5)])).sum(-1)<tolerance

def outline_gaps(tile,reach=round(1.7*S)-1):
    """Glyph pixels of a rendered caption tile (RGBA at S times the design size) with something other than ink beyond them.

    Every WHITE or AMBER pixel must have only opaque pixels within `reach` pixels: its own outline, or a neighbouring glyph.
    Returns a boolean mask of the glyph pixels where it does not, in white or amber, so a test can say which.
    """
    import numpy as np
    a=np.asarray(tile.convert('RGBA')).astype(int)
    opaque=a[...,3]>=250
    fill=opaque&(_near(a[...,:3],WHITE)|_near(a[...,:3],AMBER))
    bare=~opaque
    h,w=bare.shape;pad=np.pad(bare,reach,constant_values=False);near_bare=np.zeros_like(bare)
    for dy in range(-reach,reach+1):
        for dx in range(-reach,reach+1):
            if dx*dx+dy*dy<=reach*reach+1:near_bare|=pad[reach+dy:reach+dy+h,reach+dx:reach+dx+w]
    return fill&near_bare

class OperativeCaptions:
    def __init__(self,bold_font,display_font=None,outline_px=1.7):
        self.bold=str(Path(bold_font))
        self.display=str(Path(display_font or bold_font))
        self.outline_px=outline_px

    @lru_cache(maxsize=32)
    def font(self,size,display=False):
        return ImageFont.truetype(self.display if display else self.bold,round(size*S))

    @lru_cache(maxsize=96)
    def title(self,lines,keyword):
        refuse_banned(*lines)
        if not 1<=len(lines)<=2 or not keyword or not any(keyword in line for line in lines):
            raise ValueError('Supply one or two caption lines containing the highlighted word')
        # Work in actual ink bounds. Korean glyphs from different typefaces
        # have different ascenders even at the same nominal point size.
        result=Image.new('RGBA',(482*S,137*S))
        y=5*S
        items=[]
        for line in lines:
            size=60 if keyword in line else 53
            font=self.font(size,True)
            while font.getlength(line)>440*S:
                size-=1
                if size<32:raise ValueError(f'Caption needs a shorter line break: {line}')
                font=self.font(size,True)
            parts=line.partition(keyword)
            runs=[(parts[0],WHITE),(parts[1],AMBER),(parts[2],WHITE)] if parts[1] else [(line,WHITE)]
            a,b,c,d=font.getbbox(line)
            x=(result.width-font.getlength(line))/2
            for run,colour in runs:
                if run:
                    items.append(((x,y-b),run,colour,font,'la'))
                    x+=font.getlength(run)
            y+=d-b+9*S
        draw_outlined(result,items,round(self.outline_px*S))
        box=result.getbbox()
        if box is None:raise ValueError('Empty caption')
        result=result.crop((max(0,box[0]-8*S),0,min(result.width,box[2]+8*S),min(result.height,box[3]+10*S)))
        shade=Image.new('RGBA',result.size)
        shade.putalpha(result.getchannel('A').filter(ImageFilter.GaussianBlur(2.1*S)).point(lambda a:round(.64*a)))
        shadow=Image.new('RGBA',result.size);shadow.alpha_composite(shade,(0,3*S));shadow.alpha_composite(result)
        return shadow

    @lru_cache(maxsize=32)
    def stage(self,number,total,name):
        refuse_banned(name)
        number_text=f'{number:02d}'
        small=self.font(18);num=self.font(21)
        progress=f'/ {total:02d}'
        w=round(92*S+small.getlength(name));h=35*S
        im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
        d.rounded_rectangle((0,0,w-1,h-1),radius=h/2,fill=(30,24,26,226),outline=(255,243,217,155),width=S)
        d.rounded_rectangle((3*S,3*S,40*S,32*S),radius=12*S,fill=AMBER)
        d.text((21*S,17*S),number_text,font=num,fill=INK,anchor='mm')
        d.text((45*S,17*S),progress,font=self.font(14),fill='#EEE2D2',anchor='lm')
        d.line((76*S,10*S,76*S,25*S),fill=(255,255,255,90),width=S)
        d.text((82*S,17*S),name,font=small,fill=WHITE,anchor='lm')
        return im.resize((round(w/S),35),Image.Resampling.LANCZOS)

    def overlay(self,lines,keyword,elapsed,remaining,stage=None,callout=None):
        img=Image.new('RGBA',(540,960))
        title=self.title(tuple(lines),keyword)
        q=min(1,max(0,elapsed/FADE_IN))
        ease=1-(1-q)**3
        scale=.93+.07*ease+.012*math.sin(math.pi*q)
        fade=caption_alpha(elapsed,remaining)
        w,h=round(title.width*scale/S),round(title.height*scale/S)
        tile=title.resize((w,h),Image.Resampling.LANCZOS)
        tile.putalpha(tile.getchannel('A').point(lambda a:round(a*fade)))
        title_y=(150 if stage else 146)+round(5*(1-ease))
        img.alpha_composite(tile,((540-w)//2,title_y))
        if stage:
            pill=self.stage(*stage);img.alpha_composite(pill,((540-pill.width)//2,108))
        if callout:
            self.callout(img,callout)
        return img

    def callout(self,img,spec):
        refuse_banned(spec['label'])
        x,y=spec['x'],spec['y']
        label=spec['label'];side=spec['side']
        # Position the plate in the outside lane. The inner line terminates at
        # the projected mesh point, leaving the working end of the tool visible.
        high=Image.new('RGBA',(540*S,960*S));d=ImageDraw.Draw(high)
        font=self.font(19);w=round(font.getlength(label)/S)+22
        left=28 if side=='left' else 485-w
        inner=left+w if side=='left' else left
        if not spec.get('fixed_side') and abs(inner-x)<32:
            left=485-w if side=='left' else 28
            inner=left if side=='left' else left+w
        ty=round(max(310,min(696,y-57)))
        sign=1 if x>inner else -1
        pts=[(inner,ty),(inner+16*sign,ty),(x,y)]
        for width,colour in [(3.4,(31,24,23,204)),(1.45,(255,244,215,255))]:
            d.line([(round(a*S),round(b*S)) for a,b in pts],fill=colour,width=round(S*width),joint='curve')
        d.rounded_rectangle((left*S,(ty-16)*S,(left+w)*S,(ty+16)*S),radius=6*S,fill=(34,28,30,233),outline=(248,227,193,218),width=S)
        d.text(((left+w/2)*S,ty*S),label,font=font,anchor='mm',fill=WHITE)
        for r,col in [(4.5,INK),(3,AMBER),(.95,INK)]:
            d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=col)
        overlay=high.resize(img.size,Image.Resampling.LANCZOS)
        opacity=spec.get('opacity',1.)
        if opacity<1:overlay.putalpha(overlay.getchannel('A').point(lambda a:round(a*opacity)))
        img.alpha_composite(overlay)


class CaptionTrack:
    def __init__(self,style,cues,tracks,fps,frame_count):
        self.style=style
        self.cues=cues
        self.tracks=tracks
        self.fps=fps
        self.frame_count=frame_count
        self.starts=[cue[0] for cue in cues]
        if fps<=0 or frame_count<1 or not self.starts or self.starts[0]!=0:
            raise ValueError('A caption track needs positive duration and a first cue at zero')
        if self.starts!=sorted(set(self.starts)) or self.starts[-1]>=frame_count/fps:
            raise ValueError('Cue starts must increase and fall within the picture duration')
        self.schedule=refuse_schedule(self.rows(),fps)

    def rows(self):
        """Per frame: caption text, its opacity, label text, its opacity."""
        out=[]
        for number in range(1,self.frame_count+1):
            t=(number-1)/self.fps;i=bisect.bisect_right(self.starts,t)-1
            end=self.starts[i+1] if i+1<len(self.cues) else self.frame_count/self.fps
            mark=self.tracks.get(str(number))
            out.append(('|'.join(self.cues[i][1]),caption_alpha(t-self.cues[i][0],end-t),mark['label'] if mark else None,mark.get('opacity',1.) if mark else 0.))
        return out

    @classmethod
    def from_files(cls,cues,tracks,fps,frame_count,font_dir=None):
        fonts=Path(font_dir) if font_dir else Path(__file__).resolve().parents[2]/'branding/_src/public/fonts'
        style=OperativeCaptions(fonts/'Pretendard-Bold.otf',fonts/'BlackHanSans-Regular.ttf')
        markers=json.loads(Path(tracks).read_text()) if tracks else {}
        return cls(style,json.loads(Path(cues).read_text()),markers,fps,frame_count)

    def frame(self,number):
        if not 1<=number<=self.frame_count:raise IndexError(number)
        t=(number-1)/self.fps
        i=bisect.bisect_right(self.starts,t)-1
        start,lines,word,stage=self.cues[i]
        end=self.starts[i+1] if i+1<len(self.cues) else self.frame_count/self.fps
        return self.style.overlay(lines,word,t-start,end-t,stage,self.tracks.get(str(number)))


if __name__=='__main__':
    import argparse
    import sys
    parser=argparse.ArgumentParser(description='Write 540 × 960 RGBA caption frames to stdout')
    parser.add_argument('cues',type=Path)
    parser.add_argument('--tracks',type=Path)
    parser.add_argument('--fps',type=float,required=True)
    parser.add_argument('--frames',type=int,required=True)
    parser.add_argument('--font-dir',type=Path)
    args=parser.parse_args()
    track=CaptionTrack.from_files(args.cues,args.tracks,args.fps,args.frames,args.font_dir)
    for frame in range(1,args.frames+1):
        sys.stdout.buffer.write(track.frame(frame).tobytes())
