import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import load

CAT = json.loads((HERE / 'catalog.json').read_text())
MANIFEST = json.loads((HERE / 'reference_manifest.json').read_text())


class Library(unittest.TestCase):
    def test_every_asset_records_licence_and_provenance(self):
        for name, asset in CAT['assets'].items():
            self.assertTrue(asset.get('licence'), name)
            self.assertGreater(len(asset.get('provenance', '')), 40, name)
            if asset['licence'].startswith('CC BY'):
                self.assertTrue(asset['status'] == 'missing' or asset.get('credit'), name)

    def test_certified_means_the_realism_gate_passed(self):
        for name, asset in CAT['assets'].items():
            if asset['status'] == 'certified':
                self.assertTrue(asset['realism'] and asset['realism']['pass'] and not asset['realism']['errors'], name)
            self.assertIn(asset['status'], ('certified', 'candidate', 'missing'), name)

    def test_production_refuses_uncertified_assets_and_measurement_flags_them(self):
        waiting = [n for n, a in CAT['assets'].items() if a['status'] != 'certified']
        if waiting:
            with self.assertRaises(PermissionError):
                load.require(waiting[:1])
            self.assertEqual(load.require(waiting[:1], measure=True)[1], waiting[:1])
        with self.assertRaises(ValueError):
            load.require(['swept_ellipse_scalpel'], measure=True)

    def test_every_dimension_names_its_source(self):
        for name, asset in CAT['assets'].items():
            if asset['kind'] == 'instrument':
                self.assertTrue(asset['dimension_sources'], name)
                for row in asset['dimension_sources']:
                    self.assertTrue(row['source'] and isinstance(row['verified'], bool), name)

    def test_reference_photographs_are_openly_licensed(self):
        for title, row in MANIFEST.items():
            self.assertRegex(row['licence'].lower(), r'^(cc0|public domain|pd|cc by(-sa)? \d)', title)
            self.assertNotRegex(row['licence'].lower(), r'nc|nd', title)
            self.assertEqual(len(row['sha256']), 64)


if __name__ == '__main__':
    unittest.main()
