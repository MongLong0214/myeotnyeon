"""CTO visual review 11-17: defects that every automated gate passed. Quiz side: face visibility, card cap, asset coverage."""
from pathlib import Path
import copy, json, sys, unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from factory.shorts import core, post

FX = Path(__file__).parent / 'fixtures' / 'gates_1117'
ROOT = Path(__file__).resolve().parents[2]
spec = lambda n: json.loads((ROOT / 'episodes/specs' / f'{n}.json').read_text())  # noqa: E731


def frame(name):
    """540x960 canvas with the real pixels of the head box pasted in (the fixture stores only that crop, zlib+base64)"""
    import base64, zlib
    d = json.loads((FX / 'en004_drive_heads.json').read_text())[name]
    canvas = np.zeros((960, 540, 3), np.uint8)
    x0, y0 = d['origin']
    h, w, _ = d['shape']
    canvas[y0:y0 + h, x0:x0 + w] = np.frombuffer(zlib.decompress(base64.b64decode(d['rgb'])), np.uint8).reshape(h, w, 3)
    return canvas


class FaceVisible(unittest.TestCase):
    # occluded: the real en004 drive frame the CTO rejected (car body over the driver, head behind the window). Its head_boxes.json was
    # overwritten by the next render, so the head box is rebuilt from the frame: hair outline x 375-875, top y 455, bottom from the
    # head aspect ratio of the clean render (256 x 246 px).
    BAD_BOX = [375, 455, 875, 925]
    GOOD_BOX = [593, 615, 849, 861]   # en004_B head_boxes.json frame 6 (clean drive render, same shot)

    def row(self, name, box):
        frac, px = post.face_stats(frame(name), box)
        return dict(skin_frac=frac, skin_px=px)

    def test_driver_behind_the_car_fails(self):
        self.assertTrue(post.face_visible_errors([self.row('en004_drive_occluded', self.BAD_BOX)]))

    def test_driver_in_the_open_passes(self):
        self.assertEqual(post.face_visible_errors([self.row('en004_drive_open', self.GOOD_BOX)]), [])

    def test_prop_scene_is_not_a_character_shot(self):
        self.assertIn('bubble', post.PROP_SCENES)


class CardCap(unittest.TestCase):
    def scenes(self, n):
        return [sh['scene'] for ln in spec(n)['lines'] if ln['beat'] != 'loop' for sh in ln.get('shots') or []]

    def test_q054_paper_and_stamp_cards_fail(self):   # q054 patched jump cuts with a stamp and a paper card
        E = core.card_shot_errors(self.scenes('q054'))
        self.assertTrue(E and 'stamp' in E[0] and 'paper' in E[0])

    def test_acted_episode_with_no_cards_passes(self):
        self.assertEqual(core.card_shot_errors(self.scenes('q056')), [])

    def test_one_card_passes_two_fail(self):
        self.assertEqual(core.card_shot_errors(['act', 'paper', 'act']), [])
        self.assertTrue(core.card_shot_errors(['act', 'paper', 'act', 'stamp']))

    def test_legacy_card_board_episode_is_not_judged(self):
        self.assertEqual(core.card_shot_errors(['react', 'paper', 'stamp', 'bubble']), [])


class AssetGaps(unittest.TestCase):
    def test_known_good_spec_has_no_gaps(self):
        self.assertEqual(core.asset_gaps(spec('q056')), [])

    def test_missing_stage_set_action_and_look_are_listed_together(self):
        s = copy.deepcopy(spec('q056'))
        s['stage'] = 'spaceship'                   # no such stage (11-17: train and parking-lot were missing; train exists since quiz-layout)
        sh = s['lines'][1]['shots'][0]
        sh.update(scene='act', set='parkinglot', action='ramraid')   # no parking-lot set, no such action
        s['defendant'] = 'conductor'               # no face set for this look
        G = core.asset_gaps(s)
        for want in ('stage `spaceship`', 'set `parkinglot`', 'action `ramraid`', 'look `conductor`'):
            self.assertTrue(any(want in g for g in G), (want, G))

    def test_check_b3_reports_the_gaps(self):
        s = copy.deepcopy(spec('q056'))
        s['stage'] = 'spaceship'
        E, _ = core.check_b3(s, core.fact_values(s))
        self.assertTrue(any(e.startswith('assets: stage') for e in E))


class LocaleLeak(unittest.TestCase):
    """en006 (EN channel) shipped Korean shop signs, a Korean courtroom door and the SFX word 철컥; ja004 had the 제417호 법정 door. The OCR rows are the
    packages' own gate/vision/probe.jsonl rows (only the rows that read Hangul; en001 = its first rows)."""
    ROWS = json.loads((FX / 'ocr_probe_rows.json').read_text())

    def probe(self, name):
        import tempfile
        d = Path(tempfile.mkdtemp())
        (d / 'gate/vision').mkdir(parents=True)
        (d / 'gate/vision/probe.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in self.ROWS[name]))
        return d

    def test_en006_signage_fails(self):
        hg = post.hangul_ocr(self.probe('en006'))
        self.assertTrue(any('떡볶이' in t or '최신폰' in t for _, t, _ in hg))

    def test_ja004_courtroom_door_fails(self):
        self.assertTrue(any('법정' in t for _, t, _ in post.hangul_ocr(self.probe('ja004'))))

    def test_clean_en001_passes(self):
        self.assertEqual(post.hangul_ocr(self.probe('en001')), [])

    def test_korean_model_misreading_kana_is_not_hangul(self):   # ja001, ja003: confidence <= 0.69 or a single syllable
        self.assertEqual(post.hangul_ocr(self.probe('ja003')), [])
        self.assertEqual(post.hangul_ocr(self.probe('ja001')), [])

    def test_spec_check_finds_declared_korean_sfx(self):
        case = {'locale': 'en', 'stage': 'speed', 'utterances': [{'shots': [{'s': 'act', 'set': 'street', 'action': 'trunk'}]}]}   # arrest's 철컥 was localised by quiz-layout
        self.assertTrue(any('쾅' in e for e in core.locale_leak_errors(case)))
        self.assertEqual(core.locale_leak_errors({**case, 'locale': 'ko'}), [])

    def test_spec_check_finds_hangul_in_a_non_ko_line(self):
        s = copy.deepcopy(spec('q056'))
        s['locale'] = 'en'
        self.assertTrue(core.locale_leak_errors(s))


class HookBoxes(unittest.TestCase):
    CASE = {'locale': 'en', 'hook_text': ['Forklift vs ATM', 'ATM HEIST'], 'utterances': [{'from_frame': 0, 'dur': 60}]}   # en006 (11-18)

    def test_hook_block_is_the_text_not_the_union_down_to_the_subtitle(self):
        b = post.hook_text_boxes(self.CASE)
        box = b['10'][0]
        self.assertEqual(sorted(b, key=int)[0], '0')
        self.assertEqual(box[:3], [60, 150, 1020])
        self.assertLess(box[3], 500)   # the glyph-mask union of en006 f29 ran from y 217 to 1004 and swallowed the driver's head

    def test_hook_in_s_delays_the_block(self):
        self.assertEqual(min(int(f) for f in post.hook_text_boxes({**self.CASE, 'hook_in_s': 0.5})), 15)


class Pace(unittest.TestCase):
    """owner 11-18: cuts too fast. Measured background changes/min of the packages (measure.json): bc006v3 66.1, bc008 59.6, bc009v2 60.2, bc007 62.1,
    bc002v2 75.0, bc005v3 79.6, en006 40.6, ja004 39.0, en001 45.9, en004 35.8, q056 35.5."""
    MEASURED = dict(bc006v3=66.1, bc008=59.6, bc009v2=60.2, bc007=62.1, bc002v2=75.0, bc005v3=79.6, en006=40.6, ja004=39.0, en001=45.9, en004=35.8, q056=35.5)

    def band(self, v):
        return post.LIMITS['bg_changes_per_min_min'] <= v <= post.LIMITS['bg_changes_per_min_max']

    def test_band_is_the_shared_pace_and_keeps_the_floor(self):
        self.assertEqual((post.LIMITS['bg_changes_per_min_min'], post.LIMITS['bg_changes_per_min_max']), (core.PACE['bg_min'], core.PACE['bg_max']))
        self.assertEqual(post.LIMITS['bg_changes_per_min_max'], 45.0)
        self.assertEqual(post.LIMITS['bg_changes_per_min_min'], 30.0)   # owner 11-18: fewer cuts, floor 35 -> 30 on purpose
        self.assertEqual((post.LIMITS['motion_pct_min'], post.LIMITS['static_hold_s_max']), (95.0, 2.0))

    def test_fast_packages_fail_the_band_and_paced_ones_pass(self):
        fail = {k for k, v in self.MEASURED.items() if not self.band(v)}
        self.assertEqual(fail, {'bc006v3', 'bc008', 'bc009v2', 'bc007', 'bc002v2', 'bc005v3', 'en001'})
        self.assertTrue(all(self.band(self.MEASURED[k]) for k in ('en006', 'ja004', 'en004', 'q056')))

    def test_short_shot_fails_and_flash_is_exempt_once_per_3s(self):
        n = 300
        self.assertTrue(post.pace_errors([100, 112], n))                       # a 12-frame (0.4 s) shot
        self.assertEqual(post.pace_errors([100, 112], n, exempt=[(100, 112)]), [])   # an impact flash
        self.assertTrue(post.pace_errors([100, 112, 124, 136], n, exempt=[(100, 112), (112, 124), (124, 136)]))   # 3 flashes inside 3 s
        self.assertEqual(post.pace_errors([30, 60, 90], 120), [])              # 1 s shots

    def test_spec_precheck_lists_shots_under_0_8_s(self):
        E = core.short_shot_errors([('lines[fact2]', 1.7, 3), ('lines[twist]', 2.6, 2)], estimated=True)
        self.assertEqual(len(E), 1)
        self.assertIn('fact2', E[0])
        s = copy.deepcopy(spec('q049s'))
        Ev, _ = core.check_b3(s, core.fact_values(s))
        self.assertTrue(any('under the 0.8 s minimum shot' in e for e in Ev))   # q049s: 0.65 s per shot on fact1


if __name__ == '__main__':
    unittest.main()
