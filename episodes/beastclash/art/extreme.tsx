// Beast Clash art v3 EXTREME expressions: opt-in face overlay drawn in the head-local frame of the art v3 species
// (lion, tiger, grizzly, gorilla). Nothing in art/*.tsx or Rig.tsx is edited: the overlay hides the stock eye with a skin patch
// and draws its own eyes, mouth, brows and face FX on top. Every shape is a pure function of (expr,k,t,seed): no randomness,
// no time source, so every frame renders identically. No blood, no gore: sweat, tears, drool, steam, stars only.
import React from 'react';
import {INK,R,Pt,cr,rot,c01,mix,hs,P2,f1,fang,TEETH,MOUTH,TONGUE,darken,lighten} from './core';
import type {PA} from './core';
import {QSKS,quadRig,bearRig,swimRig} from './skel';
import type {QSK} from './skel';
import {gorRig} from './apes';

export type XExpr='shock'|'rage'|'deadpan'|'dazed'|'smug'|'cry'|'mad'|'smash';
export const XEXPRS:XExpr[]=['shock','rage','deadpan','dazed','smug','cry','mad','smash'];
export const XKINDS=['lion','tiger','grizzly','gorilla','hippo','croc','elephant','rhino','polar','orca','shark','jaguar','anaconda'];
// elephant and rhino have no art v3 body: they are drawn by Rig.tsx QUAD (v2). Its skeleton table is not exported, so the two rows are copied here;
// if Rig.tsx QUAD.elephant/rhino skeleton numbers change, change these too (otherwise the overlay drifts off the head).
const QS2:Record<string,QSK>={
 elephant:{legUp:.5,HP:[-200,-300],SH:[170,-290],NB:[250,-470],lf:[150,140,118,108],lh:[150,140,132,112],ankle:36,step:90,lift:50,gait:.55,rearA:26,crouchY:50,head0:0},
 rhino:{legUp:.3,HP:[-190,-215],SH:[150,-225],NB:[225,-335],lf:[112,108,108,92],lh:[112,108,122,96],ankle:34,step:100,lift:60,gait:.75,rearA:14,crouchY:50,head0:14},
};

// ---- head frame: same transform the species art uses for its head group (hg), plus nb/ha for particle maths ----
const V1Q={L:280,R:82,leg:180};   // Beasts.tsx QUADS.jaguar
export const headFrame=(kind:string,p:PA,t:number):{hg:string;nb:Pt;ha:number}|null=>{
 if(kind==='lion'||kind==='tiger'){const X=quadRig(QSKS[kind],p,t);return {hg:X.hg,nb:X.nb,ha:X.ha};}
 if(kind==='grizzly'){const X=bearRig(p,t);return {hg:X.hg,nb:X.nb,ha:X.ha};}
 if(kind==='gorilla'){const X=gorRig(p,t);return {hg:X.hg+' scale(.98)',nb:X.nb,ha:X.ha};}
 if(kind==='hippo'||kind==='croc'){const X=quadRig(QSKS[kind],p,t);return {hg:X.hg,nb:X.nb,ha:X.ha};}   // FACE coords are already in this frame (the art's inner scale .88/.8 is baked in)
 if(kind==='elephant'||kind==='rhino'){const X=quadRig(QS2[kind],p,t);return {hg:X.hg,nb:X.nb,ha:X.ha};}   // v2 head group is the plain hg, FACE coords are Rig.tsx face coords
 if(kind==='polar'){const X=bearRig(p,t);return {hg:X.hg,nb:X.nb,ha:X.ha};}
 // jaguar / anaconda: engine-v1 drawings (Beasts.tsx QuadBeast / SnakeBeast, placed by Rig.tsx at x = GEO.off). The head-group transform is
 // mirrored here from that drawing code (if Beasts.tsx QUADS.jaguar / SNAKES.anaconda or their head maths change, change these too)
 if(kind==='jaguar'){const q=V1Q,g=t*.42,st=p.stride,bob=-12*st*Math.abs(Math.sin(g))+2*Math.sin(t*(p.tongue>.5?.5:.1));
  const legLen=q.leg+q.R*.3,cy=-(legLen*.97-q.R*.3)*(1-.28*p.crouch)+bob,bx=q.L/2,R=q.R,n=rot([bx+R*.66,-R*.5],p.lean),nb:Pt=[n[0],cy-R*.3+n[1]],ha=p.lean+p.head;
  return {hg:`translate(${nb[0]} ${nb[1]}) rotate(${ha})`,nb,ha};}
 if(kind==='anaconda'){const sway=Math.sin(t*.12)*(1-p.squeeze)*.6,rise=p.rise*.55,strike=p.strike+.25*p.stride*Math.sin(t*.5);
  const hx=40+180*strike+30*sway,hy=-(80+330*rise),ang=Math.atan2(-40,180)*180/Math.PI,ha=ang*.25+p.head*.6,nb:Pt=[230+hx-40,hy];
  return {hg:`translate(${nb[0]} ${nb[1]}) rotate(${ha})`,nb,ha};}   // art/bears.tsx scales the polar head .9 about (150,-70); baked into FACE.polar
 if(kind==='orca'||kind==='shark'){const X=swimRig(p,t);return {hg:X.g,nb:X.T([0,0]),ha:X.A};}   // swimmers have no separate head group: hg is the whole body transform, FACE coords are body coords
 return null;};

// bw = brow colour override (dark skins), jt = jaw thickness scale, gp = gape-angle scale, tusk = [x,y,len,width] of one lower tooth/tusk in jaw-local coords (optional per species)
export type FaceSpec={eye:Pt;far:Pt;r:number;skin:string;jaw:string;J:Pt;B:Pt;F:Pt;rest:Pt;nose:Pt;top:Pt;hc:Pt;steam:Pt[];sweat:Pt;bw?:string;jt?:number;gp?:number;tusk?:[number,number,number,number]};
export const FACE:Record<string,FaceSpec>={
 lion:{eye:[150,-90],far:[216,-100],r:27,skin:'#D8A35A',jaw:'#F2DDB2',J:[84,40],B:[126,42],F:[258,8],rest:[140,12],nose:[272,-42],top:[60,-190],hc:[130,-40],steam:[[270,-70],[10,-150]],sweat:[40,-170]},
 tiger:{eye:[148,-90],far:[214,-98],r:27,skin:'#EC8430',jaw:'#FFF6E6',J:[84,40],B:[126,42],F:[258,8],rest:[140,12],nose:[270,-42],top:[40,-190],hc:[130,-40],steam:[[268,-70],[-2,-150]],sweat:[40,-170]},
 grizzly:{eye:[158,-90],far:[208,-92],r:22,skin:'#7D4B26',jaw:'#B7864F',J:[105,22],B:[136,22],F:[268,-4],rest:[157,14],nose:[288,-70],top:[60,-190],hc:[150,-40],steam:[[290,-90],[30,-170]],sweat:[40,-170]},
 gorilla:{eye:[142,-58],far:[176,-72],r:17,skin:'#45414D',jaw:'#45414D',J:[76,38],B:[96,46],F:[200,8],rest:[118,12],nose:[190,-30],top:[30,-190],hc:[90,-50],steam:[[196,-50],[20,-140]],sweat:[20,-150]},

 // hippo: coords are the art's HHead coords x .88. Wide boxy mouth, eye on top bump, big lower tusk
 hippo:{eye:[83,-112],far:[124,-102],r:29,skin:'#A18396',jaw:'#A18396',J:[0,32],B:[30,38],F:[284,34],rest:[272,12],nose:[266,-95],top:[30,-150],hc:[150,-30],steam:[[268,-100],[-20,-135]],sweat:[30,-135],jt:2.1,gp:.78,tusk:[262,24,64,24]},
 // croc: coords are the art's CHead coords x .8. Long low snout, eye on a top bump, slit pupils become pins/spirals
 croc:{eye:[66,-78],far:[106,-68],r:22,skin:'#6E8B45',jaw:'#E4DA90',J:[-11,18],B:[40,17],F:[262,12],rest:[258,6],nose:[250,-53],top:[30,-105],hc:[130,-30],steam:[[255,-62],[0,-100]],sweat:[30,-100],jt:.85,gp:.55,tusk:[196,2,36,12]},
 // elephant (v2 body, Rig.tsx face coords): mouth tucked behind the trunk root, trunk and ear stay stock. Big wet eye on the skull
 elephant:{eye:[104,-44],far:[172,-52],r:25,skin:'#A3A8B8',jaw:'#A3A8B8',J:[18,72],B:[30,68],F:[124,64],rest:[100,10],nose:[196,20],top:[40,-190],hc:[60,-30],steam:[[190,-95],[-70,-210]],sweat:[50,-190],jt:1.4,gp:.8},
 // rhino (v2 body): wide lipless mouth under the horns, eye low behind the horn base
 rhino:{eye:[112,-40],far:[172,-52],r:24,skin:'#B3ADA2',jaw:'#B3ADA2',J:[90,88],B:[104,88],F:[256,92],rest:[154,4],nose:[270,44],top:[60,-170],hc:[130,0],steam:[[272,30],[0,-160]],sweat:[10,-150],jt:.95,gp:.75},
 // polar: art/bears.tsx head with the .9 scale baked in (grizzly values x .9 + (15,-7)); white fur, dark brows
 polar:{eye:[168,-83],far:[204,-88],r:21,skin:'#FAF1DC',jaw:'#FAF1DC',J:[110,13],B:[137,13],F:[256,-11],rest:[141,13],nose:[270,-68],top:[55,-160],hc:[150,-36],steam:[[280,-88],[30,-150]],sweat:[40,-160]},
 // orca (swimmer body frame): eye patch is black skin, so brows use the stock pale blue; mouth hinge (252,-262), jaw tip (450,-284)
 orca:{eye:[322,-298],far:[372,-318],r:25,skin:'#222A3E',jaw:'#F5F8FB',J:[252,-262],B:[266,-264],F:[446,-284],rest:[196,-14],nose:[404,-322],top:[130,-470],hc:[300,-300],steam:[[285,-425],[50,-455]],sweat:[160,-450],bw:'#A8BDE8',jt:1.2,gp:.8},
 // shark: hinge (254,-238), upper snout line rises to (452,-314), small eye on the snout side
 // jaguar (Beasts.tsx QuadHead): eye (96,-50), jaw hinge (40,6), snout tip (160,4)
 jaguar:{eye:[96,-50],far:[132,-56],r:24,skin:'#E9A83C',jaw:'#F7E6C4',J:[40,8],B:[64,10],F:[160,6],rest:[136,10],nose:[166,-28],top:[40,-118],hc:[80,-40],steam:[[168,-40],[-10,-118]],sweat:[20,-110],jt:.8,gp:.7},
 // anaconda (Beasts.tsx SnakeBeast head, R 95): eye (R*.55,-R*.42), jaw hinge (-R*.4,R*.3), snout tip (R*1.9,R*.25)
 anaconda:{eye:[52,-40],far:[80,-46],r:24,skin:'#62803A',jaw:'#D8C66A',J:[-38,28],B:[-6,30],F:[180,24],rest:[160,20],nose:[186,-10],top:[30,-96],hc:[70,-10],steam:[[190,-30],[-30,-96]],sweat:[0,-96],jt:.75,gp:.6},
 shark:{eye:[336,-326],far:[392,-338],r:23,skin:'#6E86A2',jaw:'#F4F7F9',J:[254,-238],B:[268,-244],F:[440,-308],rest:[152,-24],nose:[424,-334],top:[100,-470],hc:[320,-300],steam:[[425,-335],[40,-470]],sweat:[190,-450],jt:1.1,gp:.8},
};
const Q=(a:Pt,c:Pt,b:Pt,u:number):Pt=>{const v=1-u;return [v*v*a[0]+2*v*u*c[0]+u*u*b[0],v*v*a[1]+2*v*u*c[1]+u*u*b[1]];};
const tooth=(x:number,y:number,l:number,w:number,dir:1|-1)=>fang(x,y,l,w,dir,0);
const IRIS='#3B2A18',BLOOD_FREE_VEIN='#D9565E';

// ---- mouth: hinged lower jaw swung th degrees, cavity between lip line and jaw, upper/lower teeth, tongue ----
const Mouth:React.FC<{S:FaceSpec;th:number;len:number;teeth:number;tongue:number;loll:number;t:number}>=({S,th,len,teeth,tongue,loll,t})=>{
 const {J,B,F,rest}=S,jt=S.jt??1,Bj:Pt=[B[0]-J[0],B[1]-J[1]],L=(v:Pt):Pt=>{const r=rot([v[0]*len,v[1]*len],th);return [J[0]+r[0],J[1]+r[1]];};
 const topF=L([rest[0],rest[1]-8]),topB=L([Bj[0],Bj[1]-4]),mid:Pt=[(B[0]+F[0])/2,(B[1]+F[1])/2+5];
 const jawPts:Pt[]=[[Bj[0]-24,Bj[1]+6],[Bj[0],Bj[1]-4],[rest[0]*.55,rest[1]*.75-8],[rest[0],rest[1]-8],[rest[0]+8,rest[1]+6*jt],[rest[0]*.8,rest[1]+30*jt],[rest[0]*.45,rest[1]+38*jt],[Bj[0]-10,Bj[1]+34*jt]];
 const cav=`M${P2(B)}Q${P2(mid)} ${P2(F)}L${P2(topF)}Q${P2([(topF[0]+topB[0])/2,(topF[1]+topB[1])/2+4])} ${P2(topB)}Z`;
 const nU=6,up=Array.from({length:nU}).map((_,i)=>{const u=.96-i*.13,q=Q(B,mid,F,u);return tooth(q[0],q[1]-1,i===0?30:i===1?13:11,i===0?17:12,1);}).join('');
 const lo=Array.from({length:4}).map((_,i)=>{const u=.9-i*.17,x=rest[0]*u+Bj[0]*(1-u)*.5,y=mix(Bj[1],rest[1],u)-8;return tooth(x,y+1,i===0?15:9,10,-1);}).join('');
 const mn=th>6;
 const tw=tongue>0?(()=>{const a=L([Bj[0]+16,Bj[1]-4]),b=L([rest[0]*.82,rest[1]-8]),c=L([rest[0]*.5,rest[1]-8-26*tongue]);return `M${P2(a)}Q${P2(c)} ${P2(b)}Q${P2(L([rest[0]*.5,rest[1]+2]))} ${P2(a)}Z`;})():'';
 const tip=L([rest[0]*.9,rest[1]-2]),wv=Math.sin(t*.45)*7*loll,tl=loll>0?`M${P2([tip[0]-24,tip[1]])}C${P2([tip[0]-30,tip[1]+40*loll+wv])} ${P2([tip[0]+4,tip[1]+70*loll])} ${P2([tip[0]-8+wv,tip[1]+96*loll])}C${P2([tip[0]+34,tip[1]+70*loll])} ${P2([tip[0]+30,tip[1]+30])} ${P2([tip[0]+8,tip[1]])}Z`:'';
 return <g>
  {mn&&<path d={cav} fill={MOUTH} stroke={INK} strokeWidth={6} {...R}/>}
  {mn&&tongue>0&&<path d={tw} fill={TONGUE} stroke={INK} strokeWidth={4} {...R}/>}
  {mn&&teeth>0&&<path d={up} fill={TEETH} stroke={INK} strokeWidth={3.5} {...R}/>}
  {th>2&&<g transform={`translate(${J[0]} ${J[1]}) rotate(${th}) scale(${len})`}>
   <path d={cr(jawPts)} fill={S.jaw} stroke={INK} strokeWidth={7/len} {...R}/>
   {S.tusk&&mn&&<path d={fang(S.tusk[0],S.tusk[1],S.tusk[2],S.tusk[3],-1,5)} fill={TEETH} stroke={INK} strokeWidth={4/len} {...R}/>}
   {teeth>0&&mn&&<path d={lo} fill={TEETH} stroke={INK} strokeWidth={3/len} {...R}/>}
  </g>}
  {loll>0&&mn&&<path d={tl} fill={TONGUE} stroke={INK} strokeWidth={5} {...R}/>}
 </g>;};

// ---- teeth gritted along the lip line (rage) ----
const Grit:React.FC<{S:FaceSpec;k:number}>=({S,k})=>{const {B,F}=S,mid:Pt=[(B[0]+F[0])/2,(B[1]+F[1])/2+5],n=8,up:string[]=[],lo:string[]=[];
 const a=Q(B,mid,F,.12),b=Q(B,mid,F,.97),h=14+10*k;
 for(let i=0;i<=n;i++){const u=.12+(.85)*i/n,q=Q(B,mid,F,u);up.push(`M${f1(q[0])} ${f1(q[1]-h*.5)}L${f1(q[0])} ${f1(q[1]+h*.5)}`);}
 void lo;
 return <g>
  <path d={`M${P2([a[0],a[1]-h*.55])}Q${P2([mid[0],mid[1]-h*.55])} ${P2([b[0],b[1]-h*.55])}L${P2([b[0],b[1]+h*.55])}Q${P2([mid[0],mid[1]+h*.55])} ${P2([a[0],a[1]+h*.55])}Z`} fill={TEETH} stroke={INK} strokeWidth={6} {...R}/>
  <path d={up.join('')} stroke={INK} strokeWidth={3.5} {...R}/>
  <path d={`M${P2([a[0],a[1]])}Q${P2(mid)} ${P2([b[0],b[1]])}`} stroke={INK} strokeWidth={5} fill="none" {...R}/>
 </g>;};

// ---- eyes ----
type EP={S:FaceSpec;k:number;t:number;lag:Pt;twitch:number;wob:number;look:number};
const veins=(x:number,y:number,Rr:number,n:number,seed:number)=>Array.from({length:n}).map((_,i)=>{const a=(i/n)*Math.PI*2+hs(i,seed)*.9,e0:Pt=[x+Math.cos(a)*Rr*.97,y+Math.sin(a)*Rr*.97],e1:Pt=[x+Math.cos(a+.25)*Rr*(.38+.2*hs(i,seed+1)),y+Math.sin(a+.25)*Rr*(.38+.2*hs(i,seed+1))],c:Pt=[(e0[0]+e1[0])/2+Math.sin(a)*Rr*.12,(e0[1]+e1[1])/2-Math.cos(a)*Rr*.12];return `M${P2(e0)}Q${P2(c)} ${P2(e1)}`;}).join('');
const brow=(x:number,y:number,w:number,a0:number,a1:number,th:number,col:string,bend=0)=><path d={`M${f1(x-w)} ${f1(y+a0)}Q${f1(x)} ${f1(y+bend)} ${f1(x+w)} ${f1(y+a1)}`} fill="none" stroke={col} strokeWidth={th} {...R}/>;
const Spiral:React.FC<{x:number;y:number;Rr:number;t:number}>=({x,y,Rr,t})=>{const pts:string[]=[];for(let i=0;i<=56;i++){const a=i*.38+t*.4,rr=Rr*.88*i/56;pts.push(`${i?'L':'M'}${f1(x+Math.cos(a)*rr)} ${f1(y+Math.sin(a)*rr)}`);}return <path d={pts.join('')} fill="none" stroke={INK} strokeWidth={Rr*.13} {...R}/>;};

const XEye:React.FC<EP&{expr:XExpr}>=({S,k,t,lag,twitch,wob,look,expr})=>{
 const r=S.r,[ex,ey]=S.eye,x0=ex+lag[0],y0=ey+lag[1],jx=wob*(hs(Math.floor(t),3)-.5)*r*.35,jy=wob*(hs(Math.floor(t),4)-.5)*r*.35,x=x0+jx,y=y0+jy,bc=S.bw??darken(S.skin,.4);
 const tw=twitch*r*.16*Math.sin(t*3.1);
 const patchOp=c01(k*5),K=k;
 const patch=<ellipse cx={ex} cy={ey} rx={r*1.6} ry={r*1.5} fill={S.skin} opacity={patchOp}/>;
 const ring=(Rr:number,fill='#fff')=><><circle cx={x} cy={y} r={Rr} fill={fill}/></>;
 if(expr==='shock'){
  const Rr=r*(1.1+.5*K),cx=x+r*.28*K,cy=y-r*.12*K,pr=r*(.2-.11*Math.min(1,K))+Math.sin(t*2.3)*.6,lx=look*Rr*.1;
  return <g>{patch}
   <circle cx={cx} cy={cy} r={Rr} fill="#fff" stroke={INK} strokeWidth={r*.17}/>
   <circle cx={cx+lx} cy={cy} r={pr} fill={INK}/>
   {brow(cx,cy-Rr*1.3,Rr*.95,Rr*.3,Rr*.12,r*.5,bc,-Rr*.5)}
   <path d={`M${f1(cx+Rr*.85)} ${f1(cy-Rr*1.0)}l${r*.55} ${-r*.45}M${f1(cx+Rr*1.1)} ${f1(cy-Rr*.35)}l${r*.6} ${-r*.12}M${f1(cx+Rr*.3)} ${f1(cy-Rr*1.2)}l${r*.2} ${-r*.6}`} stroke={INK} strokeWidth={r*.14} opacity={c01(K)} {...R}/>
  </g>;}
 if(expr==='rage'){
  const Rr=r*(1.15+.35*K),pr=r*.17;
  return <g>{patch}
   <circle cx={x} cy={y} r={Rr} fill="#FFEDE8" stroke={INK} strokeWidth={r*.17}/>
   <path d={veins(x,y,Rr,9,5)} stroke={BLOOD_FREE_VEIN} strokeWidth={r*.075} fill="none" {...R}/>
   <circle cx={x+Rr*.15} cy={y+Rr*.08} r={pr+Math.sin(t*1.9)*.8} fill={INK}/>
   <path d={`M${f1(x-Rr*1.45)} ${f1(y-Rr*1.5)}L${f1(x+Rr*1.4)} ${f1(y-Rr*1.5)}L${f1(x+Rr*1.4)} ${f1(y-Rr*.05)}Q${f1(x)} ${f1(y-Rr*.55)} ${f1(x-Rr*1.45)} ${f1(y-Rr*1.1)}Z`} fill={bc} stroke={INK} strokeWidth={r*.18} {...R} transform={`rotate(${4*K} ${x} ${y})`}/>
   <path d={`M${f1(x+Rr*.4)} ${f1(y-Rr*1.6)}l${r*.3} ${-r*.5}M${f1(x+Rr*.8)} ${f1(y-Rr*1.5)}l${r*.5} ${-r*.3}`} stroke={INK} strokeWidth={r*.14} opacity={c01(K)} {...R}/>
  </g>;}
 if(expr==='deadpan'){
  const rx=r*1.08,ry=r*.9,lx=look*rx*.4+tw*.5,lid=ey-ry+ry*2*.56+tw;
  const id='dp'+Math.round(ex*7+ey);
  return <g>{patch}
   <clipPath id={id}><ellipse cx={x} cy={y} rx={rx} ry={ry}/></clipPath>
   <ellipse cx={x} cy={y} rx={rx} ry={ry} fill="#fff"/>
   <g clipPath={`url(#${id})`}><circle cx={x+lx} cy={y+ry*.12} r={r*.52} fill={IRIS}/><circle cx={x+lx} cy={y+ry*.12} r={r*.2} fill={INK}/>
    <rect x={x-rx*1.4} y={y-ry*1.6} width={rx*2.8} height={lid-(y-ry*1.6)+(y-ey)} fill={S.skin}/></g>
   <ellipse cx={x} cy={y} rx={rx} ry={ry} fill="none" stroke={INK} strokeWidth={r*.14}/>
   <path d={`M${f1(x-rx*1.12)} ${f1(lid+y-ey)}L${f1(x+rx*1.12)} ${f1(lid+y-ey+tw*.3)}`} stroke={INK} strokeWidth={r*.3} {...R}/>
   <path d={`M${f1(x-rx*.8)} ${f1(y+ry*1.25)}Q${f1(x)} ${f1(y+ry*1.5)} ${f1(x+rx*.8)} ${f1(y+ry*1.2)}`} fill="none" stroke={darken(S.skin,.6)} strokeWidth={r*.12} opacity={.7} {...R}/>
   {brow(x,y-ry*1.55+tw*.5,rx*1.2,r*.05,r*.05,r*.42,bc)}
  </g>;}
 if(expr==='dazed'){
  const Rr=r*1.18;
  return <g>{patch}
   <circle cx={x} cy={y} r={Rr} fill="#fff" stroke={INK} strokeWidth={r*.15}/>
   <Spiral x={x} y={y} Rr={Rr} t={t}/>
   {brow(x,y-Rr*1.45,Rr*.9,-Rr*.1,Rr*.45,r*.38,bc)}
  </g>;}
 if(expr==='smug'){
  const rx=r*1.1,ry=r*.92,id='sm'+Math.round(ex*7+ey);
  return <g>{patch}
   <clipPath id={id}><ellipse cx={x} cy={y} rx={rx} ry={ry}/></clipPath>
   <ellipse cx={x} cy={y} rx={rx} ry={ry} fill="#fff"/>
   <g clipPath={`url(#${id})`}><circle cx={x+rx*.3} cy={y+ry*.3} r={r*.55} fill={IRIS}/><circle cx={x+rx*.3} cy={y+ry*.3} r={r*.22} fill={INK}/><circle cx={x+rx*.15} cy={y+ry*.05} r={r*.12} fill="#fff"/>
    <path d={`M${f1(x-rx*1.4)} ${f1(y-ry*1.6)}H${f1(x+rx*1.4)}V${f1(y+ry*.1)}L${f1(x-rx*1.4)} ${f1(y-ry*.35)}Z`} fill={S.skin}/></g>
   <ellipse cx={x} cy={y} rx={rx} ry={ry} fill="none" stroke={INK} strokeWidth={r*.14}/>
   <path d={`M${f1(x-rx*1.2)} ${f1(y-ry*.4)}L${f1(x+rx*1.15)} ${f1(y+ry*.12)}`} stroke={INK} strokeWidth={r*.32} {...R}/>
   {brow(x+rx*.1,y-ry*1.9,rx*1.15,r*.5,-r*.55,r*.44,bc,-r*1.0)}
   <path d={`M${f1(x-rx*.7)} ${f1(y+ry*1.15)}Q${f1(x)} ${f1(y+ry*1.5)} ${f1(x+rx*.8)} ${f1(y+ry*1.1)}`} fill="none" stroke={darken(S.skin,.55)} strokeWidth={r*.13} {...R}/>
  </g>;}
 if(expr==='cry'||expr==='smash'){
  const Rr=r*1.0;
  return <g>{patch}
   <path d={`M${f1(x-Rr*1.05)} ${f1(y-Rr*.85)}L${f1(x+Rr*.8)} ${f1(y+Rr*.02)}L${f1(x-Rr*1.05)} ${f1(y+Rr*.9)}`} fill="none" stroke={INK} strokeWidth={r*.4} {...R}/>
   {expr==='cry'?brow(x,y-Rr*1.6,Rr*1.15,Rr*.15,-Rr*.65,r*.4,bc,-Rr*.6):brow(x,y-Rr*1.55,Rr*1.1,Rr*.4,Rr*.1,r*.4,bc)}
  </g>;}
 // mad: asymmetric. Near eye huge with a pin pupil, far eye tiny with a huge pupil, brows disagree
 const Rn=r*(1.2+.35*K),Rf=r*.62,fx=S.far[0]+lag[0]*.6+jx*.5,fy=S.far[1]+lag[1]*.6+jy*.5,pw=Math.sin(t*.9)*Rn*.18;
 return <g>{patch}
  <circle cx={x} cy={y} r={Rn} fill="#fff" stroke={INK} strokeWidth={r*.16}/>
  <path d={veins(x,y,Rn,5,9)} stroke={BLOOD_FREE_VEIN} strokeWidth={r*.06} fill="none" {...R}/>
  <circle cx={x-Rn*.3+pw} cy={y-Rn*.28} r={r*.1} fill={INK}/>
  {brow(x,y-Rn*1.35,Rn*1.0,-Rn*.1,Rn*.55,r*.46,bc)}
  <circle cx={fx} cy={fy} r={Rf} fill="#fff" stroke={INK} strokeWidth={r*.13}/>
  <circle cx={fx+Rf*.18} cy={fy+Rf*.1} r={Rf*.62} fill={INK}/><circle cx={fx+Rf*.02} cy={fy-Rf*.15} r={Rf*.14} fill="#fff"/>
  {brow(fx,fy-Rf*1.6,Rf*1.1,Rf*.3,-Rf*.7,r*.38,bc,-Rf*1.2)}
 </g>;
};

// ---- face FX ----
const Drop:React.FC<{x:number;y:number;s:number;op?:number;col?:string}>=({x,y,s,op=1,col='#9FD8F0'})=><path d={`M0 ${-18*s}Q${11*s} ${5*s} 0 ${14*s}Q${-11*s} ${5*s} 0 ${-18*s}Z`} fill={col} stroke={INK} strokeWidth={3.5} opacity={op} transform={`translate(${f1(x)} ${f1(y)})`} {...R}/>;
const Star:React.FC<{x:number;y:number;s:number;rt:number}>=({x,y,s,rt})=>{const pts:string[]=[];for(let i=0;i<10;i++){const a=-Math.PI/2+i*Math.PI/5,rr=i%2?s*.42:s;pts.push(`${i?'L':'M'}${f1(Math.cos(a)*rr)} ${f1(Math.sin(a)*rr)}`);}return <path d={pts.join('')+'Z'} fill="#FFD45A" stroke={INK} strokeWidth={4} {...R} transform={`translate(${f1(x)} ${f1(y)}) rotate(${rt})`}/>;};
const Puff:React.FC<{x:number;y:number;u:number;s:number}>=({x,y,u,s})=><g opacity={1-u*u} transform={`translate(${f1(x)} ${f1(y-u*90*s)}) scale(${(.5+u*1.1)*s})`}><circle cx={0} cy={0} r={18} fill="#fff" stroke={INK} strokeWidth={4}/><circle cx={-14} cy={6} r={12} fill="#fff" stroke={INK} strokeWidth={4}/><circle cx={14} cy={7} r={11} fill="#fff" stroke={INK} strokeWidth={4}/><circle cx={0} cy={6} r={14} fill="#fff"/></g>;

export type XFace={expr:XExpr;k:number;t:number;seed?:number;drool?:number;sweat?:number;sweatSlow?:number;steam?:number;wobble?:number;twitch?:number;lag?:Pt;look?:number;ha?:number;spray?:number};
export const ExtremeFace:React.FC<XFace&{kind:string}>=({kind,expr,k,t,drool=0,sweat=0,sweatSlow=-1,steam,wobble=0,twitch=0,lag=[0,0],look=0,ha=0,spray=0})=>{
 const S=FACE[kind];if(!S||k<=0)return null;
 const K=Math.min(1.25,k),kk=c01(k),th0={shock:84,rage:7,deadpan:0,dazed:26,smug:0,cry:46,mad:38,smash:0}[expr],wb=wobble*(hs(Math.floor(t),11)-.5);
 const th=th0*(S.gp??1)*kk+(expr==='cry'?Math.sin(t*1.7)*6*kk:0)+(expr==='shock'?Math.sin(t*2.4)*1.5:0),len=expr==='shock'?1+.18*K:1;
 const g:Pt=rot([0,1],-ha);   // world-down in head-local coordinates (drool / sweat / tears fall straight down on screen)
 const mouthOpen=th>6;
 const lip=`M${P2(S.B)}Q${P2([(S.B[0]+S.F[0])/2,(S.B[1]+S.F[1])/2+5])} ${P2(S.F)}`;
 const steamN=steam??(expr==='rage'?1:0);
 return <g transform={wobble>0?`translate(${f1(wb*14*wobble)} ${f1((hs(Math.floor(t),12)-.5)*10*wobble)})`:undefined}>
  {expr==='rage'&&kk>.3&&<Grit S={S} k={kk}/>}
  {(expr==='shock'||expr==='dazed'||expr==='cry'||expr==='mad')&&<Mouth S={S} th={th} len={len} teeth={expr==='dazed'?0:1} tongue={expr==='shock'?.4:1} loll={expr==='dazed'?c01(kk*1.4):expr==='mad'?.6*kk:0} t={t}/>}
  {expr==='deadpan'&&<path d={lip} stroke={INK} strokeWidth={9} fill="none" {...R} opacity={c01(kk*3)}/>}
  {expr==='smug'&&<g opacity={c01(kk*3)}>
   <path d={`M${P2(S.F)}Q${P2([(S.B[0]+S.F[0])/2,(S.B[1]+S.F[1])/2+24])} ${P2(S.B)}Q${P2([S.B[0]-20,S.B[1]-2])} ${P2([S.B[0]-26,S.B[1]-26])}`} stroke={INK} strokeWidth={8} fill="none" {...R}/>
   <path d={fang(S.F[0]-26,S.F[1]+8,15,10,1,0)} fill={TEETH} stroke={INK} strokeWidth={3.5} {...R}/>
   <ellipse cx={S.B[0]-16} cy={S.B[1]-30} rx={26} ry={16} fill={lighten(S.skin,.15)} stroke={INK} strokeWidth={4} opacity={.9}/>
  </g>}
  {expr==='smash'&&<g opacity={c01(kk*3)}>
   <ellipse cx={S.nose[0]-6} cy={S.nose[1]+8} rx={38} ry={34} fill={darken(S.skin,.85)} stroke={INK} strokeWidth={6}/>
   <path d={`M${P2([S.F[0]-6,S.F[1]-24])}Q${P2([S.F[0]+34,S.F[1]+4])} ${P2([S.F[0]-6,S.F[1]+32])}`} stroke={INK} strokeWidth={8} fill="none" {...R}/>
   <path d={Array.from({length:5}).map((_,i)=>{const y=S.F[1]-12+i*9;return `M${f1(S.F[0]-34)} ${f1(y)}h${f1(30)}`;}).join('')} stroke={INK} strokeWidth={4} {...R}/>
   <circle cx={S.B[0]+8} cy={S.B[1]-40} r={30} fill={S.skin} stroke={INK} strokeWidth={5}/>
  </g>}
  <XEye S={S} k={k} t={t} lag={lag} twitch={twitch} wob={wobble} look={look} expr={expr}/>
  {(drool>0)&&(()=>{const o:Pt=mouthOpen?[S.F[0]-34+Math.sin(th*.02)*0,S.F[1]+22+th*.9]:[S.F[0]-40,S.F[1]+20];const Ln=22+130*drool,wv=Math.sin(t*.28)*5,e:Pt=[o[0]+g[0]*Ln+wv,o[1]+g[1]*Ln];
   const d=`M${P2(o)}C${P2([o[0]+g[0]*Ln*.3-6,o[1]+g[1]*Ln*.3])} ${P2([e[0]+6,e[1]-g[1]*Ln*.3])} ${P2(e)}`,bl=7+5*drool+Math.sin(t*.4)*1.5;
   return <g><path d={d} stroke={INK} strokeWidth={11} fill="none" {...R}/><path d={d} stroke="#E4F4FA" strokeWidth={5.5} fill="none" {...R}/><ellipse cx={e[0]} cy={e[1]+bl*.6} rx={bl} ry={bl*1.4} fill="#E4F4FA" stroke={INK} strokeWidth={4}/></g>;})()}
  {sweat>0&&[0,1,2].map(i=>{const u=((t*.07*1+hs(i,3)+i*.33)%1+1)%1,bx:Pt=[S.sweat[0]+(i-1)*52,S.sweat[1]+(hs(i,5)-.5)*20];return <Drop key={i} x={bx[0]+g[0]*u*70} y={bx[1]+g[1]*u*70} s={1.1*sweat} op={(1-u*u)*c01(sweat*2)}/>;})}
  {sweatSlow>=0&&(()=>{const u=c01(sweatSlow),bx:Pt=[S.eye[0]+S.r*2.1,S.eye[1]-S.r*2.2];return <Drop x={bx[0]+g[0]*u*S.r*8} y={bx[1]+g[1]*u*S.r*8} s={1.7} op={1}/>;})()}
  {spray>0&&Array.from({length:9}).map((_,i)=>{const a=-Math.PI*(.15+.7*hs(i,21)),v=60+70*hs(i,22),u=c01(spray),o:Pt=[S.top[0]+30*(hs(i,23)-.5),S.top[1]+60];return <Drop key={i} x={o[0]+Math.cos(a)*v*u*1.1} y={o[1]+Math.sin(a)*v*u+u*u*120} s={.9+.5*hs(i,24)} op={1-u*u*u}/>;})}
  {steamN>0&&S.steam.map((p,i)=>[0,1].map(j=>{const u=(((t+i*5+j*7)/14)%1+1)%1;return <Puff key={i+'-'+j} x={p[0]+j*16-8} y={p[1]} u={u} s={steamN*(i?1:.9)}/>;}))}
  {expr==='dazed'&&[0,1,2,3].map(i=>{const a=t*.2+i*Math.PI/2,x=S.top[0]+Math.cos(a)*150,y=S.top[1]+Math.sin(a)*34;return <Star key={i} x={x} y={y} s={Math.sin(a)>0?26:19} rt={t*4+i*30}/>;})}
  {expr==='cry'&&[0,1].map(side=>[0,1,2,3,4].map(i=>{const u=(((t*.09)+i*.2+side*.1)%1+1)%1,a=side?-.2:.5,x=S.eye[0]+lag[0]+(side?-1:1)*S.r*.4+Math.cos(a)*u*110*(side?-1:1),y=S.eye[1]+S.r*.6-Math.sin(1.1)*u*70+u*u*190;return <Drop key={side+'-'+i} x={x} y={y} s={1.3*(1-u*.4)} op={1-u*u*.8} col="#A8E0F6"/>;}))}
 </g>;
};
