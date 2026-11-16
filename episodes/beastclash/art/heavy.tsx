// Heavy quadrupeds for art v3: hippo (barrel body, columnar legs with four toes and nails, boxy gape with lower tusks, eyes/ears/nostrils
// on top of the head, pink underside and creases) and crocodile (low sprawl, splayed webbed claws, double scute row on back and tail,
// long toothed snout with the 4th lower tooth showing, raised slit-pupil eye, nostril bump). Same local frame / skeleton as Rig.tsx.
import React from 'react';
import type {ArtFC} from './index';
import {Pt,PA,Tone,tone,Sh,Two,Col,Sil,Line,Crease,Eye3,Scratch,Smudge,exprOf,EX,cr,tube,clump,fang,ik,rot,nrm,add,sc,c01,mix,hs,P2,INK,LWO,LWI,LWD,R,darken,lighten} from './core';
import {QSKS,quadRig} from './skel';

type TB=ReturnType<typeof tube>;
// ---------- shared helpers (own copies: core.tsx belongs to someone else) ----------
const along=(pts:Pt[],u:number):Pt=>{const x=c01(u)*(pts.length-1),i=Math.min(pts.length-2,Math.floor(x)),f=x-i;return [mix(pts[i][0],pts[i+1][0],f),mix(pts[i][1],pts[i+1][1],f)];};
// plain shape that takes part in both passes: fat ink in the silhouette pass, fill + thin edge in the colour pass
const Plain:React.FC<{d:string;fill:string;lw?:number;op?:number;noSil?:boolean}>=({d,fill,lw=LWI*.8,op=1,noSil})=><>{!noSil&&<Sil><path d={d} fill={INK} stroke={INK} strokeWidth={LWO*2} {...R}/></Sil>}<Col><path d={d} fill={fill} stroke={INK} strokeWidth={lw} opacity={op} {...R}/></Col></>;
// tiny round dots in one path (round caps): pebbles / pores / bristle bases
const dots=(n:number,x0:number,x1:number,y0:number,y1:number,seed:number,keep?:(x:number,y:number)=>boolean)=>{let d='';for(let i=0;i<n;i++){const x=mix(x0,x1,hs(i,seed)),y=mix(y0,y1,hs(i,seed+1));if(!keep||keep(x,y))d+=`M${P2([x,y])}l.1 0`;}return d;};
// scale arcs on a staggered grid
const scales=(x0:number,x1:number,y0:number,y1:number,dx:number,dy:number,r:number,seed:number)=>{let d='';for(let j=0;y0+j*dy<y1;j++){for(let x=x0+(j%2)*dx/2;x<x1;x+=dx){const jx=(hs(x+j*7,seed)-.5)*dx*.3,jy=(hs(x*3+j,seed+2)-.5)*dy*.3,xx=x+jx,yy=y0+j*dy+jy;d+=`M${P2([xx-r,yy])}q${r} ${-r*.9} ${2*r} 0`;}}return d;};
const Drop:React.FC<{x:number;y:number;t:number}>=({x,y,t})=><Col><path d={`M${x} ${y}q14 22 0 34q-14 -12 0 -34Z`} fill="#9FD8F0" stroke={INK} strokeWidth={4} opacity={1-((t%22)/22)} transform={`translate(0 ${(t%22)*2})`}/></Col>;
const SH:React.FC<React.ComponentProps<typeof Sh>>=props=><Sh {...props} ao={props.ao?.map(([x,y,r])=>[x,y,r*.55] as [number,number,number])}/>;
const TUSK=tone('#F4EAD0','#C9B88E','#FFFFFF','#8F7F58','#8F7F58');

// =====================================================================================================================
// HIPPO
// =====================================================================================================================
const HIP=tone('#A18396','#6C5167','#DCC4D4','#43303D','#4B3644'),HIPF=tone('#7F6577','#5E4756','#98808F','#3A2A35','#43303D');
const PINK=tone('#E0A7AA','#B77C86','#F7D3D2','#7E4856','#8E5560'),PINKD='#D6838F';
const HT=cr([[-322,-236],[-298,-330],[-222,-394],[-110,-420],[10,-424],[130,-418],[230,-396],[288,-342],[302,-262],[284,-190],[236,-140],[150,-112],[40,-98],[-70,-100],[-170,-112],[-258,-140],[-312,-186]]);
const HPINK=cr([[330,-206],[250,-186],[130,-170],[10,-178],[-120,-182],[-240,-192],[-336,-212],[-336,-60],[330,-60]]);
const HPINK2=cr([[330,-150],[200,-138],[60,-132],[-100,-138],[-240,-150],[-336,-160],[-336,-60],[330,-60]]);
const HBACK=cr([[-336,-450],[336,-450],[336,-376],[220,-360],[100,-352],[-60,-350],[-200,-358],[-336,-340]]);
const HPEB=dots(120,-300,290,-410,-210,3,(x,y)=>y>-420+Math.abs(x)*.02);
const HPEB2=dots(70,-300,290,-360,-230,5);

const HFoot:React.FC<{f:Pt;W:number;air:number;tn:Tone;near?:boolean}>=({f,W,air,tn,near})=>{
 const w=W*1.04,A=36,body=cr([[-.5*w,-22],[-.58*w,8],[-.52*w,A],[.52*w,A],[.64*w,18],[.54*w,-6],[.2*w,-24]]);
 const toes=[-.26,-.04,.18,.40].map((u,i)=>({x:u*w+ (i===3?.08*w:0),r:w*.12}));
 return <g transform={`translate(${f[0]} ${f[1]}) rotate(${air*22})`}>
  <SH d={body} tn={tn} sh={[8,-14]} rim={[-5,6]} edge={!near} ao={[[-.3*w,-6,w*.45]]}>
   <path d={`M${-.45*w} ${A-6}H${.6*w}`} stroke={tn.deep} strokeWidth={7} opacity={.45} {...R}/>
  </SH>
  {toes.map((o,i)=><g key={i}>
   <Plain d={cr([[o.x-o.r,6],[o.x-o.r*1.05,24],[o.x-o.r*.8,A],[o.x+o.r*.8,A],[o.x+o.r*1.05,22],[o.x+o.r*.7,4]])} fill={i%2?tn.base:lighten(tn.base,.06)} lw={3.4}/>
   <Col><path d={cr([[o.x-o.r*.8,A-11],[o.x-o.r*.5,A-17],[o.x+o.r*.6,A-17],[o.x+o.r*.9,A-9],[o.x+o.r*.7,A],[o.x-o.r*.6,A]])} fill="#D9CCC4" stroke={INK} strokeWidth={2.6} {...R}/>
   <path d={`M${o.x-o.r*.4} ${A-14}h${o.r*.6}`} stroke="#fff" strokeWidth={2} opacity={.7} {...R}/></Col>
  </g>)}
 </g>;};
const HLeg:React.FC<{a:Pt;f:Pt;W:number;tn:Tone;air:number;near?:boolean;hind?:boolean}>=({a,f,W,tn,air,near,hind})=>{
 const an:Pt=[f[0],f[1]-8],kn=ik(a,an,Math.hypot(an[0]-a[0],an[1]-a[1])*.55,Math.hypot(an[0]-a[0],an[1]-a[1])*.55,hind?-1:1),top:Pt=[a[0]+(hind?-4:4),a[1]-44];
 const T=tube([top,a,kn,an],[W*(hind?1.2:1.1),W*(hind?1.14:1.06),W*.9,W*.82]);
 return <g>
  <SH d={T.d} tn={tn} sh={[16,-6]} rim={[-7,4]} edge={!near} ao={[[kn[0]-W*.25,kn[1],W*.35]]}>
   <path d={`M${P2([kn[0]-W*.5,kn[1]+8])}Q${P2([kn[0]-W*.1,kn[1]-4])} ${P2([kn[0]+W*.45,kn[1]+6])}M${P2([an[0]-W*.42,an[1]-12])}Q${P2([an[0],an[1]-4])} ${P2([an[0]+W*.42,an[1]-12])}M${P2([an[0]-W*.4,an[1]-30])}Q${P2([an[0],an[1]-22])} ${P2([an[0]+W*.4,an[1]-30])}`} stroke={tn.line} strokeWidth={LWD} fill="none" opacity={.6} {...R}/>
   <path d={dots(26,kn[0]-W*.4,kn[0]+W*.4,Math.min(kn[1],an[1])-30,an[1],a[0]+(hind?3:1))} stroke={tn.shade} strokeWidth={5} opacity={.55} {...R}/>
   <path d={`M${P2([a[0]+W*.3,a[1]+4])}Q${P2([kn[0]+W*.38,kn[1]-24])} ${P2([an[0]+W*.34,an[1]])}`} stroke={tn.line} strokeWidth={LWD} fill="none" opacity={.5} {...R}/>
  </SH>
  {near&&<Line d={cr(T.L.slice(1),false)+cr(T.R.slice(1),false)} w={4.5}/>}
  <HFoot f={f} W={W} air={air} tn={tn} near={near}/>
 </g>;};

const HHead:React.FC<{p:PA;t:number;e:EX}>=({p,t,e})=>{
 const dm=p.dmg??0,G=Math.max(c01((p.jaw-.12)/.88)*64,p.expr==='roar'?58:0)*(1-e.grit*.8)+e.grit*2,open=G>6,J:Pt=[0,36],sk=-G*.26,jr=G-sk;
 const flick=((t%61)<9?Math.sin(t*1.1)*18:0)+4*Math.sin(t*.05)-e.snarl*10-e.hurt*14;
 const skull=cr([[-90,-40],[-74,-98],[-30,-126],[30,-128],[96,-118],[150,-102],[206,-104],[256,-106],[298,-98],[322,-72],[330,-28],[324,14],[300,40],[240,48],[160,46],[80,42],[10,36],[-52,16]]);
 const jaw=cr([[-4,28],[120,42],[240,48],[312,44],[326,62],[324,96],[298,120],[220,130],[110,126],[34,110],[-24,80],[-18,46]]);
 const neck=cr([[-150,-60],[-100,-120],[10,-120],[44,40],[24,120],[-70,136],[-140,96],[-170,10]]);
 const R_=(q:Pt):Pt=>{const r=rot([q[0]-J[0],q[1]-J[1]],-G);return [J[0]+r[0],J[1]+r[1]];};
 const inside=cr([J,[60,24],R_([100,34]),R_([200,38]),R_([328,40]),[328,54],[250,48],[140,44],[40,40]]);
 const tongue=cr([[40,48],[110,26],[190,26],[262,36],[300,50],[210,62],[110,62]]);
 const lipY=44;
 const eyeBump=cr([[44,-118],[56,-150],[92,-162],[128,-148],[140,-120],[110,-104],[70,-104]]);
 const nosBump=cr([[262,-102],[270,-128],[298,-134],[324,-116],[326,-90],[300,-82],[276,-86]]);
 const lowerTusks=<g transform={`rotate(${jr} ${J[0]} ${J[1]})`}>
  <Plain d={fang(300,60,86-(dm>.55?14:0),30,-1,18)} fill={TUSK.base} lw={4}/>
  <Plain d={fang(262,54,40,19,-1,6)} fill={TUSK.base} lw={3.4}/>
  <Col><path d={`M296 40Q306 6 316 -8`} stroke={TUSK.shade} strokeWidth={4} fill="none" opacity={.5} {...R}/><path d={`M292 30Q300 6 310 -4`} stroke="#fff" strokeWidth={3} fill="none" opacity={.75} {...R}/></Col>
 </g>;
 return <g>
  <g transform="scale(.88)">
  <SH d={neck} tn={HIP} sh={[10,-26]} rim={[-8,8]} ao={[[10,100,60]]} pat={<path d={cr([[-220,90],[-120,80],[60,90],[40,200],[-220,200]])} fill={PINK.base} opacity={.8}/>}>
   <path d={`M-70 -120Q-40 -40 -64 40M-10 -120Q10 -40 -14 36M-120 -90Q-100 -30 -120 20M-40 90Q-10 100 20 82`} stroke={HIP.line} strokeWidth={LWD+1} fill="none" opacity={.55} {...R}/>
  </SH>
  <g transform={`translate(${J[0]} ${J[1]}) rotate(${sk}) translate(${-J[0]} ${-J[1]})`}>
   <g transform={`rotate(${flick} -18 -106)`}><SH d={cr([[-30,-102],[-40,-134],[-20,-160],[6,-154],[14,-124],[12,-98]])} tn={HIP} sh={[5,-9]} rim={[-4,4]} lw={3.8}>
    <path d={cr([[-22,-110],[-28,-132],[-14,-146],[2,-140],[4,-116]])} fill={PINK.base}/><path d={`M-20 -128q10 -6 18 2`} stroke={PINK.line} strokeWidth={3} fill="none" {...R}/></SH></g>
  </g>
  <g transform={`rotate(${jr} ${J[0]} ${J[1]})`}>
   {open&&<g><Plain d={inside} fill={PINKD} lw={LWI}/><Col><path d={cr([J,[50,16],R_([80,30]),[60,40]])} fill="#7E2640" opacity={.85}/><path d={cr([[10,40],[60,20],R_([150,36]),R_([100,34])])} fill="#A93D5C" opacity={.5}/></Col>
    <Col><path d={cr([[10,30],[70,22],R_([90,30]),R_([40,40])])} fill="#8A2C48" opacity={.8}/><path d={tongue} fill="#F29AA9" stroke={INK} strokeWidth={LWI*.8} {...R}/><path d={`M70 50Q160 38 270 46`} stroke={PINKD} strokeWidth={4} fill="none" opacity={.8} {...R}/></Col></g>}
   <SH d={jaw} tn={HIP} sh={[8,-18]} rim={[-5,7]} ao={[[40,100,70],[300,60,40]]} pat={<g><path d={cr([[-30,34],[120,48],[240,50],[330,44],[336,84],[240,80],[120,76],[-30,60]])} fill={PINK.base}/><path d={dots(24,200,320,70,128,9)} stroke={PINK.shade} strokeWidth={5} opacity={.6} {...R}/></g>}>
    <path d={`M60 120Q170 138 290 122M30 96q10 14 4 26`} stroke={PINK.line} strokeWidth={LWD} fill="none" opacity={.55} {...R}/>
    <path d={`M210 78l4 -9M236 84l4 -9M262 80l4 -9M286 90l4 -9M190 96l4 -9`} stroke="#4B3644" strokeWidth={3} fill="none" opacity={.8} {...R}/>
   </SH>
  </g>
  <g transform={`translate(${J[0]} ${J[1]}) rotate(${sk}) translate(${-J[0]} ${-J[1]})`}>
   {open&&<g><Plain d={fang(300,40,44,22,1,-4)} fill={TUSK.base} lw={3.6}/><Plain d={fang(266,42,38,18,1,-2)} fill={TUSK.base} lw={3.4}/><Plain d={fang(232,42,22,14,1)} fill={TUSK.base} lw={3}/></g>}
   <SH d={skull} tn={HIP} sh={[12,-28]} rim={[-9,8]} ao={[[-30,-20,40]]}
    pat={<g>
     <path d={cr([[10,10],[120,26],[240,28],[340,12],[340,50],[240,50],[120,48],[10,44]])} fill={PINK.base}/>
     <path d={cr([[196,-30],[256,-44],[336,-50],[340,20],[240,24],[190,0]])} fill={PINK.base} opacity={.35}/>
     <path d={HPEB2} stroke={HIP.shade} strokeWidth={6} opacity={.5} {...R}/>
    </g>}>
    <path d={dots(60,-60,300,-120,0,14,(x,y)=>y>-110+Math.max(0,x-250)*.4)} stroke={lighten(HIP.base,.28)} strokeWidth={5} opacity={.55} {...R}/>
    <path d={`M130 -70Q114 -26 134 18M170 -62q-8 30 4 56M-20 -70q18 40 6 90M-40 -30q22 14 14 44`} stroke={HIP.line} strokeWidth={LWD} fill="none" opacity={.5} {...R}/>
    <path d={`M180 -92Q218 -80 252 -82`} stroke={HIP.line} strokeWidth={LWD} fill="none" opacity={.55} {...R}/>
    {Array.from({length:7}).map((_,i)=><path key={i} d={`M${236+i*14} ${24+(i%2)*3}l3 -9`} stroke="#4B3644" strokeWidth={3} fill="none" opacity={.85} {...R}/>)}
    <Scratch x={30} y={-90} a={-20} l={64} k={dm-.25} tn={HIP}/>
    <Scratch x={190} y={-40} a={-70} l={44} k={dm-.6} tn={HIP}/>
   </SH>
   <SH d={eyeBump} tn={HIP} sh={[8,-14]} rim={[-5,6]} lw={4} ao={[[100,-100,26]]} pat={<ellipse cx={92} cy={-130} rx={40} ry={32} fill={PINK.base} opacity={.75}/>}>
    <path d={`M54 -112Q92 -98 134 -116`} stroke={PINK.line} strokeWidth={4} fill="none" opacity={.6} {...R}/></SH>
   <SH d={nosBump} tn={HIP} sh={[7,-12]} rim={[-5,5]} lw={4} pat={<ellipse cx={304} cy={-110} rx={26} ry={22} fill={PINK.base} opacity={.5}/>}/>
   <Col>
    <ellipse cx={302} cy={-108} rx={13} ry={7} fill={INK} transform="rotate(-24 302 -108)"/>
    <path d={`M293 -111q8 -4 16 -2`} stroke="#B58C9E" strokeWidth={2.4} opacity={.7} fill="none" {...R}/>
    {e.snarl>.3&&<path d={`M280 -84q8 6 22 4M270 -92q10 6 24 2`} stroke={INK} strokeWidth={4} opacity={c01(e.snarl*1.4)} fill="none" {...R}/>}
    <path d={e.hurt>.4?`M10 38Q120 52 240 46Q300 44 330 52`:e.smug>.3?`M12 36Q120 52 240 48Q300 46 330 28`:open?`M10 36Q130 44 330 42`:`M10 36Q120 54 240 50Q300 48 330 42`} stroke={INK} strokeWidth={5.5} fill="none" {...R}/>
    {e.smug>.3&&!open&&<path d={`M20 20Q40 24 52 34`} stroke={HIP.line} strokeWidth={4} fill="none" {...R}/>}
    {[0,1,2].map(i=><path key={i} d={`M${8+i*26} ${-82+i*7}q20 -12 36 -6`} stroke={HIP.rim} strokeWidth={3} fill="none" opacity={.55} {...R}/>)}
   </Col>
   <Eye3 x={94} y={-132} r={21} p={{...p,pupil:p.pupil*.8}} t={t} iris="#6A4326" skin={HIP.base} brow={darken(HIP.shade,.7)} tilt={-6} look={.2}/>
  </g>
  {!e.hurt&&open&&null}
  {lowerTusks}
  {p.sweat>.5&&<Drop x={-30} y={-140} t={t}/>}
  </g>
 </g>;};

const Hippo:React.FC<{p:PA;t:number}>=({p,t})=>{
 const q=QSKS.hippo,X=quadRig(q,p,t),e=exprOf(p),dm=p.dmg??0;
 const wag=7*Math.sin(t*.21)+10*p.rear,tail=tube([[-300,-262],[-336,-262+wag*.2],[-362,-244+wag*.5],[-376,-214+wag]],[44,38,28,18]);
 const body=<g>
  <HLeg a={X.hipF} f={X.hF} W={q.lh[2]*.92} tn={HIPF} air={X.air(X.hF)} hind/>
  <HLeg a={X.shF} f={X.fF} W={q.lf[2]*.92} tn={HIPF} air={X.air(X.fF)}/>
  <g transform={X.tg}>
   <SH d={tail.d} tn={HIP} sh={[7,-9]} rim={[-5,5]}><path d={`M-330 -262q10 6 4 18M-350 -250q8 6 2 14`} stroke={HIP.line} strokeWidth={LWD} fill="none" opacity={.5} {...R}/></SH>
   <g transform={`translate(-376 ${-214+wag})`}><Col>{[-30,-8,14,36].map((a,i)=><path key={i} d={`M${(i-1.5)*4} 6l${(i-1.5)*5} ${24+(i%2)*6}`} stroke={INK} strokeWidth={4} fill="none" {...R}/>)}</Col></g>
   <g transform={`translate(0 -106) scale(1 ${1+.014*X.br}) translate(0 106)`}>
    <SH d={HT} tn={HIP} sh={[16,-44]} rim={[-10,10]} ao={[[250,-250,90],[-170,-190,100],[60,-110,70],[120,-370,70]]}
     pat={<g><path d={HBACK} fill={HIP.shade} opacity={.38}/><path d={HPINK} fill={PINK.base}/><path d={HPINK2} fill={lighten(PINK.base,.3)} opacity={.55}/>
      <path d={HPEB} stroke={lighten(HIP.base,.3)} strokeWidth={6} opacity={.5} {...R}/></g>}>
     <path d={HPEB2} stroke={HIP.shade} strokeWidth={6} opacity={.5} {...R}/>
     <path d={`M-300 -196q50 20 120 16M-100 -150q60 30 170 20M100 -150q60 20 160 -8`} stroke={PINK.line} strokeWidth={LWD} fill="none" opacity={.5} {...R}/>
     <Crease a={[236,-392]} c={[254,-320]} b={[238,-240]} w={11} col={HIP.line} op={.6}/>
     <Crease a={[192,-400]} c={[206,-330]} b={[190,-246]} w={9} col={HIP.line} op={.5}/>
     <Crease a={[128,-418]} c={[100,-340]} b={[132,-250]} w={9} col={HIP.line} op={.45}/>
     <Crease a={[-130,-418]} c={[-98,-340]} b={[-158,-250]} w={10} col={HIP.line} op={.45}/>
     <Crease a={[-240,-380]} c={[-210,-320]} b={[-250,-250]} w={8} col={HIP.line} op={.4}/>
     <Crease a={[-30,-180]} c={[10,-150]} b={[60,-164]} w={7} col={PINK.line} op={.5}/>
     <path d={`M-90 -340Q-20 -320 70 -340`} stroke={lighten(HIP.base,.4)} strokeWidth={5} fill="none" opacity={.4} {...R}/>
     <Scratch x={20} y={-380} a={-18} l={120} k={dm} tn={HIP}/><Smudge x={-110} y={-290} r={110} k={dm}/>
    </SH>
   </g>
  </g>
  <HLeg a={X.hip} f={X.hN} W={q.lh[2]} tn={HIP} air={X.air(X.hN)} near hind/>
  <HLeg a={X.sh} f={X.fN} W={q.lf[2]} tn={HIP} air={X.air(X.fN)} near/>
  <g transform={X.hg}><HHead p={p} t={t} e={e}/></g>
 </g>;
 return <Two>{body}</Two>;
};

// =====================================================================================================================
// CROCODILE
// =====================================================================================================================
const CRO=tone('#6E8B45','#445D2F','#BAD37E','#2A3B1D','#2B3E1E'),CROF=tone('#566F37','#3A4D27','#6C8844','#233318','#26381A');
const BEL=tone('#E4DA90','#B2A765','#F8F2C4','#7C7440','#6F6838'),SCUTE='#4C6534',SCUTE2='#38502A';
const CT=cr([[-252,-96],[-232,-160],[-130,-188],[0,-192],[120,-186],[210,-174],[256,-140],[252,-98],[206,-64],[100,-44],[-20,-40],[-130,-42],[-222,-56]]);
const topY=(x:number)=>-192+56*Math.pow(Math.min(1,Math.abs(x)/262),2.3)+(x<0?14*Math.pow(Math.abs(x)/262,2):0);
const crest=(x0:number,x1:number,step:number,hgt:number,dx:number,seed:number)=>{let d='';for(let x=x0,i=0;x<x1;x+=step,i++){const y=topY(x)+7,h=hgt*(.85+.3*hs(i,seed));d+=`M${P2([x+dx-15,y])}L${P2([x+dx+5,y-h])}L${P2([x+dx+17,y])}Z`;}return d;};
const BELLY=cr([[270,-102],[200,-88],[100,-84],[0,-84],[-120,-88],[-262,-96],[-262,-20],[270,-20]]);
const plates=(()=>{let d='';for(let r=0;r<3;r++)for(let i=0;i<16;i++){const x=-250+i*33+(r%2)*16,y=-182+r*26+Math.abs(x)*.05;d+=`M${P2([x,y])}h27v21h-27Z`;}return d;})();
const keels=(()=>{let d='';for(let r=0;r<3;r++)for(let i=0;i<16;i++){const x=-250+i*33+(r%2)*16,y=-182+r*26+Math.abs(x)*.05;d+=`M${P2([x+6,y+15])}Q${P2([x+13,y+3])} ${P2([x+22,y+14])}`;}return d;})();
const CSCALE=scales(-250,260,-112,-40,16,12,5,2);

const CFoot:React.FC<{f:Pt;air:number;tn:Tone;claw:number;near?:boolean}>=({f,air,tn,claw,near})=>{
 const ang=[-4,6,15,24],len=[66,74,70,58],tips=ang.map((a,i):Pt=>[14+Math.cos(a*Math.PI/180)*len[i],8+i*2+Math.sin(a*Math.PI/180)*len[i]]);
 const web=`M10 8L${P2(tips[0])}Q${P2([(tips[0][0]+tips[1][0])/2-8,(tips[0][1]+tips[1][1])/2-6])} ${P2(tips[1])}Q${P2([(tips[1][0]+tips[2][0])/2-8,(tips[1][1]+tips[2][1])/2-6])} ${P2(tips[2])}Q${P2([(tips[2][0]+tips[3][0])/2-8,(tips[2][1]+tips[3][1])/2-6])} ${P2(tips[3])}L6 24Z`;
 return <g transform={`translate(${f[0]} ${f[1]}) rotate(${air*28} 0 0)`}>
  <Plain d={web} fill={lighten(tn.base,.18)} lw={3.4}/>
  {ang.map((a,i)=><g key={i}><Plain d={clump([10,4+i*3.5],a,len[i]-8,15,.06)} fill={tn.base} lw={3.2}/>
   <Plain d={clump(add(tips[i],[-6,-3]),a+6,20+6*claw,9,.28)} fill="#2A2420" lw={2.4} noSil/></g>)}
  <SH d={cr([[-30,-12],[-34,10],[-20,26],[28,26],[40,12],[34,-8],[0,-18]])} tn={tn} sh={[8,-12]} rim={[-5,6]} edge={!near} ao={[[-10,10,30]]}>
   <path d={scales(-30,40,-14,26,10,8,3,5)} stroke={tn.line} strokeWidth={2.4} fill="none" opacity={.6} {...R}/></SH>
 </g>;};
const CLeg:React.FC<{a:Pt;f:Pt;W:number;tn:Tone;air:number;claw:number;hind?:boolean;near?:boolean}>=({a,f,W,tn,air,claw,hind,near})=>{
 const wr:Pt=[f[0]-2,f[1]-12],el=ik(a,wr,hind?56:52,hind?52:50,hind?-1:1),top:Pt=[a[0]+(hind?-4:4),a[1]-14];
 const T=tube([top,a,el,wr],[W*1.28,W*1.06,W*.7,W*.64]);
 return <g>
  <SH d={T.d} tn={tn} sh={[12,-8]} rim={[-6,4]} edge={!near} ao={[[el[0],el[1],W*.45],[a[0],a[1]+6,W*.5]]}>
   <path d={scales(Math.min(a[0],el[0])-40,Math.max(a[0],el[0])+40,a[1]-30,f[1],12,10,4,hind?3:7)} stroke={tn.line} strokeWidth={2.6} fill="none" opacity={.55} {...R}/>
   <path d={`M${P2([a[0]-W*.5,a[1]+10])}Q${P2([a[0],a[1]+22])} ${P2([a[0]+W*.5,a[1]+8])}`} stroke={tn.line} strokeWidth={LWD} fill="none" opacity={.6} {...R}/>
  </SH>
  {near&&<Line d={cr(T.L.slice(1),false)+cr(T.R.slice(1),false)} w={4.5}/>}
  <CFoot f={f} air={air} tn={tn} claw={claw} near={near}/>
 </g>;};

const CHead:React.FC<{p:PA;t:number;e:EX}>=({p,t,e})=>{
 const dm=p.dmg??0,G=Math.max(c01((p.jaw-.12)/.88)*40,p.expr==='roar'?36:0)*(1-e.grit*.8)+e.grit*1.5,open=G>5,J:Pt=[-14,22],sk=-G*.4,jr=G+sk;
 const skull=cr([[-70,-30],[-58,-76],[-14,-94],[44,-98],[96,-92],[136,-76],[184,-62],[236,-56],[290,-56],[322,-48],[332,-24],[326,4],[300,14],[240,16],[170,16],[100,16],[30,20],[-34,14]]);
 const jaw=cr([[-34,12],[100,16],[230,16],[306,14],[328,24],[322,40],[250,48],[150,54],[40,62],[-30,54],[-44,30]]);
 const Rj=(q:Pt):Pt=>{const r=rot([q[0]-J[0],q[1]-J[1]],-G);return [J[0]+r[0],J[1]+r[1]];};
 const inside=cr([J,[60,10],Rj([120,16]),Rj([250,16]),Rj([328,18]),[328,26],[250,22],[130,20],[40,20]]);
 const tongue=cr([[20,30],[90,18],[180,16],[250,22],[290,30],[180,38],[80,40]]);
 const eyeB=cr([[34,-86],[48,-120],[84,-128],[116,-112],[120,-86],[88,-76],[56,-76]]);
 const nosB=cr([[282,-56],[286,-82],[308,-88],[326,-72],[326,-50],[306,-44]]);
 const upT=Array.from({length:9}).map((_,i)=>({x:104+i*25,l:i===3?26:i===5?30:18+(i%2)*5}));
 const loT=Array.from({length:9}).map((_,i)=>({x:116+i*25,l:i===3?56:15+(i%2)*4}));
 const tl=dm>.5?.55:1;
 const lowerTeeth=<g transform={`rotate(${jr} ${J[0]} ${J[1]})`}><Plain d={fang(loT[3].x,30,loT[3].l*tl,19,-1,-3)} fill={'#FFF8E6'} lw={3.2}/>
  <Col><path d={fang(loT[3].x-2,30,loT[3].l*.5,5,-1)} fill="#fff" opacity={.6}/></Col></g>;
 const flick=0;void flick;
 return <g>
  <g transform="scale(.8)">
  <g transform={`rotate(${jr} ${J[0]} ${J[1]})`}>
   {open&&<g><Plain d={inside} fill="#F1E49C" lw={LWI}/><Col><path d={cr([[J[0],J[1]],[70,8],Rj([150,16]),Rj([250,16]),Rj([250,16+22]),Rj([100,40]),[60,40]])} fill="#D9B866" opacity={.55}/><path d={`M80 24Q170 14 300 22`} stroke="#C8A850" strokeWidth={3} fill="none" opacity={.6}/></Col>
    <Col><path d={cr([[-14,22],[50,8],Rj([60,18]),[40,36]])} fill="#C79A44" opacity={.7}/><path d={tongue} fill="#E8B27A" stroke={INK} strokeWidth={3.4} {...R}/><path d={`M60 30Q150 24 260 30`} stroke="#B08040" strokeWidth={3} fill="none" opacity={.7} {...R}/></Col></g>}
   {open&&loT.map((o,i)=>i===3?null:<Plain key={i} d={fang(o.x,16,o.l*1.1,13,-1)} fill="#FFF8E6" lw={3} noSil/>)}
   <SH d={jaw} tn={BEL} sh={[7,-14]} rim={[-4,5]} ao={[[10,40,50]]} pat={<path d={`M-50 38Q80 46 340 28V70H-50Z`} fill={CRO.base} opacity={.55}/>}>
    <path d={scales(-30,330,20,60,13,10,3.4,4)} stroke={BEL.line} strokeWidth={2.4} fill="none" opacity={.5} {...R}/>
    <path d={dots(14,60,300,32,40,5)} stroke={BEL.shade} strokeWidth={5} opacity={.8} {...R}/>
    
   </SH>
  </g>
  <g transform={`rotate(${sk} ${J[0]} ${J[1]})`}>
   {upT.map((o,i)=><Plain key={i} d={fang(o.x,14,o.l*(dm>.6&&i===6?.5:1),13,1,2)} fill="#FFF8E6" lw={3} noSil/>)}
   <SH d={skull} tn={CRO} sh={[10,-22]} rim={[-8,7]} ao={[[10,-30,60],[250,-30,50]]}
    pat={<g>
     <path d={cr([[-80,-20],[60,-40],[160,-34],[240,-30],[340,-30],[340,30],[-80,30]])} fill={CRO.shade} opacity={.25}/>
     <path d={cr([[-80,0],[100,4],[240,10],[340,6],[340,30],[-80,30]])} fill={BEL.base} opacity={.7}/>
     <path d={`M30 -92l22 30l14 -34l20 38l16 -34M84 -50l-20 10`} stroke={SCUTE2} strokeWidth={9} opacity={.5} fill="none" {...R}/></g>}>
    <path d={scales(-60,330,-95,14,13,10,3.4,8)} stroke={CRO.line} strokeWidth={2.4} fill="none" opacity={.55} {...R}/>
    <path d={dots(40,150,300,-50,8,11)} stroke={CRO.deep} strokeWidth={4} opacity={.75} {...R}/>
    <path d={`M156 -64Q220 -48 300 -50`} stroke={CRO.line} strokeWidth={LWD} fill="none" opacity={.5} {...R}/>
    <path d={`M-30 -40q14 10 6 40M-8 -50q14 14 6 52`} stroke={CRO.line} strokeWidth={LWD} fill="none" opacity={.55} {...R}/>
    <Scratch x={150} y={-60} a={-80} l={40} k={dm-.3} tn={CRO}/>
   </SH>
   <SH d={eyeB} tn={CRO} sh={[6,-12]} rim={[-5,5]} lw={4} ao={[[84,-84,30]]}>
    <path d={`M38 -90Q84 -112 120 -92`} stroke={CRO.line} strokeWidth={LWD} fill="none" opacity={.6} {...R}/>
    <path d={scales(34,120,-124,-80,11,9,3,3)} stroke={CRO.line} strokeWidth={2.2} fill="none" opacity={.5} {...R}/></SH>
   <SH d={nosB} tn={CRO} sh={[5,-9]} rim={[-4,4]} lw={3.6}/>
   <Col>
    <ellipse cx={312} cy={-66} rx={9} ry={5.5} fill={INK} transform="rotate(-30 312 -66)"/>
    <path d={e.hurt>.4?`M-14 18Q150 22 300 18Q318 16 330 24`:e.smug>.3?`M-14 20Q150 22 300 16Q318 10 332 8`:`M-14 20Q150 22 300 16Q318 14 330 16`} stroke={INK} strokeWidth={5} fill="none" {...R}/>
    {e.snarl>.3&&<path d={`M120 -66q10 8 24 6M96 -72q10 8 22 8`} stroke={INK} strokeWidth={4} opacity={c01(e.snarl*1.4)} fill="none" {...R}/>}
    {[0,1,2].map(i=><path key={i} d={`M${160+i*40} ${-56+i*2}q20 -8 40 -6`} stroke={CRO.rim} strokeWidth={3} fill="none" opacity={.55} {...R}/>)}
   </Col>
   <Eye3 x={82} y={-100} r={15} p={{...p,pupil:p.pupil*.7}} t={t} iris="#E6D23A" skin={CRO.base} brow={darken(CRO.shade,.6)} tilt={-4} slit look={.18}/>
   {lowerTeeth}
  </g>
  </g>
  {p.sweat>.5&&<Drop x={-10} y={-130} t={t}/>}
 </g>;};

const Croc:React.FC<{p:PA;t:number}>=({p,t})=>{
 const q=QSKS.croc,X=quadRig(q,p,t),e=exprOf(p),dm=p.dmg??0;
 const sw=14*Math.sin(t*.14)+10*p.stride*Math.sin(t*.7)+p.rear*10,claw=c01(Math.max((p.swipe??0)*2,X.r*1.4,e.snarl*.5));
 const tpts=Array.from({length:13}).map((_,i)=>{const u=i/12,x=-236-u*330,y=-100+u*58-Math.sin(u*Math.PI)*18+sw*u*u*1.6*(1+u);return [x,y] as Pt;});
 const tw=Array.from({length:13}).map((_,i)=>{const u=i/12;return 92*Math.pow(1-u,1.1)+8;});
 const TL=tube(tpts,tw);
 const tailScutes=(()=>{let a='',b='';for(let i=0;i<24;i++){const u=.04+i*.034;if(u>.86)break;const P=along(TL.L,u),Q=along(TL.R,u),n=nrm([P[0]-Q[0],P[1]-Q[1]]),tg:Pt=[n[1],-n[0]],h=(20-u*16)*(.9+.2*hs(i,3)),w=(24-u*14);
   const base=add(P,sc(n,-4)),tri=(o:Pt,hh:number)=>`M${P2(add(o,sc(tg,-w*.55)))}L${P2(add(add(o,sc(tg,w*.1)),sc(n,hh)))}L${P2(add(o,sc(tg,w*.55)))}Z`;
   if(u<.52)b+=tri(add(base,sc(tg,-w*.5)),h*.9);a+=tri(base,h);}return {a,b};})();
 const bandsD=Array.from({length:7}).map((_,i)=>{const u=.12+i*.115,P=along(TL.L,u),Q=along(TL.R,u);return `M${P2(add(P,sc(nrm([P[0]-Q[0],P[1]-Q[1]]),20)))}L${P2(Q)}`;}).join('');
 const body=<g>
  <CLeg a={X.hipF} f={X.hF} W={q.lh[2]*.92} tn={CROF} air={X.air(X.hF)} claw={0} hind/>
  <CLeg a={X.shF} f={X.fF} W={q.lf[2]*.92} tn={CROF} air={X.air(X.fF)} claw={claw}/>
  <g transform={X.tg}>
   <Plain d={tailScutes.b} fill={SCUTE2} lw={3.2}/>
   <SH d={TL.d} tn={CRO} sh={[10,-16]} rim={[-7,6]} ao={[[-240,-100,60]]}
    pat={<g><path d={cr(TL.R)} fill="none" stroke={BEL.base} strokeWidth={36} {...R}/><path d={bandsD} stroke={CRO.deep} strokeWidth={16} opacity={.45} {...R}/></g>}>
    <path d={scales(-570,-230,-190,-10,14,11,3.6,6)} stroke={CRO.line} strokeWidth={2.4} fill="none" opacity={.5} {...R}/>
    <Smudge x={-380} y={-70} r={80} k={dm}/>
   </SH>
   <Plain d={tailScutes.a} fill={SCUTE} lw={3.6}/>
   <Plain d={crest(-246,236,34,30,0,2)} fill={SCUTE2} lw={3.2}/>
   <g transform={`translate(0 -88) scale(1 ${1+.012*X.br}) translate(0 88)`}>
    <SH d={CT} tn={CRO} sh={[14,-30]} rim={[-9,8]} ao={[[250,-110,60],[-170,-80,70],[100,-60,60]]}
     pat={<g><path d={BELLY} fill={BEL.base}/><path d={`M-270 -100Q0 -80 270 -108`} stroke={CRO.base} strokeWidth={12} opacity={.6} fill="none"/>
      <path d={plates} fill={SCUTE} opacity={.88}/><path d={keels} stroke={lighten(CRO.base,.35)} strokeWidth={3.4} fill="none" opacity={.7} {...R}/>
      <path d={`M-150 -176l30 40l24 -36M20 -180l24 44l30 -40M140 -180l16 30`} stroke={CRO.deep} strokeWidth={10} opacity={.4} fill="none" {...R}/></g>}>
     <path d={plates} stroke={CRO.deep} strokeWidth={2.4} fill="none" opacity={.8}/>
     <path d={CSCALE} stroke={CRO.line} strokeWidth={2.4} fill="none" opacity={.5} {...R}/>
     <path d={`M-260 -70H270M-260 -56H270M-260 -48H270`} stroke={BEL.line} strokeWidth={2} opacity={.28}/>
     <Crease a={[170,-172]} c={[196,-120]} b={[176,-70]} w={8} col={CRO.line} op={.5}/>
     <Crease a={[-190,-170]} c={[-170,-120]} b={[-196,-66]} w={8} col={CRO.line} op={.45}/>
     <Scratch x={20} y={-120} a={-50} l={70} k={dm} tn={CRO}/><Smudge x={-100} y={-100} r={90} k={dm}/>
    </SH>
   </g>
  </g>
  <CLeg a={X.hip} f={X.hN} W={q.lh[2]} tn={CRO} air={X.air(X.hN)} claw={0} hind near/>
  <CLeg a={X.sh} f={X.fN} W={q.lf[2]} tn={CRO} air={X.air(X.fN)} claw={claw} near/>
  <g transform={X.hg}><CHead p={p} t={t} e={e}/></g>
 </g>;
 return <Two>{body}</Two>;
};

export const HEAVY:Record<string,ArtFC>={hippo:Hippo,croc:Croc};
void LWD;void P2;void darken;
