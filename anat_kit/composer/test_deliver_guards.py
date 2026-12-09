"""#1592 guards on synthetic fixtures: final render needs the owner's draft approval, the delivered MP4 is checked as played, the packet is complete."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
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


    def test_dissolves_count_at_their_middle(self):
        # A (2 s) fades into B, B fades into C over 0.4 s each: the shot between the two fade middles is B's length less 0.4 s.
        def fades(b):
            return (f"smptebars=s=270x480:r=30:d=2[a];rgbtestsrc=s=270x480:r=30:d={b}[b];smptehdbars=s=270x480:r=30:d=2,vflip[c];"
                    f"[a][b]xfade=transition=fade:duration=0.4:offset=1.6[ab];[ab][c]xfade=transition=fade:duration=0.4:offset={1.6 + b - 0.4}[v]")
        short = mp4('dissolve_short.mp4', fades(1.1), None)       # B between fade middles: 0.7 s
        n, cuts, dissolves = deliver_check.boundaries(short)
        self.assertEqual(cuts, []); self.assertEqual(len(dissolves), 2)
        self.assertTrue(any('shot shorter' in m for m in deliver_check.shots_and_motion(short, 30)))
        self.assertFalse(any('shot shorter' in m for m in deliver_check.shots_and_motion(mp4('dissolve_ok.mp4', fades(1.5), None), 30)))

    def test_edit_record_boundaries(self):
        movie = mp4('recorded.mp4', f'{SRC}:d=3[v]', None)
        side = TMP / 'recorded.cuts.json'; side.write_text(json.dumps(dict(cuts=[30], note='Continuous shot transitions: 40-50')))
        self.assertTrue(any('f30-45' in m for m in deliver_check.shots_and_motion(movie, 30, side=side)))


class CaptionPixels(unittest.TestCase):
    FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'

    @classmethod
    def titled(cls, name, y, size):
        line = lambda text, top: (f"drawtext=fontfile='{cls.FONT}':text='{text}':fontcolor=white:borderw=6:bordercolor=black"
                                  f":fontsize={size}:x=(w-tw)/2:y={top}")
        return mp4(name, f"color=c=0x705040:s=540x960:r=30:d=2,{line('SERIES TITLE', y)},{line('SECOND LINE', y + round(size * 1.3))}[v]", None)

    def test_shifted_and_smaller_caption_fails(self):
        ref = self.titled('cap_ref.mp4', 150, 64)
        self.assertEqual(deliver_check.pixel_layout(ref)['lines'], 2)
        self.assertEqual(deliver_check.caption_pixels(self.titled('cap_same.mp4', 150, 64), [ref]), [])
        moved = deliver_check.caption_pixels(self.titled('cap_moved.mp4', 260, 44), [ref])
        self.assertTrue(any('top' in m for m in moved)); self.assertTrue(any('glyph' in m for m in moved)); self.assertTrue(any('width' in m for m in moved))


class SeriesReference(unittest.TestCase):
    def test_caption_layout_blocks_only_with_the_series_reference(self):
        ref = CaptionPixels.titled('series_ref.mp4', 150, 64)
        for name, destination in (('ref_series', 'YouTube Shorts @Body Inside'), ('no_series', 'YouTube Shorts @Other Channel')):
            work = TMP / name; work.mkdir(exist_ok=True)
            movie = CaptionPixels.titled(f'{name}/moved.mp4', 260, 44)
            (work / 'packet.json').write_text(json.dumps(dict(destination=destination)))
            with unittest.mock.patch.dict(deliver_check.SERIES_REFERENCES, {'Body Inside': ref}, clear=True):
                v = deliver_check.judge(movie)
            if name == 'ref_series':
                self.assertEqual(deliver_check.series_of(movie), 'Body Inside')
                self.assertTrue(any('caption pixels' in m for m in v['misses'])); self.assertEqual(v['review'], [])
            else:
                self.assertIsNone(deliver_check.series_of(movie))
                self.assertFalse(any('caption' in m for m in v['misses'])); self.assertTrue(any('manual review' in r for r in v['review']))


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
