"""Publish the full-resolution finished look frames and matching real-photo comparisons."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw
from lookdev_sheets import STUDIES,LD,EP,sheet,font
from macro_finish import process

def publish(folder):
    dest=LD/'stills';dest.mkdir(exist_ok=True)
    for study in STUDIES:
        _,frame,*_=study
        with Image.open(folder/f'{frame:04}.png') as src:
            assert src.size==(1080,1920)
            process(src,frame).save(dest/f'{frame:04}.png',compress_level=5)
        sheet(study,dest,LD,'DRAFT 2')
    # Show all individual sheets in the report, including the additional working inserts.
    thumb=408;step_y=428;ncol=5;row_counts=(5,4,4);rows=len(row_counts)
    board=Image.new('RGB',(ncol*(thumb+14)+14,95+rows*step_y),'#16191a');d=ImageDraw.Draw(board)
    d.text((16,14),'Root canal   /   Photographic look development',font=font(37),fill='#eee9e1')
    d.text((17,59),'Clinical photographs at left    ·    Draft 2 at right    ·    Native render size 1080 × 1920',font=font(19),fill='#b7c9c6')
    for j,(tag,f,title,*_) in enumerate(STUDIES):
        with Image.open(LD/f'compare_{tag}.png') as src:
            tile=src.resize((thumb,round(src.height*thumb/src.width)),Image.Resampling.LANCZOS)
        row=0 if j<5 else 1 if j<9 else 2
        col=j-sum(row_counts[:row]);margin=(ncol-row_counts[row])*(thumb+14)//2
        x=14+margin+col*(thumb+14);y=94+row*step_y
        board.paste(tile,(x,y));d.text((x,y+tile.height+6),f'{f/30:05.2f} s    {title}',font=font(15),fill='#e2d4bf')
    board.save(LD/'compare_overview.png')
if __name__=='__main__':publish(Path(sys.argv[1]))
