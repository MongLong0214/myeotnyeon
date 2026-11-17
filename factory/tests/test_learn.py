"""Offline checks for factory/ops/learn.py: ledger scoring, learned-file generation, and the topic step reading it."""
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
KST = dt.timezone(dt.timedelta(hours=9))
FIX = json.loads((HERE / 'fixtures/learn_analytics.json').read_text())
NOW = dt.datetime(2026, 11, 16, 12, 0, tzinfo=KST)
RULE = dict(first_uploads=3, views_48h_below=500, engaged_share_below=0.3, rejudge_every_days=7,
            baseline_channel='a', action='stop')


def load(name, rel, tmp=None):
    if tmp:
        os.environ.update(FACTORY_REGISTRY=str(tmp / 'registry.json'), FACTORY_LEDGER=str(tmp / 'ledger.json'),
                          FACTORY_SCORES=str(tmp / 'scores.json'), FACTORY_LEARNED=str(tmp / 'learned.json'))
    spec = importlib.util.spec_from_file_location(name, HERE.parent / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def row(ch, i, share, scene='story', cat='traffic', num=True, ok=True, at='2026-11-01T12:00:00+09:00'):
    return dict(video_id=f'{ch}{i}', channel=ch, qid=f'{ch}{i}', publish_at=at, analytics='ok' if ok else 'missing',
                views_48h=1000 if ok else None, engaged_views_48h=int(1000 * share) if ok else None,
                engaged_share=share if ok else None,
                features=dict(first_frame=scene, category=cat, hook_has_number=num))


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.m = load('learn', 'ops/learn.py', self.tmp)

    def test_row_from_fixture(self):
        f = self.m.spec_features(FIX['spec'])
        r = self.m.score_row(FIX['entry'], FIX['stats_row'], FIX['retention_rows'], dict(views=1500, length_s=30), f, NOW)
        self.assertEqual((r['analytics'], r['views_48h'], r['engaged_share']), ('ok', 1200, 0.55))
        self.assertEqual((r['avg_view_pct'], r['likes_per_1k']), (71.5, 30.0))
        self.assertEqual(r['retention'], {'25': 0.82, '50': 0.55, '75': 0.41})
        self.assertEqual((r['features']['first_frame'], r['features']['category'], r['features']['hook_has_number']), ('story', 'other', True))

    def test_old_schema_spec_and_features_json_fill_features(self):
        f = self.m.spec_features(dict(kind='blanket', variant='B1', lines=[dict(shown='이불 씌우고, 밟았습니다.')]),
                                 dict(topics=['death', 'violence'], local_video='upload/v52_q016.mp4',
                                      hook_first_2s=dict(format='full_bleed_hero', picture='밤 도로', motion='hero zoom/pulse')))
        self.assertEqual((f['hook'], f['first_frame'], f['category'], f['format_version'], f['motion_2s']),
                         ('이불 씌우고, 밟았습니다.', 'full_bleed_hero', 'death', 'B1', 'yes'))
        self.assertEqual(self.m.length_bucket(29.7), '25-35s')

    def test_thirds_names_the_most_separating_features(self):
        ok = [row('a', i, 0.6 - i * 0.01, scene='story', cat='fraud') for i in range(3)] + \
             [row('a', 5 + i, 0.4 - i * 0.01, scene='story', cat='fraud') for i in range(3)] + \
             [row('a', 10 + i, 0.2 - i * 0.01, scene='poster', cat='fraud') for i in range(3)]
        got = self.m.thirds_diff(ok)
        self.assertEqual((got[0]['feature'], got[0]['value'], got[0]['diff']), ('first_frame', 'poster', -1.0))
        self.assertEqual(self.m.thirds_diff(ok[:5]), 'insufficient data')

    def test_missing_analytics_keeps_public_views_and_invents_nothing(self):
        r = self.m.score_row(FIX['entry'], None, None, dict(views=1500, length_s=30), self.m.spec_features(None), NOW)
        self.assertEqual((r['analytics'], r['views_public'], r['views_48h'], r['engaged_share'], r['retention']), ('missing', 1500, None, None, None))
        self.assertIsNone(r['features']['category'])

    def test_due_waits_for_lag_and_retries_missing(self):
        e = dict(FIX['entry'])
        self.assertEqual(len(self.m.due([e], [], NOW)), 1)
        self.assertEqual(self.m.due([e], [], dt.datetime(2026, 11, 11, 12, 0, tzinfo=KST)), [])  # 48 h passed, lag not yet
        self.assertEqual(self.m.due([e], [dict(video_id='VID900', analytics='ok')], NOW), [])
        self.assertEqual(len(self.m.due([e], [dict(video_id='VID900', analytics='missing')], NOW)), 1)
        self.assertEqual(self.m.due([dict(e, state='deleted')], [], NOW), [])


class LearnedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / 'registry.json').write_text(json.dumps(dict(
            experiment_kill_rule=RULE,
            channels=[dict(key='a', channel_id='UCa', package_prefix='q', publish_slots_kst=['12:00']),
                      dict(key='b', channel_id='UCb', package_prefix='en', publish_slots_kst=['09:00'], status='experiment')])))
        self.m = load('learn', 'ops/learn.py', self.tmp)

    def test_too_little_data_prints_insufficient_data(self):
        (self.tmp / 'scores.json').write_text(json.dumps(dict(rows=[row('a', 1, 0.5), row('a', 2, 0.2), row('b', 1, 0.1, ok=False)])))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.m.build(NOW)
        self.assertIn('insufficient data', buf.getvalue())
        d = json.loads((self.tmp / 'learned.json').read_text())
        self.assertEqual(d['channels']['a']['features'], 'insufficient data')
        self.assertEqual(d['channels']['b']['analytics_missing'], 1)
        self.assertTrue(d['channels']['b']['verdict'].startswith('pending'))

    def test_top_bottom_and_separating_features(self):
        rows = [row('a', i, 0.6 - i * 0.01, scene='story', cat='traffic') for i in range(3)] + \
               [row('a', 10 + i, 0.2 - i * 0.01, scene='poster', cat='traffic') for i in range(3)]
        blk = self.m.build_learned(rows, {'a': {}}, RULE, NOW)['channels']['a']
        self.assertEqual([v['qid'] for v in blk['top3']], ['a0', 'a1', 'a2'])
        self.assertEqual([v['qid'] for v in blk['bottom3']], ['a10', 'a11', 'a12'])
        self.assertEqual(blk['features'], dict(win=dict(first_frame=['story']), lose=dict(first_frame=['poster'])))

    def test_experiment_verdict_stop_and_concentrate(self):
        base = [row('a', i, 0.5, at=f'2026-11-0{i + 1}T12:00:00+09:00') for i in range(3)]
        weak = [dict(row('b', i, 0.1, at=f'2026-11-0{i + 1}T09:00:00+09:00'), views_48h=100, engaged_views_48h=10) for i in range(3)]
        self.assertEqual(self.m.channel_verdict('b', weak, RULE, base), 'stop new production')
        strong = [dict(r, channel='b') for r in base]
        self.assertEqual(self.m.channel_verdict('b', strong, RULE, base), 'concentrate')


class SpecStepTests(unittest.TestCase):
    def test_topic_report_flags_bottom_feature_and_prefers_winner(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / 'learned.json').write_text(json.dumps(dict(channels=dict(myeotnyeon=dict(
            features=dict(win=dict(category=['traffic']), lose=dict(category=['fraud']), ))))))
        tr = load('topic_radar', 'topic_radar.py', tmp)

        def cand(kw, cat, score):
            return dict(candidate=dict(keyword=kw, category=cat, hook=kw), excluded=None, score=score, evidence={},
                        raw=dict(datalab=None, yt_demand=None, news_total=None, autocomplete=None))
        (tmp / 'scan.json').write_text(json.dumps(dict(observed_at='x', anchor='y', weights={}, rows=[
            cand('사기 사건', 'fraud', 0.52), cand('역주행 사고', 'traffic', 0.50)])))
        text = tr.report(tmp / 'scan.json', out_path=tmp / 'r.md')
        body = [ln for ln in text.splitlines() if ln.startswith('|') and ('사기 사건' in ln or '역주행 사고' in ln)]
        self.assertIn('역주행 사고', body[0])  # winner ranks first despite the lower raw score
        self.assertIn('우세: category=traffic', body[0])
        self.assertIn('경고(하위3 반복): category=fraud', body[1])  # flagged, still listed
        self.assertEqual(tr.learned_flags(cand('x', 'other', 0.1), None), dict(prefer=[], repeats_bottom3=[]))


if __name__ == '__main__':
    unittest.main()
