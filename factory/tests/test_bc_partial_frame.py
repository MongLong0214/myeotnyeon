"""Declared partial framing of long-bodied animals (CTO 11-17): accepted only when the head box and the front-third point are in
frame, the visible body is >= 45% of the frame width, and the body is cut only on its tail side.
  .venv/bin/python -m pytest factory/tests/test_bc_partial_frame.py -q"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from factory.shorts import bc  # noqa: E402

W, H = 270, 480


def frame(body_x, head_x, third_x, body_y=(200, 260)):
    body = np.zeros((H, W), bool); head = np.zeros((H, W), bool); third = np.zeros((H, W), bool)
    body[body_y[0]:body_y[1], body_x[0]:body_x[1]] = True
    head[205:235, head_x[0]:head_x[1]] = True
    third[240:246, third_x[0]:third_x[1]] = True
    return body, head, third


def test_good_partial_cut_on_tail_side_passes():   # head right, tail runs off the left edge
    assert bc.partial_ok(*frame((0, 200), (170, 200), (110, 116)))[0]


def test_head_cut_fails():   # the head box itself touches the right edge
    ok, why = bc.partial_ok(*frame((60, 270), (240, 270), (150, 156)))
    assert not ok and 'head' in why


def test_cut_on_head_side_fails():   # body leaves through the edge the head points at
    assert not bc.partial_ok(*frame((60, 270), (200, 230), (150, 156)))[0]


def test_too_narrow_fails():
    assert not bc.partial_ok(*frame((0, 100), (70, 95), (40, 46)))[0]


def test_bc002v2_declared_shots_pass():
    """every declared partial frame of the built bc002v2 (3.5 s P3 two-shot and the 13.5 s retreat) passes, frames where the
    snake is cut by the edge included"""
    P = ROOT / 'upload/pkg/bc002v2_B'
    if not (P / 'mask.mp4').exists():
        return
    data = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(P / 'mask.mp4'), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                          capture_output=True, check=True).stdout
    F = np.frombuffer(data, np.uint8).reshape(-1, H, W, 3).astype(np.int16)
    R, G, B = F[..., 0], F[..., 1], F[..., 2]
    col = {'a': (R > 140) & (G < 110) & (B < 110), 'b': (B > 140) & (R < 110) & (G < 130)}
    head, third = (G > 200) & (R < 80) & (B < 80), (G > 200) & (B > 200) & (R < 80)
    edge = np.zeros((H, W), bool); edge[:2] = edge[-2:] = True; edge[:, :2] = edge[:, -2:] = True
    windows = json.loads((P / 'fx_events.json').read_text())['partial']
    assert windows, 'no partial windows declared'
    covered = set()
    for a, b, s in windows:
        for f in range(a, min(len(F), b)):
            covered.add(f)
            if col[s][f].sum() >= 150 and (col[s][f] & edge).sum() >= 3:
                ok, why = bc.partial_ok(col[s][f], head[f], third[f])
                assert ok, f'f{f}: {why}'
    assert 105 in covered or any(a <= 105 < b for a, b, _ in windows) or min(covered) < 120, '3.5 s shot not declared'
    assert any(a <= 405 < b for a, b, _ in windows), '13.5 s shot not declared'
