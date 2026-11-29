"""Is every mesh set on the shelf the anatomy its name says?

    python anat_kit/warehouse/audit.py [--mark]      # one line per set; --mark sets the failures to status unverified with the reason

Three checks, none of them a model's opinion:
  source   each part's file is filed under that part's name in the BodyParts3D index (or, for a set taken from the cavity
           film, the set is a dental one: its need names a tooth, gum or jaw);
  box      each stored part, moved back by the set's origin, lies inside its source file's bounding box (2 mm slack);
  name     every anatomical term the set was asked for shares a word with a part it holds.
Written after three sets named for the anal canal, the ear canal and an incisor were found to hold a molar (29 Nov 2026).
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'composer'))
import warehouse as W

DENTAL = {'tooth', 'teeth', 'molar', 'premolar', 'incisor', 'canine', 'enamel', 'dentin', 'gingiva', 'gum', 'mandible', 'jaw', 'mouth'}
SMALL = {'of', 'the', 'left', 'right', 'and', 'part', 'site', 'organ'}


def problems(name, rec, index, boxes):
    out = []; need = rec.get('need') or {}; asked = [t for t in need.get('terms') or []]
    if rec['source']['name'] == 'factory_template':
        words = set(W.words(' '.join(asked + [name.replace('_', ' ')])))
        if not words & DENTAL: out.append(f'source: taken from the cavity film (a molar) but asked for as {asked or name}')
        if 'incisor' in words or 'canine' in words: out.append('source: the cavity film holds a first molar, not the tooth named')
        return out
    folder = W.STORE / 'assets' / name; origin = np.array(rec['normalised'].get('origin_mm', [0, 0, 0]), float)
    for i, part in enumerate(rec['source']['parts']):
        if part['file'] not in index.get(part['part'], {}).get('files', []): out.append(f"source: {part['file']} is not filed under {part['part']!r}")
        path = folder / f'part{i}.npz'
        if path.exists() and part['file'] in boxes:
            v = np.load(path)['v'] + origin; lo, hi = np.array(boxes[part['file']])
            if (v.min(0) < lo - 2).any() or (v.max(0) > hi + 2).any(): out.append(f"box: {part['part']} lies outside {part['file']}'s box")
    held = set(W.words(' '.join(p['part'] for p in rec['source']['parts']))) - SMALL
    for term in asked:
        if not (set(W.words(term)) - SMALL) & held: out.append(f'name: asked for {term!r}; no part of the set carries any of its words')
    return out


def run(mark=False, quiet=True):
    import parts
    record = W.manifest(); index = W.bp3d_index(); boxes = parts.bp3d_boxes(); failed = {}
    for name, rec in record['assets'].items():
        if rec['kind'] != 'subject': continue
        found = problems(name, rec, index, boxes)
        if not quiet: print(('FAIL ' if found else 'ok   ') + name + ((' [' + rec['status'] + ']') if rec.get('status') == 'unverified' else '') + ''.join('\n       ' + f for f in found))
        if found: failed[name] = found
    if mark:
        for name, found in failed.items():
            record['assets'][name]['status'] = 'unverified'; record['assets'][name]['audit'] = found
        W.save(record)
    return failed


if __name__ == '__main__':
    sys.exit(1 if run('--mark' in sys.argv, quiet=False) else 0)
