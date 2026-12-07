"""Composite the plates of a plan with its captions and labels, and declare cuts and schedule beside the movie.

    COMPOSER_WORK=DIR COMPOSER_PLAN=PLAN.json python compose.py draft|final
"""
import argparse
import os
import json
import math
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths
from state import State
WORK = paths.SRC; CACHE = paths.CACHE; EP = paths.OUT
sys.path.insert(0, str(paths.KIT / 'layout'))   # the shared caption layer: banned text, 1.5 s holds, no repeated label
from operative_captions import OperativeCaptions
sys.path.insert(0, str(Path(__file__).resolve().parent))
from finish import camera_finish

FONTS = WORK / 'branding/_src/public/fonts'
from operative_captions import S as SS, WHITE, AMBER, INK, refuse_banned, refuse_schedule, caption_alpha, draw_outlined

LEAD, EDGE = 70, 36      # design px (540 wide): a label's distance from its point, and its least distance from the picture's sides

class Captions(OperativeCaptions):
    """Kit style with callout text at 25 design px (50 px at 1080 x 1920)."""
    def callout(self, img, spec):
        x, y = spec['x'], spec['y']; label = spec['label']; side = spec['side']
        high = Image.new('RGBA', (540 * SS, 960 * SS)); d = ImageDraw.Draw(high)
        font = self.font(31); w = round(font.getlength(label) / SS) + 30      # 31 design px: the first part-set drafts' labels were too small to read on a phone (coordinator, 29 Nov)
        # The box sits beside its point, not at the edge of the picture: within LEAD of it and at least EDGE from either side (owner's draft, 29 Nov: a label hugging the left edge).
        left = max(EDGE, min(x - LEAD - w, 540 - EDGE - w)) if side == 'left' else min(540 - EDGE - w, max(x + LEAD, EDGE))
        if not EDGE <= left <= 540 - EDGE - w: raise ValueError(('label box outside the safe area', label, left, w))
        inner = left + w if side == 'left' else left
        if abs(inner - x) < 32: raise ValueError(('label box too close to its point; it must not jump sides', label, x))   # owner, 29 Nov: a label that jumps reads as a second label
        ty = round(max(318, min(690, y - 64))); sign = 1 if x > inner else -1
        pts = [(inner, ty), (inner + 16 * sign, ty), (x, y)]
        for width, colour in [(3.8, (31, 24, 23, 204)), (1.7, (255, 244, 215, 255))]:
            d.line([(round(a * SS), round(b * SS)) for a, b in pts], fill=colour, width=round(SS * width), joint='curve')
        d.rounded_rectangle((left * SS, (ty - 25) * SS, (left + w) * SS, (ty + 25) * SS), radius=8 * SS, fill=(34, 28, 30, 236), outline=(248, 227, 193, 218), width=SS)
        d.text(((left + w / 2) * SS, ty * SS), label, font=font, anchor='mm', fill=WHITE)
        for r, col in [(5.2, INK), (3.5, AMBER), (1.1, INK)]:
            d.ellipse(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), fill=col)
        ov = high.resize(img.size, Image.Resampling.LANCZOS)
        op = spec.get('opacity', 1.)
        if op < 1: ov.putalpha(ov.getchannel('A').point(lambda a: round(a * op)))
        img.alpha_composite(ov)

STYLE = Captions(FONTS / 'Pretendard-Bold.otf', FONTS / 'BlackHanSans-Regular.ttf', outline_px=3.0)      # keep the full two-pixel edge dark after resampling/encoding over bright steel
FPS = 30
TS = 1.0
TPS = FPS * TS
ST = State()
N = ST.N          # output: the plan's duration_s (30.000 s, 900 frames, unless it says more); the action is authored on the output clock
CUES = ST.cues
DISSOLVES = ST.dissolves   # the last one returns to the opening view, so the film loops without a cut
SUBS = {}   # no scope line in the picture (owner, 29 Nov)
SAFE = (16, 180, 1064, 1500)   # kit safe area at 1080 x 1920
BOXES = {}
CAPTION_BOXES = {}
try:      # a set whose pictures are pale under the captions (a cortex close-up, bright steel) asks for a dark gradient behind them: look.caption_scrim = its strength at the top edge
    import parts as _P
    SCRIM = float((((_P.record(json.loads(paths.PLAN.read_text())).get('need') or {}).get('view') or {}).get('look') or {}).get('caption_scrim') or 0.)
except Exception: SCRIM = 0.
_SCRIMS = {}


def scrim(plate):
    """The plate with its top darkened under the captions: SCRIM over the caption band, nothing from 44 % of the height down. The same on every frame, so it never flickers."""
    if not SCRIM: return plate
    w, h = plate.size
    if (w, h) not in _SCRIMS:
        import numpy as np
        y = np.clip((np.arange(h) / h - .24) / .20, 0., 1.); a = (1. - y * y * (3. - 2. * y)) * SCRIM      # full over the caption band (the top 24 %), eased to nothing by 44 %
        _SCRIMS[(w, h)] = Image.fromarray(np.repeat((a * 255).round().astype('uint8')[:, None], w, 1), 'L')
    return Image.composite(Image.new('RGB', (w, h), (10, 6, 6)), plate, _SCRIMS[(w, h)])


GRADE = dict(gain=1.0, gamma=1.10, contrast=0.05, sat=.95, sharp=.75)   # tone and sharpening of the finish; grade.json holds the values measured for the master
if (Path(__file__).with_name('grade.json')).exists(): GRADE.update(json.loads(Path(__file__).with_name('grade.json').read_text()))
if (CACHE / 'grade.json').exists(): GRADE.update(json.loads((CACHE / 'grade.json').read_text()))   # this film's own tone, measured by probe.py on sample plates

OPEN_LIFT = 1.0   # exposure lift of the opening second (1 = none); eases back to the film's level over frames 30-54

def grade(im, f=None):
    import numpy as np
    a = np.asarray(im, dtype=np.float32) / 255.
    if f is not None and (f < 54 or f >= N - 24) and OPEN_LIFT != 1.0:
        u = min(1., max(0., (f - 30) / 24.)) if f < 54 else min(1., max(0., (N - 6 - f) / 18.))   # the lift returns with the opening shot at the end
        g = 1 + (OPEN_LIFT - 1) * (1 - u * u * (3 - 2 * u))
        a = g * a / (1 + (g - 1) * a)          # lifts shadows and mid-tones, leaves the highlights unclipped
    a = np.clip(a * GRADE['gain'], 0, 1) ** GRADE['gamma']
    c = GRADE['contrast']; a = a + c * (a * a * (3 - 2 * a) - a)
    g = a.mean(-1, keepdims=True); a = np.clip(g + (a - g) * GRADE['sat'], 0, 1)
    return Image.fromarray(np.uint8(a * 255 + .5))

def capnogram(F, scale=1):
    return None

class Program:
    def __init__(self, variant):
        plates = os.environ.get('COMPOSER_PLATES', 'final')   # a rehearsal of the master steps can point at the draft plates
        self.base = CACHE / {'draft': 'draft', 'final': plates}[variant]
        self.alt = CACHE / {'draft': 'draft_alt', 'final': plates + '_alt'}[variant]
        self.scale = 2 if variant == 'final' else 1
        # Labels come from shots.py alone: one unbroken run each, inside the safe field for the whole run, 5 frames of fade at each end.
        self.anchors = {}
        for a, b, label, point, side in ST.callouts:
            for f in range(a, b + 1):
                x, y = ST.project(point, f)
                if str(f) in self.anchors: raise ValueError(('two labels on one frame', f, label))
                self.anchors[str(f)] = dict(label=label, side=side, x=round(x, 2), y=round(y, 2), opacity=round(min(1., (f - a + 1) / 5., (b - f + 1) / 5.), 2))
        self.schedule = refuse_schedule(self.rows(), FPS)

    def rows(self):
        """Per frame: caption text, its opacity, label text, its opacity (what operative_captions.schedule reads)."""
        out = []
        for f in range(N):
            i = max(n for n, c in enumerate(CUES) if c[0] <= f)
            end = CUES[i + 1][0] if i + 1 < len(CUES) else N
            start = CUES[i][0]
            if hasattr(ST, 'caption_spans'): start, end = ST.caption_spans[i]
            settled = i == 0 or (i == len(CUES) - 1 and start >= ST.loop[1])
            alpha = caption_alpha(1. if settled else (f - start) / FPS, 1. if i == len(CUES) - 1 else (end - f) / FPS) if start <= f < end else 0.
            mark = self.anchors.get(str(f))
            out.append(('|'.join(CUES[i][1]) if start <= f < end else None, alpha, mark['label'] if mark else None, mark['opacity'] if mark else 0.))
        return out

    def overlay(self, f):
        """Caption layer drawn at the output resolution (the kit composes at 540 x 960; here every piece is placed at scale)."""
        k = self.scale; W, H = 540 * k, 960 * k
        F = f; f = F * TS
        i = max(n for n, c in enumerate(CUES) if c[0] <= f + 1e-6)
        start, lines, word, stage = CUES[i]
        end = CUES[i + 1][0] if i + 1 < len(CUES) else N
        if hasattr(ST, 'caption_spans'): start, end = ST.caption_spans[i]
        if not start <= f < end:
            img = Image.new('RGBA', (W, H)); BOXES[F] = []
            a = self.anchors.get(str(F))
            if a: STYLE.callout(img, a)
            return img
        settled = i == 0 or (i == len(CUES) - 1 and start >= ST.loop[1])
        elapsed = 1. if settled else (f - start) / TPS        # the opening caption is identical on both sides of the loop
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
            refuse_banned(sub)   # the small line is drawn here, not by the kit renderer, so it is checked here
            font = ImageFont.truetype(str(FONTS / 'Pretendard-Bold.otf'), 25 * SS)
            sw = round(font.getlength(sub)) + 16 * SS; sh = 36 * SS
            lay = Image.new('RGBA', (sw, sh))
            draw_outlined(lay, [((sw // 2, sh // 2), sub, WHITE, font, 'mm')], round(1.5 * SS))   # own outline: FreeType's stroker drops it from some BlackHanSans syllables
            lay = lay.resize((round(sw / SS * k), round(sh / SS * k)), Image.Resampling.LANCZOS)
            lay.putalpha(lay.getchannel('A').point(lambda a: round(a * fade)))
            sy = ty + h + 2 * k
            img.alpha_composite(lay, ((W - lay.width) // 2, sy)); boxes.append(((W - lay.width) // 2, sy, (W + lay.width) // 2, sy + lay.height))
        CAPTION_BOXES[F] = [[round(v * 2 / k) for v in b] for b in boxes]
        a = self.anchors.get(str(F))
        if a:
            if not (4 < a['x'] < 536 and 300 < a['y'] < 800): raise ValueError(('anchor outside the safe field', F, a))
            STYLE.callout(img, a)
            self.callouts = getattr(self, 'callouts', 0) + 1
        cap = capnogram(F, k)
        if cap:
            img.alpha_composite(cap, (26 * k, 640 * k)); boxes.append((26 * k, 640 * k, 26 * k + cap.width, 640 * k + cap.height))
        BOXES[F] = [[round(v * 2 / k) for v in b] for b in boxes]
        return img

    def plate(self, folder, f):
        for g in range(f, max(f - 6, -1), -1):   # drafts may be rendered on every second or third frame
            p = folder / f'{g:04d}.png'
            if p.exists(): return Image.open(p).convert('RGB')
        raise FileNotFoundError((folder, f))

    def frame(self, f):
        plate = self.plate(self.base, f)
        if plate.size != (540 * self.scale, 960 * self.scale): plate = plate.resize((540 * self.scale, 960 * self.scale), Image.Resampling.LANCZOS)
        t = f * TS
        for a, b in DISSOLVES:
            if a <= t < b:
                other = self.plate(self.alt, f).resize(plate.size, Image.Resampling.LANCZOS)
                w = (t - a + .5) / (b - a); ease = w * w * (3 - 2 * w)
                if (a, b) in getattr(ST, 'wipes', []):
                    mask = Image.new('L', plate.size)
                    edge = round(plate.width * ease)
                    if edge: ImageDraw.Draw(mask).rectangle((0, 0, edge - 1, plate.height), fill=255)
                    plate = Image.composite(other, plate, mask)
                else: plate = Image.blend(plate, other, ease)
        plate = Image.fromarray(camera_finish(grade(plate, f), seed=f, sharp=GRADE['sharp']))
        plate = scrim(plate)
        ov = self.overlay(f)
        plate.paste(ov, (0, 0), ov)
        return plate

def sheet(program, frames, cols, path, label=True):
    tiles = []
    font = ImageFont.truetype(str(FONTS / 'Pretendard-Bold.otf'), 16)
    for f in frames:
        f = min(N - 1, round(f / TS))
        im = program.frame(f).resize((270, 480), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(im); d.rectangle((0, 0, 62, 22), fill=(0, 0, 0)); d.text((4, 2), f'f{f}', font=font, fill='white')
        tiles.append(im)
    rows = math.ceil(len(tiles) / cols)
    out = Image.new('RGB', (270 * cols, 480 * rows))
    for k, im in enumerate(tiles): out.paste(im, (270 * (k % cols), 480 * (k // cols)))
    out.save(path)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('variant', choices=['draft', 'final']); ap.add_argument('--stills', type=int, nargs='+'); ap.add_argument('--tag', default='1')
    args = ap.parse_args(); program = Program(args.variant)
    if args.stills:
        for f in args.stills: program.frame(f).save(CACHE / f'comp-{args.variant}-{f:04d}.png')
        sys.exit()
    name = 'draft' if args.variant == 'draft' else 'master'
    w, h = 540 * program.scale, 960 * program.scale
    writing = CACHE / (name + '.writing.mp4')
    cmd = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-framerate', str(FPS), '-i', '-',
           '-i', str(CACHE / 'audio.m4a'), '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15' if args.variant == 'final' else '17', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
           '-c:a', 'copy', '-t', f'{N / FPS:g}', '-movflags', '+faststart', '-metadata', 'title=Body Inside · ' + ST.plan.get('title', ST.plan.get('topic', '')), str(writing)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for f in range(N): proc.stdin.write(program.frame(f).tobytes())
        finally: proc.stdin.close()
        if proc.wait(): raise RuntimeError('FFmpeg encoding failed')
    writing.replace(EP / (name + '.mp4'))
    tag = name
    import hashlib
    movie = EP / (name + '.mp4')
    caption_edges = sorted({f for span in getattr(ST, 'caption_spans', []) for f in span if 0 < f < N}) or [c[0] for c in CUES[1:]]
    wipes = getattr(ST, 'wipes', [])
    # Every frame along an opaque wipe intentionally replaces a moving strip of
    # the image: the authored edit interval is declared, not post-hoc detected frames.
    # make.py still checks every raw plate for black blocks before composition.
    # A caption appearing or leaving exempts only its own text boxes; anatomy is checked on every frame.
    wipe_frames = sorted({f for a, b in wipes for f in range(a, b)})
    (EP / (name + '.cuts.json')).write_text(json.dumps(dict(sha256=hashlib.sha256(movie.read_bytes()).hexdigest(), frames=wipe_frames,
        caption_changes=[dict(frame=f, boxes=CAPTION_BOXES.get(f - 1, []) + CAPTION_BOXES.get(f, [])) for f in caption_edges], width=1080, height=1920, schedule=program.schedule, wipes=wipes,
        note='frames: the declared opaque wipes. caption_changes: caption appearances and disappearances, which exempt only the recorded caption text boxes. Continuous shot transitions: ' + ', '.join(f'{a}-{b}' for a, b in DISSOLVES)), ensure_ascii=False, indent=1))
    full = sorted(set([0, 20, 45, 70, N - 1] + [c[0] + k for c in CUES for k in (2, 30, 60, 90) if c[0] + k < N - 1]))
    full = full[:60] if N <= 900 else [full[round(i * (len(full) - 1) / 59)] for i in range(60)] if len(full) > 60 else full      # a longer film's contact sheet keeps its whole length, thinned to 60 tiles
    if args.variant == 'final':
        sheet(program, full, 10, EP / f'sheet_{tag}_full.png')
        sheet(program, [c[0] + 40 for c in CUES[:8]], 8, EP / f'sheet_{tag}.png')
        for f in range(N):
            if f not in BOXES: program.overlay(f)
        (EP / f'caption_boxes_{tag}.json').write_text(json.dumps(BOXES))
        program.frame(300).save(EP / 'thumbnail.jpg', quality=93, subsampling=0)
    else:
        sheet(program, full, 10, EP / f'sheet_{tag}.png')
        sheet(program, list(range(0, 90, 6)), 15, EP / f'sheet_{tag}_first_three_seconds.png')
    print('wrote', EP / (name + '.mp4'))
