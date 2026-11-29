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
FPS, N = 30, 900          # output: 30.000 s
TS = 630 / N               # the action is authored on a 630-tick clock; output frame F shows tick F * TS
TPS = FPS * TS            # ticks per second
TITLE = (['기관절개술 과정'], '기관절개술', None)   # one-line search-term title (CTO growth note, replaces the two-line hook)
CUES = [(0, *TITLE), (112, ['목으로 이어진', '새 숨길'], '새 숨길', None)]
STEP_STARTS = [180, 255, 315, 375, 420, 510, 565]
for start, beat in zip(STEP_STARTS, SPEC['beats'][1:8]):
    oc = beat['operative_caption']
    lines, word = (['기관에', '작은 창을 낸다'], '작은 창') if start == 420 else (oc['lines'], oc['keyword'])   # owner wording, draft 4
    CUES.append((start, lines, word, tuple(beat['stage'])))
CUES.append((606, *TITLE))
DISSOLVES = [(90, 112), (172, 182), (505, 515), (600, 612)]
SCOPE = '성인 개방 기관절개술 · 한 사례'
# Small line under each caption: the scope of the film, and a named time compression after every compressed cut.
SUBS = {0: SCOPE, 112: SCOPE, 180: '수술 과정 · 시간 압축', 255: '시간 압축', 315: '시간 압축', 375: '시간 압축', 420: '시간 압축', 510: '시간 압축', 565: '시간 압축', 606: SCOPE}
SAFE = (16, 180, 1064, 1500)   # kit safe area at 1080 x 1920
BOXES = {}   # both sides rendered by anim.py; cross-faded here

def capnogram(F, scale=1):
    f = F * TS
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
    im = im.resize((w * scale, h * scale), Image.Resampling.LANCZOS)
    im.putalpha(im.getchannel('A').point(lambda a: round(a * op)))
    return im

class Program:
    def __init__(self, variant):
        self.base = CACHE / {'draft': 'draft5', 'final': 'final'}[variant]
        self.alt = CACHE / {'draft': 'draft5_alt', 'final': 'final_alt'}[variant]
        self.scale = 2 if variant == 'final' else 1
        ap = self.base / 'anchors.json'; self.anchors = json.loads(ap.read_text()) if ap.exists() else {}

    def overlay(self, f):
        """Caption layer drawn at the output resolution (the kit composes at 540 x 960; here every piece is placed at scale)."""
        k = self.scale; W, H = 540 * k, 960 * k
        F = f; f = F * TS
        i = max(n for n, c in enumerate(CUES) if c[0] <= f + 1e-6)
        start, lines, word, stage = CUES[i]
        end = CUES[i + 1][0] if i + 1 < len(CUES) else 630
        elapsed = 1. if i == 0 else (f - start) / TPS          # the title is already settled at frame 0
        remaining = 1. if i == len(CUES) - 1 else (end - f) / TPS  # and stays up across the loop
        img = Image.new('RGBA', (W, H)); boxes = []
        title = STYLE.title(tuple(lines), word)
        q = min(1, max(0, elapsed / .17)); ease = 1 - (1 - q) ** 3
        zoom = .93 + .07 * ease + .012 * math.sin(math.pi * q); out = min(1, max(0, remaining / .105))
        fade = (.48 + .52 * ease) * (.44 + .56 * out)
        w, h = round(title.width * zoom / SS * k), round(title.height * zoom / SS * k)
        tile = title.resize((w, h), Image.Resampling.LANCZOS)
        tile.putalpha(tile.getchannel('A').point(lambda a: round(a * fade)))
        ty = ((150 if stage else 146) + round(5 * (1 - ease))) * k
        img.alpha_composite(tile, ((W - w) // 2, ty)); boxes.append(((W - w) // 2, ty, (W + w) // 2, ty + h))
        if stage:
            n_, total, name = stage; font = STYLE.font(18)
            pw = round(92 * SS + font.getlength(name)); ph = 35 * SS
            pill = Image.new('RGBA', (pw, ph)); d = ImageDraw.Draw(pill)
            d.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=ph / 2, fill=(30, 24, 26, 226), outline=(255, 243, 217, 155), width=SS)
            d.rounded_rectangle((3 * SS, 3 * SS, 40 * SS, 32 * SS), radius=12 * SS, fill=AMBER)
            d.text((21 * SS, 17 * SS), f'{n_:02d}', font=STYLE.font(21), fill=INK, anchor='mm')
            d.text((45 * SS, 17 * SS), f'/ {total:02d}', font=STYLE.font(14), fill='#EEE2D2', anchor='lm')
            d.line((76 * SS, 10 * SS, 76 * SS, 25 * SS), fill=(255, 255, 255, 90), width=SS)
            d.text((82 * SS, 17 * SS), name, font=font, fill=WHITE, anchor='lm')
            pill = pill.resize((round(pw / SS) * k, 35 * k), Image.Resampling.LANCZOS)
            img.alpha_composite(pill, ((W - pill.width) // 2, 108 * k)); boxes.append(((W - pill.width) // 2, 108 * k, (W + pill.width) // 2, 143 * k))
        sub = SUBS.get(start)
        if sub:
            font = ImageFont.truetype(str(FONTS / 'Pretendard-Bold.otf'), 25 * SS)
            sw = round(font.getlength(sub)) + 16 * SS; sh = 36 * SS
            lay = Image.new('RGBA', (sw, sh)); d = ImageDraw.Draw(lay)
            d.text((sw // 2, sh // 2), sub, font=font, fill='#FFF9ED', anchor='mm', stroke_width=round(1.5 * SS), stroke_fill=INK)
            lay = lay.resize((round(sw / SS * k), round(sh / SS * k)), Image.Resampling.LANCZOS)
            lay.putalpha(lay.getchannel('A').point(lambda a: round(a * fade)))
            sy = ty + h + 2 * k
            img.alpha_composite(lay, ((W - lay.width) // 2, sy)); boxes.append(((W - lay.width) // 2, sy, (W + lay.width) // 2, sy + lay.height))
        a = self.anchors.get(str(F))
        if a:
            if not (4 < a['x'] < 536 and 300 < a['y'] < 800): raise ValueError(('anchor outside the safe field', F, a))
            STYLE.callout(img, a)
        cap = capnogram(F, k)
        if cap:
            img.alpha_composite(cap, (26 * k, 640 * k)); boxes.append((26 * k, 640 * k, 26 * k + cap.width, 640 * k + cap.height))
        BOXES[F] = [[round(v * 2 / k) for v in b] for b in boxes]
        return img

    def frame(self, f):
        plate = Image.open(self.base / f'{f:04d}.png').convert('RGB')
        if plate.size != (540 * self.scale, 960 * self.scale): plate = plate.resize((540 * self.scale, 960 * self.scale), Image.Resampling.LANCZOS)
        t = f * TS
        for a, b in DISSOLVES:
            if a <= t < b:
                other = Image.open(self.alt / f'{f:04d}.png').convert('RGB').resize(plate.size, Image.Resampling.LANCZOS)
                w = (t - a + .5) / (b - a); plate = Image.blend(plate, other, w * w * (3 - 2 * w))
        plate = Image.fromarray(camera_finish(plate, seed=f))
        ov = self.overlay(f)
        plate.paste(ov, (0, 0), ov)
        return plate

def sheet(program, frames, cols, path, label=True):
    tiles = []
    font = ImageFont.truetype(str(FONTS / 'Pretendard-Bold.otf'), 16)
    for f in frames:   # given on the 630-tick clock
        f = min(N - 1, round(f / TS))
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
    name = 'trach_draft5' if args.variant == 'draft' else 'trach_master_v2'
    w, h = 540 * program.scale, 960 * program.scale
    writing = CACHE / (name + '.writing.mp4')
    cmd = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-framerate', str(FPS), '-i', '-',
           '-i', str(CACHE / 'trach-audio.m4a'), '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15' if args.variant == 'final' else '17', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
           '-c:a', 'copy', '-t', '30', '-movflags', '+faststart', '-metadata', 'title=Body Inside · 기관절개술 과정', str(writing)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for f in range(N): proc.stdin.write(program.frame(f).tobytes())
        finally: proc.stdin.close()
        if proc.wait(): raise RuntimeError('FFmpeg encoding failed')
    writing.replace(EP / (name + '.mp4'))
    tag = name.replace('trach_', '')
    full = [0, 30, 60, 89, 100, 111, 130, 160, 179, 190, 215, 240, 262, 285, 310, 330, 355, 380, 405, 428, 438, 446, 452, 462, 474, 486, 494, 508, 512, 521, 528, 536, 548, 560, 575, 595, 606, 620]
    if args.variant == 'final':
        sheet(program, full, 10, EP / 'sheet_master_v2_full.png')
        sheet(program, [0, 150, 232, 300, 404, 470, 500, 545, 590], 9, EP / 'sheet_master_v2.png')
        for f in range(N):
            if f not in BOXES: program.overlay(f)
        (EP / 'production/caption_boxes_master_v2.json').write_text(json.dumps(BOXES))
        program.frame(round(150 / TS)).save(EP / 'thumbnail.jpg', quality=93, subsampling=0)
    else:
        sheet(program, full, 10, EP / f'sheet_{tag}.png')
        sheet(program, list(range(0, 180, 12)), 15, EP / f'sheet_{tag}_first_six_seconds.png')
    print('wrote', EP / (name + '.mp4'))
