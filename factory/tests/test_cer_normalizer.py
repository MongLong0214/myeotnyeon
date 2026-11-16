"""voice-stage CER normalizer (q056 11-16): number words vs digits and 킬로미터 vs km vs ㎞ compare as one reading; real mismatches still fail."""
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'episodes/quiz/batch_1107/b_format'))
import pace


def score(script, transcript):
    return pace.cer(pace.heard(script), pace.heard(transcript))


sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.shorts import voice


def vscore(script, transcript):
    return voice.cer(voice.norm(script, 'ko'), voice.norm(transcript, 'ko'))


class VoiceStageNormalizer(unittest.TestCase):
    def test_km_reading_passes_in_the_voice_check(self):
        self.assertLessEqual(vscore('이미 수원 시내 약 사 킬로미터를 운전한 뒤였습니다.', ' 이미 수원 시내 약 4km를 운전한 뒤였습니다.'), voice.LIMIT['ko'])

    def test_kl_still_fails_in_the_voice_check(self):
        self.assertGreater(vscore('이미 수원 시내 약 사 킬로미터를 운전한 뒤였습니다.', ' 이미 수원 시내 약 4KL을 운전한 뒤였습니다.'), voice.LIMIT['ko'])


class CerNormalizer(unittest.TestCase):
    def test_km_reading_passes(self):
        self.assertEqual(score('이미 수원 시내 약 사 킬로미터를 운전한 뒤였습니다.', '이미 수원 시내 약 4km를 운전한 뒤였습니다.'), 0)
        self.assertEqual(score('약 사㎞를', '약 4km를'), 0)
        self.assertEqual(score('약 사 킬로미터를', '약 4 킬로미터를'), 0)

    def test_kl_still_fails(self):
        self.assertGreater(score('이미 수원 시내 약 사 킬로미터를 운전한 뒤였습니다.', '이미 수원 시내 약 4KL을 운전한 뒤였습니다.'), .1)

    def test_number_words_and_digits(self):
        self.assertEqual(score('전치 삼 주였습니다.', '전치 3주였습니다.'), 0)
        self.assertEqual(score('징역 이 년, 집행유예 삼 년 선고.', '징역 2년 집행유예 3년 선고'), 0)

    def test_wrong_number_fails(self):
        self.assertGreater(score('전치 삼 주였습니다.', '전치 4주였습니다.'), 0)


if __name__ == '__main__':
    unittest.main()
