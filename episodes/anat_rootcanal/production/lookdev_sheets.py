"""Make photograph comparisons with a native 1080 × 1920 render on every sheet."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont,ImageOps
EP=Path(__file__).resolve().parents[1]
LD=EP/'lookdev'
REF=LD/'references'
FONT=EP.parents[1]/'branding/_src/public/fonts/Pretendard-Bold.otf'
# Crop bounds are fractions of the source photograph; plates always retain their entire frame.
STUDIES=[
 ('01_hook',0,'Pre-treatment section',('section','Longitudinally sectioned molar',None),('apex','Extracted root with apical abscess',None)),
 ('02_caries',76,'Decay into the pulp chamber',('section','Caries and radial mineral bands',(.46,.08,.81,.51)),('access','Carious exposure in the access cavity',None)),
 ('03_apex',125,'Apical collection',('apex','Wet apical lesion on an extracted root',None),('discharge','Purulent canal discharge · clinical colour reference',(.486,.018,.987,.974))),
 ('04_isolation',152,'Rubber dam isolation',('dam','Intraoral molar isolation',None),('clamps','Stamped steel eyelets and spring bands',None)),
 ('04_access',200,'Isolation and access',('dam','Intraoral isolation and spring clamp',None),('access','Caries and the opened chamber',None)),
 ('04_chamber',245,'Opened chamber',('access','Carious exposure after access',None),('canals','Wet chamber floor and canal openings',(.014,.012,.482,.48))),
 ('05_pulp',325,'Pulp withdrawal',('broach','Extirpated tissue on a broach',None),('broach','Detail of the tissue–steel interface',(.06,.05,.48,.87))),
 ('06_file',388,'Hand instrumentation',('files','Hand files and nickel–titanium rotary files',None),('files','Steel K-file and silicone stop',(.013,.02,.165,.95))),
 ('06_rotary',446,'Nickel–titanium shaping',('files','Instrument set with rotary NiTi files at right',None),('files','Machined working ends',(.52,.01,.98,.69))),
 ('07_rinse',547,'Irrigation',('access','Flash reflection in the access cavity',(.22,.17,.79,.74)),('canals','Opened canal entrances',(.014,.012,.482,.48))),
 ('08_fill',641,'Gutta-percha placement',('cones','Gutta-percha points',None),('fracture','Filled canal in a fractured extracted premolar',(.14,.03,.60,.96))),
 ('09_crown',784,'Crown seating',('ceramic','Ceramic crowns before individual staining',None),('prep','Clinical crown preparation',None)),
 ('10_exterior',882,'Restored exterior',('ceramic','Posterior ceramic anatomy and glaze',(.22,.12,.72,.81)),('canals','Clinical coronal restoration after treatment',(.012,.514,.491,.989)))]
def font(n):return ImageFont.truetype(str(FONT),n)
def sheet(item,folder,out,phase):
    tag,f,title,*studies=item
    meta=json.loads((REF/'credits.json').read_text())
    board=Image.new('RGB',(2240,2160),'#16191a');d=ImageDraw.Draw(board)
    d.text((34,24),f'{tag[:2]}    {title}',font=font(49),fill='#f2ede2')
    d.text((34,92),'REFERENCE PHOTOGRAPHS',font=font(26),fill='#b7c9c6')
    d.text((1128,92),f'{phase}   /   FRAME {f:03d}   /   {f/30:.2f} s',font=font(26),fill='#b7c9c6')
    im=Image.open(folder/f'{f:04}.png').convert('RGB')
    assert im.size==(1080,1920),(f,im.size)
    board.paste(im,(1128,141))
    for k,(ref,label,box) in enumerate(studies):
        y=141+966*k
        phot=ImageOps.exif_transpose(Image.open(REF/(ref+'.jpg'))).convert('RGB')
        if box:phot=phot.crop(tuple(round(v*phot.size[i%2]) for i,v in enumerate(box)))
        phot=ImageOps.contain(phot,(1080,850),Image.Resampling.LANCZOS)
        d.rectangle((32,y,1111,y+849),fill='#222526')
        board.paste(phot,(32+(1080-phot.width)//2,y+(850-phot.height)//2))
        d.text((36,y+866),label,font=font(28),fill='#eee9e1')
        c=meta[ref];artist='Michael Ottenbruch, modified by R-E-AL' if ref=='prep' else ' '.join(c['Artist'].split())
        d.text((36,y+908),f"{artist}   ·   {c['LicenseShortName']}",font=font(21),fill='#bdc2be')
    d.line((32,2080,2208,2080),fill='#535858',width=2)
    d.text((32,2100),'BODY INSIDE    /    ROOT CANAL',font=font(24),fill='#b7c9c6')
    d.text((2208,2100),'Clinical and specimen photographs of separate cases   ·   Full source credits in SOURCES.md',font=font(21),fill='#c9c6bd',anchor='ra')
    out.mkdir(exist_ok=True,parents=True);board.save(out/f'compare_{tag}.png',compress_level=3)
if __name__=='__main__':
    folder,out,phase=sys.argv[1:4]
    for s in STUDIES:sheet(s,Path(folder),Path(out),phase)
