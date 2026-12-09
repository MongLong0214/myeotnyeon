"""Check the MP4 itself before it goes to the owner (draft send) or into an upload package (master). CEO ruling #1592 M5.

    python anat_kit/composer/deliver_check.py MOVIE.mp4 [--series-ref APPROVED.mp4]

Any miss means no delivery (exit 1). Shots come from scene changes in the played frames, freezes and one-frame jumps from every
frame at the full frame rate, caption layout from the composer's caption record (caption_boxes_<name>.json beside the movie)
compared with the approved series reference, audio from the stream itself.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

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
SILENT_DB = -60.0           # max_volume at or below this is silence
AV_TOLERANCE_S = 0.1        # audio and video durations differ by at most this
# Shorts UI safe zone (xb_youtube_playbook.md R4): the title and buttons cover the bottom band and the right-hand button column.
SAFE_BOTTOM, SAFE_RIGHT, SAFE_RIGHT_FROM = 0.20, 0.12, 0.50      # bottom band, right column width, and where that column starts (share of height): the buttons sit in the lower half
SERIES_REF = Path('/Users/isaac/worktrees/verdict-kr/factory-neuralink/.astra-work/factory/2026-12-14_04a56c/master.mp4')   # the approved Neuralink master


def probe(movie):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,duration,r_frame_rate', '-of', 'json', str(movie)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)['streams']


def shots_and_motion(movie, fps, holds=()):
    measured = continuity.measure(movie)
    misses = []
    pace = continuity.pacing(measured, fps)
    if pace['shortest_shot'] < MIN_SHOT_S:
        edges = [0, *continuity.cuts(measured), len(measured['steps']) + 1]
        short = [(a, b) for a, b in zip(edges, edges[1:]) if (b - a) / fps < MIN_SHOT_S]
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


def check(movie, series_ref=SERIES_REF):
    """Every reason `movie` may not be delivered; empty means it may."""
    movie = Path(movie); streams = probe(movie)
    video = [s for s in streams if s['codec_type'] == 'video']
    if not video: return ['no video stream']
    num, den = video[0]['r_frame_rate'].split('/'); fps = float(num) / float(den)
    side = movie.with_name(movie.stem.removesuffix('_send') + '.cuts.json')
    holds = json.loads(side.read_text()).get('holds', []) if side.exists() else []      # [[first, last], ...] frames the maker holds on purpose
    # The CTO's sheet review of the tracheostomy draft (9 Dec 2026): recognisable part, no black void, instrument on its work, visible blood.
    cache = movie.parent / 'cache'
    sheet = [f'sheet: {m}' for m in sheet_defects.check(movie, cache if (cache / 'landmarks.json').exists() else None)]
    return shots_and_motion(movie, fps, holds) + captions(movie, series_ref) + safe_zone(movie) + audio(movie, streams) + sheet


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('movie', type=Path); ap.add_argument('--series-ref', type=Path, default=SERIES_REF)
    args = ap.parse_args()
    found = check(args.movie, args.series_ref)
    print(json.dumps({'pass': not found, 'misses': found}, ensure_ascii=False, indent=1))
    sys.exit(1 if found else 0)
