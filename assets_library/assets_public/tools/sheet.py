"""python -I sheet.py OUT.png a.png b.png ...: one row contact sheet with file names."""
import sys
from PIL import Image, ImageDraw
ims = [Image.open(p).convert('RGB') for p in sys.argv[2:]]; w, h = ims[0].size
S = Image.new('RGB', (w * len(ims), h + 24), 'black'); d = ImageDraw.Draw(S)
for i, (p, im) in enumerate(zip(sys.argv[2:], ims)): S.paste(im.resize((w, h)), (i * w, 24)); d.text((i * w + 6, 6), p.split('/')[-1], fill='white')
S.save(sys.argv[1])
