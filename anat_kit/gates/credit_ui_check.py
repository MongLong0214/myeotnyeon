"""Credit readability against a Shorts mobile-UI mock. usage: python credit_ui_check.py VIDEO.mp4 EPISODE_DIR OUT.png
Mock (1080x1920): top bar y<170, right action rail x>=940 y 1000..1560, bottom title/channel block y>=1500 (x<940). The credit text boxes (comp/text_boxes.json, last entries)
must not intersect any of them and every line must be >= 28 px tall; the last frame (full credit) is composited under the mock and written to OUT.png for a human look."""
import sys, json, subprocess
from PIL import Image, ImageDraw
mp4, E, out = sys.argv[1:4]; ep = json.load(open(E + '/episode.json')); cr = ep.get('credits')
if not cr: print(json.dumps({'ok': True, 'skipped': 'no in-video credit (attribution is in description.txt, gated by description_gate.py)'})); sys.exit(0)
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mp4], capture_output=True, text=True).stdout)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(dur - 0.15), '-i', mp4, '-frames:v', '1', '/tmp/_cr_last.png'])
im = Image.open('/tmp/_cr_last.png').convert('RGBA'); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
UI = {'top bar': (0, 0, 1080, 170), 'right rail': (940, 1000, 1080, 1560), 'bottom block': (0, 1500, 940, 1920)}
for n, b in UI.items(): d.rectangle(b, fill=(255, 0, 0, 70), outline=(255, 60, 60, 200)); d.text((b[0] + 6, b[1] + 6), n, fill=(255, 255, 255, 255))
Image.alpha_composite(im, ov).convert('RGB').save(out)
tb = json.load(open(E + '/comp/text_boxes.json')); n = len(cr['lines']) if cr else 0; boxes = tb[-n:] if n else []
hit = [(b, k) for b in boxes for k, u in UI.items() if not (b[2] <= u[0] or b[0] >= u[2] or b[3] <= u[1] or b[1] >= u[3])]
small = [b for b in boxes if b[3] - b[1] < 28]
res = {'credit_boxes': boxes, 'covered_by_ui': hit, 'under_28px': small, 'fade_frames': 6, 'seconds_at_full': round((cr or {}).get('last_s', 0) - 6 / 30, 2), 'ok': bool(boxes) and not hit and not small}
print(json.dumps(res)); sys.exit(0 if res['ok'] else 1)
