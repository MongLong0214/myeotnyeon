"""Beast Clash verdict-evidence rule (CEO 11-17): a verdict may not name a definitive winner from a one-way / cross-species record
or when the sources record outcomes both ways, but a hypothetical verdict that states its limits passes.
  .venv/bin/python -m pytest factory/tests/test_bc_verdict_evidence.py -q"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from factory.shorts import bc  # noqa: E402

SPEC = json.loads((ROOT / 'episodes/specs/bc009.json').read_text())   # F5 quotes tigers preying on bears and bears killing tigers


def with_verdict(text, **fact):
    s = copy.deepcopy(SPEC)
    v = next(ln for ln in s['lines'] if ln['beat'] == 'verdict')
    v['text'] = text
    next(f for f in s['facts'] if f['id'] == v['fact']).update(fact)
    return s


def verdict_errors(s):
    return [e for e in bc.verdict_evidence_errors(s) if '(verdict)' in e]


def test_bc009_original_line_is_flagged():
    s = with_verdict('Edge: tiger. Many reports of bears falling prey to tigers.', evidence='record', counter='F5')
    assert verdict_errors(s), 'one-sided "Edge" on a both-ways record must be flagged'


def test_shortened_edge_line_is_flagged():
    assert verdict_errors(with_verdict('Edge: tiger. Tigers have preyed on bears.', evidence='record', counter='F5'))


def test_hypothetical_line_with_matched_wording_passes():
    s = with_verdict('Hypothetical edge: tiger, but bears have killed tigers too.', evidence='record', counter='F5')
    assert not verdict_errors(s)


def test_evidence_matched_line_without_winner_passes():
    assert not verdict_errors(with_verdict('Tigers prey on bears, but bears have killed tigers too.', evidence='record', counter='F5'))


def test_proxy_record_cannot_carry_a_plain_win():
    assert verdict_errors(with_verdict('The tiger wins.', evidence='proxy'))


def test_unlabelled_predation_fact_is_reported():
    assert any(e.startswith('facts F5') for e in bc.verdict_evidence_errors(copy.deepcopy(SPEC)))
