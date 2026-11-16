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


class FetchAndCredits(unittest.TestCase):
    def test_hash_verification_and_idempotent_skip(self):
        import hashlib, tempfile
        from factory.lib import sfx_fetch
        with tempfile.TemporaryDirectory() as t:
            src, out = Path(t) / 'a.ogg', Path(t) / 'out'
            out.mkdir(); src.write_bytes(b'OggS-fixture')
            h = hashlib.sha256(b'OggS-fixture').hexdigest()
            item = dict(id='x', file='x.ogg', source_sha256=h, file_sha256=h)
            self.assertFalse(sfx_fetch.present(item, out))
            sfx_fetch.install(item, src, out)
            self.assertTrue(sfx_fetch.present(item, out))
            with self.assertRaises(ValueError):
                sfx_fetch.install(dict(item, source_sha256='0' * 64), src, out)

    def test_append_credits_only_when_ccby_used(self):
        reg = sfx_bank.load_registry()
        cc0 = next(i['id'] for i in reg.values() if i['license'] == 'CC0-1.0')
        ccby = next(i['id'] for i in reg.values() if i['license'] == 'CC-BY-4.0')
        self.assertEqual(sfx_credits.append_credits('설명', [{'sfx': cc0}, {'file': 'x'}]), '설명')
        out = sfx_credits.append_credits('설명\n', [{'sfx': ccby}])
        self.assertTrue(out.startswith('설명\n\nSound effects (CC BY):'))


    def test_meta_builder_appends_block_exactly_once(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from make import sfx_credits_for_meta
        reg = sfx_bank.load_registry()
        ccby = next(i['id'] for i in reg.values() if i['license'] == 'CC-BY-3.0')
        cc0 = next(i['id'] for i in reg.values() if i['license'] == 'CC0-1.0')
        out = sfx_credits_for_meta('설명', [{'sfx': ccby}])
        self.assertEqual(out.count('Sound effects (CC BY):'), 1)
        self.assertEqual(sfx_credits.append_credits(out, [{'sfx': ccby}]), out)
        self.assertEqual(sfx_credits_for_meta('설명', [{'sfx': cc0}]), '설명')
        self.assertEqual(sfx_credits_for_meta('설명', []), '설명')


if __name__ == '__main__':
    unittest.main()
