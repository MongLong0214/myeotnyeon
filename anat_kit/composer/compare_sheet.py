"""Two rows of the same frames, side by side for the eye: the approved master on top, the composer's draft below.

    python compare_sheet.py MASTER.mp4 PLATES_DIR OUT.png [--frames 0 130 ...] [--width 270]

PLATES_DIR holds NNNN.png (raw plates or composed frames). The master's frames are read from the movie with ffmpeg and
scaled to the same width, so resolution does not decide the comparison.
"""
import argparse, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw

FRAMES = (0, 130, 222, 345, 478, 606, 712, 850)
ap = argparse.ArgumentParser(); ap.add_argument('master'); ap.add_argument('plates'); ap.add_argument('out')
ap.add_argument('--frames', type=int, nargs='*', default=FRAMES); ap.add_argument('--width', type=int, default=270)
a = ap.parse_args(); w = a.width; h = w * 16 // 9
sheet = Image.new('RGB', (w * len(a.frames), h * 2 + 18), (24, 24, 24)); d = ImageDraw.Draw(sheet)
with tempfile.TemporaryDirectory() as t:
    for k, f in enumerate(a.frames):
        png = Path(t) / f'{f}.png'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.master, '-vf', f'select=eq(n\\,{f}),scale={w}:{h}', '-vframes', '1', str(png)], check=True)
        sheet.paste(Image.open(png).convert('RGB'), (w * k, 0))
        mine = Path(a.plates) / f'{f:04d}.png'
        if mine.exists(): sheet.paste(Image.open(mine).convert('RGB').resize((w, h), Image.Resampling.LANCZOS), (w * k, h + 18))
        d.text((w * k + 4, 2), f'master f{f}', fill='white'); d.text((w * k + 4, h + 20), f'draft f{f}', fill='white')
sheet.save(a.out)
