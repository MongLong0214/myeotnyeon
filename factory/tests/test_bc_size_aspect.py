"""Per-animal size with the long-body aspect correction (CTO 11-20): share = max(box area, ASPECT_K x longest_axis^2), bar unchanged.
Calibration constraints:
 (a) bc007, bc008, bc009v3 keep their verdict (PASS);
 (b) bc005v2 (rejected by eye: animals too small) still FAILS;
 (c) a flat box at bc005v3's old failing croc area (0.050 of the frame) passes the opening bar only with a longest axis >= 0.55.
  .venv/bin/python -m pytest factory/tests/test_bc_size_aspect.py -q"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from factory.shorts import bc_gates as G  # noqa: E402

PKG = Path('/Users/isaac/projects/verdict-kr/work/upload/pkg')


def flat_box(axis, area=0.050):
    """a box `axis` of the frame width wide whose area share is `area` (in canvas px)"""
    w = axis * G.W
    h = area * G.W * G.H / w
    return (0, 0, w, h)


def verdict(q):
    P = PKG / f'{q}_B'
    if not (P / 'mask.mp4').exists():
        return None
    c = json.loads((P / 'case.json').read_text())
    bx = G.animal_boxes(G.mask_cols(P / 'mask.mp4'))
    fx = json.loads((P / 'fx_events.json').read_text()) if (P / 'fx_events.json').exists() else {}
    return not G.size_errors(bx, c, G.exempt_frames(c, len(bx), fx.get('inserts', [])))


def test_c_flat_box_needs_a_long_axis():
    assert G.size_share(flat_box(0.55)) >= G.OPEN_BOX_MIN
    assert G.size_share(flat_box(0.50)) < G.OPEN_BOX_MIN


def test_compact_box_reads_as_its_area():
    w, h = .3 * G.W, .25 * G.H
    assert abs(G.size_share((0, 0, w, h)) - .3 * .25) < 1e-9


def test_a_good_packages_keep_pass():
    for q in ('bc007', 'bc008', 'bc009v3'):
        v = verdict(q)
        assert v in (True, None), q


def test_b_rejected_bc005v2_still_fails():
    v = verdict('bc005v2')
    assert v in (False, None)
