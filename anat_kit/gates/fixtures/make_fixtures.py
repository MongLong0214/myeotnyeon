"""Regenerates the regression fixtures: inputs that MUST make their check fail. usage: python make_fixtures.py (writes next to this file). Synthetic on purpose: no media is committed."""
import json, os, numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
def w(rel, obj):
    p = os.path.join(H, rel); os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(obj, open(p, 'w'))
# caption truth: caption claims the curve changes by >= 15 deg but the pose is the same
ep = {'beats': [{'t0': 0, 't1': 1, 'cap': [['x', [255, 255, 255]]], 'evidence': [{'type': 'pose_delta', 'joints': [0, 1, 2], 'f0': 0, 'f1': 10, 'min_deg': 15}]}], 'labels': []}
w('caption-claims-something-not-shown/episode.json', ep); w('caption-claims-something-not-shown/pose_dump.json', {str(f): [1, 1, 1, 0, 0, 0, 0, 0] for f in range(11)}); w('caption-claims-something-not-shown/scene_dump.json', {})
# ending claims ear/shoulder but the shoulder anchor is outside the band
ep2 = {'beats': [{'t0': 0, 't1': 1, 'cap': [['x', [255, 255, 255]]], 'evidence': [{'type': 'anchors_visible', 'anchors': ['A_Ear', 'A_Acro'], 'frames': [5]}]}], 'labels': []}
w('ear-shoulder-not-in-frame/episode.json', ep2); w('ear-shoulder-not-in-frame/label_pos.json', {'5': {'A_Ear': [0.5, 0.3], 'A_Acro': [0.7, 1.4]}}); w('ear-shoulder-not-in-frame/pose_dump.json', {}); w('ear-shoulder-not-in-frame/scene_dump.json', {})
# subject too small: a 350x600 subject in a 1080x800 band
os.makedirs(os.path.join(H, 'subject-too-small/frames'), exist_ok=True)
for i in range(30):
    a = np.zeros((800, 1080, 4), np.uint8); a[100:700, 360:710] = (200, 190, 170, 255); Image.fromarray(a).save(os.path.join(H, 'subject-too-small/frames/f_%04d.png' % i))
# rigid bend: whole rotation in one joint
w('rigid-bend/pose_dump.json', {str(f): [60, 0, 0, 0, 0, 0, 0, 0] for f in range(5)})
# leader lines crossing: two callouts whose leaders cross
w('leader-lines-crossing/episode.json', {'beats': [], 'labels': [{'id': 'a', 'kind': 'callout', 'anchor': 'A', 'f0': 0, 'f1': 9, 'dx': 260, 'dy': -150}, {'id': 'b', 'kind': 'callout', 'anchor': 'B', 'f0': 0, 'f1': 9, 'dx': -260, 'dy': -150}]})
w('leader-lines-crossing/label_pos.json', {'3': {'A': [0.40, 0.60], 'B': [0.60, 0.50]}})
# the fixture above must trip the *raw offsets*: checks.leaders_cross applies the same auto-layout as labels2d, so also give a raw variant
w('leader-lines-crossing/label_pos_raw.json', {'3': {'A': [0.40, 0.60], 'B': [0.60, 0.50]}})
# unreadable small text
w('unreadable-small-text/episode.json', {'beats': [], 'labels': [{'id': 'n', 'kind': 'note', 'size': 24, 'f0': 0, 'f1': 9, 'text': 'x'}, {'id': 'c', 'kind': 'callout', 'size': 40, 'f0': 0, 'f1': 9, 'text': 'x'}]})
print('fixtures written')
# dead time: 4 s of identical frames with no declared event
os.makedirs(os.path.join(H, 'dead-time-no-event/frames'), exist_ok=True)
for i in range(120):
    a = np.zeros((800, 1080, 4), np.uint8); a[100:700, 200:900] = (180, 170, 150, 255); Image.fromarray(a).save(os.path.join(H, 'dead-time-no-event/frames/f_%04d.png' % i))
w('dead-time-no-event/episode.json', {'beats': [{'t0': 0, 't1': 4}], 'labels': []})
