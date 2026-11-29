"""ingrown_master_v3.mp4: v2 with one caption changed (step 05, frames 660-809).
v2 has key frames at 0, 191, 292, 508 and 758, so the splice starts at 508: frames 0-507 are copied from v2 bit for bit,
frames 508-899 are composited again from the same plates and encoded with v2's settings, and v2's audio stream is copied.
python make_v3.py"""
import json, subprocess
from pathlib import Path
import compose

EP = compose.EP; C = compose.CACHE; K = 508
i = next(n for n, c in enumerate(compose.CUES) if c[0] == 660)
compose.CUES[i] = (660, ['이 사례에서는 재발을', '줄이기 위해 페놀을 사용했다'], '페놀', (5, 5, '페놀'))
P = compose.Program('final')
tail = C / 'v3_tail.mp4'
cmd = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-framerate', '30', '-i', '-',
       '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-video_track_timescale', '15360', str(tail)]
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
    for f in range(K, compose.N): proc.stdin.write(P.frame(f).tobytes())
    proc.stdin.close()
    if proc.wait(): raise RuntimeError('encode failed')
boxes = {f: compose.BOXES[f] for f in range(660, 810)}
S = compose.SAFE
bad = [(f, b) for f, bs in boxes.items() for b in bs if b[0] < S[0] or b[1] < S[1] or b[2] > S[2] or b[3] > S[3]]
ext = [min(b[0] for bs in boxes.values() for b in bs), min(b[1] for bs in boxes.values() for b in bs), max(b[2] for bs in boxes.values() for b in bs), max(b[3] for bs in boxes.values() for b in bs)]
(EP / 'production/caption_boxes_v3_660_809.json').write_text(json.dumps(dict(safe=S, outside=len(bad), extent=ext, boxes=boxes)))
head = C / 'v3_head.mp4'; v2 = EP / 'ingrown_master_v2.mp4'
run = lambda *a: subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', *a], check=True)
run('-i', str(v2), '-an', '-c:v', 'copy', '-frames:v', str(K), str(head))
(C / 'v3_list.txt').write_text(f"file '{head}'\nfile '{tail}'\n")
run('-f', 'concat', '-safe', '0', '-i', str(C / 'v3_list.txt'), '-i', str(v2), '-map', '0:v', '-map', '1:a', '-c', 'copy', '-movflags', '+faststart',
    '-metadata', 'title=Body Inside · 내성발톱 제거 과정', str(EP / 'ingrown_master_v3.mp4'))
print('safe-area outside', len(bad), 'extent', ext)
