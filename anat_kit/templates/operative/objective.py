"""Build one case from the certified asset library and judge it on objective gates only.

    python objective.py CASE --work DIR [--measure]

No language model scores the picture. Sonnet supplies the data-only recipe (rows and
captions from the closed step library). The verdict is the conjunction of the existing
gates (hard-tissue penetration, scalpel contact, instrument occlusion, picture continuity,
gingival surface, loudness and seam) and gates/realism.py on uncaptioned frames.

Production refuses any asset that is not certified. --measure builds with uncertified
candidates so the gap can be measured; such a run is marked measurement_only and can
never pass.
"""
import argparse
import json
import sys
import time
from pathlib import Path

from recipe import KIT, LIB, read, save
from render import Shots

sys.path.insert(0, str(KIT / 'gates'))
sys.path.insert(0, str(KIT / 'library'))
import load
import realism
from library_assets import CASE_ASSETS

REALISM_FRAMES = 2  # full-quality stills per shot; drafts stay at the cheap preset


def run(root, case, measure=False):
    import trial
    from quality import playback
    started = time.time()
    cat = load.catalog()
    assets, uncertified = load.require(CASE_ASSETS[case], measure)
    shots = list(dict.fromkeys([LIB['cases'][case]['hook_shot'], *LIB['cases'][case]['steps']]))
    extra = {shot: {'library': cat['version']} for shot in shots}
    cache = root / 'cache'
    report = trial.run(root, case, True, cache, True, extra)
    folder = root / case
    gates = folder / 'gates'
    author = read(folder / 'author.json')
    tag = 'draft1'
    preflight = read(gates / (tag + '_preflight.json'))
    result = dict(case=case, library=cat['version'], assets={k: v['status'] for k, v in assets.items()},
                  measurement_only=bool(uncertified), author=dict(models=author['models'], seconds=author['seconds'],
                  fallback_rows=author['fallback']), drafts=1, status=report['status'],
                  gates=dict(preflight=dict(errors=len(preflight['errors']), first=preflight['errors'][:3])))
    movie = folder / (tag + '.mp4')
    if movie.is_file() and not preflight['errors']:
        # assemble() has already raised on a continuity pop or leathery gingiva.
        sound = playback(movie, preflight['frames'])
        result['gates'].update(continuity=dict(errors=0), surface_look=dict(errors=0),
                               audio={k: sound[k] for k in ('lufs', 'true_peak_dbtp', 'seam_ok', 'peak_ok', 'continuous')})
        settings = report.get('drafts', [{}])[-1].get('settings') if report.get('drafts') else None
        settings = settings or {**LIB['cases'][case]['retest_defaults'], **{k: {**LIB['cases'][case]['retest_defaults'].get(k, {}), **v} for k, v in extra.items()}}
        big = Shots(cache, case, settings, preset='still')
        frames = []
        for shot in LIB['cases'][case]['steps']:
            count = LIB['steps'][shot]['frames']
            wanted = sorted({round((i + 1) * (count - 1) / (REALISM_FRAMES + 1)) for i in range(REALISM_FRAMES)})
            path, _ = big.load(shot, count, 'render', wanted)
            frames += [path / f'{f:04}.png' for f in wanted]
        measured = realism.certify(frames, 'gingiva')
        result['gates']['realism'] = measured
        audio_ok = all(sound[k] for k in ('seam_ok', 'peak_ok', 'continuous'))
        result['pass'] = bool(measured['pass'] and audio_ok and not uncertified)
    else:
        result['pass'] = False
    result['seconds'] = round(time.time() - started)
    save(folder / 'objective.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=CASE_ASSETS)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--measure', action='store_true')
    args = parser.parse_args()
    try:
        out = run(args.work.resolve(), args.case, args.measure)
    except PermissionError as refusal:
        parser.exit(2, str(refusal) + '\n')
    print(json.dumps({k: out[k] for k in ('status', 'pass', 'measurement_only', 'seconds', 'gates')}, ensure_ascii=False))
