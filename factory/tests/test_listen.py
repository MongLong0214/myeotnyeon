"""listen.py: unit checks of the measurements, the calibration defect set (each defect type must be caught, controls must stay clean),
and the sign-off wiring. The defect set is generated at run time from shipped narration under upload/pkg (read only); without those files
or the whisper models the calibration test is skipped, never passed. ASR results are cached in factory/tests/fixtures/listen (git-ignored)."""
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.shorts import listen as L  # noqa: E402


def sine(db, f=997., sec=3., sr=48000):
    t = np.arange(int(sec * sr)) / sr
    return (10 ** (db / 20) * np.sin(2 * np.pi * f * t)).astype(np.float32)


class Measurements(unittest.TestCase):
    def test_lufs_matches_the_standard_tone(self):
        self.assertAlmostEqual(L.lufs(sine(-20), 48000), -23.0, delta=.3)    # BS.1770: 997 Hz at -20 dBFS (mono) = -23.0 LUFS

    def test_click_found_in_smooth_audio_but_not_in_clean_audio(self):
        x = sine(-20, 200.) + (np.random.default_rng(0).standard_normal(144000) * .002).astype(np.float32)
        self.assertLess(L.clicks(x)[0], L.THRESH['click'])
        x[72000:72002] += .3
        self.assertGreater(L.clicks(x)[0], L.THRESH['click'])

    def test_mix_measure_flags_a_bed_close_to_the_voice(self):
        v = sine(-20, 220.)
        self.assertEqual(L.mix_measure(v, np.zeros_like(v), 48000)['breach_s'], 0)
        self.assertGreater(L.mix_measure(v, sine(-22, 330.), 48000)['breach_s'], L.THRESH['mix_min_s'])


class Text(unittest.TestCase):
    W = ['이미', '수원', '시내', '약', '사', '킬로미터를', '운전한', '뒤였습니다']

    def test_clean_reading_and_km_variants_are_clean(self):
        for h in ('이미 수원 시내 약 사 킬로미터를 운전한 뒤였습니다.', '이미 수원 시내 약 4km를 운전한 뒤였습니다.'):
            r = L.compare(self.W, h)
            self.assertEqual((r['missed'], r['dropped'], r['extra']), ([], [], []), h)

    def test_wrong_word_is_a_missed_word_even_when_the_cer_is_under_the_limit(self):
        r = L.compare(self.W, '이미 수원 시내 약 4km를 운동한 뒤였습니다.')
        self.assertEqual(r['missed'], ['운전한'])
        self.assertLess(r['cer'], .08)

    def test_dropped_and_extra_runs(self):
        self.assertEqual(L.compare(self.W, '이미 시내 약 사 킬로미터를 운전한 뒤였습니다.')['dropped'], ['수원'])
        self.assertTrue(L.compare(self.W, '이미 수원 시내 그러니까 약 사 킬로미터를 운전한 뒤였습니다.')['extra'])

    def test_text_stutter(self):
        self.assertEqual(L.compare(self.W, '이미 수원 시내 약 사 킬로미터를 운전한한 뒤였습니다.')['repeat'], ['한'])

    def test_latin_leak(self):
        s = '이미 수원 시내 약 사 킬로미터를 운전한 뒤였습니다.'
        self.assertEqual(L.latin_leak(s, '이미 수원 시내 약 4KL을 운전한 뒤였습니다.'), ['KL'])
        self.assertEqual(L.latin_leak(s, '이미 수원 시내 약 4km를 운전한 뒤였습니다.'), [])
        self.assertEqual(L.latin_leak('정답은 비입니다.', '정답은 B입니다.'), [])      # a lone answer letter is read as its Korean name by say()

    def test_decade_digits_match_a_sino_script(self):
        self.assertLess(L.compare(['이', '칠십', '대', '몇', '년'], '이 70대 몇 년')['cer'], .01)


class Signoff(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.cal = Path(self.d) / 'cal.json'
        self.old = L.CALIB
        L.CALIB = self.cal

    def tearDown(self):
        L.CALIB = self.old

    def write(self, ok=True, cal_ok=True, sha=None, locale='ko'):
        (self.d / 'listen.json').write_text(json.dumps(dict(ok=ok, locale=locale, video_sha256='v1', thresholds_sha=sha or L.thresh_sha(), rows=[dict(check='x', ok=ok)])))
        self.cal.write_text(json.dumps(dict(thresholds_sha=L.thresh_sha(), summary=dict(defect_types=3, caught=3 if cal_ok else 2,
                                                                                         missed=[] if cal_ok else ['clipping'], false_positives=0, controls=2, blind_spots=[]))))

    def test_pass_needs_clean_calibration_and_the_same_video(self):
        self.write()
        self.assertTrue(L.signoff(self.d, 'v1')[0])
        self.assertFalse(L.signoff(self.d, 'other')[0])
        self.write(cal_ok=False)
        self.assertFalse(L.signoff(self.d, 'v1')[0])
        self.write(ok=False)
        self.assertFalse(L.signoff(self.d, 'v1')[0])
        self.write(sha='stale')
        self.assertFalse(L.signoff(self.d, 'v1')[0])
        self.write(locale='ja')
        self.assertFalse(L.signoff(self.d, 'v1')[0])

    def test_gate_audio_item_follows_listen(self):
        from factory.qa import gate
        self.write()
        stub = types.SimpleNamespace(a=types.SimpleNamespace(format='shorts', video=self.d / 'video.mp4'))
        (self.d / 'video.mp4').write_bytes(b'v')
        gate.sha256 = lambda p: 'v1'
        items = gate.Gate.audio_items(stub)
        self.assertIn('A-listen', items)
        self.assertTrue(stub.audio_auto[0])
        stub.a.format = 'longform'
        self.assertEqual(gate.Gate.audio_items(stub), {})

    def test_committed_calibration_matches_the_thresholds(self):
        cal = json.loads(self.old.read_text())
        self.assertEqual(cal['thresholds_sha'], L.thresh_sha(), 'thresholds changed: re-run python -m factory.shorts.listen_calib --write')
        self.assertFalse(cal['summary']['missed'])
        self.assertEqual(cal['summary']['false_positives'], 0)


class Calibration(unittest.TestCase):
    def test_every_defect_type_is_caught_and_controls_stay_clean(self):
        from factory.shorts import listen_calib as C
        need = [C.PKG / f'{e}_B/narration.wav' for e in ('q047', 'q048', 'q049', 'q054', 'q055', 'q056')]
        if not all(p.exists() for p in need) or not list(L.HUB.glob(L.MODELS['turbo'] + '/snapshots/*/weights.*')) or not list(L.HUB.glob(L.MODELS['small'] + '/snapshots/*/weights.*')):
            self.skipTest('shipped narration or the whisper models are not on this machine')
        res = C.run_set(mos=False)
        s = C.summarize(res)
        self.assertEqual(s['missed'], [], C.table(res, s))
        self.assertEqual(s['false_positives'], 0, C.table(res, s))
        self.assertGreaterEqual(s['defect_types'], 14)


if __name__ == '__main__':
    unittest.main()
