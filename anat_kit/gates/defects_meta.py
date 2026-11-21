#!/usr/bin/env python3
"""META-GATE. usage: python defects_meta.py  -> exit 1 (the build fails) if any defect class in defects.yaml
 (1) lacks an enforcement, or (2) is enforced by a gate whose regression fixture does not FAIL that gate, or (3) is a runbook check without its id in RUNBOOK.md, a crop fixture
 name and a justification (>= 30 chars) of why it is not automated, or (4) is a schema constraint whose key is absent from anat_kit/schema/episode.schema.json, or (5) is an alias
 of a class that does not exist; and (6) if the threshold lock (gates/thresholds.py) is broken.
 Gate check 'media' runs the fixture's check.json (media_checks.py / thresholds.py; fixtures from real drafts via fixtures/make_real_fixtures.py).
Rule (RUNBOOK 'Defect registry'): after every review each new P0/P1 maps to an existing class (and that class's check is fixed) or creates a new class with its enforcement BEFORE the next draft renders."""
import sys, os, json, subprocess, yaml, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checks
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = K + '/gates/fixtures/'; B = '/Applications/Blender.app/Contents/MacOS/Blender'
J = lambda p: json.load(open(p))
FIX = {   # check name -> function(fixture_dir) -> ok (True = the check PASSED, which is wrong for a fixture)
 'caption_truth': lambda d: checks.caption_truth(J(d + '/episode.json'), J(d + '/pose_dump.json'), J(d + '/scene_dump.json'), J(d + '/label_pos.json') if os.path.exists(d + '/label_pos.json') else None)[0],
 'subject_size': lambda d: checks.subject_size(d + '/frames', step=5)[0],
 'rigid_bend': lambda d: checks.rigid_bend(J(d + '/pose_dump.json'), [0, 1, 2, 3, 4, 5], [0, 1, 2, 3, 4])[0],
 'leaders_cross': lambda d: checks.leaders_cross({'beats': [], 'labels': [dict(l, dx=l['dx'], dy=l['dy']) for l in J(d + '/episode.json')['labels']]}, J(d + '/label_pos.json'), auto=False)[0],
 'text_size': lambda d: checks.text_size(J(d + '/episode.json'))[0],
 'dead_time': lambda d: checks.dead_time(d + '/frames', J(d + '/episode.json'))[0],
 'visibility_windows': lambda d: checks.visibility_windows(J(d + '/scene_dump.json'), {k: [(0, 135)] for k in J(d + '/scene_dump.json')}, nf=300)[0],
 'steady_glow': lambda d: checks.steady_glow(J(d + '/scene_dump.json'), 'MuscleGlow', (0, 99))[0],
 'pose_ratio': lambda d: checks.caption_truth({'beats': [{'cap': [1], 'evidence': [{'type': 'pose_ratio', 'joints': [0, 1, 2, 3, 4, 5], 'f_c': 380, 'f_rev': 510, 'min_ratio': 0.9}]}]}, J(d + '/pose_dump.json'), {})[0],
 'anchors_apart': lambda d: checks.caption_truth({'beats': [{'cap': [1], 'evidence': [{'type': 'anchors_apart', 'a': 'A_Ear', 'b': 'A_Acro', 'frames': [9], 'min_dy': 0.2}]}]}, {}, {}, J(d + '/label_pos.json'))[0],
 'red_contact': lambda d: checks.red_contact(d + '/frames', 0, 10, 150)[0],
 'labels_anchored': lambda d: checks.labels_anchored(J(d + '/episode.json'))[0],
 'label_beat_alignment': lambda d: checks.label_beat_alignment(J(d + '/episode.json'))[0],
 'audio_fit': lambda d: checks.audio_fit(J(d + '/sfx_report.json'))[0],
 'opening_event': lambda d: checks.opening_event(d + '/frames', at=12)[0],
 'labels_clear_of_anchors': lambda d: checks.labels_clear_of_anchors(J(d + '/episode.json'), J(d + '/label_pos.json'), ['A_Contact', 'A_C56', 'A_Root'])[0],
 'marker_present': lambda d: checks.caption_truth({'beats': [{'cap': [1], 'evidence': [{'type': 'object_scale', 'object': 'EarMarker', 'f': 950, 'radius_mm': 11, 'min_mm': 8}]}]}, {}, J(d + '/scene_dump.json'))[0],
 'audio_balance': lambda d: checks.audio_balance(d + '/sfx.wav')[0],
 'layout_uses_height': lambda d: checks.layout_uses_height(J(d + '/episode.json'))[0],
 'anchors_aligned': lambda d: checks.caption_truth(J(d + '/episode.json'), {}, {}, J(d + '/label_pos.json'))[0],
 'dump_change': lambda d: checks.caption_truth(J(d + '/episode.json'), {}, J(d + '/scene_dump.json'))[0],
 'plumb_projected': lambda d: checks.plumb_projected(J(d + '/label_pos.json'), 900, 900)[0],
 'plumb_drawn': lambda d: checks.plumb_drawn(J(d + '/plumb_draw.json'), J(d + '/label_pos.json'), None, 900, 900)[0],
 'frame_cadence': lambda d: checks.cadence_ok(J(d + '/deltas.json'))[0],
 'narration_wer': lambda d: checks.narration_wer([tuple(x) for x in J(d + '/pairs.json')])[0],
 'narration_sync': lambda d: checks.narration_sync(J(d + '/lines.json'), J(d + '/beats.json'))[0],
 'labels_clear_of_dots': lambda d: checks.labels_clear_of_dots(J(d + '/episode.json'))[0],
 'audio_beat_balance': lambda d: checks.audio_beat_balance(d + '/sfx.wav', [(0, 3), (3, 6)])[0],
 'penetration_gate': lambda d: not any(json.load(open('/tmp/_pen.json'))['violations'] == [] for _ in [subprocess.run([B, '-b', d + '/scene.blend', '-P', K + '/gates/penetration_gate.py', '--', '/tmp/_pen.json', d + '/pairs.json'], capture_output=True)]),
}
def media(d):
    """Fixture dirs from make_real_fixtures.py: check.json names a media_checks function (or threshold_lock) and its arguments."""
    import media_checks, thresholds
    j = J(d + '/check.json'); args = [os.path.join(d, a) if isinstance(a, str) and os.path.exists(os.path.join(d, a)) else a for a in j['args']]
    if j['fn'] == 'threshold_lock': return not thresholds.lock_errors(*args)
    if j['fn'] in ('rim_bevel', 'no_3d_text', 'caption_evidence', 'on_screen_wording', 'caption_reading_speed'): args = [J(args[0])]
    if j['fn'] == 'narration_gaps': args = [args[0], J(args[1])]
    return bool(getattr(media_checks, j['fn'])(*args, **j.get('kwargs', {}))[0])
FIX['media'] = media
if any(not os.path.exists(F + n) for n in ('mp4-from-stale-frames/clip.mp4', 'narration-masked/audio/sfx_only.flac', 'establishing-too-short/frames/f_0060.png')):
    AR = '/Users/isaac/projects/verdict-kr/work/fixture_media/anat_kit/'   # mp4/png/flac are gitignored: restored from this archive
    if os.path.isdir(AR): shutil.copytree(AR, F, dirs_exist_ok=True)
    else: subprocess.run([sys.executable, F + 'make_real_fixtures.py'])   # rebuild from the real drafts (live audio may have moved on)
if not os.path.isdir(F + 'subject-too-small/frames'): subprocess.run([sys.executable, F + 'make_fixtures.py'])   # synthetic image fixtures are generated, not committed
defects = yaml.safe_load(open(K + '/defects.yaml')); rb = open(K + '/RUNBOOK.md').read(); sch = open(K + '/schema/episode.schema.json').read(); errs = []
ids = {d['id']: d for d in defects}
if len(ids) != len(defects): errs.append(('registry', 'duplicate class ids'))
import thresholds as _th
if _th.lock_errors(): errs.append(('thresholds', 'lock broken: ' + '; '.join(_th.lock_errors())))
for d in defects:
    e = d.get('enforcement')
    if not e or e.get('type') not in ('gate', 'schema', 'runbook', 'alias'): errs.append((d['id'], 'no enforcement')); continue
    if e['type'] == 'alias':   # same defect type as another class: that class's enforcement covers it
        t = ids.get(e.get('of'))
        if not t or t['enforcement'].get('type') == 'alias': errs.append((d['id'], 'alias target missing or itself an alias'))
        continue
    if e['type'] == 'runbook' and len(str(e.get('justification', ''))) < 30: errs.append((d['id'], 'runbook class without a justification for not automating it'))
    if e['type'] == 'gate':
        fx = e.get('fixture')
        if e.get('check') not in FIX and not e.get('existing_gate'): errs.append((d['id'], 'unknown check ' + str(e.get('check')))); continue
        if e.get('existing_gate'):   # enforced by an existing script (video_gates etc.): script must exist and the fixture file must exist
            if not os.path.exists(K + '/gates/' + e['existing_gate']) or not (fx and os.path.exists(F + fx)): errs.append((d['id'], 'existing gate/fixture missing'))
            continue
        if not fx or not os.path.isdir(F + fx): errs.append((d['id'], 'fixture missing')); continue
        if FIX[e['check']](F + fx): errs.append((d['id'], 'fixture PASSES its check (must fail)'))
    elif e['type'] == 'schema':
        if e.get('key') not in sch: errs.append((d['id'], 'schema key absent'))
    else:
        if d['id'] not in rb or not e.get('crop_fixture'): errs.append((d['id'], 'runbook check not mapped / no crop fixture'))
import collections
kinds = collections.Counter(d['enforcement'].get('type') for d in defects if d.get('enforcement'))
print(json.dumps({'classes': len(defects), 'by_enforcement': kinds, 'errors': errs, 'ok': not errs}, ensure_ascii=False)); sys.exit(0 if not errs else 1)
