// Swimmers for art v3: orca (male, tall straight dorsal, paddle pectorals, notched flukes, clipped black/white pattern, conical
// interlocking teeth) and great white shark (conical snout, counter-shading with a sharp irregular line, five gill slits,
// sickle pectorals, lunate tail with the larger upper lobe, 2nd dorsal + anal fin, caudal keel, serrated teeth, jaw protrusion).
// Same local frame as Rig.tsx SWIM: facing right, body x -360..446, tail pivot tp, eye/head as in SWIM, so GEO/headPos stay valid.
import React,{useContext} from 'react';
import {Pt,PA,Tone,tone,Sh,Two,Col,Line,Crease,Eye3,Scratch,Smudge,Pass,exprOf,cr,fang,add,rot,mix,mixP,c01,hs,P2,INK,LWD,R,TEETH,GUM,MOUTH,TONGUE,darken,lighten} from './core';
import {swimRig} from './skel';
import type {ArtFC} from './index';

// ---------- helpers ----------
// closed path from smooth open segments joined at sharp corners
const poly=(segs:Pt[][])=>segs.map((s,i)=>{const d=cr(s,false);return i?d.replace(/^M/,'L'):d;}).join('')+'Z';
const polyAt=(pts:Pt[],u:number):Pt=>{const x=c01(u)*(pts.length-1),i=Math.min(pts.length-2,Math.floor(x));return mixP(pts[i],pts[i+1],x-i);};
const lineD=(pts:Pt[])=>'M'+pts.map(P2).join('L');
const lit=(sh:Pt,a:number):Pt=>rot(sh,-a); // world light offset -> local frame of a rotated group
// serrated triangular tooth: base centred on (x,y), apex dir*l away, two saw notches per edge
const sTooth=(x:number,y:number,l:number,w:number,dir:1|-1,lean=0)=>{
 const A:Pt=[x-w/2,y],B:Pt=[x+w/2,y],T:Pt=[x+lean,y+dir*l],us=[.3,.46,.62,.78];
 const edge=(P:Pt,Q:Pt,s:number)=>us.map((u,i)=>[mix(P[0],Q[0],u)+(i%2?w*.075*s:0),mix(P[1],Q[1],u)] as Pt);
 return 'M'+[A,...edge(A,T,1),T,...edge(T,B,-1).reverse().reverse(),B].map(P2).join('L')+'Z';};
const drop=(x:number,y:number,t:number)=>{const u=((t%22)+22)%22/22;return <Col><path d={`M${x} ${y+50*u-24}q16 24 0 36q-16 -12 0 -36Z`} fill="#9FD8F0" stroke={INK} strokeWidth={5} opacity={1-u}/></Col>;};

// ---------- palettes ----------
const ORC=tone('#222A3E','#1A2238','#93ACDC','#070A14','#05070E');
const ORCF=tone('#1A2133','#10172A','#5F7299','#05080F','#05070E');
const OW=tone('#F5F8FB','#B4C2D8','#FFFFFF','#6C7B97','#3A4458');
const SAD='#98A5BE';
const GW=tone('#6E86A2','#475B76','#BAD0E6','#202C3E','#2A3646');
const GWF=tone('#566C86','#3D4F68','#8AA2BE','#1A2432','#222D3C');
const GWW=tone('#F4F7F9','#B2C0CF','#FFFFFF','#667588','#44505E');
const GUMT='#E0708A',GUMD='#A8405A';

// =====================================================================================================================
// ORCA
// =====================================================================================================================
const O_TP:Pt=[-330,-305],O_HJ:Pt=[252,-262],O_EYE:Pt=[322,-298];
const O_BODY=poly([
 [[450,-284],[446,-308],[426,-342],[388,-374],[332,-400],[262,-422],[172,-438],[72,-446],[-30,-446],[-130,-432],[-220,-404],[-288,-368],[-340,-326]],
 [[-340,-324],[-340,-290]],
 [[-340,-288],[-300,-268],[-220,-234],[-120,-198],[-20,-175],[70,-165],[150,-168],[208,-188],[242,-222],[252,-262]],
 [[252,-262],[300,-268],[360,-276],[410,-282],[450,-284]]]);
const O_JAW=poly([
 [[252,-262],[300,-268],[360,-276],[410,-282],[450,-284]],
 [[450,-284],[446,-262],[424,-240],[376,-222],[316,-208],[268,-203],[236,-208]],
 [[236,-208],[244,-236],[252,-262]]]);
const O_WHITE=cr([[480,-262],[390,-258],[300,-254],[240,-250],[170,-260],[100,-264],[22,-284],[-40,-326],[-96,-366],[-146,-392],[-186,-366],[-170,-318],[-214,-280],[-300,-272],[-390,-292],[-390,-90],[480,-90]]);
const O_PATCH='M340 -324C322 -352 262 -362 200 -346C232 -326 294 -306 340 -324Z';
const O_SADDLE=cr([[-92,-440],[-150,-428],[-228,-406],[-290,-376],[-262,-362],[-206,-366],[-146,-378],[-100,-398]]);
const O_TAIL='M70 -22C10 -22 -50 -44 -130 -100C-180 -130 -230 -152 -274 -152C-260 -112 -234 -62 -186 -4C-234 52 -260 112 -272 154C-232 152 -180 130 -130 100C-60 56 0 30 70 24Z';
const O_PECT='M-26 -10C30 -16 64 30 72 100C80 168 58 224 22 234C-10 238 -40 188 -52 120C-60 70 -52 10 -26 -10Z';
const orcaDorsal=(dm:number)=>dm>.4?poly([[[-100,-428],[-82,-490],[-64,-526]],[[-64,-526],[-40,-546],[-63,-562]],[[-63,-562],[-40,-606],[-12,-654],[14,-694]],[[14,-694],[50,-626],[86,-528],[114,-432]],[[114,-432],[10,-420],[-100,-428]]])
 :poly([[[-100,-428],[-76,-508],[-46,-590],[-10,-654],[14,-694]],[[14,-694],[50,-626],[86,-528],[114,-432]],[[114,-432],[10,-420],[-100,-428]]]);

const OrcaPect:React.FC<{at:Pt;a:number;tn:Tone;sc:number;far?:boolean}>=({at,a,tn,sc,far})=>
 <g transform={`translate(${at[0]} ${at[1]}) rotate(${a}) scale(${sc})`}>
  <Sh d={O_PECT} tn={tn} sh={lit([14,-26],a)} rim={lit([-9,10],a)} ao={[[-4,4,32]]} lw={far?4:4.5}>
   <path d="M-8 30C4 90 16 150 8 214" stroke={lighten(tn.base,.22)} strokeWidth={9} fill="none" opacity={.38} {...R}/>
   <path d="M-34 40C-40 100 -30 150 -6 206" stroke={tn.deep} strokeWidth={7} fill="none" opacity={.4} {...R}/>
  </Sh>
 </g>;

const Orca:ArtFC=({p,t})=>{
 const X=swimRig(p,t),e=exprOf(p),dm=p.dmg??0,open0=Math.max(c01(p.jaw)*24,e.snarl*17),jw=open0<6&&e.grit>.4?6:open0,open=jw>5;
 const fl=X.fl,pa=44+fl+p.stride*10,tailK=1-.12*Math.abs(Math.sin(t*.3))*p.stride;
 const mY=(x:number)=>-262+(x-252)*(-22/198);
 const tipJ=add(O_HJ,rot([198,-22],jw));
 const ups=Array.from({length:7}).map((_,i)=>{const x=296+i*23;return {x,y:mY(x),l:(30+8*Math.sin((i+.5)/7*Math.PI))*(1+.18*e.snarl),w:18};});
 const lows=Array.from({length:6}).map((_,i)=>{const x=307+i*23;return {x,y:mY(x),l:26+7*Math.sin((i+.5)/6*Math.PI),w:16};});
 const body=<g transform={X.g}>
  {/* far pectoral, tail, dorsal sit behind the body so their roots tuck under the skin */}
  <OrcaPect at={[200,-212]} a={64-fl} tn={ORCF} sc={.8} far/>
  <g transform={`translate(${O_TP[0]} ${O_TP[1]}) rotate(${X.beat}) scale(${tailK} 1)`}>
   <Sh d={O_TAIL} tn={ORC} sh={lit([10,-26],X.beat)} rim={lit([-8,8],X.beat)} ao={[[-186,-2,22]]}>
    <path d="M60 2C-20 4 -100 4 -176 -2" stroke={ORC.deep} strokeWidth={8} fill="none" opacity={.5} {...R}/>
    <path d="M-150 -104C-196 -124 -240 -142 -266 -146M-150 102C-196 124 -236 140 -266 148" stroke={ORC.rim} strokeWidth={7} fill="none" opacity={.75} {...R}/>
    <path d="M-60 30C-120 60 -190 100 -262 148L-270 154C-230 152 -180 130 -130 100C-100 76 -60 56 -20 42Z" fill="#3A4766" opacity={.55}/>
    <path d="M30 -22C-40 -42 -120 -80 -200 -122" stroke="#C7D6F4" strokeWidth={3} fill="none" opacity={.35} {...R}/>
   </Sh>
  </g>
  <Sh d={orcaDorsal(dm)} tn={ORC} sh={[14,-26]} rim={[-9,8]} ao={[[10,-430,44]]}>
   <path d="M60 -440C50 -520 34 -600 12 -668" stroke="#C3D2F2" strokeWidth={6} fill="none" opacity={.4} {...R}/>
      <path d="M-20 -470C-6 -530 4 -580 8 -620" stroke={ORC.line} strokeWidth={LWD} fill="none" opacity={.5} {...R}/>
   <Scratch x={-4} y={-600} a={-12} l={70} k={dm-.5} tn={ORC}/>
  </Sh>
  {/* open mouth interior */}
  {open&&<Col><path d={`M${O_HJ[0]} ${O_HJ[1]}L450 -284L${P2(tipJ)}Z`} fill={MOUTH} stroke={INK} strokeWidth={7} {...R}/></Col>}
  <g transform={`rotate(${jw} ${O_HJ[0]} ${O_HJ[1]})`}>
   {open&&<Col><path d={cr([[262,-254],[292,-276],[340,-288],[388,-292],[396,-278],[344,-266],[296,-250]])} fill={TONGUE} stroke={INK} strokeWidth={4} {...R}/></Col>}
   <Sh d={O_JAW} tn={OW} sh={[8,-18]} rim={[-5,6]} ao={[[250,-222,46]]}>
    <path d="M262 -218C320 -214 392 -236 436 -270" stroke={OW.shade} strokeWidth={5} fill="none" opacity={.7} {...R}/>
    <path d="M300 -240C344 -236 392 -248 424 -268" stroke={OW.shade} strokeWidth={3} fill="none" opacity={.5} {...R}/>
   </Sh>
   {open&&<Col>
    <path d={lineD([[270,-262],[300,-267],[360,-275],[420,-281]])} stroke={GUM} strokeWidth={9} fill="none" {...R}/>
    {lows.map((q,i)=><path key={i} d={fang(q.x,q.y,q.l,q.w,-1,-3)} fill={TEETH} stroke={INK} strokeWidth={3.5} {...R}/>)}
   </Col>}
  </g>
  <Sh d={O_BODY} tn={ORC} sh={[14,-40]} rim={[-12,13]} ao={[[10,-446,50],[262,-252,30]]}
   pat={<g>
    <path d={O_WHITE} fill={OW.base}/>
    <path d={O_SADDLE} fill={SAD}/>
    <path d={O_PATCH} fill="#F7F9FC"/>
    <path d="M-100 -394C-150 -378 -214 -370 -262 -366" stroke="#B8C2D6" strokeWidth={5} fill="none" opacity={.7} {...R}/>
   </g>}
   over={<g>
    <defs><linearGradient id="og1" gradientUnits="userSpaceOnUse" x1="0" y1="-446" x2="0" y2="-250"><stop offset="0" stopColor="#A9C0F0" stopOpacity={.34}/><stop offset=".5" stopColor="#A9C0F0" stopOpacity={.08}/><stop offset="1" stopColor="#A9C0F0" stopOpacity={0}/></linearGradient></defs>
    <path d="M-346 -450H460V-250H-346Z" fill="url(#og1)"/>
    <path d="M388 -362C330 -394 228 -420 120 -428C20 -434 -70 -426 -140 -408C-70 -416 20 -422 120 -418C230 -410 330 -388 388 -362Z" fill="#E4EEFF" opacity={.6}/>
    <ellipse cx={366} cy={-352} rx={26} ry={9} fill="#FFFFFF" opacity={.6} transform="rotate(-34 366 -352)"/>
    <path d="M250 -420q30 -4 52 6" stroke="#FFFFFF" strokeWidth={5} fill="none" opacity={.5} {...R}/>
   </g>}>
   {/* eye socket for contrast, blowhole, skin sheen, rake scars */}
   <ellipse cx={O_EYE[0]+2} cy={O_EYE[1]} rx={30} ry={24} fill="#3C4866" opacity={.85}/>
   <path d="M268 -414q16 6 34 2" stroke="#05070E" strokeWidth={6} fill="none" opacity={.8} {...R}/>
   {[[300,-380,-120,-396],[240,-346,-60,-380],[290,-300,40,-322],[120,-312,-180,-322],[60,-244,-250,-280]].map(([x0,y0,x1,y1],i)=>
    <path key={i} d={`M${x0} ${y0}Q${(x0+x1)/2} ${(y0+y1)/2-14} ${x1} ${y1}`} stroke="#8DA2CC" strokeWidth={3} fill="none" opacity={.2+.04*i} {...R}/>)}
   <path d="M70 -330q40 -10 74 6M78 -316q40 -10 72 6M86 -302q36 -8 64 6" stroke="#9AAACF" strokeWidth={3} fill="none" opacity={.3+dm*.5} {...R}/>
   <Crease a={[150,-420]} c={[116,-340]} b={[150,-262]} w={9} col={ORC.deep} op={.45}/>
   <Crease a={[-120,-420]} c={[-80,-340]} b={[-140,-280]} w={8} col={ORC.deep} op={.4}/>
   <Crease a={[300,-244]} c={[330,-232]} b={[390,-236]} w={5} col={OW.shade} op={.8}/>
   <Scratch x={20} y={-390} a={-26} l={150} k={dm*1.3-.1} tn={ORC}/>
   <Scratch x={-60} y={-340} a={-14} l={110} k={dm*1.3-.4} tn={ORC}/>
  </Sh>
  {/* upper teeth hang from the lip, interlocking with the lower row */}
  {open&&<Col>
   <path d={lineD([[270,-262],[300,-267],[360,-275],[420,-281]])} stroke={GUM} strokeWidth={9} fill="none" {...R}/>
   {ups.map((q,i)=><path key={i} d={fang(q.x,q.y-1,q.l,q.w,1,-3)} fill={TEETH} stroke={INK} strokeWidth={3.5} {...R}/>)}
  </Col>}
  {/* mouth corner and expression lines */}
  <Col>
   {e.smug>.3&&!open&&<path d={`M252 -262Q${232} -270 ${232} -296M240 -268q-12 -8 -10 -24M300 -266q36 6 72 -10`} stroke={INK} strokeWidth={5.5} fill="none" {...R}/>}
   {e.hurt>.4&&!open&&<path d="M250 -260q-12 14 -34 12" stroke={INK} strokeWidth={5} fill="none" {...R}/>}
   {e.grit>.3&&!open&&<path d={lineD([[262,-264],[330,-272],[420,-282]])} stroke={INK} strokeWidth={5} fill="none" {...R}/>}
   {e.snarl>.3&&<path d="M312 -300q10 -12 24 -8M322 -312q8 -10 20 -6" stroke={INK} strokeWidth={4} fill="none" opacity={c01(e.snarl*1.5)} {...R}/>}
  </Col>
  <g transform={`translate(${O_EYE[0]-0} ${O_EYE[1]})`}><g transform={`translate(${-O_EYE[0]} ${-O_EYE[1]})`}>
   <Eye3 x={O_EYE[0]} y={O_EYE[1]} r={17} p={p} t={t} iris="#4A2E1C" skin={ORC.base} brow="#A8BDE8" tilt={-4} look={.3}/>
  </g></g>
  <OrcaPect at={[150,-205]} a={pa} tn={ORC} sc={1}/>
  {p.sweat>.5&&drop(O_EYE[0]-80,O_EYE[1]-90,t)}
 </g>;
 return <Two>{body}</Two>;
};

// =====================================================================================================================
// GREAT WHITE
// =====================================================================================================================
const S_TP:Pt=[-330,-310],S_HJ:Pt=[254,-238],S_EYE:Pt=[336,-326];
const S_MOUTH:Pt[]=[[254,-238],[300,-246],[350,-258],[392,-270],[420,-286],[440,-302],[452,-314]];
const S_BODY=poly([
 [[452,-314],[428,-334],[390,-358],[338,-384],[272,-408],[196,-426],[110,-437],[20,-440],[-70,-433],[-150,-418],[-220,-394],[-280,-362],[-340,-328]],
 [[-340,-328],[-340,-296]],
 [[-340,-296],[-290,-282],[-220,-264],[-140,-236],[-50,-206],[40,-190],[130,-186],[190,-196],[232,-214],[254,-238]],
 S_MOUTH]);
const S_JAW=poly([
 [[254,-238],[300,-246],[350,-258],[398,-270]],
 [[398,-270],[388,-248],[344,-226],[292,-210],[248,-204],[228,-208]],
 [[228,-208],[240,-224],[254,-238]]]);
const S_TAIL='M66 -24C20 -28 -22 -36 -52 -56C-98 -90 -150 -150 -250 -248C-232 -176 -196 -112 -152 -62C-132 -36 -114 -14 -108 6C-126 52 -160 100 -208 150C-150 124 -100 82 -58 52C-20 38 30 32 66 28Z';
const S_PECT='M26 -6C42 62 -6 148 -166 214C-138 150 -116 100 -88 58C-70 32 -58 10 -46 -8Z';
const S_DORS=(dm:number)=>dm>.4?poly([[[-76,-424],[-52,-486],[-28,-536]],[[-28,-536],[-6,-552],[-24,-566]],[[-24,-566],[-8,-596],[22,-646]],[[22,-646],[64,-566],[94,-490],[122,-428]],[[122,-428],[20,-418],[-76,-424]]])
 :poly([[[-76,-424],[-50,-488],[-20,-560],[22,-646]],[[22,-646],[64,-566],[94,-490],[122,-428]],[[122,-428],[20,-418],[-76,-424]]]);
const S_DORS2='M-206 -392C-190 -418 -172 -438 -156 -452C-148 -430 -140 -414 -118 -410C-150 -400 -180 -396 -206 -392Z';
const S_ANAL='M-200 -250C-190 -228 -172 -212 -156 -202C-152 -222 -142 -238 -126 -244C-150 -250 -176 -252 -200 -250Z';
const zig=()=>{const o:Pt[]=[];for(let i=0;i<=22;i++){const x=246-i*27+(hs(i,5)-.5)*12,base=-262+Math.max(0,(-x-80))*.1-Math.max(0,x-200)*.0,a=(i%2?-1:1)*(3+(i%4===0?12:5)*hs(i,3));o.push([x,base+a]);}return o;};
const S_WHITE='M254 -236L246 -262'+zig().map(q=>'L'+P2(q)).join('')+'L-390 -300L-390 -90L254 -90Z';
const denticles=()=>{let d='';for(let i=0;i<150;i++){const x=-330+hs(i,1)*660,y=-430+hs(i,2)*190,l=6+hs(i,3)*5;d+=`M${f(x)} ${f(y)}l${f(-l)} ${f(l*.25)}`;}return d;};
const f=(n:number)=>Math.round(n);
const DENT=denticles();

const DotEye:React.FC<{x:number;y:number;r:number;p:PA;t:number;skin:string;ridge:string}>=({x,y,r,p,t,skin,ridge})=>{
 const pass=useContext(Pass);if(pass==='sil')return null;
 const e=exprOf(p),blink=((t%97)+97)%97<3;
 if(e.hurt>.5)return <g>
  <path d={`M${x-r*1.1} ${y-r*.55}L${x+r*.7} ${y}L${x-r*1.1} ${y+r*.6}`} fill="none" stroke={INK} strokeWidth={r*.42} {...R}/>
  <path d={`M${x-r*1.5} ${y-r*1.5}Q${x} ${y-r*1.05} ${x+r*1.4} ${y-r*1.7}`} fill="none" stroke={darken(skin,.55)} strokeWidth={r*.4} {...R}/>
 </g>;
 const lidBack=blink?y+r*.2:y-r*(1.1-e.smug*1.05-e.snarl*.5-.35*c01(p.lid)),lidFront=blink?y+r*.2:y-r*(1.1-e.smug*1.0)+e.snarl*r*1.35+c01(p.lid)*r*.4;
 const lid=`M${x-r*1.6} ${y-r*2.2}H${x+r*1.6}V${lidFront}L${x-r*1.6} ${lidBack}Z`;
 const id='se'+Math.round(x*7+y);
 return <g>
  <ellipse cx={x} cy={y} rx={r*1.55} ry={r*1.35} fill={darken(skin,.78)} opacity={.55}/>
  <clipPath id={id}><circle cx={x} cy={y} r={r}/></clipPath>
  <circle cx={x} cy={y} r={r} fill="#07090D"/>
  <circle cx={x} cy={y} r={r*.74} fill="#10141C"/>
  <g clipPath={`url(#${id})`}>
   <circle cx={x-r*.28} cy={y-r*.3} r={r*.26} fill="#FFFFFF"/><circle cx={x+r*.3} cy={y+r*.38} r={r*.1} fill="#C8D8EE" opacity={.8}/>
   <path d={lid} fill={skin}/>
  </g>
  <circle cx={x} cy={y} r={r} fill="none" stroke={INK} strokeWidth={r*.2}/>
  <path d={`M${x-r*1.5} ${lidBack-r*.05}L${x+r*1.4} ${lidFront-r*.05}`} stroke={INK} strokeWidth={r*.34} {...R}/>
  <path d={`M${x-r*1.5} ${lidBack-r*.4-(e.snarl>.3?r*.2:0)}L${x+r*1.5} ${lidFront-r*.7+e.snarl*r*.3}`} stroke={ridge} strokeWidth={r*.38} opacity={.8} {...R}/>
 </g>;
};

const SharkPect:React.FC<{at:Pt;a:number;tn:Tone;sc:number;far?:boolean;dark?:boolean}>=({at,a,tn,sc,far})=>
 <g transform={`translate(${at[0]} ${at[1]}) rotate(${a}) scale(${sc})`}>
  <Sh d={S_PECT} tn={tn} sh={lit([14,-26],a)} rim={lit([-9,9],a)} ao={[[-8,2,30]]} lw={far?4:4.5}
   pat={<path d="M-190 240L-110 120L-60 150L-20 190L-60 250Z" fill="#14202C" opacity={far?0:.9}/>}>
   <path d="M20 10C34 70 -10 150 -150 214" stroke={lighten(tn.base,.3)} strokeWidth={5} fill="none" opacity={.45} {...R}/>
   <path d="M-40 6C-60 50 -90 90 -118 128" stroke={tn.deep} strokeWidth={4} fill="none" opacity={.35} {...R}/>
  </Sh>
 </g>;

const Shark:ArtFC=({p,t})=>{
 const X=swimRig(p,t),e=exprOf(p),dm=p.dmg??0,open0=Math.max(c01(p.jaw)*30,e.snarl*25),jw=open0<6&&e.grit>.4?6:open0,open=jw>5,k=c01(jw/26);
 const fl=X.fl,pa=12+fl+p.stride*10,tailK=1-.12*Math.abs(Math.sin(t*.3))*p.stride;
 const tipJ=add(S_HJ,rot([144,-32],jw));
 const U=(u:number):Pt=>polyAt(S_MOUTH.slice(0,5),u);
 // protruded upper jaw: pink gum band sliding forward/down out of the snout, serrated teeth hanging from it
 const gumTop=Array.from({length:9}).map((_,i)=>U(.12+i*.1));
 const gumBot=gumTop.map((q,i)=>[q[0]+8*k,q[1]+6+19*k-Math.abs(i-4)*.6*k] as Pt);
 const upT=gumBot.slice(0,9).map((q,i)=>({x:q[0],y:q[1]-2,l:(21+11*k)*(1-.25*Math.abs(i-4)/4),w:18}));
 const lowT=Array.from({length:9}).map((_,i)=>{const q=polyAt([[262,-240],[300,-246],[350,-258],[394,-270]],.08+i*.105);return {x:q[0],y:q[1]+2,l:(18+9*k)*(1-.25*Math.abs(i-4)/4),w:17};});
 const teethClosed=e.grit>.3&&!open;
 const body=<g transform={X.g}>
  <SharkPect at={[210,-210]} a={34-fl} tn={GWF} sc={.74} far/>
  <g transform={`translate(${S_TP[0]} ${S_TP[1]}) rotate(${X.beat}) scale(${tailK} 1)`}>
   <Sh d={S_TAIL} tn={GW} sh={lit([10,-28],X.beat)} rim={lit([-8,8],X.beat)} ao={[[-108,4,18]]}
    pat={<path d="M-90 8C-130 50 -170 96 -208 150L-150 124C-100 82 -58 52 -30 40L-90 8Z" fill={GWW.base} opacity={.0}/>}>
    <path d="M30 -24C-40 -38 -100 -76 -150 -126M30 30C-30 40 -90 72 -150 118" stroke={GW.deep} strokeWidth={4} fill="none" opacity={.35} {...R}/>
    <path d="M-60 -50C-110 -100 -160 -160 -230 -232" stroke="#D3E4F6" strokeWidth={5} fill="none" opacity={.45} {...R}/>
    <path d="M66 -4C20 -4 -40 0 -100 2" stroke={GW.deep} strokeWidth={5} fill="none" opacity={.4} {...R}/>
    <path d="M-100 -16C-150 -40 -190 -60 -214 -76M-100 30C-140 56 -168 80 -186 100" stroke={GW.line} strokeWidth={LWD} fill="none" opacity={.4} {...R}/>
   </Sh>
   {/* caudal keel flares at the peduncle (colour-only so the silhouette stays clean) */}
   <Col><path d="M66 -26C40 -34 10 -38 -22 -40L-8 -26Z" fill={GW.rim} stroke={INK} strokeWidth={3.5} {...R}/><path d="M66 28C40 38 10 40 -22 42L-8 28Z" fill={GWW.shade} stroke={INK} strokeWidth={3.5} {...R}/></Col>
  </g>
  <Sh d={S_DORS(dm)} tn={GW} sh={[14,-26]} rim={[-9,8]} ao={[[24,-428,44]]}>
   <path d="M96 -440C80 -510 56 -580 26 -630" stroke="#D6E6F8" strokeWidth={5} fill="none" opacity={.5} {...R}/>
   <path d="M-56 -440C-34 -500 -10 -560 16 -614" stroke={GW.deep} strokeWidth={9} fill="none" opacity={.38} {...R}/>
   <Scratch x={20} y={-560} a={-10} l={60} k={dm-.5} tn={GW}/>
  </Sh>
  <Sh d={S_DORS2} tn={GW} sh={[8,-16]} rim={[-6,6]} ao={[[-150,-398,20]]} lw={4}/>
  <Sh d={S_ANAL} tn={GWF} sh={[8,-14]} rim={[-5,5]} ao={[[-160,-248,18]]} lw={4}/>
  {/* open mouth interior */}
  {open&&<Col><path d={`M${S_HJ[0]} ${S_HJ[1]}L${P2(U(.92))}L${P2(tipJ)}Z`} fill={MOUTH} stroke={INK} strokeWidth={7} {...R}/><path d={`M${S_HJ[0]+10} ${S_HJ[1]-2}L${P2(U(.6))}L${P2(add(S_HJ,rot([90,-14],jw)))}Z`} fill={darken(MOUTH,.55)} opacity={.8}/></Col>}
  <g transform={`rotate(${jw} ${S_HJ[0]} ${S_HJ[1]})`}>
   <Sh d={S_JAW} tn={GWW} sh={[8,-16]} rim={[-5,6]} ao={[[246,-214,40]]}>
    <path d="M250 -208C300 -212 352 -234 394 -264" stroke={GWW.shade} strokeWidth={4} fill="none" opacity={.6} {...R}/>
   </Sh>
   {open&&<Col>
    <path d={lineD([[262,-240],[300,-246],[350,-258],[394,-270]])} stroke={GUMD} strokeWidth={11} fill="none" {...R}/>
    <path d={lineD([[262,-241],[300,-247],[350,-259],[394,-271]])} stroke={GUMT} strokeWidth={6} fill="none" {...R}/>
    {lowT.map((q,i)=><path key={i} d={sTooth(q.x,q.y,q.l,q.w,-1,-2)} fill={TEETH} stroke={INK} strokeWidth={3} {...R}/>)}
   </Col>}
  </g>
  <Sh d={S_BODY} tn={GW} sh={[16,-54]} rim={[-12,12]} ao={[[24,-440,44],[254,-232,30]]}
   pat={<g>
    <path d={S_WHITE} fill={GWW.base}/>
    <ellipse cx={176} cy={-216} rx={16} ry={9} fill="#1A2430" transform="rotate(-20 176 -216)"/>
   </g>}
   over={<g>
    <defs><linearGradient id="sg1" gradientUnits="userSpaceOnUse" x1="0" y1="-440" x2="0" y2="-262"><stop offset="0" stopColor="#D4E6FA" stopOpacity={.3}/><stop offset=".55" stopColor="#D4E6FA" stopOpacity={.06}/><stop offset="1" stopColor="#D4E6FA" stopOpacity={0}/></linearGradient></defs>
    <path d="M-346 -450H460V-262H-346Z" fill="url(#sg1)"/>
    <path d="M410 -340C340 -378 240 -408 120 -418C20 -424 -80 -412 -150 -392C-70 -402 20 -406 130 -398C250 -388 340 -362 410 -340Z" fill="#E4F0FF" opacity={.42}/>
    <ellipse cx={372} cy={-338} rx={22} ry={7} fill="#FFFFFF" opacity={.55} transform="rotate(-32 372 -338)"/>
   </g>}>
   <path d={DENT} stroke={GW.line} strokeWidth={2.4} fill="none" opacity={.2} {...R}/>
   {/* five gill slits */}
   {[0,1,2,3,4].map(i=>{const x=128+i*21,y0=-352+Math.abs(i-2)*-0+i*3,y1=-268-(4-i)*2;return <g key={i}>
    <path d={`M${x} ${y0}Q${x-13} ${(y0+y1)/2} ${x+3} ${y1}`} stroke="#0C121A" strokeWidth={4.5} fill="none" {...R}/>
    <path d={`M${x+6} ${y0+8}Q${x-6} ${(y0+y1)/2} ${x+9} ${y1-6}`} stroke={GW.rim} strokeWidth={3} fill="none" opacity={.55} {...R}/></g>;})}
   {/* nostril, ampullae of Lorenzini, mouth-corner crease, flank scars */}
   <path d="M420 -318q10 -8 18 -2" stroke="#0C121A" strokeWidth={5} fill="none" {...R}/>
   {[[396,-320],[384,-312],[372,-322],[356,-308],[346,-326],[330,-306]].map(([x,y],i)=><circle key={i} cx={x} cy={y} r={2.4} fill={GW.deep} opacity={.7}/>)}
   <path d="M254 -238q-8 -14 -4 -30" stroke={GW.line} strokeWidth={5} fill="none" opacity={.8} {...R}/>
   <path d="M60 -356q30 -14 52 4M72 -344q26 -10 46 2M-80 -338q30 -10 56 4M-210 -330q22 -10 40 2" stroke="#D5E3F2" strokeWidth={3} fill="none" opacity={.38+dm*.4} {...R}/>
   <Crease a={[10,-420]} c={[-26,-340]} b={[16,-270]} w={8} col={GW.deep} op={.4}/>
   <Crease a={[-170,-396]} c={[-140,-330]} b={[-190,-274]} w={7} col={GW.deep} op={.35}/>
   <path d="M-250 -312L-340 -312M-262 -302L-340 -304" stroke={GW.line} strokeWidth={LWD} fill="none" opacity={.5} {...R}/>
   <Scratch x={-10} y={-392} a={-22} l={150} k={dm*1.3-.1} tn={GW}/>
   <Scratch x={-150} y={-370} a={-14} l={100} k={dm*1.3-.4} tn={GW}/>
  </Sh>
  {/* protruded upper jaw + serrated rows */}
  {open&&<Col>
   <path d={`M${gumTop.map(P2).join('L')}L${gumBot.slice().reverse().map(P2).join('L')}Z`} fill={GUMT} stroke={INK} strokeWidth={5} {...R}/>
   <path d={lineD(gumTop.map((q,i)=>[q[0]+3*k,q[1]+4+8*k-Math.abs(i-4)*.3*k] as Pt))} stroke={GUMD} strokeWidth={4} fill="none" opacity={.8} {...R}/>
   {upT.map((q,i)=><path key={i} d={sTooth(q.x,q.y,q.l,q.w,1,-2)} fill={TEETH} stroke={INK} strokeWidth={3} {...R}/>)}
  </Col>}
  <Col>
   {teethClosed&&Array.from({length:7}).map((_,i)=>{const q=U(.2+i*.11);return <path key={i} d={sTooth(q[0],q[1]-1,10,10,1,-1)} fill={TEETH} stroke={INK} strokeWidth={2.6} {...R}/>;})}
   {e.smug>.3&&!open&&<path d="M254 -238Q232 -250 236 -280M246 -246q-14 -6 -12 -22M310 -248q40 2 80 -22" stroke={INK} strokeWidth={5.5} fill="none" {...R}/>}
   {e.hurt>.4&&!open&&<path d="M254 -238q-12 12 -30 8" stroke={INK} strokeWidth={5} fill="none" {...R}/>}
  </Col>
  <DotEye x={S_EYE[0]} y={S_EYE[1]} r={16} p={p} t={t} skin={GW.base} ridge={GW.deep}/>
  <SharkPect at={[130,-212]} a={pa} tn={GW} sc={1}/>
  {p.sweat>.5&&drop(S_EYE[0]-90,S_EYE[1]-90,t)}
 </g>;
 return <Two>{body}</Two>;
};

export const SWIMMERS:Record<string,ArtFC>={orca:Orca,shark:Shark};
void Line;void GUM;void TONGUE;void lighten;
