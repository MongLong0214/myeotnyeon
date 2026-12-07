"""One variable per upload, written down before it goes out and judged at 48 hours (owner, 29 Nov 2026: no luck, run the channel as experiments).

    python channel/experiments.py add VIDEO_ID TOPIC "TITLE" VARIABLE VALUE "HYPOTHESIS" EXPECTED_ENGAGED_SHARE PUBLISH_AT_ISO
    python channel/experiments.py title "TITLE"       # the pre-upload title check alone; exit 1 when refused
    python channel/experiments.py judge               # also run by channel/analytics/api_pull.py after every daily pull

Rows live in channel/experiments.jsonl. Everything but the named variable is whatever the template fixes. `judge` fills
a row from the first channel/analytics/daily/api_*_anatomy.json pulled 48 hours or more after publication; a video the
analytics do not list yet stays open and is tried again on the next pull.
"""
import glob
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / 'experiments.jsonl'
DAILY = HERE / 'analytics/daily'
PACIFIC = timezone(timedelta(hours=-8))      # YouTube Analytics days are US Pacific
# Measured on api_2026-11-29_anatomy.json: engaged views / views, average view percentage.
BASELINES = {'pC7AKOn8K5A': dict(topic='신경치료', engaged=0.42, avg_view_pct=85.6), '2tbYSlfD1DA': dict(topic='사랑니', engaged=0.43, avg_view_pct=72.0)}
# Title formulas the channel may use (owner 29 Nov "one variable per upload"; widened 1 Dec after the TubeLab-guide scan, research/growth/tubelab_2026-12-01/).
# Evidence is the scan of 20 Shorts channels: a formula's own-channel lift is small (median 1.0-1.2x), so the shape is a floor (fewer flops), not a ceiling.
#   when:  "...할 때/하면 ...에서 생기는 일"        own 신경치료 6,640 views (4.4x our median); 바디툰 "인도에 여행을 가면 몸에서 벌어지는 일" 3.3M; flop rate 12% vs 30% for other shapes (51 titles, 4 channels)
#   clock: "...N시간/일/개월 뒤(만에) ..."          time jump to the consequence; 7 titles on 3 channels, median 7.3x their channel median; 칼 끝의 인류사 5 of its 6 top videos. Untested on this channel
#   doubt: "...다고?"                              13 titles on 2 channels, median 1.15x (바디툰 1.37M, 몸속이야기 3D flat). Untested on this channel
#   question: "[familiar situation], 왜/어떻게 [counter-intuitive act]?"   market study of 7 Dec 2026 (the growth research report of that day): a Korean channel with this format and our topics gets a median of about 139,000 views a Short against our 1,600, and its first line is always a plain question on a contradiction;
#             our own best recent video is titled as one ("손목터널증후군, 왜 인대를 자를까?"). The film then answers the question step by step and ends on the answer.
# A title in two formulas counts as the first of clock, doubt, when. "X 과정" stays refused (owner), and so do the shock words (advertiser suitability, owner 29 Nov; the policy's "unsatisfying or off-putting content" names shock value).
FORMULAS = {
    'clock': re.compile(r'(몇|\d+)\s?(분|시간|일|주|개월|달|년)\s?(뒤|후|만에|이 지나|째)'),
    'doubt': re.compile(r'다고\?!?$'),
    'when': re.compile(r'(때|면)\s.+(에서|에)\s?생기는 일$'),
    'question': re.compile(r'(왜|어떻게|뭘|무슨).{2,}[까나가지]\?!?$'),      # a plain question built on a contradiction a layperson feels at once (7 Dec 2026, below)
}
SHOCK = ('끔찍', '충격', '혐오', '소름', '경악', '잔인', '피범벅', '징그')
NEVER = ('포경', '스케일링')      # owner, 27 Nov and 30 Nov
WINDOW = 6                       # the audit skill's repetition test: a shape on over half of the videos (3 of 6 is the most)


def bare_of(title):
    return re.sub(r'#\S+', '', title).strip()


def formula_of(title):
    """The name of the first formula the title is in, or None."""
    bare = bare_of(title)
    return next((name for name, rule in FORMULAS.items() if rule.search(bare)), None)


def title_problem(title):
    """Why a title may not be uploaded, or None. Hashtags are not part of the form."""
    bare = bare_of(title)
    if re.search(r'과정$', bare):
        return f'"{bare}" is the refused form "X 과정" / "X 제거 과정"'
    if len(bare) > 60:
        return f'"{bare}" is {len(bare)} characters; a title over 60 is cut off in search'
    for word in SHOCK + NEVER:
        if word in bare:
            return f'"{bare}" contains {word!r}, which the owner refuses in a title'
    if not formula_of(bare):
        return f'"{bare}" is in none of the approved formulas: ' + '; '.join(FORMULAS)
    return None


def rotation_note(title, recent):
    """A warning, never a refusal: the title's formula would fill over half of the last WINDOW titles (the new one included)."""
    name = formula_of(title)
    last = list(recent)[-(WINDOW - 1):]
    if name and 2 * (sum(formula_of(t) == name for t in last) + 1) > WINDOW:
        return f'rotation: "{name}" would be on {sum(formula_of(t) == name for t in last) + 1} of the last {len(last) + 1} titles; use another formula (repetitive-content test)'
    return None


def next_formula(recent):
    """The formula to use next: the one used least among the last WINDOW - 1 titles, ties in the order of FORMULAS."""
    last = [formula_of(t) for t in list(recent)[-(WINDOW - 1):]]
    return min(FORMULAS, key=lambda name: last.count(name))


def read():
    return [json.loads(line) for line in ROWS.read_text().splitlines() if line.strip()] if ROWS.exists() else []


def write(rows):
    ROWS.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))


def add(video_id, topic, title, variable, value, hypothesis, expected, publish_at):
    problem = title_problem(title)
    if problem: raise SystemExit('title refused: ' + problem)
    note = rotation_note(title, [r['title'] for r in read()])
    if note: print('warning:', note)
    expected = float(expected)
    if not 0 < expected < 1: raise SystemExit('expected engagedViews/views is a share between 0 and 1')
    datetime.fromisoformat(publish_at)
    rows = read()
    if any(r['video_id'] == video_id for r in rows): raise SystemExit(video_id + ' already has a row')
    rows.append(dict(video_id=video_id, topic=topic, title=title, publish_at=publish_at, variable=variable, value=value, hypothesis=hypothesis,
                     expected_engaged=expected, baselines=BASELINES, recorded=datetime.now(timezone.utc).isoformat(timespec='seconds'), result=None))
    write(rows)
    print('recorded', video_id, variable, '=', value)


def judge():
    rows, files = read(), sorted(glob.glob(str(DAILY / 'api_*_anatomy.json')))
    if not rows or not files: return
    name = Path(files[-1]).name; data = json.loads(Path(files[-1]).read_text())
    days = data.get('daily', {}).get('rows', [])
    if not days: print('experiments: ' + name + ' has no daily table, so how far analytics reaches is unknown; nothing judged'); return
    # Analytics trails the clock by about three days. The pull covers a video's first 48 h only when its last day (US Pacific) ends after publish + 48 h; 48 h of wall time is not enough:
    # a video judged on its first hours would read as a swipe-away. Same rule as factory/day.py results().
    covered = datetime.fromisoformat(days[-1][0]).replace(tzinfo=PACIFIC) + timedelta(days=1)
    table = lambda key: {r[0]: dict(zip([h['name'] for h in data[key]['columnHeaders']], r)) for r in data.get(key, {}).get('rows', [])}
    swipe, video = table('shorts_swipe'), table('per_video')
    for r in rows:
        due = datetime.fromisoformat(r['publish_at']).astimezone(timezone.utc) + timedelta(hours=48)
        if r['result']: continue
        if covered < due:
            print('experiment', r['video_id'], 'is not judged: analytics in', name, 'reach', days[-1][0], 'and do not cover its first 48 h yet'); continue
        s, v = swipe.get(r['video_id']), video.get(r['video_id'])
        if not s or not v or not s['views']:
            print('experiment', r['video_id'], 'is due but', name, 'has no metrics for it yet'); continue
        engaged = round(s['engagedViews'] / s['views'], 4)
        r['result'] = dict(source=name, views=s['views'], engaged=engaged, avg_view_pct=v['averageViewPercentage'],
                           subs_per_1k=round(1000 * (v['subscribersGained'] - v['subscribersLost']) / v['views'], 3) if v['views'] else None,
                           met_expectation=engaged >= r['expected_engaged'])
        print('experiment', r['video_id'], r['variable'], '=', r['value'], '->', r['result'])
    write(rows)


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('add', 'title', 'judge'): raise SystemExit(__doc__)
    if sys.argv[1] == 'add': add(*sys.argv[2:10])
    elif sys.argv[1] == 'judge': judge()
    else:
        problem = title_problem(sys.argv[2]); print(problem or 'ok (' + formula_of(sys.argv[2]) + ')'); sys.exit(1 if problem else 0)
