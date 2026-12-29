"""python -I pm.py "<query>" <regex> [n]: PubMed abstracts' sentences matching regex, with pmid/title/journal/year."""
import sys, re, json, urllib.request, urllib.parse, xml.etree.ElementTree as ET
E = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
q, rx = sys.argv[1], re.compile(sys.argv[2], re.I); n = int(sys.argv[3]) if len(sys.argv) > 3 else 15
ids = json.load(urllib.request.urlopen(E + 'esearch.fcgi?' + urllib.parse.urlencode(dict(db='pubmed', term=q + ' AND hasabstract', retmax=n, retmode='json'))))['esearchresult']['idlist']
x = ET.fromstring(urllib.request.urlopen(E + 'efetch.fcgi?' + urllib.parse.urlencode(dict(db='pubmed', id=','.join(ids), retmode='xml'))).read())
for a in x.iter('PubmedArticle'):
    pmid = a.findtext('.//PMID'); t = ''.join(a.find('.//ArticleTitle').itertext()); j = a.findtext('.//Journal/ISOAbbreviation'); y = a.findtext('.//JournalIssue/PubDate/Year') or a.findtext('.//JournalIssue/PubDate/MedlineDate')
    ab = ' '.join(''.join(e.itertext()) for e in a.iter('AbstractText'))
    hits = [s for s in re.split(r'(?<=[.!?])\s+', ab) if rx.search(s)]
    if hits: print(f'## {pmid} | {t} | {j} | {y}'); [print('  -', h) for h in hits[:3]]
