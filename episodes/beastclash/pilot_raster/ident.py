"""Identity consistency of pose-library sheets against the reference sheet, measured rather than judged by eye.

usage: python ident.py <ref> <sheet...>        (names relative to gen/, e.g. a_seed_1 poses/t_roar_seed_1)
palette: CIELAB mean of coat pixels (L>45) and mane pixels (L<35) inside the matte, dE76 to the reference
         (dE < 5 = same coat to the eye, > 10 = visibly different), plus the share of dark mane pixels in the silhouette.
landmarks (when marks/<sheet>.json exists): head length NB->nose and tail length / hip-shoulder length, % difference to the reference.
"""
import sys, os, json
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))

def stats(name):
    p = os.path.join(HERE, 'gen', name + '.png')
    mp = os.path.join(HERE, 'gen', name + '_matte.png')
    rgb = np.array(Image.open(p).convert('RGB'))
    if not os.path.exists(mp):
        from rembg import remove, new_session
        remove(Image.fromarray(rgb), session=new_session('isnet-general-use'), only_mask=True).save(mp)
    a = np.array(Image.open(mp).convert('L')) > 200
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    lab[..., 0] *= 100 / 255; lab[..., 1:] -= 128
    L = lab[..., 0]
    coat, mane = a & (L > 45), a & (L < 35)
    out = dict(coat=lab[coat].mean(0), mane=lab[mane].mean(0) if mane.sum() > 50 else np.array([np.nan] * 3), dark=mane.sum() / max(1, a.sum()))
    mk = os.path.join(HERE, 'marks', name + '.json')
    if os.path.exists(mk):
        m = json.load(open(mk))
        d = lambda u, v: float(np.hypot(u[0] - v[0], u[1] - v[1]))
        body = d(m['HP'], m['SH'])
        out['head'] = d(m['NB'], m['nose']) / body
        out['tail'] = sum(d(m['tail'][i], m['tail'][i + 1]) for i in range(len(m['tail']) - 1)) / body
    return out

def main():
    ref = stats(sys.argv[1])
    print(f"{'sheet':32s} {'dE coat':>8s} {'dE mane':>8s} {'mane %':>7s} {'head %':>7s} {'tail %':>7s}")
    for n in [sys.argv[1]] + sys.argv[2:]:
        s = stats(n)
        de = lambda k: float(np.linalg.norm(s[k] - ref[k]))
        pc = lambda k: f"{100 * (s[k] / ref[k] - 1):+6.0f}%" if k in s and k in ref else '      -'
        print(f"{n:32s} {de('coat'):8.1f} {de('mane'):8.1f} {100 * s['dark']:6.1f}% {pc('head'):>7s} {pc('tail'):>7s}")


if __name__ == '__main__':
    main()
