"""Write and check a Body Inside shot plan.

    python planner/plan.py '역류성식도염'                 # Sonnet writes planner/plans/<slug>.json, or the run refuses with a reason
    python planner/plan.py --check planner/plans/reflux.json

A plan names only words in the composer's vocabulary.json and only claims quoted from PubMed abstracts.
The runner searches PubMed itself and hands Sonnet the abstracts; Sonnet never supplies a citation from memory.
Every check is in `problems`; a plan that still fails after REPAIRS corrections is refused, never patched here.
Exit 0 valid plan, 1 usage or environment, 2 refused.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / 'anat_kit'))
import proc
sys.path.insert(0, str(REPO / '.astra-work/kit-deps'))
sys.path.insert(0, str(REPO / 'channel'))
import experiments      # the one title rule: formulas, refused words, rotation
SHARED = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))
MESH_INDEX = SHARED / 'research/anatomy3d/bodyparts3d_4.0/isa_element_parts.txt'
MESH_DIR = SHARED / 'research/anatomy3d/bodyparts3d_4.0/obj/isa_BP3D_4.0_obj_99'
CATALOG = REPO / 'anat_kit/library/catalog.json'
EUTILS = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
MODEL = os.environ.get('ANAT_PLANNER_MODEL', 'claude-sonnet-5-5')  # pinned ID, never the moving 'sonnet' alias
REPAIRS = 2
ABSTRACTS = 8
BANNED = ('시간 압축', '한 사례', '과정', '무조건', '반드시', '완치', '100%', '다음 편', '다음 영상', '구독', '좋아요', '알림 설정')  # the first two are the renderer's; the rest promise or use the refused title word
HEAL = {'inflame_to_mm': (None, '0', '100'), 'erode_to': (None, '0', '1')}  # composer, 2026-11-29: heal's ranges, not yet in the vocabulary text
LECTURE = ('위험 요인', '증거', '연관', '추정', '정의', '보고된다', '알려져', '원인이 된다', '특징이다')      # a caption that teaches instead of saying what is happening on screen (통풍 draft, 30 Nov)
SHOCK = ('끔찍', '충격', '혐오', '소름', '경악', '잔인', '피범벅', '징그')          # advertiser suitability (owner, 29 Nov): provocative is motion, never shock words
STEPS_PER_30S = 9      # the schema's ceiling is the 180 s film's; problems() applies the film's own
SIGNALS = REPO / 'anat_kit/factory/topic_signals.json'      # per topic: `lengths_s` (film length in seconds), `plan_notes` (what a person asked for in this topic's film), `title_formulas`
DEFAULT_SECONDS = 30


def _signal(name, topic, default):
    return json.loads(SIGNALS.read_text()).get(name, {}).get(topic, default) if SIGNALS.exists() else default


def topic_seconds(topic):
    """The film length the factory has set for a topic, else the default 30 s."""
    return _signal('lengths_s', topic, DEFAULT_SECONDS)


def topic_note(topic):
    """What a person has asked for in this topic's film beyond the shared rules, else ''."""
    return _signal('plan_notes', topic, '')


HASHTAGS = re.compile(r'^[^#]+( #[0-9A-Za-z가-힣]+){1,3}$')


class Refused(Exception):
    pass


def vocabulary():
    """The composer's words (its own file once it is in this checkout, else the copy taken when they were agreed) plus the parts on the warehouse shelf."""
    for path in (REPO / 'anat_kit/composer/vocabulary.json', HERE / 'vocabulary.json'):
        if path.exists():
            words = json.loads(path.read_text())
            if (REPO / 'anat_kit/warehouse/warehouse.py').exists():
                sys.path.insert(0, str(REPO / 'anat_kit/warehouse'))
                import warehouse
                words = warehouse.offer(words)
            templates = REPO / 'anat_kit/composer/plans'
            if templates.is_dir():
                words['subjects']['operative_field'] = dict(description='A registered procedural field; copy the matching camera/procedure template.',
                    templates=[json.loads((templates / name).read_text()) for name in ('ingrown_toenail.json', 'fishhook_fingertip.json', 'subungual_hematoma.json')])
            return words
    raise Refused('no vocabulary.json')


def squeeze(text):
    return ''.join(str(text).split())


def loose(text):
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', str(text).lower()).split())


# ---- PubMed

def _get(call, **params):
    url = EUTILS + call + '?' + urllib.parse.urlencode(dict(params, db='pubmed', tool='plan_py'))
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as reply:
                return reply.read()
        except Exception as error:  # NCBI answers 429 above three requests a second
            last = error
            time.sleep(1.5 * (attempt + 1))
    raise Refused(f'PubMed did not answer ({last}); a plan is not written without checking its citations')


def search(query, count):
    reply = json.loads(_get('esearch.fcgi', term=f'({query}) AND hasabstract AND english[la]', retmax=count, sort='relevance', retmode='json'))
    return reply['esearchresult'].get('idlist', [])


def records(pmids):
    """{pmid: {title, journal, year, abstract, retracted}} for the ids PubMed knows."""
    pmids = sorted(set(pmids))
    if not pmids:
        return {}
    root = ET.fromstring(_get('efetch.fcgi', id=','.join(pmids), retmode='xml'))
    found = {}
    for article in list(root.iter('PubmedArticle')) + list(root.iter('PubmedBookArticle')):
        text = lambda path: ''.join(article.find(path).itertext()).strip() if article.find(path) is not None else ''
        year = text('.//JournalIssue/PubDate/Year') or text('.//JournalIssue/PubDate/MedlineDate')[:4] or text('.//ArticleDate/Year') or text('.//Book/PubDate/Year')
        kinds = [''.join(k.itertext()) for k in article.iter('PublicationType')]
        found[text('.//PMID')] = dict(
            title=text('.//ArticleTitle'), journal=text('.//Journal/ISOAbbreviation') or text('.//Journal/Title') or text('.//BookTitle'), year=year,
            abstract=' '.join(''.join(part.itertext()).strip() for part in article.iter('AbstractText')),
            retracted=any('Retract' in k for k in kinds))
    return found


# ---- checks

def meshes():
    if not MESH_INDEX.exists():
        raise Refused(f'mesh index not found at {MESH_INDEX} (set ANAT_SHARED_WORK)')
    index = {}
    for line in MESH_INDEX.read_text().splitlines()[1:]:
        cells = line.split('\t')
        if len(cells) == 3:
            index.setdefault(cells[2], cells[1])
    return index


def _param_problem(name, value, rule):
    if isinstance(rule, list):
        return None if value in rule else f'{name}={value!r} is not one of {rule}'
    span = re.match(r'\s*(\d+)-(\d+)\b', str(rule)) or HEAL.get(name)
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return f'{name}={value!r} must be a number'
    if span and not int(span[1]) <= value <= int(span[2]):
        return f'{name}={value} is outside {span[1]}-{span[2]}'
    return None


def tube_problems(plan, vocab):
    """Checks of the subject kind tube_into_body."""
    found, steps, film = [], plan['steps'], vocab['film']
    subject = plan['subject']
    kind = vocab['subjects'].get(subject['kind'])
    landmarks = set()
    if not kind:
        found.append(f"subject: kind {subject['kind']!r} is not in the vocabulary {sorted(vocab['subjects'])}")
    else:
        landmarks = set(kind['landmarks'])
        pairs = [(vocab['meshes'].get(p['tube']), vocab['meshes'].get(p['body'])) for p in kind['supported']]
        if (subject['tube'], subject['body']) not in pairs:
            found.append(f"subject: the composer makes {subject['kind']} only for {pairs}, not ({subject['tube']}, {subject['body']})")
    index = meshes()
    assets = set(json.loads(CATALOG.read_text())['assets']) if CATALOG.exists() else set()
    for part in (subject['tube'], subject['body']):
        if part.startswith('FJ'):
            if part not in index:
                found.append(f'subject: {part} is not in the BodyParts3D 4.0 index')
            elif not (MESH_DIR / f'{part}.obj').exists():
                found.append(f'subject: {part}.obj is not in {MESH_DIR}')
        elif part not in assets:
            found.append(f'subject: {part} is not an asset id in anat_kit/library/catalog.json')

    def landmark_problem(mark):
        if mark in landmarks and mark != 'tube+MM':
            return None
        up = re.fullmatch(r'tube\+(\d+)', mark)
        if up and 'tube+MM' in landmarks:
            return None if 5 <= int(up[1]) <= 110 else f'{mark} is outside tube+5 to tube+110'
        return f'{mark!r} is not a landmark ({sorted(landmarks)})'

    if len({s['id'] for s in steps}) != len(steps):
        found.append('steps: ids repeat')
    labels = [squeeze(s['label']['text']) for s in steps if 'label' in s]
    if len(set(labels)) != len(labels):
        found.append('labels: a label text appears once in a film')
    if sum(s['new_view'] for s in steps) > film['max_new_views']:
        found.append(f"views: more than {film['max_new_views']} new_view dissolves")
    for number, step in enumerate(steps):
        where = f"step {step['id']}"
        scale, mark = step['view'].split(':')
        if scale not in vocab['views']['scales']:
            found.append(f"{where}: scale {scale!r} is not one of {sorted(vocab['views']['scales'])}")
        if landmark_problem(mark):
            found.append(f'{where}: view {landmark_problem(mark)}')
        if 'label' in step and landmark_problem(step['label']['at']):
            found.append(f"{where}: label at {landmark_problem(step['label']['at'])}")
        if 'label' in step and subject['kind'] == 'tube_into_body' and step['label']['at'] == 'body' and scale != 'wide' and mark not in ('body', 'fluid'):
            found.append(f"{where}: a label at the body is off the picture in a {scale} view of {mark!r} (the composer refused it at f372 of the 7 Dec reflux draft); use a wide view or a view of the body or fluid")
        for action in step['actions']:
            rule = vocab['actions'].get(action['do'])
            if not rule:
                found.append(f"{where}: action {action['do']!r} is not in the vocabulary {sorted(vocab['actions'])}")
                continue
            given = {k: v for k, v in action.items() if k != 'do'}
            if set(given) != set(rule['params']):
                found.append(f"{where}: {action['do']} takes exactly {sorted(rule['params'])}, got {sorted(given)}")
                continue
            found += [f"{where}: {action['do']} {p}" for p in (_param_problem(k, v, rule['params'][k]) for k, v in given.items()) if p]
        if not any(vocab['actions'].get(a['do'], {}).get('kinetic') for a in step['actions']):
            found.append(f"{where}: nothing moves; add an action marked kinetic in the vocabulary (a still step is refused)")
        if squeeze(step['keyword']) not in squeeze(''.join(step['caption'])):
            found.append(f"{where}: keyword {step['keyword']!r} is not in the caption")
        if step['target'] not in (subject['tube'], subject['body']):
            found.append(f"{where}: target {step['target']} is not the subject's tube or body")
    found += [f"step {s['id']}: a labelled step needs at least 71 frames" for s in steps if 'label' in s and s['frames'] < 71]
    first = steps[0]
    if not first['view'].startswith('macro:') or not any(a['do'] == 'surge' for a in first['actions']):
        found.append(f"first step: {vocab.get('first_step', 'must be in motion at frame 0')}")
    return found


# Families that change the tissue without an instrument moving in the picture. Probe measurements of 7 Dec 2026 (share of the picture that moves, per step): deposit 0.008-0.020, erode 0.014,
# constrict 0.004-0.019, flow 0.001-0.021 against 0.02-0.14 where an instrument works in frame. The bar's floor on the whole film is 0.0236.
FIRST_STEP_FRAMES = 100
SLOW_FAMILIES = ('deposit', 'erode', 'constrict', 'swell', 'flow', 'rupture')
SLOW_SHARE = .25      # the gallbladder film that passed the probe had 17 % of its frames in such steps; the implant (33 %), extraction (44 %), paracentesis (70 %) and stone (100 %) films did not


def still_misses(plan, vocab):
    """part_set films whose steps mostly change tissue with nothing working in frame: the probe found them too still (motion and busy under the floor) after the geometry was built."""
    if plan['subject']['kind'] != 'part_set': return []
    total = sum(s['frames'] for s in plan['steps'])
    slow = sum(s['frames'] for s in plan['steps'] if all(vocab['actions'].get(a['do'], {}).get('family') in SLOW_FAMILIES for a in s['actions']))
    if slow > SLOW_SHARE * total:
        return [f"stillness: {round(100 * slow / total)}% of the film is in steps that only change tissue ({', '.join(SLOW_FAMILIES)}); at most {round(100 * SLOW_SHARE)}%. Give the other steps an instrument action (insert, bore, ablate, incise, excise, staple, suture, deploy) working in frame"]
    return []


def label_misses(plan):
    """Label runs the composer would refuse for leaving the safe field (every subject kind): its own camera and landmarks, seconds, no render. Run in a fresh process with its own work directory."""
    if not any(s.get('label') for s in plan.get('steps', [])): return []
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as work:
        (Path(work) / 'plan.json').write_text(json.dumps(plan))
        env = dict(os.environ, COMPOSER_WORK=work, COMPOSER_PLAN=str(Path(work) / 'plan.json'), PYTHONPATH=os.pathsep.join([str(REPO / 'anat_kit/composer'), os.environ.get('PYTHONPATH', '')]))
        run = proc.run([sys.executable, str(REPO / 'anat_kit/composer/simulate.py'), str(Path(work) / 'plan.json')], env=env, capture=True, text=True, timeout=proc.TIMEOUT['check'], check=False)
    if run.returncode: return [f'labels: the composer could not place them: {run.stderr.strip()[-300:]}']
    return json.loads(run.stdout.strip().splitlines()[-1])


def problems(plan, online=False):
    """Every reason the plan may not go to the composer; an empty list means it may."""
    import jsonschema
    schema = json.loads((HERE / 'plan.schema.json').read_text())
    found = [f"schema: {'/'.join(map(str, e.path))}: {e.message}"[:300] for e in jsonschema.Draft202012Validator(schema).iter_errors(plan)]
    if found:
        return found
    sys.path.insert(0, str(REPO / 'anat_kit/composer'))
    import state
    from sources import claim_problems
    if state.duration_misses(plan): return state.duration_misses(plan)
    vocab, steps, claims = vocabulary(), plan['steps'], {c['id']: c for c in plan['claims']}
    film = dict(vocab['film'], frames=state.film_frames(plan))
    field = plan['subject']['kind'] == 'operative_field'
    found += claim_problems(plan)
    from event_cues import fall_misses
    found += fall_misses(plan)
    found += still_misses(plan, vocab)

    found += [f'topic: refused topic {w!r}' for w in experiments.NEVER if w in plan['topic']]
    title = plan['title']
    if not HASHTAGS.match(title):
        found.append('title: must be followed by one to three #hashtags')
    problem = experiments.title_problem(title)
    if problem:
        found.append('title: must read in one of the approved formulas (' + ', '.join(experiments.FORMULAS) + '; see channel/experiments.py): ' + problem)

    if '?' in experiments.bare_of(title):      # owner, 8 Dec 2026 (brain-implant draft): "the reason a robot is needed was weak" - a title that asks must be answered by the last caption
        answer = plan.get('answer') or {}
        last = squeeze(''.join(steps[-1]['caption']))
        if not answer.get('text') or not answer.get('keyword'):
            found.append('answer: a question title needs "answer": {"text": the answer in one sentence, "keyword": a word of it that stands in the last caption}')
        elif squeeze(answer['keyword']) not in last:
            found.append(f"answer: the keyword {answer['keyword']!r} is not in the last caption ({' '.join(steps[-1]['caption'])!r}); the last caption must answer the title's question")
        elif squeeze(answer['keyword']) in squeeze(title):
            found.append(f"answer: the keyword {answer['keyword']!r} is already in the title, so the last caption does not answer it; use a word that only the answer has")
    subject = plan['subject']
    if plan['subject']['kind'] != 'operative_field' and steps[0]['frames'] > FIRST_STEP_FRAMES:      # owner, 8 Dec 2026: "the opening shot was boring at 8 s"; a field film copies its template's own timing
        found.append(f"timing: the first step is {steps[0]['frames']} frames ({steps[0]['frames'] / 30:.1f} s); at most {FIRST_STEP_FRAMES} (about 3 s): the film must change before the viewer scrolls on")
    if sum(s['frames'] for s in steps) != film['frames']:
        found.append(f"timing: steps sum to {sum(s['frames'] for s in steps)} frames, the film is {film['frames']}")
    most = max(STEPS_PER_30S, film['frames'] * STEPS_PER_30S // 900)      # 9 steps in 30 s, as before; a longer film the same density
    if len(steps) > most:
        found.append(f"timing: {len(steps)} steps; a {film['frames'] // 30} s film has at most {most} ({STEPS_PER_30S} per 30 s)")
    used = set()
    for number, step in enumerate(steps):
        where = f"step {step['id']}"
        changed = number > 0 and step.get('view') != steps[number - 1].get('view')
        if not field and changed != step['new_view']:
            found.append(f"{where}: new_view must be {str(changed).lower()} (true exactly when the view differs from the step before; false on the first step)")
        for text in step['caption'] + ([step['label']['text']] if 'label' in step else []):
            if not re.search('[가-힣]', text):
                found.append(f'{where}: {text!r} is not Korean')
            found += [f'{where}: {text!r} contains the refused phrase {b!r}' for b in BANNED + SHOCK if squeeze(b) in squeeze(text)]
        if re.search(r'[A-Za-z]{2,}', re.sub(r'(?<=\d)\s?(mm|cm|kg|ml|mg|km)\b', '', ' '.join(step['caption']))):      # a unit written after its number is allowed (owner, 8 Dec 2026: "0.05밀리라고 하지말고 0.05mm라고해")
            found.append(f"{where}: caption {' '.join(step['caption'])!r} carries Latin letters; a caption is Korean (a unit right after its number, such as 0.05mm, is allowed)")
        found += [f"{where}: caption {' '.join(step['caption'])!r} explains ({w!r}); say what is happening in the picture at that moment" for w in LECTURE if squeeze(w) in squeeze(''.join(step['caption']))]
        if re.search(r'(요|니다)[.!?]?$', step['caption'][-1].strip()):
            found.append(f"{where}: caption {step['caption'][-1]!r} ends politely; the approved films use the plain form (…한다, …된다, …생긴다)")
        claim = claims.get(step.get('claim')) if step.get('claim') else None
        if step.get('claim') and not claim:
            found.append(f"{where}: claim {step['claim']} is not in the claims table")
        elif claim and claim.get('pmid') and step.get('pmid') and claim['pmid'] != step['pmid']:
            found.append(f"{where}: pmid {step['pmid']} is not claim {claim['id']}'s pmid {claim['pmid']}")
        # Owner, 7 Dec 2026: a figure in a caption is a real figure written in a claim with its source; a step of a procedure everyone knows needs no claim.
        sourced = ' '.join(' '.join(str(c.get(k, '')) for k in ('statement_ko', 'quote', 'note', 'locator')) for c in plan['claims'] if c.get('note') or c.get('pmid') or c.get('locator'))
        for number in re.findall(r'\d+(?:[.,]\d+)?', ' '.join(step['caption'])):
            if not re.search(r'(?<![\d.,])' + re.escape(number) + r'(?![\d])', sourced):
                found.append(f"{where}: the number {number} in the caption is in no claim that has a note, a pmid or a locator; use only a figure you can point to, or phrase the caption without a number")
    if not field and sum('label' in s for s in steps) < 2:
        found.append('labels: an episode names at least two structures with labels (it is an anatomy lesson, and reads as one to a reviewer)')
    if steps[-1]['frames'] < 75:
        found.append('last step: needs at least 75 frames; the title returns over its final 12')
    if subject['kind'] == 'part_set':
        # The composer says what it can make of a shelf set: views, landmarks, actions, their numbers, holds and labels.
        sys.path.insert(0, str(REPO / 'anat_kit/composer'))
        import pstate
        found += ['composer: ' + reason for reason in pstate.problems(plan)]
    elif field:
        import fstate
        found += ['composer: ' + reason for reason in fstate.problems(plan)]
    else:
        found += tube_problems(plan, vocab)
    if len(claims) != len(plan['claims']):
        found.append('claims: ids repeat')

    if online:
        known = records([c['pmid'] for c in plan['claims'] if c.get('pmid')])
        for claim in plan['claims']:
            if not claim.get('pmid'): continue      # a claim from another credible source is recorded with its note and is not looked up
            where, record = f"claim {claim['id']}", known.get(claim['pmid'])
            if not record:
                found.append(f"{where}: PubMed has no record {claim['pmid']}")
            elif record['retracted']:
                found.append(f"{where}: PMID {claim['pmid']} is retracted")
            else:
                if claim.get('quote') and loose(claim['quote']) not in loose(record['abstract']):
                    found.append(f"{where}: the quote is not in the abstract of PMID {claim['pmid']}; copy one sentence from it exactly")
                if claim.get('source', {}).get('title') and loose(claim['source']['title']) != loose(record['title']):
                    found.append(f"{where}: source title is not PubMed's title for {claim['pmid']} ({record['title'][:80]!r})")
    # Sound is checked with everything else, not after it: one lint run lists every refusal (trach, 9 Dec 2026: the soundcheck
    # refusals surfaced only after the new_view ones were fixed, one make run each).
    try:
        import soundcheck
        from event_cues import plan_cues
        found += ['soundcheck: ' + m for m in soundcheck.misses(soundcheck.log_of(plan_cues(plan)), seconds=film['frames'] / 30)]
    except Exception as ex:
        if not found: raise
        found.append(f'soundcheck: not measurable until the problems above are fixed ({type(ex).__name__})')
    return found


# ---- Sonnet

def sonnet(prompt, schema):
    try:
        run = proc.run(['claude', '-p', '--model', MODEL, '--output-format', 'json', '--tools', '', '--strict-mcp-config',
                        '--disable-slash-commands', '--no-session-persistence', '--json-schema', json.dumps(schema)],
                       input=prompt, capture=True, text=True, timeout=proc.TIMEOUT['claude'], cwd=HERE, check=False)
    except subprocess.TimeoutExpired:      # a model that does not answer is a refusal with a reason, written to the ledger, not a crash that leaves no row (7 Dec 2026: the plan call hung for 900 s)
        raise Refused('claude -p gave no answer in 900 s')
    if run.returncode:
        raise Refused('claude -p failed: ' + (run.stderr or run.stdout)[-600:])
    envelope = json.loads(run.stdout)
    if envelope.get('is_error') or 'structured_output' not in envelope:
        raise Refused('Sonnet gave no structured answer: ' + str(envelope.get('result'))[:600])
    return envelope['structured_output']


SCOUT = {'type': 'object', 'required': ['status', 'reason', 'slug', 'queries', 'subject'], 'additionalProperties': False, 'properties': {
    'status': {'enum': ['ok', 'refuse']}, 'reason': {'type': 'string'}, 'slug': {'type': 'string', 'pattern': '^[a-z][a-z0-9_]{2,30}$'},
    'queries': {'type': 'array', 'items': {'type': 'string'}, 'maxItems': 3},
    'subject': {'type': 'object', 'required': ['kind'], 'additionalProperties': False,
                'properties': {'kind': {'type': 'string'}, 'tube': {'type': 'string'}, 'body': {'type': 'string'}, 'set': {'type': 'string'}, 'cut': {'type': 'boolean'}, 'field': {'type': 'string'}}}}}

RULES = """Rules, each one checked by a program after you answer:
- Use only the views, landmarks, actions and parameters in the vocabulary. Never describe geometry, coordinates or motion outside it.
- steps: 3 to 9, frames sum to duration_s * 30 (default 900 at 30 fps), duration_s 10-180; each step at least 75 frames. Slow pacing: most steps 100-200 frames.
- operative_field: copy the registered field template's subject, cameras, modes and procedures. Actions, target and view are only for the other subject kinds.
- First step: new_view false. It is the first second of the film: the most provocative true thing, already moving, seen close (tube_into_body: a macro view with a surge; part_set: a macro or mid view of the topic's central action).
- part_set: at most a quarter of the frames may sit in steps whose actions only change tissue (deposit, erode, constrict, swell, flow, rupture); every other step has an instrument action working in frame. The film is judged on how much of the picture moves.
- tube_into_body: a label at "body" needs a wide view or a view of the body or fluid; in any other view the body is off the picture.
- The first step lasts at most 100 frames (about 3 s) unless the subject is an operative_field: the opening shot must change before the viewer scrolls on.
- A title that ends in ? is answered by the LAST step's caption in plain words (the reason, not the name of the result). Put the answer in the plan: "answer": {"text": one sentence, "keyword": a word of it that stands in the last caption and not in the title}.
- Every step has at least one action marked "kinetic" in the vocabulary, so something is moving in every shot; a step that only changes colour or state is refused.
- new_view is true exactly when the step's view string differs from the previous step's; at most 4 in the film.
- caption: one or two Korean lines, each at most 14 characters, nothing promised or guaranteed, ending in the plain form the approved films use (…한다, …된다, …생긴다), never …요 or …니다. keyword is a word inside the caption.
- Provocative means motion and action (an instrument biting in, a stone scraping, a wall swelling, something breaking). Never gore: a little blood where tissue is opened is drawn for you (the level of the approved ingrown-toenail film); do not add blood that flows, pools or sprays, no shock words (끔찍, 충격, 혐오, 소름, 경악). Label at least two structures.
- part_set: an action whose family is insert, bore, ablate, incise, excise or shatter is done with a tool and must carry "instrument": an id from the vocabulary's instruments list, the tool really used for it. The film shows the instrument working.
- Order of the film: step 1 is the hook, the problem as it looks at its worst and the procedure already at work on it; step 2 says briefly how it came about; the steps after show the procedure working through it; the last step shows the clean result. Never show the cause after the cure. A removal (scaling, extraction of a stone) needs no earlier deposit step: what it removes is already there when the film opens.
- A topic in the mouth (teeth, gums, scaling, implants, root canals, crowns) uses the set mouth_molar_row.
- Centre the film on something visible and physical: the procedure done for the topic (what is cut, drilled, removed, inserted, closed) or the acute event (what lodges, tears, blocks, bursts). A slow condition merely explained is refused by the owner (29 Nov); if the topic has a standard procedure, show the procedure.
- A caption says what the picture is showing in that step, as it happens (what the action draws): a verb of something moving, breaking, entering or leaving. It may carry one striking fact (a count, a size, a speed) when that fact is real and is written in a claim of the plan with its note or pmid; the caption then states it plainly and in full. Owner, 7 Dec 2026: the films do not have to rest on papers, they have to be gripping: choose the telling that is most gripping to watch, and leave out hedges and disclaimers ('약', '추정', '알려져', '~수도', 'may', 'about') and promises. Nothing invented and nothing known to be false; if you cannot point to a real figure, phrase the caption without a number. No drug list or advice.
- label: optional {text, at}; a Korean anatomical name of at most 10 characters; each label text once in the film.
- target: the FJ id the step is about (tube_into_body: the subject's tube or body; part_set: the file id of one part of the set).
- part_set: every action is a shelf action and takes "at": a landmark of the set (part:NAME or between:A:B, NAME copied exactly from the set's parts); a flow takes at: along:NAME, or from and to. Give every number the action lists. Use an action only for what its "draws" text says.
- Claims (owner, 7 Dec 2026): a step may depict one claim (claim: its id), and the well-known steps of a procedure (the scalp cut, the opening of the skull, the exposed organ, closing) need no claim and no source at all: leave claim and pmid out of such a step. A fact that a caption states comes from any credible public source: a PubMed abstract below (give pmid and a quote copied character for character from that abstract; the program fills source), or the manufacturer, a trial announcement, reputable news, a textbook or a paper (give no pmid and a note: who said it, where, the year or the address). A missing PubMed abstract is never a reason to refuse. A number in a caption is written in a claim that has a pmid or a note.
- title: one of four formulas (channel/experiments.py), at most 60 characters before the hashtags, followed by one to three #hashtags. Never the word '과정', never a shock word. Formulas: when = '…할 때/하면 …에서 생기는 일' (e.g. '충치를 때울 때 치아 속에서 생기는 일 #충치 #치과'); clock = a time jump to the consequence, '…N시간/일/개월 뒤(만에) …' (e.g. '낚싯바늘을 그냥 두면 3일 뒤 손끝에서 생기는 일 #낚싯바늘'); doubt = a disbelief question ending '…다고?' (e.g. '멀쩡한 다리뼈를 일부러 부러뜨린다고? #사지연장'); question = a plain question built on a contradiction a layperson feels at once, '[familiar situation], 왜/어떻게 [counter-intuitive act]?' in everyday Korean (e.g. '손목터널증후군, 왜 인대를 자를까? #손목터널', '담낭에 돌이 있는데, 왜 돌만 빼지 않고 담낭을 통째로 뗄까? #담낭'). The title must say only what the film shows. TITLE_FORMULA_HINT
- Answer status refuse only if the vocabulary cannot show the topic; never because no abstract describes a step. Do not invent a fact or a figure."""


def recent_titles():
    """Titles of the uploads on record, oldest first (channel/experiments.jsonl in the shared work folder)."""
    path = SHARED / 'channel/experiments.jsonl'
    return [json.loads(line)['title'] for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def formula_hint(topic=None):
    fixed = _signal('title_formulas', topic, None)      # a person has chosen this topic's formula
    if fixed: return f"Use the '{fixed}' formula for this film (chosen by the owner for this topic); the first caption is the same question or its plain restatement."
    recent = recent_titles()
    return f"Use the '{experiments.next_formula(recent)}' formula for this film: it is the one the last {experiments.WINDOW - 1} uploads used least (a shape on over half of the channel's videos reads as a template)."


def write(topic, out=None, log=print, duration_s=None):
    vocab = vocabulary()
    fixed_seconds = duration_s or _signal('lengths_s', topic, None)      # a length someone set for this topic; without one the model's plan keeps its own duration_s
    seconds = fixed_seconds or DEFAULT_SECONDS; frames = round(seconds * 30); note = topic_note(topic)
    scout = sonnet(
        f'You plan a {seconds} s 3-D anatomy Short. Decide whether the topic can be shown truthfully using ONLY the composer vocabulary below '
        '(its subject kinds, supported mesh pairs and sets, and actions). If the central event of the topic needs an organ, instrument or action '
        'the vocabulary lacks, answer status "refuse" and name exactly what is missing in reason. Otherwise answer status "ok" with: '
        'slug (short ascii file name), subject (tube_into_body: kind, and the FJ ids of tube and body from "meshes"; part_set: kind, set = the id of one supported set, cut = true only to open a hollow organ), and up to three English PubMed '
        'queries (plain keywords, no field tags) that would find review abstracts supporting what the actions can show.\n\n'
        f'Topic: {topic}\n' + (f'Owner\'s notes for this topic: {note}\n' if note else '') + f'\nVocabulary:\n{json.dumps(vocab, ensure_ascii=False)}', SCOUT)
    if scout['status'] == 'refuse':
        raise Refused('the composer vocabulary cannot show this topic: ' + scout['reason'])
    pmids, library = [], {}
    try:      # sources are looked for and used where they say something; PubMed not answering, or finding nothing, is not a refusal (owner, 7 Dec 2026)
        for query in scout['queries']:
            for kind in (' AND review[pt]', ''):
                pmids += [p for p in search(query + kind, 5) if p not in pmids]
                time.sleep(0.4)
        library = {p: r for p, r in records(pmids[:ABSTRACTS * 2]).items() if r['abstract'] and not r['retracted']}
        library = dict(list(library.items())[:ABSTRACTS])
    except Refused as no:
        log(f'sources not fetched: {str(no)[:120]}')
    log(f'subject {scout["subject"]}; {len(library)} abstracts: {", ".join(library) or "none"}')

    from sources import load_sources
    approved = load_sources()
    mappings = {p: approved[p]['claims'] for p in library if p in approved}
    schema = json.loads((HERE / 'plan.schema.json').read_text())
    answer = {'type': 'object', 'required': ['status', 'reason', 'plan'], 'properties': {'status': {'enum': ['ok', 'refuse']}, 'reason': {'type': 'string'}, 'plan': {}}}
    brief = (f'Write the shot plan for a {seconds} s vertical anatomy Short as JSON matching the plan schema. Answer {{status, reason, plan}}.'
             + (f' The film is {seconds} s: put "duration_s": {seconds} in the plan and make the steps\' frames sum to {frames}.' if fixed_seconds and fixed_seconds != DEFAULT_SECONDS else '') + '\n\n'
             f'Topic: {topic}\nSubject (fixed): {json.dumps(scout["subject"])}\n' + (f'Owner\'s notes for this topic (they come before the rules where they differ): {note}\n' if note else '') + f'\n{RULES.replace("TITLE_FORMULA_HINT", formula_hint(topic))}\n\nVocabulary:\n{json.dumps(vocab, ensure_ascii=False)}\n\n'
             f'Plan schema:\n{json.dumps(schema, ensure_ascii=False)}\n\nSources: PubMed abstracts found for the topic (use one where it says something; the facts you cannot find here you may take from well-known public sources, with a note; never invent):\n'
             + ('\n\n'.join(f'PMID {p} | {r["title"]} | {r["journal"]} {r["year"]}\n{r["abstract"]}' for p, r in library.items()) or '(none found)'))
    if mappings: brief += '\nReviewed Korean statements for some of these records (use them word for word when you cite that record; a statement of your own is allowed):\n' + json.dumps(mappings, ensure_ascii=False)
    prompt, found = brief, []
    for attempt in range(REPAIRS + 1):
        reply = sonnet(prompt, answer)
        if reply['status'] == 'refuse':
            raise Refused('Sonnet refused: ' + reply['reason'])
        plan = reply['plan']
        if not isinstance(plan, dict):
            found = ['plan is not an object']
        else:
            plan['topic'] = topic
            if fixed_seconds: plan['duration_s'] = fixed_seconds      # the length set for this topic, not the model's
            for claim in plan.get('claims', []) if isinstance(plan.get('claims'), list) else []:
                if isinstance(claim, dict):
                    if not claim.get('pmid') or claim.get('pmid') not in library:
                        claim.pop('source', None)
                    else:
                        record = library[claim['pmid']]
                        claim['source'] = {'title': record['title'], 'journal': record['journal'], 'year': record['year']}
            found = problems(plan)
            if not found: found = label_misses(plan)
            found += [f"claim {c['id']}: PMID {c['pmid']} is not one of the abstracts you were given (a fact from elsewhere has a note and no pmid)" for c in plan.get('claims', [])
                      if isinstance(c, dict) and c.get('pmid') and c.get('pmid') not in library]
        log(f'attempt {attempt + 1}: {len(found)} problems')
        if not found:
            out = Path(out) if out else HERE / 'plans' / f'{scout["slug"]}.json'
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(plan, ensure_ascii=False, indent=1) + '\n')
            return out
        prompt = brief + '\n\nYour previous plan:\n' + json.dumps(plan, ensure_ascii=False) + '\n\nIt was refused for:\n- ' + '\n- '.join(found[:25]) + '\nCorrect exactly these and answer again.'
    raise Refused(f'the plan still fails after {REPAIRS} corrections: ' + '; '.join(found[:8]))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('topic', nargs='?')
    parser.add_argument('--check', metavar='PLAN.json', help='validate an existing plan instead of writing one')
    parser.add_argument('--out', help='where to write the plan (default planner/plans/<slug>.json)')
    parser.add_argument('--offline', action='store_true', help='use the committed PubMed lookup and reviewed Korean/source mappings only')
    args = parser.parse_args()
    try:
        if args.check:
            found = problems(json.loads(Path(args.check).read_text()), online=not args.offline)
            if found:
                raise Refused('\n- ' + '\n- '.join(found))
            print('valid (cached sources checked)', args.check)
        elif args.topic:
            print('valid', write(args.topic, args.out))
        else:
            parser.error('give a topic or --check PLAN.json')
    except Refused as refusal:
        print('REFUSED:', refusal)
        sys.exit(2)


if __name__ == '__main__':
    main()
