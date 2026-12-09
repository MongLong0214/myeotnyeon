"""Check the MP4 itself before it goes to the owner (draft send) or into an upload package (master). CEO ruling #1592 M5.

    python anat_kit/composer/deliver_check.py MOVIE.mp4 [--series-ref APPROVED.mp4]

Any miss means no delivery (exit 1). Shots come from hard cuts and dissolves in the played frames (and the composer's .cuts.json when present), freezes and one-frame jumps from every
frame at the full frame rate, caption layout from the composer's caption record (caption_boxes_<name>.json beside the movie)
compared with the approved series reference and, from pixels, with the approved masters, audio from the stream itself.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'gates'))
import continuity
import sheet_defects

# ---- thresholds (owner's retrospective, Dec 2026: root canal and carpal tunnel went out without these) ----
MIN_SHOT_S = 0.8            # no shot shorter than this; 0.7 s fails
FREEZE_S = 1.5              # no picture standing still longer than this outside a declared hold
FREEZE_STEP = 0.15          # mean grey change per frame (0-255, 270-wide picture) below which a frame counts as unchanged
CAPTION_TOP_PX = 24         # caption box top, median, against the reference's (1080-wide coordinates)
CAPTION_CENTER_PX = 16      # caption box horizontal centre, median
CAPTION_HEIGHT_BAND = 0.10  # caption box heights (font height band) must sit within the reference's min..max widened by this share
CAPTION_WIDTH_MAX = 1.10    # widest caption box at most this times the reference's widest
# shot boundaries from the played frames (135 x 240 grey): hard cuts against the local median, dissolves as a blend of their two ends
CUT_MIN_MAD = 3.0           # mean grey change a hard cut must reach
CUT_RATIO = 4.0             # ... and this many times the median change of the frames around it (motion-heavy shots raise the bar)
CUT_LOCAL = 7               # frames each side for that median
CUT_AREA = 0.15             # share of the picture that must change (> CUT_PIXEL grey levels); a caption swap does not; letterboxed pictures change only ~40 %
CUT_PIXEL = 12.0
DISSOLVE_HALF = 8           # a frame is tested as the blend of the frames this far before and after it
DISSOLVE_MIN_MAD = 12.0     # the two ends must differ at least this much
DISSOLVE_RESID = 0.35       # the middle frame matches alpha*before + (1-alpha)*after within this share of that difference
DISSOLVE_ALPHA = (0.25, 0.75)
DISSOLVE_MIN_RUN = 3        # consecutive blend frames that make a dissolve; its boundary is the frame nearest alpha 0.5
# caption layout from pixels (shares of the frame), against the median of the approved series masters (Neuralink 12-14: top 0.161, width 0.80, 2 lines, glyph 0.043)
CAPTION_PX_EVERY_S = 0.5    # sample one frame this often
CAPTION_PX_TOP = 0.02       # median title top within this of the series median
CAPTION_PX_WIDTH = 0.06     # median title width at least the series median less this
CAPTION_PX_GLYPH = 0.12     # median glyph height within this share of the series median
CAPTION_PX_LINES = 1        # median line count within this many lines
SILENT_DB = -60.0           # max_volume at or below this is silence
AV_TOLERANCE_S = 0.1        # audio and video durations differ by at most this
# Shorts UI safe zone (xb_youtube_playbook.md R4): the title and buttons cover the bottom band and the right-hand button column.
SAFE_BOTTOM, SAFE_RIGHT, SAFE_RIGHT_FROM = 0.20, 0.12, 0.50      # bottom band, right column width, and where that column starts (share of height): the buttons sit in the lower half
SERIES_REF = Path('/Users/isaac/worktrees/verdict-kr/factory-neuralink/.astra-work/factory/2026-12-14_04a56c/master.mp4')   # the approved Neuralink master
# CEO ruling 12-09: caption layout blocks delivery only against the film's own series reference; no fallback to another series.
SERIES_REFERENCES = {'Body Inside': SERIES_REF}   # series key (matched in packet.json destination or the work dir's channel) -> approved master


def probe(movie):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,duration,r_frame_rate', '-of', 'json', str(movie)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)['streams']


def grey_frames(movie):
    cap = cv2.VideoCapture(str(movie))
    try:
        while True:
            ok, data = cap.read()
            if not ok: return
            yield cv2.cvtColor(cv2.resize(data, (135, 240), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype('float32')
    finally:
        cap.release()


def boundaries(movie):
    """Frame count, hard cuts (first frame of the new shot) and dissolves (first, middle, last frame) found in the pixels."""
    n, steps, areas, ring, blend = 0, [], [], [], []      # blend: (centre frame, alpha) for frames that are a blend of their ends
    for g in grey_frames(movie):
        if ring:
            d = np.abs(g - ring[-1]); steps.append(float(d.mean())); areas.append(float((d > CUT_PIXEL).mean()))
        ring = (ring + [g])[-(2 * DISSOLVE_HALF + 1):]; n += 1
        if len(ring) == 2 * DISSOLVE_HALF + 1:
            a, c, b = ring[0], ring[DISSOLVE_HALF], ring[-1]; d = a - b; end = float(np.abs(d).mean())
            if end >= DISSOLVE_MIN_MAD:
                alpha = float(((c - b) * d).sum() / (d * d).sum())
                if DISSOLVE_ALPHA[0] <= alpha <= DISSOLVE_ALPHA[1] and float(np.abs(c - b - alpha * d).mean()) <= DISSOLVE_RESID * end:
                    blend.append((n - 1 - DISSOLVE_HALF, alpha))
    steps = np.array(steps); cuts = []
    for k in range(len(steps)):
        local = np.median(np.r_[steps[max(0, k - CUT_LOCAL):k], steps[k + 1:k + 1 + CUT_LOCAL]]) if len(steps) > 1 else 0.0
        if steps[k] >= max(CUT_MIN_MAD, CUT_RATIO * local) and areas[k] >= CUT_AREA and steps[k] >= steps[max(k - 1, 0)] and steps[k] >= steps[min(k + 1, len(steps) - 1)]:
            cuts.append(k + 1)
    dissolves, run = [], []
    for f, alpha in blend + [(None, None)]:
        if run and (f is None or f != run[-1][0] + 1):
            # a run that straddles a hard cut is the cut seen through the window, not a dissolve
            if len(run) >= DISSOLVE_MIN_RUN and not any(run[0][0] - DISSOLVE_HALF < c <= run[-1][0] + DISSOLVE_HALF for c in cuts):
                dissolves.append((run[0][0], min(run, key=lambda r: abs(r[1] - 0.5))[0], run[-1][0]))
            run = []
        if f is not None: run.append((f, alpha))
    return n, cuts, dissolves


def recorded_boundaries(side):
    """Boundaries in the composer's edit record: an explicit 'cuts' list and the middles of its continuous shot transitions."""
    if not side or not Path(side).exists(): return None
    rec = json.loads(Path(side).read_text()); out = list(rec.get('cuts', []))
    note = rec.get('note', '')
    if 'Continuous shot transitions:' in note:
        for part in note.split('Continuous shot transitions:')[1].split(','):
            a, _, b = part.strip().partition('-')
            if a.isdigit() and b.isdigit(): out.append((int(a) + int(b)) // 2)
    return sorted(set(out))


def shot_list(movie, fps, side=None):
    """[(first frame, end frame)] of every shot. A transition that runs into the first or last frame of the movie (a fade in, or a loop
    back to the opening) is not a boundary. Recorded boundaries replace detected ones within half a second."""
    n, cuts, dissolves = boundaries(movie)
    edge = round(MIN_SHOT_S * fps)
    found = cuts + [mid for a, mid, b in dissolves if a - DISSOLVE_HALF > edge and b + DISSOLVE_HALF < n - 1 - edge]
    rec = recorded_boundaries(side)
    if rec is not None:
        rec = [r for r in rec if edge < r < n - edge]
        found = rec + [f for f in found if all(abs(f - r) > fps / 2 for r in rec)]
    edges = [0, *sorted(set(found)), n]
    return [(a, b) for a, b in zip(edges, edges[1:]) if b > a]


def shots_and_motion(movie, fps, holds=(), side=None):
    measured = continuity.measure(movie)
    misses = []
    short = [(a, b) for a, b in shot_list(movie, fps, side) if (b - a) / fps < MIN_SHOT_S]
    if short:
        misses.append(f'shot shorter than {MIN_SHOT_S} s: ' + ', '.join(f'f{a}-{b} ({(b - a) / fps:.2f} s)' for a, b in short))
    run = 0
    for k, s in enumerate(measured['steps'] + [None]):
        if s is not None and s < FREEZE_STEP: run += 1; continue
        if (run + 1) / fps > FREEZE_S:
            a, b = k - run, k          # frames a..b are the same picture
            if not any(h0 <= a and b <= h1 for h0, h1 in holds):
                misses.append(f'frozen f{a}-{b} ({(run + 1) / fps:.2f} s, longer than {FREEZE_S} s, not a declared hold)')
        run = 0
    pops = continuity.judge(measured)
    if pops: misses.append('one-frame jumps at ' + ', '.join(f"f{p['frame']}" for p in pops))
    return misses


def caption_record(movie):
    movie = Path(movie); stem = movie.stem.removesuffix('_send')
    f = movie.parent / f'caption_boxes_{stem}.json'
    if not f.exists(): return None
    boxes = json.loads(f.read_text())
    return [b[0] for b in boxes.values() if b]          # the caption title box is the first box drawn on each frame


def layout(boxes):
    a = np.array(boxes, float)
    return dict(top=float(np.median(a[:, 1])), center=float(np.median((a[:, 0] + a[:, 2]) / 2)), heights=(a[:, 3] - a[:, 1]), width=float((a[:, 2] - a[:, 0]).max()))


def captions(movie, reference):
    got, ref = caption_record(movie), caption_record(reference)
    if ref is None: return [f'series reference has no caption record (caption_boxes_*.json beside {reference})']
    if not got: return [f'no caption record beside {movie} (caption_boxes_{Path(movie).stem.removesuffix("_send")}.json)']
    g, r = layout(got), layout(ref)
    misses = []
    if abs(g['top'] - r['top']) > CAPTION_TOP_PX: misses.append(f"caption top {g['top']:.0f} px vs series {r['top']:.0f}")
    if abs(g['center'] - r['center']) > CAPTION_CENTER_PX: misses.append(f"caption centre {g['center']:.0f} px vs series {r['center']:.0f}")
    lo, hi = r['heights'].min() * (1 - CAPTION_HEIGHT_BAND), r['heights'].max() * (1 + CAPTION_HEIGHT_BAND)
    out = g['heights'][(g['heights'] < lo) | (g['heights'] > hi)]
    if len(out): misses.append(f'caption height {out.min():.0f}-{out.max():.0f} px outside the series band {lo:.0f}-{hi:.0f}')
    if g['width'] > r['width'] * CAPTION_WIDTH_MAX: misses.append(f"caption width {g['width']:.0f} px vs series max {r['width']:.0f}")
    return [f'caption: {m}' for m in misses]


def frame_caption(bgr):
    """Title caption from pixels: white or yellow glyphs touching a dark outline in the top 45 %, lines at least 35 % of the width
    (a chapter badge is narrower). Returns top, width and glyph height as shares of the frame, and the line count; None when there is none."""
    H, W = bgr.shape[:2]; h, s, v = cv2.split(cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV))
    glyph = ((v > 200) & (s < 60)) | ((h >= 15) & (h <= 35) & (s > 110) & (v > 180))
    dark = cv2.dilate((v < 70).astype('uint8'), np.ones((5, 5), 'uint8')) > 0
    m = (glyph & dark)[:int(H * 0.45)]
    rows = m.sum(1) >= max(3, 0.01 * W)
    spans, start = [], None
    for y, r in enumerate(list(rows) + [False]):
        if r and start is None: start = y
        if not r and start is not None:
            if spans and start - spans[-1][1] <= 0.002 * H: spans[-1][1] = y
            else: spans.append([start, y])
            start = None
    lines = []
    for a, b in spans:
        cols = np.where(m[a:b].sum(0) >= 2)[0]
        if b - a >= 0.012 * H and cols[-1] - cols[0] >= 0.35 * W: lines.append((a, b, cols[0], cols[-1]))
    if not lines: return None
    block = [lines[0]] + [l for l, p in zip(lines[1:], lines) if l[0] - p[1] < p[1] - p[0]]
    return dict(top=block[0][0] / H, width=(max(l[3] for l in block) - min(l[2] for l in block)) / W, lines=len(block),
                glyph=float(np.median([l[1] - l[0] for l in block])) / H)


def pixel_layout(movie):
    """Median caption layout over frames sampled every CAPTION_PX_EVERY_S, and the share of samples that showed a caption."""
    cap = cv2.VideoCapture(str(movie)); every = max(1, round((cap.get(cv2.CAP_PROP_FPS) or 30) * CAPTION_PX_EVERY_S)); i, got, seen = 0, [], 0
    try:
        while cap.grab():
            if i % every == 0:
                ok, data = cap.retrieve(); seen += 1
                r = frame_caption(cv2.resize(data, (540, round(540 * data.shape[0] / data.shape[1])), interpolation=cv2.INTER_AREA)) if ok else None
                if r: got.append(r)
            i += 1
    finally:
        cap.release()
    if not got: return None
    return {k: float(np.median([g[k] for g in got])) for k in ('top', 'width', 'lines', 'glyph')} | dict(coverage=len(got) / max(seen, 1))


def series_of(movie):
    """The SERIES_REFERENCES key for the film: packet.json destination, else a 'channel' in packet.json or episode.json beside the movie."""
    texts = []
    for name, keys in (('packet.json', ('destination', 'channel')), ('episode.json', ('channel',))):
        f = Path(movie).parent / name
        if f.exists():
            try: data = json.loads(f.read_text())
            except ValueError: continue
            texts += [str(data.get(k, '')) for k in keys]
    norm = lambda t: t.lower().replace(' ', '').replace('_', '').replace('-', '')
    return next((key for t in texts for key in SERIES_REFERENCES if t and norm(key) in norm(t)), None)


def caption_pixels(movie, masters):
    """The movie's pixel caption layout against the median of the approved masters."""
    refs = [l for l in (pixel_layout(m) for m in masters if Path(m).exists()) if l]
    if not refs: return ['caption pixels: no approved series master readable']
    r = {k: float(np.median([l[k] for l in refs])) for k in ('top', 'width', 'lines', 'glyph')}
    g = pixel_layout(movie)
    if g is None: return ['caption pixels: no caption found in the picture']
    misses = []
    if abs(g['top'] - r['top']) > CAPTION_PX_TOP: misses.append(f"top {g['top']:.3f} of height vs series {r['top']:.3f}")
    if g['width'] < r['width'] - CAPTION_PX_WIDTH: misses.append(f"width {g['width']:.2f} of frame vs series {r['width']:.2f}")
    if abs(g['glyph'] / r['glyph'] - 1) > CAPTION_PX_GLYPH: misses.append(f"glyph height {g['glyph']:.3f} of height vs series {r['glyph']:.3f}")
    if abs(g['lines'] - r['lines']) > CAPTION_PX_LINES: misses.append(f"{g['lines']:.0f} lines vs series {r['lines']:.0f}")
    return [f'caption pixels: {m}' for m in misses]


def safe_zone(movie, width=1080, height=1920):
    """Caption boxes (1080 x 1920 coordinates) that enter the bottom band or the right-hand button column."""
    boxes = caption_record(movie)
    if not boxes: return []
    a = np.array(boxes, float)
    low = a[a[:, 3] > height * (1 - SAFE_BOTTOM)]; right = a[(a[:, 2] > width * (1 - SAFE_RIGHT)) & (a[:, 3] > height * SAFE_RIGHT_FROM)]
    out = []
    if len(low): out.append(f'safe zone: {len(low)} caption frames reach the bottom {SAFE_BOTTOM:.0%} (lowest edge {low[:, 3].max():.0f} px of {height})')
    if len(right): out.append(f'safe zone: {len(right)} caption frames reach the right {SAFE_RIGHT:.0%} (right edge {right[:, 2].max():.0f} px of {width})')
    return out


def audio(movie, streams):
    video = [s for s in streams if s['codec_type'] == 'video']; sound = [s for s in streams if s['codec_type'] == 'audio']
    if not sound: return ['audio: no audio stream']
    misses = []
    v, a = float(video[0].get('duration', 0)), float(sound[0].get('duration', 0))
    if abs(v - a) > AV_TOLERANCE_S: misses.append(f'audio: {a:.2f} s against video {v:.2f} s')
    err = subprocess.run(['ffmpeg', '-v', 'info', '-nostats', '-i', str(movie), '-map', '0:a:0', '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
    peak = [float(line.split('max_volume:')[1].split()[0]) for line in err.splitlines() if 'max_volume:' in line]
    if not peak or peak[0] <= SILENT_DB: misses.append(f"audio: silent (max {peak[0] if peak else 'unknown'} dB)")
    return misses


def judge(movie, series_ref=None):
    """{'misses': reasons `movie` may not be delivered, 'review': caption-layout items a person must look at because the film's series has
    no approved reference}. `series_ref` overrides the series lookup."""
    movie = Path(movie); streams = probe(movie)
    video = [s for s in streams if s['codec_type'] == 'video']
    if not video: return dict(misses=['no video stream'], review=[])
    num, den = video[0]['r_frame_rate'].split('/'); fps = float(num) / float(den)
    side = movie.with_name(movie.stem.removesuffix('_send') + '.cuts.json')
    holds = json.loads(side.read_text()).get('holds', []) if side.exists() else []      # [[first, last], ...] frames the maker holds on purpose
    # The CTO's sheet review of the tracheostomy draft (9 Dec 2026): recognisable part, no black void, instrument on its work, visible blood.
    cache = movie.parent / 'cache'
    sheet = [f'sheet: {m}' for m in sheet_defects.check(movie, cache if (cache / 'landmarks.json').exists() else None)]
    ref = series_ref or SERIES_REFERENCES.get(series_of(movie))
    layout_items = (captions(movie, ref) + caption_pixels(movie, [ref])) if ref else []
    review = [] if ref else ['caption layout: manual review needed (no approved reference for this series)']
    return dict(misses=shots_and_motion(movie, fps, holds, side) + layout_items + safe_zone(movie) + audio(movie, streams) + sheet, review=review)


def check(movie, series_ref=None):
    """Every reason `movie` may not be delivered; empty means it may. Review items do not block."""
    return judge(movie, series_ref)['misses']


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('movie', type=Path); ap.add_argument('--series-ref', type=Path, help='approved master to compare captions with (default: the series reference)')
    args = ap.parse_args()
    v = judge(args.movie, args.series_ref)
    print(json.dumps({'pass': not v['misses'], 'misses': v['misses'], 'review': v['review']}, ensure_ascii=False, indent=1))
    sys.exit(1 if v['misses'] else 0)
