"""Fetch the real hand photographs the hand part's skin detail is derived from (Wikimedia Commons, CC0 or CC BY only), record author, licence and URL, and write the derived skin maps.

    python hand_photos.py WORKDIR [--fetch] [--derive]

--fetch  downloads the files listed in SOURCES (width 3000 px) into WORKDIR/photos and writes WORKDIR/photos/sources.json (title, author, licence, page URL as Commons states them)
--derive builds WORKDIR/hand_detail.png from them (see derive()). Photos and maps are NOT committed: the repo ignores images, and CC BY asks only for attribution, which ASSETS_RIGHTS.md carries.
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = {'User-Agent': 'hand-model-reference/1.0'}
SOURCES = ['File:Boys palm 手掌 手板心.png', 'File:Left Hand of a Female Human.png', 'File:Right hand palm against wall.jpg', 'File:Untreated Carpal Tunnel Syndrome.JPG']
ALLOWED = ('CC0', 'Public domain', 'CC BY 2.0', 'CC BY 3.0', 'CC BY 4.0')


def get(url, timeout=120):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(15 * (k + 1))
    raise RuntimeError('rate limited: ' + url)


def api(**kw):
    q = urllib.parse.urlencode(dict(kw, format='json'))
    return json.loads(get('https://commons.wikimedia.org/w/api.php?' + q))


def fetch(work):
    d = Path(work) / 'photos'; d.mkdir(parents=True, exist_ok=True); info = []
    for t in SOURCES:
        p = next(iter(api(action='query', titles=t, prop='imageinfo', iiprop='url|extmetadata', iiurlwidth=3000)['query']['pages'].values()))['imageinfo'][0]
        m = p['extmetadata']; lic = m.get('LicenseShortName', {}).get('value', '')
        if lic not in ALLOWED: print('skip (licence)', t, lic); continue
        name = re.sub(r'[^A-Za-z0-9]+', '_', t[5:])[:40] + '.jpg'
        if not (d / name).exists():
            (d / name).write_bytes(get(p['thumburl'])); time.sleep(3)
        info.append(dict(title=t, file=name, author=re.sub('<[^>]+>', '', m.get('Artist', {}).get('value', '')), licence=lic, page=p['descriptionurl']))
    (d / 'sources.json').write_text(json.dumps(info, indent=1, ensure_ascii=False)); return info


# control points: the warped rest hand's (x, z) in mm  <->  the photograph's pixel (at half size: 960 x 1280, read off a grid drawn on it)
PHOTO = 'Right_hand_palm_against_wall_jpg.jpg'
PAIRS = [((-52., -164.), (82, 380)), ((-14., -192.), (232, 205)), ((17., -202.), (340, 88)), ((51., -187.), (525, 128)), ((90., -108.), (770, 505)),
         ((-25., -112.), (240, 655)), ((-2., -125.), (352, 572)), ((27., -122.), (460, 535)), ((49., -73.), (645, 740)),
         ((-40., -98.), (175, 725)), ((0., 10.), (455, 1095)), ((0., 25.), (455, 1171)), ((-29., 25.), (305, 1171)), ((31., 25.), (610, 1171))]


def derive(work):
    """Warp the photograph onto the hand's frame (thin-plate spline through PAIRS; fingertip and web z go through hand_geo.zwarp) and split it into detail: colour ratio to its own blur (mottling,
    fine lines, creases, pads), height (the same, as grey) and a palm mask. Writes WORK/hand_detail.png (rgb = ratio / 2), WORK/hand_height.png (grey: .5 flat), both Non-Color maps in hand_geo.TEX's frame."""
    import numpy as np
    from PIL import Image
    from scipy.interpolate import RBFInterpolator
    from scipy.ndimage import binary_erosion, gaussian_filter, map_coordinates
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'warehouse'))
    from fieldkit import hand_geo as G
    W = Path(work); im = np.asarray(Image.open(W / 'photos' / PHOTO).convert('RGB'), np.float32) / 255.
    src = np.array([(x, float(G.zwarp(z))) for (x, z), _ in PAIRS]); dst = np.array([(u * 2., v * 2.) for _, (u, v) in PAIRS])
    tps = RBFInterpolator(src, dst, kernel='thin_plate_spline', smoothing=1.0)
    ppm = G.TEX['ppm']; x0, x1 = G.TEX['x']; z0, z1 = G.TEX['z']
    nx, nz = int((x1 - x0) * ppm), int((z1 - z0) * ppm)
    X, Z = np.meshgrid(x0 + (np.arange(nx) + .5) / ppm, z0 + (np.arange(nz) + .5) / ppm)
    uv = tps(np.stack([X.ravel(), Z.ravel()], 1)).reshape(nz, nx, 2)
    out = np.stack([map_coordinates(im[..., c], [uv[..., 1], uv[..., 0]], order=1, mode='nearest') for c in range(3)], -1)
    lum = out.mean(-1, keepdims=True)
    s_hi = 2.4 * ppm                                                      # the blur that stands for 'lighting and tone': 2.4 mm
    blur = np.stack([gaussian_filter(out[..., c], s_hi) for c in range(3)], -1)
    ratio = np.clip(out / np.maximum(blur, 1e-3), .55, 1.6)
    lr = np.clip(lum[..., 0] / np.maximum(gaussian_filter(lum[..., 0], s_hi), 1e-3), .55, 1.6)
    # skin against the grey wall: saturation mask, so the wall never reaches the hand
    sat = (out.max(-1) - out.min(-1)) / np.maximum(out.max(-1), 1e-3)
    mask = gaussian_filter(binary_erosion(sat > .12, iterations=14).astype(np.float32), 4)
    ratio = np.clip(1 + (ratio - 1) * 1.7, .4, 1.8); lr = np.clip(1 + (lr - 1) * 1.7, .4, 1.8)
    ratio = 1 + (ratio - 1) * mask[..., None]; lr = 1 + (lr - 1) * mask
    Image.fromarray(np.uint8(np.clip(ratio / 2, 0, 1) * 255 + .5)).save(W / 'hand_detail.png')
    Image.fromarray(np.uint8(np.clip(.5 + (lr - 1) * .5, 0, 1) * 255 + .5)).save(W / 'hand_height.png')
    return nx, nz


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('work'); ap.add_argument('--fetch', action='store_true'); ap.add_argument('--derive', action='store_true')
    a = ap.parse_args()
    if a.derive: print('derived', derive(a.work))
    if a.fetch:
        for i in fetch(a.work): print(i['file'], '|', i['licence'], '|', i['author'][:50], '|', i['page'])
