// Bears for art v3 (grizzly, polar). Same skeleton as Rig.tsx Polar (bearRig): far legs, tail, neck, torso (shoulder hump on the grizzly),
// near legs, head. Plantigrade heavy limbs with big paws, claws (long pale curved on the grizzly, short dark on the polar),
// fur-edge silhouettes, grizzled light tips, cel shadow + rim light on every part.
import React from 'react';
import type {ArtFC} from './index';
import {Pt,PA,Tone,tone,Sh,Two,Col,Line,Crease,Eye3,Scratch,Smudge,exprOf,EX,cr,tube,clump,furEdge,fang,ik,add,sc,nrm,rot,rad,c01,mix,hs,P2,INK,LWD,R,TEETH,GUM,MOUTH,TONGUE,darken,lighten} from './core';
import {bearRig} from './skel';

type Bear={g:boolean;tn:Tone;far:Tone;muz:Tone;nose:string;claw:string;iris:string;tip:string;earIn:string;skin:string};
const GRIZ:Bear={g:true,tn:tone('#7D4B26','#4B2A14','#D6A460','#2A140A','#2E170B'),far:tone('#5C3820','#3A2210','#8C5A30','#20100A','#2A150A'),muz:tone('#B7864F','#7E5530','#EBC688','#4E3018','#5A3A1C'),nose:'#1D1316',claw:'#F1E5C2',iris:'#4A2A10',tip:'#D8A868',earIn:'#2C1A10',skin:'#2A1A18'};
const POLR:Bear={g:false,tn:tone('#FAF1DC','#B3C3DC','#FFFFFF','#7589AB','#8396B4'),far:tone('#D9DCE4','#A0AEC6','#E8EDF4','#7A89A5','#8796B2'),muz:tone('#FAF1DC','#B3C3DC','#FFFFFF','#7589AB','#8396B4'),nose:'#1A1920',claw:'#3B3340',iris:'#2B1C14',tip:'#FFFFFF',earIn:'#7A7E96',skin:'#3A3844'};

// light-tipped fur flecks scattered inside a box (deterministic); clipped by the part that owns them
const fleck=(x0:number,y0:number,w:number,h:number,n:number,seed:number,len:number,a:number)=>Array.from({length:n}).map((_,i)=>
 clump([x0+hs(i,seed)*w,y0+hs(i,seed+1)*h],a+(hs(i,seed+2)-.5)*44,len*(.65+.7*hs(i,seed+3)),len*.3,.3)).join('');
// fur silhouette along a list of points (outward = left of travel direction when the path runs left to right over the top)
const fz=(pts:Pt[],depth:number,sweep:number,seed:number):Pt[]=>{const o:Pt[]=[];
 pts.forEach((p,i)=>{o.push(p);if(i<pts.length-1){const q=pts[i+1],tg=nrm([q[0]-p[0],q[1]-p[1]]),no:Pt=[tg[1],-tg[0]],k=depth*(.6+.8*hs(i,seed)),m=add([mix(p[0],q[0],.55),mix(p[1],q[1],.55)],sc(rot(no,sweep),k));o.push(m);}});return o;};

// ---------- limbs ----------
const pawD=(k:number)=>`M${-54*k} 42C${-68*k} 0 ${-42*k} ${-32*k} 0 ${-34*k}C${52*k} ${-36*k} ${106*k} ${-14*k} ${118*k} ${20*k}C${122*k} 38 ${110*k} 42 ${92*k} 42Z`;
const Paw:React.FC<{f:Pt;k:number;b:Bear;tn:Tone;air:number}>=({f,k,b,tn,air})=>{
 const L=b.g?58:28,pr=air*28;
 return <g transform={`translate(${f[0]} ${f[1]}) rotate(${pr})`}>
  <Col>{[[92,4,2],[106,14,9],[112,25,16],[106,35,22]].map(([x,y,a],i)=><path key={i} d={clump([x*k,y*k],a,L*(1-i*.06),b.g?13:11,.2)} fill={b.claw} stroke={INK} strokeWidth={3.5} {...R}/>)}</Col>
  <Sh d={pawD(k)} tn={tn} sh={[8,-14]} rim={[-5,6]} ao={[[-30*k,40,50*k]]}>
   <path d={`M${58*k} ${-6*k}q${-4*k} ${20*k} ${2*k} ${42*k}M${84*k} ${-4*k}q${-3*k} ${18*k} ${3*k} ${40*k}M${104*k} ${6*k}q${-3*k} ${14*k} ${2*k} ${34*k}`} stroke={tn.line} strokeWidth={LWD} fill="none" {...R}/>
   {!b.g&&<path d={fleck(-50*k,-30*k,150*k,60*k,10,3,22,190)} fill={tn.shade} opacity={.45}/>}
  </Sh>
 </g>;
};
const Fore:React.FC<{a:Pt;f:Pt;W:number;b:Bear;tn:Tone;air:number;near?:boolean;seed:number}>=({a,f,W,b,tn,air,near,seed})=>{
 const wr:Pt=[f[0]-6,f[1]-20],el=ik(a,wr,120,118,1),top:Pt=[a[0]-2,a[1]-84],fm:Pt=[mix(el[0],wr[0],.5)+5,mix(el[1],wr[1],.5)];
 const T=tube([top,a,[mix(a[0],el[0],.55),mix(a[1],el[1],.55)],el,fm,wr],[W*1.4,W*1.3,W*1.05,W*.88,W*.74,W*.7]);
 const x0=Math.min(a[0],f[0])-90,y0=Math.min(a[1],f[1])-90,w=Math.abs(a[0]-f[0])+180,h=Math.abs(a[1]-f[1])+110;
 return <g>
  <Sh d={T.d} tn={tn} sh={[16,-6]} rim={[-7,5]} edge={!near} ao={[[el[0]-W*.2,el[1],W*.55],[wr[0],wr[1]-4,W*.4]]}>
   <path d={fleck(x0,y0,w,h,b.g?26:14,seed,b.g?26:22,b.g?100:110)} fill={b.g?b.tip:tn.shade} opacity={b.g?.45:.8}/>
   <path d={clump([el[0]-W*.3,el[1]-10],150,W*.55,W*.38,.3)+clump([el[0]-W*.2,el[1]+14],128,W*.5,W*.3,.25)} fill={tn.shade}/>
   <path d={`M${P2([a[0]+W*.28,a[1]+10])}Q${P2([el[0]+W*.4,el[1]-30])} ${P2([fm[0]+W*.3,fm[1]])}`} stroke={tn.line} strokeWidth={LWD} fill="none" opacity={.6} {...R}/>
  </Sh>
  {near&&<Line d={cr(T.L.slice(1),false)+cr(T.R.slice(1),false)} w={4.5}/>}
  <Paw f={f} k={b.g?.98:1.08} b={b} tn={tn} air={air}/>
 </g>;
};
const Hind:React.FC<{a:Pt;f:Pt;W:number;b:Bear;tn:Tone;air:number;near?:boolean;seed:number}>=({a,f,W,b,tn,air,near,seed})=>{
 const ank:Pt=[f[0]-4,f[1]-18],kn=ik(a,ank,125,120,-1),top:Pt=[a[0]-40,a[1]-84],hk:Pt=[mix(kn[0],ank[0],.58)-6,mix(kn[1],ank[1],.58)];
 const T=tube([top,a,kn,hk,ank],[W*1.55,W*1.5,W*.95,W*.74,W*.7]);
 return <g>
  <Sh d={T.d} tn={tn} sh={[18,-8]} rim={[-8,5]} edge={!near} ao={[[kn[0]+W*.1,kn[1]-10,W*.5],[hk[0],hk[1],W*.3]]}>
   <path d={fleck(a[0]-110,a[1]-100,220,260,b.g?26:14,seed,b.g?26:22,100)} fill={b.g?b.tip:tn.shade} opacity={b.g?.45:.8}/>
   <path d={`M${P2([a[0]+W*.6,a[1]-30])}Q${P2([kn[0]+W*.1,kn[1]-50])} ${P2([kn[0]-W*.05,kn[1]+16])}`} stroke={tn.line} strokeWidth={LWD} fill="none" opacity={.6} {...R}/>
  </Sh>
  {near&&<Line d={cr(T.L.slice(1),false)+cr(T.R.slice(1),false)} w={4.5}/>}
  <Paw f={f} k={b.g?1:1.1} b={b} tn={tn} air={air}/>
 </g>;
};

// ---------- torso ----------
const torsoPts=(g:boolean):Pt[]=>{
 const back:Pt[]=g?[[-292,-250],[-300,-320],[-262,-380],[-190,-404],[-110,-414],[-40,-440],[20,-500],[90,-566],[160,-574],[215,-534],[255,-466],[282,-400],[290,-330],[288,-270],[262,-215]]
  :[[-292,-250],[-296,-330],[-250,-392],[-170,-414],[-90,-414],[-10,-420],[70,-426],[140,-420],[198,-398],[248,-356],[274,-306],[272,-262],[256,-212]];
 const top=fz(back.slice(2,g?11:9),g?15:9,-30,4),pre=back.slice(0,2),post=back.slice(g?11:9);
 const belly=furEdge([[236,-176],[130,-150],[0,-160],[-130,-176]],g?8:7,g?20:12,-40,3).slice(1,-1);
 return [...pre,...top,...post,...belly,[-230,-176],[-278,-206]];};
const TORSO={g:cr(torsoPts(true)),p:cr(torsoPts(false))};
const tailD=cr([[-18,-20],[-34,6],[-8,28],[20,6],[14,-16]]);

const Neck:React.FC<{b:Bear;t:number}>=({b})=>{
 const g=b.g,T=tube(g?[[-170,70],[-80,20],[0,-20],[70,-44]]:[[-170,60],[-90,10],[-10,-30],[60,-52]],g?[300,270,240,210]:[220,170,140,130]);
 return <Sh d={T.d} tn={b.tn} sh={[10,-26]} rim={[-8,8]} ao={[[-40,70,90]]}>
  <path d={fleck(-170,-120,300,230,g?24:12,31,26,150)} fill={g?b.tip:b.tn.shade} opacity={g?.5:.7}/>
 </Sh>;
};

// ---------- heads ----------
const SKG:Pt[]=[[-42,-52],[-24,-130],[34,-176],[100,-170],[132,-134],[172,-104],[212,-92],[252,-96],[288,-96],[306,-68],[304,-36],[288,-14],[250,-6],[200,6],[150,14],[100,20],[40,42],[-20,32],[-46,-8]];
const SKP:Pt[]=[[-32,-48],[-12,-100],[36,-128],[96,-132],[148,-124],[200,-122],[244,-116],[282,-100],[304,-70],[300,-34],[282,-14],[242,-6],[192,2],[142,10],[100,18],[50,34],[0,30],[-30,-2]];
const earPts=(x:number,y:number,r:number,nick:number):Pt[]=>{const o:Pt[]=[];for(let i=0;i<9;i++){const a=rad(-90+i*40),k=nick>.5&&i===0?.55:1;o.push([x+Math.cos(a)*r*k,y+Math.sin(a)*r*.96*k]);}return o;};
const Ear:React.FC<{x:number;y:number;r:number;a:number;tn:Tone;inner:string;nick:number}>=({x,y,r,a,tn,inner,nick})=>
 <g transform={`rotate(${a} ${x} ${y+r*.7})`}><Sh d={cr(earPts(x,y,r,nick))} tn={tn} sh={[6,-10]} rim={[-4,4]} lw={3.8}><path d={cr(earPts(x+4,y+4,r*.58,0))} fill={inner}/></Sh></g>;

const Head:React.FC<{b:Bear;p:PA;t:number;e:EX}>=({b,p,t,e})=>{
 const G=b.g,dm=p.dmg??0,jw=Math.max(0,p.jaw*27)*(1-e.grit*.6)+e.grit*2,J:Pt=[105,22],open=jw>6;
 const earA=-4+5*Math.sin(t*.07)-e.snarl*34-e.hurt*30+e.smug*5,sn=e.snarl*8;
 const skull=G?SKG:SKP,S=cr(skull);
 const jawD=cr([[92,6],[150,24],[210,18],[260,6],[268,20],[246,38],[182,52],[126,58],[94,48]]);
 const jr=(q:Pt):Pt=>{const v=rot([q[0]-J[0],q[1]-J[1]],jw);return [J[0]+v[0],J[1]+v[1]];},jl=jr([262,36]);
 const lipC=G?INK:b.nose,lipW=G?5:7;
 const eyeP:Pt=G?[158,-90]:[170,-84];
 return <g>
  <Ear x={G?88:94} y={G?-176:-140} r={G?28:21} a={earA*.7} tn={b.far} inner={b.earIn} nick={0}/>
  {G&&<Sh d={cr(fz(furEdge([[118,-60],[40,-30],[22,40],[96,70]],6,28,-30,5),0,0,0).concat([[132,50],[140,-14]] as Pt[]))} tn={b.tn} sh={[8,-16]} rim={[-6,6]} lw={3.5}><path d={fleck(0,-40,140,120,10,41,24,150)} fill={b.tip} opacity={.6}/></Sh>}
  <Ear x={G?30:26} y={G?-168:-128} r={G?33:25} a={earA} tn={b.tn} inner={b.earIn} nick={dm}/>
  {open&&<Col><path d={`M${J[0]+8} ${J[1]-8}L256 -2L${P2(jl)}Z`} fill={MOUTH} stroke={INK} strokeWidth={5} {...R}/></Col>}
  <g transform={`rotate(${jw} ${J[0]} ${J[1]})`}>
   {(open||p.tongue>.5)&&<Col><path d={`M112 44Q170 30 240 34L236 50Q170 60 116 62Z`} fill={TONGUE} stroke={INK} strokeWidth={4} {...R}/>{open&&<path d={fang(228,36,20+8*e.snarl,12,-1,-4)+fang(196,38,10,9,-1)} fill={TEETH} stroke={INK} strokeWidth={3.5} {...R}/>}</Col>}
   <Sh d={jawD} tn={b.muz} sh={[6,-12]} rim={[-4,5]}><path d={`M96 62Q170 68 252 40`} stroke={b.muz.line} strokeWidth={LWD} fill="none" opacity={.6}/></Sh>
  </g>
  <Sh d={S} tn={b.tn} sh={[12,-26]} rim={[-9,8]} ao={[[150,-100,50],[60,30,70]]} pat={<g>
    <path d={cr(G?[[168,-100],[228,-100],[290,-90],[306,-56],[290,-14],[220,4],[160,16],[150,-30]]:[[190,-110],[250,-104],[300,-70],[290,-14],[220,2],[160,12],[170,-50]])} fill={b.muz.base}/>
    {!G&&<ellipse cx={eyeP[0]-2} cy={eyeP[1]+2} rx={25} ry={18} fill={b.skin} opacity={.8} transform={`rotate(-12 ${eyeP[0]} ${eyeP[1]})`}/>}
    <path d={fleck(-40,-170,200,160,G?20:9,51,24,170)} fill={G?b.tip:b.tn.shade} opacity={G?.55:.6}/>
   </g>}>
   {[[214,-24],[232,-30],[250,-26],[222,-8],[242,-10],[262,-12]].map(([x,y],i)=><circle key={i} cx={x} cy={y} r={3.4} fill={G?darken(b.muz.base,.4):b.skin} opacity={G?.8:.55}/>)}
   <path d={G?`M146 -118Q170 -96 206 -92`:`M188 -118Q220 -112 250 -100`} stroke={b.tn.line} strokeWidth={LWD} fill="none" opacity={.55} {...R}/>
   {e.snarl>.2&&<path d={`M214 -92q8 -12 20 -8M226 -80q8 -12 20 -8M204 -102q6 -12 16 -10`} stroke={INK} strokeWidth={3.5} fill="none" opacity={c01(e.snarl*1.5)} {...R}/>}
   <Scratch x={50} y={-130} a={-30} l={70} k={dm-.3} tn={b.tn}/>
  </Sh>
  <Col>
   <path d={`M258 ${-96-sn*.3}C282 -108 310 -90 308 -66C306 -46 286 -38 270 -46C254 -56 248 -90 258 ${-96-sn*.3}Z`} fill={b.nose} stroke={INK} strokeWidth={5} {...R}/>
   <path d={`M266 -86q12 -8 26 -2`} stroke={lighten(b.nose,.5)} strokeWidth={4} fill="none" {...R}/>
   <path d={`M276 -44Q276 -26 262 -${18-sn*.5}`} stroke={INK} strokeWidth={4.5} fill="none" {...R}/>
   <path d={`M284 -26Q282 ${-8-sn} 258 ${-2-sn}Q200 ${10-sn*.4} 138 22`} stroke={lipC} strokeWidth={lipW} fill="none" {...R}/>
   {(open||e.snarl>.3||e.grit>.4)&&<path d={fang(242,-2-sn,24+e.snarl*14,15,1,-2)+fang(206,4-sn*.5,11,9,1)+fang(224,2-sn*.7,8,7,1)} fill={TEETH} stroke={INK} strokeWidth={3.5} {...R}/>}
   {e.grit>.4&&!open&&<path d={`M150 18L248 0`} stroke={INK} strokeWidth={6} {...R}/>}
   {e.smug>.3&&!open&&<path d={`M146 22Q132 20 130 4`} fill="none" stroke={lipC} strokeWidth={lipW} {...R}/>}
   {e.hurt>.4&&<path d={`M140 26Q190 12 250 4`} fill="none" stroke={lipC} strokeWidth={lipW} {...R}/>}
   {[0,1,2].map(i=><path key={i} d={`M${256+i*5} ${-18+i*9}q${54} ${-10+i*8} ${100} ${-26+i*18}`} stroke="#FFFDF6" strokeWidth={2.2} fill="none" opacity={.8}/>)}
  </Col>
  <Eye3 x={eyeP[0]} y={eyeP[1]} r={G?22:17} p={p} t={t} iris={b.iris} skin={b.tn.base} brow={darken(b.tn.shade,.55)} tilt={-8} look={.2}/>
  {p.sweat>.5&&<Col><path d={`M40 -170q14 22 0 34q-14 -12 0 -34Z`} fill="#9FD8F0" stroke={INK} strokeWidth={4} opacity={1-((t%22)/22)} transform={`translate(0 ${(t%22)*2})`}/></Col>}
 </g>;
};

const LEG=tone('#6C4325','#40250F','#B07A44','#22110A','#2E170B'),LEGF=tone('#442818','#2C190C','#6A4224','#180C06','#22110A');
const BearArt:React.FC<{b:Bear;p:PA;t:number}>=({b,p,t})=>{
 const X=bearRig(p,t),e=exprOf(p),dm=p.dmg??0,G=b.g,tn=b.tn,far=G?LEGF:b.far,ln=G?LEG:b.tn;
 const body=<g>
  <Hind a={X.hipF} f={X.hF} W={(G?110:112)} b={b} tn={far} air={X.air(X.hF)} seed={2}/>
  <Fore a={X.shF} f={X.fF} W={G?94:92} b={b} tn={far} air={Math.max(X.air(X.fF),X.r)} seed={3}/>
  <g transform={X.tg}><g transform="translate(-300 -318)"><Sh d={tailD} tn={tn} sh={[6,-10]} rim={[-5,4]} lw={3.5}/></g></g>
  <g transform={X.hg}><Neck b={b} t={t}/></g>
  <g transform={X.tg}><g transform={`translate(0 -106) scale(1 ${1+.014*X.br}) translate(0 106)`}>
   <Sh d={G?TORSO.g:TORSO.p} tn={tn} sh={[18,-46]} rim={[-10,10]} ao={[[230,-380,80],[-170,-250,90],[150,-190,70]]}
    pat={<g>
     <path d={cr([[300,-250],[230,-186],[120,-168],[0,-190],[-130,-214],[-250,-224],[-290,-150],[300,-120]])} fill={darken(tn.base,G?.78:.97)} opacity={.9}/>
     <path d={fleck(-300,-520,620,380,G?70:32,61,G?34:30,160)} fill={G?b.tip:tn.shade} opacity={G?.55:.75}/>
     {G&&<path d={fleck(0,-520,260,140,26,71,36,150)} fill={b.tip} opacity={.7}/>}
    </g>}>
    <Crease a={[96,-440]} c={[60,-360]} b={[110,-290]} w={9} col={tn.line} op={.5}/>
    <Crease a={[-120,-400]} c={[-84,-330]} b={[-140,-262]} w={10} col={tn.line} op={.5}/>
    {G&&<Crease a={[-10,-446]} c={[70,-478]} b={[190,-470]} w={8} col={tn.rim} op={.55}/>}
    <Scratch x={20} y={-380} a={-24} l={110} k={dm} tn={tn}/>
    <Smudge x={-120} y={-300} r={90} k={dm}/>
   </Sh>
  </g></g>
  <Hind a={X.hip} f={X.hN} W={G?124:126} b={b} tn={ln} air={X.air(X.hN)} near seed={5}/>
  <Fore a={X.sh} f={X.fN} W={G?106:104} b={b} tn={ln} air={Math.max(X.air(X.fN),X.r)} near seed={6}/>
  <g transform={X.hg}><g transform={G?undefined:'translate(150 -70) scale(.9) translate(-150 70)'}><Head b={b} p={p} t={t} e={e}/></g></g>
 </g>;
 return <Two>{body}</Two>;
};
const Grizzly:ArtFC=({p,t})=><BearArt b={GRIZ} p={p} t={t}/>;
const Polar:ArtFC=({p,t})=><BearArt b={POLR} p={p} t={t}/>;
export const BEARS:Record<string,ArtFC>={grizzly:Grizzly,polar:Polar};
void GUM;
