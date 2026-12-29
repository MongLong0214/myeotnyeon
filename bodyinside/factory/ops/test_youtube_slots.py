import datetime as dt
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(tmp):
    os.environ.update(FACTORY_REGISTRY=str(tmp / 'registry.json'), FACTORY_LEDGER=str(tmp / 'ledger.json'), FACTORY_PKG=str(tmp / 'pkg'))
    spec = importlib.util.spec_from_file_location('factory_queue', HERE / 'queue.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class YouTubeSlots(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / 'registry.json').write_text(json.dumps({'channels': [
            dict(key='a', name='A', channel_id='UCaaa', package_prefix='q', publish_slots_kst=['12:00', '19:00']),
            dict(key='b', name='B', channel_id='UCbbb', package_prefix='en', publish_slots_kst=['09:00'], uploads_per_day=1)]}))
        for n in ('q1_B', 'q2_B', 'q3_B', 'en1_B', 'q4_B'):
            (self.tmp / 'pkg' / n).mkdir(parents=True)
            if n != 'q4_B':
                (self.tmp / 'pkg' / n / 'READY.txt').write_text('x')
        (self.tmp / 'pkg/q2_B/CTO_PASS.txt').write_text('ok')
        self.q = load(self.tmp)

    def test_gaps_follow_youtube_not_the_ledger(self):
        now = dt.datetime(2026, 12, 24, 21, 5, tzinfo=self.q.KST)
        reg = {'anatomy': dict(name='Body Inside', publish_slots_kst=['18:00'], uploads_per_day=1),
               'old': dict(name='Old', publish_slots_kst=['09:00'], paused=True)}
        video = lambda vid, privacy, at=None: dict(id=vid, status=dict(privacyStatus=privacy, **({'publishAt': at} if at else {})), snippet=dict(publishedAt='2026-12-23T00:00:00Z'))
        ear = video('ear-film', 'private', '2026-12-27T09:00:00Z')       # in no ledger.json, 'mismatch' in film_publish.jsonl
        gout, lipo = video('gout-film', 'private', '2026-12-25T09:00:00Z'), video('lipo-film', 'private', '2026-12-26T09:00:00Z')
        days = lambda *v: [t.strftime('%m-%d') for _, t in self.q.platform_gaps(reg, now, 72, lambda key: list(v))[0]]
        self.assertEqual(days(gout, lipo, ear), [])
        self.assertEqual(days(gout, lipo), ['12-27'])                                       # a real gap is still found
        self.assertEqual(days(gout, lipo, video('ear-film', 'private')), ['12-27'])      # private without a date covers nothing

        def broken(key):
            raise OSError('secret in here')
        gaps, unknown = self.q.platform_gaps(reg, now, 72, broken)
        self.assertEqual((gaps, unknown), ([], [('anatomy', 'OSError')]))                   # unread is unknown, never empty
        self.q.GAPS_FILE, self.q.GAPS_STATE = self.tmp / 'GAPS.txt', self.tmp / '.gaps_state.json'
        sent = []
        self.assertTrue(self.q.notify_gaps([], now, sent.append, unknown=self.q.unknown_lines(unknown, reg)))
        self.assertNotIn('Empty publish slots', sent[0])
        self.assertNotIn('secret', sent[0])
        self.assertIn('not checked', self.q.GAPS_FILE.read_text())

    def test_reach_sees_films_the_ledger_lacks(self):
        spec = importlib.util.spec_from_file_location('factory_watch', HERE / 'watch.py')
        w = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(w)
        now = dt.datetime(2026, 12, 25, 18, 30, tzinfo=self.q.KST)
        eyelid = dict(id='eyelid-film', status=dict(privacyStatus='public'), snippet=dict(publishedAt='2026-12-24T09:00:23Z', title='a film'),
                      statistics=dict(viewCount='22'))
        ledger = [dict(qid='x', channel='anatomy', video_id='old', state='published', publish_at='2026-12-20T18:00:00+09:00')]
        rows = w.with_platform(self.q, {'anatomy': {}, 'off': {'paused': True}}, ledger, lambda key: [eyelid])
        due = w.reach_candidates(rows, {}, now)
        self.assertEqual([e['video_id'] for e in due], ['eyelid-film'])
        sent = []
        w.reach_check(due, {'eyelid-film': eyelid}, {}, now, sent.append)
        self.assertIn('observed views 22', sent[0])

        # scheduled or private: never due, however old the ledger says it is
        ear = dict(id='ear-film', status=dict(privacyStatus='private', publishAt='2026-12-27T09:00:00Z'), snippet=dict(title='another film'))
        stale = [dict(qid='ear', channel='anatomy', video_id='ear-film', state='scheduled', publish_at='2026-12-24T09:00:00+09:00')]
        self.assertEqual(w.reach_candidates(w.with_platform(self.q, {'anatomy': {}}, stale, lambda key: [ear]), {}, now), [])
        # a film the ledger also has is one row, at YouTube's time; once checked it is not checked again
        both = [dict(qid='eyelid', channel='anatomy', video_id='eyelid-film', state='scheduled', publish_at='2026-12-29T18:00:00+09:00')]
        rows = w.with_platform(self.q, {'anatomy': {}}, both, lambda key: [eyelid])
        self.assertEqual([(e['qid'], e['state'], e['publish_at']) for e in rows], [('eyelid', 'published', '2026-12-24T09:00:23Z')])
        state = {}
        w.reach_check(w.reach_candidates(rows, state, now), {'eyelid-film': eyelid}, state, now, sent.append)
        self.assertEqual(len(sent), 2)
        self.assertEqual(w.reach_candidates(rows, state, now), [])
        # views that could not be read raise nothing and record nothing
        state = {}
        w.reach_check(due, {}, state, now, sent.append)
        self.assertEqual((len(sent), state), (2, {}))

        def broken(key):
            raise OSError()
        self.assertEqual(w.with_platform(self.q, {'anatomy': {}}, ledger, broken), ledger)


if __name__ == '__main__':
    unittest.main()
