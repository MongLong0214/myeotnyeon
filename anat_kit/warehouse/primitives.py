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
    'incise': dict(params={'length_mm': '2-60: length of the cut', 'depth_mm': '1-20: depth of the cut', 'gap_mm': '1-12: how far the edges part', 'sweep': '0-1: 1 cuts from the landmark\'s start toward the blade, the edges parting behind it'},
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
    'excise': dict(params={'radius_mm': '2-40: radius of the piece taken out', 'flap': '0-1: 1 cuts the round free along its top in the first half and leaves it hinged along its lower edge, to be turned back (flap_field draws it)'},
                   draws='a piece of tissue around the landmark is cut free and is gone, the cut sweeping across it (resection, removal, extraction)'),
    'trephine': dict(params={'radius_mm': '4-16: radius of the disc cut out', 'depth_mm': '2-12: thickness of the bone cut through'},
                     draws='a round window is drilled through a plate of bone: a ring is cut first, then the disc inside it is gone, leaving a clean round opening'),
    'thread': dict(params={'count': '1-96: threads placed', 'length_mm': '2-12: how deep each one reaches into the tissue', 'spread_mm': '1-16: radius of the area they cover', 'hair': '0-1: 1 lays one human hair across the area, for scale'},
                   draws='very fine flexible threads, each with tiny contacts along its tip, are laid one after another from the surface into the tissue and stay there'),
    'shatter': dict(params={'size_mm': '2-20: size of the stone before it breaks', 'count': '6-120: grains it breaks into'},
                    draws='a hard stone already lodged at the landmark is struck by focused pulses from a head held outside the body (the instrument, kept back at its focal distance); it cracks and falls apart into sand-like grains that wash away; never a cut'),
    'flow': dict(params={'radius_mm': '1-12: thickness of the stream', 'ripples': '0-6: travelling bulges along it'},
                 draws='a stream of fluid (blood, urine, acid, pus) advances along the path from its start and keeps moving; never an instrument'),
}
DEFAULTS = dict(suture=dict(length_mm=24, count=6, bite_mm=5), staple=dict(length_mm=24, count=8, bite_mm=4), insert=dict(radius_mm=2, depth_mm=12), deploy=dict(radius_mm=6, length_mm=16),
                ablate=dict(radius_mm=3, length_mm=16), excise=dict(radius_mm=7, flap=0), erode=dict(amount_mm=5, radius_mm=8), bore=dict(radius_mm=3, depth_mm=12), swell=dict(amount_mm=5, radius_mm=9), constrict=dict(amount_mm=5, length_mm=8), incise=dict(length_mm=22, depth_mm=7, gap_mm=2, sweep=0),
                rupture=dict(radius_mm=7), trephine=dict(radius_mm=12, depth_mm=7), thread=dict(count=24, length_mm=6, spread_mm=8, hair=0), deposit=dict(count=40, size_mm=2, spread_mm=10, shape='needle'), flow=dict(radius_mm=3, ripples=3), shatter=dict(size_mm=6, count=40))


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


THREAD_RADIUS = 0.03       # mm: a ribbon 0.06 mm across, a little finer than a hair (0.07); the real threads are finer still (their width is not in the sources and is not stated)
CONTACT_RADIUS = 0.07      # mm: the contact pads along a thread's tip (wider than the thread that carries them)
HAIR_RADIUS = 0.035        # mm: a human hair, 70 micrometres across (the scale a thread is shown against)
HUB = 6.5                  # mm above the surface where the threads' other ends meet: the underside of the device that seats in the skull opening


def threads(base, axes, at, axis=(0, 0, 1), into=(1, 0, 0), seed=7, **params):
    """The threads of a `thread` action, each laid from its own moment: [{born, span, path (n x 3 mm), beads (m x 3 mm), arc (n)}]. Every thread leaves the surface
    at a point near `at` (settled on `base`'s surface when the base is given), runs into the tissue along `into` with a little splay, and its other end lies
    along the surface away from the entry (opposite `axis`), rising off it like a ribbon on its way to the device. Contacts sit along the last 60 % of the part in the tissue."""
    p = dict(DEFAULTS['thread'], **params); count = int(p['count']); depth = float(p['length_mm'])
    rng = np.random.default_rng(seed); at = np.asarray(at, float); into = _unit(into)
    axis = _unit(np.asarray(axis, float) - (np.asarray(axis, float) @ into) * into); across = np.cross(into, axis)
    points = np.zeros((0, 3))
    if base is not None:
        surface = np.argwhere(np.abs(base) < 1.5 * float(axes[0][1] - axes[0][0]))
        if len(surface): points = np.stack([np.asarray(axes[k], float)[surface[:, k]] for k in range(3)], 1)
    span = min(.5, 6. / max(count, 1)); out = []
    for i in range(count):
        a, r = rng.uniform(0, 2 * np.pi), p['spread_mm'] * np.sqrt(rng.uniform(.04, 1))
        entry = at + r * (np.cos(a) * axis + np.sin(a) * across)
        if len(points): entry = points[np.argmin(((points - entry) ** 2).sum(1))]
        way = _unit(into + .07 * rng.normal(size=3))
        hub = at - into * HUB + across * .8 * (rng.random() - .5)
        run = np.linspace(0, 1, 9); sag = across * (rng.random() - .5) * 1.4
        lead_path = [hub + (entry - into * .3 - hub) * t + sag * np.sin(np.pi * t) for t in run[:-1]]
        shank = [entry + way * depth * t for t in np.linspace(0, 1, 7)]
        path = np.array(lead_path + shank)
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        entered = arc[len(lead_path)]
        beads = np.array([entry + way * depth * t for t in np.linspace(.4, 1, 8)])
        out.append(dict(born=i / count * (1 - span), span=span, path=path, beads=beads, arc=arc, entered=float(entered)))
    return out


def _tube(path, radius, sides=5):
    path = np.asarray(path, float); tangent = np.gradient(path, axis=0); tangent /= np.linalg.norm(tangent, axis=1)[:, None] + 1e-12
    ref = np.array([0, 0, 1.]) if abs(tangent[0, 2]) < .9 else np.array([1., 0, 0]); normal = np.cross(tangent[0], ref); normal /= np.linalg.norm(normal) + 1e-12
    rings = []
    for centre, t in zip(path, tangent):
        normal = normal - t * (normal @ t); normal /= np.linalg.norm(normal) + 1e-12; other = np.cross(t, normal); a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        rings.append(centre + radius * (np.cos(a)[:, None] * normal + np.sin(a)[:, None] * other))
    v = np.concatenate(rings + [path[:1], path[-1:]]); f = []
    for i in range(len(path) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            f += [(a, b, a + sides), (b, b + sides, a + sides)]
    first, last = len(path) * sides, len(path) * sides + 1      # end caps: a closed body, so that its volume is a volume (meshcheck reads volumes; an open tube's depends on where it lies)
    for k in range(sides):
        a, b = k, (k + 1) % sides; c, d = (len(path) - 1) * sides + k, (len(path) - 1) * sides + (k + 1) % sides
        f += [(first, b, a), (last, c, d)]
    return v, np.array(f, int).reshape(-1, 3)


def _bead(centre, radius, rings=5, sides=8):
    lat = np.linspace(0, np.pi, rings + 2)[1:-1]; a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    v = [centre + [0, 0, radius]] + [centre + radius * np.array([np.sin(t) * np.cos(b), np.sin(t) * np.sin(b), np.cos(t)]) for t in lat for b in a] + [centre - [0, 0, radius]]
    f = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)]
    for r in range(rings - 1):
        for k in range(sides):
            i, j = 1 + r * sides + k, 1 + r * sides + (k + 1) % sides
            f += [(i, i + sides, j), (j, i + sides, j + sides)]
    last = len(v) - 1; f += [(last, 1 + (rings - 1) * sides + (k + 1) % sides, 1 + (rings - 1) * sides + k) for k in range(sides)]
    return np.array(v), np.array(f, int)


def hair_mesh(base, axes, at, axis=(0, 0, 1), into=(1, 0, 0), seed=7, draw=1., **params):
    """(vertices, faces) of one human hair lying across the area the threads cover, laid on the surface (so a thread can be seen against it)."""
    p = dict(DEFAULTS['thread'], **params); at = np.asarray(at, float); into = _unit(into)
    axis = _unit(np.asarray(axis, float) - (np.asarray(axis, float) @ into) * into); across = np.cross(into, axis)
    line = [at + across * (t - .5) * 2.4 * p['spread_mm'] - axis * .35 * p['spread_mm'] for t in np.linspace(0, 1, 30)]
    if base is not None:
        surface = np.argwhere(np.abs(base) < 1.5 * float(axes[0][1] - axes[0][0]))
        if len(surface):
            points = np.stack([np.asarray(axes[k], float)[surface[:, k]] for k in range(3)], 1)
            line = [points[np.argmin(((points - q) ** 2).sum(1))] - into * HAIR_RADIUS * draw * .8 for q in line]
    return _tube(np.array(line), HAIR_RADIUS * draw, 6)


def thread_mesh(base, axes, u, at, axis=(0, 0, 1), into=(1, 0, 0), seed=7, draw=1., **params):
    """(vertices, faces) in mm of every thread laid by the time u (0..1): drawn at their own width, not at the grid's. Each is grown from its far end into the tissue."""
    vs, fs, offset = [], [], 0
    for t in threads(base, axes, at, axis, into, seed, **params):
        grown = min(1., max(0., (u - t['born']) / t['span']))
        if grown <= 0: continue
        reach = grown * t['arc'][-1]; n = int(np.searchsorted(t['arc'], reach, side='right'))
        if n < 2: continue
        cut = np.vstack([t['path'][:n], [np.interp(reach, t['arc'], t['path'][:, k]) for k in range(3)]]) if reach > t['arc'][n - 1] else t['path'][:n]
        parts = [_tube(cut, THREAD_RADIUS * draw)]
        for centre in t['beads']:
            end = float(np.argmin(np.linalg.norm(t['path'] - centre, axis=1)))
            if t['arc'][int(end)] <= reach: parts.append(_bead(centre, CONTACT_RADIUS * draw))
        for v, f in parts:
            vs.append(v); fs.append(f + offset); offset += len(v)
    if not vs: return np.zeros((0, 3), 'f'), np.zeros((0, 3), 'i')
    return np.concatenate(vs).astype('f'), np.concatenate(fs).astype('i')


def disc_mesh(radius, thickness, sides=64):
    """The disc a `trephine` frees, as a closed cylinder (vertices, faces) in mm: its outer face centred on the origin facing +z, the disc running to z = -thickness; the rim is rounded off a little."""
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False); c, s_ = np.cos(a), np.sin(a); bevel = min(.5, thickness / 4)
    rings = [(0., radius - bevel), (-bevel, radius), (-thickness + bevel, radius), (-thickness, radius - bevel)]
    v = [np.array([0., 0., 0.])] + [np.stack([r * c, r * s_, np.full(sides, z)], 1) for z, r in rings] + [np.array([0., 0., -thickness])]
    v = np.vstack([np.atleast_2d(x) for x in v]); f = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)]
    for ring in range(3):
        for k in range(sides):
            i, j = 1 + ring * sides + k, 1 + ring * sides + (k + 1) % sides
            f += [(i, i + sides, j), (j, i + sides, j + sides)]
    last = len(v) - 1; base = 1 + 3 * sides
    f += [(last, base + (k + 1) % sides, base + k) for k in range(sides)]
    return v.astype('f'), np.array(f, 'i')


LOCAL = ('trephine', 'ablate', 'excise', 'bore', 'rupture', 'incise', 'swell', 'erode')      # reshapes that change the base only near the landmark


def _reach(family, p, base):
    """How far from the landmark a local reshape can change the base: the cut's own extent (four radii for a bell) plus the deepest the base
    reaches inside its surface, since min(base, -cut) moves the base only where the cut comes within that depth."""
    if family in ('swell', 'erode'): return 4. * p['radius_mm']
    return sum(float(p.get(k, 0)) for k in ('length_mm', 'radius_mm', 'depth_mm', 'gap_mm')) + TREPHINE_LEAD + 10. + max(0., float(np.max(base)))


def field(family, base, axes, u, at, axis=(0, 0, 1), into=(1, 0, 0), seed=7, _boxed=False, **params):
    if family not in FAMILIES:
        raise ValueError(f'{family!r} is not a primitive family {sorted(FAMILIES)}')
    unknown = set(params) - set(FAMILIES[family]['params'])
    if unknown:
        raise ValueError(f'{family} takes {sorted(FAMILIES[family]["params"])}, got {sorted(unknown)}')
    p = dict(DEFAULTS[family], **params)
    u = float(min(1.0, max(0.0, u)))
    if family in LOCAL and base is not None and not _boxed:      # float32, and only the box around the landmark is computed: a head's skin grid is ~80M voxels (12 Dec: 10-19 GB a worker)
        out = np.array(base, 'f')
        if u == 0: return out
        reach = _reach(family, p, base); c = np.asarray(at, float)
        box = tuple(slice(*np.searchsorted(np.asarray(a), [c[k] - reach, c[k] + reach])) for k, a in enumerate(axes))
        if any(b.start >= b.stop for b in box): return out
        out[box] = field(family, out[box], [np.asarray(a)[b] for a, b in zip(axes, box)], u, at, axis=axis, into=into, seed=seed, _boxed=True, **params)
        return out
    x, y, z = np.ix_(*[np.asarray(a, 'f') for a in axes])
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
    at = np.asarray(at, 'f'); axis, into = axis.astype('f'), into.astype('f')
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
    if family == 'thread':
        out = np.full(shape, -1e3); h = float(axes[0][1] - axes[0][0])
        for t in threads(base, axes, at, axis, into, seed, **p):
            grown = min(1., max(0., (u - t['born']) / t['span']))
            if grown <= 0: continue
            reach = grown * t['arc'][-1]
            for a, b, s0, s1 in zip(t['path'][:-1], t['path'][1:], t['arc'][:-1], t['arc'][1:]):
                if s0 >= reach: break
                d, _ = _segment(x, y, z, a, b)
                out = np.maximum(out, max(THREAD_RADIUS, .75 * h) - d)      # the grid cannot hold a thread at its own width: drawn here no thinner than a voxel (thread_mesh draws the true width)
        return np.broadcast_to(out, shape).astype('f')
    if family == 'deploy':
        off = np.sqrt(np.maximum(r ** 2 - along ** 2, 0)); now = p['radius_mm'] * (0.3 + 0.7 * u)
        return np.minimum(0.8 - np.abs(off - now), p['length_mm'] * (0.8 + 0.2 * u) / 2 - np.abs(along)).astype('f')
    if family == 'shatter':      # one stone that holds for the first third, cracks, then parts into grains that drift apart (the composer animates the grains as shards; this is the warehouse's picture of it)
        out = np.full(shape, -1e3); rng = np.random.default_rng(seed); n = int(p['count']); R = p['size_mm'] / 2; at = np.asarray(at, float)
        spots = rng.normal(size=(n, 3)); spots *= (R * .8 * rng.random(n) ** (1 / 3) / (np.linalg.norm(spots, axis=1) + 1e-9))[:, None]
        grain = R * n ** (-1 / 3) * .95; apart = 1 + .08 * u + 5. * max(0., u - .33) ** 1.2      # it trembles under the first pulses before it parts
        for c in spots:
            c = at + c * apart
            out = np.maximum(out, grain - np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2))
        return np.broadcast_to(out, shape).astype('f')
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
    base = np.asarray(base, 'f')
    if u == 0:
        return base.astype('f')
    if family == 'trephine':
        down = rx * into[0] + ry * into[1] + rz * into[2]; off = np.sqrt(np.maximum(r ** 2 - down ** 2, 0)); R = p['radius_mm']
        D, lead = p['depth_mm'], TREPHINE_LEAD         # the plane the cut sinks from starts `lead` mm above the landmark, so that a bone that rises above the landmark's plane is not shaved off in the first frame
        kerf = np.minimum.reduce([(1.3 + .6 * u) - np.abs(off - R), (D + lead) * min(1., u / .6) - lead - down, down + 8.0])          # the ring goes through the plate first (a little wider as the cutter works),
        core = np.minimum.reduce([R - off, (D + lead) * min(1., max(0., (u - .55) / .3)) - lead - down, down + 8.0])                  # then the disc inside it is gone from the plate: disc_mesh draws it lifting away
        return np.minimum(base, -np.maximum(kerf, core)).astype('f')
    if family == 'swell':
        return (base + p['amount_mm'] * u * np.exp(-(r / p['radius_mm']) ** 2)).astype('f')
    if family == 'ablate':
        d, _ = _segment(x, y, z, at, at + axis * p['length_mm'] * u)
        return np.minimum(base, d - p['radius_mm'] * min(1.0, u * 8)).astype('f')
    if family == 'excise' and p.get('flap'):      # a ring cut along the arc over the top (the blade goes round it), then the disc above the hinge chord is a flap of its own
        R = p['radius_mm']; h = FLAP_HINGE * R; psi0 = float(np.arccos(-FLAP_HINGE))
        ang = np.arctan2(across, along); front = -psi0 + 2 * psi0 * min(1., u / .5)
        kerf = np.minimum.reduce([.55 - np.abs(r - R), front - ang, ang + psi0 + .05, along + h + .6])
        core = np.minimum(R - r, along + h) if u >= .5 else np.full(shape, -1e3)
        return np.minimum(base, -np.maximum(kerf, core)).astype('f')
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
    if p.get('sweep'):      # a blade drawn along the line: cut from its start (s = -length/2) to the blade at u; the edges part behind it (a lens, blunt at both ends) and stay parted
        L = p['length_mm']; run = s + L / 2; front = L * u; y = np.clip(run / L, 0, 1)
        behind = 1 - np.exp(-np.maximum(front - run, 0) / 1.0)                 # edges open over the millimetre behind the tip
        width = p['gap_mm'] / 2 * (4 * y * (1 - y) + 1e-6) ** .16 * behind
        slit = np.minimum.reduce([front - run, run + .6, width - np.abs(across), p['depth_mm'] * min(1., .25 + u * 2.) - depth, depth + 4.0])
        return np.minimum(base, -slit).astype('f')
    slit = np.minimum.reduce([p['length_mm'] * u / 2 - np.abs(s), p['gap_mm'] * (0.3 + 0.7 * u) / 2 * np.clip(1 - np.abs(s) / (p['length_mm'] * u / 2 + 1e-6), 0, 1) ** .5 - np.abs(across),
                              p['depth_mm'] * u - depth, depth + 4.0])
    return np.minimum(base, -slit).astype('f')


TREPHINE_LEAD = 5.5      # mm above the landmark at which a trephine's cut starts to sink
FLAP_HINGE = .8      # a turned flap hangs from a chord this share of the radius below the landmark


def flap_field(base, axes, at, axis, into, **params):
    """The solid piece an `excise` with flap=1 frees: `base` (the intact surface layer) inside the round and above the hinge chord. Meshed and posed by the scene; the hinge line lies
    FLAP_HINGE * radius below `at` along `axis`, across the ring's plane."""
    p = dict(DEFAULTS['excise'], **params); R = p['radius_mm']
    x, y, z = np.ix_(*[np.asarray(a, 'f') for a in axes]); at = np.asarray(at, 'f'); axis = _unit(axis).astype('f')
    rx, ry, rz = x - at[0], y - at[1], z - at[2]; r = np.sqrt(rx ** 2 + ry ** 2 + rz ** 2); s = rx * axis[0] + ry * axis[1] + rz * axis[2]
    return np.minimum.reduce([np.asarray(base, 'f'), np.broadcast_to(R - r, np.shape(base)), np.broadcast_to(s + FLAP_HINGE * R, np.shape(base))]).astype('f')


def demo(family, u, h=0.5, alone=False):
    """A neutral test body with the primitive applied: (field to mesh, axes). A ball for surface changes, a rod for constrict."""
    axes = [np.arange(-24, 24 + h, h)] * 3
    x, y, z = np.ix_(*axes)
    ball = 14 - np.sqrt(x ** 2 + y ** 2 + z ** 2)
    if family == 'constrict':
        return field(family, np.minimum(7 - np.sqrt(x ** 2 + y ** 2), 20 - np.abs(z)), axes, u, (0, 0, 0)), axes
    if family == 'trephine':      # a plate of bone, 8 mm thick and wider than the disc, cut from its outer face
        plate = np.minimum(4 - np.abs(x), 22 - np.sqrt(y ** 2 + z ** 2))
        return field(family, plate, axes, u, (-4, 0, 0), into=(1, 0, 0)), axes
    if family == 'flow':
        turn = np.linspace(0, 3 * np.pi, 40); path = np.stack([10 * np.cos(turn), 10 * np.sin(turn), np.linspace(-18, 18, 40)], 1)
        return field(family, None, axes, u, path), axes
    if family == 'shatter':
        return field(family, None, axes, u, (0, 0, 0), size_mm=8, count=40), axes
    if family in ('deposit', 'suture', 'staple', 'insert', 'deploy', 'thread'):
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
