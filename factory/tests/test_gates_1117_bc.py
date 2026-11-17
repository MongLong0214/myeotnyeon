"""CTO visual review 11-17 (bc002v2): Beast Clash gates. Known-good data = bc009v2 (real mask boxes and render boxes, fixtures/gates_1117/bc009v2_boxes.json).
Bad data = the bc002v2 sheet_1fps.jpg tiles f15, f165, f195, f255: its video was overwritten by a later render, so the boxes below were MEASURED BY HAND on
the sheet tiles (216x384 px, x5 to the 1080x1920 canvas, checked by drawing them back on the tiles) and held for the frames each tile stands for."""
from pathlib import Path
import copy, json, sys, unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.shorts import bc_gates as G  # noqa: E402

FX = json.loads((Path(__file__).parent / 'fixtures/gates_1117/bc009v2_boxes.json').read_text())
x5 = lambda b: tuple(v * 5 for v in b)  # noqa: E731
GOOD_CASE = dict(lines=FX['lines'], winner=FX['winner'])
GOOD_BOXES = [{s: tuple(b) for s, b in r.items()} for r in FX['animals']]
GOOD_EX = G.exempt_frames(GOOD_CASE, len(GOOD_BOXES), FX['inserts'])
# bc002v2 sheet tiles: opening (f15, f45), jaguar head-to-head with the anaconda (f165, f195), impact word on silhouettes (f255)
OPEN = {'a': x5((33, 138, 106, 184)), 'b': x5((108, 138, 208, 194))}
CLASH = {'a': x5((44, 114, 121, 158)), 'b': x5((108, 86, 216, 134))}
BAD_CASE = dict(winner='a', lines=[dict(id='L01', mode='face', **{'from': 0, 'dur': 100}), dict(id='L02', mode='clash', comp='chase', **{'from': 100, 'dur': 100})])
BAD_BOXES = [OPEN] * 100 + [CLASH] * 100


class SubjectSize(unittest.TestCase):
    def test_bc002v2_small_pair_fails_opening_and_beat(self):
        E = G.size_errors(BAD_BOXES, BAD_CASE)
        self.assertTrue(any(e.startswith('opening') for e in E), E)
        self.assertTrue(any('L02' in e for e in E), E)

    def test_bc009v2_passes(self):
        self.assertEqual(G.size_errors(GOOD_BOXES, GOOD_CASE, GOOD_EX), [])

    def test_partial_line_is_judged_on_visible_width(self):
        c = copy.deepcopy(BAD_CASE)
        wide = {'a': (0, 500, 600, 800)}   # 0.56 of the width visible
        narrow = {'a': (0, 500, 400, 800)}  # 0.37
        c['lines'][1]['partial'] = {'side': 'a'}
        self.assertFalse(any('partial' in e for e in G.size_errors([OPEN] * 100 + [wide] * 100, c)))
        self.assertTrue(any('partial' in e for e in G.size_errors([OPEN] * 100 + [narrow] * 100, c)))


class HeadOverlap(unittest.TestCase):
    # heads measured on tile f195: anaconda head (460,420,615,610), jaguar head (485,585,610,675); 0.28 of the smaller head
    BAD = {f: {'a': (485, 585, 610, 675), 'b': (460, 420, 615, 610)} for f in range(165, 196)}

    def test_stacked_heads_fail(self):
        E = G.head_overlap_errors(self.BAD)
        self.assertTrue(E and 'impaling' in E[0])

    def test_bc009v2_passes_including_the_dive_lunge(self):   # the dive overlaps 9 frames (0.3 s) by design
        self.assertEqual(G.head_overlap_errors({int(f): v for f, v in FX['heads'].items()}), [])

    def test_short_overlap_is_not_an_error(self):
        self.assertEqual(G.head_overlap_errors({f: v for f, v in self.BAD.items() if f < 175}), [])


class ImpactText(unittest.TestCase):
    # MISS! on the silhouettes (tile f255): word glyphs (300,560,790,710), animals measured on the same tile
    WORD = {'255': [[300, 560, 790, 710, 'MISS!']]}
    ANIM = [{'a': x5((14, 96, 78, 130)), 'b': x5((67, 128, 172, 176))}] * 300

    def test_word_on_silhouettes_fails(self):
        E = G.impact_text_errors(self.WORD, self.ANIM, {})
        self.assertTrue(E and 'animal' in E[0])

    def test_word_near_stat_card_or_caption_fails(self):
        self.assertTrue(G.impact_text_errors({'5': [[200, 140, 800, 260, 'WHAM!']]}, [{}] * 10, {'5': [[131, 120, 949, 290]]}))
        self.assertTrue(G.impact_text_errors({'5': [[200, 1250, 800, 1320, 'WHAM!']]}, [{}] * 10, {}))

    def test_margin_is_24px(self):
        a = [{'a': (0, 0, 100, 100)}]
        self.assertTrue(G.impact_text_errors({'0': [[120, 0, 300, 100, 'X']]}, a, {}))      # 20 px away
        self.assertEqual(G.impact_text_errors({'0': [[130, 0, 300, 100, 'X']]}, a, {}), [])  # 30 px away

    def test_bc009v2_word_that_clears_the_subjects_passes(self):   # the first 8 frames of its WHAM! (the rest, and its MISS!, touch the subjects)
        ws = {f: v for f, v in FX['words'].items() if 66 <= int(f) <= 73}
        self.assertEqual(G.impact_text_errors(ws, GOOD_BOXES, FX['cards'], exempt=GOOD_EX), [])

    def test_bc009v2_miss_overlaps_the_subjects(self):   # a real finding on the shipped-quality episode
        E = G.impact_text_errors(FX['words'], GOOD_BOXES, FX['cards'], exempt=GOOD_EX)
        self.assertTrue(any('MISS!' in e for e in E))


class AssetGaps(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[2]

    def spec(self, n):
        return json.loads((self.ROOT / 'episodes/specs' / f'{n}.json').read_text())

    def test_known_good_has_no_gaps(self):
        self.assertEqual(G.asset_gaps(self.spec('bc009v2')), [])

    def test_missing_face_sets_box_and_background_listed_together(self):
        s = self.spec('bc006')
        s['bc'].update(a='cobra', b='badger', bg='tundra')
        g = ' | '.join(G.asset_gaps(s))
        for want in ('`cobra` has no extreme face set', '`badger` has no extreme face set', '`cobra` has no measured box', '`tundra` is not drawn'):
            self.assertIn(want, g)

    def test_walrus_in_bc001_has_no_extreme_face(self):
        self.assertTrue(any('walrus' in g for g in G.asset_gaps(self.spec('bc001'))))


if __name__ == '__main__':
    unittest.main()
