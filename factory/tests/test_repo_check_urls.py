"""repo_check: citation URLs in specs/snapshots/meta pass the entropy rule; secrets still fail.
  .venv/bin/python factory/tests/test_repo_check_urls.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import repo_check as rc  # noqa: E402

# fixtures are assembled at runtime so this file itself carries no high-entropy literal
URL = 'https://www.usatoday.com/story/entertainment/tv-streaming/2026/10/23/' + 'laura-owens-clayton-echard-' + 'sentencing-pregnancy-fraud-bachelor/' + '92400353007'
TOK = 'Zx9qL2mV7tR4' + 'wB8nK3pD6sF1' + 'hJ5gC0yQ'
AT = chr(64)


def f(text, path):
    return rc.findings(text.encode(), path)


def test_spec_url_passes():
    assert 'entropy' not in f('{"url": "%s"}' % URL, 'episodes/specs/en001.json')
    assert 'entropy' not in f('url: %s\nbody text' % URL, 'episodes/specs/en001.sources/S1.txt')
    assert 'entropy' not in f('[Sources]\nUSA Today | %s\n' % URL, 'upload/pkg/en001_B/meta.txt')


def test_same_url_elsewhere_still_checked():
    assert 'entropy' in f('see %s' % URL, 'factory/notes.md')
    assert 'entropy' in f('{"link": "%s"}' % URL, 'episodes/specs/en001.json')


def test_secrets_still_fail():
    assert 'entropy' in f('{"url": "https://example.com/a?key=%s"}' % TOK, 'episodes/specs/x.json')
    assert 'entropy' in f('{"url": "https://hooks.slack.com/services/%s"}' % TOK, 'episodes/specs/x.json')
    assert 'credential-url' in f('{"url": "https://user' + ':' + TOK + AT + 'example.com/x"}', 'episodes/specs/x.json')
    assert 'provider-token' in f('{"url": "https://example.com/' + 'AI' + 'za' + TOK + 'abcdef"}', 'episodes/specs/x.json')
    assert 'entropy' in f('{"url": "%s", "note": "%s"}' % (URL, TOK), 'episodes/specs/x.json')


if __name__ == '__main__':
    for n, fn in sorted(globals().items()):
        if n.startswith('test_'):
            fn()
            print('ok', n)
