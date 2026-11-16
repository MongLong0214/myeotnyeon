"""Bundled SFX registry: every file exists, licence is permitted, CC-BY items carry attribution."""
from pathlib import Path
import sys, unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.lib import sfx_bank, sfx_credits


class Registry(unittest.TestCase):
    def setUp(self):
        self.reg = sfx_bank.load_registry()
        # .ogg files are local-only (repo_check allows text files only); a fresh clone has registry.json but no audio.
        self.have_audio = any(sfx_bank.SFX_DIR.glob('*.ogg'))

    def test_nonempty_and_files_exist(self):
        self.assertGreater(len(self.reg), 500)
        if not self.have_audio:
            self.skipTest('no local audio (fresh clone): re-import from the source repo')
        for i in self.reg.values():
            f = sfx_bank.SFX_DIR / i['file']
            self.assertTrue(f.is_file() and f.stat().st_size > 0, i['id'])

    def test_every_licence_permitted_and_sourced(self):
        for i in self.reg.values():
            self.assertIn(i['license'], sfx_bank.PERMITTED_LICENSES, i['id'])
            self.assertTrue(i['author'] and i['source_url'].startswith('http'), i['id'])
            self.assertTrue(i['license_url'].startswith('https://creativecommons.org/'), i['id'])
            self.assertEqual(bool(i['attribution']), i['license'].startswith('CC-BY'), i['id'])

    def test_no_unregistered_audio_files(self):
        if not self.have_audio:
            self.skipTest('no local audio (fresh clone)')
        on_disk = {p.name for p in sfx_bank.SFX_DIR.glob('*.ogg')}
        self.assertEqual(on_disk, {i['file'] for i in self.reg.values()})

    def test_credits_only_for_used_ccby(self):
        cc0 = next(i['id'] for i in self.reg.values() if i['license'] == 'CC0-1.0')
        ccby = next(i['id'] for i in self.reg.values() if i['license'] == 'CC-BY-3.0')
        self.assertEqual(sfx_credits.credits_for([cc0]), '')
        self.assertIn(self.reg[ccby]['author'].split()[0], sfx_credits.credits_for([ccby]))
        with self.assertRaises(KeyError):
            sfx_credits.credits_for(['nope'])


if __name__ == '__main__':
    unittest.main()
