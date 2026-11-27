"""Objective realism gate: can a fixed classifier tell our renders from real photographs?

Three measurements, all free and CPU only, all with fixed seeds:

1. A logistic regression on hand-built patch statistics (colour, gradients, spectrum,
   noise residual) is trained to separate real photographs from renders. Whole images are
   held out, never patches of a training image. The gate reads its held-out accuracy.
2. CIEDE2000 between the tonal palette of each render and its nearest real photograph.
3. LPIPS (AlexNet) between each render and its nearest real photograph.

The two distance limits are not chosen by hand. They are the 95th percentile of the same
nearest-neighbour distance measured between real photographs of the class. The classifier
is also run real-against-real as a control; when that control itself separates the corpus,
the corpus is too mixed for a verdict and the gate refuses to certify.

A second control is matched to the render set: the same number of real photographs is set
aside and judged as if it were the render set (the floor). Six tiles of one photograph score
0.71-0.98 against the other photographs and four photographs score 0.61-0.75 against ten, so
a small or uniform set fails whatever it shows. When the floor itself is above the limit the
gate refuses: the verdict needs more distinct stills or more photographs, not a better look.

Every image passes through the same resize and JPEG round trip first, so file format and
resolution cannot be the cue. Real photographs come from library/reference_manifest.json
(openly licensed, measured locally, never redistributed).
"""
import io
import json
import os
import sys
import warnings
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
MANIFEST = HERE.parent / 'library/reference_manifest.json'
WORK = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))
CORPUS = WORK / 'research/realism_corpus'
RULE = dict(accuracy_max=0.60, control_max=0.60, percentile=95, side=384, patch=64, stride=48,
            min_images=6, min_patches=200, splits=5, test_fraction=0.34, flat_std=4.0, floor_draws=8)


def normalise(image):
    """BGR uint8 at a common short side after one JPEG round trip."""
    h, w = image.shape[:2]
    scale = RULE['side'] / min(h, w)
    image = cv2.resize(image, (max(RULE['side'], round(w * scale)), max(RULE['side'], round(h * scale))),
                       interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    ok, data = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def load(path):
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f'unreadable image: {path}')
    return normalise(image)


def patches(image):
    size, stride = RULE['patch'], RULE['stride']
    rows = []
    for y in range(0, image.shape[0] - size + 1, stride):
        for x in range(0, image.shape[1] - size + 1, stride):
            patch = image[y:y + size, x:x + size]
            if cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY).std() >= RULE['flat_std']:
                rows.append(patch)
    return rows


def features(patch):
    lab = cv2.cvtColor(patch.astype('float32') / 255, cv2.COLOR_BGR2Lab)
    light = lab[..., 0]
    gx, gy = cv2.Sobel(light, cv2.CV_32F, 1, 0), cv2.Sobel(light, cv2.CV_32F, 0, 1)
    grad = np.hypot(gx, gy)
    residual = patch.astype('float32') - cv2.medianBlur(patch, 3).astype('float32')
    flat = residual.reshape(-1, 3)
    spectrum = np.abs(np.fft.fftshift(np.fft.fft2(light - light.mean()))) ** 2
    yy, xx = np.indices(spectrum.shape)
    radius = np.hypot(yy - spectrum.shape[0] / 2, xx - spectrum.shape[1] / 2)
    bands = [np.log1p(spectrum[(radius >= a) & (radius < b)].mean()) for a, b in ((1, 2), (2, 4), (4, 8), (8, 16), (16, 32))]
    def moments(v):
        v = v.ravel()
        s = v.std() + 1e-6
        return [v.mean(), s, float((((v - v.mean()) / s) ** 4).mean())]
    row = [*lab.reshape(-1, 3).mean(0), *lab.reshape(-1, 3).std(0), *moments(grad), *moments(cv2.Laplacian(light, cv2.CV_32F)),
           *bands, *np.diff(bands), *flat.std(0), float(np.corrcoef(flat[:, 0], flat[:, 2])[0, 1]) if flat.std(0).min() > 1e-6 else 0.,
           float(((residual / (flat.std() + 1e-6)) ** 4).mean()), float((light > 92).mean()), float((light < 8).mean()),
           float(np.hypot(lab[..., 1], lab[..., 2]).mean())]
    return np.nan_to_num(np.asarray(row, dtype='float64'))


def table(images):
    """Feature rows and the index of the source image for each row."""
    rows, groups = [], []
    for index, image in enumerate(images):
        for patch in patches(image):
            rows.append(features(patch))
            groups.append(index)
    return np.asarray(rows), np.asarray(groups)


def separability(a, b, seed=0):
    """Mean held-out balanced accuracy of the fixed classifier over image-level splits."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import balanced_accuracy_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    (xa, ga), (xb, gb) = a, b
    scores, held = [], 0
    for split in range(RULE['splits']):
        rng = np.random.default_rng(seed * 1000 + split)
        parts = []
        for x, g in ((xa, ga), (xb, gb)):
            ids = rng.permutation(np.unique(g))
            cut = max(1, round(len(ids) * RULE['test_fraction']))
            parts.append((x, g, set(ids[:cut].tolist())))
        train_x, train_y, test_x, test_y = [], [], [], []
        # Balance the two classes patch for patch in both halves.
        for label, (x, g, test_ids) in enumerate(parts):
            is_test = np.isin(g, list(test_ids))
            train_x.append(x[~is_test]); test_x.append(x[is_test])
        n_train, n_test = min(map(len, train_x)), min(map(len, test_x))
        if n_train < 20 or n_test < 20:
            raise ValueError('too few patches for an image-level split')
        train_x = [x[rng.choice(len(x), n_train, replace=False)] for x in train_x]
        test_x = [x[rng.choice(len(x), n_test, replace=False)] for x in test_x]
        model = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000, random_state=seed))
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            model.fit(np.vstack(train_x), np.repeat([0, 1], n_train))
            predicted = model.predict(np.vstack(test_x))
        scores.append(balanced_accuracy_score(np.repeat([0, 1], n_test), predicted))
        held += 2 * n_test
    return float(np.mean(scores)), held // RULE['splits']


def floor(rows, count, size, seed=0):
    """Median score of `size` real photographs judged as the render set against the others."""
    x, g = rows
    size = min(size, count // 2)  # never more than half: a smaller set scores higher, so this errs towards refusing
    if size < 1 or count - size < RULE['min_images']:
        return None
    rng = np.random.default_rng(seed + 77)
    scores = []
    for _ in range(RULE['floor_draws']):
        held = np.isin(g, rng.choice(count, size, replace=False))
        try:
            scores.append(separability((x[~held], g[~held]), (x[held], g[held]), seed)[0])
        except ValueError:
            continue
    return float(np.median(scores)) if scores else None


def ciede2000(lab1, lab2):
    """CIEDE2000 (Sharma, Wu and Dalal 2005) for arrays of Lab rows."""
    l1, a1, b1 = np.asarray(lab1, dtype='float64').T
    l2, a2, b2 = np.asarray(lab2, dtype='float64').T
    c_mean = (np.hypot(a1, b1) + np.hypot(a2, b2)) / 2
    g = 0.5 * (1 - np.sqrt(c_mean ** 7 / (c_mean ** 7 + 25. ** 7)))
    a1p, a2p = (1 + g) * a1, (1 + g) * a2
    c1p, c2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p, h2p = np.degrees(np.arctan2(b1, a1p)) % 360, np.degrees(np.arctan2(b2, a2p)) % 360
    dl, dc = l2 - l1, c2p - c1p
    dh = h2p - h1p
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(c1p * c2p == 0, 0, dh)
    dhp = 2 * np.sqrt(c1p * c2p) * np.sin(np.radians(dh) / 2)
    lm, cm = (l1 + l2) / 2, (c1p + c2p) / 2
    hsum = h1p + h2p
    hm = np.where(np.abs(h1p - h2p) > 180, np.where(hsum < 360, hsum + 360, hsum - 360), hsum) / 2
    hm = np.where(c1p * c2p == 0, hsum, hm)
    t = (1 - .17 * np.cos(np.radians(hm - 30)) + .24 * np.cos(np.radians(2 * hm)) +
         .32 * np.cos(np.radians(3 * hm + 6)) - .20 * np.cos(np.radians(4 * hm - 63)))
    sl = 1 + .015 * (lm - 50) ** 2 / np.sqrt(20 + (lm - 50) ** 2)
    sc, sh = 1 + .045 * cm, 1 + .015 * cm * t
    rt = (-2 * np.sqrt(cm ** 7 / (cm ** 7 + 25. ** 7)) *
          np.sin(np.radians(60 * np.exp(-((hm - 275) / 25) ** 2))))
    return np.sqrt((dl / sl) ** 2 + (dc / sc) ** 2 + (dhp / sh) ** 2 + rt * (dc / sc) * (dhp / sh))


def palette(image):
    """Mean Lab of five lightness bands: the tonal palette compared between images."""
    lab = cv2.cvtColor(cv2.resize(image, (96, 96), interpolation=cv2.INTER_AREA).astype('float32') / 255,
                       cv2.COLOR_BGR2Lab).reshape(-1, 3)
    order = np.argsort(lab[:, 0])
    return np.asarray([lab[part].mean(0) for part in np.array_split(order, 5)])


def palette_distance(a, b):
    return float(ciede2000(a, b).mean())


_lpips = None


def _net():
    global _lpips
    if _lpips is None:
        import lpips
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            _lpips = lpips.LPIPS(net='alex', verbose=False).eval()
    return _lpips


def embed(images):
    """Unit-normalised AlexNet activations per image; LPIPS is a weighted distance between them."""
    import lpips
    import torch
    torch.manual_seed(0)
    rows = [cv2.cvtColor(cv2.resize(i, (224, 224), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB) for i in images]
    batch = torch.from_numpy(np.asarray(rows)).permute(0, 3, 1, 2).float() / 127.5 - 1
    net = _net()
    with torch.no_grad():
        layers = [[] for _ in net.lins]
        for start in range(0, len(batch), 16):
            for k, out in enumerate(net.net.forward(net.scaling_layer(batch[start:start + 16]))):
                layers[k].append(lpips.normalize_tensor(out))
    return [torch.cat(layer) for layer in layers]


def lpips_matrix(a, b):
    import torch
    net = _net()
    out = np.zeros((len(a[0]), len(b[0])), dtype='float64')
    with torch.no_grad():
        for i in range(len(a[0])):
            out[i] = sum(lin((fa[i:i + 1] - fb) ** 2).mean((2, 3)).reshape(-1) for lin, fa, fb in zip(net.lins, a, b)).numpy()
    return out


def nearest(matrix, same=False):
    if same:
        matrix = matrix + np.diag(np.full(len(matrix), np.inf))
    return matrix.min(1)


def corpus(label):
    """Kept photographs of one class, or of several joined with '+' (e.g. 'surgery+exterior')."""
    rows = json.loads(MANIFEST.read_text())
    return sorted(CORPUS / r['file'] for r in rows.values() if r['label'] in label.split('+') and r.get('use'))


def source_floor(label, least=6):
    """Each author's photographs judged as the render set against everyone else's: what one real source scores.

    A render set comes from one source by construction. On 2026-11-27 five single-author sets of
    9 to 21 surgical photographs scored 0.64 to 0.87 (median 0.83), all above accuracy_max, while
    random real sets of the same size scored about 0.47. Reported beside a verdict; it changes no limit.
    """
    rows = [r for r in json.loads(MANIFEST.read_text()).values() if r['label'] in label.split('+') and r.get('use')]
    scores = {}
    for author in sorted({r['author'] for r in rows}):
        own = [CORPUS / r['file'] for r in rows if r['author'] == author]
        if len(own) >= least:
            rest = [CORPUS / r['file'] for r in rows if r['author'] != author]
            scores[author[:40]] = dict(photographs=len(own), accuracy=measure(own, rest, use_lpips=False).get('accuracy'))
    return scores


_reference = {}


def reference(real_paths, use_lpips=True):
    """Everything measured on the photographs alone, computed once per corpus."""
    key = (tuple(map(str, real_paths)), use_lpips)
    if key not in _reference:
        reals = [load(p) for p in real_paths]
        pal = [palette(i) for i in reals]
        ref = dict(count=len(reals), rows=table(reals), palettes=pal,
                   de_real=nearest(np.asarray([[palette_distance(a, b) for b in pal] for a in pal]), same=True))
        if use_lpips:
            ref['tensor'] = embed(reals)
            ref['lp_real'] = nearest(lpips_matrix(ref['tensor'], ref['tensor']), same=True)
        _reference[key] = ref
    return _reference[key]


def measure(render_paths, real_paths, seed=0, use_lpips=True):
    result = dict(renders=len(render_paths), reals=len(real_paths), seed=seed)
    if min(len(render_paths), len(real_paths)) < RULE['min_images']:
        return dict(result, error=f"needs at least {RULE['min_images']} images on each side")
    renders, ref = [load(p) for p in render_paths], reference(real_paths, use_lpips)
    real_rows, render_rows = ref['rows'], table(renders)
    accuracy, held = separability(real_rows, render_rows, seed)
    # Control: the same classifier on two random halves of the real photographs.
    rng = np.random.default_rng(seed)
    half = rng.permutation(ref['count'])
    first = np.isin(real_rows[1], half[:len(half) // 2])
    control, _ = separability((real_rows[0][first], real_rows[1][first]), (real_rows[0][~first], real_rows[1][~first]), seed)
    matched = floor(real_rows, ref['count'], len(renders), seed)
    result.update(floor=None if matched is None else round(matched, 4))
    de_render = nearest(np.asarray([[palette_distance(a, b) for b in ref['palettes']] for a in map(palette, renders)]))
    result.update(accuracy=round(accuracy, 4), control_accuracy=round(control, 4), held_out_patches=held,
                  delta_e=round(float(np.median(de_render)), 3),
                  delta_e_limit=round(float(np.percentile(ref['de_real'], RULE['percentile'])), 3))
    if use_lpips:
        lp_render = nearest(lpips_matrix(embed(renders), ref['tensor']))
        result.update(lpips=round(float(np.median(lp_render)), 4),
                      lpips_limit=round(float(np.percentile(ref['lp_real'], RULE['percentile'])), 4))
    return result


def judge(result, where=''):
    if result.get('error'):
        return [where + result['error']]
    errors = []
    if result['held_out_patches'] < RULE['min_patches']:
        errors.append(f"{where}only {result['held_out_patches']} held-out patches; {RULE['min_patches']} are required")
    if result['control_accuracy'] > RULE['control_max']:
        errors.append(f"{where}real photographs separate from each other at {result['control_accuracy']}: corpus too mixed to certify")
    if result.get('floor') is None:
        errors.append(f'{where}too few photographs to set aside a matched real set')
    elif result['floor'] > RULE['accuracy_max']:
        errors.append(f"{where}{result['renders']} real photographs judged the same way score {result['floor']}: "
                      'the set is too small or too uniform for a verdict')
    if result['accuracy'] > RULE['accuracy_max']:
        errors.append(f"{where}classifier tells render from photograph at {result['accuracy']} (limit {RULE['accuracy_max']})")
    for key, name in (('delta_e', 'CIEDE2000'), ('lpips', 'LPIPS')):
        if key not in result:
            errors.append(f'{where}{name} was not measured')
        elif result[key] > result[key + '_limit']:
            errors.append(f"{where}{name} to the nearest photograph is {result[key]} (real-to-real limit {result[key + '_limit']})")
    return errors


def certify(render_paths, label, seed=0):
    result = measure(render_paths, corpus(label), seed)
    errors = judge(result)
    return dict(result, label=label, errors=errors, **{'pass': not errors})


if __name__ == '__main__':
    print(json.dumps(certify(sys.argv[2:], sys.argv[1]), ensure_ascii=False))
