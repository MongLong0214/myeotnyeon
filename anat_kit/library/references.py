"""Collect openly licensed real photographs for the realism gate.

Wikimedia Commons supplies the licence, author and page for every file. Only
JPEG photographs under CC0, public domain, CC BY or CC BY-SA are kept. The
images stay outside the repository (it tracks text only); the manifest records
page, licence, author and SHA-256 so the corpus can be rebuilt and audited.
The photographs are measured, never redistributed or shown in a movie.
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))
CORPUS = WORK / 'research/realism_corpus'
MANIFEST = HERE / 'reference_manifest.json'
API = 'https://commons.wikimedia.org/w/api.php'
AGENT = 'asset-research-script/1.0'
CLASSES = {
    'gingiva': ['Human gums', 'Gingivitis', 'Gingival recession', 'Human incisors', 'Human teeth',
                'Oral surgery', 'Dental extraction', 'Human mouths'],
    'instrument': ['Scalpels', 'Dental forceps', 'Needle holders', 'Dental handpieces',
                   'Dental instruments', 'Surgical forceps'],
    'tooth': ['Extracted teeth'],
}
OPEN = re.compile(r'^(cc0|public domain|pd|cc by(-sa)? \d)', re.I)


def call(**query):
    url = API + '?' + urllib.parse.urlencode(dict(query, format='json'))
    for wait in (0, 20, 60):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': AGENT}), timeout=40) as r:
                return json.load(r)
        except Exception as exc:  # rate limit or network
            error = exc
    raise RuntimeError(error)


def members(category):
    rows, extra = [], {}
    while True:
        data = call(action='query', generator='categorymembers', gcmtitle='Category:' + category, gcmtype='file',
                    gcmlimit=50, prop='imageinfo', iiprop='url|size|mime|extmetadata|sha1', iiurlwidth=800, **extra)
        for page in data.get('query', {}).get('pages', {}).values():
            info = page.get('imageinfo', [{}])[0]
            meta = {k: v.get('value', '') for k, v in info.get('extmetadata', {}).items()}
            licence = meta.get('LicenseShortName', '')
            if info.get('mime') != 'image/jpeg' or info.get('width', 0) < 600 or not OPEN.match(licence):
                continue
            rows.append(dict(title=page['title'], page=info['descriptionurl'], thumb=info['thumburl'], licence=licence,
                             licence_url=meta.get('LicenseUrl', ''), author=re.sub('<[^>]+>', '', meta.get('Artist', ''))[:120],
                             category=category))
        if 'continue' not in data:
            return rows
        extra = data['continue']
        time.sleep(2)


def collect():
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    for label, categories in CLASSES.items():
        folder = CORPUS / label
        folder.mkdir(parents=True, exist_ok=True)
        for category in categories:
            for row in members(category):
                if row['title'] in manifest:
                    continue
                name = hashlib.sha1(row['title'].encode()).hexdigest()[:16] + '.jpg'
                try:
                    with urllib.request.urlopen(urllib.request.Request(row.pop('thumb'), headers={'User-Agent': AGENT}), timeout=60) as r:
                        data = r.read()
                except Exception:
                    continue
                (folder / name).write_bytes(data)
                manifest[row['title']] = dict(row, label=label, file=f'{label}/{name}', sha256=hashlib.sha256(data).hexdigest(), use=True)
                time.sleep(1.5)
            MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
            time.sleep(3)
    return manifest


if __name__ == '__main__':
    rows = collect()
    print({label: sum(r['label'] == label for r in rows.values()) for label in CLASSES})
