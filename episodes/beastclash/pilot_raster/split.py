"""Split one generated lion sheet into rig layers.

usage: python split.py <variant>        reads gen/<variant>.png + marks/<variant>.json, writes public/rp/*

marks/<variant>.json (hand-placed, image px): HP, SH, NB, nose, jaw, tail[4], legs{ff,fh,nf,nh:{a,j,w,f}},
cut{ff,fh,nf,nh: polygon}  = the part of each leg that leaves the torso (below the belly line), and
belly{nf,nh: polyline}     = the torso's lower edge drawn behind each near leg (torso pixels there are inpainted).
Matte: rembg isnet-general-use (Apache-2.0). Fill: OpenCV Telea inpaint (Apache-2.0) for pixels hidden at rest.
"""
import json, sys, os
import numpy as np, cv2
from PIL import Image

V = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(HERE, 'gen', V + '.png')
SHEET_ONLY = len(sys.argv) > 2   # python split.py <img> <label>: matte + raw sheet only (variants that are not rigged)
mk = {'label': sys.argv[2]} if SHEET_ONLY else json.load(open(os.path.join(HERE, 'marks', V + '.json')))
OUT = os.path.join(HERE, 'public', mk.get('out', 'rp'))   # pose-library sheets go to public/rp_<pose>
os.makedirs(OUT, exist_ok=True)
rgb = np.array(Image.open(src).convert('RGB'))
H, W = rgb.shape[:2]

matte_p = os.path.join(HERE, 'gen', V + '_matte.png')
if not os.path.exists(matte_p):
    from rembg import remove, new_session
    m = remove(Image.fromarray(rgb), session=new_session('isnet-general-use'), only_mask=True)
    m.save(matte_p)
A = np.array(Image.open(matte_p).convert('L')).astype(np.float32) / 255
A = np.where(A > .5, np.clip((A - .3) / .4, 0, 1), np.clip((A - .3) / .4, 0, 1))  # tighten the soft edge (grey bg halo)
_n, _lab, _st, _ = cv2.connectedComponentsWithStats((A > .5).astype(np.uint8))
if _n > 2:   # keep only the lion (largest blob); generated sheets sometimes add a prey animal
    A *= cv2.dilate((_lab == 1 + np.argmax(_st[1:, cv2.CC_STAT_AREA])).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(np.float32)

def save_sheet():
    ys, xs = np.where(A > .01)
    rgba = np.dstack([rgb, np.clip(A * 255, 0, 255).astype(np.uint8)])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Image.fromarray(rgba).save(os.path.join(OUT, 'sheet_' + mk['label'] + '.png'))

if SHEET_ONLY:
    save_sheet(); sys.exit(0)

def poly(pts, feather=0):
    m = np.zeros((H, W), np.float32)
    cv2.fillPoly(m, [np.int32(np.round(pts))], 1.0)
    if feather:
        m = cv2.GaussianBlur(m, (0, 0), feather)
    return m

# fur-only source for fills: background replaced by the nearest fur first, so a fill never pulls in the grey backdrop
_bg = ((A < .5) * 255).astype(np.uint8)
FUR = cv2.inpaint(rgb, _bg, 5, cv2.INPAINT_TELEA)

def lab_match(img, region, ref):
    """shift region's LAB mean/std onto the ref pixels' (neighbouring fur), so fills and pale patches stop standing out"""
    L = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
    r, f = region > .5, ref > .5
    if r.sum() < 20 or f.sum() < 20:
        return img
    out = L.copy()
    for c in range(3):
        a, b = L[..., c][r], L[..., c][f]
        out[..., c][r] = (a - a.mean()) / max(a.std(), 1) * b.std() + b.mean()
    w = np.clip(region, 0, 1)[..., None]
    return (cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB) * w + img * (1 - w)).astype(np.uint8)

def ring(m, r=25):
    """fur just around a region (inside the lion, outside the region)"""
    return (cv2.dilate((m > .5).astype(np.uint8), np.ones((r, r), np.uint8)) > 0) & (m <= .5) & (A > .9)

def fill(img, hole):
    out = cv2.inpaint(FUR, (hole > .5).astype(np.uint8) * 255, 9, cv2.INPAINT_TELEA)
    return lab_match(out, hole, ring(hole).astype(np.float32))

def save(name, rgbx, a, pad=24, box=None):
    if box:
        x0, y0, x1, y1 = box['x'], box['y'], box['x'] + box['w'], box['y'] + box['h']
    else:
        ys, xs = np.where(a > .01)
        x0, x1 = max(0, xs.min() - pad), min(W, xs.max() + pad)
        y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + pad)
    rgba = np.dstack([rgbx, np.clip(a * 255, 0, 255).astype(np.uint8)])[y0:y1, x0:x1]
    Image.fromarray(rgba).save(os.path.join(OUT, name + '.png'))
    return dict(x=int(x0), y=int(y0), w=int(x1 - x0), h=int(y1 - y0))

if 'cut' not in mk:
    if mk.get('ref'):   # pose sheet: transfer the reference sheet's coat colour (LAB mean/std) onto this lion, so cuts between poses do not flash
        R0 = np.array(Image.open(os.path.join(HERE, 'gen', mk['ref'] + '.png')).convert('RGB'))
        A0 = np.array(Image.open(os.path.join(HERE, 'gen', mk['ref'] + '_matte.png')).convert('L')) > 200
        L0, L1 = cv2.cvtColor(R0, cv2.COLOR_RGB2LAB).astype(np.float32), cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
        r = (A > .5) & (L1[..., 0] > 45 * 2.55)   # coat only: dark mane/stripes keep their own values (the gate judges them)
        A0 = A0 & (L0[..., 0] > 45 * 2.55)
        for c in range(3):
            a, b = L1[..., c][r], L0[..., c][A0]
            L1[..., c] = np.where(r, (L1[..., c] - a.mean()) / max(a.std(), 1) * b.std() + b.mean(), L1[..., c])
        rgb = cv2.cvtColor(np.clip(L1, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
        Image.fromarray(rgb).save(os.path.join(HERE, 'gen', V + '_matched.png'))
    bl = dict(name='body', file='body.png', bones=['body', 'head'] + ['tail%d' % i for i in range(len(mk['tail']) - 1)], **save('body', rgb, A))
    scale = mk.get('scale') or 390 / np.hypot(mk['SH'][0] - mk['HP'][0], mk['SH'][1] - mk['HP'][1])
    mid = (mk['SH'][0] + mk['HP'][0]) / 2
    json.dump(dict(W=W, H=H, scale=float(scale), ox=float(mid + 20 / scale), oy=float(mk['ground']), HP=mk['HP'], SH=mk['SH'], NB=mk['NB'],
                   nose=mk['nose'], jaw=mk['nose'], tail=mk['tail'], legs={}, layers=[bl]), open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
    print('pose layer', bl, 'scale', round(float(scale), 3)); sys.exit(0)

cut = {k: poly(v, 2.5) for k, v in mk['cut'].items()}   # feathered: a cut edge that lies inside the body never reads as a seam
near = np.maximum(cut['nf'], cut['nh'])
# torso: everything not cut off as a leg; behind the near legs, fill up to the hand-drawn belly line
belly = np.zeros((H, W), np.float32)
for k, pl in mk.get('belly', {}).items():
    leg = np.array(mk['cut'][k], np.float32)
    top = np.array(pl, np.float32)   # left->right along the torso edge; close it upward over the leg top
    region = np.vstack([top, [[top[-1][0], leg[:, 1].min() - 2], [top[0][0], leg[:, 1].min() - 2]]])
    belly = np.maximum(belly, poly(region))
allcut = cv2.dilate(np.maximum.reduce(list(cut.values())), np.ones((9, 9), np.uint8))   # close the seams between adjacent cuts
body_a = np.clip(A * (1 - allcut) + belly * (A > .5), 0, 1)
body_a *= cv2.morphologyEx((body_a > .5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)).astype(np.float32)  # drop slivers
hole = belly * near
body_rgb = fill(rgb, hole)
# soften the torso's lower edge so it lies over the leg tops like fur instead of a scissor cut
edge = cv2.GaussianBlur(body_a, (0, 0), 2.2)
body_a = np.minimum(body_a, np.maximum(edge, body_a * (1 - np.maximum.reduce(list(cut.values())))))

def leg_alpha(k):
    """leg k cut out below the belly line, extended up under the torso (hidden there at rest) so a swing never opens a gap"""
    up = np.array(mk['cut'][k], np.float32)
    ytop, xs = up[:, 1].min(), up[:, 0]
    e = mk.get('ext', 60) // (2 if k[0] == 'f' else 1)
    band = np.array([[xs.min() + 6, ytop + 4], [xs.max() - 6, ytop + 4], [xs.max() - 14, ytop - e], [xs.min() + 14, ytop - e]])
    yy = np.arange(H, dtype=np.float32)[:, None]
    fade = np.clip((yy - (ytop - e)) / max(1, e), 0, 1) ** 1.5   # 0 at the band top, 1 at the belly line: soft fur overlap
    return np.clip(np.maximum(cut[k] * A, poly(band, 4) * fade * A), 0, 1)

layers = []
for k in ['ff', 'fh', 'body', 'nh', 'nf']:
    bones = [k + '0', k + '1', k + '2']
    if k == 'body':
        layers.append(dict(name='body', file='body.png', bones=['body', 'head'] + ['tail%d' % i for i in range(len(mk['tail']) - 1)], **save('body', body_rgb, body_a)))
    elif k in mk.get('copy', {}):  # far leg hidden on the sheet: reuse the near leg's pixels, shifted (drawn darker, behind the body)
        nk, off = mk['copy'][k]
        mk['legs'][k] = {j: [p[0] + off[0], p[1] + off[1]] for j, p in mk['legs'][nk].items()}
        yy = np.arange(H, dtype=np.float32)[:, None]
        hip_y = mk['legs'][nk]['a'][1]
        box = save(k, rgb, leg_alpha(nk) * np.clip((yy - hip_y) / 40, 0, 1))   # far copy starts at the hip, never shows above the back
        box['x'] += off[0]; box['y'] += off[1]
        layers.append(dict(name=k, file=k + '.png', bones=bones, **box))
    elif k[0] == 'f':  # far leg partly behind the near leg: fill the hidden part from its own fur
        hid = poly(mk['hidden'][k]) if k in mk.get('hidden', {}) else np.zeros((H, W), np.float32)
        la = np.maximum(leg_alpha(k), hid)
        src = fill(rgb, hid)
        if k in mk.get('match', []):   # pale leg: LAB-match the whole leg to the near legs' fur
            src = lab_match(src, la, np.maximum(cut['nf'], cut['nh']) * (A > .9))
        layers.append(dict(name=k, file=k + '.png', bones=bones, **save(k, src, la)))
    else:
        layers.append(dict(name=k, file=k + '.png', bones=bones, **save(k, rgb, leg_alpha(k))))


g = mk['ground']
scale = 390 / np.hypot(mk['SH'][0] - mk['HP'][0], mk['SH'][1] - mk['HP'][1])
mid = (mk['SH'][0] + mk['HP'][0]) / 2
man = dict(W=W, H=H, scale=float(scale), ox=float(mid + 20 / scale), oy=float(g),
           HP=mk['HP'], SH=mk['SH'], NB=mk['NB'], nose=mk['nose'], jaw=mk['jaw'], tail=mk['tail'],
           legs={k: dict(kind='fore' if k[1] == 'f' else 'hind', **v) for k, v in mk['legs'].items()}, layers=layers)
# per-pose swap: the attack pose uses a second body texture whose head comes from an img2img 'roar' sheet of the same lion
if 'roar' in mk:
    R = np.array(Image.open(os.path.join(HERE, 'gen', mk['roar'] + '.png')).convert('RGB'))
    rm_p = os.path.join(HERE, 'gen', mk['roar'] + '_matte.png')
    if not os.path.exists(rm_p):
        from rembg import remove, new_session
        remove(Image.fromarray(R), session=new_session('isnet-general-use'), only_mask=True).save(rm_p)
    Ar = np.clip((np.array(Image.open(rm_p).convert('L')).astype(np.float32) / 255 - .3) / .4, 0, 1)
    hm = poly(mk['roar_head'], 8)
    bl = next(l for l in layers if l['name'] == 'body')
    save('body_roar', (body_rgb * (1 - hm[..., None]) + R * hm[..., None]).astype(np.uint8), body_a * (1 - hm) + Ar * hm, box=bl)
    man['roar'] = mk['roar']
json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
# raw sheet for the comparison (matted, no rig)
save_sheet()
print('layers', [(l['name'], l['w'], l['h']) for l in layers], 'scale', round(scale, 3))
