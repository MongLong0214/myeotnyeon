"""#1592 guards on synthetic fixtures: final render needs the owner's draft approval, the delivered MP4 is checked as played, the packet is complete."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix='deliver_guards_'))
os.environ['ANAT_FACTORY_LEDGER'] = str(TMP / 'episodes.jsonl')       # before day.py is imported anywhere
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'factory'))
import deliver_check
import make

SRC = 'testsrc2=s=270x480:r=30'


def mp4(name, video, audio='sine=f=440:r=48000', seconds=None):
    """A tiny movie from a lavfi filter graph `video` (output label [v]) and an optional audio source."""
    out = TMP / name
    cmd = ['ffmpeg', '-v', 'error', '-y', '-filter_complex', video]
    if audio: cmd += ['-f', 'lavfi', '-t', str(seconds), '-i', audio]
    cmd += ['-map', '[v]'] + (['-map', '0:a'] if audio else []) + ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18'] + (['-c:a', 'aac'] if audio else []) + [str(out)]
    subprocess.run(cmd, check=True)
    return out


def cut(*parts):
    """Shots of testsrc2, alternately negated so each boundary is a real cut; parts are durations in seconds."""
    chains = [f"{SRC}:d={d}{',negate' if i % 2 else ''}[s{i}]" for i, d in enumerate(parts)]
    return ';'.join(chains) + ';' + ''.join(f'[s{i}]' for i in range(len(parts))) + f'concat=n={len(parts)}:v=1:a=0[v]'


class Shots(unittest.TestCase):
    def test_short_shot_fails_and_long_shots_pass(self):
        self.assertTrue(any('shot shorter' in m for m in deliver_check.shots_and_motion(mp4('short.mp4', cut(1.5, 0.7, 1.5), None), 30)))
        self.assertFalse(any('shot shorter' in m for m in deliver_check.shots_and_motion(mp4('ok.mp4', cut(1.5, 0.9, 1.5), None), 30)))


class Motion(unittest.TestCase):
    def test_freeze_fails_unless_declared_hold(self):
        movie = mp4('frozen.mp4', f'{SRC}:d=1,tpad=stop_mode=clone:stop_duration=2[v]', None)
        self.assertTrue(any('frozen' in m for m in deliver_check.shots_and_motion(movie, 30)))
        self.assertFalse(any('frozen' in m for m in deliver_check.shots_and_motion(movie, 30, holds=[[25, 90]])))


class Captions(unittest.TestCase):
    def write(self, stem, box):
        (TMP / f'caption_boxes_{stem}.json').write_text(json.dumps({str(f): [box] for f in range(30)} | {'30': []}))
        return TMP / f'{stem}.mp4'

    def test_layout_against_series(self):
        ref = self.write('ref', [108, 292, 972, 525])
        self.assertEqual(deliver_check.captions(self.write('same', [120, 292, 960, 525]), ref), [])
        self.assertTrue(any('top' in m for m in deliver_check.captions(self.write('low', [108, 700, 972, 933]), ref)))
        self.assertTrue(any('height' in m for m in deliver_check.captions(self.write('big', [108, 292, 972, 700]), ref)))
        self.assertTrue(deliver_check.captions(TMP / 'none_send.mp4', ref))


class Audio(unittest.TestCase):
    def test_audio_stream_level_and_length(self):
        check = lambda m: deliver_check.audio(m, deliver_check.probe(m))
        self.assertEqual(check(mp4('a_ok.mp4', f'{SRC}:d=2[v]', seconds=2)), [])
        self.assertTrue(check(mp4('a_none.mp4', f'{SRC}:d=2[v]', None)))
        self.assertTrue(any('silent' in m for m in check(mp4('a_silent.mp4', f'{SRC}:d=2[v]', 'anullsrc=r=48000', 2))))
        self.assertTrue(any('against video' in m for m in check(mp4('a_short.mp4', f'{SRC}:d=2[v]', seconds=1.5))))


class FinalGate(unittest.TestCase):
    def test_final_needs_owner_approval_of_current_draft(self):
        work = TMP / 'work'; work.mkdir(exist_ok=True)
        (work / 'draft_send.mp4').write_bytes(b'draft')
        refusal = make.final_approved(work)
        self.assertIn('owner_approval.json', refusal)
        note = dict(draft_sha256=hashlib.sha256(b'draft').hexdigest(), approved_by='원일', at='2026-12-09', note='ok')
        (work / 'owner_approval.json').write_text(json.dumps(note))
        self.assertIsNone(make.final_approved(work))
        (work / 'draft_send.mp4').write_bytes(b'a new draft')          # approval of an older draft does not carry over
        self.assertIsNotNone(make.final_approved(work))

    def test_ledger_approval_is_accepted(self):
        work = TMP / 'ledgerwork'; work.mkdir(exist_ok=True)
        Path(os.environ['ANAT_FACTORY_LEDGER']).write_text(json.dumps(dict(date='2026-12-20', topic='t', work=str(work), status='approved')) + '\n')
        self.assertIsNone(make.final_approved(work))


class Packet(unittest.TestCase):
    def test_empty_fields_refused_and_day_writes_a_full_packet(self):
        work = TMP / 'packet'; work.mkdir(exist_ok=True)
        self.assertIn('purpose', make.packet_misses(work))
        (work / 'packet.json').write_text(json.dumps(dict(purpose='p', destination='d', language='ko', fixed=dict(characters='c', art_style='', narration='no'), changing='x')))
        self.assertEqual(make.packet_misses(work), ['fixed.art_style'])
        (work / 'packet.json').unlink()
        import day
        day.write_packet(work, '기관절개')
        self.assertEqual(make.packet_misses(work), [])


if __name__ == '__main__':
    unittest.main()
