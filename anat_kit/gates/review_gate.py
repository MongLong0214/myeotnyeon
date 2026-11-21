#!/usr/bin/env python3
"""Automated strict review against anat_kit/rubric.md (verbatim).
usage: python review_gate.py EPISODE_DIR TAG [--draft] [--model opus|fable|<full id>] [--mp4 PATH] [--out DIR] [--dry-run]

Default grader is Opus (owner 2026-11-21: Fable is an occasional audit, once on the final of a measured episode, never in the loop).
Material handed to the grader (all cut from the mp4 under review, never from a frames folder):
  1 fps contact sheets, 12 full stills, the bottom of the full frame (y 1500-1920), the reviewer crops in EPISODE_DIR/items.json
  if present, the per-frame luma-difference profile, loudness, a local whisper transcript, SOURCES.md, and episode.json (only if
  its duration matches the file, so an older draft never gets a newer shot list).
The grader runs `claude -p --model <m>` with the Read tool only and structured output (--json-schema); it never edits.
Score: the gate recomputes `final` from the area scores with the rubric formula (lowest area averaged with the mean, rounded
down to 0.5). Pass = final >= the calibrated threshold for that model (thresholds.json review_gate.<model>.pass_final) and no P0.
The md5 of the mp4 is taken before and after; a file that changed during review voids the review (review 13: the file was
overwritten twice while it was being reviewed).
Writes OUT/<TAG>_review_<model>.json; exit 0 pass, 1 fail, 2 error."""
import sys, os, json, subprocess, re, hashlib, math, time
import numpy as np

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thresholds import T

args = sys.argv[1:]
def opt(name, default=None):
    return args[args.index(name) + 1] if name in args else default
E = os.path.abspath(args[0]); TAG = args[1]
MODEL = opt('--model', 'opus'); MP4 = os.path.abspath(opt('--mp4', f'{E}/{TAG}.mp4'))
OUT = os.path.abspath(opt('--out', f'{E}/gates')); DRY = '--dry-run' in args
MODE = ('a DRAFT render (reduced resolution and samples): judge noise and softness only where they make a structure or text unreadable'
        if '--draft' in args else 'the FINAL render: judge everything')
MAT = f'{OUT}/review_{TAG}'; os.makedirs(MAT, exist_ok=True)
PYW = '/Users/isaac/projects/verdict-kr/work/.venv/bin/python'
FAMILY = 'fable' if 'fable' in MODEL else ('opus' if 'opus' in MODEL else MODEL)
cfg = T['review_gate'].get(FAMILY) or T['review_gate']['opus']

def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def probe(p):
    s = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                                   'stream=width,height,nb_read_packets,r_frame_rate', '-of', 'json', p], capture_output=True, text=True).stdout)['streams'][0]
    n, d = map(int, s['r_frame_rate'].split('/')); return s['width'], s['height'], int(s['nb_read_packets']), n / d

def grab(t, out, vf=None):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', MP4, '-frames:v', '1'] + (['-vf', vf] if vf else []) + [out], check=True)
    return out

def luma_profile():
    """Mean abs luma difference between consecutive frames of the whole file (at 1/4 size)."""
    w, h = 270, 480
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', MP4, '-vf', f'scale={w}:{h},format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    a = np.frombuffer(p, np.uint8).reshape(-1, h, w).astype(np.float32)
    return np.abs(np.diff(a, axis=0)).mean((1, 2))

def loudness():
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', MP4, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    g = lambda k: (re.findall(k + r':\s+(-?[\d.]+)', r) or ['nan'])[-1]
    return {'integrated_lufs': g('I'), 'lra_lu': g('LRA'), 'true_peak_dbfs': g('Peak')}

def transcript():
    wav = f'{MAT}/audio.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', MP4, '-ac', '1', '-ar', '16000', wav], check=True)
    code = ("import mlx_whisper,json,sys;r=mlx_whisper.transcribe(sys.argv[1],path_or_hf_repo='mlx-community/whisper-small-mlx',language='ko');"
            "print(json.dumps([[round(s['start'],1),round(s['end'],1),s['text'][:200]] for s in r['segments']],ensure_ascii=False))")
    r = subprocess.run([PYW, '-c', code, wav], capture_output=True, text=True, timeout=600)
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return None

def build_material():
    W, H, nf, fps = probe(MP4); dur = nf / fps; files = []
    for s in range(math.ceil(dur / 12)):   # 1 fps contact sheets, 12 frames each (6x2 at 360x640)
        o = f'{MAT}/sheet_{s:02d}.png'
        vf = f"select='between(t,{12*s},{12*s+11.99})*not(mod(n,{round(fps)}))',scale=360:640,tile=6x2"
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', MP4, '-vf', vf, '-fps_mode', 'vfr', '-frames:v', '1', o], check=True)
        files.append((o, f'1 fps contact sheet, seconds {12*s}-{min(int(dur), 12*s+11)} (left to right, top row first; frame = second x {round(fps)})'))
    for i in range(12):
        t = (i + 0.5) * dur / 12; f = round(t * fps)
        files.append((grab(t, f'{MAT}/still_f{f:04d}.png'), f'full frame {W}x{H}, frame {f}'))
    yb = round(H * 1500 / 1920); f = round(dur * 0.9 * fps)
    files.append((grab(dur * 0.9, f'{MAT}/bottom_f{f:04d}.png', f'crop={W}:{H - yb}:0:{yb}'), f'bottom of the full frame (y 1500-1920), frame {f}'))
    it = f'{E}/items.json'   # reviewer-cited boxes from the previous round, cut from THIS mp4: claimed fixes are judged on these
    if os.path.exists(it):
        by = (json.load(open(E + '/episode.json')).get('layout', {}) if os.path.exists(E + '/episode.json') else {}).get('band_y', 470); sx = W / 1080
        for k, item in enumerate(json.load(open(it))[:8]):
            x0, y0, x1, y1 = item['box']; f = item['frame']
            o = grab(f / fps, f'{MAT}/item{k}_f{f:04d}.png', f'crop={int((x1-x0)*sx)}:{int((y1-y0)*sx)}:{int(x0*sx)}:{int((y0+by)*sx)},scale=iw*2:-1')
            files.append((o, f'reviewer crop "{item["id"]}" at frame {f}, band box {item["box"]}, enlarged 2x'))
    d = luma_profile(); runs, cur = [], []
    for i, v in enumerate(d):
        if v < 0.25: cur.append(i + 1); continue
        if len(cur) >= 10: runs.append([cur[0], cur[-1]])
        cur = []
    if len(cur) >= 10: runs.append([cur[0], cur[-1]])
    steps = sorted(((float(v), i + 1) for i, v in enumerate(d)), reverse=True)[:10]
    meas = {'frames': nf, 'fps': fps, 'duration_s': round(dur, 2), 'luma_diff_median': round(float(np.median(d)), 3),
            'largest_steps_[delta,frame]': [[round(v, 2), f] for v, f in steps],
            'near_still_runs_>=10_frames_(delta<0.25)': runs[:10],
            'per_second_mean_delta': [round(float(d[int(s*fps):int((s+1)*fps)].mean()), 2) for s in range(int(dur))],
            'loudness': loudness(), 'transcript_[start,end,text]': transcript()}
    json.dump(meas, open(f'{MAT}/measurements.json', 'w'), ensure_ascii=False, indent=1)
    ep = None
    if os.path.exists(E + '/episode.json') and abs(json.load(open(E + '/episode.json')).get('duration', 0) - dur) < 0.2: ep = E + '/episode.json'
    return files, meas, ep

ITEM = {"type": "object", "required": ["frame", "what", "box"], "properties": {"frame": {"type": "integer"}, "what": {"type": "string"}, "box": {"type": "array", "items": {"type": "number"}}}}
AREAS = ["anatomy", "cutaway", "motion", "labels", "hook", "facts", "audio"]
SCHEMA = {"type": "object", "required": ["scores", "final", "p0", "p1", "not_checked", "pass"], "properties": {
    "scores": {"type": "object", "required": AREAS, "properties": {k: {"type": "number"} for k in AREAS}},
    "final": {"type": "number"}, "p0": {"type": "array", "items": ITEM}, "p1": {"type": "array", "items": ITEM},
    "not_checked": {"type": "array", "items": {"type": "string"}}, "pass": {"type": "boolean"}}}

def rubric_final(s):
    v = [float(s[k]) for k in AREAS]; return math.floor(((min(v) + sum(v) / len(v)) / 2) * 2) / 2

def claude(prompt, schema, cwd):
    cmd = ['claude', '-p', '--model', MODEL, '--output-format', 'json', '--no-session-persistence', '--strict-mcp-config',
           '--allowedTools', 'Read', '--add-dir', E, '--add-dir', MAT, '--json-schema', json.dumps(schema),
           '--max-budget-usd', str(cfg.get('max_usd', 20))]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=cfg.get('timeout_s', 2400), cwd=cwd)
    env = json.loads(r.stdout); body = env.get('structured_output') or env.get('result', '')
    if isinstance(body, str): body = json.loads(re.search(r'\{.*\}', body, re.S).group(0))
    return dict(body), env.get('total_cost_usd') or 0

CONFIRM = {"type": "object", "required": ["items"], "properties": {"items": {"type": "array", "items": {"type": "object",
           "required": ["n", "visible", "why"], "properties": {"n": {"type": "integer"}, "visible": {"type": "boolean"}, "why": {"type": "string"}}}}}}

def confirm_p0(res):
    """Calibration rule (thresholds.json review_gate.opus.confirm_p0): every P0 is re-checked on a native-resolution crop of the cited
    frame and box (plus the neighbouring frames for pops). Opus misjudged sizes and noise on downscaled stills in calibration;
    a P0 stands only if the second look confirms it. Rejected P0s are kept in p0_rejected for the builder to see."""
    W, H, nf, fps = probe(MP4); items = []
    for n, p in enumerate(res.get('p0', [])):
        f = max(0, min(nf - 1, int(p.get('frame', 0)))); b = p.get('box') or [0, 0, 1080, 880]
        x0, y0, x1, y1 = [int(v) for v in b]; x0, y0 = max(0, x0 - 60), max(-470, y0 - 60); x1, y1 = min(1080, x1 + 60), min(1450, y1 + 60)
        sx = W / 1080; crops = []
        for g in ([f - 1, f, f + 1] if any(k in p['what'].lower() for k in ('pop', 'flash', 'strobe', 'single-frame', 'jump')) else [f]):
            g = max(0, min(nf - 1, g)); o = f'{MAT}/p0_{n}_f{g:04d}.png'
            crops.append(grab(g / fps, o, f'crop={int((x1-x0)*sx)}:{int((y1-y0)*sx)}:{int(x0*sx)}:{int((y0+470)*sx)}'))
        items.append((n, p, crops))
    if not items: return res, 0
    txt = '\n'.join(f'{n}. frame {p["frame"]}: "{p["what"]}"\n   crops (native resolution, 1:1): {", ".join(c)}' for n, p, c in items)
    prompt = f"""You are checking another reviewer's P0 findings on a 3D medical short ({MODE}). For each numbered finding, open its crop(s)
with the Read tool. They are at native resolution (1:1 pixels of the {W}x{H} file), so measure sizes here, not on downscaled sheets.
Picture defects (geometry, noise, text size, pops, occlusion): visible=true only if the defect as described is clearly present in the crop;
false if the crop contradicts it. A label caught mid scale-in/out fade is not 'unreadable' unless it stays small for >= 8 frames.
Facts, wording, rights and narration findings: the crop only shows the wording; judge the claim against {E}/SOURCES.md and the
measurements file {MAT}/measurements.json (transcript) and answer true if the finding holds there.
{txt}
Answer with JSON only: {{"items":[{{"n":0,"visible":true,"why":"..."}}]}}"""
    try: ans, cost = claude(prompt, CONFIRM, MAT)
    except Exception as ex: res['confirm_error'] = repr(ex); return res, 0
    v = {a['n']: a for a in ans.get('items', [])}
    keep, rej = [], []
    for n, p, _ in items:
        (keep if v.get(n, {}).get('visible', True) else rej).append(dict(p, confirm=v.get(n, {}).get('why', 'no answer: kept')))
    res['p0'], res['p0_rejected'] = keep, rej
    return res, cost

def main():
    if not os.path.exists(MP4): print(json.dumps({'error': 'no mp4 ' + MP4})); sys.exit(2)
    h0 = md5(MP4); files, meas, ep = build_material()
    lines = '\n'.join(f'- {p} : {what}' for p, what in files)
    prompt = open(KIT + '/rubric.md').read() + f"""

## Material (open EVERY image with the Read tool before scoring; anything you did not open goes in not_checked)
{lines}
- measurements of this exact file (per-frame luma difference on every frame, loudness, local speech-recognition transcript): {MAT}/measurements.json
- facts / sources: {E}/SOURCES.md
- shot list, captions and narration script: {ep if ep else '(omitted: the episode.json on disk belongs to a different cut; read the captions from the frames)'}
File under review: {MP4} ({meas['frames']} frames, {meas['fps']:.0f} fps, {meas['duration_s']} s), {MODE}. Coordinates: band px (1080x880, band top at y 470 of the full frame; boxes outside the band use negative or > 880 y); frame numbers are video frames.
Answer with the JSON object only."""
    open(f'{MAT}/prompt.md', 'w').write(prompt)
    if DRY: print(prompt[:3000]); sys.exit(0)
    t0 = time.time(); runs, cost = [], 0.0
    for k in range(int(opt('--runs', cfg.get('runs', 1)))):   # independent runs; calibration found +-0.75 run-to-run spread
        try:
            r1, c1 = claude(prompt, SCHEMA, MAT); cost += c1
            if cfg.get('confirm_p0'): r1, c2 = confirm_p0(r1); cost += c2
            r1['final'] = rubric_final(r1['scores']); runs.append(r1)
        except Exception as ex:
            runs.append({'error': 'grader call failed', 'exception': repr(ex)})
    h1 = md5(MP4); ok = [r for r in runs if 'scores' in r and 'error' not in r]
    res = {'runs': runs, '_model': MODEL, '_mp4': MP4, '_md5': h0, '_seconds': round(time.time() - t0), '_cost_usd': round(cost, 3)}
    if len(ok) < len(runs): res['error'] = 'a grader run failed'
    if h1 != h0: res['error'] = f'mp4 changed during review ({h0} -> {h1}); review is void'
    if ok and 'error' not in res:
        res['scores'] = {a: round(sum(r['scores'][a] for r in ok) / len(ok), 2) for a in AREAS}
        res['final'] = math.floor(sum(r['final'] for r in ok) / len(ok) * 2) / 2; res['run_finals'] = [r['final'] for r in ok]
        res['p0'] = [p for r in ok for p in r.get('p0', [])]; res['p1'] = [p for r in ok for p in r.get('p1', [])]
        res['p0_rejected'] = [p for r in ok for p in r.get('p0_rejected', [])]; res['threshold'] = cfg['pass_final']
        res['pass'] = res['final'] >= cfg['pass_final'] and not res['p0']
    else:
        res['pass'] = False
    out = f'{OUT}/{TAG}_review_{FAMILY}.json'
    json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({k: res.get(k) for k in ['final', 'run_finals', 'threshold', 'pass', 'scores', 'error', '_cost_usd', '_seconds']}, ensure_ascii=False))
    print('p0:', len(res.get('p0', [])), 'p1:', len(res.get('p1', [])), '->', out)
    sys.exit(2 if 'error' in res else (0 if res['pass'] else 1))

if __name__ == '__main__':
    main()
