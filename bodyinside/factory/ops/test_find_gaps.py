"""find_gaps: same-day substitute slot only for channels registered at one upload a day."""
import datetime as dt, importlib.util, json, os, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class FindGaps(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / 'registry.json').write_text(json.dumps({'channels': [
            dict(key='a', name='A', channel_id='UCaaa', package_prefix='q', publish_slots_kst=['12:00', '19:00']),
            dict(key='b', name='B', channel_id='UCbbb', package_prefix='en', publish_slots_kst=['09:00'], uploads_per_day=1)]}))
        os.environ.update(FACTORY_REGISTRY=str(tmp / 'registry.json'), FACTORY_LEDGER=str(tmp / 'ledger.json'), FACTORY_PKG=str(tmp / 'pkg'))
        spec = importlib.util.spec_from_file_location('ops_queue_gaps', HERE / 'queue.py')
        self.q = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.q)

    def slots(self, entries):
        now = dt.datetime(2026, 12, 12, 20, 0, tzinfo=self.q.KST)
        return [(k, t.strftime('%d %H:%M')) for k, t in self.q.find_gaps(self.q.registry(), {'entries': entries}, now, 36)]

    def row(self, ch, at):
        return dict(qid='x', channel=ch, video_id='v' + ch + at, state='scheduled', publish_at=at)

    def test_same_day_fills_one_a_day_channel(self):
        self.assertNotIn(('b', '13 09:00'), self.slots([self.row('b', '2026-12-13T12:00:00+09:00')]))

    def test_other_day_does_not_fill(self):
        self.assertIn(('b', '13 09:00'), self.slots([self.row('b', '2026-12-14T12:00:00+09:00')]))

    def test_other_channel_does_not_fill(self):
        self.assertIn(('b', '13 09:00'), self.slots([self.row('a', '2026-12-13T09:00:00+09:00')]))

    def test_two_slot_channel_keeps_slot_by_slot(self):
        got = self.slots([self.row('a', '2026-12-13T19:00:00+09:00')])
        self.assertIn(('a', '13 12:00'), got)
        self.assertNotIn(('a', '13 19:00'), got)


if __name__ == '__main__':
    unittest.main()
