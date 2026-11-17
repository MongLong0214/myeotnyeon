"""A build never writes into a package that passed review (CTO_PASS*) or has an upload ledger entry (coordinator 11-18).
  .venv/bin/python -m pytest factory/tests/test_pkg_lock.py -q"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from factory import make_short as M  # noqa: E402


def _tmp():
    d = Path(tempfile.mkdtemp())
    (d / 'upload/pkg').mkdir(parents=True)
    return d


def test_cto_pass_locks():
    d = _tmp(); P = d / 'upload/pkg/bc009v2_B'; P.mkdir()
    (P / 'CTO_PASS.txt').write_text('ok')
    assert 'CTO-passed' in M.package_locked(P, ledger=d / 'none.json')


def test_ledger_entry_locks():
    d = _tmp(); P = d / 'upload/pkg/bc006v3_B'; P.mkdir()
    lg = d / 'ledger.json'
    lg.write_text(json.dumps({'entries': [{'pkg': 'upload/pkg/bc006v3_B', 'video_id': '30pqPxHoP-k'}]}))
    assert 'ledger' in M.package_locked(P, ledger=lg)


def test_fresh_package_is_free():
    d = _tmp(); P = d / 'upload/pkg/bc006v4_B'; P.mkdir()
    lg = d / 'ledger.json'
    lg.write_text(json.dumps({'entries': [{'pkg': 'upload/pkg/bc006v3_B'}]}))
    assert M.package_locked(P, ledger=lg) == ''


def test_real_uploaded_package_is_locked():
    assert M.package_locked(ROOT / 'upload/pkg/bc006v3_B'), 'bc006v3_B (30pqPxHoP-k) must be locked'


def test_next_version():
    assert M.next_version('bc006v3') == 'bc006v4'
    assert M.next_version('bc007') == 'bc007v2'
