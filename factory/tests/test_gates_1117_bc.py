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
        # rule (b) (CTO 11-20): the rejected build still fails as a build, and at its opening line. With the long-body aspect correction
        # (bc_gates.ASPECT_K 0.40) its chase line L02 measures 0.100 (box area alone 0.062) and passes; CTO ruled to keep 0.40.
        E = G.size_errors(BAD_BOXES, BAD_CASE)
        self.assertTrue(E, 'the rejected bc002v2 must still fail')
        self.assertTrue(any(e.startswith('opening') for e in E), E)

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
    WORD = {str(f): [[300, 560, 790, 710, 'MISS!']] for f in range(253, 258)}   # tile f255 stands for its neighbours
    ANIM = [{'a': x5((14, 96, 78, 130)), 'b': x5((67, 128, 172, 176))}] * 300

    def test_word_on_silhouettes_fails(self):
        E = G.impact_text_errors(self.WORD, self.ANIM, {})
        self.assertTrue(E and 'animal' in E[0])

    def test_word_on_stat_card_or_near_caption_fails(self):
        f = lambda x: {str(i): [x] for i in range(5, 9)}  # noqa: E731
        self.assertTrue(G.impact_text_errors(f([200, 280, 800, 400, 'WHAM!']), [{}] * 10, {str(i): [[131, 120, 949, 290]] for i in range(5, 9)}))
        self.assertTrue(G.impact_text_errors(f([200, 1250, 800, 1320, 'WHAM!']), [{}] * 10, {}))

    def test_clearance_from_subjects_is_not_required(self):   # CTO 11-17: a word 20 px above an animal without covering it is fine
        a = [{'a': (0, 100, 100, 200)}] * 10
        w = {str(i): [[120, 0, 300, 90, 'X']] for i in range(10)}
        self.assertEqual(G.impact_text_errors(w, a, {}), [])
        w2 = {str(i): [[50, 0, 300, 110, 'X']] for i in range(10)}   # 10 px into the box
        self.assertTrue(G.impact_text_errors(w2, a, {}))

    def test_bc006v2_bam_above_the_elephant_passes(self):   # real bc006v2 boxes: BAM! f342-353, touches animal a on one frame (f345) only
        d = json.loads((Path(__file__).parent / 'fixtures/gates_1117/bc006v2_boxes.json').read_text())
        bx = [{s: tuple(b) for s, b in r.items()} for r in d['animals']]
        ws = {f: v for f, v in d['words'].items() if 340 <= int(f) <= 356}   # the BAM! the CTO read (its other BAM!, f301-303, overlaps animal b)
        self.assertEqual(G.impact_text_errors(ws, bx, d['cards']), [])

    def test_bc009v2_miss_overlaps_the_subjects(self):   # a real finding on the shipped-quality episode
        E = G.impact_text_errors(FX['words'], GOOD_BOXES, FX['cards'], exempt=GOOD_EX)
        self.assertTrue(any('MISS!' in e for e in E))


class StatCard(unittest.TestCase):
    def test_card_cut_at_the_top_after_entry_fails(self):
        cards = {str(f): [[179, -40, 901, 130]] for f in range(100, 130)}
        self.assertTrue(G.card_in_frame_errors(cards))

    def test_entry_overshoot_is_allowed_but_not_afterwards(self):   # bc006v2 real: the entry spring is 1110 px wide on frame 7
        d = json.loads((Path(__file__).parent / 'fixtures/gates_1117/bc006v2_boxes.json').read_text())
        self.assertEqual(G.card_in_frame_errors(d['cards']), [])
        late = {str(f): [[-30, 120, 1110, 290]] for f in range(0, 40)}
        self.assertTrue(G.card_in_frame_errors(late))


class MeasurementCheck(unittest.TestCase):
    """self-check of render.cjs boxes against mask.mp4 (CTO 11-17, bc007: boxes sat above and right of the rendered silhouettes)"""
    MASK = [{'a': (100, 700, 500, 900), 'b': (600, 700, 1000, 900)}] * 40

    def test_matching_boxes_pass(self):
        ok, n, bad, med = G.measurement_check(self.MASK, self.MASK)
        self.assertTrue(ok and bad == 0 and med == 1.0)

    def test_boxes_above_and_right_of_the_subject_fail_the_measurement(self):
        off = [{'a': (260, 540, 660, 740), 'b': (760, 540, 1160, 740)}] * 40   # shifted 160 right, 160 up: IoU ~0.2
        ok, n, bad, med = G.measurement_check(off, self.MASK)
        self.assertFalse(ok)
        self.assertEqual(bad, 80)

    def test_exempt_and_missing_frames_are_not_compared(self):
        ok, n, bad, med = G.measurement_check([{}] * 40, self.MASK)
        self.assertFalse(ok)   # nothing compared: the measurement proves nothing


class SyncedBoxes(unittest.TestCase):
    def write(self, meta, name='boxes.json'):
        import tempfile
        d = Path(tempfile.mkdtemp())
        (d / 'video_muted.mp4').write_bytes(b'x')
        (d / name).write_text(json.dumps({**({'_meta': meta} if meta is not None else {}), '0': {'h': {}, 'w': [], 'k': [], 's': {}}}))
        return d

    def test_video_pass_boxes_are_synced_and_meta_is_not_a_frame(self):
        d = self.write({'pass': 'video'})
        m, synced = G.load_boxes(d / 'boxes.json', d / 'video_muted.mp4')
        self.assertTrue(synced)
        self.assertEqual(list(m), ['0'])
        self.assertEqual(len(G.dom_subjects(m)), 1)

    def test_boxes_pass_or_no_meta_is_pre_sync(self):
        for meta in ({'pass': 'boxes'}, None):
            d = self.write(meta)
            self.assertFalse(G.load_boxes(d / 'boxes.json', d / 'video_muted.mp4')[1])

    def test_missing_boxes_is_pre_sync(self):
        self.assertEqual(G.load_boxes('/nonexistent/boxes.json'), ({}, False))


class HookInputs(unittest.TestCase):
    def test_heads_and_text_for_the_first_three_seconds(self):
        m = {'5': {'h': {'a': [1, 2, 3, 4], 'b': [5, 6, 7, 8]}, 'k': [[131, 120, 949, 290]], 'w': [[300, 560, 790, 710, 'MISS!']], 's': {}}, '200': {'h': {'a': [0, 0, 9, 9]}, 'k': [], 'w': []}}
        h, t = G.hook_inputs(m)
        self.assertEqual(h['5'], [[1, 2, 3, 4], [5, 6, 7, 8]])
        self.assertEqual(t['5'], [list(G.TITLE_BAND), [131, 120, 949, 290], [300, 560, 790, 710]])
        self.assertNotIn('200', h)   # after 3 s the hook items do not look


class Pace(unittest.TestCase):
    """owner 11-18: cuts too fast. bc006v3 66.1/min, bc008 59.6, bc009v2 60.2, bc007 62.1, bc002v2 75.0, bc005v3 79.6 (measure.json) against the 35-45 band."""

    def test_every_scheduled_bc_package_is_over_the_band(self):
        from factory.shorts import post
        for k, v in dict(bc006v3=66.1, bc008=59.6, bc009v2=60.2, bc007=62.1, bc002v2=75.0, bc005v3=79.6).items():
            self.assertGreater(v, post.LIMITS['bg_changes_per_min_max'], k)
        self.assertEqual(post.LIMITS['bg_changes_per_min_max'], 45.0)

    def test_stinger_and_ecu_shorts_are_exempt_but_not_a_plain_short_shot(self):
        from factory.shorts import post
        cuts = [100, 104, 160, 190, 202]      # 4-frame stinger, a 12-frame shot at 190-202
        self.assertTrue(post.pace_errors(cuts, 300, [(100, 104)]))             # 190-202 is not exempt
        self.assertEqual(post.pace_errors(cuts, 300, [(100, 104), (190, 202)]), [])

    def test_precheck_and_post_both_use_pace_errors(self):
        src = (Path(__file__).resolve().parents[2] / 'factory/shorts/bc.py').read_text()
        self.assertEqual(src.count('post.pace_errors('), 2)   # bc.precheck (_post) and step_post row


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
