"""Refusals of plan.py's checker, on the reflux plan with one thing broken. No network: PubMed is checked by `plan.py --check`."""
import copy
import json
import unittest
from pathlib import Path

import plan

GOOD = json.loads((Path(__file__).parent / 'plans/reflux.json').read_text())


class Refusals(unittest.TestCase):
    def broken(self, change):
        bad = copy.deepcopy(GOOD)
        change(bad)
        return ' | '.join(plan.problems(bad, online=False))

    def test_good_plan_passes(self):
        self.assertEqual(plan.problems(GOOD, online=False), [])

    def test_other_approved_formulas_pass_and_unapproved_ones_do_not(self):
        for title in ('낚싯바늘을 그냥 두면 3일 뒤 손끝에서 생기는 일 #낚싯바늘', '멀쩡한 다리뼈를 일부러 부러뜨린다고? #사지연장'):
            self.assertEqual(self.broken(lambda p, t=title: p.update(title=t, answer=dict(text='부러진 뼈 사이로 새 뼈가 자란다', keyword='치유'))), '', title)
        self.assertIn('title: must read', self.broken(lambda p: p.update(title='역류성식도염의 모든 것 #식도')))
        self.assertIn('hashtags', self.broken(lambda p: p.update(title='충치를 때울 때 치아 속에서 생기는 일')))

    def test_owner_rule_of_7_december_a_well_known_step_needs_no_source_and_a_figure_needs_one(self):
        def bare(p):      # no claim anywhere, no step cites one: the scalp cut, the opening, closing of any procedure
            p['claims'] = []
            for step in p['steps']: step.pop('claim', None); step.pop('pmid', None)
        self.assertEqual(self.broken(bare), '')
        def numbered(p, note):
            bare(p); p['steps'][0]['caption'] = ['실이 3072개', '전극을 단다']; p['steps'][0]['keyword'] = '전극을'
            if note: p['claims'] = [dict(id='C1', statement_ko='배열 하나에 전극이 최대 3072개 있다', note='Neuralink, 2019, 백서')]
        self.assertIn('the number 3072 in the caption is in no claim', self.broken(lambda p: numbered(p, False)))
        self.assertNotIn('the number 3072', self.broken(lambda p: numbered(p, True)))                       # a figure written in a claim that has a note is a figure someone can point to
        self.assertIn('is not in the claims table', self.broken(lambda p: (bare(p), p['steps'][1].update(claim='C4'))))      # a step that cites a claim that is not there is still wrong
        self.assertIn('says where it comes from', self.broken(lambda p: p['claims'].append(dict(id='C9', statement_ko='근거 없는 주장이다'))))      # a claim without a pmid names its source

    def test_a_topic_sets_its_length_its_notes_and_its_title_formula(self):
        import tempfile
        saved, plan.SIGNALS = plan.SIGNALS, Path(tempfile.mkdtemp()) / 'signals.json'
        try:
            plan.SIGNALS.write_text(json.dumps(dict(lengths_s={'긴 주제': 66}, plan_notes={'긴 주제': '메모'}, title_formulas={'긴 주제': 'question'})))
            self.assertEqual((plan.topic_seconds('긴 주제'), plan.topic_seconds('역류성식도염')), (66, 30))
            self.assertEqual((plan.topic_note('긴 주제'), plan.topic_note('역류성식도염')), ('메모', ''))
            self.assertIn("'question' formula", plan.formula_hint('긴 주제')); self.assertNotIn('chosen by the owner', plan.formula_hint('역류성식도염'))
        finally: plan.SIGNALS = saved

    def test_the_question_title_form_is_approved(self):
        self.assertEqual(self.broken(lambda p: p.update(title='위산이 올라오는데, 왜 식도 끝을 조일까? #역류성식도염', answer=dict(text='약이 위산을 줄여 점막이 아문다', keyword='치유'))), '')

    def test_a_part_set_film_that_mostly_changes_tissue_is_refused_before_any_geometry(self):
        """Probe measurements, 7 Dec 2026: steps that only deposit, erode, constrict or flow move 0.001-0.02 of the picture (floor 0.0236 for the film); the implant, extraction, paracentesis and stone films were refused at the probe."""
        vocab = dict(actions={n: dict(family=f) for n, f in dict(drill='bore', plaque='deposit', decay='erode', place='insert', drain='flow', clip='staple').items()})
        def film(*steps): return dict(subject=dict(kind='part_set'), steps=[dict(frames=n, actions=[dict(do=a) for a in acts]) for n, acts in steps])
        passing = film((100, ['drill', 'plaque']), (150, ['plaque']), (220, ['clip']), (230, ['place']), (200, ['place']))      # the gallbladder film's 17 % of tissue-only frames
        self.assertEqual(plan.still_misses(passing, vocab), [])
        implant = film((145, ['drill']), (140, ['plaque']), (155, ['decay']), (150, ['drill']), (155, ['place']), (155, ['place']))      # 33 %
        self.assertIn('stillness: 33%', plan.still_misses(implant, vocab)[0])
        self.assertIn('stillness: 83%', plan.still_misses(film((120, ['plaque']), (120, ['plaque']), (150, ['place']), (170, ['drain']), (170, ['drain']), (170, ['drain'])), vocab)[0])
        self.assertEqual(plan.still_misses(dict(GOOD), vocab), [])      # tube_into_body is not judged by this rule

    def test_a_body_label_in_a_view_that_puts_the_body_off_the_picture_is_refused(self):
        """7 Dec 2026 reflux: 'mid:whole' with a label at 'body' put the anchor at y 926 and the composer stopped the probe; the approved plans label the body in a wide view or a view of the body."""
        def view(p, v):
            step = next(s for s in p['steps'] if s.get('label', {}).get('at') == 'body'); step['view'] = v
        self.assertIn('label at the body is off the picture', self.broken(lambda p: view(p, 'mid:whole')))
        self.assertNotIn('off the picture', self.broken(lambda p: view(p, 'mid:fluid')))

    def test_a_label_run_that_leaves_the_picture_is_found_before_any_geometry(self):
        """The 7 Dec 2026 reflux plan: the camera follows the surge up the tube, so the junction label (f164-224) is off the safe field for 52 of its 61 frames; the approved plan's labels stay on it."""
        self.assertEqual(plan.label_misses(GOOD), [])
        bad = json.loads((Path(__file__).parents[1] / 'anat_kit/composer/fixture_reflux_label_off_picture.json').read_text())
        found = plan.label_misses(bad)
        self.assertEqual(len(found), 1); self.assertIn("step cause: the label '하부식도괄약근'", found[0])
        field = json.loads((Path(__file__).parents[1] / 'anat_kit/composer/plans/ingrown_toenail.json').read_text())
        self.assertEqual(plan.label_misses(field), [])      # an operative field is simulated by its own timeline; the approved plan's labels stay on the picture

    def test_a_question_title_is_answered_by_the_last_caption(self):
        """Owner, 8 Dec 2026 (brain-implant draft): "the reason a robot is needed was weak". The last caption must carry a word of the plan's own answer, and the title must not already have it."""
        ask = lambda title='위산이 올라오는데, 왜 약을 먹을까? #역류성식도염', **a: self.broken(lambda p: p.update(title=title, **a))
        self.assertIn('needs "answer"', ask())
        self.assertIn('is not in the last caption', ask(answer=dict(text='x', keyword='로봇')))
        self.assertIn('already in the title', ask('위산이 올라오는데, 왜 치유를 기다릴까? #역류성식도염', answer=dict(text='x', keyword='치유')))
        self.assertEqual(ask(answer=dict(text='약이 위산을 줄여 점막이 아문다', keyword='치유')), '')
        self.assertEqual(self.broken(lambda p: None), '')      # a title that does not ask needs no answer

    def test_the_first_step_is_at_most_three_seconds_except_in_a_field_film(self):
        """Owner, 8 Dec 2026: "the opening shot was boring at 8 s"."""
        def long_first(p): p['steps'][0]['frames'] = 120; p['steps'][1]['frames'] -= 20
        self.assertIn('the first step is 120 frames (4.0 s); at most 100', self.broken(long_first))
        self.assertEqual(plan.problems(GOOD, online=False), [])      # 100 frames: 3.3 s
        field = json.loads((Path(__file__).parents[1] / 'anat_kit/composer/plans/carpal_tunnel_release.json').read_text())
        self.assertNotIn('the first step is', ' | '.join(plan.problems(field, online=False)))      # its template's own timing (180 frames)

    def test_refusals(self):
        cases = {
            'X 과정': lambda p: p.update(title='역류성식도염 진행 과정 #식도'),
            'title: must read': lambda p: p.update(title='역류성식도염의 모든 것 #식도'),
            'steps sum to': lambda p: p['steps'][1].update(frames=140),
            'schema: steps/0/frames': lambda p: p['steps'][0].update(frames=30),
            'a label text appears once': lambda p: p['steps'][3].update(label={'text': '식도 점막', 'at': 'junction'}),
            "action 'dissolve_wall'": lambda p: p['steps'][2].update(actions=[{'do': 'dissolve_wall'}]),
            'height_mm=400 is outside': lambda p: p['steps'][0].update(actions=[{'do': 'surge', 'height_mm': 400, 'times': 1}]),
            'first step': lambda p: p['steps'][0].update(actions=[{'do': 'sphincter', 'state': 'closed'}]),
            "scale 'orbit'": lambda p: p['steps'][5].update(view='orbit:whole'),
            'new_view must be': lambda p: p['steps'][2].update(new_view=False),
            'claim C9 is not in the claims table': lambda p: p['steps'][4].update(claim='C9'),
            'is not claim': lambda p: p['steps'][4].update(pmid='1'),
            'not in the BodyParts3D': lambda p: (p['subject'].update(tube='FJ9999'), [s.update(target='FJ9999') for s in p['steps'] if s['target'] == 'FJ2563']),
            'only for': lambda p: (p['subject'].update(body='FJ2573'), p['steps'][5].update(target='FJ2573')),
            'is not Korean': lambda p: p['steps'][1].update(caption=['LES opens'], keyword='LES'),
            'refused phrase': lambda p: p['steps'][5].update(caption=['반드시 낫는다'], keyword='낫는다'),
        }
        for expected, change in cases.items():
            with self.subTest(expected):
                self.assertIn(expected, self.broken(change))


if __name__ == '__main__':
    unittest.main()
