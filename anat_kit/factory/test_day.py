"""The day runner's choices: which topic is tried, and what stops a topic from being tried again.

    python anat_kit/factory/test_day.py
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HOME = tempfile.mkdtemp()
os.environ['ANAT_STATE'] = HOME      # run state of a test never touches the real directory
os.environ['ANAT_FACTORY_LEDGER'] = str(Path(HOME) / 'episodes.jsonl')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import day

RANK = dict(top=[dict(topic=t) for t in ('충치', '역류성식도염', '통풍', '임플란트', '포경수술', '요로결석')], made_or_in_production={'충치': {}})


class Pick(unittest.TestCase):
    def setUp(self):
        day.LEDGER.write_text('')
        day.RANKING = Path(HOME) / 'ranking.json'; day.RANKING.write_text(json.dumps(RANK, ensure_ascii=False))
        day.EXPERIMENTS = Path(HOME) / 'none.jsonl'
        day.SIGNALS = Path(HOME) / 'signals.json'; day.SIGNALS.unlink(missing_ok=True)
        day.KINDS = Path(HOME) / 'kinds.json'; day.KINDS.write_text(json.dumps({r['topic']: 'acute_event' for r in RANK['top']}))
        day.DAILY = Path(HOME) / 'daily'; shutil.rmtree(day.DAILY, ignore_errors=True); day.DAILY.mkdir()
        day.refused_now = lambda: set()      # the nightly's scout, which the tests below set when they need it

    def test_walks_the_ranking_and_leaves_out_what_was_made_and_what_is_never_made(self):
        self.assertEqual(day.candidates(day.rows(), 'now'), ['역류성식도염', '통풍', '임플란트', '요로결석'])

    def test_a_failure_is_not_repeated_until_the_factory_changes(self):
        day.record(date='2026-12-02', topic='역류성식도염', status='missed', stage='bar', capability='now')
        self.assertNotIn('역류성식도염', day.candidates(day.rows(), 'now'))
        self.assertIn('역류성식도염', day.candidates(day.rows(), 'later'))

    def test_a_failure_waits_for_the_inputs_of_its_own_failure_not_for_any_commit(self):
        day.inputs = lambda stage: {'bar': 'bar-1', 'build': 'build-1', 'plan': 'plan-1'}[stage]
        day.record(date='2026-12-02', topic='역류성식도염', status='missed', stage='bar', inputs='bar-1', capability='old')
        day.record(date='2026-12-02', topic='통풍', status='missed', stage='build', inputs='build-1', capability='old')
        day.record(date='2026-12-02', topic='임플란트', status='refused', stage='plan', inputs='plan-1', capability='old')
        self.assertEqual(day.candidates(day.rows(), 'a-new-commit'), ['요로결석'])      # a new capability stamp changes nothing for them
        day.inputs = lambda stage: {'bar': 'bar-2', 'build': 'build-1', 'plan': 'plan-1'}[stage]      # the gates changed: only the bar failure is tried again
        self.assertEqual(day.candidates(day.rows(), 'a-new-commit'), ['역류성식도염', '요로결석'])
        day.inputs = lambda stage: {'bar': 'bar-2', 'build': 'build-2', 'plan': 'plan-2'}[stage]
        self.assertEqual(day.candidates(day.rows(), 'a-new-commit'), ['역류성식도염', '통풍', '임플란트', '요로결석'])

    def test_a_topic_the_scout_refused_under_the_present_shelf_is_not_offered(self):
        day.refused_now = lambda: {'통풍'}
        self.assertEqual(day.candidates(day.rows(), 'now'), ['역류성식도염', '임플란트', '요로결석'])

    def test_a_queued_topic_is_not_made_twice_and_two_dental_topics_do_not_follow_each_other(self):
        day.record(date='2026-12-02', topic='임플란트', status='draft_ready', capability='now')
        self.assertEqual(day.candidates(day.rows(), 'later'), ['역류성식도염', '통풍', '요로결석'])
        RANK2 = dict(RANK, top=RANK['top'] + [dict(topic='스케일링')]); day.RANKING.write_text(json.dumps(RANK2, ensure_ascii=False))
        self.assertNotIn('스케일링', day.candidates(day.rows(), 'later'))

    def test_a_topic_the_owner_refused_is_gone_and_its_kind_sinks(self):
        day.SIGNALS.write_text(json.dumps(dict(_about='', verdicts=[dict(topic='역류성식도염', verdict='rejected')], weights=dict(acute_event=1.3, invasive_procedure=1.0, calm_procedure=.45, explainer_only=.3)), ensure_ascii=False))
        day.KINDS.write_text(json.dumps({'충치': 'invasive_procedure', '역류성식도염': 'explainer_only', '통풍': 'calm_procedure', '임플란트': 'invasive_procedure', '포경수술': 'invasive_procedure', '요로결석': 'acute_event'}, ensure_ascii=False))
        day.RANKING.write_text(json.dumps(dict(RANK, top=[dict(topic=t, pred_views=v) for t, v in (('역류성식도염', 3900), ('통풍', 3800), ('임플란트', 3700), ('요로결석', 3400))]), ensure_ascii=False))
        self.assertEqual(day.candidates(day.rows(), 'now'), ['요로결석', '임플란트'])      # 3400 x 1.3 over 3700 x 1.0 over 3800 x 0.45: the acute event leads, the calm one trails

    def test_a_competitor_outlier_topic_is_lifted_by_its_boost_and_scaling_is_never_made(self):
        day.SIGNALS.write_text(json.dumps(dict(_about='', verdicts=[], boosts={'임플란트': 1.3}, weights=dict(acute_event=1.3, invasive_procedure=1.0, calm_procedure=.45, explainer_only=.3)), ensure_ascii=False))
        day.KINDS.write_text(json.dumps({'통풍': 'invasive_procedure', '임플란트': 'invasive_procedure', '스케일링': 'acute_event'}, ensure_ascii=False))
        day.RANKING.write_text(json.dumps(dict(RANK, top=[dict(topic=t, pred_views=v) for t, v in (('통풍', 4000), ('임플란트', 3300), ('스케일링', 9000))]), ensure_ascii=False))
        self.assertEqual(day.candidates(day.rows(), 'now'), ['임플란트', '통풍'])      # 3300 x 1.3 = 4290 over 4000; 스케일링 never, whatever its prediction

    def test_a_rejected_draft_frees_its_date_and_an_approved_one_is_the_only_way_to_a_master(self):
        day.record(date='2026-12-02', topic='통풍', status='draft_ready', capability='now', work=HOME, title='t', draft='d')
        day.verdict('2026-12-02', 'rejected', '너무 정적이야')
        self.assertEqual(day.rows()[-1]['owner'], '너무 정적이야')
        with self.assertRaises(SystemExit):
            day.master('2026-12-02')

    def test_a_master_records_its_template_version_and_hook_type_for_the_experiment_step(self):
        work = Path(tempfile.mkdtemp())
        plan = dict(subject=dict(kind='operative_field', field='fingertip_pulp'), steps=[dict(id='hook', procedure='hook_view')])
        (work / 'plan.json').write_text(json.dumps(plan))
        (work / 'episode.json').write_text(json.dumps(dict(topic='낚싯바늘', status='approved')))
        day.record(date='2026-12-03', topic='낚싯바늘', status='approved', capability='draft', work=str(work), title='t', draft='d')
        fake = type(sys)('make'); fake.make = lambda *a, **k: {'pass': True, 'movie': str(work / 'master.mp4'), 'bar': {}}
        real, day.capability = day.capability, lambda: 'stamp'
        sys.modules['make'] = fake
        try: row = day.master('2026-12-03')
        finally: day.capability = real; sys.modules.pop('make')
        expected = dict(template='operative_field/fingertip_pulp', template_version='stamp', hook_type='hook_view')
        self.assertEqual({k: row[k] for k in expected}, expected)
        episode = json.loads((work / 'episode.json').read_text())
        self.assertEqual({k: episode[k] for k in expected}, expected)
        self.assertEqual(day.template_of(dict(subject=dict(kind='part_set', set='knee'), steps=[dict(id='a', view='macro:joint')]), 'v')['hook_type'], 'macro:joint')


class Draft(unittest.TestCase):
    """`run` renders a draft (270 x 480, 2 samples, the draft bar); the 1080 x 1920 master is only the `master` command's, after the owner's verdict."""

    def test_run_defaults_to_a_draft_and_master_is_the_explicit_command(self):
        import inspect
        self.assertIs(inspect.signature(day.run).parameters['draft'].default, True)
        self.assertIn('draft=False', inspect.getsource(day.master))
        self.assertNotIn('draft=False', inspect.getsource(day.run))
        self.assertIn('draft=draft', inspect.getsource(day.run))


MADE = {'발치': 'invasive_procedure', '충치': 'invasive_procedure', '디스크파열': 'acute_event', '관절염발작': 'acute_event'}
PRIOR = dict(acute_event=1.3, invasive_procedure=1.0, calm_procedure=.45, explainer_only=.3)


class Refit(unittest.TestCase):
    """The weights are re-fitted on the 48 h swipe-through of the latest daily pull."""

    def setUp(self):
        Pick.setUp(self)
        day.SIGNALS.write_text(json.dumps(dict(_about='', verdicts=[], weights=PRIOR), ensure_ascii=False))
        day.KINDS.write_text(json.dumps(dict(MADE, 통풍='calm_procedure', 임플란트='invasive_procedure', 요로결석='acute_event'), ensure_ascii=False))
        day.RANKING.write_text(json.dumps(dict(top=[dict(topic=t, pred_views=v) for t, v in (('통풍', 3800), ('임플란트', 3700), ('요로결석', 3400))], made_or_in_production={t: {} for t in MADE}), ensure_ascii=False))

    def pull(self, videos, last_day='2026-11-27'):
        """videos: (id, topic, published UTC, views, engaged). The pull's analytics reach `last_day` (US Pacific), as the daily file's last row says."""
        table = lambda *names: dict(columnHeaders=[dict(name=n) for n in names])
        (day.DAILY / 'api_2026-11-30_anatomy.json').write_text(json.dumps(dict(
            shorts_swipe=dict(table('video', 'views', 'engagedViews'), rows=[[i, v, e] for i, _, _, v, e in videos]),
            daily=dict(table('day', 'views'), rows=[[last_day, 0]]),
            videos=[dict(id=i, title=t + '을 할 때 생기는 일', publish_at=at) for i, t, at, _, _ in videos])))

    def test_without_a_pull_the_judged_weights_stand(self):
        self.assertEqual(day.weights(json.loads(day.SIGNALS.read_text())), PRIOR)

    def test_a_kind_that_swipes_away_sinks_and_the_ranking_follows(self):
        self.pull([('a', '발치', '2026-11-24T03:00:00Z', 1000, 450), ('b', '충치', '2026-11-25T03:00:00Z', 1000, 450),
                   ('c', '디스크파열', '2026-11-24T03:00:00Z', 1000, 250), ('d', '관절염발작', '2026-11-25T03:00:00Z', 1000, 250)])
        fitted = day.weights(json.loads(day.SIGNALS.read_text()))
        self.assertAlmostEqual(fitted['invasive_procedure'], 1.1143, places=4)     # 1 x (1 + 2/5 x (.45/.35 - 1))
        self.assertAlmostEqual(fitted['acute_event'], 1.1514, places=4)            # 1.3 x (1 + 2/5 x (.25/.35 - 1))
        self.assertEqual((fitted['calm_procedure'], fitted['explainer_only']), (.45, .3))      # no matured video of these kinds
        self.assertEqual(day.candidates(day.rows(), 'now'), ['임플란트', '요로결석'])      # on the judged weights the acute 요로결석 led: 3400 x 1.3 over 3700 x 1.0

    def test_one_kind_alone_moves_nothing(self):
        self.pull([('a', '발치', '2026-11-24T03:00:00Z', 1000, 450), ('b', '충치', '2026-11-25T03:00:00Z', 1000, 100)])
        self.assertEqual(day.weights(json.loads(day.SIGNALS.read_text())), PRIOR)

    def test_a_video_whose_first_48_hours_the_pull_does_not_cover_is_not_judged(self):
        self.pull([('a', '발치', '2026-11-24T03:00:00Z', 1000, 450), ('b', '충치', '2026-11-25T03:00:00Z', 1000, 450), ('c', '디스크파열', '2026-11-28T03:00:00Z', 1195, 100),
                   ('d', '관절염발작', '2026-11-24T03:00:00Z', 50, 0)])      # c: published 5 h before the pull's last day ends; d: 50 views
        matured, left_out = day.results()
        self.assertEqual([m['video'] for m in matured], ['a', 'b'])
        self.assertEqual(set(left_out), {'c', 'd'})


if __name__ == '__main__':
    unittest.main()
