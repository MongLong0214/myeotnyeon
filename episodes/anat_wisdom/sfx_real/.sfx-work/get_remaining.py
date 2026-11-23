from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from curl_cffi import requests
from engine import fetch
import re
p=Path.cwd()/'.sfx-work/recordings'
ids=[707330,505663,385680,236007,653484,704261,679944,764898,437632,445965,788314];
def get(i):
 try:
  hfile=p/f'{i}.html'; url=f'https://freesound.org/s/{i}/'; result=None
  if hfile.exists() and hfile.stat().st_size>15000: h=hfile.read_text()
  else:
   result=fetch(url,timeout=9,success_selectors=['#share-link']); h=result.content or ''; hfile.write_text(h)
  title=re.findall('<title>([^<]+)',h)[:1]; lic=re.findall(r'(?:https?://creativecommons\.org/[^"<> ]+|https?://freesound\.org/help/samplingplus[^"<> ]*)',h); media=re.findall(r'https://cdn\.freesound\.org/previews/[\w/.-]+-hq\.mp3',h); desc=re.findall('name="twitter:description" content="([^"]+)',h)
  print(i,title,list(dict.fromkeys(lic)),[x[:450] for x in desc],flush=True)
  if any('publicdomain/zero/1.0' in x for x in lic) and media and not (p/f'{i}.mp3').exists():
   res=requests.get(media[0],impersonate='safari',timeout=12);res.raise_for_status(); (p/f'{i}.mp3').write_bytes(res.content)
 except Exception as e: print(i,repr(e),flush=True)
with ThreadPoolExecutor(max_workers=4) as pool: list(pool.map(get,ids))
