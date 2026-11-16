// Big cats (lion, tiger) for art v3. Stylised anatomy: deep chest and tucked belly, scapula and haunch masses, fore leg with
// backward elbow, digitigrade hind leg with knee forward and hock back, broad paws with retractable claws (out when attacking),
// species heads (lion: long nose bridge, dark nose leather, clumped two-tone mane; tiger: round skull, white cheek ruff,
// eye-spots, clipped stripe pattern on every part).
import React from 'react';
import {Pt,PA,Tone,tone,Sh,Two,Col,Line,Crease,Eye3,Scratch,Smudge,exprOf,EX,cr,tube,clump,clumpsAlong,furEdge,stripe,fang,ik,bz,add,rad,c01,mix,hs,P2,INK,LWD,R,TEETH,GUM,MOUTH,TONGUE,darken,lighten} from './core';
import {QSKS,quadRig} from './skel';

type Cat={k:'lion'|'tiger';tn:Tone;far:Tone;belly:Tone;nose:string;iris:string;tail:Tone};
const LION:Cat={k:'lion',tn:tone('#D8A35A','#A9733A','#F7D9A0','#7A4E22','#8A5A2C'),far:tone('#B08048','#86602F','#C69A60','#5E3E1C'),belly:tone('#F2DDB2','#CDA978','#FFF3D6'),nose:'#6B3B36',iris:'#D99A1E',tail:tone('#D8A35A','#A9733A','#F7D9A0','#7A4E22')};
const TIGER:Cat={k:'tiger',tn:tone('#EC8430','#B5551A','#FFC27E','#7A3210','#8E3C10'),far:tone('#C2661F','#93491A','#D47A33','#64300E'),belly:tone('#FFF6E6','#D9C9B4','#FFFFFF'),nose:'#E2847C',iris:'#E0B020',tail:tone('#EC8430','#B5551A','#FFC27E','#7A3210')};
const MANE=tone('#8A4A1E','#5C2E10','#C27A3A','#3A1A08','#4A240C'),MANE2=tone('#B76A2C','#87481C','#E6A060','#4E2810','#5E3214');
const STRIPE='#22161C';
type TB=ReturnType<typeof tube>;
const along=(pts:Pt[],u:number):Pt=>{const x=u*(pts.length-1),i=Math.min(pts.length-2,Math.floor(x)),f=x-i;return [mix(pts[i][0],pts[i+1][0],f),mix(pts[i][1],pts[i+1][1],f)];};
// stripes that wrap a tube: tapered leaves from alternating sides, reaching `reach` of the local width
const bands=(T:TB,seed:number,us:number[],reach:number)=>us.map((u,i)=>{const side=(i+seed)%2===0,a=along(side?T.R:T.L,u),b=along(side?T.L:T.R,u+(hs(i,seed)-.5)*.04),ang=Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI,w=Math.hypot(b[0]-a[0],b[1]-a[1]);
 return stripe(a,ang,w*reach*(.75+.4*hs(i,seed+1)),Math.max(10,w*.2),(hs(i,seed+2)-.5)*w*.3);}).join('');

// ---------- limbs ----------
const paw=(w:number,A:number)=>`M${-.44*w} ${A}C${-.58*w} ${A*.2} ${-.46*w} -22 ${-.06*w} -25C${.32*w} -27 ${.58*w} -8 ${.64*w} ${A*.55}C${.67*w} ${A*.86} ${.6*w} ${A} ${.5*w} ${A}Z`;
const Paw:React.FC<{f:Pt;w:number;A:number;tn:Tone;air:number;claw:number;pat?:React.ReactNode}>=({f,w,A,tn,air,claw,pat})=>{
 const pr=air*28;
 return <g transform={`translate(${f[0]} ${f[1]}) rotate(${pr})`}>
  {claw>0&&<Col>{[.28,.44,.58].map((u,i)=><path key={i} d={fang(w*u,A-4,14+16*claw,9,1,10*claw)} fill="#F4EEE0" stroke={INK} strokeWidth={3.5} {...R}/>)}</Col>}
  {claw>0&&<g opacity={0}>{/* claws are colour-only so the silhouette stays a clean paw */}</g>}
  <Sh d={paw(w,A)} tn={tn} sh={[8,-12]} rim={[-5,6]} pat={pat} ao={[[-.2*w,A,w*.5]]}>
   <path d={`M${.18*w} ${A*.05}q-4 ${A*.5} 2 ${A*.95}M${.38*w} ${A*.1}q-2 ${A*.45} 3 ${A*.9}`} stroke={tn.line} strokeWidth={LWD} fill="none" {...R}/>
  </Sh>
 </g>;
};
// fore leg: shoulder -> elbow (points back) -> wrist -> paw
const Fore:React.FC<{a:Pt;f:Pt;W:number;tn:Tone;air:number;claw:number;tuft?:boolean;pat?:(T:TB)=>React.ReactNode;near?:boolean}>=({a,f,W,tn,air,claw,tuft,pat,near})=>{
 const wr:Pt=[f[0]-4,f[1]-24],el=ik(a,wr,118,128,1),fm:Pt=[mix(el[0],wr[0],.45)+3,mix(el[1],wr[1],.45)],top:Pt=[a[0]+12,a[1]-78];
 const T=tube([top,a,el,fm,wr],[W*1.3,W*1.2,W*.7,W*.56,W*.46]);
 return <g>
  <Sh d={T.d} tn={tn} sh={[16,-6]} rim={[-7,4]} edge={!near} ao={[[el[0]-W*.2,el[1],W*.55]]} pat={pat?.(T)}>
   {tuft&&<path d={clump([el[0]-W*.25,el[1]-6],150,W*.5,W*.4,.3)+clump([el[0]-W*.15,el[1]+10],130,W*.42,W*.3,.25)} fill={tn.shade}/>}
   <path d={`M${P2([a[0]+W*.3,a[1]+10])}Q${P2([el[0]+W*.38,el[1]-30])} ${P2([fm[0]+W*.26,fm[1]])}`} stroke={tn.line} strokeWidth={LWD} fill="none" opacity={.7} {...R}/>
  </Sh>
  {near&&<Line d={cr(T.L.slice(1),false)+cr(T.R.slice(1),false)} w={4.5}/>}
  {tuft&&<Col><path d={clump([el[0]-W*.28,el[1]-4],152,W*.55,W*.42,.3)} fill={tn.shade} stroke={INK} strokeWidth={3}/></Col>}
  <Paw f={f} w={W*.98} A={28} tn={tn} air={air} claw={claw}/>
 </g>;
};
// hind leg: hip -> knee (forward) -> hock (back) -> paw; the haunch is the fat top of the tube
const Hind:React.FC<{a:Pt;f:Pt;W:number;tn:Tone;air:number;pat?:(T:TB)=>React.ReactNode;near?:boolean}>=({a,f,W,tn,air,pat,near})=>{
 const hk:Pt=[f[0]-W*.42,f[1]-86],kn=ik(a,hk,122,120,-1),wr:Pt=[f[0]-8,f[1]-20],top:Pt=[a[0]-34,a[1]-86];
 const T=tube([top,a,kn,hk,wr],[W*1.55,W*1.42,W*.62,W*.34,W*.4]);
 return <g>
  <Sh d={T.d} tn={tn} sh={[18,-8]} rim={[-8,5]} edge={!near} ao={[[kn[0]+W*.1,kn[1]-10,W*.5],[hk[0],hk[1],W*.3]]} pat={pat?.(T)}>
   <path d={`M${P2([a[0]+W*.55,a[1]-30])}Q${P2([kn[0]+W*.1,kn[1]-50])} ${P2([kn[0]-W*.05,kn[1]+16])}`} stroke={tn.line} strokeWidth={LWD} fill="none" opacity={.7} {...R}/>
  </Sh>
  {near&&<Line d={cr(T.L.slice(1),false)+cr(T.R.slice(1),false)} w={4.5}/>}
  <Paw f={f} w={W*.8} A={28} tn={tn} air={air} claw={0}/>
 </g>;
};

// ---------- torso + tail ----------
const torsoPts=(k:Cat['k']):Pt[]=>{
 const belly=furEdge([[150,-196],[60,-205],[-40,-236],[-140,-250]],k==='lion'?7:5,k==='lion'?16:10,-40,3).slice(1,-1);
 return [[-302,-402],[-222,-442],[-120,-436],[-30,-428],[60,-442],[150,-464],[232,-452],[288,-398],[306,-322],[288,-250],[232,-206],...belly,[-212,-258],[-276,-280],[-322,-326],[-328,-372]];};
const TORSO={lion:cr(torsoPts('lion')),tiger:cr(torsoPts('tiger'))};
// tiger stripe field over a region: stripes hang from the top line, deterministic
const torsoStripes=()=>{let d='';for(let i=0;i<11;i++){const x=-270+i*52+(hs(i,4)-.5)*14,top=-450+Math.abs(x)*.02;d+=stripe([x,top-10],78+(hs(i,5)-.5)*14,110+hs(i,6)*70,20+hs(i,7)*8,(hs(i,8)-.5)*30,i%3===1?38:i%3===2?-34:0);}
 for(let i=0;i<6;i++){const x=-240+i*70;d+=stripe([x+20,-226],-96+(hs(i,9)-.5)*20,36+hs(i,10)*20,12,6);}return d;};
const TS=torsoStripes();
const legStripes=(seed:number)=>(d:string)=>{void d;let s='';for(let i=0;i<7;i++){const y=-460+i*58+hs(i,seed)*10;s+=stripe([-400,y],8+(hs(i,seed+1)-.5)*16,900,14+hs(i,seed+2)*6,(hs(i,seed+3)-.5)*24);}return <g><path d={s} fill={STRIPE} opacity={.92}/></g>;};
// fore/hind stripes are world-space horizontal bands broken by gaps: draw as dashed thick strokes clipped by the leg
const LegBands:React.FC<{seed:number}>=({seed})=><path d={Array.from({length:8}).map((_,i)=>{const y=-420+i*52+hs(i,seed)*12;return `M-2000 ${y}l4000 ${(hs(i,seed+1)-.5)*40}`;}).join('')} stroke={STRIPE} strokeWidth={13} strokeDasharray="70 34 40 60" strokeDashoffset={seed*17} fill="none" opacity={.9}/>;
const tailPts=(p:PA,t:number):Pt[]=>{const sw=18*Math.sin(t*.11)+30*p.rear-14*p.stride*Math.sin(t*.8),c:[Pt,Pt,Pt,Pt]=[[-296,-372],[-372,-330-sw*.2],[-396-sw*.6,-250+sw],[-360-sw*.9,-178+sw*1.6]];return Array.from({length:9}).map((_,i)=>bz(c,i/8));};

// ---------- heads ----------
const ring=(cx:number,cy:number,rx:number,ry:number,n:number,dep:number,sweep:number,seed:number,a0=0,a1=360):Pt[]=>{const o:Pt[]=[];
 for(let i=0;i<n*2;i++){const u=i/(n*2),a=rad(a0+(a1-a0)*u),tip=i%2===1,k=tip?1+dep*(.75+.5*hs(i,seed)):1,sw=tip?rad(sweep):0;o.push([cx+Math.cos(a+sw)*rx*k,cy+Math.sin(a+sw)*ry*k]);}return o;};
const earP=(x:number,y:number,s:number):Pt[]=>[[x-28*s,y+22*s],[x-40*s,y-18*s],[x-22*s,y-52*s],[x+6*s,y-58*s],[x+28*s,y-34*s],[x+30*s,y+8*s]];
const Ear:React.FC<{x:number;y:number;s:number;a:number;tn:Tone;inner:string;spot?:boolean;nick:number}>=({x,y,s,a,tn,inner,spot,nick})=>{
 const pts=earP(x,y,s);if(nick>.5)pts.splice(3,0,[x-10*s,y-46*s]);
 return <g transform={`rotate(${a} ${x} ${y+20*s})`}><Sh d={cr(pts)} tn={tn} sh={[6,-10]} rim={[-4,4]}>
  {spot?<><path d={cr(earP(x+2,y,s*.92))} fill={STRIPE}/><ellipse cx={x-4*s} cy={y-24*s} rx={11*s} ry={9*s} fill="#FFF6E6"/></>:<path d={cr(earP(x+6*s,y+6*s,.62*s))} fill={inner}/>}
 </Sh></g>;};

const Head:React.FC<{c:Cat;p:PA;t:number;e:EX}>=({c,p,t,e})=>{
 const L=c.k==='lion',dm=p.dmg??0,jw=c01(p.jaw)*30*(1-e.grit*.6)+e.grit*3,J:Pt=[84,40],open=jw>5;
 const earA=-6+6*Math.sin(t*.07)-e.snarl*32-e.hurt*40+e.smug*6;
 const skull:Pt[]=L?[[-46,-54],[-22,-128],[48,-166],[122,-160],[176,-136],[206,-110],[242,-90],[270,-68],[288,-42],[282,-14],[262,8],[224,26],[170,38],[120,44],[60,58],[0,52],[-38,20]]
  :[[-42,-50],[-22,-130],[48,-172],[130,-164],[186,-132],[214,-102],[242,-82],[268,-62],[282,-36],[274,-10],[254,8],[220,24],[170,36],[120,44],[60,56],[0,50],[-34,20]];
 const S=cr(skull),jaw=cr([[74,40],[130,46],[190,38],[222,32],[226,44],[208,56],[156,66],[104,66],[74,56]]);
 const muz=cr(L?[[160,-34],[226,-50],[276,-36],[286,0],[256,24],[196,38],[140,34],[146,4]]:[[162,-30],[222,-46],[268,-30],[280,0],[252,22],[196,36],[140,32],[146,4]]);
 const snarlY=e.snarl*10;
 const mouth=open&&<Col><path d={`M${J[0]+10} ${J[1]-6}L250 18L${P2(add(J,[170*Math.cos(rad(jw)),170*Math.sin(rad(jw))+8]))}Z`} fill={MOUTH} stroke={INK} strokeWidth={5} {...R}/></Col>;
 const lower=<g transform={`rotate(${jw} ${J[0]} ${J[1]})`}>
  {open&&<Col><path d={`M100 46Q170 30 228 40L222 54L106 60Z`} fill={TONGUE} stroke={INK} strokeWidth={4} {...R}/><path d={fang(214,40,22+8*e.snarl,13,-1,-4)+fang(186,42,10,9,-1)} fill={TEETH} stroke={INK} strokeWidth={3.5} {...R}/></Col>}
  <Sh d={jaw} tn={c.belly} sh={[6,-12]} rim={[-4,5]}><path d={`M90 64Q170 70 240 52`} stroke={c.belly.line} strokeWidth={LWD} fill="none" opacity={.6}/></Sh>
 </g>;
 const muzzleDots=<g>{[[200,-6],[218,-12],[236,-8],[208,8],[228,6],[246,2]].map(([x,y],i)=><circle key={i} cx={x} cy={y} r={3.6} fill={darken(c.belly.base,.45)}/>)}</g>;
 const tiger=!L&&<g>
  <path d={stripe([60,-170],100,52,16,-6)+stripe([90,-172],92,40,12,4)+stripe([30,-160],108,46,12,-8)+stripe([-30,-90],10,70,16,-10,30)+stripe([-36,-30],4,84,18,10,-28)+stripe([-20,30],-8,70,14,8)+stripe([100,-6],-170,46,12,8)+stripe([120,-130],164,40,10,-4)} fill={STRIPE}/>
  <ellipse cx={168} cy={-128} rx={24} ry={11} fill="#FFF6E6" transform="rotate(-14 168 -128)"/>
  <path d={cr([[90,-30],[160,-40],[170,10],[120,40],[60,40]])} fill="#FFF6E6"/>
 </g>;
 const lionMarks=L&&<g><path d={`M170 -82Q184 -58 176 -36`} stroke={'#5A341A'} strokeWidth={6} fill="none" {...R}/><path d={clumpsAlong([[0,-150],[60,-170],[120,-160],[170,-140]],6,22,10,-150,8)} fill={c.tn.shade} opacity={.5}/></g>;
 return <g>
  {L&&<g transform={`rotate(${3*Math.sin(t*.06)+e.snarl*-3} 30 -10)`}>
   <Sh d={cr(ring(14,-4,184,212,19,.13,-9,11))} tn={MANE} sh={[14,-22]} rim={[-10,8]} ao={[[120,40,140]]}>
    <path d={clumpsAlong([[-120,-120],[-170,0],[-130,140],[0,200]],9,70,28,170,21)} fill={MANE.deep} opacity={.55}/>
   </Sh>
   <Sh d={cr(ring(46,-16,150,168,15,.12,-10,17,-200,160))} tn={MANE2} sh={[10,-16]} rim={[-8,6]} lw={3.5}>
    <path d={clumpsAlong([[-40,-150],[-120,-60],[-110,80],[20,150]],10,60,22,160,31)+clumpsAlong([[20,-170],[110,-190],[160,-150],[190,-120]],5,46,18,-160,41)} fill={MANE2.shade} opacity={.7}/>
   </Sh>
  </g>}
  {!L&&<Sh d={cr([[-120,90],[-140,-30],[-60,-140],[60,-120],[120,60],[40,110]])} tn={c.tn} sh={[14,-20]} pat={<path d={stripe([-120,-40],14,140,20,10)+stripe([-130,30],0,140,18,-8)+stripe([-80,-110],40,100,18,6)} fill={STRIPE}/>}/>}
  {!L&&<Sh d={cr(furEdge([[70,-90],[-130,-90],[-140,90],[100,80]],8,34,-35,5))} tn={c.belly} sh={[8,-14]} rim={[-6,6]} pat={<path d={stripe([-60,-50],170,80,14,8)+stripe([-70,10],180,90,14,-6)+stripe([-40,50],190,60,12,4)} fill={STRIPE}/>}/>}
  <Ear x={L?8:-2} y={L?-150:-150} s={L?.95:1.05} a={earA} tn={L?c.tn:c.tn} inner={L?'#6E4A2C':'#FFE4D0'} spot={!L} nick={dm}/>
  {mouth}{lower}
  <Sh d={S} tn={c.tn} sh={[12,-26]} rim={[-9,8]} ao={[[150,-96,46]]} pat={<g><path d={muz} fill={c.belly.base}/>{tiger}{lionMarks}<path d={cr([[60,10],[120,0],[150,30],[100,56],[40,50]])} fill={c.belly.base} opacity={L?.55:0}/></g>}>
   {muzzleDots}
   <path d={`M${206} ${-104+e.snarl*4}Q${232} ${-90} ${254} ${-72}`} stroke={c.tn.line} strokeWidth={LWD} fill="none" opacity={.65}/>
   {e.snarl>.2&&<path d={`M214 -92q8 -10 18 -6M226 -82q8 -10 18 -6M206 -100q6 -10 16 -8`} stroke={INK} strokeWidth={3.5} fill="none" opacity={c01(e.snarl*1.5)} {...R}/>}
   <Scratch x={60} y={-120} a={-30} l={70} k={dm-.3} tn={c.tn}/>
  </Sh>
  <Col>
   <path d={cr(L?[[250,-62],[284,-60],[294,-40],[280,-22],[262,-28],[250,-46]]:[[252,-58],[280,-56],[288,-38],[276,-22],[260,-28],[250,-44]])} fill={c.nose} stroke={INK} strokeWidth={5} {...R}/>
   <path d={`M262 -48q8 -8 18 -4`} stroke={lighten(c.nose,.4)} strokeWidth={4} fill="none" {...R}/>
   <path d={`M272 -22Q270 ${-4-snarlY} 258 ${4-snarlY}M272 -22q8 10 4 ${20-snarlY}`} stroke={INK} strokeWidth={4.5} fill="none" {...R}/>
   <path d={`M258 ${6-snarlY}Q210 ${24-snarlY*.4} 130 42`} stroke={INK} strokeWidth={5} fill="none" {...R}/>
   {(open||e.snarl>.3||e.grit>.4)&&<path d={fang(236,18-snarlY,26+e.snarl*14,15,1,-2)+fang(204,24-snarlY*.5,10,9,1)+fang(220,22-snarlY*.7,8,7,1)} fill={TEETH} stroke={INK} strokeWidth={3.5} {...R}/>}
   {e.grit>.4&&!open&&<path d={`M150 38L236 ${26-snarlY}`} stroke={INK} strokeWidth={6} {...R}/>}
   {e.smug>.3&&!open&&<path d={`M222 ${30}Q170 46 128 38Q112 34 106 18`} fill="none" stroke={INK} strokeWidth={6} {...R}/>}
   {e.snarl>.3&&<path d={`M128 42Q114 38 108 24`} fill="none" stroke={INK} strokeWidth={5} {...R}/>}
   {e.hurt>.4&&<path d={`M140 44Q180 30 230 40`} fill="none" stroke={INK} strokeWidth={5} {...R}/>}
   {[0,1,2].map(i=><path key={i} d={`M${232+i*4} ${-4+i*10}q${60} ${-10+i*8} ${110} ${-30+i*20}`} stroke="#FFFDF6" strokeWidth={2.4} fill="none" opacity={.85}/>)}
  </Col>
  {!L&&<Sh d={cr(furEdge([[-50,74],[-40,30],[0,-20],[40,-56]],6,34,-25,13).concat([[70,-30],[60,20],[20,60]] as Pt[]))} tn={c.belly} sh={[6,-12]} rim={[-5,5]} lw={3.5} pat={<path d={stripe([40,-10],195,70,12,-8)+stripe([30,30],185,70,12,6)} fill={STRIPE}/>}/>}
  <Eye3 x={L?150:148} y={-90} r={27} p={{...p,pupil:p.pupil*.85}} t={t} iris={c.iris} skin={c.tn.base} brow={darken(c.tn.shade,.42)} tilt={-10}/>
  {p.sweat>.5&&<Col><path d={`M40 -170q14 22 0 34q-14 -12 0 -34Z`} fill="#9FD8F0" stroke={INK} strokeWidth={4} opacity={1-((t%22)/22)} transform={`translate(0 ${(t%22)*2})`}/></Col>}
 </g>;
};

const BigCat:React.FC<{c:Cat;p:PA;t:number}>=({c,p,t})=>{
 const X=quadRig(QSKS[c.k],p,t),e=exprOf(p),dm=p.dmg??0,L=c.k==='lion',q=QSKS[c.k];
 const claw=c01(Math.max((p.swipe??0)*2,X.r*1.4,e.snarl*.6));
 const tp=tailPts(p,t),tl=tube(tp,L?[38,34,30,27,25,23,22,21,20]:[46,44,42,40,38,36,34,32,30]);
 const legPat=(seed:number)=>L?undefined:(T:TB)=><path d={bands(T,seed,[.3,.45,.6,.74,.86],.7)} fill={STRIPE}/>;
 const body=<g>
  <Hind a={X.hipF} f={X.hF} W={q.lh[2]*.92} tn={c.far} air={X.air(X.hF)} pat={legPat(2)}/>
  <Fore a={X.shF} f={X.fF} W={q.lf[2]*.92} tn={c.far} air={X.air(X.fF)} claw={claw} pat={legPat(3)}/>
  <g transform={X.tg}>
   <Sh d={tl.d} tn={c.tail} sh={[8,-10]} rim={[-6,5]} pat={!L?<path d={bands(tl,9,[.2,.32,.44,.56,.68,.8,.9],1.1)} fill={STRIPE}/>:undefined}/>
   {L?<g transform={`translate(${tp[8][0]} ${tp[8][1]})`}><Sh d={cr([[-16,-14],[-30,14],[-18,48],[4,56],[22,30],[18,-8]])} tn={MANE} sh={[6,-10]} rim={[-5,4]}><path d={clump([0,10],100,40,14,.2)} fill={MANE.deep}/></Sh></g>
    :<g transform={`translate(${tp[8][0]} ${tp[8][1]})`}><Sh d={cr([[-14,-8],[-20,16],[0,30],[18,14],[14,-10]])} tn={tone(STRIPE,'#100A0E','#4A3A44')}/></g>}
   <g transform={`translate(0 -106) scale(1 ${1+.012*X.br}) translate(0 106)`}>
    <Sh d={TORSO[c.k]} tn={c.tn} sh={[18,-46]} rim={[-10,10]} ao={[[250,-380,70],[-150,-250,80],[160,-210,70]]}
     pat={<g><path d={cr([[300,-280],[230,-212],[120,-196],[0,-222],[-130,-246],[-240,-262],[-260,-200],[300,-200]])} fill={c.belly.base} opacity={L?.75:1}/>{!L&&<path d={TS} fill={STRIPE}/>}</g>}>
     <path d={clumpsAlong([[200,-210],[100,-196],[0,-226],[-130,-248]],10,26,9,150,7)} fill={c.tn.shade} opacity={.55}/>
     <path d={clumpsAlong([[-260,-420],[-120,-438],[40,-440],[150,-462]],9,22,8,170,9)} fill={c.tn.rim} opacity={.5}/>
     <Crease a={[124,-452]} c={[86,-370]} b={[132,-290]} w={9} col={c.tn.line} op={.55}/>
     <Crease a={[-150,-430]} c={[-112,-340]} b={[-168,-262]} w={10} col={c.tn.line} op={.55}/>
     <Crease a={[-40,-360]} c={[0,-320]} b={[-20,-260]} w={6} col={c.tn.line} op={.35}/>
     <Scratch x={30} y={-400} a={-24} l={110} k={dm} tn={c.tn}/>
     <Smudge x={-120} y={-300} r={90} k={dm}/>
    </Sh>
   </g>
  </g>
  <Hind a={X.hip} f={X.hN} W={q.lh[2]} tn={c.tn} air={X.air(X.hN)} pat={legPat(5)} near/>
  <Fore a={X.sh} f={X.fN} W={q.lf[2]} tn={c.tn} air={X.air(X.fN)} claw={claw} tuft={L} pat={legPat(6)} near/>
  <g transform={X.hg}><Head c={c} p={p} t={t} e={e}/></g>
 </g>;
 return <Two>{body}</Two>;
};
export const Lion:React.FC<{p:PA;t:number}>=({p,t})=><BigCat c={LION} p={p} t={t}/>;
export const Tiger:React.FC<{p:PA;t:number}>=({p,t})=><BigCat c={TIGER} p={p} t={t}/>;
void legStripes;void ik;
