"""Render the phone-size editorial type and tracked labels on the final plates."""
from functools import lru_cache
from pathlib import Path
import bisect
import json
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from compose import Program, CUES, STARTS, N

EP=Path(__file__).resolve().parents[1]
FONTS=EP.parents[1]/'branding/_src/public/fonts'
INK=(250,248,241,255)
GOLD=(255,210,146,255)
SCALE=3

@lru_cache(maxsize=32)
def font(px):
    return ImageFont.truetype(str(FONTS/'Pretendard-Bold.otf'),px*SCALE)

@lru_cache(maxsize=24)
def headline(index):
    _,lines,keyword,stage=CUES[index]
    tile=Image.new('RGBA',(540*SCALE,160*SCALE))
    d=ImageDraw.Draw(tile)
    x=34*SCALE
    # All text sits on the same editorial margin. A warm highlight follows the spoken idea.
    for j,line in enumerate(lines):
        size=45
        while font(size).getlength(line)>449*SCALE:size-=1
        f=font(size);edge=x
        parts=line.partition(keyword)
        runs=((parts[0],INK),(parts[1],GOLD),(parts[2],INK)) if parts[1] else ((line,INK),)
        for text,c in runs:
            if text:
                d.text((edge,(39+j*47)*SCALE),text,font=f,fill=c,anchor='ls',stroke_width=1,stroke_fill=(24,18,16,140))
                edge+=f.getlength(text)
    return tile.resize((540,160),Image.Resampling.LANCZOS)

@lru_cache(maxsize=24)
def stage_line(index):
    number,total,name=CUES[index][3]
    im=Image.new('RGBA',(540*SCALE,35*SCALE));d=ImageDraw.Draw(im)
    d.text((34*SCALE,20*SCALE),'BODY INSIDE',font=font(17),fill=INK,anchor='ls')
    left=147
    d.line((left*SCALE,7*SCALE,left*SCALE,21*SCALE),fill=(210,196,177,175),width=SCALE)
    display='치료 전 · 재구성' if number==1 else name
    if name=='수복 · 내원 간격 압축':display='다음 내원 · 시간 압축'
    d.text(((left+13)*SCALE,20*SCALE),f'{number:02d}/{total:02d}   {display}',font=font(17),fill=GOLD,anchor='ls')
    return im.resize((540,35),Image.Resampling.LANCZOS)

@lru_cache(maxsize=1)
def scan_credit():
    im=Image.new('RGBA',(500*SCALE,34*SCALE))
    d=ImageDraw.Draw(im)
    text='3D 자료   BodyParts3D · OdontoIQ'
    d.text((0,24*SCALE),text,font=font(18),fill=INK,anchor='ls',stroke_width=2,stroke_fill=(32,23,24,160))
    return im.resize((500,34),Image.Resampling.LANCZOS)

def blend_tile(base,tile,xy,a=1):
    if a<=0:return
    if a<.999:
        tile=tile.copy();tile.putalpha(tile.getchannel('A').point(lambda x:round(x*a)))
    base.paste(tile,xy,tile)

def ease(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def leader(base,spec,alpha):
    x,y=spec['x'],spec['y']
    # Leave the phone's right action rail and lower title/handle area uncovered.
    im=Image.new('RGBA',(540*SCALE,960*SCALE));d=ImageDraw.Draw(im)
    label=spec['label'];f=font(24);w=round(f.getlength(label)/SCALE)+24
    left=32 if spec['side']=='left' else 464-w
    inner=left+w if spec['side']=='left' else left
    if abs(inner-x)<38:
        left=464-w if spec['side']=='left' else 32;inner=left if spec['side']=='left' else left+w
    ty=max(345,min(716,y-66))
    points=[(inner,ty),(inner+17*np.sign(x-inner),ty),(x,y)]
    pp=[(round(a*SCALE),round(b*SCALE)) for a,b in points]
    d.line(pp,fill=(30,22,21,210),width=round(3*SCALE),joint='curve')
    d.line(pp,fill=(244,232,206,247),width=round(1.45*SCALE),joint='curve')
    def box(a,b,c,e):return tuple(round(t*SCALE) for t in (a,b,c,e))
    d.rounded_rectangle(box(left,ty-19,left+w,ty+19),radius=6*SCALE,fill=(29,24,23,238),outline=(219,202,173,190),width=SCALE)
    d.text(((left+w/2)*SCALE,ty*SCALE),label,font=f,fill=INK,anchor='mm')
    d.ellipse(box(x-4.1,y-4.1,x+4.1,y+4.1),fill=(35,26,24,245),outline=GOLD,width=round(1.45*SCALE))
    blend_tile(base,im.resize((540,960),Image.Resampling.LANCZOS),(0,0),alpha)

class ThirdDraft(Program):
    def __init__(self):
        super().__init__('draft3')
        self.second=True
        self.anchors=json.loads((EP/'production/.cache/d3/anchors.json').read_text())
        self.fade={}
        for key,a in self.anchors.items():
            f=int(key);left=f;right=f
            while str(left-1) in self.anchors and self.anchors[str(left-1)]['label']==a['label']:left-=1
            while str(right+1) in self.anchors and self.anchors[str(right+1)]['label']==a['label']:right+=1
            self.fade[f]=ease(min((f-left+1)/8,(right-f+1)/8))
        # A feathered top burn keeps captions consistent through scope and section shots.
        y=np.arange(350,dtype=float)/349
        shoulder=np.clip((349*y-221)/101,0,1)
        burn=np.maximum(.83*(1-y*y*(3-2*y)),.60*(1-shoulder*shoulder*(3-2*shoulder)))
        opacity=np.uint8(255*burn)
        self.scrim=Image.new('RGB',(540,350),(14,16,16))
        self.mask=Image.fromarray(np.repeat(opacity[:,None],540,axis=1))
    def frame(self,f):
        plate=self.foreground(f,self.picture(f))
        plate.paste(self.scrim,(0,0),self.mask)
        i=bisect.bisect_right(STARTS,f)-1
        # The wording changes on the editorial cut. Only the new line moves;
        # superimposing two Korean titles would obscure both during the transition.
        a=ease((f-STARTS[i]+1)/8) if i>0 else 1
        blend_tile(plate,headline(i),(0,155+round((1-a)*3)))
        blend_tile(plate,stage_line(i),(0,115))
        if 864<=f<=914:
            blend_tile(plate,scan_credit(),(35,257),ease(min((f-863)/8,(915-f)/8)))
        if str(f) in self.anchors:leader(plate,self.anchors[str(f)],self.fade[f])
        return plate
