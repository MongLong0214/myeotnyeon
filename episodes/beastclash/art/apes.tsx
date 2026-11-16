// Silverback gorilla for art v3 (new species, no Rig.tsx rig). Own skeleton (gorRig) driven by the same pose numbers:
// stride -> knuckle-walk cycle, rear -> chest lifts upright and the fists beat the chest, swipe -> arm swings forward.
// Local frame as everywhere: facing right, origin = ground under the body centre, y up is negative.
import React from 'react';
import type {ArtFC} from './index';
import {Pt,PA,Tone,tone,Sh,Two,Col,Line,Crease,Eye3,Scratch,Smudge,exprOf,EX,cr,tube,clump,furEdge,fang,ik,add,sc,nrm,rot,rad,c01,mix,mixP,hs,P2,INK,LWD,R,TEETH,MOUTH,TONGUE,darken,lighten,gaitFoot,legOf} from './core';

const FUR=tone('#403C4E','#1B1924','#A19FC4','#0C0B11','#0E0D14'),FURFAR=tone('#242129','#131118','#55536F','#0A090E','#0C0B10');
const SILVER=tone('#A4A5B8','#6A6C86','#E6E8F6','#464859','#52546A'),SKIN=tone('#45414D','#221F2A','#A29EB6','#121016','#121016'),CREST=tone('#6E4631','#3C2217','#C08658','#20110A','#2A170E');
const SK2=tone('#2F2C36','#17151D','#8480A0','#0C0B10');

// ---- skeleton ----
const HP:Pt=[-150,-215],SH:Pt=[110,-330],NB:Pt=[170,-385];
export const gorRig=(p:PA,t:number)=>{
 const br=Math.sin(t*.13),ph=t*.8,s=p.stride,bob=-10*s*Math.abs(Math.sin(ph))+3*br*(1-s);
 const A=p.lean*.6-p.rear*52+s*3*Math.sin(ph*2),hp:Pt=[HP[0]+p.rear*34+p.strike*44,HP[1]+p.crouch*64+bob+p.rear*30];
 const T=(q:Pt):Pt=>{const r=rot([q[0]-HP[0],q[1]-HP[1]],A);return [hp[0]+r[0],hp[1]+r[1]];};
 const nb=T(NB),ha=A*.5+p.head*.7+2*br+4,sh=T(SH),hip=T(HP),r=c01(p.rear*1.5),sw=p.swipe??0;
 const gf=(bx:number,phase:number,ank:number,step:number,lift:number):Pt=>{if(p.gait){const o=gaitFoot(t,p.gait,legOf(phase),2*step*s,lift*s);return [bx+o[0],-ank+o[1]];}return [bx+step*s*Math.cos(ph+phase),-ank-lift*s*Math.max(0,Math.sin(ph+phase))];};
 const shF:Pt=[sh[0]+46,sh[1]+4],hipF:Pt=[hip[0]+48,hip[1]+2],beat=Math.sin(t*.9);
 const chestN:Pt=[sh[0]+78,sh[1]+78+22*beat*r],chestF:Pt=[shF[0]+66,shF[1]+84-22*beat*r];
 const swN:Pt=[sh[0]+300*Math.cos(rad(mix(96,-18,sw))),sh[1]+300*Math.sin(rad(mix(96,-18,sw)))],swF:Pt=[shF[0]+300*Math.cos(rad(mix(96,-4,sw))),shF[1]+300*Math.sin(rad(mix(96,-4,sw)))];
 const aN=mixP(mixP(gf(sh[0]+26,0,44,120,70),chestN,r),swN,c01(sw*1.4)),aF=mixP(mixP(gf(shF[0]+26,2,44,120,70),chestF,r),swF,c01(sw*1.4));
 const lN=gf(hip[0]-8,3.3,34,90,50),lF=gf(hipF[0]+6,4.6,34,90,50);
 const tg=`translate(${hp[0]} ${hp[1]}) rotate(${A}) translate(${-HP[0]} ${-HP[1]})`,hg=`translate(${nb[0]} ${nb[1]}) rotate(${ha})`;
 const air=(f:Pt,g:number)=>c01((-g-f[1])/60);
 return {A,hp,T,nb,ha,br,s,sh,hip,shF,hipF,aN,aF,lN,lF,tg,hg,air,r,sw};
};
// head centre in local units (drawn head is scaled .82 about the neck base)
export const gorillaHeadPos=(p:PA,t:number):[number,number]=>{const X=gorRig(p,t),v=rot([40,-30],X.ha);return [X.nb[0]+v[0],X.nb[1]+v[1]];};

const fleck=(x0:number,y0:number,w:number,h:number,n:number,seed:number,len:number,a:number)=>Array.from({length:n}).map((_,i)=>
 clump([x0+hs(i,seed)*w,y0+hs(i,seed+1)*h],a+(hs(i,seed+2)-.5)*44,len*(.65+.7*hs(i,seed+3)),len*.3,.3)).join('');
const fz=(pts:Pt[],depth:number,sweep:number,seed:number):Pt[]=>{const o:Pt[]=[];
 pts.forEach((p,i)=>{o.push(p);if(i<pts.length-1){const q=pts[i+1],tg=nrm([q[0]-p[0],q[1]-p[1]]),no:Pt=[tg[1],-tg[0]],k=depth*(.6+.8*hs(i,seed)),m=add([mix(p[0],q[0],.55),mix(p[1],q[1],.55)],sc(rot(no,sweep),k));o.push(m);}});return o;};

// ---- hands and feet ----
const handD='M-34 -26C-52 0 -44 30 -16 40C10 46 52 46 70 32C84 18 78 -4 56 -14C30 -26 -10 -34 -34 -26Z';
const Hand:React.FC<{f:Pt;tn:Tone;air:number}>=({f,tn,air})=><g transform={`translate(${f[0]} ${f[1]}) rotate(${air*20})`}>
 <Sh d={handD} tn={tn} sh={[8,-12]} rim={[-5,6]} ao={[[-30,10,40]]}>
  <path d="M38 -4q16 8 16 28M18 4q14 12 12 32M-2 10q10 12 6 30" stroke={tn.line} strokeWidth={3.5} fill="none" {...R}/>
  <path d="M-34 -22C-10 -30 30 -22 54 -10" stroke={tn.rim} strokeWidth={5} fill="none" opacity={.7} {...R}/>
 </Sh>
</g>;
const footD='M-58 36C-68 0 -42 -28 4 -30C54 -32 98 -12 106 18C110 34 100 38 84 38Z';
const Foot:React.FC<{f:Pt;tn:Tone;air:number}>=({f,tn,air})=><g transform={`translate(${f[0]} ${f[1]}) rotate(${air*26})`}>
 <Sh d={footD} tn={tn} sh={[8,-12]} rim={[-5,6]} ao={[[-30,30,50]]}>
  <path d="M50 -4q-4 18 2 40M72 4q-3 14 2 32M30 -10q-5 22 0 46" stroke={tn.line} strokeWidth={3.5} fill="none" {...R}/>
 </Sh>
</g>;

type TB=ReturnType<typeof tube>;
// tube silhouette with a ragged hair fringe on its back (left) side
const furTube=(T:TB,depth:number,seed:number)=>cr([...fz(T.L,-depth,40,seed),...[...T.R].reverse()]);
const Arm:React.FC<{a:Pt;f:Pt;W:number;tn:Tone;hand:Tone;air:number;near?:boolean;seed:number}>=({a,f,W,tn,hand,air,near,seed})=>{
 const wr:Pt=[f[0]-8,f[1]-18],el=ik(a,wr,182,182,1),top:Pt=[a[0]-4,a[1]-84],fm:Pt=[mix(el[0],wr[0],.5)+4,mix(el[1],wr[1],.5)];
 const T=tube([top,a,[mix(a[0],el[0],.55),mix(a[1],el[1],.55)],el,fm,wr],[W*1.55,W*1.45,W*1.2,W*1.0,W*.84,W*.78]);
 const d=furTube(T,26,seed),x0=Math.min(a[0],f[0])-100,y0=Math.min(a[1],f[1])-100,w=Math.abs(a[0]-f[0])+200,h=Math.abs(a[1]-f[1])+120;
 return <g>
  <Sh d={d} tn={tn} sh={[22,-6]} rim={[-12,6]} edge={!near} ao={[[el[0]-W*.2,el[1],W*.6],[wr[0],wr[1]-4,W*.4]]}>
   <path d={fleck(x0,y0,w,h,22,seed,30,100)} fill={tn.rim} opacity={.6}/>
   <path d={`M${P2([a[0]+W*.3,a[1]+14])}Q${P2([el[0]+W*.42,el[1]-30])} ${P2([fm[0]+W*.3,fm[1]])}`} stroke={tn.line} strokeWidth={LWD} fill="none" opacity={.7} {...R}/>
  </Sh>
  {near&&<Line d={cr(T.L.slice(1),false)+cr(T.R.slice(1),false)} w={4.5}/>}
  <Hand f={f} tn={hand} air={air}/>
 </g>;
};
const Leg:React.FC<{a:Pt;f:Pt;W:number;tn:Tone;hand:Tone;air:number;near?:boolean;seed:number}>=({a,f,W,tn,hand,air,near,seed})=>{
 const ank:Pt=[f[0]-6,f[1]-16],kn=ik(a,ank,108,106,-1),top:Pt=[a[0]-36,a[1]-80],hk:Pt=[mix(kn[0],ank[0],.55)-4,mix(kn[1],ank[1],.55)];
 const T=tube([top,a,kn,hk,ank],[W*1.6,W*1.5,W*1.0,W*.82,W*.78]);
 return <g>
  <Sh d={furTube(T,16,seed)} tn={tn} sh={[18,-8]} rim={[-8,5]} edge={!near} ao={[[kn[0]+W*.1,kn[1]-10,W*.5]]}>
   <path d={fleck(a[0]-110,a[1]-100,220,230,16,seed,26,100)} fill={tn.rim} opacity={.35}/>
  </Sh>
  {near&&<Line d={cr(T.L.slice(1),false)+cr(T.R.slice(1),false)} w={4.5}/>}
  <Foot f={f} tn={hand} air={air}/>
 </g>;
};

// ---- torso ----
const torsoPts=():Pt[]=>{
 const back:Pt[]=[[-236,-190],[-256,-260],[-222,-330],[-140,-366],[-50,-392],[30,-426],[100,-466],[170,-486],[232,-474],[272,-424],[300,-350],[296,-270],[262,-206]];
 const top=fz(back.slice(1,9),14,-30,4),post=back.slice(9);
 const belly=furEdge([[240,-168],[150,-128],[20,-116],[-110,-122]],7,16,-40,3).slice(1,-1);
 return [back[0],...top,...post,...belly,[-190,-136],[-230,-158]];};
const TORSO=cr(torsoPts());
const SADDLE=cr([...furEdge([[210,-470],[120,-372],[-20,-318],[-210,-250]],9,30,-30,9),[-250,-300],[-200,-360],[-110,-400],[0,-440],[110,-490],[220,-500]]);

const Head:React.FC<{p:PA;t:number;e:EX}>=({p,t,e})=>{
 const dm=p.dmg??0,jw=Math.max(0,p.jaw*30)*(1-e.grit*.6)+e.grit*2,J:Pt=[76,38],open=jw>6,sn=e.snarl*7;
 const jr=(q:Pt):Pt=>{const v=rot([q[0]-J[0],q[1]-J[1]],jw);return [J[0]+v[0],J[1]+v[1]];},jl=jr([194,50]);
 const SK:Pt[]=[[-70,40],[-86,-30],[-62,-98],[-10,-150],[40,-176],[100,-134],[136,-106],[170,-98],[190,-78],[196,-48],[202,-20],[204,6],[192,30],[162,46],[120,56],[70,62],[10,60],[-40,56]];
 const face=cr([[88,-100],[134,-112],[172,-100],[192,-74],[198,-44],[204,-18],[206,8],[194,30],[162,46],[122,56],[80,50],[68,10],[72,-50]]);
 const brow=cr([[78,-92],[126,-120],[178,-106],[194,-80],[162,-70],[122,-72],[86,-66]]);
 const nose=cr([[158,-52],[196,-46],[208,-22],[204,4],[176,10],[156,-14]]);
 return <g>
  <Sh d={cr(SK)} tn={FUR} sh={[12,-26]} rim={[-9,8]} ao={[[60,-30,70]]} pat={<g>
    <path d={cr([...furEdge([[-76,-62],[-30,-92],[40,-100],[106,-102]],7,-20,30,5),[100,-136],[44,-186],[-20,-160],[-68,-112]])} fill={CREST.base}/>
    <path d={fleck(-70,-150,170,70,14,83,26,200)} fill={CREST.shade} opacity={.5}/>
    <path d={fleck(-80,-160,190,110,16,81,28,170)} fill={CREST.rim} opacity={.55}/>
    <path d={fleck(-90,-60,170,120,16,91,26,150)} fill={FUR.rim} opacity={.45}/>
   </g>}>
   <Scratch x={20} y={-100} a={-30} l={70} k={dm-.3} tn={FUR}/>
  </Sh>
  {open&&<Col><path d={`M${J[0]+10} ${J[1]-6}L198 22L${P2(jl)}Z`} fill={MOUTH} stroke={INK} strokeWidth={5} {...R}/></Col>}
  <g transform={`rotate(${jw} ${J[0]} ${J[1]})`}>
   {open&&<Col><path d={`M96 52Q150 40 192 44L190 58Q140 70 100 70Z`} fill={TONGUE} stroke={INK} strokeWidth={4} {...R}/><path d={fang(182,44,22+8*e.snarl,13,-1,-3)} fill={TEETH} stroke={INK} strokeWidth={3.5} {...R}/></Col>}
   <Sh d={cr([[76,32],[140,40],[190,36],[202,50],[182,72],[124,86],[76,72]])} tn={SKIN} sh={[6,-12]} rim={[-4,6]}><path d={`M88 72Q150 82 192 54`} stroke={SKIN.line} strokeWidth={LWD} fill="none" opacity={.7}/></Sh>
  </g>
  <Sh d={face} tn={SKIN} sh={[10,-18]} rim={[-7,7]} lw={3.5} ao={[[110,-60,40],[160,30,40]]}>
   <path d={`M100 -30q26 -8 50 4M96 -8q30 -4 60 6`} stroke={SKIN.line} strokeWidth={LWD} fill="none" opacity={.45} {...R}/>
   {e.snarl>.2&&<path d={`M168 -40q10 -14 24 -10M158 -26q12 -12 28 -8M150 -52q8 -12 22 -10`} stroke={INK} strokeWidth={3.5} fill="none" opacity={c01(e.snarl*1.5)} {...R}/>}
  </Sh>
  <Sh d={nose} tn={SKIN} sh={[6,-10]} rim={[-5,5]} lw={3.5}><path d="M164 -50q-6 22 6 44" stroke={SKIN.line} strokeWidth={LWD} fill="none" opacity={.7} {...R}/></Sh>
  <Sh d={brow} tn={SK2} sh={[8,-14]} rim={[-6,8]} lw={4} ao={[[130,-80,40]]}><path d={fleck(70,-130,140,70,8,5,18,170)} fill={FUR.rim} opacity={.5}/></Sh>
  <Col>
   <path d={`M174 ${-24-sn*.3}q14 -8 24 2q-2 14 -18 12q-10 -4 -6 -14Z`} fill={INK}/>
   <path d={`M204 8Q${200} ${26-sn} 162 ${34-sn}Q130 ${40-sn*.4} 94 46`} stroke={INK} strokeWidth={5} fill="none" {...R}/>
   {e.smug>.3&&!open&&<path d={`M100 46Q88 44 84 28`} fill="none" stroke={INK} strokeWidth={5} {...R}/>}
   {e.hurt>.4&&<path d={`M100 52Q150 36 200 24`} fill="none" stroke={INK} strokeWidth={5} {...R}/>}
   {(open||e.snarl>.3||e.grit>.4)&&<path d={fang(172,24-sn,24+e.snarl*12,14,1,-2)+fang(146,30-sn*.5,9,8,1)} fill={TEETH} stroke={INK} strokeWidth={3.5} {...R}/>}
   {e.grit>.4&&!open&&<path d={`M100 40L196 24`} stroke={INK} strokeWidth={6} {...R}/>}
  </Col>
  <g transform={`rotate(${-6+4*Math.sin(t*.07)-e.snarl*10} 24 -20)`}><Sh d={cr([[4,-22],[8,-44],[30,-50],[46,-30],[36,-4],[14,-4]])} tn={SKIN} sh={[5,-8]} rim={[-3,4]} lw={3.5}><path d="M16 -30q10 -6 18 6" stroke={SKIN.deep} strokeWidth={4} fill="none"/></Sh></g>
  <Eye3 x={142} y={-58} r={17} p={p} t={t} iris="#5A3418" skin={SKIN.base} brow={SKIN.deep} tilt={-6} look={.18}/>
  {p.sweat>.5&&<Col><path d={`M20 -150q14 22 0 34q-14 -12 0 -34Z`} fill="#9FD8F0" stroke={INK} strokeWidth={4} opacity={1-((t%22)/22)} transform={`translate(0 ${(t%22)*2})`}/></Col>}
 </g>;
};

const Gorilla:ArtFC=({p,t})=>{
 const X=gorRig(p,t),e=exprOf(p),dm=p.dmg??0,armFront=(p.swipe??0)>.4;
 const nearArm=<Arm a={X.sh} f={X.aN} W={116} tn={FUR} hand={SKIN} air={Math.max(X.air(X.aN,44),X.r)} near seed={6}/>;
 const body=<g>
  <Leg a={X.hipF} f={X.lF} W={96} tn={FURFAR} hand={SK2} air={X.air(X.lF,34)} seed={2}/>
  <Arm a={X.shF} f={X.aF} W={98} tn={FURFAR} hand={SK2} air={Math.max(X.air(X.aF,44),X.r)} seed={3}/>
  <g transform={X.hg}><Sh d={tube([[-140,100],[-60,50],[20,10]],[250,220,190]).d} tn={FUR} sh={[10,-26]} rim={[-8,8]}><path d={fleck(-200,-60,260,200,16,31,26,150)} fill={FUR.rim} opacity={.4}/></Sh></g>
  <g transform={X.tg}><g transform={`translate(0 -106) scale(1 ${1+.014*X.br}) translate(0 106)`}>
   <Sh d={TORSO} tn={FUR} sh={[18,-46]} rim={[-10,10]} ao={[[250,-330,80],[-170,-240,90],[150,-180,80]]}
    pat={<g>
     <path d={cr([[330,-340],[230,-310],[200,-230],[250,-180],[330,-200]])} fill={SKIN.base}/>
     <path d={SADDLE} fill={SILVER.base}/>
     <path d={fleck(-260,-500,540,380,60,61,34,160)} fill={SILVER.rim} opacity={.35}/>
     <path d={fleck(-240,-300,500,200,40,71,30,150)} fill={FUR.rim} opacity={.4}/>
    </g>}>
    <Crease a={[120,-250]} c={[90,-210]} b={[130,-170]} w={7} col={SKIN.line} op={.7}/>
    <Crease a={[-150,-380]} c={[-110,-300]} b={[-170,-230]} w={10} col={FUR.line} op={.5}/>
    <Crease a={[20,-380]} c={[80,-330]} b={[60,-260]} w={8} col={SILVER.line} op={.45}/>
    <Scratch x={20} y={-380} a={-24} l={110} k={dm} tn={SILVER}/>
    <Smudge x={-60} y={-300} r={90} k={dm}/>
   </Sh>
  </g></g>
  <Leg a={X.hip} f={X.lN} W={106} tn={FUR} hand={SKIN} air={X.air(X.lN,34)} near seed={5}/>
  {!armFront&&nearArm}
  <g transform={X.hg}><g transform="scale(.98)"><Head p={p} t={t} e={e}/></g></g>
  {armFront&&nearArm}
 </g>;
 return <Two>{body}</Two>;
};
export const APES:Record<string,ArtFC>={gorilla:Gorilla};
void darken;void lighten;
