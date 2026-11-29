"""python anat_kit/gates/test_blood.py"""
import json
import unittest

import numpy as np

import blood

REF = json.loads(blood.REFERENCE.read_text())


def frame(bgr, patch=None, share=0.):
    f = np.zeros((480, 270, 3), np.uint8); f[:] = bgr
    if patch is not None: f[:int(480 * share)] = patch
    return f


class Mask(unittest.TestCase):
    def test_pooled_blood_counts_and_pink_tissue_skin_and_captions_do_not(self):
        self.assertGreater(blood.mask(frame((10, 10, 130))).mean(), .99)             # dark saturated red
        for name, bgr in (('pink mucosa', (150, 160, 225)), ('skin', (110, 150, 205)), ('amber caption', (60, 190, 250)), ('drape', (90, 70, 20)), ('bone', (150, 200, 220))):
            self.assertLess(blood.mask(frame(bgr)).mean(), .01, name)

    def test_a_frame_one_fifth_blood_is_over_the_peak_cap_and_one_tenth_is_under(self):
        self.assertGreater(blood.mask(frame((150, 160, 225), (10, 10, 130), .2)).mean(), REF['limits']['peak'])
        self.assertLess(blood.mask(frame((150, 160, 225), (10, 10, 130), .1)).mean(), REF['limits']['peak'])


class Cap(unittest.TestCase):
    def test_the_cap_is_under_the_surgery_masters_and_over_the_cleanest_master(self):
        m, cap = REF['masters'], REF['limits']
        for name in ('anat_wisdom/final_surgery_v3.mp4', 'anat_trach/trach_master_v1.mp4', 'anat_ingrown/ingrown_master_v1.mp4'):
            self.assertTrue(m[name]['share'] > cap['share'] and m[name]['peak'] > cap['peak'], name)
        self.assertTrue(m['anat_rootcanal/rootcanal_final.mp4']['share'] < cap['share'] and m['anat_rootcanal/rootcanal_final.mp4']['peak'] < cap['peak'])

    def test_the_first_part_set_drafts_would_have_been_refused(self):
        for name in ('implant', 'gout'):
            self.assertGreater(REF['factory_drafts'][name]['peak'], REF['limits']['peak'])


if __name__ == '__main__':
    unittest.main()
