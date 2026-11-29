"""ingrown_master_v4.mp4: v3 without the "시간 압축" line under the captions (frames 188-809).
The first frame that changes (188) lies before the first usable key frame, so the whole picture is composited again from the
same plates and encoded with the same settings. The audio stream is copied from v3 (identical to v2).
python make_v3.py"""
import json, subprocess
from pathlib import Path
import compose

EP = compose.EP; C = compose.CACHE; K = 0
i = next(n for n, c in enumerate(compose.CUES) if c[0] == 660)
compose.CUES[i] = (660, ['이 사례에서는 재발을', '줄이기 위해 페놀을 사용했다'], '페놀', (5, 5, '페놀'))
compose.SUBS = {k: v for k, v in compose.SUBS.items() if '시간 압축' not in v}   # owner order, 28 Nov: no time-compression line in the picture
assert all('시간 압축' not in t for c in compose.CUES for t in c[1]) and all('시간 압축' not in v for v in compose.SUBS.values())
P = compose.Program('final')
tail = C / 'v4_video.mp4'
cmd = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-framerate', '30', '-i', '-',
       '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-video_track_timescale', '15360', str(tail)]
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
    for f in range(K, compose.N): proc.stdin.write(P.frame(f).tobytes())
    proc.stdin.close()
    if proc.wait(): raise RuntimeError('encode failed')
boxes = {f: compose.BOXES[f] for f in range(0, 900)}
S = compose.SAFE
bad = [(f, b) for f, bs in boxes.items() for b in bs if b[0] < S[0] or b[1] < S[1] or b[2] > S[2] or b[3] > S[3]]
ext = [min(b[0] for bs in boxes.values() for b in bs), min(b[1] for bs in boxes.values() for b in bs), max(b[2] for bs in boxes.values() for b in bs), max(b[3] for bs in boxes.values() for b in bs)]
(EP / 'production/caption_boxes_v4.json').write_text(json.dumps(dict(safe=S, outside=len(bad), extent=ext, boxes=boxes)))
v3 = EP / 'ingrown_master_v3.mp4'
subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(tail), '-i', str(v3), '-map', '0:v', '-map', '1:a', '-c', 'copy', '-movflags', '+faststart',
                '-metadata', 'title=Body Inside · 내성발톱 제거 과정', str(EP / 'ingrown_master_v4.mp4')], check=True)
print('safe-area outside', len(bad), 'extent', ext)
