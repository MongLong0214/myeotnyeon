from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests
from engine import fetch
import re
root=Path.cwd()/'.sfx-work'/'recordings'
slugs=['film-special-effects-scissors-73314','household-foley-snipping-of-scissors-sound-effects-10219','film-special-effects-wet-knife-slicing-juicy-ripe-mango-540338']
def get(s):
 i=s.split('-')[-1]; page=f'https://pixabay.com/sound-effects/{s}/'; r=fetch(page,timeout=9,success_selectors=['h1']); h=r.content or ''; (root/f'{i}.html').write_text(h)
 m=re.search(r'"contentUrl":"([^"]+)',h);print(i,r.ok,'Content ID Registered' in h,m[1] if m else '',flush=True)
 if r.ok and m:
  a=requests.get(m[1],headers={'Referer':page},impersonate='safari',timeout=10);a.raise_for_status(); (root/f'{i}.mp3').write_bytes(a.content);(root/f'{i}.download_url').write_text(m[1]+'\n')
with ThreadPoolExecutor(max_workers=3) as ex: list(ex.map(get,slugs))
