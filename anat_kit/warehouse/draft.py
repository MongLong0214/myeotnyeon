"""Smoke draft: a registered subject set with one registered primitive acting on it, 270 x 480, a few seconds.

    python anat_kit/warehouse/draft.py SET PRIMITIVE [--between 0 1] [--frames 90] [--param count=60 ...]

It proves the parts work together (the set's meshes become the field the primitive acts on, at a landmark measured from
them). It is not a film: no captions, no sound, no cutaway, and the approved bar has not judged it. Only deposit and flow
are drafted on bone sets, because they add a body; the other families reshape the tissue they are given.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import primitives
import warehouse as W


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('set'); parser.add_argument('primitive'); parser.add_argument('--between', type=int, nargs=2, default=(0, 1))
    parser.add_argument('--frames', type=int, default=90); parser.add_argument('--param', action='append', default=[])
    args = parser.parse_args()
    record = W.manifest()
    subject, action = record['assets'][args.set], record['primitives'][args.primitive]
    if action['family'] not in ('deposit', 'flow'):
        sys.exit(f"{args.primitive} is a {action['family']}: it reshapes tissue, and this draft has only the set's own meshes to reshape")
    params = {k: (float(v) if v.replace('.', '').isdigit() else v) for k, v in (p.split('=') for p in args.param)}
    W.deps()
    import trimesh
    import sections
    from scipy import ndimage
    from scipy.spatial import cKDTree
    folder = W.STORE / 'assets' / args.set
    parts = [np.load(folder / f'part{i}.npz') for i in range(len(subject['objects']))]
    a, b = (parts[i]['v'] for i in args.between)
    distance, nearest = cKDTree(b).query(a)
    at = (a[distance.argmin()] + b[nearest[distance.argmin()]]) / 2                      # landmark between:A:B, the narrowest point of the gap
    reach = float(params.get('spread_mm', primitives.DEFAULTS[action['family']].get('spread_mm', 10))) + 8
    axes = [np.arange(c - reach, c + reach, 0.4, dtype='f') for c in at]
    base = np.maximum.reduce([ndimage.gaussian_filter(sections.sdf_mesh(trimesh.Trimesh(p['v'], p['f'], process=False), axes), 0.6) for p in parts])
    out = W.STORE / 'drafts' / f'{args.set}__{args.primitive}'; out.mkdir(parents=True, exist_ok=True)
    still = [dict(file=str(folder / f'part{i}.npz'), tissue=tissue) for i, tissue in enumerate(subject['normalised']['slots'].values())]
    frames = []
    for k in range(args.frames):
        values = primitives.field(action['family'], base, axes, (k + 1) / args.frames, at, **params)
        frame = list(still)
        if (values > 0).any():
            v, f = primitives.mesh_of(values, axes)
            np.savez_compressed(out / f'{k:04d}.npz', v=v, f=f)
            frame.append(dict(file=str(out / f'{k:04d}.npz'), tissue='deposit' if action['family'] == 'deposit' else 'fluid'))
        frames.append(frame)
    smoke = W.smoke_render(f'draft_{args.set}__{args.primitive}', frames, spp=12)
    movie = out / 'draft.mp4'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', f'color=0x101216:s=270x480:r=30', '-framerate', '30', '-i', str(W.STORE / 'smoke' / f'draft_{args.set}__{args.primitive}' / '%04d.png'),
                    '-filter_complex', '[0][1]overlay=shortest=1', '-pix_fmt', 'yuv420p', str(movie)], check=True)
    print(movie, f"{args.frames} frames, last frame coverage {smoke['coverage']}, edge pixels {smoke['edge_pixels']}")


if __name__ == '__main__':
    main()
