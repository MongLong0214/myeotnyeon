"""Overlay a labelled 50 px grid (and optional marks) on a sheet, to place landmarks by eye. usage: python grid.py <in> <out> [marks.json] [x0 y0 x1 y1]"""
import sys, json
from PIL import Image, ImageDraw
im = Image.open(sys.argv[1]).convert('RGB'); d = ImageDraw.Draw(im); W, H = im.size
for x in range(0, W, 50): d.line([(x, 0), (x, H)], fill=(255, 0, 0) if x % 100 == 0 else (255, 160, 160), width=1); d.text((x + 2, 2), str(x), fill=(200, 0, 0))
for y in range(0, H, 50): d.line([(0, y), (W, y)], fill=(0, 0, 255) if y % 100 == 0 else (160, 160, 255), width=1); d.text((2, y + 2), str(y), fill=(0, 0, 200))
if len(sys.argv) > 3 and sys.argv[3] != '-':
    m = json.load(open(sys.argv[3]))
    pts = lambda v: v if isinstance(v[0], (list, tuple)) else [v]
    for k in ['HP', 'SH', 'NB', 'nose', 'jaw']:
        for p in pts(m[k]): d.ellipse([p[0]-5, p[1]-5, p[0]+5, p[1]+5], fill=(0, 255, 0)); d.text((p[0]+6, p[1]), k, fill=(0, 120, 0))
    for p in m['tail']: d.ellipse([p[0]-4, p[1]-4, p[0]+4, p[1]+4], fill=(255, 0, 255))
    for k, L in m['legs'].items():
        q = [L['a'], L['j'], L['w'], L['f']]; d.line([tuple(p) for p in q], fill=(0, 200, 0) if k[0] == 'n' else (0, 120, 255), width=3); d.text(tuple(L['f']), k, fill=(0, 0, 0))
    for k, P in m['cut'].items(): d.line([tuple(p) for p in P + [P[0]]], fill=(255, 255, 0) if k[0] == 'n' else (0, 255, 255), width=2)
    for k, P in m.get('belly', {}).items(): d.line([tuple(p) for p in P], fill=(255, 128, 0), width=3)
if len(sys.argv) > 7:
    im = im.crop(tuple(int(v) for v in sys.argv[4:8]))
im.save(sys.argv[2])
