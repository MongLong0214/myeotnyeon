"""Offline checks for watch.py (reach alert, digest), the experiment report in learn.py and the ledger experiment field."""
import datetime as dt
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

OPS = Path(__file__).resolve().parents[1] / 'ops'
KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime(2026, 11, 17, 12, 0, tzinfo=KST)


def load(name, tmp):
    os.environ.update(FACTORY_REGISTRY=str(tmp / 'registry.json'), FACTORY_LEDGER=str(tmp / 'ledger.json'), FACTORY_PKG=str(tmp / 'pkg'),
                      FACTORY_SCORES=str(tmp / 'scores.json'), FACTORY_LEARNED=str(tmp / 'learned.json'), FACTORY_REACH=str(tmp / 'reach.json'))
    spec = importlib.util.spec_from_file_location(name, OPS / (name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def entry(vid, hours_ago, ch='a', state='scheduled'):
    return dict(qid='q' + vid, channel=ch, video_id=vid, state=state, publish_at=(NOW - dt.timedelta(hours=hours_ago)).isoformat())


def item(vid, views, privacy='public'):
    return dict(id=vid, status=dict(privacyStatus=privacy), statistics=dict(viewCount=str(views)))


class WatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / 'registry.json').write_text(json.dumps(dict(channels=[dict(key='a', channel_id='UCa', package_prefix='q', publish_slots_kst=['12:00'])])))
        self.w = load('watch', self.tmp)

    def test_reach_alert_once_per_video_at_24h(self):
        ents = [entry('young', 10), entry('low', 25), entry('ok', 30), entry('old', 100), entry('priv', 26), entry('gone', 26, state='deleted')]
        cands = self.w.reach_candidates(ents, {}, NOW)
        self.assertEqual([e['video_id'] for e in cands], ['low', 'ok', 'priv'])
        sent, state = [], {}
        alerts = self.w.reach_check(cands, {'low': item('low', 7), 'ok': item('ok', 400), 'priv': item('priv', 0, 'private')}, state, NOW, sent.append)
        self.assertEqual([e['video_id'] for e in alerts], ['low'])
        self.assertIn('REACH ALERT a qlow video low: observed views 7 at 11-17 12:00 KST, source Data API', sent[0])
        self.assertNotIn('because', sent[0])
        self.assertEqual({k: v['alert'] for k, v in state.items()}, {'low': True, 'ok': False})  # private one is not recorded: checked again later
        self.assertEqual([e['video_id'] for e in self.w.reach_candidates(ents, state, NOW)], ['priv'])  # checked videos never alert twice

    def test_missing_view_count_is_unknown_not_zero_and_test_never_counts(self):
        sent, state = [], {}
        cands = self.w.reach_candidates([entry('nolag', 30)], state, NOW)
        self.w.reach_check(cands, {'nolag': dict(id='nolag', status=dict(privacyStatus='public'), statistics={})}, state, NOW, sent.append)
        self.assertEqual((sent, state), ([], {}))  # no number: no alert, nothing recorded
        t = self.w.digest_text([entry('y1', 24)], {}, {}, [], None, NOW)
        self.assertIn('y1: views unknown', t)
        self.assertFalse((self.tmp / 'reach.json').exists())  # test-alert path never writes reach.json

    def test_digest_lists_yesterday_alerts_gaps_and_experiments(self):
        ents = [entry('y1', 24), entry('t1', 3)]  # NOW is 11-17 12:00: 24 h ago = 11-16 12:00
        reach = {'y1': dict(channel='a', qid='qy1', checked_at='2026-11-17T09:00', views=5, alert=True)}
        learned = dict(channels=dict(a=dict(experiments=[dict(verdict='keep', line='keep: hook=numbers +4.0 pts vs channel median (n=3)')])))
        t = self.w.digest_text(ents, {'y1': item('y1', 42)}, reach, ['a 11-18 12:00 KST'], learned, NOW)
        self.assertIn('a qy1 y1: observed views 42 (Data API)', t)
        self.assertNotIn('t1', t)
        self.assertIn('Reach alerts: a qy1 (observed 5 views at 11-17 09:00, Data API)', t)
        self.assertIn('Empty slots (72 h): 1', t)
        self.assertIn('keep: hook=numbers', t)

    def test_gap_count_equals_listed_items_and_truncation_is_explicit(self):
        def gap_line(t):
            return next(ln for ln in t.splitlines() if ln.startswith('Empty slots'))
        for n in (1, 5):
            gl = [f'a 11-{18 + i} 12:00 KST' for i in range(n)]
            line = gap_line(self.w.digest_text([], {}, {}, gl, None, NOW))
            self.assertEqual(int(line.split(': ')[1]), len(line.split(': ', 2)[2].split('; ')))
        gl = [f'a 12-{i + 1:02d} 12:00 KST' for i in range(self.w.MAX_GAPS_LISTED + 3)]
        line = gap_line(self.w.digest_text([], {}, {}, gl, None, NOW))
        self.assertIn(f': {len(gl)}: ', line)
        self.assertIn('+3 more', line)
        self.assertEqual(line.count(' KST'), self.w.MAX_GAPS_LISTED)

    def test_experiment_below_n3_says_insufficient_sample(self):
        learned = dict(channels=dict(a=dict(experiments=[dict(variable='hook', value='numbers', n=2, delta_vs_channel_median=0.2)])))
        t = self.w.digest_text([], {}, {}, [], learned, NOW)
        self.assertIn('hook=numbers: insufficient sample (n=2)', t)
        for word in ('keep', 'drop', 'win', 'lose', 'expand', 'stop'):
            self.assertNotIn(word, t.split('Experiments:')[1].lower())


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / 'registry.json').write_text(json.dumps(dict(channels=[dict(key='a', name='A', channel_id='UCa', package_prefix='q', publish_slots_kst=['12:00'])])))
        (self.tmp / 'pkg/q7_B').mkdir(parents=True)
        (self.tmp / 'pkg/q7_B/experiment.json').write_text(json.dumps(dict(variable='hook', value='numbers', baseline='plain')))
        self.q = load('queue', self.tmp)
        self.l = load('learn', self.tmp)

    def test_record_copies_package_experiment(self):
        self.q.main(['record', '--pkg', 'q7_B', '--video', 'v7', '--publish-at', '2999-01-01T12:00', '--channel', 'a'])
        self.assertEqual(self.q.ledger()['entries'][0]['experiment'], dict(variable='hook', value='numbers', baseline='plain'))

    def test_delta_vs_channel_median_and_keep_drop_at_n3(self):
        def r(i, share, val):
            return dict(video_id=f'v{i}', engaged_share=share, experiment=dict(variable='hook', value=val, baseline='plain'))
        ok = [r(i, 0.40, 'numbers') for i in range(3)] + [r(10 + i, 0.30, 'plain') for i in range(4)]  # median 0.30
        got = self.l.experiment_report(ok)
        self.assertEqual((got[0]['variable'], got[0]['value'], got[0]['n'], got[0]['delta_vs_channel_median']), ('hook', 'numbers', 3, 0.1))
        self.assertTrue(got[0]['line'].startswith('keep: hook=numbers'))
        few = self.l.experiment_report(ok[1:])  # 2 in the arm: delta reported, no verdict
        self.assertNotIn('verdict', few[0])
        worse = [r(i, 0.10, 'numbers') for i in range(3)] + [r(10 + i, 0.30, 'plain') for i in range(4)]
        self.assertEqual(self.l.experiment_report(worse)[0]['verdict'], 'drop')


if __name__ == '__main__':
    unittest.main()
