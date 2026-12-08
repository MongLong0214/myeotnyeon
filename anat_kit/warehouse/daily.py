"""The warehouse's one daily run: collect what the factory lacked, rank it, fill from the top, record the refusal rate.

    python anat_kit/warehouse/daily.py [--top 30] [--fill 8] [--offline]

Signals, all read where they already live:
    planner refusals   the planner's own scout (planner/plan.py) on each top topic, and planner/NEEDS.md
    bar misses         every .astra-work/**/bar.json in the sibling worktrees
    owner rejections   the dated lines of review-checklist.md and anatomy-*.md in the owner's memory folder
    48 h performance   channel/experiments.jsonl rows that have a result
Rank of a need = sum over its signals of the topic's weight (predicted views in RANKING, scaled by measured performance).
Headline number: the share of the top topics the planner's scout refuses when shown the composer's vocabulary plus the
shelf. `baseline` is the same scout shown the composer's vocabulary alone. A scout that accepts says the parts exist; it
does not say the composer renders the subject kind yet.
--offline makes no model or network call: unmeasured topics count as refused.
Exit 0 done, 1 usage, 3 the refusal rate rose or an owner line has no entry in owner_defects.json.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / 'planner'))
import primitives
import warehouse as W

RANKING = W.SHARED / 'research/growth/topicrank/ranking_latest.json'
EXPERIMENTS = W.SHARED / 'channel/experiments.jsonl'
MEMORY = Path(os.environ.get('ANAT_OWNER_MEMORY', Path.home() / '.claude/projects/-Users-isaac-projects-myeotnyeon/memory'))
WORKTREES = Path(os.environ.get('ANAT_WORKTREES', W.REPO.parent))
NEEDS_MD = W.REPO / 'planner/NEEDS.md'
STATE = Path(os.environ.get('ANAT_WAREHOUSE_STATE', HERE))
sys.path.insert(0, str(HERE.parent)); import runstate
NEEDS, DEFECTS = (STATE / n for n in ('needs.json', 'owner_defects.json'))      # curated by people: tracked
SCOUTS, BACKLOG = (Path(os.environ.get('ANAT_WAREHOUSE_OUT') or runstate.DIR) / n for n in ('scouts.json', 'backlog.json'))      # written every night: run state, outside the tree
RATE = Path(os.environ.get('ANAT_REFUSAL_RATE') or runstate.path('refusal_rate.jsonl'))      # append-only run state, outside the git tree


def load(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n')


def shown_hash():
    """The digest scouts.json records as `shown`: the vocabulary the composer offers with today's shelf."""
    return sha(W.offer(W.composer_vocabulary(), W.manifest()))


def sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


# ---- signals

def topics(top):
    return [(t['topic'], float(t['pred_views'])) for t in json.loads(RANKING.read_text())['top'][:top]]


def performance():
    """{topic: measured / expected engaged share}, 0.5 to 2, from rows whose 48 h result is in."""
    scale = {}
    for line in EXPERIMENTS.read_text().splitlines() if EXPERIMENTS.exists() else []:
        row = json.loads(line) if line.strip() else {}
        result = row.get('result')
        engaged = result.get('engaged') if isinstance(result, dict) else result
        if isinstance(engaged, (int, float)) and not isinstance(engaged, bool) and row.get('expected_engaged'):
            scale[row['topic']] = min(2.0, max(0.5, engaged / row['expected_engaged']))
    return scale


def needs_md():
    """{topic: [row text]} from the tables of planner/NEEDS.md."""
    rows, topic = {}, None
    for line in NEEDS_MD.read_text().splitlines() if NEEDS_MD.exists() else []:
        named = re.match(r'## For (\S+) \(', line)
        if line.startswith('## '):
            topic = named[1] if named else None
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if not line.startswith('|') or set(cells[0]) <= set('-: ') or cells[0] in ('Need', 'RANKING topic'):
            continue
        for name in ([topic] if topic else [t.strip() for t in cells[0].split(',')]):
            rows.setdefault(name, []).append(' | '.join(cells if topic else cells[1:]))
    return rows


def bar_misses():
    """[(topic or None, miss text, file)] from every judged film in the sibling worktrees."""
    found = []
    for bar in WORKTREES.glob('*/.astra-work/*/*/bar.json'):
        try:
            verdict = json.loads(bar.read_text())
            plan = bar.with_name('plan.json')
            topic = json.loads(plan.read_text()).get('topic') if plan.exists() else None
        except (ValueError, OSError):
            continue
        found += [(topic, re.sub(r'\d+', 'N', str(miss))[:160], str(bar)) for miss in verdict.get('misses') or []]
    return found


def owner_lines():
    """{id: line} for each dated line of the owner's review memory (front matter skipped)."""
    lines = {}
    for path in sorted([MEMORY / 'review-checklist.md', *MEMORY.glob('anatomy-*.md')]):
        if not path.exists():
            continue
        body = path.read_text().split('---', 2)[-1]
        for line in body.splitlines():
            if re.search(r'(?<!\d)\d{1,2}-\d{1,2}(?!\d)', line) and len(line.strip()) > 20:
                lines[hashlib.sha256(' '.join(line.split()).encode()).hexdigest()[:10]] = line.strip()
    return lines


def unmapped_owner_lines():
    known = load(DEFECTS, {'lines': {}})['lines']
    return {i: line for i, line in owner_lines().items() if i not in known}


# ---- the planner's scout

class Passed(Exception):
    pass


def _stop(*_):
    raise Passed()


def scout(topic, vocabulary):
    """None when the planner's scout accepts the topic with this vocabulary, else its refusal. Stops before PubMed and the plan are paid for."""
    import plan
    plan.vocabulary = lambda: vocabulary
    plan.search = plan.records = _stop
    try:
        plan.write(topic, out=os.devnull, log=lambda *_: None)
    except Passed:
        return None
    except plan.Refused as refusal:
        if not str(refusal).startswith(('the composer vocabulary cannot show this topic', 'Sonnet refused')):
            raise Unmeasured(str(refusal))          # the model call failed: that is not the planner refusing
        return str(refusal)
    return None


class Unmeasured(Exception):
    pass


def scout_many(names, vocabulary, log=print):
    """{topic: refusal or None}; a topic whose scout could not run is left out, so its last measurement stands."""
    def one(topic):
        try:
            return topic, scout(topic, vocabulary)
        except (Unmeasured, OSError, ValueError, KeyError) as error:
            log(f'scout of {topic} did not run: {str(error)[:120]}')
            return None
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        return dict(filter(None, pool.map(one, names)))


NEED_SCHEMA = {'type': 'object', 'required': ['topics'], 'additionalProperties': False, 'properties': {'topics': {'type': 'array', 'items': {
    'type': 'object', 'required': ['topic', 'needs'], 'additionalProperties': False, 'properties': {'topic': {'type': 'string'}, 'needs': {'type': 'array', 'maxItems': 6, 'items': {
        'type': 'object', 'required': ['kind', 'name', 'label_ko', 'terms', 'family', 'draws'], 'additionalProperties': False, 'properties': {
            'kind': {'enum': ['subject', 'action', 'instrument', 'texture', 'sound']}, 'name': {'type': 'string', 'pattern': '^[a-z][a-z0-9_]{2,40}$'},
            'label_ko': {'type': 'string'}, 'terms': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 8},
            'family': {'enum': sorted(primitives.FAMILIES) + ['none']}, 'draws': {'type': 'string'}}}}}}}}}
PICK_SCHEMA = {'type': 'object', 'required': ['picks'], 'additionalProperties': False, 'properties': {'picks': {'type': 'array', 'items': {
    'type': 'object', 'required': ['term', 'name'], 'additionalProperties': False, 'properties': {'term': {'type': 'string'}, 'name': {'type': 'string'}}}}}}


def extract(reasons, record):
    """Turn refusal texts into needs the warehouse can look for. The model names; it never supplies geometry, and a name not in a source's index finds nothing."""
    import plan
    shelf = {'subjects': {i: a['objects'] for i, a in record['assets'].items() if a['kind'] == 'subject'}, 'actions': sorted(record['primitives']),
             'other': {i: a['kind'] for i, a in record['assets'].items() if a['kind'] != 'subject'}}
    families = {k: v['draws'] for k, v in primitives.FAMILIES.items()}
    reply = plan.sonnet(
        'A planner of 30 s 3-D anatomy Shorts refused these topics because the parts library lacks something. For each topic list the parts that are '
        'missing, at most 6, only what the refusal text and the central event of the topic call for. Do not invent extras.\n'
        '- kind "subject": ONE per topic. name = short ascii id of the anatomical site. terms = every adjoining structure that must be on screen together '
        '(a joint is both bones; a duct is the organ it leaves and the one it enters), each as a singular English anatomical name in Foundational Model of '
        'Anatomy style, e.g. "first metatarsal bone", "proximal phalanx of big toe", "urinary bladder", "trachea". family "none", draws "".\n'
        '- kind "action": a motion or change over time. name = ascii verb_object. family = the ONE primitive family that draws it, or "none" if no family does. '
        'draws = one English sentence of what is seen. terms []. A tool going in is "insert"; a device opening is "deploy"; tissue destroyed along a track is "ablate"; a piece taken out is "excise"; a stone broken where it lies by a device outside the body is "shatter"; closing is "suture" or "staple".\n'
        '- kind "instrument": a tool (endoscope, scaler, implant, prosthetic valve). terms = its common English names. family "none".\n'
        '- kind "texture" or "sound" only if the refusal text asks for one. A sound: terms = plain words for it (heartbeat, drill, suction, click, wet, beep).\n'
        '- label_ko: the Korean name, at most 10 characters, no word "과정".\n'
        '- If something on the shelf already is the part, reuse its exact name instead of a new one.\n\n'
        f'Primitive families: {json.dumps(families)}\n\nOn the shelf: {json.dumps(shelf, ensure_ascii=False)}\n\nRefusals:\n'
        + '\n'.join(f'- topic {t}: {r}' for t, r in reasons.items()), NEED_SCHEMA)
    needs = {t['topic']: [dict(n, topic=t['topic']) for n in t['needs']] for t in reply['topics'] if t['topic'] in reasons}
    names = W.bp3d_index()
    loose = {term: W.bp3d_near(term, names, 25) for group in needs.values() for n in group if n['kind'] == 'subject' for term in n['terms'] if not W.bp3d_match(term, names)}
    loose = {t: c for t, c in loose.items() if c}
    if loose:
        picks = plan.sonnet('Each anatomical term below is not an exact name in an anatomy mesh index. For each, pick from its candidate list the ONE name that is the same '
                            'structure (or the whole of it), copied exactly, or "" if none is. Never pick a different structure.\n\n'
                            + '\n'.join(f'- term {t!r}: {c}' for t, c in loose.items()), PICK_SCHEMA)['picks']
        chosen = {p['term']: p['name'] for p in picks if p['name'] in loose.get(p['term'], [])}
        for group in needs.values():
            for need in group:
                need['terms'] = [chosen.get(t, t) for t in need['terms']]
    return needs


# ---- backlog

def backlog(names, weights, scouts, needs, record):
    """Needs and render-side misses, ranked by topic weight times how often they were asked for."""
    scale, written, items = performance(), needs_md(), {}
    for topic in names:
        asks = (1 if scouts.get(topic, {}).get('refused') else 0) + len(written.get(topic, []))
        for need in needs.get(topic, {}).get('needs', []):
            item = items.setdefault(W.key_of(need), dict(key=W.key_of(need), need=need, topics=[], frequency=0, score=0.0))
            item['topics'].append(topic); item['frequency'] += asks
            item['score'] += asks * weights[topic] * scale.get(topic, 1.0)
    middle = sorted(weights.values())[len(weights) // 2]
    for topic, miss, _ in bar_misses():
        item = items.setdefault('bar:' + miss, dict(key='bar:' + miss, need=None, topics=[], frequency=0, score=0.0))
        item['frequency'] += 1; item['score'] += weights.get(topic, middle) * scale.get(topic, 1.0)
        if topic and topic not in item['topics']:
            item['topics'].append(topic)
    top = max([i['score'] for i in items.values()] + [1.0])
    for i, line in unmapped_owner_lines().items():
        items['owner:' + i] = dict(key='owner:' + i, need=None, topics=[], frequency=1, score=top * 2, status='owner line with no entry in owner_defects.json: classify it and add its test')
    for item in items.values():
        item['score'] = round(item['score'], 3)
        if item.get('status'):
            continue
        if not item['need']:
            item['status'] = 'render-side miss: not a part; listed for the composer and the bar'
        elif W.has(item['need'], record):
            item['status'] = 'on shelf'
        elif item['key'] in record['refused'] and record['refused'][item['key']].get('capability') == W.capability():
            item['status'] = 'refused: ' + record['refused'][item['key']]['reason'][:200]
        else:
            item['status'] = 'open'
    return sorted(items.values(), key=lambda i: -i['score'])


def refusal_regressed(before, after):
    """Only compare the same complete topic cohort, fixed model and criteria.

    Legacy rows lack this provenance and remain in the ledger as incomparable.
    A change in population is not evidence of a capability regression.
    """
    if not before: return False
    keys = ('topics', 'model', 'criteria')
    if any(not before.get(k) or not after.get(k) for k in keys): return False
    if sorted(before['topics']) != sorted(after['topics']): return False
    if any(before[k] != after[k] for k in ('model','criteria')): return False
    if before.get('measured_topics') != after.get('measured_topics'): return False
    if 'measured_topics' in after and sorted(after['measured_topics']) != sorted(after['topics']): return False
    return after['rate'] > before['rate'] and not (after.get('correction') and after.get('corrects') == before.get('date'))


def run(top=30, fill=8, offline=False, log=print):
    ranked = topics(top); names = [t for t, _ in ranked]
    high = max(w for _, w in ranked); weights = {t: w / high for t, w in ranked}
    vocabulary = W.composer_vocabulary()
    scouts, needs = load(SCOUTS, {}), load(NEEDS, {})

    cold = [t for t in names if 'baseline' not in scouts.get(t, {})]
    if cold and not offline:
        log(f'baseline scout of {len(cold)} topics')
        for topic, refusal in scout_many(cold, vocabulary, log).items():
            scouts[topic] = dict(baseline=refusal, refused=refusal, shown=sha(vocabulary), date=time.strftime('%Y-%m-%d'))
        dump(SCOUTS, scouts)

    import audit
    failed = audit.run(mark=True)                      # every night: a set that is not the anatomy it names leaves the offer
    if failed: log(f'shelf audit: {len(failed)} sets are not what they are named and are not offered: {sorted(failed)}')
    record = W.manifest()
    stale = {t: '; '.join(filter(None, [scouts[t]['refused']] + needs_md().get(t, []))) for t in names if t in scouts}
    stale = {t: r for t, r in stale.items() if r and needs.get(t, {}).get('reason') != sha([r, W.capability()])}
    if stale and not offline:
        log(f'naming the missing parts of {len(stale)} topics')
        import plan
        for start in range(0, len(stale), 10):
            try:
                named = extract(dict(list(stale.items())[start:start + 10]), record)
            except (plan.Refused, OSError, ValueError, KeyError) as error:      # the model call failed: these topics are named on the next run
                log(f'naming did not run: {str(error)[:120]}'); continue
            for topic, group in named.items():
                needs[topic] = dict(reason=sha([stale[topic], W.capability()]), needs=group)
        dump(NEEDS, needs)

    filled, touched = 0, set()
    for item in backlog(names, weights, scouts, needs, record):
        if item['status'] != 'open' or filled >= fill or offline:
            continue
        filled += 1
        try:
            W.acquire(item['need'], log=log)
            touched.update(item['topics'])
        except W.Refused as refusal:
            log(f"refused {item['key']}: {str(refusal)[:200]}")
    record = W.manifest()

    shown = W.offer(vocabulary, record)
    import plan
    criteria = sha([plan.SCOUT, plan.RULES, 'scout-v2-fixed-cohort'])
    context = dict(model=plan.MODEL, criteria=criteria)
    again = names  # remeasure the complete fixed cohort under today's model/criteria
    if again and not offline:
        log(f'scout again, with the shelf: {len(again)} topics')
        for topic, refusal in scout_many(again, shown, log).items():
            scouts.setdefault(topic, dict(baseline=refusal)).update(refused=refusal, shown=sha(shown), date=time.strftime('%Y-%m-%d'), measurement=context)
        dump(SCOUTS, scouts)

    ranked_backlog = backlog(names, weights, scouts, needs, record)
    dump(BACKLOG, dict(_about='Ranked by topic weight x frequency (daily.py). status: open | on shelf | refused: why | render-side miss.', top=top, items=ranked_backlog))
    measured = [t for t in names if scouts.get(t, {}).get('measurement') == context and scouts[t].get('shown') == sha(shown)]
    refused = [t for t in names if t not in scouts or scouts[t]['refused']]
    base = [t for t in names if t not in scouts or scouts[t]['baseline']]
    line = dict(date=time.strftime('%Y-%m-%d %H:%M'), topics=sorted(names), measured_topics=sorted(measured), **context, top=top, measured=len(measured), baseline_refused=len(base), refused=len(refused), rate=round(len(refused) / len(names), 3),
                shelf=dict(assets=len(record['assets']), primitives=len(record['primitives']), could_not_source=len(record['refused'])), shown=sha(shown))
    history = [json.loads(l) for l in RATE.read_text().splitlines()] if RATE.exists() else []
    before = next((h for h in reversed(history) if h.get('topics') == line['topics'] and h.get('model') == line['model'] and h.get('criteria') == line['criteria']), None)
    if not before or {k: before[k] for k in ('refused', 'shown', 'measured', 'measured_topics')} != {k: line[k] for k in ('refused', 'shown', 'measured', 'measured_topics')}:
        with RATE.open('a') as out:
            out.write(json.dumps(line, ensure_ascii=False) + '\n')
    unmapped = unmapped_owner_lines()
    log(f"top {top}: refused {len(base)} -> {len(refused)} of {len(names)} ({line['rate']:.0%}); shelf {line['shelf']}; open needs {sum(i['status'] == 'open' for i in ranked_backlog)}")
    for i, text in unmapped.items():
        log(f'OWNER LINE WITHOUT A TEST {i}: {text[:120]}')
    rose = refusal_regressed(before, line)
    if rose:
        log(f"REFUSAL RATE ROSE: {before['rate']} -> {line['rate']}")
    return dict(line, still_refused=refused, rose=rose, unmapped=sorted(unmapped))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--top', type=int, default=30); parser.add_argument('--fill', type=int, default=8); parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    os.environ['PATH'] += os.pathsep + str(Path.home() / '.local/bin')       # launchd's PATH lacks the claude CLI the planner calls
    result = run(args.top, args.fill, args.offline)
    sys.exit(3 if result['rose'] or result['unmapped'] else 0)
