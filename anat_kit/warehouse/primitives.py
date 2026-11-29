"""Action primitives: motions no asset can supply, as parametric distance fields the composer can mesh.

Same convention as the composer's own fields (composer/organs.py, sections.save): a float array on a grid given by three
axes in millimetres, positive inside, meshed at 0. `u` runs 0 to 1 over the step. A primitive either changes a field it is
given (swell, erode, constrict, incise, bore, rupture, ablate, excise) or returns a new body beside it (deposit, flow, suture, staple, insert, deploy) for its own material.

    field(family, base, axes, u, at, **params)

`at` is a landmark in mm (for flow: the polyline to follow). `axis` and `into` are unit directions the composer measures
from the meshes; the plan supplies only the numbers in FAMILIES[family]['params'], each written 'lo-hi: meaning' like
vocabulary.json. Nothing here knows an organ: sizes and rates are the plan's, and the plan cites them.
"""
import numpy as np

FAMILIES = {
    'swell': dict(params={'amount_mm': '0-8: how far the surface bulges at the landmark', 'radius_mm': '3-40: how wide the bulge is'},
                  draws='the tissue at the landmark swells outward and stays swollen'),
    'constrict': dict(params={'amount_mm': '0-8: how far the wall closes in', 'length_mm': '3-40: length of the narrowed stretch'},
                      draws='a stretch of the tube or vessel narrows around the landmark'),
    'incise': dict(params={'length_mm': '2-60: length of the cut', 'depth_mm': '1-20: depth of the cut', 'gap_mm': '1-3: how far the edges part'},
                   draws='a straight cut opens along the surface from the landmark and deepens'),
    'rupture': dict(params={'radius_mm': '1-20: size of the tear'}, draws='the wall tears open at the landmark with a ragged edge that widens'),
    'erode': dict(params={'amount_mm': '0-8: how deep the surface is eaten away', 'radius_mm': '3-40: how wide the eaten patch is'},
                  draws='the surface at the landmark is eaten away into a rough pit that deepens (decay, wear, an ulcer)'),
    'bore': dict(params={'radius_mm': '1-8: radius of the hole', 'depth_mm': '1-30: depth of the hole'},
                 draws='a round hole sinks straight into the tissue at the landmark; the tool that makes it is a separate instrument'),
    'deposit': dict(params={'count': '1-200: pieces at the end of the step', 'size_mm': '1-8: size of a piece', 'spread_mm': '2-40: radius they settle within',
                            'shape': ['needle', 'round']},
                    draws='solid pieces (crystals, stones, plaque) appear one after another on the surface around the landmark and grow'),
    'suture': dict(params={'length_mm': '5-80: length of the closed line', 'count': '2-20: stitches at the end of the step', 'bite_mm': '2-8: width of a stitch'},
                   draws='stitches of thread appear one after another across a cut, from the landmark along the line'),
    'staple': dict(params={'length_mm': '5-80: length of the stapled line', 'count': '2-30: staples at the end of the step', 'bite_mm': '2-6: width of a staple'},
                   draws='a row of flat metal staples appears one after another across the tissue edge'),
    'insert': dict(params={'radius_mm': '1-8: radius of the shaft', 'depth_mm': '2-150: how far it goes in'},
                   draws='the shaft of an instrument (scope, needle, implant, catheter, drill) advances straight into the tissue or lumen at the landmark; the plan names the instrument'),
    'deploy': dict(params={'radius_mm': '1-20: radius when open', 'length_mm': '2-60: length of the device'},
                   draws='a tubular device (stent, balloon, valve frame, port) opens outward from a crimped radius to its full radius at the landmark'),
    'ablate': dict(params={'radius_mm': '1-10: radius of the removed track', 'length_mm': '1-60: length of the track'},
                   draws='tissue is destroyed along a track from the landmark (laser, cautery, drill, rasp, scaler, liposuction), leaving a groove that lengthens'),
    'excise': dict(params={'radius_mm': '2-40: radius of the piece taken out'},
                   draws='a piece of tissue around the landmark is cut free and is gone, the cut sweeping across it (resection, removal, extraction)'),
    'flow': dict(params={'radius_mm': '1-12: thickness of the stream', 'ripples': '0-6: travelling bulges along it'},
                 draws='a stream of fluid (blood, urine, acid, pus) advances along the path from its start and keeps moving; never an instrument'),
}
DEFAULTS = dict(suture=dict(length_mm=24, count=6, bite_mm=5), staple=dict(length_mm=24, count=8, bite_mm=4), insert=dict(radius_mm=2, depth_mm=12), deploy=dict(radius_mm=6, length_mm=16),
                ablate=dict(radius_mm=3, length_mm=16), excise=dict(radius_mm=7), erode=dict(amount_mm=5, radius_mm=8), bore=dict(radius_mm=3, depth_mm=12), swell=dict(amount_mm=5, radius_mm=9), constrict=dict(amount_mm=5, length_mm=8), incise=dict(length_mm=22, depth_mm=7, gap_mm=2),
                rupture=dict(radius_mm=7), deposit=dict(count=40, size_mm=2, spread_mm=10, shape='needle'), flow=dict(radius_mm=3, ripples=3))


def _unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


def _segment(x, y, z, p, q):
    """Distance to the segment p-q and the fraction along it, on the grid."""
    d = q - p; length2 = float(d @ d) + 1e-9
    s = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1] + (z - p[2]) * d[2]) / length2, 0, 1)
    return np.sqrt((x - p[0] - s * d[0]) ** 2 + (y - p[1] - s * d[1]) ** 2 + (z - p[2] - s * d[2]) ** 2), s


def pieces(base, axes, at, seed=7, **params):
    """The pieces of a deposit, in the order they appear: [(born 0..1, centre mm, size factor, needle direction)]. field() draws exactly
    these, so whatever must happen where and when a piece comes or goes (shards flying as it is scraped off) reads them from here."""
    p = dict(DEFAULTS['deposit'], **params); rng = np.random.default_rng(seed); count = int(p['count']); at = np.asarray(at, float)
    offsets = rng.normal(size=(count, 3)); offsets *= (p['spread_mm'] * rng.random(count) ** .5 / (np.linalg.norm(offsets, axis=1) + 1e-9))[:, None]
    points = np.zeros((0, 3))
    if base is not None:      # settle each piece on the surface: the grid point nearest its drawn position among those at the surface
        surface = np.argwhere(np.abs(base) < 1.5 * float(axes[0][1] - axes[0][0]))
        if len(surface): points = np.stack([np.asarray(axes[k], float)[surface[:, k]] for k in range(3)], 1)
    out = []
    for i in range(count):
        centre = at + offsets[i]
        if len(points): centre = points[np.argmin(((points - centre) ** 2).sum(1))]
        scale = 0.6 + 0.8 * rng.random(); way = _unit(rng.normal(size=3)) if p['shape'] == 'needle' else np.array([0., 0., 1.])
        out.append((i / count, np.asarray(centre, float), float(scale), way))
    return out


def field(family, base, axes, u, at, axis=(0, 0, 1), into=(1, 0, 0), seed=7, **params):
    if family not in FAMILIES:
        raise ValueError(f'{family!r} is not a primitive family {sorted(FAMILIES)}')
    unknown = set(params) - set(FAMILIES[family]['params'])
    if unknown:
        raise ValueError(f'{family} takes {sorted(FAMILIES[family]["params"])}, got {sorted(unknown)}')
    p = dict(DEFAULTS[family], **params)
    u = float(min(1.0, max(0.0, u)))
    x, y, z = np.ix_(*[np.asarray(a, float) for a in axes])
    shape = tuple(len(a) for a in axes)
    axis, into = _unit(axis), _unit(into)
    if family == 'flow':
        path = np.asarray(at, float)
        lengths = np.linalg.norm(np.diff(path, axis=0), axis=1); total = float(lengths.sum()); front = u * total
        best = np.full(shape, np.inf); along = np.zeros(shape); done = 0.0
        for a, b, length in zip(path[:-1], path[1:], lengths):
            d, s = _segment(x, y, z, a, b)
            nearer = d < best
            best = np.where(nearer, d, best); along = np.where(nearer, done + s * length, along); done += length
        radius = p['radius_mm'] * (1 + 0.14 * np.sin(2 * np.pi * (p['ripples'] * along / (total + 1e-9) - 3 * u)))
        return np.minimum(radius - best, front - along).astype('f')
    at = np.asarray(at, float)
    rx, ry, rz = x - at[0], y - at[1], z - at[2]
    r = np.sqrt(rx ** 2 + ry ** 2 + rz ** 2)
    side = np.cross(axis, into)
    along, down, across = (rx * d[0] + ry * d[1] + rz * d[2] for d in (axis, into, side))
    if family in ('suture', 'staple'):
        count = int(p['count']); out = np.full(shape, -1e3); half = p['bite_mm'] / 2
        for i in range(count):
            born = i / count
            if u <= born:
                break
            grown = min(1.0, (u - born) * count); s0 = p['length_mm'] * (i + .5) / count
            if family == 'suture':      # an arch of thread over the cut: a half ring in the plane across the line
                ring = np.sqrt((np.sqrt(across ** 2 + down ** 2) - half) ** 2 + (along - s0) ** 2)
                out = np.maximum(out, np.minimum(0.45 - ring, np.arctan2(-down, across) - np.pi * (1 - grown) + 0.4))
            else:                       # a flat bar across the edge with two short legs
                bar = np.minimum.reduce([half * grown - np.abs(across), 0.35 - np.abs(along - s0), 0.35 - np.abs(down + 0.3)])
                legs = np.minimum.reduce([0.35 - np.abs(np.abs(across) - half * grown), 0.35 - np.abs(along - s0), 1.6 - np.abs(down - 1.0)])
                out = np.maximum(out, np.maximum(bar, legs))
        return np.broadcast_to(out, shape).astype('f')
    if family == 'insert':
        off = np.sqrt(np.maximum(r ** 2 - down ** 2, 0))
        return np.minimum.reduce([p['radius_mm'] - off, p['depth_mm'] * u - down, down + 20.0]).astype('f')
    if family == 'deploy':
        off = np.sqrt(np.maximum(r ** 2 - along ** 2, 0)); now = p['radius_mm'] * (0.3 + 0.7 * u)
        return np.minimum(0.8 - np.abs(off - now), p['length_mm'] * (0.8 + 0.2 * u) / 2 - np.abs(along)).astype('f')
    if family == 'deposit':
        out = np.full(shape, -1e3)
        for born, centre, scale, way in pieces(base, axes, at, seed=seed, **p):
            if u <= born:
                break
            size = p['size_mm'] * scale * min(1.0, (u - born) / 0.12)
            if p['shape'] == 'needle':
                d, _ = _segment(x, y, z, centre - way * size * 1.6, centre + way * size * 1.6)
                out = np.maximum(out, size * 0.28 - d)
            else:
                out = np.maximum(out, size * 0.5 - np.sqrt((x - centre[0]) ** 2 + (y - centre[1]) ** 2 + (z - centre[2]) ** 2))
        return np.broadcast_to(out, shape).astype('f')
    if base is None:
        raise ValueError(f'{family} changes a field; give the base field')
    base = np.asarray(base, float)
    if u == 0:
        return base.astype('f')
    if family == 'swell':
        return (base + p['amount_mm'] * u * np.exp(-(r / p['radius_mm']) ** 2)).astype('f')
    if family == 'ablate':
        d, _ = _segment(x, y, z, at, at + axis * p['length_mm'] * u)
        return np.minimum(base, d - p['radius_mm'] * min(1.0, u * 8)).astype('f')
    if family == 'excise':
        return np.minimum(base, -np.minimum(p['radius_mm'] - r, p['radius_mm'] * (2 * u - 1) - along)).astype('f')
    if family == 'erode':
        rough = 1 + 0.3 * np.sin(1.3 * rx + 0.7 * rz) * np.sin(1.1 * ry - 0.9 * rz + 2.0)
        return (base - p['amount_mm'] * u * rough * np.exp(-(r / p['radius_mm']) ** 2)).astype('f')
    if family == 'bore':
        down = rx * into[0] + ry * into[1] + rz * into[2]
        off = np.sqrt(np.maximum(r ** 2 - down ** 2, 0))
        return np.minimum(base, -np.minimum.reduce([p['radius_mm'] - off, p['depth_mm'] * u - down, down + 6.0])).astype('f')
    s = rx * axis[0] + ry * axis[1] + rz * axis[2]
    if family == 'constrict':
        return (base - p['amount_mm'] * u * np.exp(-(s / p['length_mm']) ** 2)).astype('f')
    if family == 'rupture':
        ragged = 1 + 0.22 * np.sin(1.9 * rx + 2.3 * rz + 1.0) * np.sin(2.1 * ry - 1.3 * rz)
        return np.minimum(base, r - p['radius_mm'] * u ** .5 * ragged).astype('f')        # a tear opens fast, then widens slowly
    depth = rx * into[0] + ry * into[1] + rz * into[2]                       # incise
    side = np.cross(axis, into); across = rx * side[0] + ry * side[1] + rz * side[2]
    slit = np.minimum.reduce([p['length_mm'] * u / 2 - np.abs(s), p['gap_mm'] * (0.3 + 0.7 * u) / 2 * np.clip(1 - np.abs(s) / (p['length_mm'] * u / 2 + 1e-6), 0, 1) ** .5 - np.abs(across),
                              p['depth_mm'] * u - depth, depth + 4.0])
    return np.minimum(base, -slit).astype('f')


def demo(family, u, h=0.5, alone=False):
    """A neutral test body with the primitive applied: (field to mesh, axes). A ball for surface changes, a rod for constrict."""
    axes = [np.arange(-24, 24 + h, h)] * 3
    x, y, z = np.ix_(*axes)
    ball = 14 - np.sqrt(x ** 2 + y ** 2 + z ** 2)
    if family == 'constrict':
        return field(family, np.minimum(7 - np.sqrt(x ** 2 + y ** 2), 20 - np.abs(z)), axes, u, (0, 0, 0)), axes
    if family == 'flow':
        turn = np.linspace(0, 3 * np.pi, 40); path = np.stack([10 * np.cos(turn), 10 * np.sin(turn), np.linspace(-18, 18, 40)], 1)
        return field(family, None, axes, u, path), axes
    if family in ('deposit', 'suture', 'staple', 'insert', 'deploy'):
        added = field(family, ball, axes, u, (-14, 0, 0))
        return (added if alone else np.maximum(ball, added)), axes
    if family == 'ablate':
        return field(family, ball, axes, u, (-12.5, 0, -8)), axes        # a track along the surface, not off it
    return field(family, ball, axes, u, (-14, 0, 0)), axes


def mesh_of(values, axes):
    """Vertices and faces of the 0 surface, in mm. Needs scikit-image (warehouse.deps())."""
    from skimage.measure import marching_cubes
    h = float(axes[0][1] - axes[0][0])
    values = np.array(values, 'f')
    for k in range(3):
        for end in (0, -1):
            cut = [slice(None)] * 3; cut[k] = end; values[tuple(cut)] = np.minimum(values[tuple(cut)], -h)
    v, f, *_ = marching_cubes(values, 0, spacing=(h, h, h), allow_degenerate=False)
    return (v + np.array([a[0] for a in axes])).astype('f'), f.astype('i')


def demo_mesh(family, u):
    return mesh_of(*demo(family, u))
