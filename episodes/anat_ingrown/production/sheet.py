"""Contact sheet of rendered plates: python sheet.py DIR OUT.png [cols] [width]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
d = Path(sys.argv[1]); cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6; w = int(sys.argv[4]) if len(sys.argv) > 4 else 270
fs = sorted(d.glob('[0-9]*.png')); h = w * 16 // 9
out = Image.new('RGB', (w * cols, h * ((len(fs) + cols - 1) // cols)))
for k, f in enumerate(fs):
    im = Image.open(f).convert('RGB').resize((w, h), Image.Resampling.LANCZOS); ImageDraw.Draw(im).text((4, 2), f.stem, fill='white')
    out.paste(im, (w * (k % cols), h * (k // cols)))
out.save(sys.argv[2])
