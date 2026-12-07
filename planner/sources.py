"""Offline PubMed identity and reviewed Korean-to-source sentence mappings.

New medical wording must be reviewed into pubmed_sources.json; a valid PMID or
an unrelated verbatim quotation alone is never evidence for a Korean claim.
"""
import json
import re
from pathlib import Path

TABLE = Path(__file__).with_name('pubmed_sources.json')


def normal(text):
    return ' '.join(str(text).split()).rstrip('.')


def load_sources():
    return json.loads(TABLE.read_text())['records']


def claim_problems(plan):
    """Owner, 7 Dec 2026: the films do not have to rest on papers. A claim needs no pmid and a plan needs no claim (a well-known step of a procedure cites nothing); a claim from
    another credible source carries a note. What stays: a pmid that is given has to be a PubMed id and, when the committed lookup holds its record, that record must not be retracted
    and the claim's source title, journal and year must be the record's; a quote, when the record's sentences are cached, must be in one of them. Nothing invented is the planner's rule,
    not a table's: a statement needs no reviewed mapping any more."""
    records = load_sources(); out = []
    for claim in plan.get('claims', []):
        where = f"claim {claim.get('id')}:"; pmid = claim.get('pmid')
        if not pmid:
            if not (claim.get('note') or claim.get('locator')): out.append(f'{where} a claim without a pmid says where it comes from (note)')
            continue
        if not re.fullmatch(r'[1-9][0-9]{0,7}', pmid):
            out.append(f'{where} invalid pmid {pmid!r}'); continue
        record = records.get(pmid)
        if not record: continue      # not in the committed lookup: plan.write has looked it up in PubMed itself when it was given
        if record.get('retracted'): out.append(f'{where} PMID {pmid} is retracted'); continue
        for key in ('title', 'journal', 'year'):
            given = claim.get('source', {}).get(key)
            if given and normal(given) != normal(record[key]): out.append(f'{where} source {key} differs from cached PMID {pmid}')
        mapping = next((c for c in record.get('claims', []) if normal(c['statement_ko']) == normal(claim.get('statement_ko', ''))), None)
        if claim.get('quote') and mapping and mapping.get('sentences') and not any(normal(claim['quote']) in normal(record['sentences'][s]['text']) for s in mapping['sentences'] if s in record['sentences']):
            out.append(f'{where} quote is not the stored sentence for this statement_ko')
    return out
