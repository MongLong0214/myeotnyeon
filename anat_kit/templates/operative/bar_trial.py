"""One Sonnet-solo run of a case, judged against the published masters.

    python bar_trial.py CASE --work DIR

Sonnet writes the data-only recipe; the template builds, the scene gates (penetration,
contact, occlusion, continuity, surface) run in preflight and assembly, the delivery-size
movie is rendered, and gates/approved_bar.py judges that file. No reviewer model runs.
Use a new DIR per run; `--cache` may be shared so identical shots are not rendered twice.
"""
import argparse
import json
import sys
import time
from pathlib import Path

from recipe import KIT, read, save

sys.path.insert(0, str(KIT / 'gates'))
sys.path.insert(0, str(KIT))


def run(root, case, cache):
    import approved_bar
    import trial
    started = time.time()
    report = trial.run(root, case, 'master', cache, True)
    folder = root / case
    author = read(folder / 'author.json')
    out = dict(case=case, status=report['status'], author=dict(models=author['models'], seconds=author['seconds'], fallback_rows=author['fallback']),
               held_preflights=report.get('held_preflights', {}))
    movie = folder / 'terminal.mp4'
    if report['status'] == 'master rendered' and movie.is_file():
        verdict = approved_bar.judge(movie)
        out.update(bar=verdict['row'], misses=verdict['misses'])
    else:
        out['misses'] = ['no delivery movie: ' + report['status']]
    out.update(seconds=round(time.time() - started), **{'pass': not out['misses']})
    if out['misses'] and out.get('bar'):
        # A miss becomes a template ticket; the nightly routine groups and escalates them.
        from improvement_log import append, finding
        append([finding(case, 'gate', 'Approved bar: ' + miss.split(':')[0].replace("'", ''), 'blocking', 'movie', str(folder / 'bar.json'),
                        kind='template_ticket', template='operative') for miss in out['misses']])
    save(folder / 'bar.json', out)
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case')
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--cache', type=Path)
    args = parser.parse_args()
    root = args.work.resolve()
    result = run(root, args.case, (args.cache or root / 'cache').resolve())
    print(json.dumps({k: result[k] for k in ('case', 'status', 'pass', 'misses', 'seconds')}, ensure_ascii=False))
    sys.exit(0 if result['pass'] else 1)
