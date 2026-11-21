"""2D label layer drawn ABOVE the finished 3D band frames (nothing can occlude it). usage: python -I labels2d.py EPISODE_DIR RAW_DIR OUT_DIR
episode.json "labels": [{"id","kind","text","sub","anchor","f0","f1","kg","dx","dy"}]
kinds: load    amber arrow from the anchor straight down, length ~ kg, pill "text" (+ small "sub") left of the arrow tail
       callout dark pill at (dx,dy) px offset from the anchor with a thin leader line to the anchor and a dot on it
       note    small pill at a fixed band position (dx,dy in band px from the top-left): source / disclaimer lines
Scale in over 14 frames, out over 14 (no pops). Frames may be half resolution."""
import sys, os, json, shutil
from PIL import Image, ImageDraw, ImageFont
E, raw, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
ep = json.load(open(E + '/episode.json')); L = ep.get('labels', []); pos = {int(k): v for k, v in json.load(open(E + '/label_pos.json')).items()} if os.path.exists(E + '/label_pos.json') else {}
FONT = '/Users/isaac/projects/verdict-kr/work/branding/_src/public/fonts/Pretendard-Bold.otf'; AMBER = (255, 184, 28, 255)
def sstep(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def scale_at(l, f):
    r = l.get('ramp', 20 if l['kind'] == 'load' else 14)
    return sstep((f - l['f0']) / r) * (1 - sstep((f - (l['f1'] - r)) / r))
def pill(txt, sub, size, S):
    f1 = ImageFont.truetype(FONT, int(size * S)); f2 = ImageFont.truetype(FONT, int(size * 0.55 * S)); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
    w1 = d0.textlength(txt, font=f1); w2 = d0.textlength(sub, font=f2) if sub else 0; w = int(max(w1, w2) + 44 * S); h = int((size * 1.45 + (size * 0.7 if sub else 0)) * S)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 4, fill=(6, 6, 8, 235), outline=(255, 255, 255, 60), width=max(1, int(2 * S)))
    if sub:
        d.text((w / 2, h * 0.30), sub, font=f2, fill=(200, 200, 205, 255), anchor='mm'); d.text((w / 2, h * 0.68), txt, font=f1, fill=(255, 255, 255, 255), anchor='mm')
    else: d.text((w / 2, h / 2), txt, font=f1, fill=(255, 255, 255, 255), anchor='mm')
    return im
def put(pl, layer, cx, cy, k):
    if k < 0.02: return
    w, h = layer.size; layer = layer.resize((max(1, int(w * k)), max(1, int(h * k))), Image.LANCZOS); im.alpha_composite(layer, (int(cx - layer.size[0] / 2), int(cy - layer.size[1] / 2)))
for fn in sorted(os.listdir(raw)):
    if not fn.endswith('.png'): continue
    f = int(fn[2:6]); act = [l for l in L if l['f0'] <= f <= l['f1']]; dst = os.path.join(out, fn)
    if not act: shutil.copyfile(os.path.join(raw, fn), dst); continue
    im = Image.open(os.path.join(raw, fn)).convert('RGBA'); W, H = im.size; S = W / 1080; sc_ = lambda v: v * S
    base = im.copy(); pl = Image.new('RGBA', im.size, (0, 0, 0, 0)); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)   # lines/arrows go on an overlay that is alpha-composited (drawing straight onto the RGBA band punched translucent holes)
    cos_ = [l for l in act if l['kind'] == 'callout']
    if len(cos_) > 1:
        for l in cos_:
            xs = sorted(pos[f][c['anchor']][0] for c in cos_); ys = sorted(pos[f][c['anchor']][1] for c in cos_)
            l['dx'] = -260 if pos[f][l['anchor']][0] <= xs[0] else 260; l['dy'] = -150 if pos[f][l['anchor']][1] <= ys[0] else 150
    for l in act:
        k = scale_at(l, f); kind = l['kind']; size = l.get('size', 54)
        if kind == 'inset':   # picture-in-picture close-up of the contact: circular magnified crop of the same frame around the anchor, amber ring, leader line
            ax_, ay_ = ax, ay; hr = sc_(l.get('src_half', 70)); z = l.get('zoom', 2.6); R_ = int(hr * z); cx_, cy_ = sc_(l['dx']), sc_(l['dy'])
            crop = base.crop((int(ax_ - hr), int(ay_ - hr), int(ax_ + hr), int(ay_ + hr))).resize((2 * R_, 2 * R_), Image.LANCZOS)
            mk = Image.new('L', (2 * R_, 2 * R_), 0); ImageDraw.Draw(mk).ellipse([0, 0, 2 * R_ - 1, 2 * R_ - 1], fill=255); ring = Image.new('RGBA', (2 * R_, 2 * R_), (0, 0, 0, 0))
            bg_ = Image.new('RGBA', (2 * R_, 2 * R_), (14, 14, 16, 255)); bg_.alpha_composite(crop); ImageDraw.Draw(ring).ellipse([0, 0, 2 * R_ - 1, 2 * R_ - 1], outline=AMBER, width=max(3, int(sc_(6))))
            bg_.alpha_composite(ring); bg_.putalpha(mk); lay = bg_.resize((max(1, int(2 * R_ * k)), max(1, int(2 * R_ * k))), Image.LANCZOS)
            dr.line([(ax_, ay_), (cx_, cy_)], fill=(255, 255, 255, int(200 * k)), width=max(1, int(sc_(3)))); pl.alpha_composite(lay, (int(cx_ - lay.size[0] / 2), int(cy_ - lay.size[1] / 2)))
            put(pl, pill(l['text'], None, l.get('size', 44), S), cx_, cy_ + R_ * k + sc_(34), k); continue
        if kind == 'legend':   # colour legend box, lower-left: dot + term per item, colours match the scene (l['items'] = [{'color': [r,g,b], 'text': ...}])
            f1 = ImageFont.truetype(FONT, int(l.get('size', 40) * S)); rh = int(l.get('size', 40) * 1.5 * S); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
            wmax = max(d0.textlength(it['text'], font=f1) for it in l['items']); bw = int(wmax + 90 * S); bh = int(rh * len(l['items']) + 24 * S)
            bx = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); bd = ImageDraw.Draw(bx); bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(16 * S), fill=(20, 20, 22, 170))   # one small flat panel
            for i, it in enumerate(l['items']):
                cy = 12 * S + rh * (i + 0.5); bd.ellipse([22 * S, cy - 13 * S, 48 * S, cy + 13 * S], fill=tuple(it['color']) + (255,)); bd.text((64 * S, cy), it['text'], font=f1, fill=(255, 255, 255, 255), anchor='lm')
            lay = bx.resize((max(1, int(bw * k)), max(1, int(bh * k))), Image.LANCZOS); pl.alpha_composite(lay, (int(sc_(l['dx'])), int(sc_(l['dy']) - lay.size[1] / 2 * 0 + (bh - lay.size[1]) / 2 - bh / 2)))
            continue
        if kind == 'note':
            put(pl, pill(l['text'], l.get('sub'), l.get('size', 30), S), sc_(l['dx']) + 0, sc_(l['dy']), k); continue
        ax, ay = pos[f][l['anchor']][0] * W, pos[f][l['anchor']][1] * H
        if kind == 'load':   # arrow from the skull centre of mass to the C7 anchor (the load path), thickness ~ kg; pill beside it
            import math as _m
            x1, y1 = pos[f][l['anchor2']][0] * W, pos[f][l['anchor2']][1] * H; w = sc_(6 + l['kg'] * 1.1) * k; dx_, dy_ = x1 - ax, y1 - ay; ln_ = max(1.0, _m.hypot(dx_, dy_)); ux, uy = dx_ / ln_, dy_ / ln_; nx, ny = -uy, ux
            ex, ey = ax + dx_ * k, ay + dy_ * k; bx, by = ex - ux * w * 1.8, ey - uy * w * 1.8
            dr.polygon([(ax + nx * w / 2, ay + ny * w / 2), (ax - nx * w / 2, ay - ny * w / 2), (bx - nx * w / 2, by - ny * w / 2), (bx + nx * w / 2, by + ny * w / 2)], fill=AMBER)
            dr.polygon([(bx + nx * w * 1.6, by + ny * w * 1.6), (bx - nx * w * 1.6, by - ny * w * 1.6), (ex, ey)], fill=AMBER)
            put(pl, pill(l['text'], l.get('sub'), size, S), min(ax, x1) - sc_(175), (ay + y1) / 2, k)
        elif kind == 'plumb':   # ear-to-shoulder vertical guide: line down from the ear, dots on ear and acromion, offset bar
            ex, ey = ax, ay; sx, sy = pos[f][l['anchor2']][0] * W, pos[f][l['anchor2']][1] * H; w = max(2, int(sc_(5)))
            dr.line([(ex, ey), (ex, sy)], fill=(255, 255, 255, int(235 * k)), width=w); r = sc_(11) * k
            for cx, cy in ((ex, ey), (sx, sy)): dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=AMBER)
            sx = ex   # one straight vertical: the shoulder dot sits on the line (the head slide aligns the ear over the acromion)
            put(pl, pill(l['text'], l.get('sub'), size, S), (ex + sx) / 2 + sc_(230), (ey + sy) / 2, k)
            put(pl, pill('귀', None, 46, S), ex - sc_(80), ey, k); put(pl, pill('어깨', None, 46, S), sx - sc_(95), sy, k)
        elif kind == 'callout':
            px, py = ax + sc_(l['dx']), ay + sc_(l['dy']); dr.line([(px, py), (ax, ay)], fill=(255, 255, 255, int(220 * k)), width=max(1, int(sc_(3))))
            r = sc_(8) * k; dr.ellipse([ax - r, ay - r, ax + r, ay + r], fill=AMBER); put(pl, pill(l['text'], l.get('sub'), size, S), px, py, k)
    im.alpha_composite(ov); im.alpha_composite(pl); im.save(dst)
print('labels2d done', out)
