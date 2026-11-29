import re,json,subprocess,statistics,urllib.request,urllib.parse,math,sys
K=subprocess.check_output(["security","find-generic-password","-s","myeotnyeon.youtube.api_key","-w"]).decode().strip()
def get(ep,**p):
    p["key"]=K; u="https://www.googleapis.com/youtube/v3/"+ep+"?"+urllib.parse.urlencode(p)
    return json.load(urllib.request.urlopen(u,timeout=30))
T={"제왕절개":"제왕절개 과정","역류성식도염":"위산 역류","위소매절제":"위절제 수술 과정","지방흡입":"지방흡입 과정","고관절":"인공관절 수술 과정","허리디스크":"허리디스크 수술","편도결석":"편도결석 제거","요로결석":"요로결석","대상포진":"대상포진","백내장":"백내장 수술 과정","치질":"치질 수술","내성발톱":"내성발톱","대장내시경":"대장내시경 용종","하지정맥류":"하지정맥류 수술","족저근막염":"족저근막염","이석증":"이석증","축농증":"축농증 수술","통풍":"통풍","기관절개술":"기관절개술","임플란트":"임플란트 과정","사랑니":"사랑니 발치","신경치료":"신경치료 과정","스케일링":"스케일링","라미네이트":"라미네이트 과정","충치":"충치 치료 과정"}
NAVER={"대상포진":895,"족저근막염":546,"이석증":521,"역류성식도염":341,"편도결석":259,"통풍":248,"요로결석":221,"대장내시경":219,"하지정맥류":217,"라미네이트":211,"백내장":194,"치질":192,"축농증":190,"임플란트":176,"내성발톱":138,"허리디스크":119,"스케일링":92,"제왕절개":85,"신경치료":49,"충치":46,"사랑니":100}
out={}
T={'제왕절개': 'c-section surgery', '역류성식도염': 'acid reflux', '위소매절제': 'gastric sleeve surgery', '지방흡입': 'liposuction', '고관절': 'hip replacement surgery', '허리디스크': 'herniated disc surgery', '편도결석': 'tonsil stones', '요로결석': 'kidney stone', '대상포진': 'shingles', '백내장': 'cataract surgery', '치질': 'hemorrhoid surgery', '내성발톱': 'ingrown toenail', '대장내시경': 'colonoscopy polyp', '하지정맥류': 'varicose vein surgery', '족저근막염': 'plantar fasciitis', '이석증': 'vertigo epley', '축농증': 'sinus surgery', '통풍': 'gout', '기관절개술': 'tracheostomy', '임플란트': 'dental implant', '사랑니': 'wisdom tooth removal', '신경치료': 'root canal', '스케일링': 'teeth scaling', '라미네이트': 'veneers', '충치': 'cavity filling'}
for k,q in T.items():
    s=get("search",part="id",q=q,type="video",videoDuration="short",order="viewCount",publishedAfter="2024-01-01T00:00:00Z",maxResults=25)
    ids=[i["id"]["videoId"] for i in s.get("items",[])]
    if not ids: out[k]={"n":0}; continue
    v=get("videos",part="statistics,snippet",id=",".join(ids))["items"]
    chs=list({x["snippet"]["channelId"] for x in v})
    subs={}
    for i in range(0,len(chs),50):
        for c in get("channels",part="statistics",id=",".join(chs[i:i+50]))["items"]:
            subs[c["id"]]=int(c["statistics"].get("subscriberCount",0) or 0)
    KW={"제왕절개":"제왕|cesarean|c-section","역류성식도염":"역류|reflux","위소매절제":"위절제|위소매|sleeve|비만수술","지방흡입":"지방흡입|liposuction","고관절":"고관절|인공관절|hip|knee","허리디스크":"디스크|disc|spine","편도결석":"편도|tonsil","요로결석":"요로결석|신장결석|kidney stone","대상포진":"대상포진|shingles","백내장":"백내장|cataract","치질":"치질|치핵|hemorrhoid","내성발톱":"내성발톱|ingrown","대장내시경":"대장내시경|용종|colonoscopy","하지정맥류":"정맥류|varicose","족저근막염":"족저|plantar","이석증":"이석|vertigo|어지럼","축농증":"축농증|부비동|sinus","통풍":"통풍|gout","기관절개술":"기관절개|tracheo","임플란트":"임플란트|implant","사랑니":"사랑니|wisdom","신경치료":"신경치료|root canal","스케일링":"스케일링|치석|scaling|tartar","라미네이트":"라미네이트|veneer","충치":"충치|cavity|caries"}
    v=[x for x in v if re.search(KW[k],x["snippet"]["title"],re.I)]
    if not v: out[k]={"n":0}; continue
    rows=sorted([(int(x["statistics"].get("viewCount",0)),subs.get(x["snippet"]["channelId"],0),x["snippet"]["title"][:40],x["id"]) for x in v],reverse=True)[:10]
    views=[r[0] for r in rows]; ratio=[r[0]/max(r[1],1000) for r in rows]
    out[k]={"n":len(rows),"top1":views[0],"top1_title":rows[0][2],"top1_id":rows[0][3],"med10":statistics.median(views),"med_ratio":statistics.median(ratio),"naver":NAVER.get(k)}
json.dump(out,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
