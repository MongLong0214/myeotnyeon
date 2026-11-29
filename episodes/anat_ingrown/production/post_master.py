"""Checks and deliverables for ingrown_master_v2.mp4. Everything is measured on the encoded master file.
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
MASTER = EP / 'ingrown_master_v2.mp4'
N, FPS = 900, 30
TPS = 30.   # cue and event frames below are output frames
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
                     loop_step_899_to_0=round(d[-1], 3), steps_before_join=[round(x, 3) for x in d[-6:-1]], steps_after_join=[round(x, 3) for x in d[:5]],
                     dissolve_max_step={f'{a}-{b}': round(max(d[a - 1:b]), 3) for a, b in ((66, 84), (172, 188), (792, 810), (876, 894))},
                     clipped_black_max=round(float((fr.max(-1) <= 3).mean((1, 2)).max()), 4), clipped_white_max=round(float((fr.min(-1) >= 252).mean((1, 2)).max()), 4))

# 3. captions inside the kit safe area (boxes recorded by compose.py at 1080 x 1920)
boxes = json.loads((HERE / 'caption_boxes_master.json').read_text()); SAFE = (16, 180, 1064, 1500)
bad = [(int(f), b) for f, bs in boxes.items() for b in bs if b[0] < SAFE[0] or b[1] < SAFE[1] or b[2] > SAFE[2] or b[3] > SAFE[3]]
allb = np.array([b for bs in boxes.values() for b in bs])
out['safe_area'] = dict(safe=SAFE, frames_checked=len(boxes), boxes=len(allb), outside=len(bad), extent=[int(allb[:, 0].min()), int(allb[:, 1].min()), int(allb[:, 2].max()), int(allb[:, 3].max())], first_outside=bad[:3])

# 4. phone-size sheet: the master scaled to 360 x 640, one frame per caption and label
frames = [20, 130, 222, 345, 478, 606, 712, 850]
tiles = []
for f in frames:
    png = sh('ffmpeg', '-v', 'error', '-ss', f'{f / FPS:.4f}', '-i', str(MASTER), '-frames:v', '1', '-vf', 'scale=360:640:flags=lanczos', '-f', 'image2pipe', '-vcodec', 'png', '-').stdout
    import io
    tiles.append(Image.open(io.BytesIO(png)).convert('RGB'))
sheet = Image.new('RGB', (360 * len(tiles), 640))
for k, im in enumerate(tiles): sheet.paste(im, (360 * k, 0))
sheet.save(EP / 'phone_check_master_v2.png')
out['phone_sheet'] = dict(path=str(EP / 'phone_check_master_v2.png'), frames=frames, size_each='360x640')

# 5. audio on the master: loudness, true peak, and the level rise at every cue start
p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(MASTER), '-af', 'loudnorm=I=-14:TP=-1.5:print_format=json', '-f', 'null', '-'], capture_output=True, text=True)
ln = json.loads(re.search(r'\{[^{}]+"input_i"[^{}]+\}', p.stderr, re.S)[0])
pcm = np.frombuffer(sh('ffmpeg', '-v', 'error', '-i', str(MASTER), '-ac', '1', '-ar', '48000', '-f', 'f32le', '-').stdout, np.float32)
cues = json.loads((HERE / 'audio_metrics.json').read_text())['cues']
EVENTS = {('metal', 0): ('elevator enters the frame', 0), ('tissue', 14): ('elevator starts to press the fold', 10), ('tissue', 96): ('first press of the buried edge', 96),
          ('tissue', 126): ('second press', 126), ('tissue', 156): ('third press', 156), ('cloth', 196): ('needle reaches the skin', 196), ('syringe', 208): ('plunger starts', 208),
          ('cloth', 258): ('needle reaches the second site', 260), ('syringe', 268): ('plunger starts again', 266), ('metal', 304): ('elevator reaches the cuticle', 308),
          ('tissue', 313): ('cuticle starts to move back', 308), ('tissue', 342): ('elevator starts under the edge', 342), ('metal', 417): ('splitter reaches the free edge', 420),
          ('snap', 440): ('first bite closes', 440), ('snap', 472): ('second bite closes', 472), ('snap', 504): ('third bite closes', 504), ('metal', 562): ('hemostat reaches the strip', 566),
          ('clamp', 570): ('jaws close', 572), ('tissue', 580): ('strip starts to roll', 578), ('cut', 608): ('strip starts to come out', 608), ('cloth', 684): ('applicator reaches the groove', 682),
          ('tissue', 704): ('first dab', 704), ('tissue', 726): ('second dab', 726), ('tissue', 748): ('third dab', 748), ('tissue', 812): ('result section', 810)}
rows = []
for c in cues:
    key = (c['cue'], c['f0']); ev = EVENTS.get(key)
    s0 = round(c['f0'] / TPS * 48000) % len(pcm)
    hp = pcm - np.convolve(pcm, np.ones(480) / 480, 'same')            # remove the low drone before measuring
    before = float(np.sqrt(np.mean(hp[max(0, s0 - 7200):s0] ** 2)) + 1e-9); after = float(np.sqrt(np.mean(hp[s0 + 480:s0 + 7680] ** 2)) + 1e-9)
    rows.append(dict(cue=c['cue'], recording=c['recording'], cue_frame=c['f0'], event=ev[0] if ev else None, event_frame=ev[1] if ev else None,
                     offset_frames=round(c['f0'] - ev[1], 1) if ev else None, level_rise_db=round(20 * np.log10(after / before), 1)))
out['audio'] = dict(integrated_lufs=float(ln['input_i']), true_peak_dbtp=float(ln['input_tp']), lra=float(ln['input_lra']),
                    first_100ms_rms_db=round(float(20 * np.log10(np.sqrt(np.mean(pcm[:4800] ** 2)) + 1e-9)), 1), cues=rows,
                    max_abs_offset_frames=max(abs(r['offset_frames']) for r in rows if r['offset_frames'] is not None))

# 6. preview under 25 MB
prev = EP / 'preview_master_v2.mp4'
for crf in (24, 27, 30, 33):
    sh('ffmpeg', '-v', 'error', '-y', '-i', str(MASTER), '-vf', 'scale=720:1280:flags=lanczos', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-pix_fmt', 'yuv420p',
       '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(prev))
    if prev.stat().st_size < 25e6: break
out['preview'] = dict(path=str(prev), bytes=prev.stat().st_size, crf=crf, size='720x1280')

# 7. hashes
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
out['sha256'] = {p.name: sha(p) for p in (MASTER, prev, EP / 'thumbnail_v2.jpg', EP / 'sheet_master_v2.png', EP / 'description.txt') if p.exists()}
out['bytes'] = {p.name: p.stat().st_size for p in (MASTER, prev, EP / 'thumbnail_v2.jpg') if p.exists()}
(HERE / 'master_checks.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps({k: out[k] for k in ('container', 'motion', 'safe_area', 'preview', 'sha256', 'bytes')}, indent=1, ensure_ascii=False))
print(json.dumps({k: v for k, v in out['audio'].items() if k != 'cues'}))
for r in out['audio']['cues']: print(r)
