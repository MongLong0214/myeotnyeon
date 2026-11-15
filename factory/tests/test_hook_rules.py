"""Hook rules R2 (first narration sound <= 0.30 s) and R4 (ko title).
  .venv/bin/python -m unittest factory.tests.test_hook_rules"""
import copy, json, sys, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
import soundfile as sf
W = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(W))
from factory.shorts import core  # noqa: E402


class TitleKo(unittest.TestCase):
    def test_pass(self):
        for t in ("통장·도장으로 '14억' 빼돌린 은행원, 몇 년?", '음주 사망 사고 운전자, 몇 년 나왔을까?', '보험금 노린 아내, 형량은?'):
            self.assertEqual(core.title_rules_ko(t), [], t)

    def test_too_long(self):
        e = core.title_rules_ko('가' * 27 + ' 몇 년?')
        self.assertEqual(len(e), 1)
        self.assertIn('> 30', e[0])

    def test_ending_and_banned(self):
        self.assertTrue(any('must end' in x for x in core.title_rules_ko('은행원의 최후')))
        e = core.title_rules_ko('쟁점? 어떤 형 받은 최후, 몇 년?')
        self.assertEqual(sorted(x.split('"')[1] for x in e if 'contains' in x), sorted(['쟁점', '어떤 형', '최후']))

    def test_golden_ko_title(self):
        s = json.loads((W / 'factory/specs/golden/q044.json').read_text())
        self.assertEqual(core.title_rules_ko(s['title']), [])


class LeadSilence(unittest.TestCase):
    def wav(self, lead):
        sr = 24000
        x = np.concatenate([np.zeros(int(lead * sr)), 0.3 * np.sin(np.arange(sr) / 10)]).astype('float32')
        p = Path(tempfile.mkdtemp()) / 'n.wav'
        sf.write(p, x, sr)
        return p

    def test_measure(self):
        self.assertAlmostEqual(core.first_sound_s(self.wav(.5)), .5, delta=.01)

    def test_rule(self):
        self.assertEqual(core.lead_silence_rule(core.first_sound_s(self.wav(.1))), [])
        e = core.lead_silence_rule(core.first_sound_s(self.wav(2.0)), 'L01_t1')
        self.assertEqual(len(e), 1)
        self.assertIn('trim the lead silence', e[0])
        self.assertEqual(len(core.lead_silence_rule(None)), 1)


Q049 = json.loads((W / 'factory/tests/fixtures/review_1114_q049.json').read_text())
ACT = {'scene': 'act', 'set': 'bar', 'action': 'strike', 'cam': 'snap', 'who': 'hoodie', 'other': 'passenger'}


def hook_first_spec(**kw):
    """a new-id ko result_first spec that follows the 11-15 hook-first rules: an act opens, plain narration, acts in the middle"""
    s = copy.deepcopy(Q049)
    s['id'] = 'q990'
    s['lines'][0].update(text='업주 둘이, 접객원을 앞에 세우고 양주를 따랐습니다.', shots=[dict(ACT)])
    for ln in s['lines'][1:-1]:
        ln['shots'] = [dict(ACT, cam='push'), dict(ACT, action='walk', cam='wide')]
    s.update(kw)
    return s


def hf(spec):
    with patch.object(core, 'history', lambda x: []):
        return [e for e in core.check_b3(spec, core.fact_values(spec))[0] if e.startswith('hook-first')]


class HookFirst(unittest.TestCase):
    """11-15 analytics (engagedViews/views): acts at 0 s with plain narration kept 46-47%, static faces with legal text 19-24%"""
    def test_passing_spec(self):
        self.assertEqual(hf(hook_first_spec()), [])

    def test_rule1_first_shot_must_be_an_acted_incident(self):
        for bad in ({'scene': 'react', 'expr': 'smug', 'move': 'nod'}, {'scene': 'paper', 'lines': ['a', 'b']}, {'scene': 'stamp', 'label': 'x', 'stamp': 'y'},
                    {'scene': 'bubble', 'lines': ['a', 'b']}, {'scene': 'judge'}, {'scene': 'cell'}, {'scene': 'calendar'}, {'scene': 'stage'},
                    dict(ACT, set='court', action='plead'), {'scene': 'act', 'act': 'gavel'},
                    {'scene': 'story', 'story': 'q034', 'place': 'courtroom', 'cut': 'wide'}):
            s = hook_first_spec()
            s['lines'][0]['shots'] = [bad]
            self.assertTrue([e for e in core.hook_first_errors(s) if 'shots[0]' in e], bad)
        s = hook_first_spec()
        s['lines'][0]['shots'] = []
        self.assertTrue([e for e in core.hook_first_errors(s) if 'no shots' in e])
        s['lines'][0]['shots'] = [{'scene': 'story', 'story': 'q034', 'place': 'room', 'cut': 'wide'}]
        self.assertFalse([e for e in core.hook_first_errors(s) if 'shots[0]' in e])

    def test_rule2_first_clause_is_plain(self):
        for w in ('구형', '선고', '징역', '집행유예', '금고', '벌금', '무기징역', '사형', '대법원', '항소', '상고', '확정', '혐의', '기소', '재판'):
            s = hook_first_spec()
            s['lines'][0]['text'] = f'{w}이 나왔습니다, 업주 둘이 접객원에게 술을 먹였습니다.'
            self.assertTrue([e for e in hf(s) if 'lines[open].text' in e and w in e], w)
        s = hook_first_spec()
        s['lines'][0]['text'] = '업주 둘이 접객원에게 술을 먹였고, 법원은 징역을 선고했습니다.'  # verdict later in the line: allowed
        self.assertFalse([e for e in hf(s) if 'lines[open].text' in e])
        s['lines'][0]['text'] = '충격적인, 사건입니다.'  # no who-did-what
        self.assertTrue([e for e in hf(s) if 'lines[open].text' in e])

    def test_rule3_frame0_has_no_legal_word_and_overlay_waits(self):
        s = hook_first_spec()
        s['lines'][0]['shots'] = [dict(ACT, label='징역 3년')]
        self.assertTrue([e for e in hf(s) if 'frame 0' in e])
        leg = core.compile_b3(hook_first_spec(), core.fact_values(hook_first_spec()))
        self.assertEqual(leg['hook_in_s'], 0.8)
        self.assertEqual(core.hook_overlay_errors(leg), [])
        leg['hook_in_s'] = 0
        self.assertTrue(core.hook_overlay_errors(leg))
        old = core.compile_b3(Q049, core.fact_values(Q049))  # legacy id: overlay timing unchanged
        self.assertNotIn('hook_in_s', old)
        self.assertEqual(core.hook_overlay_errors(old), [])
        tsx = (W / 'episodes/quiz/batch_1107/b_format/B3Kit.tsx').read_text()
        self.assertIn('hook_in_s', tsx)

    def test_rule4_middle_window_non_acted_share(self):
        rows = lambda mid: [(5.0, ['act'], False), (5.0, mid, False), (5.0, mid, False), (5.0, ['act'], False), (2.0, [], True)]  # noqa: E731
        share, _, _ = core.middle_nonacted(rows(['act']), 'bar')
        self.assertEqual(share, 0)
        self.assertEqual(core.middle_nonacted_errors(rows(['act', 'act']), 'bar'), [])
        # window = 25%-75% of 22 s = 5.5-16.5 s; 5.5 s of non-acted = 50%
        e = core.middle_nonacted_errors(rows(['act', 'paper']), 'bar')
        self.assertTrue(e and 'max 15%' in e[0])
        self.assertLessEqual(core.middle_nonacted(rows(['act', 'act', 'act', 'act', 'act', 'act', 'act', 'paper']), 'bar')[0], .15)
        s = hook_first_spec()
        for ln in s['lines'][2:5]:
            ln['shots'] = [{'scene': 'paper', 'lines': ['a', 'b']}, {'scene': 'react', 'expr': 'smug', 'move': 'nod'}]
        self.assertTrue([e for e in hf(s) if 'middle' in e])

    def test_legacy_specs_are_exempt(self):
        self.assertFalse(core.hook_first_applies(Q049))  # q049 existed on 11-15
        self.assertTrue(core.hook_first_applies(dict(Q049, spec_version=2)))  # opt in
        self.assertTrue(core.hook_first_applies(hook_first_spec()))  # new id
        self.assertFalse(core.hook_first_applies(dict(hook_first_spec(), locale='en')))
        self.assertFalse(core.hook_first_applies(dict(hook_first_spec(), format='quiz')))
        self.assertEqual(hf(Q049), [])  # q049 keeps validating with react/paper opening
        self.assertEqual(core.validate(dict(Q049, spec_version=2), core.SCHEMA), [])
        s = hook_first_spec()
        s['lines'][0]['shots'] = [{'scene': 'judge'}]
        self.assertTrue(hf(s))  # a new id cannot opt out by writing spec_version 1
        self.assertTrue(hf(dict(s, spec_version=1)))


if __name__ == '__main__':
    unittest.main()
