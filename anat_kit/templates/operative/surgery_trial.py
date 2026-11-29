"""One Sonnet-solo run of the impacted third molar case, judged against the published masters.

    python surgery_trial.py --work DIR --edition NAME [--stills-only] [--draft]

Sonnet chooses one caption per step from surgery_case.json and nothing else. certify.build
then makes the cut exactly as it makes the operative reference (every preflight, geometry,
continuity and sound gate included) and renders it at 1080 x 1920. gates/approved_bar.py
judges that file. The reviewer model that certify.build would call last is never started.
"""
import argparse
import json
import sys
import time
from pathlib import Path

from recipe import HERE, KIT, LIB, read, save

sys.path.insert(0, str(KIT / 'gates'))
sys.path.insert(0, str(KIT))
CASE = read(HERE / 'surgery_case.json')
FLAGS = ('cortical_window', 'finish_surfaces', 'section_detail', 'ct_jaw', 'socket_wash', 'tracked_closure', 'wound_surfaces', 'trim_stitch',
         'blend_cortex', 'swept_section', 'secured_knot', 'wet_detail', 'intact_mucosa', 'matched_surfaces', 'visible_pull', 'fixed_cortex',
         'clinical_detail', 'swaged_needle', 'clinical_surfaces', 'posterior_field', 'clinical_finish')


class ReviewerNotRun(Exception):
    pass


def author(folder):
    """Sonnet's caption per step; anything outside the closed choices falls back to the first and is counted."""
    from review import sonnet_recipe
    path = folder / 'author.json'
    if path.exists():
        return read(path)
    choices = CASE['captions']
    rows = [[dict(step=k, tool=LIB['surgery_ranges'][k]['tool'], target=LIB['surgery_ranges'][k]['target'], caption=c) for c in v] for k, v in choices.items()]
    schema = {'type': 'object', 'additionalProperties': False, 'required': ['steps'], 'properties': {'steps': {
        'type': 'array', 'minItems': len(rows), 'maxItems': len(rows), 'items': {'type': 'object', 'additionalProperties': False,
        'required': ['step', 'caption'], 'properties': {'step': {'type': 'string'}, 'caption': {'type': 'string'}}}}}}
    prompt = ('You alone author this Korean silent operative short. Select one caption per ordered step. '
              'Select the caption that makes the visible change clearest on a phone. Use only supplied choices. '
              + json.dumps([CASE['title'], rows], ensure_ascii=False))
    start = time.time()
    episode, models, cost = sonnet_recipe(prompt, schema, folder)
    chosen, fallback = {k: v[0] for k, v in choices.items()}, []
    given = episode.get('steps', []) if isinstance(episode, dict) else []
    if [r.get('step') for r in given] != list(choices):
        fallback = ['invalid step order']
    else:
        for row in given:
            if row['caption'] in choices[row['step']]:
                chosen[row['step']] = row['caption']
            else:
                fallback.append(row['step'])
    result = dict(captions=chosen, submitted=episode, fallback=fallback, models=models, cost_usd=cost, seconds=round(time.time() - start, 2))
    save(path, result)
    return result


def run(root, edition, stills_only=False, delivery=True):
    import certify
    started = time.time()
    folder = root / edition
    (folder / 'gates').mkdir(parents=True, exist_ok=True)
    authored = author(folder)
    swap = {(k, v[0]): authored['captions'][k] for k, v in CASE['captions'].items() if authored['captions'][k] != v[0]}
    spans, drawn = certify.caption_spans, set()

    plan = CASE.get('caption_plan', {})
    by_text = {v[0]: authored['captions'][k] for k, v in CASE['captions'].items()}

    def captioned(segments):
        # certify.build keeps the certified caption in its shot identity; only the drawn text changes.
        # The swap goes by caption text, so a step's caption shown under another shot's frames changes with it.
        for i, (shot, start, end, caption, stage) in enumerate(segments):
            if (shot, caption) in swap:
                drawn.add(shot)
            segments[i] = (shot, start, end, by_text.get(caption, caption), stage)
        # caption_plan: neighbouring captions too short to hold 1.5 s on their own are drawn as one.
        shown = {shot: caption for shot, _, _, caption, _ in segments}
        joined = {}
        for pair in plan.get('pairs', []):
            if all(k in shown for k in pair['shots']):
                text = pair['captions']['+'.join(shown[k] for k in pair['shots'])]
                joined.update({k: text for k in pair['shots']})
        for i, (shot, start, end, caption, stage) in enumerate(segments):
            segments[i] = (shot, start, end, joined.get(shot, plan.get('merge', {}).get(caption, caption)), stage)
        return spans(segments)

    def relabelled(folder, tag, render_plan, *rest):
        # caption_plan.labels: a label text is shown once; null drops a shot's label, a string renames it.
        labels = plan.get('labels', {})
        out = []
        for step in render_plan:
            shot, rows = step[0], step[-1]
            if shot in labels:
                rows = [dict(r, leader=(dict(r['leader'], label=labels[shot]) if labels[shot] and r['leader'] else None)) for r in rows]
            out.append((*step[:-1], rows))
        return assemble(folder, tag, out, *rest)

    def no_reviewer(*_):
        raise ReviewerNotRun

    assemble = certify.assemble
    certify.caption_spans, certify.audit_once, certify.assemble = captioned, no_reviewer, relabelled
    certify.FIELD_OF_VIEW = CASE.get('field_of_view', 1)
    certify.GROUP_CAMERAS = CASE.get('group_cameras', {})
    certify.STRETCH = CASE.get('stretch', {})
    out = dict(edition=edition, author={k: authored[k] for k in ('captions', 'fallback', 'models', 'seconds')}, changed_captions=len(swap))
    try:
        result = certify.build(root, edition, stills_only=stills_only, delivery=delivery, omit=tuple(CASE['omit']), picture=CASE['picture'], **{k: True for k in FLAGS})
        out.update(preflight=dict(errors=result.get('errors'), frames=result.get('frames')), misses=['stills only: no movie'])
    except ReviewerNotRun:
        import approved_bar
        verdict = approved_bar.judge(folder / 'surgery.mp4')
        out.update(bar=verdict['row'], misses=verdict['misses'], audio=read(folder / 'gates/surgery_audio.json'))
    except ValueError as blocked:
        out.update(misses=['blocked by a template gate: ' + str(blocked)[:400]])
    # A choice the build never drew is a silent loss of the author's decision: the certified caption
    # of that step no longer matches the first choice in surgery_case.json.
    lost = sorted(k for k, _ in swap if k not in drawn)
    out.update(changed_captions=len(drawn), captions_not_drawn=lost)
    if lost and 'bar' in out:
        out['misses'].append('captions: chosen but not drawn for ' + ', '.join(lost))
    out.update(seconds=round(time.time() - started), **{'pass': not out['misses']})
    if out['misses'] and out.get('bar'):
        # A miss becomes a template ticket; the nightly routine groups and escalates them.
        from improvement_log import append, finding
        append([finding(edition, 'gate', 'Approved bar: ' + miss.split(':')[0].replace("'", ''), 'blocking', 'movie', str(folder / 'bar.json'),
                        kind='template_ticket', template='operative') for miss in out['misses']])
    save(folder / 'bar.json', out)
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--edition', required=True)
    parser.add_argument('--stills-only', action='store_true')
    parser.add_argument('--draft', action='store_true', help='Build the 360 x 640 cut; it cannot pass the bar')
    args = parser.parse_args()
    result = run(args.work.resolve(), args.edition, args.stills_only, not args.draft)
    print(json.dumps({k: result.get(k) for k in ('edition', 'pass', 'misses', 'changed_captions', 'seconds')}, ensure_ascii=False))
    sys.exit(0 if result['pass'] else 1)
