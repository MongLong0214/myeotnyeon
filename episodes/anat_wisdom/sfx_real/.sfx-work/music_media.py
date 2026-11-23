from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests
import re
root=Path('.sfx-work/recordings')
ids=[12328,247735,372613,331376,296856,250593]
def get(i):
    h=(root/f'{i}.html').read_text(); url=re.search(r'"contentUrl":"([^"]+)',h)[1]; plain=url.split('?')[0]; site=re.search(r'<link rel="canonical" href="([^"]+)',h); ref=site[1] if site else 'https://pixabay.com/'
    for v in [url,plain,plain.replace('/download/audio/','/audio/')]:
      try:
        res=requests.get(v,impersonate='safari',headers={'Referer':ref},timeout=10)
        print(i,res.status_code,res.headers.get('content-type'),len(res.content),v,flush=True)
        if res.ok and (res.content[:3]==b'ID3' or res.content[0:1]==b'\xff' or res.headers.get('content-type','').startswith('audio/')):
          (root/f'{i}.mp3').write_bytes(res.content); (root/f'{i}.download_url').write_text(v+'\n');break
      except Exception as e: print(i,repr(e),flush=True)
with ThreadPoolExecutor(max_workers=4) as executor: list(executor.map(get,ids))
