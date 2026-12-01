import subprocess, re, json, statistics as st, glob, os
def scores(f):
    r=subprocess.run(['ffmpeg','-i',f,'-t','10','-vf',"fps=15,scale=270:-1,select='gte(scene,0)',metadata=print:file=-",'-an','-f','null','-'],capture_output=True,text=True)
    out=[]; t=None
    for line in r.stdout.splitlines():
        m=re.search(r'pts_time:([\d.]+)',line)
        if m: t=float(m.group(1))
        m=re.search(r'scene_score=([\d.]+)',line)
        if m and t is not None: out.append((t,float(m.group(1))))
    return out
names={'own_vid/pC7AKOn8K5A.mp4':'OURS 신경치료 6.6k','own_vid/2tbYSlfD1DA.mp4':'OURS 사랑니 1.9k','own_vid/xRWSdThIg_0.mp4':'OURS 기관절개술 1.5k','own_vid/cnXSNiiE7yU.mp4':'OURS 내성발톱 1.5k',
'comp_vid/bE5miTIRBxw.mp4':'ANATOMATRIX post-core 5.8M','comp_vid/oxxC3oxMauk.mp4':'ANATOMATRIX implant 4.0M','comp_vid/3nN-wdYyUsU.mp4':'MedVision carpal 5.4M','comp_vid/omHjHa5s9zA.mp4':'Dental Craft cavity 577k','comp_vid/OGasI39xZBM.mp4':'Scope3D IUD 319k','comp_vid/wzRuuFyuh2Y.mp4':'BioVanta rotablation 230k','comp_vid/6ueetgJen8A.mp4':'칼끝 고래회충 683k'}
res={}
for f,n in names.items():
    s=scores(f)
    a=[x for t,x in s if t<2]; b=[x for t,x in s if 2<=t<10]
    cuts=sum(1 for t,x in s if x>0.3 and t>0.1)
    res[n]=dict(m02=round(st.mean(a)*100,2),m210=round(st.mean(b)*100,2),cuts10=cuts)
    print(f"{n:34s} motion 0-2s {res[n]['m02']:5.2f}  2-10s {res[n]['m210']:5.2f}  cuts(>0.3) in 10s {cuts}")
json.dump(res,open('motion.json','w'),ensure_ascii=False)
