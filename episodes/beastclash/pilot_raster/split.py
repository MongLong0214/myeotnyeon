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
OUT = os.path.join(HERE, 'public', 'rp')
os.makedirs(OUT, exist_ok=True)
src = os.path.join(HERE, 'gen', V + '.png')
SHEET_ONLY = len(sys.argv) > 2   # python split.py <img> <label>: matte + raw sheet only (variants that are not rigged)
mk = {'label': sys.argv[2]} if SHEET_ONLY else json.load(open(os.path.join(HERE, 'marks', V + '.json')))
rgb = np.array(Image.open(src).convert('RGB'))
H, W = rgb.shape[:2]

matte_p = os.path.join(HERE, 'gen', V + '_matte.png')
if not os.path.exists(matte_p):
    from rembg import remove, new_session
    m = remove(Image.fromarray(rgb), session=new_session('isnet-general-use'), only_mask=True)
    m.save(matte_p)
A = np.array(Image.open(matte_p).convert('L')).astype(np.float32) / 255
A = np.where(A > .5, np.clip((A - .3) / .4, 0, 1), np.clip((A - .3) / .4, 0, 1))  # tighten the soft edge (grey bg halo)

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

def fill(img, hole):
    return cv2.inpaint(FUR, (hole > .5).astype(np.uint8) * 255, 9, cv2.INPAINT_TELEA)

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
        layers.append(dict(name=k, file=k + '.png', bones=bones, **save(k, fill(rgb, hid), np.maximum(leg_alpha(k), hid))))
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
