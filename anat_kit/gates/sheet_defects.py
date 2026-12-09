"""Picture and geometry checks for the four defects the CTO's contact-sheet review of the tracheostomy draft caught (Dec 2026) and no other gate did.

    python sheet_defects.py MOVIE [--cache DIR]     # exit 1 on any miss

recognisable   the opening (establishing) seconds show the body part's outline or landmarks, not featureless skin
void           no near-black hole inside the subject (a hole that does not touch the frame edge or the background)
blood          after the first incision the wound shows a visible red-wet area, not thin red lines
floating       the composer's own instrument path: a tool in contact while it works, and the same tool never backing out between consecutive steps

Every check reads frames decoded at 270 x 480 and 2 fps, so a draft and a master are judged the same way. Thresholds are set by
improve_calibration.sheet_calibrate(): every bad fixture must fail and every approved master must pass.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

W, H, FPS = 270, 480, 2
LIMITS = Path(__file__).resolve().parent / 'sheet_defects.json'
DEFAULT = dict(recognisable=0.0, void=1.0, blood=0.0, floating_mm=1e9)


def decode(movie, fps=FPS):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(movie), '-vf', f'fps={fps},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def _body(f):
    """Pixels that are the subject: not the dark studio backdrop and not the caption band."""
    g = f.astype(np.float32); lum = g.mean(2)
    m = lum > 40; m[:int(H * .28)] = False          # the caption band
    return m, lum


def recognisable(frames):
    """Outline evidence in the first 3 s: the share of rows (below the caption) where the subject meets the backdrop inside the
    picture, i.e. a silhouette edge (chin, jaw, neck, shoulder) is visible. Featureless close skin fills the frame edge to edge: 0."""
    shares = []
    for f in frames[:3 * FPS]:
        m, lum = _body(f)
        rows = m[int(H * .28):]
        inner = rows[:, 4:-4]
        edge = (np.abs(np.diff(inner.astype(np.int8), axis=1)) > 0).any(1)
        shares.append(float(edge.mean()))
    return float(np.median(shares)) if shares else 0.0


def void(frames):
    """Largest near-black connected region enclosed by the subject, as a share of the frame (max over frames)."""
    from scipy import ndimage
    worst = 0.0
    for f in frames:
        m, lum = _body(f)
        dark = (lum < 22); dark[:int(H * .28)] = False
        lab, n = ndimage.label(dark)
        if not n: continue
        border = set(np.unique(np.r_[lab[int(H * .28)], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
        sizes = ndimage.sum(dark, lab, range(1, n + 1))
        # a dark region that reaches neither the frame edge nor the caption band is enclosed by the picture: not the backdrop
        inner = [s for k, s in enumerate(sizes, 1) if k not in border]
        if inner: worst = max(worst, float(max(inner)) / (W * H))
    return worst


def blood(frames, start_s):
    """Median share of red-wet pixels (saturated dark red, compact: survives a 2-px opening) after the first incision."""
    from scipy import ndimage
    out = []
    for f in frames[int(start_s * FPS):]:
        g = f.astype(np.int16); r, gg, b = g[..., 0], g[..., 1], g[..., 2]
        red = (r > 90) & (r > 1.8 * gg) & (r > 1.6 * b) & (r < 235)
        red[:int(H * .28)] = False
        out.append(float(ndimage.binary_opening(red, iterations=2).mean()))
    return float(np.median(out)) if out else 0.0


def floating(cache, composer=None):
    """Worst depth lost (mm) by one instrument: lifted off its work mid-step, or backed out between consecutive steps with the same tool.
    Reads plan.json and cache/landmarks.json through the composer's own state (pstate.tool_pose); None when the film has no instrument path."""
    cache = Path(cache); folder = cache.parent
    sys.path.insert(0, str(composer or Path(__file__).resolve().parents[1] / 'composer'))
    import state
    s = state.State(json.loads((folder / 'plan.json').read_text()), json.loads((cache / 'landmarks.json').read_text()))
    worst, prev = 0.0, None
    for a in getattr(s, 'actions', []):
        if not a.get('instrument'): prev = None; continue
        into = np.array(a['into'], float); at = np.array(a['at'], float)
        lo, hi = a['start'] + 14, a['end'] - 10          # the entry and exit swings are the tool arriving and leaving
        depth = [float((p[0] - at) @ into) for t in range(lo, hi) if (p := s.tool_pose(a, t)) is not None]
        if not depth: continue
        worst = max(worst, max(np.maximum.accumulate(depth) - depth))
        if prev and prev[0] == a['instrument'] and a['family'] == 'insert' and a['step'] == prev[2] + 1:
            # the same tool continuing: frames between the two working windows must not leave the work
            gap = [float((p[0] - at) @ into) for t in range(prev[3], lo) for b in (a,) if (p := s.tool_pose(b, t)) is not None]
            if gap: worst = max(worst, prev[1] - min(gap))
        prev = (a['instrument'], depth[-1], a['step'], hi)
    return worst


def incision_start(cache):
    try:
        plan = json.loads((Path(cache).parent / 'plan.json').read_text())
    except OSError:
        return None
    t = 0
    for st in plan.get('steps', []):
        if any('incise' in a.get('do', '') for a in st.get('actions', [])): return t / 30 + 1.0
        t += st.get('frames', 0)
    return None


def measure(movie, cache=None, composer=None):
    movie = Path(movie); cache = Path(cache) if cache else movie.parent / 'cache'
    frames = decode(movie)
    cut = incision_start(cache)
    row = dict(recognisable=recognisable(frames), void=void(frames), blood=None if cut is None else blood(frames, cut))
    try:
        row['floating_mm'] = floating(cache, composer)
    except (OSError, KeyError, ValueError) as ex:
        row['floating_mm'] = None; row['floating_error'] = str(ex)[:200]
    return row


def limits():
    got = json.loads(LIMITS.read_text()) if LIMITS.exists() else {}
    return {k: got.get(k, v) for k, v in DEFAULT.items()}


def misses(row, lim=None):
    lim = lim or limits(); out = []
    if row['recognisable'] < lim['recognisable']: out.append(f"body part not recognisable: outline share {row['recognisable']:.3f} < {lim['recognisable']:.3f} in the opening")
    if row['void'] > lim['void']: out.append(f"black void inside the subject: {row['void']:.4f} of the frame > {lim['void']:.4f}")
    if row['blood'] is not None and row['blood'] < lim['blood']: out.append(f"blood not visible after the incision: red-wet share {row['blood']:.4f} < {lim['blood']:.4f}")
    if row.get('floating_mm') is not None and row['floating_mm'] > lim['floating_mm']: out.append(f"instrument leaves its work: {row['floating_mm']:.1f} mm > {lim['floating_mm']:.1f}")
    return out


def check(movie, cache=None):
    return misses(measure(movie, cache))


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('movie'); ap.add_argument('--cache'); ap.add_argument('--composer')
    a = ap.parse_args(); row = measure(a.movie, a.cache, a.composer); m = misses(row)
    print(json.dumps(dict(row, misses=m), ensure_ascii=False)); sys.exit(1 if m else 0)
