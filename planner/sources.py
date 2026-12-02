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
    records = load_sources(); out = []
    if not plan.get('claims'): return ['claims: at least one verified source claim is required']
    for claim in plan['claims']:
        pmid = claim.get('pmid', ''); where = f"claim {claim.get('id')}:"
        if not re.fullmatch(r'[1-9][0-9]{0,7}', pmid):
            out.append(f'{where} invalid pmid {pmid!r}'); continue
        record = records.get(pmid)
        if not record or record.get('retracted') or not record.get('verified_at'):
            out.append(f'{where} PMID {pmid} has no non-retracted record in the committed PubMed lookup'); continue
        for key in ('title', 'journal', 'year'):
            if normal(claim.get('source', {}).get(key, '')) != normal(record[key]):
                out.append(f'{where} source {key} differs from cached PMID {pmid}')
        mapping = next((c for c in record['claims'] if normal(c['statement_ko']) == normal(claim.get('statement_ko', ''))), None)
        if not mapping:
            out.append(f'{where} statement_ko has no reviewed source-sentence mapping for PMID {pmid}'); continue
        if not mapping.get('sentences') or any(s not in record['sentences'] for s in mapping['sentences']):
            out.append(f'{where} source-sentence mapping is incomplete')
        if claim.get('quote') and not any(normal(claim['quote']) in normal(record['sentences'][s]['text']) for s in mapping['sentences']):
            out.append(f'{where} quote is not the stored sentence for this statement_ko')
    return out
