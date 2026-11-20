"""Camera rate (owner 11-18 pace 2): inside one shot the drawn subjects may not jump in size from one frame to the next; a 3-frame
zoom-out-and-back (bc005v3 f415-418) is read by the post gate as two cuts and must fail before the render.
  .venv/bin/python -m pytest factory/tests/test_bc_camera_rate.py -q"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.shorts import bc  # noqa: E402


def track(sizes):
    return [{'a': (500 - s / 2, 900 - s / 2, 500 + s / 2, 900 + s / 2)} for s in sizes]


def test_three_frame_zoom_jump_fails():
    s = [400] * 10 + [220, 220, 220] + [400] * 10   # out at 10, back at 13 (bc005v3 415-418)
    assert bc.camera_jumps(track(s), cuts=[], n=len(s)) == [10, 13]


def test_eased_zoom_passes():
    s = [400 * (.94 ** min(i, 10)) for i in range(20)]   # 6 % per frame (Film.tsx CAM_ZRATE)
    assert bc.camera_jumps(track(s), cuts=[], n=len(s)) == []


def test_a_real_cut_is_not_a_jump():
    s = [400] * 10 + [200] * 10
    assert bc.camera_jumps(track(s), cuts=[10], n=len(s)) == []


def test_camera_zoom_series():
    z = [1.0] * 10 + [.7, .7, .7] + [1.0] * 5
    assert bc.camera_jumps_z(z, cuts=[]) == [10, 13]
    assert bc.camera_jumps_z([1.0 * 1.06 ** i for i in range(12)], cuts=[]) == []
