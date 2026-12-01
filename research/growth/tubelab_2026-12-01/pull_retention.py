import json, re, subprocess, datetime, sys
def kc(s): return subprocess.check_output(['security','find-generic-password','-s',s,'-w'],stderr=subprocess.DEVNULL).decode().strip()
def redact(s): return re.sub(r'(ya29\.[\w.-]+|1//[\w.-]+|GOCSPX-[\w-]+|[\w-]{40,})','<redacted>',str(s))
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
cfg=json.loads(kc('myeotnyeon.youtube.oauth_client_json')); cfg=cfg.get('installed') or cfg.get('web')
creds=Credentials(None,refresh_token=kc('myeotnyeon.youtube.oauth_refresh_token.anatomy'),token_uri=cfg['token_uri'],client_id=cfg['client_id'],client_secret=cfg['client_secret'],scopes=['https://www.googleapis.com/auth/yt-analytics.readonly','https://www.googleapis.com/auth/youtube.readonly'])
ya=build('youtubeAnalytics','v2',credentials=creds,cache_discovery=False)
vids={'pC7AKOn8K5A':28,'2tbYSlfD1DA':45,'xRWSdThIg_0':31,'cnXSNiiE7yU':31,'5GBakGHTyeQ':31,'V9GaHuzji3o':31}
out={}
for v,d in vids.items():
    try:
        r=ya.reports().query(ids='channel==MINE',startDate='2026-11-22',endDate=datetime.date.today().isoformat(),dimensions='elapsedVideoTimeRatio',metrics='audienceWatchRatio,relativeRetentionPerformance',filters=f'video=={v}').execute()
        out[v]=dict(dur=d,rows=r.get('rows',[]))
        print(v,len(r.get('rows',[])))
    except Exception as e:
        out[v]=dict(dur=d,error=redact(e)[:300]); print(v,'ERR',redact(e)[:200])
json.dump(out,open('retention.json','w'))
