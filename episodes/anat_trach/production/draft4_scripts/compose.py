"""Composite the 30 fps plates with operative captions, tracked callouts and the capnogram inset.
python compose.py draft            -> ../trach_draft1.mp4, ../sheet_draft1.png, ../sheet_draft1_first_second.png
python compose.py draft --stills 0 27"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

EP = Path(__file__).resolve().parent.parent
WORK = EP.parents[1]
CACHE = EP / 'production/.cache'
sys.path.append(str(WORK / 'anat_kit/layout'))
from operative_captions import OperativeCaptions
sys.path.insert(0, str(Path(__file__).resolve().parent))
from finish import camera_finish

FONTS = WORK / 'branding/_src/public/fonts'
from operative_captions import S as SS, WHITE, AMBER, INK

class Captions(OperativeCaptions):
    """Kit style with callout text at 25 design px (50 px at 1080 x 1920)."""
    def callout(self, img, spec):
        x, y = spec['x'], spec['y']; label = spec['label']; side = spec['side']
        high = Image.new('RGBA', (540 * SS, 960 * SS)); d = ImageDraw.Draw(high)
        font = self.font(25); w = round(font.getlength(label) / SS) + 26
        left = 24 if side == 'left' else 516 - w
        inner = left + w if side == 'left' else left
        if abs(inner - x) < 32:
            left = 516 - w if side == 'left' else 24
            inner = left if side == 'left' else left + w
        ty = round(max(318, min(690, y - 64))); sign = 1 if x > inner else -1
        pts = [(inner, ty), (inner + 16 * sign, ty), (x, y)]
        for width, colour in [(3.8, (31, 24, 23, 204)), (1.7, (255, 244, 215, 255))]:
            d.line([(round(a * SS), round(b * SS)) for a, b in pts], fill=colour, width=round(SS * width), joint='curve')
        d.rounded_rectangle((left * SS, (ty - 21) * SS, (left + w) * SS, (ty + 21) * SS), radius=7 * SS, fill=(34, 28, 30, 236), outline=(248, 227, 193, 218), width=SS)
        d.text(((left + w / 2) * SS, ty * SS), label, font=font, anchor='mm', fill=WHITE)
        for r, col in [(5.2, INK), (3.5, AMBER), (1.1, INK)]:
            d.ellipse(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), fill=col)
        ov = high.resize(img.size, Image.Resampling.LANCZOS)
        op = spec.get('opacity', 1.)
        if op < 1: ov.putalpha(ov.getchannel('A').point(lambda a: round(a * op)))
        img.alpha_composite(ov)

STYLE = Captions(FONTS / 'Pretendard-Bold.otf', FONTS / 'BlackHanSans-Regular.ttf')
SPEC = json.loads((EP / 'episode.json').read_text())
FPS, N = 30, 630
TITLE = (['기관절개술 과정'], '기관절개술', None)   # one-line search-term title (CTO growth note, replaces the two-line hook)
CUES = [(0, *TITLE), (112, ['목으로 이어진', '새 숨길'], '새 숨길', None)]
STEP_STARTS = [180, 255, 315, 375, 425, 510, 565]
for start, beat in zip(STEP_STARTS, SPEC['beats'][1:8]):
    oc = beat['operative_caption']
    lines, word = (['기관에', '작은 창을 낸다'], '작은 창') if start == 425 else (oc['lines'], oc['keyword'])   # owner wording, draft 4
    CUES.append((start, lines, word, tuple(beat['stage'])))
CUES.append((606, *TITLE))
DISSOLVES = [(90, 112), (172, 182), (505, 515), (600, 612)]   # both sides rendered by anim.py; cross-faded here

def capnogram(f):
    if not 568 <= f < 600: return None
    op = min(1, (f - 568 + 1) / 8, (600 - f) / 8)
    S = 3; w, h = 236, 108
    im = Image.new('RGBA', (w * S, h * S)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=10 * S, fill=(24, 20, 22, 232), outline=(248, 227, 193, 190), width=S)
    font = ImageFont.truetype(str(FONTS / 'Pretendard-Bold.otf'), 24 * S)
    d.text((14 * S, 8 * S), '날숨 CO₂', font=font, fill='#FFF9ED')
    def wave(t):
        p = (t % 40) / 40
        if p < .08: return p / .08 * .9
        if p < .50: return .9 + .1 * (p - .08) / .42
        if p < .58: return 1 - (p - .50) / .08
        return 0
    head = 208 + (f - 568) * 4.2
    pts = []
    for x in range(0, int(min(head, 208)) * S + 1, 2):
        t = (x / S + max(0, head - 208)) / 4.2
        pts.append((14 * S + x, (96 - 46 * wave(t)) * S))
    if len(pts) > 1:
        d.line(pts, fill=(255, 202, 107, 255), width=round(2.2 * S), joint='curve')
        x, y = pts[-1]; d.ellipse((x - 3 * S, y - 3 * S, x + 3 * S, y + 3 * S), fill='#FFF9ED')
    im = im.resize((w, h), Image.Resampling.LANCZOS)
    im.putalpha(im.getchannel('A').point(lambda a: round(a * op)))
    return im

class Program:
    def __init__(self, variant):
        self.base = CACHE / {'draft': 'draft4', 'final': 'final'}[variant]
        self.alt = CACHE / {'draft': 'draft4_alt', 'final': 'final_alt'}[variant]
        self.scale = 2 if variant == 'final' else 1
        ap = self.base / 'anchors.json'; self.anchors = json.loads(ap.read_text()) if ap.exists() else {}

    def overlay(self, f):
        i = max(k for k, c in enumerate(CUES) if c[0] <= f)
        start, lines, word, stage = CUES[i]
        end = CUES[i + 1][0] if i + 1 < len(CUES) else N
        elapsed = 1. if i == 0 else (f - start) / FPS          # the title is already settled at frame 0
        remaining = 1. if i == len(CUES) - 1 else (end - f) / FPS  # and stays up across the loop
        a = self.anchors.get(str(f))
        if a and not (4 < a['x'] < 536 and 300 < a['y'] < 800): raise ValueError(('anchor outside the safe field', f, a))
        ov = STYLE.overlay(lines, word, elapsed, remaining, stage, a)
        cap = capnogram(f)
        if cap: ov.alpha_composite(cap, (26, 640))
        return ov

    def frame(self, f):
        plate = Image.open(self.base / f'{f:04d}.png').convert('RGB')
        if plate.size != (540 * self.scale, 960 * self.scale): plate = plate.resize((540 * self.scale, 960 * self.scale), Image.Resampling.LANCZOS)
        for a, b in DISSOLVES:
            if a <= f < b:
                other = Image.open(self.alt / f'{f:04d}.png').convert('RGB').resize(plate.size, Image.Resampling.LANCZOS)
                w = (f - a + 1) / (b - a + 1); plate = Image.blend(plate, other, w * w * (3 - 2 * w))
        plate = Image.fromarray(camera_finish(plate, seed=f))
        ov = self.overlay(f)
        if self.scale != 1: ov = ov.resize(plate.size, Image.Resampling.LANCZOS)
        plate.paste(ov, (0, 0), ov)
        return plate

def sheet(program, frames, cols, path, label=True):
    tiles = []
    font = ImageFont.truetype(str(FONTS / 'Pretendard-Bold.otf'), 16)
    for f in frames:
        im = program.frame(f).resize((270, 480), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(im); d.rectangle((0, 0, 62, 22), fill=(0, 0, 0)); d.text((4, 2), f'f{f}', font=font, fill='white')
        tiles.append(im)
    rows = math.ceil(len(tiles) / cols)
    out = Image.new('RGB', (270 * cols, 480 * rows))
    for k, im in enumerate(tiles): out.paste(im, (270 * (k % cols), 480 * (k // cols)))
    out.save(path)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('variant', choices=['draft', 'final']); ap.add_argument('--stills', type=int, nargs='+')
    args = ap.parse_args(); program = Program(args.variant)
    if args.stills:
        for f in args.stills: program.frame(f).save(CACHE / f'comp-{args.variant}-{f:04d}.png')
        sys.exit()
    name = 'trach_draft4' if args.variant == 'draft' else 'trach_final'
    w, h = 540 * program.scale, 960 * program.scale
    writing = CACHE / (name + '.writing.mp4')
    cmd = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-framerate', str(FPS), '-i', '-',
           '-i', str(CACHE / 'trach-audio.m4a'), '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
           '-c:a', 'copy', '-t', '21', '-movflags', '+faststart', '-metadata', 'title=Body Inside · 기관절개술 과정', str(writing)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for f in range(N): proc.stdin.write(program.frame(f).tobytes())
        finally: proc.stdin.close()
        if proc.wait(): raise RuntimeError('FFmpeg encoding failed')
    writing.replace(EP / (name + '.mp4'))
    tag = name.replace('trach_', '')
    sheet(program, [0, 30, 60, 89, 100, 111, 130, 160, 179, 190, 215, 240, 262, 285, 310, 330, 355, 380, 405, 432, 446, 456, 464, 474, 482, 492, 508, 512, 521, 528, 536, 548, 560, 575, 595, 606], 9, EP / f'sheet_{tag}.png')
    sheet(program, list(range(0, 180, 12)), 15, EP / f'sheet_{tag}_first_six_seconds.png')
    program.frame(30).save(EP / f'thumbnail_candidate_exterior_f30_{tag}.png'); program.frame(150).save(EP / f'thumbnail_candidate_section_f150_{tag}.png')
    print('wrote', EP / (name + '.mp4'))
