import json, subprocess, numpy as np, soundfile as sf, sys
E='/Users/isaac/projects/verdict-kr/work/episodes/anat_neck_v2'; A=E+'/audio'
def rd(p): x,sr=sf.read(p,dtype='float32',always_2d=True); return x.mean(1),sr
def mixit(files):
    nj=json.load(open(A+'/narration.json')); sfx,ssr=rd(A+'/sfx_only.wav'); voice=np.zeros(len(sfx),np.float32)
    for l in nj:
        y,_=rd(files.get(l['line'],A+'/'+l['file'])); s0=int(l['start']*ssr); e0=min(len(voice),s0+len(y)); voice[s0:e0]=y[:e0-s0]
    w=int(ssr*0.02); env=np.sqrt(np.convolve(voice**2,np.ones(w)/w,'same')); g=(env>0.01).astype(np.float32); g=np.convolve(g,np.ones(int(ssr*.25))/int(ssr*.25),'same')
    mix=sfx*(1-0.92*np.clip(g,0,1))+voice*1.2; return np.tanh(1.5*mix)/np.tanh(1.5)*0.96, ssr
old,ssr=mixit({}); ref,_=rd(A+'/sfx.wav'); print('old-mix reproduces the approved mix: max abs diff', float(np.abs(old[:len(ref)]-ref[:len(old)]).max()))
new,_=mixit({2:A+'/cand/L2_c0_t1.wav'}); sf.write(A+'/cand/mix_v2.wav',new.astype(np.float32),ssr)
d=np.abs(new-old); idx=np.nonzero(d>1e-7)[0]; print('changed samples span %.2f-%.2f s'%(idx[0]/ssr, idx[-1]/ssr))
ep=json.load(open(E+'/episode.json')); L=ep['lufs']
r=subprocess.run(['ffmpeg','-hide_banner','-i',A+'/sfx.wav','-af',f'loudnorm=I={L}:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True).stderr   # measured on the APPROVED mix: same linear gain
m=json.loads(r[r.rindex('{'):r.rindex('}')+1])
af=f"loudnorm=I={L}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:linear=true,aresample=48000"
subprocess.run(['ffmpeg','-v','error','-y','-i',A+'/sfx.wav','-af',af,A+'/cand/norm_old_check.wav'],check=True); subprocess.run(['ffmpeg','-v','error','-y','-i',A+'/cand/mix_v2.wav','-af',af,A+'/cand/norm_v2.wav'],check=True)
o,_=rd(A+'/sfx_norm.wav'); c,_=rd(A+'/cand/norm_old_check.wav'); print('loudnorm of the old mix equals the approved sfx_norm: max abs diff', float(np.abs(o[:len(c)]-c[:len(o)]).max()))
nj=json.load(open(A+'/narration.json')); x,_=rd(A+'/cand/L2_c0_t1.wav'); l=nj[2]; l.update(text=json.load(open(E+'/episode.json'))['narration'][2]['text'],end=l['start']+len(x)/ssr,rate=6.4,atempo=1.019,syll=35,file='narr_2.wav'); json.dump(nj,open(A+'/narration_v2.json','w'),ensure_ascii=False,indent=1)
