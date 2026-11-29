import json, subprocess, datetime, sys
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
def kc(s): return subprocess.check_output(['security','find-generic-password','-s',s,'-w']).decode().strip()
cfg=json.loads(kc('myeotnyeon.youtube.oauth_client_json'))['installed']
creds=Credentials(None,refresh_token=kc('myeotnyeon.youtube.oauth_refresh_token'),token_uri=cfg['token_uri'],client_id=cfg['client_id'],client_secret=cfg['client_secret'],scopes=['https://www.googleapis.com/auth/yt-analytics.readonly','https://www.googleapis.com/auth/youtube.readonly'])
ya=build('youtubeAnalytics','v2',credentials=creds)
end=datetime.date.today().isoformat(); start='2026-10-20'
out={}
def q(**kw):
    try: return ya.reports().query(ids='channel==MINE',startDate=start,endDate=end,**kw).execute()
    except Exception as e: return {'error':str(e)[:300]}
out['per_video']=q(metrics='views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost,likes,comments,shares',dimensions='video',sort='-views',maxResults=50)
out['traffic']=q(metrics='views',dimensions='insightTrafficSourceType',sort='-views')
out['daily']=q(metrics='views,subscribersGained,subscribersLost',dimensions='day',sort='day')
out['shorts_swipe']=q(metrics='views,engagedViews',dimensions='video',sort='-views',maxResults=50)
p=f'channel/analytics/daily/api_{end}.json'
import os; os.makedirs('channel/analytics/daily',exist_ok=True); json.dump(out,open(p,'w'),ensure_ascii=False,indent=1); print(p)
for k,v in out.items(): print(k, 'ERR '+v['error'] if 'error' in v else f"rows={len(v.get('rows',[]))} cols={[c['name'] for c in v.get('columnHeaders',[])]}")

# Brand channels: the same per-video pull with each channel's own token (keychain ...oauth_refresh_token.<key>); no token -> skipped.
import importlib.util, re
def uploads(cr):
    """The channel's newest 50 uploads with privacy and publish time, so a reader can tell which public video analytics has not reached."""
    try:
        yt=build('youtube','v3',credentials=cr,cache_discovery=False)
        up=yt.channels().list(mine=True,part='contentDetails').execute()['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        ids=[i['contentDetails']['videoId'] for i in yt.playlistItems().list(playlistId=up,part='contentDetails',maxResults=50).execute().get('items',[])]
        secs=lambda d: sum(int(n)*m for n,m in zip(re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',d).groups(default='0'),(3600,60,1)))
        return [{'id':v['id'],'title':v['snippet']['title'],'privacy':v['status']['privacyStatus'],
                 'publish_at':v['status'].get('publishAt') or v['snippet']['publishedAt'],
                 'duration_s':secs(v['contentDetails']['duration']),'views_now':int(v['statistics'].get('viewCount',0))}
                for v in yt.videos().list(id=','.join(ids),part='snippet,status,statistics,contentDetails').execute().get('items',[])] if ids else []
    except Exception as e: return {'error':str(e)[:300]}
_s=importlib.util.spec_from_file_location('factory_ops_queue','factory/ops/queue.py'); _q=importlib.util.module_from_spec(_s); _s.loader.exec_module(_q)
for key in _q.registry():
    if key=='myeotnyeon': continue
    try:
        cr=_q.credentials(key)
        if not cr: print(key,'no token; run channel/analytics/reauth.sh',key); continue
        y=build('youtubeAnalytics','v2',credentials=cr,cache_discovery=False)
        def qq(**kw):
            try: return y.reports().query(ids='channel==MINE',startDate=start,endDate=end,**kw).execute()
            except Exception as e: return {'error':str(e)[:300]}
        o={'per_video':qq(metrics='views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained,subscribersLost',dimensions='video',sort='-views',maxResults=50),
           'shorts_swipe':qq(metrics='views,engagedViews',dimensions='video',sort='-views',maxResults=50),  # swiped = views - engagedViews
           'daily':qq(metrics='views,subscribersGained,subscribersLost',dimensions='day',sort='day')}  # its last day is how far analytics reaches
        o['videos']=uploads(cr)
        pk=f'channel/analytics/daily/api_{end}_{key}.json'; json.dump(o,open(pk,'w'),ensure_ascii=False,indent=1)
        print(pk,{k:('ERR' if 'error' in v else len(v if isinstance(v,list) else v.get('rows',[]))) for k,v in o.items()})
    except Exception as e: print(key,'pull failed:',type(e).__name__)

# After the pull: score videos that passed 48 h and rewrite factory/ops/learned.json (a failure here never fails the pull).
try: subprocess.run([sys.executable,'factory/ops/learn.py','run'],timeout=900)
except Exception as e: print('learn step failed:',type(e).__name__)
# Empty-slot check: any publish slot in the next 72 h without a verified scheduled video -> GAPS.txt + one Buzz message per change.
try: subprocess.run([sys.executable,'factory/ops/queue.py','gaps','--verify','--notify'],timeout=300)
except Exception as e: print('gaps step failed:',type(e).__name__)
# Experiments: fill the 48 h result of every upload recorded in channel/experiments.jsonl (owner, 29 Nov 2026).
try: subprocess.run([sys.executable,'channel/experiments.py','judge'],timeout=120)
except Exception as e: print('experiments step failed:',type(e).__name__)
