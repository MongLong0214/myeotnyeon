"""Sonnet-solo trial on the body template: Sonnet writes the data-only recipe, gates judge the picture.

    python trial.py CASE --work DIR [--measure] [--drafts 5]

Sonnet picks the hook, the patient and one caption per ordered stage from library.json; any value
outside the closed choices falls back to the first choice and is counted. The draft is rendered at
the cheap preset (270x480, 4 samples, draft_fps). Objective gates only: recipe fallbacks, instrument
contact and penetration from the scene geometry, picture continuity, and gates/realism.py on two
540x960 stills per stage. No sound is laid; the report says so. Uncertified library assets make the
run measurement_only, which can never pass.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
for part in ('gates', 'library', 'look'):
    sys.path.insert(0, str(KIT / part))
import certify_shots
import continuity
import load
import realism
from finish import finish_file

LIB = json.loads((HERE / 'library.json').read_text())
FONT = next((p for p in (load.WORK / 'branding/_src/public/fonts/Pretendard-Bold.otf', Path('/System/Library/Fonts/AppleSDGothicNeo.ttc')) if p.is_file()), None)
MAX_DRAFTS = 5


def ask(prompt, schema, folder):
    cmd = ['claude', '-p', '--model', 'sonnet', '--output-format', 'json', '--strict-mcp-config', '--no-session-persistence',
           '--disable-slash-commands', '--tools', '', '--json-schema', json.dumps(schema)]
    proc = subprocess.run(cmd, cwd=folder, input=prompt, capture_output=True, text=True, timeout=1200)
    if proc.returncode:
        raise RuntimeError((proc.stderr or proc.stdout)[-800:])
    env = json.loads(proc.stdout)
    if env.get('is_error') or not env.get('structured_output'):
        raise RuntimeError('No structured Sonnet result: ' + str(env.get('result'))[-400:])
    return env['structured_output'], list(env.get('modelUsage', {}))


def resolve(case, submitted):
    """Closed choices only; anything else becomes the first choice and counts as a fallback."""
    topic, fallback = LIB['cases'][case], 0
    def pick(value, choices):
        nonlocal fallback
        if value in choices:
            return value
        fallback += 1
        return choices[0]
    rows = []
    given = {row.get('stage'): row for row in submitted.get('steps', []) if isinstance(row, dict)}
    for stage in topic['stages']:
        rows.append(dict(stage=stage, caption=pick(given.get(stage, {}).get('caption'), LIB['stages'][stage]['captions'])))
    return dict(hook=pick(submitted.get('hook'), topic['hooks']), patient=pick(submitted.get('patient'), list(LIB['patients'])), steps=rows), fallback


def author(folder, case, feedback=None):
    topic = LIB['cases'][case]
    choices = dict(hook=topic['hooks'], patient=list(LIB['patients']),
                   steps=[dict(stage=s, shot=LIB['stages'][s]['shot'], caption=LIB['stages'][s]['captions']) for s in topic['stages']])
    schema = {'type': 'object', 'additionalProperties': False, 'required': ['hook', 'patient', 'steps'], 'properties': {
        'hook': {'type': 'string'}, 'patient': {'type': 'string'}, 'steps': {'type': 'array', 'minItems': len(topic['stages']), 'maxItems': len(topic['stages']),
        'items': {'type': 'object', 'additionalProperties': False, 'required': ['stage', 'caption'], 'properties': {'stage': {'type': 'string'}, 'caption': {'type': 'string'}}}}}}
    prompt = ('You alone author this Korean silent anatomy short. Choose the hook, the patient and one caption per ordered stage. '
              'Choose the caption that makes the visible change clearest on a phone. Use only the supplied choices, verbatim. '
              + json.dumps(dict(title=topic['title'], scope=topic['scope'], choices=choices), ensure_ascii=False)
              + ('' if not feedback else ' The previous draft failed these gates; change only what a choice can change: ' + json.dumps(feedback, ensure_ascii=False)))
    start = time.time()
    submitted, models = ask(prompt, schema, folder)
    recipe, fallback = resolve(case, submitted)
    return dict(recipe=recipe, submitted=submitted, fallback=fallback, models=models, seconds=round(time.time() - start, 1))


def blender(jobs, folder, name):
    spec = folder / (name + '_jobs.json')
    spec.write_text(json.dumps(jobs))
    with (folder / (name + '.log')).open('a') as log:
        subprocess.run([KIT / 'blender/launch.py', '-b', '--factory-startup', '-t', '4', '--python-exit-code', '1', '-P', HERE / 'field.py', '--', spec],
                       stdout=log, stderr=subprocess.STDOUT, check=True)


def caption(path, text, big=False):
    image = Image.open(path).convert('RGB')
    draw = ImageDraw.Draw(image)
    w, h = image.size
    for k, line in enumerate(text.split('|')):
        font = ImageFont.truetype(str(FONT), round(w * (.11 if big else .062))) if FONT else ImageFont.load_default()
        box = draw.textbbox((0, 0), line, font=font)
        x, y = (w - box[2]) / 2, h * (.10 if big else .80) + k * (box[3] + 6)
        draw.text((x, y), line, font=font, fill=(255, 255, 255), stroke_width=max(2, w // 130), stroke_fill=(0, 0, 0))
    image.save(path)


def draft(folder, case, recipe, tag):
    """Cheap moving draft: every stage at draft_fps with a slow push-in, captions burned in."""
    seed = LIB['patients'][recipe['patient']]
    raw, done = folder / (tag + '_raw'), folder / (tag + '_frames')
    raw.mkdir(exist_ok=True), done.mkdir(exist_ok=True)
    jobs, plan = [], []
    for row in recipe['steps']:
        stage = LIB['stages'][row['stage']]
        count = round(stage['seconds'] * LIB['draft_fps'])
        for k in range(count):
            t = k / max(count - 1, 1)
            jobs.append(dict(shot=stage['shot'], seed=seed, u=stage['u'][0] + (stage['u'][1] - stage['u'][0]) * t, push=1 - .07 * t,
                             out=str(raw / f'{len(jobs):04}.png'), size=[270, 480], samples=4, library=True))
            plan.append((row, stage['shot']))
    blender(jobs, folder, tag)
    contact = {}
    for index, (job, (row, shot)) in enumerate(zip(jobs, plan)):
        frame = finish_file(job['out'], done / f'{index:04}.png', seed=index, case=seed)
        caption(frame, recipe['hook'] if index < LIB['draft_fps'] else row['caption'], big=index < LIB['draft_fps'])
        for name, found in json.loads(Path(job['out']).with_suffix('.json').read_text())['instruments'].items():
            worst = contact.setdefault(name, dict(contact_gap_mm=0., penetration_mm=0., allowed_mm=found['allowed_mm'], frames=0))
            worst.update(contact_gap_mm=max(worst['contact_gap_mm'], found['contact_gap_mm']),
                         penetration_mm=max(worst['penetration_mm'], found['penetration_mm']), frames=worst['frames'] + 1)
    movie = folder / (tag + '.mp4')
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-framerate', str(LIB['draft_fps']), '-i', str(done / '%04d.png'), '-r', str(LIB['fps']),
                    '-pix_fmt', 'yuv420p', '-crf', '20', str(movie)], check=True)
    return movie, contact, len(jobs)


def stills(folder, recipe, tag):
    """Two full-size frames per stage for the realism gate, uncaptioned."""
    seed = LIB['patients'][recipe['patient']]
    out = folder / (tag + '_stills')
    out.mkdir(exist_ok=True)
    jobs = []
    for row in recipe['steps']:
        stage = LIB['stages'][row['stage']]
        for k, t in enumerate((.4, 1.)):
            jobs.append(dict(shot=stage['shot'], seed=seed, u=stage['u'][0] + (stage['u'][1] - stage['u'][0]) * t, push=1 - .07 * t,
                             out=str(out / f"raw_{row['stage']}_{k}.png"), size=[540, 960], library=True))
    blender(jobs, folder, tag + '_stills')
    return [finish_file(j['out'], Path(j['out']).with_name(Path(j['out']).name[4:]), seed=i, case=seed) for i, j in enumerate(jobs)]


def judge(case, written, contact, movie, frames, measure):
    assets, uncertified = load.require(LIB['assets'], measure)
    gates = dict(recipe=dict(fallback_rows=written['fallback'], errors=int(written['fallback'] > 0)))
    bad = [f"{name}: gap {c['contact_gap_mm']} mm" for name, c in contact.items() if c['contact_gap_mm'] > LIB['limits']['contact_gap_mm']]
    bad += [f"{name}: {c['penetration_mm']} mm into tissue (allowed {c['allowed_mm']})" for name, c in contact.items() if c['penetration_mm'] > c['allowed_mm']]
    gates['contact'] = dict(instruments=contact, errors=len(bad), first=bad[:3])
    pops = continuity.scan(movie)
    gates['continuity'] = dict(errors=len(pops), first=[p['frame'] for p in pops[:3]])
    gates['realism'] = realism.certify(frames, 'surgery')
    gates['audio'] = dict(measured=False, note='the body template lays no sound yet')
    shots = sorted({LIB['stages'][row['stage']]['shot'] for row in written['recipe']['steps']})
    gates['template'] = dict(certified={shot: certify_shots.certified(shot) for shot in shots})
    gates['template']['errors'] = sum(not ok for ok in gates['template']['certified'].values())
    passed = not uncertified and not gates['template']['errors'] and all(g.get('errors') == 0 for g in (gates['recipe'], gates['contact'], gates['continuity'])) and gates['realism']['pass']
    return dict(case=case, assets={k: v['status'] for k, v in assets.items()}, measurement_only=bool(uncertified), gates=gates, **{'pass': bool(passed)})


def feedback(result):
    """Only failures a closed choice can change go back to Sonnet."""
    return ['recipe: values outside the supplied choices'] if result['gates']['recipe']['errors'] else []


def run(root, case, measure=False, drafts=MAX_DRAFTS):
    folder = root / case
    folder.mkdir(parents=True, exist_ok=True)
    started, notes, history = time.time(), None, []
    for number in range(1, min(drafts, MAX_DRAFTS) + 1):
        tag = f'draft{number}'
        written = author(folder, case, notes)
        (folder / (tag + '_author.json')).write_text(json.dumps(written, ensure_ascii=False, indent=1))
        movie, contact, count = draft(folder, case, written['recipe'], tag)
        result = judge(case, written, contact, movie, stills(folder, written['recipe'], tag), measure)
        result.update(draft=number, frames=count, author=dict(models=written['models'], seconds=written['seconds'], fallback_rows=written['fallback']),
                      recipe=written['recipe'])
        history.append(result)
        notes = feedback(result)
        if result['pass'] or not notes:
            break
    final = dict(history[-1], drafts=len(history), seconds=round(time.time() - started),
                 stopped='pass' if history[-1]['pass'] else ('no failing gate maps to a choice Sonnet can change' if not notes else 'draft limit'))
    (folder / 'objective.json').write_text(json.dumps(final, ensure_ascii=False, indent=1))
    return final


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=LIB['cases'])
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--measure', action='store_true')
    parser.add_argument('--drafts', type=int, default=MAX_DRAFTS)
    args = parser.parse_args()
    try:
        out = run(args.work.resolve(), args.case, args.measure, args.drafts)
    except PermissionError as refusal:
        parser.exit(2, str(refusal) + '\n')
    r = out['gates']['realism']
    print(json.dumps(dict(passed=out['pass'], measurement_only=out['measurement_only'], drafts=out['drafts'], stopped=out['stopped'], seconds=out['seconds'],
                          recipe=out['gates']['recipe'], contact=out['gates']['contact'], continuity=out['gates']['continuity'], template=out['gates']['template'],
                          realism={k: r.get(k) for k in ('accuracy', 'floor', 'control_accuracy', 'delta_e', 'delta_e_limit', 'lpips', 'lpips_limit', 'errors')}),
                     ensure_ascii=False))
