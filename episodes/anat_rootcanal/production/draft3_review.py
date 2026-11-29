"""Create the comparison board from the decoded delivery, with explicit crop provenance."""
from pathlib import Path
import argparse
import json
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageOps

EP=Path(__file__).resolve().parents[1]
LD=EP/'lookdev'
PHOTOS=LD/'references'
CACHE=EP/'production/.cache/d3'
FONT=EP.parents[1]/'branding/_src/public/fonts/Pretendard-Bold.otf'
# Each image has a stated optical purpose; material analogues can be a different anatomical site.
# Tuples are (title, frame, reference, reference box, picture box, source credit).
STUDIES=[
 ('Cortical rim and wet marrow',0,'d3/bone',(.27,.15,.83,.75),(.01,.61,.43,.96),'Stevenfruitsmaak · femoral section · public domain'),
 ('Apical wall and root attachment',143,'apex',(.11,.10,.80,.88),(.13,.48,.85,.91),'lacihobo · intact lesion on extracted root · CC BY-SA 4.0'),
 ('Tissue caught on the broach',337,'broach',(.065,.19,.48,.76),(.27,.31,.71,.74),'DRosenbach · extracted pulp · public domain'),
 ('Sectioned tooth',0,'section',(.45,.04,.80,.86),(.17,.29,.83,.86),'Mohamed A.M. Ahmed · CC BY 4.0'),
 ('Deep caries and chamber',94,'section',(.46,.055,.815,.45),(.15,.30,.86,.78),'Mohamed A.M. Ahmed · CC BY 4.0'),
 ('Purulent material',143,'discharge',(.745,.72,.891,.906),(.207,.626,.621,.805),'Prerna Priya · Fig. 7B, canal discharge · CC BY 4.0'),
 ('Green dam and flash falloff',152,'d3/microscope6',None,(.04,.34,.95,.88),'Liu, Hieawy and Shen · Fig. 6, incisor case · CC BY 4.0'),
 ('Opening the chamber',200,'access',(.20,.24,.79,.68),(.24,.31,.77,.71),'DRosenbach · access exposure · public domain'),
 ('Working end of a hand file',388,'files',(.02,.19,.17,.82),(.245,.30,.56,.88),'Michele Gardini · CC BY-SA 3.0'),
 ('Machined rotary flutes',446,'d3/file',(.41,.51,.74,.80),(.35,.27,.63,.69),'Pouyan.vakili · NiTi rotary file · CC BY-SA 4.0'),
 ('Microscope view into the access',556,'d3/microscope7',(.505,.507,.992,.99),(.18,.38,.86,.82),'Liu, Hieawy and Shen · Fig. 7D, incisor case · CC BY 4.0'),
 ('Gutta-percha points',641,'cones',(.20,.24,.85,.90),(.18,.32,.79,.91),'Guttstiftchen · CC BY-SA 4.0'),
 ('Filled and sealed root',718,'fracture',(.17,.08,.60,.87),(.20,.32,.80,.94),'Michele Gardini · sectioned premolar · CC BY-SA 3.0'),
 ('Prepared tooth and crown',784,'prep',(.10,.25,.93,.78),(.08,.37,.95,.79),'Michael Ottenbruch, modified by R-E-AL · CC BY-SA 3.0'),
 ('Glaze on restored crown',902,'ceramic',(.19,.18,.77,.78),(.04,.38,.97,.83),'Zel00005 · ceramic crowns · CC BY-SA 4.0'),
]

def font(s):
    return ImageFont.truetype(str(FONT),s)

def decode(frames):
    selected='+'.join(f'eq(n\\,{f})' for f in sorted(set(frames)))
    cmd=['ffmpeg','-v','error','-i',str(EP/'rootcanal_draft3.mp4'),'-vf','select='+selected,'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-']
    raw=subprocess.check_output(cmd)
    size=540*960*3
    keys=sorted(set(frames))
    assert len(raw)==size*len(keys)
    return {f:Image.frombytes('RGB',(540,960),raw[j*size:(j+1)*size]) for j,f in enumerate(keys)}

def crop(im,box):
    if box is None:return im
    return im.crop(tuple(round(n*im.size[i%2]) for i,n in enumerate(box)))

def panel(canvas,im,rect):
    x,y,w,h=rect
    block=Image.new('RGB',(w,h),'#23282a')
    im=ImageOps.contain(im,(w,h),Image.Resampling.LANCZOS)
    block.paste(im,((w-im.width)//2,(h-im.height)//2))
    canvas.paste(block,(x,y))

def board(frames):
    dark='#171b1c';white='#f5efe6';warm='#e6b98a';muted='#aec0be'
    margin=36;gap=24;cw=774;rh=420;header=146
    w=2*margin+3*cw+2*gap
    canvas=Image.new('RGB',(w,header+5*rh+58),dark)
    d=ImageDraw.Draw(canvas)
    d.text((margin,22),'Root canal in section',font=font(51),fill=white)
    d.text((margin,93),'Clinical photograph on the left   /   Draft 3 film detail on the right',font=font(25),fill=muted)
    d.text((w-margin,42),'BODY INSIDE     /     PHOTOGRAPHIC COMPARISON',font=font(22),fill=warm,anchor='ra')
    d.text((w-margin,93),'15 comparisons     ·     31 seconds     ·     540 × 960',font=font(23),fill=muted,anchor='ra')
    for j,(title,f,ref,srcbox,filmbox,credit) in enumerate(STUDIES):
        x=margin+(j%3)*(cw+gap);y=header+(j//3)*rh
        d.line((x,y,x+cw,y),fill='#535d5c',width=2)
        d.text((x,y+12),title,font=font(29),fill=white)
        d.text((x+cw,y+18),f'{f/30:05.2f} s',font=font(21),fill=warm,anchor='ra')
        src=ImageOps.exif_transpose(Image.open(PHOTOS/(ref+'.jpg'))).convert('RGB')
        reference=crop(src,srcbox)
        if ref in ('broach','d3/file'):
            reference=reference.transpose(Image.Transpose.ROTATE_90)
        panel(canvas,reference,(x,y+59,382,283))
        panel(canvas,crop(frames[f],filmbox),(x+392,y+59,382,283))
        d.text((x,y+356),credit,font=font(18),fill=muted)
        d.text((x+cw,y+356),f'Frame {f:03}',font=font(17),fill='#a4a8a4',anchor='ra')
    lower=header+5*rh
    d.text((margin,lower),'Photographs show separate specimens and clinical cases. Crops retain their source licences. Full credits accompany the film in SOURCES.md.',font=font(20),fill=muted)
    return canvas

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--plates',type=Path)
    args=a.parse_args()
    ids=sorted({f for _,f,*_ in STUDIES})
    if args.plates:
        frames={f:Image.open(args.plates/f'{f:04}.png').convert('RGB') for f in ids}
        dest=CACHE/'comparison-preview.png'
    else:
        frames=decode(ids)
        dest=LD/'compare_overview_d3.png'
    board(frames).save(dest)
