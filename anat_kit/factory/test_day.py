"""The day runner's choices: which topic is tried, and what stops a topic from being tried again.

    python anat_kit/factory/test_day.py
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HOME = tempfile.mkdtemp()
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
        day.KINDS = Path(HOME) / 'kinds.json'

    def test_walks_the_ranking_and_leaves_out_what_was_made_and_what_is_never_made(self):
        self.assertEqual(day.candidates(day.rows(), 'now'), ['역류성식도염', '통풍', '임플란트', '요로결석'])

    def test_a_failure_is_not_repeated_until_the_factory_changes(self):
        day.record(date='2026-12-02', topic='역류성식도염', status='missed', stage='bar', capability='now')
        self.assertNotIn('역류성식도염', day.candidates(day.rows(), 'now'))
        self.assertIn('역류성식도염', day.candidates(day.rows(), 'later'))

    def test_a_queued_topic_is_not_made_twice_and_two_dental_topics_do_not_follow_each_other(self):
        day.record(date='2026-12-02', topic='임플란트', status='draft_ready', capability='now')
        self.assertEqual(day.candidates(day.rows(), 'later'), ['역류성식도염', '통풍', '요로결석'])
        RANK2 = dict(RANK, top=RANK['top'] + [dict(topic='스케일링')]); day.RANKING.write_text(json.dumps(RANK2, ensure_ascii=False))
        self.assertNotIn('스케일링', day.candidates(day.rows(), 'later'))

    def test_a_topic_the_owner_refused_is_gone_and_its_kind_sinks(self):
        day.SIGNALS.write_text(json.dumps(dict(_about='', verdicts=[dict(topic='역류성식도염', verdict='rejected')], weights=dict(acute_event=1.3, invasive_procedure=1.0, calm_procedure=.45, explainer_only=.3)), ensure_ascii=False))
        day.KINDS.write_text(json.dumps({'충치': 'invasive_procedure', '역류성식도염': 'explainer_only', '통풍': 'calm_procedure', '임플란트': 'invasive_procedure', '포경수술': 'invasive_procedure', '요로결석': 'acute_event'}, ensure_ascii=False))
        day.RANKING.write_text(json.dumps(dict(RANK, top=[dict(topic=t, pred_views=v) for t, v in (('역류성식도염', 3900), ('통풍', 3800), ('임플란트', 3700), ('요로결석', 3400))]), ensure_ascii=False))
        self.assertEqual(day.candidates(day.rows(), 'now'), ['요로결석', '임플란트', '통풍'])      # 3400 x 1.3 over 3700 x 1.0 over 3800 x 0.45: the acute event leads, the calm one trails

    def test_a_rejected_draft_frees_its_date_and_an_approved_one_is_the_only_way_to_a_master(self):
        day.record(date='2026-12-02', topic='통풍', status='draft_ready', capability='now', work=HOME, title='t', draft='d')
        day.verdict('2026-12-02', 'rejected', '너무 정적이야')
        self.assertEqual(day.rows()[-1]['owner'], '너무 정적이야')
        with self.assertRaises(SystemExit):
            day.master('2026-12-02')


if __name__ == '__main__':
    unittest.main()
