from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import re, json
from engine import fetch
cache = Path.cwd() / '.sfx-work' / 'recordings'
urls = '''ambient-mystic-score-247735
adventure-mystery-hybrid-pizzicato-drama-227760
main-title-the-inner-santum-330924
modern-classical-mysterious-cinematic-background-123833
ambient-a-bit-of-a-tension-12328
main-title-staccato-giganto-331376
modern-classical-pizzicato-strings-372613
modern-classical-in-the-hall-of-the-mountain-king-from-pier-gunt-432hz-168167
classical-string-quartet-bach-violin-concerto-in-a-minor-iii-bwv-1041-chamber-ensemble-296856
classical-string-quartet-bach-violin-sonata-no-4-in-c-minor-bwv-1017-1-movement-250593
classical-string-quartet-mysterious-cinematic-background-dark-atmosphere-469140'''.splitlines()
def get(slug):
    i=slug.split('-')[-1]; url=f'https://pixabay.com/music/{slug}/'
    try:
        result=fetch(url,timeout=10, success_selectors=['h1'])
        h=result.content or ''; (cache/f'{i}.html').write_text(h)
        media=list(dict.fromkeys(re.findall(r'https?://[^"\s<>\\]+\.mp3(?:\?[^"\s<>\\]*)?',h)))
        print(i,result.ok,len(h),re.findall(r'<title>([^<]+)',h)[:1], 'Content ID Registered' in h, 'AI generated' in h,media[:3],flush=True)
        if result.ok and media and 'Content ID Registered' not in h:
            (cache/f'{i}.mp3').write_bytes(urlopen(media[0],timeout=20).read())
    except Exception as e: print(i,repr(e),flush=True)
with ThreadPoolExecutor(max_workers=4) as pool: list(pool.map(get,urls))
