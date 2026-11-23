"""langcheck.py <channel-key> <video-id> [...]: read back snippet.defaultLanguage and defaultAudioLanguage through the
Data API (the channel's OAuth token) and exit 1 unless both equal the channel language. Run after every upM upload."""
import importlib.util, pathlib, sys

LANG = {'beastclash': 'en', 'guessthesentence': 'en', 'nannenderu': 'ja', 'myeotnyeon': 'ko', 'anatomy': 'ko'}
root = pathlib.Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('fq', root / 'factory/ops/queue.py')
fq = importlib.util.module_from_spec(spec); spec.loader.exec_module(fq)
key, ids = sys.argv[1], sys.argv[2:]
want = LANG.get(key)
if not want or not ids:
    sys.exit(f'usage: langcheck.py <{"|".join(LANG)}> <video-id> ...')
yt, mode = fq.youtube(key)
if mode != 'oauth':
    sys.exit(f'{key}: no OAuth token; cannot read private videos')
items = {i['id']: i['snippet'] for i in yt.videos().list(part='snippet', id=','.join(ids)).execute().get('items', [])}
bad = 0
for v in ids:
    s = items.get(v)
    got = (s.get('defaultLanguage'), s.get('defaultAudioLanguage')) if s else ('missing', 'missing')
    ok = got == (want, want)
    bad += not ok
    print(f'{v} defaultLanguage={got[0]} defaultAudioLanguage={got[1]} want={want} {"ok" if ok else "FAIL"}')
sys.exit(1 if bad else 0)
