"""The bar's limits come from the approved rows and nothing else."""
import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

import approved_bar as bar
import continuity

KIT = Path(bar.__file__).resolve().parents[1]

ROW = dict(busy=0.046, width=1080, height=1920, fps=20.0, duration=44.3, pops=2, cut_rate=16.25, replace_rate=40.63, detail=15.0, stable=0.955, light=43.8, contrast=17.4, chroma=30.2, motion=19.2,
           longest_still=0.0, lufs=-14.0, true_peak=-1.8, silent=0, delta_e=15.2, lpips=0.64)
OTHER = dict(ROW, busy=0.0154, cut_rate=13.55, replace_rate=23.23, fps=30.0, duration=31.0, detail=18.0, stable=0.69, light=55.2, contrast=19.0, chroma=16.1, motion=13.8, true_peak=-2.4, delta_e=14.2, lpips=0.62)


class ApprovedBar(unittest.TestCase):
    def test_approved_rows_pass_their_own_limits(self):
        limit = bar.limits([ROW, OTHER])
        self.assertTrue(bar.misses(ROW, limit) == [] and bar.misses(OTHER, limit) == [])


    def test_a_small_soft_short_static_movie_misses(self):
        limit = bar.limits([ROW, OTHER])
        found = bar.misses(dict(ROW, width=540, height=960, detail=7.0, duration=15.2, motion=3.6, pops=8, contrast=24.5), limit)
        self.assertTrue([m.split()[0] for m in found] == ['width', 'height', 'duration', 'pops', 'detail', 'contrast', 'motion'])


    def test_grain_on_an_enlargement_misses(self):
        found = bar.misses(dict(ROW, detail=19.6, stable=0.17), bar.limits([ROW, OTHER]))
        self.assertEqual([m.split()[0] for m in found], ['stable'])

    def test_a_passing_reject_tightens_one_limit_and_keeps_the_approved(self):
        limit = bar.limits([ROW, OTHER])
        reject = dict(ROW, contrast=19.4)
        self.assertEqual(bar.misses(reject, limit), [])
        tight, unseen = bar.tighten(limit, [ROW, OTHER], {'r.mp4': reject})
        self.assertTrue(bar.misses(reject, tight) and not unseen)
        self.assertEqual(bar.misses(ROW, tight) + bar.misses(OTHER, tight), [])
        self.assertEqual(bar.tighten(limit, [ROW, OTHER], {'same.mp4': dict(ROW)})[1], ['same.mp4'])

    def test_an_unmeasured_value_is_a_miss(self):
        self.assertTrue(bar.misses(dict(ROW, lufs=None), bar.limits([ROW, OTHER])) == ['lufs: not measured'])


    def test_a_stored_reject_is_judged_without_distances_it_can_no_longer_have(self):
        limit = bar.limits([ROW, OTHER])
        kept = dict(ROW, width=540, delta_e=None, lpips=None)
        self.assertEqual([m.split()[0] for m in bar.misses(kept, limit, bar.LOOK)], ['width'])
        self.assertEqual(bar.misses(dict(ROW, delta_e=None, lpips=None), limit, bar.LOOK), [])
        self.assertIn('lpips: not measured', bar.misses(dict(ROW, lpips=None), limit))

    def test_the_cut_the_owner_found_too_fast_misses_on_pacing_and_no_master_does(self):
        record = json.loads(Path(bar.LIMITS).read_text())
        rejected = next(v for f, v in record['rejected'].items() if f.endswith('fixed_run1/surgery.mp4'))
        self.assertEqual([m.split()[0] for m in rejected['misses']], ['cut_rate', 'replace_rate'])
        # The owner named the two latest masters as the pacing to match; they meet the limits they set.
        self.assertEqual(record['pacing_reference'], ['anat_trach/trach_master_v1.mp4', 'anat_ingrown/ingrown_master_v1.mp4'])
        for name in record['pacing_reference']:
            self.assertFalse(any(bar.outside(record['approved'][name][k], record['limits'][k]) for k in bar.PACING))

    def test_camera_travel_without_action_misses(self):
        # Measured: the two pacing masters change 3.29 % and 2.95 % of the picture per frame, the rejected calm draft 2.21 %, its accepted successor 2.87 %.
        named = [dict(ROW, cut_rate=0.0, replace_rate=34.0, busy=0.0329), dict(ROW, cut_rate=0.0, replace_rate=22.0, busy=0.0295)]
        limit = bar.limits([ROW, OTHER] + named, named)
        self.assertEqual(limit['busy'], dict(min=0.0236))
        calm = dict(named[1], busy=0.0221)
        self.assertEqual([m.split()[0] for m in bar.misses(calm, limit)], ['busy'])
        self.assertEqual(bar.misses(dict(named[1], busy=0.0287), limit), [])

    def test_a_movie_with_a_short_or_repeated_label_or_no_schedule_misses(self):
        with TemporaryDirectory() as tmp:
            movie = Path(tmp) / 'm.mp4'
            self.assertIn('not declared', bar.labels(movie)[0])
            good = dict(captions=[['충치 치료 과정', 0, 899, 29.7]], labels=[['상아질', 134, 194, 1.767]])
            movie.with_suffix('.cuts.json').write_text(json.dumps(dict(sha256='x', frames=[], schedule=good)))
            self.assertEqual(bar.labels(movie), [])
            flicker = dict(good, labels=[['상아질', 140, 152, 0.167], ['상아질', 166, 184, 0.367]])   # what the owner saw on 29 November
            movie.with_suffix('.cuts.json').write_text(json.dumps(dict(sha256='x', frames=[], schedule=flicker)))
            self.assertEqual(len(bar.labels(movie)), 3)
            short = dict(good, captions=[['파란 빛을 쬐어|레진을 굳힌다', 720, 761, 1.133]])
            movie.with_suffix('.cuts.json').write_text(json.dumps(dict(sha256='x', frames=[], schedule=short)))
            self.assertIn('holds 1.13 s', bar.labels(movie)[0])

    def test_a_draft_verdict_skips_only_size_detail_and_stable_and_says_so(self):
        limit = bar.limits([ROW, OTHER])
        row = dict(ROW, width=270, height=480, detail=5.0, stable=0.3, motion=3.6)
        with patch.object(bar, 'measure', return_value=(row, None)), patch.object(bar, 'distances', return_value={}), patch.object(bar, 'labels', return_value=[]), \
             patch.object(bar.continuity, 'undeclared', return_value=[]), patch.object(bar, '_pool', []), patch.object(bar.blood, 'measure', return_value=dict(share=0., peak=0.)), \
             patch.object(bar.json, 'loads', side_effect=[dict(limits=limit), dict(root='.', approved=[])] * 2):
            full, draft = bar.judge('m.mp4'), bar.judge('m.mp4', draft=True)
        self.assertEqual([m.split()[0] for m in full['misses']], ['width', 'height', 'detail', 'stable', 'motion'])
        self.assertEqual([m.split()[0] for m in draft['misses']], ['motion'])
        self.assertEqual(draft['skipped'], ['width', 'height', 'detail', 'stable'])

    def test_pacing_limits_come_from_the_named_masters_only(self):
        slow, slower = dict(ROW, cut_rate=0.0, replace_rate=34.0), dict(ROW, cut_rate=0.0, replace_rate=22.0)
        limit = bar.limits([ROW, OTHER, slow, slower], [slow, slower])
        self.assertEqual((limit['cut_rate'], limit['replace_rate']), (dict(max=0.0), dict(max=42.5)))
        self.assertEqual([m.split()[0] for m in bar.misses(dict(slow, cut_rate=2.0, replace_rate=50.06), limit)], ['cut_rate', 'replace_rate'])
        self.assertEqual(limit['detail'], bar.limits([ROW, OTHER, slow, slower])['detail'])

    def test_recorded_calibration_holds(self):
        record = json.loads(Path(bar.LIMITS).read_text())
        for name, row in record['approved'].items():
            # The two older masters are references for everything except pacing (approved.json, _pacing).
            exempt = () if name in record['pacing_reference'] else bar.PACING
            self.assertEqual([m for m in bar.misses(row, record['limits']) if m.split()[0] not in exempt], [], name)
        self.assertTrue(record['rejected_caught'] == record['rejected_total'] > 0)

    def test_status_states_references_controls_and_missing_movies(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'a.mp4').write_bytes(b'a')
            sources, limits = root / 'approved.json', root / 'approved_bar.json'
            sources.write_text(json.dumps(dict(root=temp, approved=[dict(file='a.mp4'), dict(file='b.mp4')], rejected=[dict(file='r.mp4')])))
            limits.write_text(json.dumps(dict(sources_sha256=hashlib.sha256(sources.read_bytes()).hexdigest(), approved=dict(a={}, b={}),
                                              held_out=dict(a=[], b=['fps']), rejected_caught=1, rejected_total=1)))
            with patch.object(bar, 'SOURCES', sources), patch.object(bar, 'LIMITS', limits):
                self.assertEqual(bar.status('unchanged'), 'Approved bar: unchanged, 2 references, 1 of 1 rejected drafts miss it, 1 references fail held out. '
                                 '2 of 3 listed movies are missing with nothing stored, so the limits cannot be measured again.')
                record = json.loads(limits.read_text())
                limits.write_text(json.dumps(dict(record, rejected={'r.mp4': dict(row=ROW, stored=True)})))
                self.assertIn('1 rejected drafts are judged from measurements stored before their files were removed. 1 of 3 listed', bar.status())
                sources.write_text(sources.read_text() + ' ')
                self.assertIn('The verdicts changed after these limits were set.', bar.status())


class RegistryClassesHeldByTheBar(unittest.TestCase):
    """A registry class may name the bar as its check only where its own movie misses a limit."""

    def setUp(self):
        self.record = json.loads(Path(bar.LIMITS).read_text())
        self.registry = yaml.safe_load((KIT / 'defects.yaml').read_text())
        self.rows = [r for r in self.registry if r['enforcement'].get('check') == 'approved_bar']
        self.fixtures = {name: json.loads((KIT / 'gates/fixtures' / name / 'measurement.json').read_text())
                         for name in {r['enforcement']['fixture'] for r in self.rows}}

    def test_each_class_misses_a_limit_that_every_approved_master_meets(self):
        self.assertTrue(self.rows)
        for row in self.rows:
            data = self.fixtures[row['enforcement']['fixture']]
            bound = self.record['limits'][data['check']]
            with self.subTest(row['id']):
                self.assertTrue(bar.outside(data['value'], bound))
                self.assertFalse(any(bar.outside(master[data['check']], bound) for master in self.record['approved'].values()))
                if data['check'] == 'pops':
                    # The class names one flash. The scan has to flag that frame, not only count enough others.
                    self.assertIn(int(row['evidence']['location'][1:]), data['frames'])

    def test_recorded_values_are_what_the_cited_movies_measure(self):
        measured = 0
        for data in self.fixtures.values():
            movie = KIT.parent / data['movie']
            if not movie.is_file() or hashlib.sha256(movie.read_bytes()).hexdigest() != data['sha256']:
                continue
            measured += 1
            if data['check'] == 'pops':
                self.assertEqual([p['frame'] for p in continuity.scan(movie)], data['frames'])
            else:
                self.assertEqual(bar.movement(bar.frames(movie)[0])[0], data['value'])
        if not measured:
            self.skipTest('the cited movies are not on this machine')

    def test_an_alias_points_at_a_class_that_is_checked(self):
        held = {r['id'] for r in self.registry if r['enforcement']['type'] in ('gate', 'review')}
        loose = [r['id'] for r in self.registry if r['enforcement']['type'] == 'alias' and r['enforcement']['of'] not in held]
        self.assertEqual(loose, [])

class AmberOutline(unittest.TestCase):
    """Owner, 1 Dec 2026: "노란글씨 자막 테두리 없는것도있어". The finished picture is read for amber text with no dark outline beyond it."""
    INK, AMBER, BACKDROP = (26, 25, 33), (107, 202, 255), (130, 150, 160)      # BGR

    def frame(self, outlined):
        import numpy as np
        picture = np.full((960, 540, 3), self.BACKDROP, np.uint8)
        if outlined:
            picture[170:216, 200:260] = self.INK
        picture[173:213, 203:257] = self.AMBER
        return picture

    def test_amber_with_its_outline_passes_and_without_it_misses(self):
        self.assertLessEqual(bar.bare_amber_edge(self.frame(True)), bar.BARE_AMBER_LIMIT)
        self.assertGreater(bar.bare_amber_edge(self.frame(False)), bar.BARE_AMBER_LIMIT)

    def test_a_larger_picture_is_read_at_the_design_size(self):
        import cv2
        for outlined, miss in ((True, False), (False, True)):
            big = cv2.resize(self.frame(outlined), (1080, 1920), interpolation=cv2.INTER_NEAREST)
            self.assertEqual(bar.bare_amber_edge(big) > bar.BARE_AMBER_LIMIT, miss)

    def test_amber_fat_lobules_in_the_caption_band_are_not_glyphs(self):
        """Carpal-tunnel draft, 1 Dec 2026: amber lobules of the wound under a caption were read as glyphs without an outline (28 'bare' pixels at frames 112 and 180).
        A lobule is shaded amber, small, with bright tissue beside it, and never holds a flat 5 x 5 core of the caption's own amber."""
        import numpy as np
        picture = np.full((960, 540, 3), self.BACKDROP, np.uint8)
        for k in range(5):
            picture[230 + 14 * (k % 2):243 + 14 * (k % 2), 60 + 70 * k:74 + 70 * k] = (80, 185, 248)      # BGR: r > 235, g 175-225, b 60-150, but 51 from AMBER
        self.assertEqual(bar.bare_amber_edge(picture), 0)
        picture[173:213, 203:257] = self.AMBER      # a bare caption glyph on the same picture is still found
        self.assertGreater(bar.bare_amber_edge(picture), bar.BARE_AMBER_LIMIT)

    def test_a_caption_still_fading_in_is_not_sampled_when_the_film_declares_its_caption_changes(self):
        """Gallbladder draft, 7 Dec 2026: a film with no wipe was sampled at 8 frames before its end, which fell in the opening caption's return (bare there for a few frames)."""
        import cv2, json, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            movie = Path(t) / 'm.avi'
            out = cv2.VideoWriter(str(movie), cv2.VideoWriter_fourcc(*'MJPG'), 30, (540, 960))
            for f in range(100):
                out.write(self.frame(outlined=not 88 <= f < 94))      # the caption comes back at 88 and is bare until it settles at 94
            out.release()
            side = movie.with_suffix('.cuts.json')
            side.write_text(json.dumps(dict(frames=[], caption_changes=[])))
            self.assertTrue(bar.outlines(movie))      # no declaration: the old sampling lands on f92 and finds it
            side.write_text(json.dumps(dict(frames=[], caption_changes=[dict(frame=88, boxes=[])])))
            self.assertEqual(bar.outlines(movie), [])

    def test_encoded_amber_without_its_outline_is_still_found(self):
        """The same bare glyph after a yuv420p H.264 round trip (what the draft is judged on) is counted above the limit; the outlined one is not."""
        import shutil, subprocess, tempfile
        import cv2
        if not shutil.which('ffmpeg'):
            self.skipTest('ffmpeg is not on this machine')
        for outlined, miss in ((True, False), (False, True)):
            with tempfile.TemporaryDirectory() as t:
                cv2.imwrite(f'{t}/f.png', self.frame(outlined))
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', f'{t}/f.png', '-t', '0.4', '-r', '30', '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', f'{t}/f.mp4'], check=True)
                cap = cv2.VideoCapture(f'{t}/f.mp4'); cap.set(cv2.CAP_PROP_POS_FRAMES, 5); ok, decoded = cap.read(); cap.release()
            self.assertTrue(ok)
            self.assertEqual(bar.bare_amber_edge(decoded) > bar.BARE_AMBER_LIMIT, miss)

    FONTS = Path('/Users/isaac/projects/verdict-kr/work/branding/_src/public/fonts')

    def caption(self, outline_px, dx=0, dy=0):
        """A caption as the composer draws it (the real typeface, antialiased) on a bright backdrop, its corner at an even or odd pixel."""
        import numpy as np
        from PIL import Image
        import operative_captions as oc
        style = oc.OperativeCaptions(self.FONTS / 'Pretendard-Bold.otf', self.FONTS / 'BlackHanSans-Regular.ttf', outline_px=outline_px)
        tile = style.title(('뇌에 칩을 심는데,', '왜 로봇이 꽂을까?'), '로봇')
        tile = tile.resize((round(tile.width / oc.S), round(tile.height / oc.S)), Image.Resampling.LANCZOS)
        picture = Image.new('RGBA', (540, 960), (*self.BACKDROP[::-1], 255)); picture.alpha_composite(tile, ((540 - tile.width) // 2 + dx, 150 + dy))
        return np.ascontiguousarray(np.array(picture.convert('RGB'))[..., ::-1])

    @unittest.skipUnless((FONTS / 'Pretendard-Bold.otf').exists(), 'caption fonts not installed')
    def test_an_outlined_word_read_through_420_passes_wherever_its_pixels_fall(self):
        """Chroma at half resolution takes the amber out of a glyph's one-pixel rim. The rim then failed the colour test and was counted as bare backdrop:
        a fully outlined word measured 1 to 54 with nothing but its pixel alignment changed (brain-implant runs 11 and 12, 7 Dec 2026; limit 25).
        A bright pixel with ink within two pixels of it is the glyph's own rim; a word with no outline on a bright backdrop has no ink there and is still found."""
        import cv2
        for dx, dy in ((0, 0), (1, 1)):
            for outline_px, miss in ((3., False), (0., True)):
                picture = self.caption(outline_px, dx, dy)
                through = cv2.cvtColor(cv2.cvtColor(picture, cv2.COLOR_BGR2YUV_I420), cv2.COLOR_YUV2BGR_I420)
                for name, frame in (('as drawn', picture), ('through 4:2:0', through)):
                    with self.subTest(dx=dx, dy=dy, outline_px=outline_px, frame=name):
                        self.assertEqual(bar.bare_amber_edge(frame) > bar.BARE_AMBER_LIMIT, miss)

    def test_a_skin_coloured_backdrop_is_not_a_glyph(self):
        import numpy as np
        picture = np.full((960, 540, 3), self.BACKDROP, np.uint8)
        picture[140:300, 0:200] = self.AMBER      # wider and taller than any glyph
        self.assertEqual(bar.bare_amber_edge(picture), 0)



if __name__ == '__main__':
    unittest.main()
