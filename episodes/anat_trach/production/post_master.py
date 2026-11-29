"""Checks and deliverables for trach_master_v1.mp4. Everything is measured on the encoded master file.
python post_master.py"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent; EP = HERE.parent
MASTER = EP / 'trach_master_v3.mp4'; PREVIOUS = EP / 'trach_master_v2.mp4'
N, FPS = 900, 30
TPS = 21.   # animation ticks per second: cue and event frames below are on the 630-tick clock
out = {}

def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, check=True)

# 1. container
probe = json.loads(sh('ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(MASTER)).stdout)
v = next(s for s in probe['streams'] if s['codec_type'] == 'video'); a = next(s for s in probe['streams'] if s['codec_type'] == 'audio')
out['container'] = dict(video=v['codec_name'], width=v['width'], height=v['height'], fps=v['r_frame_rate'], frames=int(v['nb_frames']), duration=float(v['duration']),
                        pix_fmt=v['pix_fmt'], audio=a['codec_name'], sample_rate=int(a['sample_rate']), channels=a['channels'])

# 2. motion on the decoded master: pops, frozen stretches, dissolves, loop join
raw = sh('ffmpeg', '-v', 'error', '-i', str(MASTER), '-vf', 'scale=135:240', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-').stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, 240, 135, 3).astype(np.float32)
d = [float(np.abs(fr[(f + 1) % len(fr)] - fr[f]).mean()) for f in range(len(fr))]
med = float(np.median(d)); pops = []
for f in range(1, len(fr) - 2):
    skip = float(np.abs(fr[f + 2] - fr[f]).mean())
    if d[f] > 4 * med + 1.5 and d[f + 1] > 4 * med + 1.5 and skip < .5 * d[f]: pops.append(f + 1)
frozen = []; run = 0
for f in range(len(fr) - 1):
    run = run + 1 if d[f] < .04 else 0
    if run == 15: frozen.append(f - 14)
out['motion'] = dict(decoded_frames=len(fr), median_step=round(med, 3), max_step=round(max(d[:-1]), 3), max_step_frame=int(np.argmax(d[:-1])) + 1, pops=pops, frozen_runs=frozen,
                     loop_step_629_to_0=round(d[-1], 3), steps_before_join=[round(x, 3) for x in d[-6:-1]], steps_after_join=[round(x, 3) for x in d[:5]],
                     dissolve_max_step={f'{a}-{b}': round(max(d[a - 1:b]), 3) for a, b in ((129, 160), (246, 260), (721, 736), (743, 760), (857, 874))},
                     clipped_black_max=round(float((fr.max(-1) <= 3).mean((1, 2)).max()), 4), clipped_white_max=round(float((fr.min(-1) >= 252).mean((1, 2)).max()), 4))

# 2b. which frames differ from the previous master (decoded picture, 135 x 240)
raw0 = sh('ffmpeg', '-v', 'error', '-i', str(PREVIOUS), '-vf', 'scale=135:240', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-').stdout
f0 = np.frombuffer(raw0, np.uint8).reshape(-1, 240, 135, 3).astype(np.float32)
dv = np.abs(fr - f0).mean((1, 2, 3)); base = float(np.median(dv)); changed = np.where(dv > max(3 * base, base + .15))[0]
runs = []
for F in changed:
    if runs and F - runs[-1][1] <= 1: runs[-1][1] = int(F)
    else: runs.append([int(F), int(F)])
out['changed_vs_v2'] = dict(noise_floor=round(base, 3), threshold=round(max(3 * base, base + .15), 3), changed_frames=int(len(changed)), ranges=runs, max_diff=round(float(dv.max()), 3))

# 3. captions inside the kit safe area (boxes recorded by compose.py at 1080 x 1920)
boxes = json.loads((HERE / 'caption_boxes_master_v3.json').read_text()); SAFE = (16, 180, 1064, 1500)
bad = [(int(f), b) for f, bs in boxes.items() for b in bs if b[0] < SAFE[0] or b[1] < SAFE[1] or b[2] > SAFE[2] or b[3] > SAFE[3]]
allb = np.array([b for bs in boxes.values() for b in bs])
out['safe_area'] = dict(safe=SAFE, frames_checked=len(boxes), boxes=len(allb), outside=len(bad), extent=[int(allb[:, 0].min()), int(allb[:, 1].min()), int(allb[:, 2].max()), int(allb[:, 3].max())], first_outside=bad[:3])

# 4. phone-size sheet: the master scaled to 360 x 640, one frame per caption and label
frames = [29, 214, 307, 407, 493, 579, 671, 771, 836]
tiles = []
for f in frames:
    png = sh('ffmpeg', '-v', 'error', '-ss', f'{f / FPS:.4f}', '-i', str(MASTER), '-frames:v', '1', '-vf', 'scale=360:640:flags=lanczos', '-f', 'image2pipe', '-vcodec', 'png', '-').stdout
    import io
    tiles.append(Image.open(io.BytesIO(png)).convert('RGB'))
sheet = Image.new('RGB', (360 * len(tiles), 640))
for k, im in enumerate(tiles): sheet.paste(im, (360 * k, 0))
sheet.save(EP / 'phone_check_master_v3.png')
out['phone_sheet'] = dict(path=str(EP / 'phone_check_master_v3.png'), frames=frames, size_each='360x640')

# 5. audio on the master: loudness, true peak, and the level rise at every cue start
p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(MASTER), '-af', 'loudnorm=I=-14:TP=-1.5:print_format=json', '-f', 'null', '-'], capture_output=True, text=True)
ln = json.loads(re.search(r'\{[^{}]+"input_i"[^{}]+\}', p.stderr, re.S)[0])
pcm = np.frombuffer(sh('ffmpeg', '-v', 'error', '-i', str(MASTER), '-ac', '1', '-ar', '48000', '-f', 'f32le', '-').stdout, np.float32)
cues = json.loads((HERE / 'audio_metrics.json').read_text())['cues']
EVENTS = {('drape', 192): ('blade lowered onto the drape and skin', 192), ('incision', 198): ('blade starts the skin cut', 198), ('metal', 256): ('retractors drop in', 255),
          ('tissue', 262): ('skin edges start to part', 264), ('tissue', 322): ('strap muscles start to part', 322), ('metal', 352): ('retractors seat deeper', 352),
          ('metal', 377): ('cranial retractor enters', 376), ('tissue', 385): ('isthmus starts to move up', 385), ('incision', 432): ('blade starts the lower window cut', 432),
          ('metal', 449): ('clamp reaches the window edge', 449), ('incision', 456): ('blade starts the side and upper cuts', 456), ('tissue', 489): ('fragment starts to lift', 489),
          ('tissue', 518): ('tube poised at the window; the passage is covered by the dissolve at 520-532', 518), ('drape', 540): ('flange meets the skin', 540), ('coupling', 552): ('inner cannula starts to seat', 552),
          ('coupling', 558): ('circuit starts to connect', 557), ('tie', 578): ('tie starts to tighten', 578), ('air', 565): ('ventilation shot starts', 565)}
rows = []
for c in cues:
    key = (c['cue'], c['f0']); ev = EVENTS.get(key)
    s0 = round(c['f0'] / TPS * 48000) % len(pcm)
    hp = pcm - np.convolve(pcm, np.ones(480) / 480, 'same')            # remove the low drone before measuring
    before = float(np.sqrt(np.mean(hp[max(0, s0 - 7200):s0] ** 2)) + 1e-9); after = float(np.sqrt(np.mean(hp[s0 + 480:s0 + 7680] ** 2)) + 1e-9)
    rows.append(dict(cue=c['cue'], recording=c['recording'], cue_frame=c['f0'], event=ev[0] if ev else None, event_frame=ev[1] if ev else None,
                     offset_frames=round((c['f0'] - ev[1]) / .7, 1) if ev else None, level_rise_db=round(20 * np.log10(after / before), 1)))
out['audio'] = dict(integrated_lufs=float(ln['input_i']), true_peak_dbtp=float(ln['input_tp']), lra=float(ln['input_lra']),
                    first_100ms_rms_db=round(float(20 * np.log10(np.sqrt(np.mean(pcm[:4800] ** 2)) + 1e-9)), 1), cues=rows,
                    max_abs_offset_frames=max(abs(r['offset_frames']) for r in rows if r['offset_frames'] is not None))

# 6. preview under 25 MB
prev = EP / 'preview_master_v3.mp4'
for crf in (24, 27, 30, 33):
    sh('ffmpeg', '-v', 'error', '-y', '-i', str(MASTER), '-vf', 'scale=720:1280:flags=lanczos', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-pix_fmt', 'yuv420p',
       '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(prev))
    if prev.stat().st_size < 25e6: break
out['preview'] = dict(path=str(prev), bytes=prev.stat().st_size, crf=crf, size='720x1280')

# 7. hashes
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
out['sha256'] = {p.name: sha(p) for p in (MASTER, prev, EP / 'thumbnail.jpg', EP / 'sheet_master_v3.png', EP / 'description.txt') if p.exists()}
out['bytes'] = {p.name: p.stat().st_size for p in (MASTER, prev, EP / 'thumbnail.jpg') if p.exists()}
(HERE / 'master_checks_v3.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps({k: out[k] for k in ('container', 'motion', 'changed_vs_v2', 'safe_area', 'preview', 'sha256', 'bytes')}, indent=1, ensure_ascii=False))
print(json.dumps({k: v for k, v in out['audio'].items() if k != 'cues'}))
for r in out['audio']['cues']: print(r)
