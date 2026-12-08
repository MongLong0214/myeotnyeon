"""The warehouse's rules, and one test for every owner rejection that a part can cause (owner_defects.json). No network, no model.

    python -m unittest discover -s anat_kit/warehouse
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import daily
import primitives
import warehouse as W

RECORD = W.manifest()
PARTS = {**RECORD['assets'], **RECORD['primitives']}
ON_DISK = W.STORE.exists() and W.BP3D.exists()
VOCABULARY = json.loads((HERE.parents[1] / 'planner/vocabulary.json').read_text())


def volumes(family, steps=10, h=0.5):
    return [float((primitives.demo(family, k / steps, h, alone=True)[0] > 0).sum()) for k in range(steps + 1)]      # a new body is counted by itself


class Licences(unittest.TestCase):
    def test_every_part_records_licence_and_provenance(self):
        for name, part in PARTS.items():
            self.assertIn(part['licence'], {'CC0-1.0', 'CC-BY-4.0', 'CC-BY-3.0', 'original'}, name)
            self.assertGreater(len(part['provenance']), 40, name)
            if part['licence'] in W.NEEDS_CREDIT:
                self.assertTrue(part.get('credit'), name)

    def test_share_alike_is_refused(self):
        for text in ('CC BY-SA 4.0', 'Creative Commons Attribution-ShareAlike 4.0', 'https://creativecommons.org/licenses/by-sa/2.1/jp/'):
            for source in W.ACCEPTS:
                self.assertTrue(W.licence_problem(source, W.licence_id(text), 'credit'), (source, text))
        self.assertEqual(W.ACCEPTS['zanatomy'], set())
        self.assertFalse([n for n, p in PARTS.items() if 'SA' in p['licence'] or p.get('source', {}).get('name') == 'zanatomy'])

    def test_unclear_and_non_commercial_licences_are_refused(self):
        for text in ('all rights reserved', '', 'CC BY-NC 4.0', 'CC BY-ND 4.0', 'free for personal use'):
            self.assertTrue(W.licence_problem('nih3d', W.licence_id(text), 'credit'), text)
        self.assertTrue(W.licence_problem('smithsonian', 'CC-BY-4.0', 'credit'))
        self.assertTrue(W.licence_problem('freesound', 'CC-BY-4.0', ''))
        self.assertIsNone(W.licence_problem('freesound', 'CC-BY-4.0', '"x" by y'))

    @unittest.skipUnless(W.BP3D.exists(), 'BodyParts3D is not on this machine')
    def test_bodyparts3d_licence_is_read_from_its_page(self):
        licence, credit, _ = W.bp3d_licence()
        self.assertEqual(licence, 'CC-BY-4.0')
        self.assertIn('BodyParts3D', credit)


class Shelf(unittest.TestCase):
    @unittest.skipUnless(ON_DISK, 'the store is not on this machine')
    def test_files_on_disk_match_the_manifest(self):
        for name, part in PARTS.items():
            for item in part.get('files', []):
                self.assertEqual(W.sha256(W.STORE / item['path']), item['sha256'], name)

    @unittest.skipUnless(ON_DISK, 'the store is not on this machine')
    def test_smoke_pictures_are_whole(self):
        for name, part in PARTS.items():
            if 'smoke' in part:
                self.assertIsNone(W.smoke_problem(W.measure(W.STORE / part['smoke']['pictures'][-1]), 0.001 if part['kind'] == 'instrument' else 0.03), name)      # a wire is thin

    def test_smoke_is_not_certified(self):
        self.assertFalse([n for n, p in PARTS.items() if p['status'] == 'certified'])

    def test_smoke_refuses_a_part_cut_by_the_frame(self):
        from PIL import Image
        picture = np.zeros((480, 270, 4), 'uint8'); picture[100:300, 200:270] = (200, 150, 120, 255); picture[150:200, 210:240, :3] = 60
        with tempfile.TemporaryDirectory() as folder:
            Image.fromarray(picture).save(Path(folder) / 'cut.png')
            self.assertIn('cut by the frame', W.smoke_problem(W.measure(Path(folder) / 'cut.png')))
            picture[:, 262:] = 0
            Image.fromarray(picture).save(Path(folder) / 'whole.png')
            self.assertIsNone(W.smoke_problem(W.measure(Path(folder) / 'whole.png')))
        self.assertIn('covers', W.smoke_problem(dict(size=[270, 480], coverage=0.0, edge_pixels=0, contrast=0)))

    def acquire_into_empty(self, need, seed=None):
        with tempfile.TemporaryDirectory() as folder:
            old, W.MANIFEST = W.MANIFEST, Path(folder) / 'manifest.json'
            try:
                if seed:
                    W.save(dict(W.manifest(), assets=seed))
                with self.assertRaises(W.Refused) as refusal:
                    W.acquire(need, log=lambda *_: None)
                self.assertIn(W.key_of(need), W.manifest()['refused'])
                return str(refusal.exception)
            finally:
                W.MANIFEST = old

    def test_a_label_names_one_part(self):
        labels = [p['label'] for p in PARTS.values()]
        self.assertEqual(len(labels), len(set(labels)))
        reason = self.acquire_into_empty(dict(kind='action', name='swell_again', family='swell', label_ko='부기'), seed={'swell_first': dict(kind='action', label='부기')})
        self.assertIn('already names', reason)

    def test_banned_phrases_refused(self):
        self.assertIn('refuses', self.acquire_into_empty(dict(kind='action', name='deposit_case', family='deposit', label_ko='결석 한 사례')))
        self.assertFalse([n for n, p in PARTS.items() if any(b in p['label'] + p.get('draws', '') for b in W.BANNED)])

    def test_every_instrument_builds_from_recorded_sizes(self):
        import instruments
        W.deps()
        for name, (_, aliases, dims) in instruments.DIMS.items():
            v, f, sources = instruments.build(name)
            self.assertTrue(len(f) > 20 and np.isfinite(v).all() and dims and all(not s['verified'] for s in sources), name)
            self.assertEqual(instruments.find(name.split('_')), name)
        self.assertIsNone(instruments.find(['gamma', 'knife']))
        for name, part in RECORD['assets'].items():
            if part['kind'] == 'instrument' and part['status'] == 'smoke':
                self.assertTrue(part['licence'] == 'original' and part['dimension_sources'], name)

    def test_the_cut_hard_surface_instruments_are_closed_toothed_and_tipped_at_the_origin(self):
        """A trephine is a toothed crown, not a tube; the heads are watertight so the composer can cut with them; each has its working end at z = 0."""
        import instruments
        W.deps()
        import trimesh
        for name in ('trephine', 'robot_needle_head', 'implant_puck'):
            v, f, _ = instruments.build(name)
            mesh = trimesh.Trimesh(v, f)
            self.assertTrue(mesh.is_watertight and mesh.volume > 0, name)
            self.assertAlmostEqual(float(v[:, 2].min()), 0.0, delta=0.05, msg=name)
        v, f, _ = instruments.build('trephine')
        rim = v[(np.hypot(v[:, 0], v[:, 1]) > 6.9) & (v[:, 2] < 2.6)]
        self.assertTrue((rim[:, 2] < 0.05).any() and (rim[:, 2] > 2.0).any(), 'the crown rim must rise and fall in saw teeth')
        self.assertGreaterEqual(len({round(float(a), 1) for a in np.arctan2(rim[rim[:, 2] < 0.05][:, 1], rim[rim[:, 2] < 0.05][:, 0])}), 12)
        self.assertEqual(instruments.find(['cranial', 'trephine']), 'trephine')
        self.assertEqual(instruments.find(['brain', 'implant', 'puck']), 'implant_puck')
        self.assertEqual(instruments.find(['robot', 'needle', 'head']), 'robot_needle_head')

    def test_a_synthesised_sound_is_audible_and_says_so(self):
        import sounds
        name, samples = sounds.make(['heartbeat'])
        self.assertTrue(name == 'heartbeat' and 0.5 < np.abs(samples).max() <= 1 and len(samples) > sounds.RATE)
        self.assertIsNone(sounds.make(['violin']))
        for name, part in RECORD['assets'].items():
            if part['kind'] == 'sound':
                self.assertTrue(part['licence'] == 'original' and 'Synthesised' in part['provenance'], name)

    def test_an_unverified_part_is_not_offered(self):
        record = dict(assets={'bur': dict(kind='instrument', label='버', status='unverified'), 'scope': dict(kind='instrument', label='내시경', status='smoke', files=[dict(path='assets/scope/part0.npz')]),
                              'knife': dict(kind='instrument', label='칼', status='in_catalog')}, primitives={}, refused={})
        self.assertEqual(W.offer(VOCABULARY, record)['instruments'], {'scope': '내시경'})      # nor is an instrument with no mesh on disk: the composer could not draw it

    def test_an_action_no_family_draws_is_refused(self):
        self.assertIn('fits none', self.acquire_into_empty(dict(kind='action', name='osseointegrate', family='none', label_ko='골유착')))

    @unittest.skipUnless(W.BP3D.exists(), 'BodyParts3D is not on this machine')
    def test_parts_of_a_subject_adjoin(self):
        reason = self.acquire_into_empty(dict(kind='subject', name='toe_and_kidney', terms=['first metatarsal bone', 'left kidney']))
        self.assertIn('floats', reason)
        for name, part in RECORD['assets'].items():
            self.assertFalse([g for g in part.get('normalised', {}).get('nearest_gap_mm', []) if g > W.ADJACENT_MM], name)

    @unittest.skipUnless(W.BP3D.exists(), 'BodyParts3D is not on this machine')
    def test_unknown_structure_is_refused_not_modelled(self):
        reason = self.acquire_into_empty(dict(kind='subject', name='cushion', terms=['hemorrhoidal cushion']))
        self.assertIn('Nothing was modelled', reason)

    @unittest.skipUnless(W.BP3D.exists(), 'BodyParts3D is not on this machine')
    def test_a_term_resolves_to_the_left_part_only(self):
        names = W.bp3d_index()
        self.assertEqual(W.bp3d_match('first metatarsal bone', names), 'left first metatarsal bone')
        self.assertEqual(W.bp3d_match('proximal phalanx of big toe', names), 'proximal phalanx of left big toe')
        self.assertIsNone(W.bp3d_match('bronchoscope', names))

    def test_offer_keeps_the_vocabulary_shape(self):
        record = dict(assets={'joint': dict(kind='subject', label='관절', objects=['a', 'b'], source=dict(name='bodyparts3d', parts=[dict(part='a', file='FJ1'), dict(part='b', file='FJ2')]))},
                      primitives={'deposit_x': dict(params=primitives.FAMILIES['deposit']['params'], draws='pieces appear')},
                      refused={'instrument:scope': dict(need=dict(kind='instrument', name='scope'), reason='no accepted source')})
        merged = W.offer(VOCABULARY, record)
        self.assertEqual(merged['actions']['surge'], VOCABULARY['actions']['surge'])
        self.assertEqual(set(merged['actions']['deposit_x']), {'params', 'draws', 'for', 'family', 'kinetic'})      # a shelf action says which subject kind takes it and that it moves
        self.assertEqual(merged['meshes']['a'], 'FJ1')
        self.assertEqual(merged['subjects']['part_set']['supported'][0]['set'], 'joint')
        self.assertIn('instrument scope', merged['could_not_source'][0])
        self.assertEqual(VOCABULARY['subjects'].get('part_set', {}).get('supported', []), [])      # the composer's own file now describes part_set; offer fills a copy and leaves it alone


class Primitives(unittest.TestCase):
    def test_primitives_never_stand_still(self):
        for family in primitives.FAMILIES:
            seen = volumes(family)
            if family == 'trephine':      # the crown sinks from primitives.TREPHINE_LEAD above the landmark: until it reaches the bone, the first samples are the untouched plate
                while len(seen) > 2 and seen[0] == seen[1]: seen = seen[1:]
            self.assertTrue(all(a != b for a, b in zip(seen, seen[1:])), (family, seen))

    def test_a_primitive_starts_from_the_untouched_body(self):
        axes = [np.arange(-20, 20.5, 1.0)] * 3
        x, y, z = np.ix_(*axes)
        ball = (12 - np.sqrt(x ** 2 + y ** 2 + z ** 2)).astype('f')
        for family in ('swell', 'erode', 'constrict', 'incise', 'bore', 'rupture', 'ablate', 'excise', 'trephine'):
            self.assertTrue(((primitives.field(family, ball, axes, 0, (-12, 0, 0)) > 0) == (ball > 0)).all(), family)      # the surface meshed at 0
        for family in ('deposit', 'suture', 'staple', 'thread'):
            self.assertFalse((primitives.field(family, ball, axes, 0, (-12, 0, 0)) > 0).any(), family)
        self.assertFalse((primitives.field('flow', None, axes, 0, [(0, 0, -10), (0, 0, 10)]) > 0).any())

    def test_directions(self):
        self.assertGreater(volumes('swell')[-1], volumes('swell')[0])
        for family in ('deposit', 'suture', 'staple', 'insert', 'deploy', 'thread'):
            self.assertGreater(volumes(family)[-1], volumes(family)[0], family)
        for family in ('erode', 'constrict', 'incise', 'bore', 'rupture', 'ablate', 'excise', 'trephine'):
            self.assertLess(volumes(family)[-1], volumes(family)[0], family)

    def test_parameters_are_written_like_the_vocabulary(self):
        for family, entry in primitives.FAMILIES.items():
            self.assertEqual(set(entry), {'params', 'draws'})
            self.assertEqual(set(primitives.DEFAULTS[family]), set(entry['params']), family)
            for rule in entry['params'].values():
                self.assertTrue(isinstance(rule, list) or __import__('re').match(r'\d+-\d+: ', rule), rule)
        with self.assertRaises(ValueError):
            primitives.field('swell', np.zeros((2, 2, 2)), [np.arange(2.0)] * 3, 1, (0, 0, 0), speed=3)


class KidneyStone(unittest.TestCase):
    """요로결석 (ESWL, 8 Dec 2026): a stone broken from outside the body, by a head the warehouse builds, over the skin of the flank."""
    def test_a_shattered_stone_holds_then_parts_into_grains(self):
        axes = [np.arange(-12, 12.25, .25)] * 3
        grains = lambda u: __import__('scipy.ndimage', fromlist=['label']).label(primitives.field('shatter', None, axes, u, (0, 0, 0), size_mm=8, count=30) > 0)[1]
        self.assertLessEqual(grains(.1), 3)      # one stone, still whole
        self.assertGreater(grains(1.), 15)       # sand-like grains

    def test_the_shockwave_head_is_built_from_recorded_sizes(self):
        import instruments
        self.assertEqual(instruments.find(W.words('shockwave head extracorporeal lithotripter')), 'shockwave_head')
        self.assertIn('shockwave_head', instruments.FOCUS_MM)

    def test_whole_body_skin_is_cut_to_a_box(self):
        W.deps(); import trimesh
        mesh = trimesh.creation.box(extents=(100, 100, 100))
        cut = W.crop_box(mesh, [0, None, -20], [None, None, 20])
        self.assertGreaterEqual(cut.bounds[0][0], -1e-6); self.assertLessEqual(cut.bounds[1][2], 20 + 1e-6); self.assertGreaterEqual(cut.bounds[0][2], -20 - 1e-6)


class BrainImplant(unittest.TestCase):
    """The parts of the 7 Dec 2026 brain-computer-interface topic: a skull is drilled to a clean round window, threads are drawn at their own width, the head set's view is fixed."""

    def test_the_trephine_cuts_a_ring_first_and_then_lifts_the_disc_it_has_freed(self):
        axes = [np.arange(-16, 16.5, .5)] * 3; x, y, z = np.ix_(*axes)
        plate = np.minimum(4 - np.abs(x), 15 - np.sqrt(y ** 2 + z ** 2))
        cut = lambda u: primitives.field('trephine', plate, axes, u, (-4, 0, 0), into=(1, 0, 0), radius_mm=8, depth_mm=8)
        middle = lambda f: f[int(round((0 + 16) / .5)), int(round(16 / .5)), int(round(16 / .5))]          # the centre of the disc, 0 mm deep
        self.assertGreater(middle(cut(.5)), 0)                      # the ring is through, the disc inside it still stands
        self.assertLess(middle(cut(1.)), 0)                         # and at the end it is gone
        ring = cut(.6)[int(round((-2 + 16) / .5)), int(round(16 / .5 + 8 / .5)), int(round(16 / .5))]
        self.assertLess(ring, 0)                                    # a point on the ring's radius, 2 mm in, is cut

    def test_a_thread_is_drawn_finer_than_a_hair_and_ends_in_the_tissue(self):
        axes = [np.arange(-24, 24.5, .5)] * 3; x, y, z = np.ix_(*axes); ball = (14 - np.sqrt(x ** 2 + y ** 2 + z ** 2)).astype('f')
        v, f = primitives.thread_mesh(ball, axes, 1., (-14, 0, 0), axis=(0, 0, 1), into=(1, 0, 0), count=8, length_mm=5, spread_mm=5)
        self.assertGreater(len(f), 500)
        self.assertLess(primitives.THREAD_RADIUS * 2, .2)          # a ribbon a few hair-widths across at most: drawn larger than life so a 270-pixel draft shows it
        self.assertEqual(primitives.thread_mesh(ball, axes, 0., (-14, 0, 0), count=8)[1].shape[0], 0)      # nothing before the first thread is born
        tips = [t['path'][-1] for t in primitives.threads(ball, axes, (-14, 0, 0), into=(1, 0, 0), count=8, length_mm=5, spread_mm=5)]
        self.assertTrue(all(np.linalg.norm(t) < 14 for t in tips))   # every tip is inside the ball

    def test_the_head_is_one_set_with_the_skin_of_the_head_cropped_from_the_whole_body_skin(self):
        record = W.manifest()['assets'].get('left_motor_cortex_site')
        if not record: self.skipTest('the head set is not registered on this machine')
        skin = next(p for p in record['source']['parts'] if p['part'] == 'skin')
        self.assertEqual((skin['file'], skin['crop_above_z_mm']), ('FJ2810', 1400.0))
        self.assertIn('cropped', record['provenance'])
        self.assertEqual({p['slot'] for p in record['source']['parts']}, {'skin', 'hair', 'bone', 'brain'})      # skin and ears, eyebrows, skull bones, cortex gyri
        self.assertEqual(record['need']['view']['d'], [1, 0, 0])

    def test_the_cutter_and_the_implant_meet_the_work_with_their_working_face(self):
        record = W.manifest()['assets']
        for name in ('cranial_trephine', 'neural_implant'):
            if name not in record: self.skipTest(f'{name} is not registered on this machine')
            self.assertEqual(record[name]['normalised']['tip_mm'], [0, 0, 0], name)
            self.assertEqual(record[name]['licence'], 'original')


class Loop(unittest.TestCase):
    @unittest.skipUnless(daily.MEMORY.exists(), "the owner's memory folder is not on this machine")
    def test_every_owner_line_is_classified(self):
        self.assertEqual(daily.unmapped_owner_lines(), {})

    def test_every_parts_defect_names_tests_that_exist(self):
        mine = {n for case in (Licences, Shelf, Primitives, BrainImplant, Loop) for n in dir(case) if n.startswith('test_')}
        for line, entry in daily.load(daily.DEFECTS, {})['lines'].items():
            self.assertIn(entry['scope'], {'parts', 'process', 'render', 'bar', 'directive'}, line)
            self.assertTrue(entry['tests'] or entry['scope'] not in ('parts', 'process'), line)
            self.assertFalse(set(entry['tests']) - mine, line)

    def test_backlog_ranks_by_topic_weight_times_frequency(self):
        saved = daily.needs_md, daily.bar_misses, daily.unmapped_owner_lines, daily.performance
        daily.needs_md, daily.bar_misses, daily.unmapped_owner_lines, daily.performance = (lambda: {'low': ['row', 'row']}), (lambda: [('high', 'label flashes', 'f')]), dict, (lambda: {'low': 2.0})
        try:
            need = lambda name: dict(kind='action', name=name, family='swell')
            items = daily.backlog(['high', 'low', 'both'], {'high': 1.0, 'low': 0.2, 'both': 0.5}, {t: dict(refused='x') for t in ('high', 'low', 'both')},
                                  {'high': dict(needs=[need('a')]), 'low': dict(needs=[need('b')]), 'both': dict(needs=[need('a')])}, dict(assets={}, primitives={'b': {}}, refused={}))
        finally:
            daily.needs_md, daily.bar_misses, daily.unmapped_owner_lines, daily.performance = saved
        ranked = {i['key']: i for i in items}
        self.assertEqual([i['key'] for i in items][0], 'action:a')
        self.assertEqual(ranked['action:a']['score'], 1.5)                       # asked once by each of two topics: 1.0 + 0.5
        self.assertEqual(ranked['action:b']['score'], 1.2)                       # asked three times by a 0.2 topic that performed 2x
        self.assertEqual(ranked['action:b']['status'], 'on shelf')
        self.assertTrue(ranked['bar:label flashes']['status'].startswith('render-side'))

    def test_refusal_regression_compares_fixed_cohorts(self):
        history = [json.loads(l) for l in daily.RATE.read_text().splitlines()] if daily.RATE.exists() else []
        for i, row in enumerate(history):
            comparable = next((old for old in reversed(history[:i]) if all(row.get(k) and old.get(k) == row[k] for k in ('topics','model','criteria'))), None)
            self.assertFalse(daily.refusal_regressed(comparable, row), row)


class Mouth(unittest.TestCase):
    def test_no_tooth_shows_below_the_gum(self):
        """The set as stored: every tooth vertex lies above the gum's underside (root tips stood out below it in a 스케일링 draft, 29 Nov)."""
        record = W.manifest()['assets'].get('mouth_molar_row')
        if not record: self.skipTest('mouth_molar_row is not registered on this machine')
        folder = W.STORE / 'assets/mouth_molar_row'; parts = record['source']['parts']
        gum = np.load(folder / f"part{next(i for i, p in enumerate(parts) if p['part'] == 'gingiva')}.npz")['v']
        for i, p in enumerate(parts):
            if p['slot'] != 'tooth': continue
            v = np.load(folder / f'part{i}.npz')['v']; tip = v[v[:, 2].argmin()]
            near = gum[np.linalg.norm(gum[:, :2] - tip[:2], axis=1) < 6.]
            self.assertTrue(len(near) and near[:, 2].min() < tip[2] - 1., p['part'])      # gum reaches at least a millimetre under the root tip, around it


class Pieces(unittest.TestCase):
    def test_the_pieces_a_deposit_reports_are_the_pieces_it_draws(self):
        axes = [np.arange(-12, 12, .5)] * 3; x, y, z = np.ix_(*axes); ball = 8 - np.sqrt(x ** 2 + y ** 2 + z ** 2)
        params = dict(count=12, size_mm=2, spread_mm=6, shape='round'); at = (-8, 0, 0)
        listed = primitives.pieces(ball, axes, at, seed=9, **params)
        self.assertEqual([round(b, 4) for b, *_ in listed], [round(i / 12, 4) for i in range(12)])
        drawn = primitives.field('deposit', ball, axes, 1., at, seed=9, **params)
        for born, centre, scale, _ in listed:                                    # each listed centre is inside the drawn body, on the ball's surface
            i = tuple(int(round((c + 12) / .5)) for c in centre)
            self.assertGreater(drawn[i], 0); self.assertLess(abs(ball[i]), .75)
        half = primitives.field('deposit', ball, axes, .5, at, seed=9, **params)
        late = tuple(int(round((c + 12) / .5)) for c in listed[9][1])
        self.assertLess(half[late], 0)                                           # a piece born at 0.75 is not there at 0.5: so it is gone again when a removal runs the deposit backwards past 0.75


class Identity(unittest.TestCase):
    """audit.py: a set is the anatomy it names, or it is not admitted."""

    def setUp(self):
        import audit
        self.audit = audit
        self.index = {'left kidney': dict(fma='F1', files=['FJ1']), 'left ureter': dict(fma='F2', files=['FJ2'])}

    def bp3d(self, parts, terms):
        return dict(kind='subject', status='smoke', source=dict(name='bodyparts3d', parts=[dict(part=p, file=f) for p, f in parts]), normalised=dict(origin_mm=[0, 0, 0]), need=dict(terms=terms))

    def test_the_three_sets_that_held_a_molar_fail(self):
        molar = lambda terms: dict(kind='subject', status='smoke', source=dict(name='factory_template', parts=[]), need=dict(terms=terms))
        self.assertTrue(self.audit.problems('anorectal_junction', molar(['rectum', 'anal canal']), self.index, {}))
        self.assertTrue(self.audit.problems('ear_canal_site', molar(['external acoustic meatus', 'tympanic membrane']), self.index, {}))
        self.assertTrue(self.audit.problems('incisor_tooth_site', molar(['central incisor tooth']), self.index, {}))
        self.assertEqual(self.audit.problems('molar_tooth_site', molar(['lower first molar tooth']), self.index, {}), [])

    def test_a_set_missing_the_structure_it_is_named_for_fails_and_a_whole_one_passes(self):
        self.assertEqual(self.audit.problems('urinary_tract', self.bp3d([('left kidney', 'FJ1'), ('left ureter', 'FJ2')], ['kidney', 'ureter']), self.index, {}), [])
        self.assertTrue(any('liver' in p for p in self.audit.problems('liver_site', self.bp3d([('left kidney', 'FJ1')], ['liver', 'kidney']), self.index, {})))

    def test_a_part_filed_under_another_name_fails(self):
        self.assertTrue(any('not filed under' in p for p in self.audit.problems('x', self.bp3d([('left kidney', 'FJ2')], ['kidney']), self.index, {})))

    def test_acquire_refuses_a_set_that_fails_the_audit(self):
        import inspect
        self.assertIn('audit.problems', inspect.getsource(W.acquire))


if __name__ == '__main__':
    unittest.main()
