"""One Body Inside episode a day: pick a topic, plan it, fetch the parts it lacks, render the draft, judge it, hand it over.

    python anat_kit/factory/day.py run [--date YYYY-MM-DD] [--topic TOPIC] [--tries 3]    a judged 270 x 480 draft for that upload date (the 1080 x 1920 master is the `master` command's)
    python anat_kit/factory/day.py verdict DATE approved|rejected ["the owner's words"]   what the owner said about the draft
    python anat_kit/factory/day.py master DATE                                            the 1080 x 1920 master of an approved draft, against the full bar
    python anat_kit/factory/day.py status                                                 the ledger in a few lines
    python anat_kit/factory/day.py weights                                                the kind weights as `run` will use them, and the videos they were fitted on

No list of prepared topics: `run` walks the topic ranking (research/growth/topicrank) from the top, leaving out what was made,
what is queued, and what failed with the factory as it is now (a topic is tried again when the composer or the shelf changes).
A topic the planner refuses for a missing part goes to the warehouse once (name the parts, acquire, plan again). The probe
stops a film that would miss the bar before the render; a film that renders is judged by gates/approved_bar.py. Every attempt,
pass or fail, is a row in episodes.jsonl with its reasons: that file is what the nightly loop ranks its work from.
The kind weights are the owner-judged ones in topic_signals.json, re-fitted at each `run` on the 48 h swipe-through of the Body Inside videos in the latest daily analytics pull.
The factory never uploads and never shows the owner anything: `run` ends by printing the episode for the main session.
Exit 0 a draft (or master) passed, 2 no topic passed today, 1 usage.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

VENV_PYTHON = '/Users/isaac/projects/verdict-kr/work/.venv/bin/python'


def ensure_deps():
    """System python3 lacks jsonschema: re-exec once under the work venv, or stop with a clear message."""
    try:
        import jsonschema      # noqa: F401
    except ModuleNotFoundError:
        if os.path.exists(VENV_PYTHON) and os.path.realpath(sys.executable) != os.path.realpath(VENV_PYTHON) and not os.environ.get('DAY_REEXEC'):
            os.execve(VENV_PYTHON, [VENV_PYTHON, *sys.argv], dict(os.environ, DAY_REEXEC='1'))
        sys.exit(f'day.py needs jsonschema: run it with {VENV_PYTHON}')


if __name__ == '__main__': ensure_deps()
HERE = Path(__file__).resolve().parent
KIT = HERE.parent
REPO = KIT.parent
for folder in (KIT, KIT / 'composer', KIT / 'warehouse', REPO / 'planner', REPO / '.astra-work/kit-deps'):
    sys.path.insert(0, str(folder))
import runstate
SHARED = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))
RANKING = SHARED / 'research/growth/topicrank/ranking_latest.json'
DAILY = SHARED / 'channel/analytics/daily'                         # api_pull.py writes api_<date>_anatomy.json here, several times a day
EXPERIMENTS = SHARED / 'channel/experiments.jsonl'
LEDGER = Path(os.environ.get('ANAT_FACTORY_LEDGER') or runstate.path('episodes.jsonl'))      # outside the git tree, shared by every worktree: a checkout cannot revert it
WORK = Path(os.environ.get('ANAT_FACTORY_WORK', REPO / '.astra-work/factory'))
NEVER = ('포경', '스케일링')                                        # owner, 27 Nov (포경) and 30 Nov (스케일링, thrown out whole)
DENTAL = ('치아', '충치', '사랑니', '임플란트', '스케일링', '라미네이트', '신경치료', '교정', '잇몸', '상악동', '발치')   # owner, 27 Nov: not a dental channel, so never two in a row
QUEUED = ('draft_ready', 'approved', 'master_ready')


def rows():
    return [json.loads(line) for line in LEDGER.read_text().splitlines() if line.strip()] if LEDGER.exists() else []


def record(**row):
    row = dict(at=time.strftime('%Y-%m-%d %H:%M'), **row)
    with LEDGER.open('a') as out:
        out.write(json.dumps(row, ensure_ascii=False) + '\n')
    return row


def capability():
    """Changes when the factory can make something it could not: the composer's code, the planner's rules or what the warehouse can source."""
    import warehouse
    files = sorted((KIT / 'composer').glob('*.py')) + sorted((KIT / 'composer').glob('*.json')) + [REPO / 'planner/plan.py', KIT / 'warehouse/manifest.json']
    return hashlib.sha256((''.join(hashlib.sha256(f.read_bytes()).hexdigest() for f in files) + warehouse.capability()).encode()).hexdigest()[:10]


def last_of(ledger):
    """{topic: its latest row}, {date: its latest row}."""
    by_topic, by_date = {}, {}
    for row in ledger:
        by_topic[row['topic']] = row
        if row.get('date'): by_date[row['date']] = row
    return by_topic, by_date


def approval_of(day):
    """The approved row of `day` that still stands: the newest row for that date once master_missed / master_ready rows are looked past; a refused, rejected or new-draft row after it ends the approval."""
    for row in reversed([r for r in rows() if r.get('date') == day]):
        if row['status'] == 'approved': return row
        if row['status'] not in ('master_missed', 'master_ready'): return None
    return None


_INPUTS = {}


def inputs(stage):
    """A digest of what a failure at `stage` depends on in this factory: the planner's rules and the vocabulary for a plan, the geometry, scene, render, probe and sparse code and the shelf for a build or probe, the gates and the
    composer for a bar. A topic that failed is tried again when this changes, not when some other file does."""
    if stage not in _INPUTS:
        import cachekeys
        comp, manifest = KIT / 'composer', KIT / 'warehouse/manifest.json'
        if stage == 'plan': files = [REPO / 'planner/plan.py', REPO / 'planner/vocabulary.json', REPO / 'planner/plan.schema.json', REPO / 'planner/sources.py', comp / 'vocabulary.json', manifest]
        elif stage in ('bar', 'compose'): files = [*sorted((KIT / 'gates').glob('approved_bar*')), KIT / 'gates/continuity.py', comp / 'compose.py', *sorted((KIT / 'layout').glob('*.py'))]
        else:
            roots = [comp, KIT, KIT / 'warehouse', KIT / 'library', KIT / 'layout']
            files = cachekeys.closure([comp / n for n in ('state.py', 'parts.py', 'geometry.py', 'build.py', 'build_parts.py', 'build_field.py', 'render.py', 'render_field.py', 'probe.py', 'sparse.py', 'meshcheck.py')], roots) + [manifest]
        _INPUTS[stage] = hashlib.sha256(''.join(hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(set(files)) if f.is_file()).encode()).hexdigest()[:12]
    return _INPUTS[stage]


def refused_now():
    """Topics the nightly's scout refused under the shelf as it stands: nothing can be tried until the shelf changes (warehouse/daily.py writes scouts.json each night)."""
    import daily
    scouts = json.loads(daily.SCOUTS.read_text()) if daily.SCOUTS.exists() else {}
    shown = daily.shown_hash()
    return {t for t, s in scouts.items() if s.get('refused') and s.get('shown') == shown}


def candidates(ledger, now):
    """Ranked topics the factory may try today, best first. A failed topic waits for the inputs of its own failure to change (`inputs`); rows from before that field kept the old rule (the capability stamp)."""
    ranking = json.loads(RANKING.read_text())
    made = set(ranking.get('made_or_in_production', {}))
    uploads = [json.loads(line)['topic'] for line in EXPERIMENTS.read_text().splitlines() if line.strip()] if EXPERIMENTS.exists() else []
    made |= set(uploads)
    by_topic, _ = last_of(ledger)
    infeasible = refused_now()
    # The episode before this one: the factory's latest, else the latest upload on record.
    previous = next((r['topic'] for r in reversed(ledger) if r['status'] in QUEUED + ('published', 'in_work')), None) or (uploads[-1] if uploads else '')
    out = []
    for entry in weigh(ranking['top']):
        topic = entry['topic']; last = by_topic.get(topic)
        if topic in made or any(word in topic for word in NEVER) or topic in infeasible: continue
        if last and last['status'] in QUEUED + ('published', 'in_work'): continue      # made, queued or being made by hand
        if last and last['status'] in ('missed', 'refused') and (last['inputs'] == inputs(last.get('stage') or 'build') if 'inputs' in last else last.get('capability') == now): continue      # already failed on exactly these inputs
        if any(w in topic for w in DENTAL) and any(w in previous for w in DENTAL): continue
        out.append(topic)
    return out


SIGNALS = HERE / 'topic_signals.json'
KINDS = Path(os.environ.get('ANAT_FACTORY_KINDS') or runstate.path('kinds.json'))
KIND_SCHEMA = {'type': 'object', 'required': ['topics'], 'additionalProperties': False, 'properties': {'topics': {'type': 'array', 'items': {
    'type': 'object', 'required': ['topic', 'kind'], 'additionalProperties': False, 'properties': {'topic': {'type': 'string'}, 'kind': {'enum': ['acute_event', 'invasive_procedure', 'calm_procedure', 'explainer_only']}}}}}}


def kinds(topics):
    """{topic: acute_event | invasive_procedure | calm_procedure | explainer_only}: what an episode on the topic would centre on. A topic not yet named is asked once and kept; an unnamed topic is excluded until classified."""
    known = json.loads(KINDS.read_text()) if KINDS.exists() else {}
    new = [t for t in topics if t not in known]
    if new:
        try:
            import plan
            about = json.loads(SIGNALS.read_text())['_about']
            reply = plan.sonnet('For each medical topic, say what a 30 s 3-D anatomy Short on it can centre on. Judge by what can be shown, not by the disease category. ' + about + '\n\nTopics:\n' + '\n'.join('- ' + t for t in new), KIND_SCHEMA)
            known.update({r['topic']: r['kind'] for r in reply['topics'] if r['topic'] in new})
            KINDS.write_text(json.dumps(known, ensure_ascii=False, indent=1) + '\n')
        except Exception as error:
            print(f'topic kinds not named: {str(error)[:120]}')
    return known


PACIFIC = timezone(timedelta(hours=-8))      # YouTube Analytics days are US Pacific
MIN_VIEWS = 100                              # below this an engaged share is noise
PRIOR_VIDEOS = 3                             # a kind needs about this many matured videos before its own result outweighs the owner-judged weight


def results():
    """(matured, left_out): one row per Body Inside video whose first 48 h the latest daily pull covers completely, and why the others are not used.
    A row is {video, topic, kind, views, engaged}; engaged is engagedViews / views, the share that did not swipe away. Analytics trails the clock by about three days,
    so a video published after the pull's last day minus 48 h would be judged on its first hours only; it waits for a later pull."""
    pulls = sorted(DAILY.glob('api_*_anatomy.json'))
    if not pulls: return [], {}
    data = json.loads(pulls[-1].read_text())
    table = lambda key: {r[0]: dict(zip([h['name'] for h in data[key]['columnHeaders']], r)) for r in data.get(key, {}).get('rows', [])}
    swipe = table('shorts_swipe'); days = data.get('daily', {}).get('rows', [])
    if not swipe or not days or not isinstance(data.get('videos'), list): return [], {}
    covered = datetime.fromisoformat(days[-1][0]).replace(tzinfo=PACIFIC) + timedelta(days=1)
    names = set(json.loads(RANKING.read_text()).get('made_or_in_production', {})) if RANKING.exists() else set()
    names |= {r['topic'] for r in rows()}
    names |= {json.loads(line)['topic'] for line in EXPERIMENTS.read_text().splitlines() if line.strip()} if EXPERIMENTS.exists() else set()
    named = json.loads(KINDS.read_text()) if KINDS.exists() else {}
    matured, left_out = [], {}
    for video in data['videos']:
        vid = video['id']; swiped = swipe.get(vid)
        topic = max((t for t in names if t in video['title']), key=len, default=None)
        if not swiped: left_out[vid] = 'not in the pull yet'
        elif datetime.fromisoformat(video['publish_at'].replace('Z', '+00:00')) + timedelta(hours=48) > covered: left_out[vid] = 'the pull does not cover its first 48 h yet'
        elif swiped['views'] < MIN_VIEWS: left_out[vid] = f"under {MIN_VIEWS} views"
        elif topic not in named: left_out[vid] = f"no kind named for its topic ({topic})"
        else: matured.append(dict(video=vid, topic=topic, kind=named[topic], views=swiped['views'], engaged=swiped['engagedViews']))
    return matured, left_out


def fit(prior, matured):
    """The prior weights moved toward what the matured videos did: each kind's weight is scaled by its swipe-through share over the pooled share, by n / (n + PRIOR_VIDEOS).
    A kind with no matured video keeps its weight; when every video is one kind the pooled share is that kind's own and nothing moves."""
    pooled = sum(m['engaged'] for m in matured) / max(1, sum(m['views'] for m in matured))
    fitted = dict(prior)
    for kind in prior:
        mine = [m for m in matured if m['kind'] == kind]
        if not mine or not pooled: continue
        ratio = sum(m['engaged'] for m in mine) / sum(m['views'] for m in mine) / pooled
        fitted[kind] = round(prior[kind] * (1 + len(mine) / (len(mine) + PRIOR_VIDEOS) * (ratio - 1)), 4)
    return fitted


def weights(signals):
    """The weight of each kind today: topic_signals.json's judged weights, re-fitted on the real results of the latest daily pull."""
    return fit(signals['weights'], results()[0])


def weigh(entries):
    """Ranking entries re-ordered by predicted views times the weight of their kind: the owner's topic verdicts, re-fitted on the 48 h results."""
    entries = [e for e in entries if not any(w in e['topic'] for w in NEVER)]
    signals = json.loads(SIGNALS.read_text()) if SIGNALS.exists() else dict(weights={},verdicts=[]); named = kinds([e['topic'] for e in entries]); weight = weights(signals)
    refused = {v['topic'] for v in signals['verdicts'] if v['verdict'] == 'rejected'}
    kept = [e for e in entries if e['topic'] not in refused and named.get(e['topic']) in ('acute_event', 'invasive_procedure')
            and not any(w in e['topic'] for w in NEVER)]
    boost = signals.get('boosts', {})      # topics whose procedure is an outlier on several competitor Shorts channels (research/growth/tubelab_2026-12-01/)
    return sorted(kept, key=lambda e: -float(e.get('pred_views', 1)) * weight.get(named.get(e['topic']), 1.0) * boost.get(e['topic'], 1.0))


PROCEDURE = ('incise', 'bore', 'ablate', 'excise', 'suture', 'staple', 'insert', 'deploy', 'trephine', 'shatter')
ACUTE = ('rupture', 'constrict', 'flow', 'deposit', 'surge')


def shows(plan_path):
    """What the plan itself puts on screen, from its action families: procedure, acute_event or explainer_only."""
    import pstate
    held = pstate.shelf()[1]; made = json.loads(Path(plan_path).read_text())
    if made['subject']['kind'] == 'operative_field': return 'procedure'
    families = {held.get(a['do'], {}).get('family', a['do']) for s in made['steps'] for a in s.get('actions', [])}
    return 'procedure' if families & set(PROCEDURE) else 'acute_event' if families & set(ACUTE) else 'explainer_only'


def template_of(plan, version):
    """The fields improve_metrics.experiment() compares published episodes on, as this factory makes them. template: the composer subject the film
    was made from (kind/field or kind/set); template_version: the capability stamp of the factory that rendered it; hook_type: what the opening step
    shows (its procedure, else its view, else its id). factory/ops/queue.py record copies them from episode.json into the upload ledger at publish."""
    sub, first = plan['subject'], plan['steps'][0]
    name = sub.get('field') or sub.get('set')
    return dict(template=f"{sub['kind']}/{name}" if name else sub['kind'], template_version=version,
                hook_type=first.get('procedure') or first.get('view') or first['id'])


def check_plan(path):
    """The planner → composer → daily contract, without building or rendering."""
    import make
    made = json.loads(Path(path).read_text())
    misses = make.refuse(made)
    return dict(**{'pass': not misses}, reasons=misses,
                shows=shows(path) if not misses else None)


def slug_of(topic, plan_path):
    plan = json.loads(Path(plan_path).read_text())
    return (plan['subject'].get('set') or 'tube') + '_' + hashlib.sha256(topic.encode()).hexdigest()[:6]


def curated_needs(topic):
    """The parts a person named for a topic in warehouse/needs.json (entry marked `"curated": true`), else None: the model names the missing parts only for a topic nobody has worked out."""
    import daily
    entry = daily.load(daily.NEEDS, {}).get(topic)
    return entry['needs'] if entry and entry.get('curated') else None


def write_plan(topic, out, log):
    """A valid plan at `out`, going to the warehouse once for parts the planner says are missing. Raises plan.Refused."""
    import plan
    try:
        return plan.write(topic, out, log)
    except plan.Refused as refusal:
        reason = str(refusal)
        if not reason.startswith(('the composer vocabulary cannot show this topic', 'Sonnet refused')): raise
        import daily
        import warehouse
        needs = curated_needs(topic) or daily.extract({topic: reason}, warehouse.manifest()).get(topic, [])
        got = []
        for need in needs:
            if warehouse.has(need): continue
            try: warehouse.acquire(need, log=log); got.append(warehouse.key_of(need))
            except warehouse.Refused as no: log(f'warehouse refused {warehouse.key_of(need)}: {str(no)[:160]}')
        if not got: raise plan.Refused(reason + ' | the warehouse could not add a missing part')
        log(f'acquired {got}; planning again')
        return plan.write(topic, out, log)


def write_packet(work, topic):
    """WORK/packet.json, the episode packet make.py refuses to start without (#1592 M4): what is fixed across the series and what this episode varies. Kept when it exists."""
    f = Path(work) / 'packet.json'
    if not f.exists():
        f.write_text(json.dumps(dict(purpose='Body Inside 구독 1,000: 한국어 3D 몸속 숏츠 시장 1등', destination='YouTube Shorts @Body Inside', language='ko',
                                     fixed=dict(characters='없음 (3D 해부 모델만)', art_style='3D 해부 렌더, 승인작(뉴럴링크) 그레이드·자막 레이아웃', narration='no'),
                                     changing=f'topic: {topic}'), ensure_ascii=False, indent=1))
    return f


def description(plan, work):
    """The upload description: sources only (owner, 21 Nov), then the asset credits the licences require."""
    lines = ['출처']
    for claim in plan['claims']:
        source = claim.get('source')
        if source and claim.get('pmid'): lines.append(f"- {source['title']} {source['journal']} {source['year']}. PMID {claim['pmid']}")
        elif claim.get('note'): lines.append(f"- {claim['note']}")      # a fact from another credible source (owner, 7 Dec 2026): the note says where
    context = work / 'cache/context.json'
    credit = json.loads(context.read_text()).get('credit') if context.exists() else 'BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International'
    lines += ['', '3D 해부 모델: ' + credit + ' (https://creativecommons.org/licenses/by/4.0/), 단면·색·움직임은 변형', '효과음: Freesound CC0 녹음']
    return '\n'.join(lines)


def run(day, topic=None, tries=3, log=print, force=False, draft=True):
    """One day's episode. `draft` (the default, the owner's standing rule: a draft is always the first picture of a film) renders the 270 x 480 plates at 2 samples and judges them with the draft bar; the 1080 x 1920 master of an approved draft is the `master` command's, never this one's."""
    import make
    import plan
    ledger = rows(); now = capability()
    _, by_date = last_of(ledger)
    if by_date.get(day, {}).get('status') in QUEUED:
        log(f"{day} already has {by_date[day]['topic']} ({by_date[day]['status']})"); return by_date[day]
    WORK.mkdir(parents=True, exist_ok=True); pid_file(day).write_text(json.dumps(dict(pid=os.getpid(), at=time.strftime('%Y-%m-%d %H:%M'))))
    for topic in ([topic] if topic else candidates(ledger, now)[:tries]):
        started = time.time(); work = WORK / f"{day}_{hashlib.sha256(topic.encode()).hexdigest()[:6]}"; work.mkdir(parents=True, exist_ok=True)
        base = dict(date=day, topic=topic, capability=now, work=str(work))
        try:
            kept = work / 'plan.json'
            if kept.exists() and json.loads(kept.read_text()).get('topic') == topic and not plan.problems(json.loads(kept.read_text())) and not plan.label_misses(json.loads(kept.read_text())):
                plan_path = kept; log(f'{topic}: the plan from the earlier attempt still passes every check; kept (its meshes are kept with it)')
            else: plan_path = write_plan(topic, work / 'plan.json', log)
        except plan.Refused as refusal:
            record(status='refused', stage='plan', inputs=inputs('plan'), reasons=[str(refusal)[:600]], seconds=round(time.time() - started), **base); log(f'{topic}: plan refused: {str(refusal)[:200]}'); continue
        checked = check_plan(plan_path)
        if not checked['pass']:
            record(status='refused', stage='plan', inputs=inputs('plan'), reasons=checked['reasons'], **base)
            log(f'{topic}: validation refused: {checked["reasons"]}'); continue
        base['shows'] = checked['shows']
        planned = round(time.time() - started); write_packet(work, topic)
        result = make.make(plan_path, work, draft=draft, force=force, log_to=log)      # force: render although the probe predicts a bar miss; the bar still judges the film. make() never raises: a crash or a timeout comes back as blocked/stage/error
        if not result['pass']:
            stage = 'compose' if result.get('refused') else result['blocked'] if result.get('blocked') in ('probe', 'sparse') else 'build' if result.get('blocked') else 'bar'
            reasons = result.get('refused') or result.get('misses') or [result.get('blocked', ''), result.get('tail', '')[-300:]]
            record(status='missed', stage=stage, inputs=inputs(stage), where=result.get('stage'), error=result.get('error'), reasons=reasons, bar=result.get('bar'), plan_seconds=planned, stages=result.get('stages'), seconds=round(time.time() - started), **base); log(f'{topic}: {stage}: {reasons}'); continue
        made = json.loads(Path(plan_path).read_text())
        episode = dict(base, status='draft_ready', title=made['title'], draft=result['movie'], send=result.get('send'), sheet=str(work / ('sheet_draft.png' if draft else 'sheet_master.png')), bar=result['bar'], skipped_until_master=result['skipped_until_master'], plan_seconds=planned, stages=result.get('stages'),
                       description=description(made, work), pmids=sorted({c['pmid'] for c in made['claims'] if c.get('pmid')}), seconds=round(time.time() - started),
                       experiment=dict(variable='topic', value=topic, hypothesis='engagedViews/views >= 0.42 (channel best) on a topic the factory made cold'), **template_of(made, now))
        (work / 'episode.json').write_text(json.dumps(episode, ensure_ascii=False, indent=1))
        record(**{k: v for k, v in episode.items() if k not in ('description', 'sheet')})
        log(json.dumps({k: episode[k] for k in ('date', 'topic', 'title', 'draft', 'seconds')}, ensure_ascii=False))
        return episode
    return None


def pid_file(day): return WORK / f'run_{day}.pid'


def alive(pid):
    try: os.kill(pid, 0); return True
    except OSError: return False


def wait(day, every=20):
    """Block until the run for `day` is gone, then say what happened: the row it wrote, or that it died without one. Never 'still running' by assumption."""
    path = pid_file(day)
    if not path.exists(): return dict(state='never started', date=day)
    note = json.loads(path.read_text())
    while alive(note['pid']): time.sleep(every)
    written = [r for r in rows() if r.get('date') == day and r['at'] >= note['at']]
    if not written:
        log = WORK / f'run_{day}.log'
        return dict(state='DIED without a ledger row', date=day, pid=note['pid'], log_tail=log.read_text()[-600:] if log.exists() else '')
    last = written[-1]
    return dict(state='draft ready' if last['status'] == 'draft_ready' else 'FAILED', date=day, attempts=[dict(topic=r['topic'], status=r['status'], stage=r.get('stage'), reasons=r.get('reasons')) for r in written])


def verdict(day, word, said=''):
    _, by_date = last_of(rows()); row = by_date.get(day)
    if not row or row['status'] != 'draft_ready': sys.exit(f'{day} has no draft waiting for a verdict')
    return record(**dict({k: row[k] for k in ('date', 'topic', 'capability', 'work', 'title', 'draft')}, status='approved' if word == 'approved' else 'rejected', owner=said))


def rejudged(day, work):
    """A master missed only for an undeclared one-frame change is cleared without a render: the CTO lists the frame in WORK/declared_frames.json ({"frames": [343]}), it joins the master's cuts declaration and the existing master.mp4 is judged again. None when this does not apply."""
    movie, extra = work / 'master.mp4', work / 'declared_frames.json'
    last = next((r for r in reversed(rows()) if r.get('date') == day), None)
    if not (last and last['status'] == 'master_missed' and extra.exists() and movie.exists() and movie.with_suffix('.cuts.json').exists()): return None
    if not last.get('reasons') or not all(str(r).startswith('cuts: undeclared one-frame change') for r in last['reasons']): return None
    side = movie.with_suffix('.cuts.json'); record = json.loads(side.read_text())
    record['frames'] = sorted(set(record.get('frames', [])) | set(json.loads(extra.read_text())['frames'])); side.write_text(json.dumps(record, ensure_ascii=False, indent=1))
    sys.path.insert(0, str(KIT / 'gates')); import approved_bar
    verdict = approved_bar.judge(movie); import deliver_check
    verdict['misses'] += [f'deliver: {m}' for m in deliver_check.check(movie)]      # the upload file, checked as played (#1592 M5)
    return dict(movie=str(movie), bar=verdict['row'], misses=verdict['misses'], **{'pass': not verdict['misses']})


def master(day, log=print):
    import make
    row = approval_of(day)
    if not row: sys.exit(f'{day} has no approved draft; the owner sees the draft before any master is rendered')
    work = Path(row['work']); write_packet(work, row['topic']); result = rejudged(day, work) or make.make(work / 'plan.json', work, draft=False)
    keep = {k: row[k] for k in ('date', 'topic', 'capability', 'work', 'title')}
    if not result['pass']:
        return record(status='master_missed', reasons=result.get('misses') or [result.get('blocked')], bar=result.get('bar'), **keep)
    made = template_of(json.loads((work / 'plan.json').read_text()), capability())      # the factory that rendered the master, which is the file published
    episode = json.loads((work / 'episode.json').read_text()); episode.update(status='master_ready', master=result['movie'], bar=result['bar'], **made)
    (work / 'episode.json').write_text(json.dumps(episode, ensure_ascii=False, indent=1))
    return record(status='master_ready', master=result['movie'], bar=result['bar'], **made, **keep)


def status():
    ledger = rows(); attempts = [r for r in ledger if r['status'] in ('draft_ready', 'missed', 'refused')]
    passed = [r for r in attempts if r['status'] == 'draft_ready']
    why = {}
    for r in attempts:
        if r['status'] != 'draft_ready': why[r['stage']] = why.get(r['stage'], 0) + 1
    by_topic, by_date = last_of(ledger)
    return dict(attempts=len(attempts), drafts=len(passed), cold_pass_rate=round(len(passed) / len(attempts), 3) if attempts else None, failed_at=why,
                queue={d: f"{r['topic']} ({r['status']})" for d, r in sorted(by_date.items()) if r['status'] in QUEUED}, capability=capability())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0]); sub = parser.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('run'); p.add_argument('--date', default=str(date.today() + timedelta(days=2))); p.add_argument('--topic'); p.add_argument('--tries', type=int, default=3); p.add_argument('--force', action='store_true', help='render even when the probe predicts a bar miss (the probe reads within about a quarter of the film); the bar still decides')
    p = sub.add_parser('verdict'); p.add_argument('date'); p.add_argument('word', choices=['approved', 'rejected']); p.add_argument('said', nargs='?', default='')
    sub.add_parser('check').add_argument('plan', type=Path); sub.add_parser('master').add_argument('date'); sub.add_parser('status'); sub.add_parser('weights'); sub.add_parser('wait').add_argument('date')
    args = parser.parse_args()
    os.environ['PATH'] += os.pathsep + str(Path.home() / '.local/bin')       # launchd's PATH lacks the claude CLI the planner calls
    if args.cmd == 'check':
        checked = check_plan(args.plan); print(json.dumps(checked, ensure_ascii=False, indent=1)); sys.exit(0 if checked['pass'] else 2)
    if args.cmd == 'run':
        sys.exit(0 if run(args.date, args.topic, args.tries, force=args.force) else 2)
    if args.cmd == 'wait':
        outcome = wait(args.date); print(json.dumps(outcome, ensure_ascii=False, indent=1)); sys.exit(0 if outcome['state'] == 'draft ready' else 3)
    if args.cmd == 'verdict': print(json.dumps(verdict(args.date, args.word, args.said), ensure_ascii=False))
    if args.cmd == 'master':
        made = master(args.date); print(json.dumps(made, ensure_ascii=False)); sys.exit(0 if made['status'] == 'master_ready' else 2)
    if args.cmd == 'status': print(json.dumps(status(), ensure_ascii=False, indent=1))
    if args.cmd == 'weights':
        prior = json.loads(SIGNALS.read_text())['weights']; matured, left_out = results()
        print(json.dumps(dict(prior=prior, fitted=fit(prior, matured), used=matured, left_out=left_out), ensure_ascii=False, indent=1))
