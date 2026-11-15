// q034 story reenactment (2026-11-15). Owner on the kit reshoot: "how is that a reenactment? there's no story".
// The case plays as scenes in time order. In each scene the actors keep one blocking on one set and one clock
// (T = frames since the scene began, carried across cuts); a cut only changes the camera (wide / over-the-shoulder /
// close / insert / reaction), so actions continue through cuts and props pass from hand to hand.
// Facts on screen: 23원 -> 9억 balance (AI-forged), posing as a doctor with a forged doctor's licence, 3억 7,700만 원
// taken from victims, a forged balance shown at the detention hearing, prosecutors asked 6 years, the court gave 7.
import React from 'react';
import {AbsoluteFill,useCurrentFrame} from 'remotion';
import {type} from '../../../CourtDynamic';
import {PAPER,GOLD,RED,INK,S,kf,clamp01} from '../../../Kit';
import {hand} from '../../BActing';
import {Stage,Layer,Beam,Contact,BlurSvg,SpeedLines,shakeAt,drift,type Cam,type LightKey} from '../../BLook';
import {CourtOut,CourtWall,CourtDais,HomeOut,HomeWall} from '../../Sets';
import {Actor2,type Actor2Opt,xAt} from '../Actor2';
import {Motes} from '../Look2';

type Point=[number,number];
export type StoryShot={s:'story';story:string;scene:string;cut:string;from:number};
export const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
export const box=(x:number,y:number,w:number,h:number)=>`M${x} ${y}h${w}v${h}h${-w}Z`;
export const sm=(u:number)=>{u=clamp01(u);return u*u*(3-2*u);};
// seated actors (sit) put the face ~456*s above the feet, standing ~570*s: aim close cams at the face and keep it at screen y <= 760
// frame the world point (X,Y) at screen (sx,sy) with zoom z. Layer: screen = 960 + z*(Y-960-y), same for x about 540.
export const on=(X:number,Y:number,z:number,sx=540,sy=820):Cam=>({x:X-540-(sx-540)/z,y:Y-960-(sy-960)/z,zoom:z,rot:0,focus:1,focusAmt:12,blurX:0,blurY:0});
export const lerpCam=(a:Cam,b:Cam,u:number):Cam=>{const w=sm(u);return {...a,x:a.x+(b.x-a.x)*w,y:a.y+(b.y-a.y)*w,zoom:a.zoom+(b.zoom-a.zoom)*w,rot:a.rot+(b.rot-a.rot)*w};};
export const live=(c:Cam,f:number,hits:[number,number][]=[],hh=1,salt=3):Cam=>{const s=shakeAt(f,hits),d=drift(f,hh,salt);return {...c,x:c.x+s.x+d.x,y:c.y+s.y+d.y,rot:c.rot+s.r+d.r*.5};};
export const Cap:React.FC<{y:number;s:number;c?:string;children:React.ReactNode;sc?:number}>=({y,s,c='#FFE14D',children,sc=1})=>
 <div style={{...type,position:'absolute',left:40,top:y,width:1000,fontSize:s,color:c,WebkitTextStroke:`${Math.round(s/9)}px ${INK}`,paintOrder:'stroke fill',zIndex:22,transform:`scale(${sc})`,transformOrigin:'50% 50%'}}>{children}</div>;
export const DOC=(label:string,w=150,stamp?:string)=><g {...S} strokeWidth={5}><path d={box(-w/2,-w*.66,w,w*1.32)} fill="#FFFFFF"/><text y={-w*.4} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={w*.16} fill={INK} stroke="none">{label}</text>
 {[-.15,0,.15,.3].map(k=><path key={k} d={`M${-w*.36} ${w*k}H${w*.36}`} stroke="#9C9580" strokeWidth={4}/>)}{stamp&&<g transform={`translate(${w*.2} ${w*.42}) rotate(-12)`}><rect x={-w*.3} y={-w*.13} width={w*.6} height={w*.26} rx={6} fill="none" stroke={RED} strokeWidth={6}/><text y={w*.08} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={w*.17} fill={RED} stroke="none">{stamp}</text></g>}</g>;
const CASH=<g {...S} strokeWidth={5}><path d="M-80 -50H80V50H-80Z" fill="#E8D8A8"/><path d="M-80 -50L0 4L80 -50" fill="none"/>{[0,1,2].map(k=><rect key={k} x={-60+k*8} y={-70-k*10} width={110} height={26} rx={4} fill="#8CC08A"/>)}</g>;
export const GAVEL=<g stroke={INK} strokeWidth={5}><rect x={-8} y={-10} width={16} height={110} fill="#8A5A2A"/><rect x={-60} y={-50} width={120} height={46} rx={10} fill="#6A3E1E"/></g>;
const STETH=<g fill="none" stroke="#3A4048" strokeWidth={7}><path d="M-30 -60Q-40 20 0 30Q40 20 30 -60"/><circle cx={0} cy={44} r={14} fill="#C9CED6"/></g>;

type Sc=React.FC<{T:number;cut:string;f:number}>;

// ================= ① room, night: the forgery =================
const Laptop:React.FC<{T:number;big?:boolean}>=({T,big})=>{const spin=clamp01((T-6)/16),val=spin<1?Math.floor(23+(900000000-23)*Math.pow(spin,3)):900000000;
 return <g><path d="M-260 0H260L300 40H-300Z" fill="#3A3F48" stroke={INK} strokeWidth={7}/><path d="M-240 -330H240V0H-240Z" fill="#15161C" stroke={INK} strokeWidth={8}/>
  <path d="M-220 -310H220V-20H-220Z" fill="#EAF2FA" stroke="none"/><text x={-196} y={-262} fontFamily="Quiet Sans" fontWeight={800} fontSize={30} fill="#5A6A7A">잔액증명서</text>
  <text x={-196} y={-200} fontFamily="Quiet Sans" fontWeight={800} fontSize={26} fill="#5A6A7A">예금 잔고</text>
  <text x={200} y={-110} textAnchor="end" fontFamily="Quiet Sans" fontWeight={800} fontSize={big?62:58} fill={spin>=1?'#C8372D':INK}>{val.toLocaleString('ko-KR')}원</text>
  <rect x={-196} y={-70} width={260} height={30} rx={8} fill="#7FB8D8"/><text x={-66} y={-47} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={20} fill="#FFF">AI 생성 중…</text></g>;};
const Room:Sc=({T,cut,f})=>{
 // blocking: he sits at the desk (x 400), the laptop is to his right (x 790); he types, hits Enter at T 26-32 (the balance
 // spins 23 -> 900,000,000), leans back with his hands behind his head at T 48-62, turns to us at T 66-78
 const lean=kf(T,[[48,0],[62,1]]),turn=kf(T,[[66,0],[78,1]]),enter=T>=26&&T<32?1:0,typ=Math.sin(T*1.6)*(1-lean);
 if(cut==='screen')return <Stage cam={live(on(540,960,1,540,960),f,[[f-T+28,8]],.6,2)} light="homeNight">
  <Layer depth={1}><SV><path d="M-200 -100H1280V2100H-200Z" fill="#141826" stroke="none"/><g transform="translate(540 1150) scale(1.75)"><Laptop T={T} big/></g>
   {[0,1].map(k=><g key={k} transform={`translate(${380+300*k} ${1330+(k===1?-18*enter:8*Math.sin(T*1.6+k))})`}><path d="M-60 0Q-70 -60 0 -70Q70 -60 60 0L80 300H-80Z" fill="#E8B996" strokeWidth={7}/><path d="M-90 300H90V600H-90Z" fill="#2A3040" strokeWidth={8}/></g>)}</SV></Layer></Stage>;
 const o:Actor2Opt={look:'suit',x:400,y:1640,s:1.1,expr:T<70?'serious':'smug',seed:2,light:'homeNight',cast:false,sit:()=>1,eye:turn>.5?[0,4]:[18,2],springs:{props:null},breath:1.4,
  pose:(r)=>{r.hands=lean>.5?[[-150,-520],[150,-520]]:[[120+15*typ,-300],[230-15*typ,-300-25*enter]];r.handProps=[hand(0,lean>.5?'fist':'open'),hand(1,lean>.5?'fist':'open')];r.torso+=-8*lean+5*(1-lean);r.head=-5*lean+3*turn;}};
 const cams:Record<string,Cam>={hands:on(640,1250,1.3,540,960),lean:on(560,1180,1.05,540,900),grin:on(400,1138,1.9,540,720)};
 const c=live(cut==='lean'?lerpCam(cams.lean,on(500,1160,1.25,540,860),(T-47)/26):cut==='grin'?lerpCam(cams.grin,on(400,1138,2.1,540,700),(T-73)/27):cams[cut]??cams.lean,f,[[f-T+28,6]],.8,2);
 return <Stage cam={c} light="homeNight">
  <Layer depth={.3}><HomeOut/></Layer><Layer depth={.9}><HomeWall dark/></Layer>
  <Layer depth={.95}><Beam id="lap" pts={[[700,1150],[880,1150],[600,1700],[180,1700]]} color="#BFE0FF" opacity={.2}/></Layer>
  <Layer depth={1}><Actor2 {...o}/>
   <SV><path d="M100 1300H1000V1360H100Z" fill="#6A5240" strokeWidth={8}/><path d="M140 1360V1920M960 1360V1920" strokeWidth={14}/>
    <g transform="translate(790 1300) scale(.5)"><Laptop T={T}/></g><path d="M160 1300V1240H230V1300Z" fill="#E9E2D2" strokeWidth={5}/></SV></Layer>
  {cut==='hands'&&enter>0&&<SpeedLines t={T-26} dur={6} center={[690,1290]} inner={160} n={14} color="#FFFFFF" opacity={.6}/>}
 </Stage>;
};

// ================= ② / ⑤ courtroom: prosecution asks 6 years, the court gives 7 =================
const Court:Sc=({T,cut,f})=>{
 // blocking (scene ②, T 0-165): prosecutor (right) rises at T 4 holding the indictment, defendant (left dock) rubs his hands;
 // judge lowers his glasses at T 84, slams at T 122; defendant's smile freezes at T 126.
 // scene ⑤ cuts (nails/raise/slam/read/stamp/led) use their own beat times (see Verdict).
 const up=kf(T,[[2,0],[14,1]]),slam=122,dn=T>=slam?1:0,raise=kf(T,[[96,0],[slam-6,1]]);
 const pros:Actor2Opt={look:'official',x:840,y:1560,s:.95,expr:'serious',seed:4,light:'court',eye:[-16,0],springs:{props:null},
  pose:(r)=>{r.hands=[[-78-60*up,-118-260*up],[78,-118]];r.handProps=[hand(0,'grip',DOC('구형 징역 6년',130)),hand(1,'relaxed')];r.torso+=-3*up;}};
 const shock=T>=slam+4;
 const def:Actor2Opt={look:'suit',x:250,y:1600,s:1.0,expr:shock?'shock':'smug',take:[{at:f-T+slam+4,from:'smug',amt:1.4}],seed:2,light:'court',eye:shock?[0,6]:[12,0],springs:{props:null},fx:{sweat:[f-T+slam+8,f-T+999]},
  pose:(r)=>{const rub=Math.sin(T*.7)*(shock?0:1);r.hands=shock?[[-120,-330],[120,-330]]:[[-20+12*rub,-230],[20-12*rub,-232]];r.handProps=[hand(0,shock?'open':'relaxed'),hand(1,shock?'open':'relaxed')];r.hip[1]+=shock?10:0;}};
 const judge:Actor2Opt={look:'judge',x:540,y:1040,s:.78,expr:dn?'angry':'serious',seed:7,light:'court',eye:[-8,6],springs:{hands:null,props:null},
  pose:(r)=>{r.hands=[[-78,-200],[150,-240-260*raise*(1-dn)+40*dn]];r.handProps=[hand(0,'relaxed'),hand(1,'grip',GAVEL,dn?-80:-20+30*raise)];r.head=-4*kf(T,[[84,0],[96,1]]);}};
 const cams:Record<string,Cam>={pros:on(560,1150,1.0,540,960),dock:on(330,1000,1.6,600,800),judge:on(540,600,2.0,540,700),gavel:on(600,760,1.6,560,780),shock:on(250,1020,1.9,540,760)};
 let c=cams[cut]??cams.pros;
 if(cut==='pros')c=lerpCam(on(560,1150,1.0,540,960),on(700,1100,1.15,540,900),T/40);
 if(cut==='judge')c=lerpCam(on(540,640,1.7,540,720),on(540,600,2.2,540,700),(T-80)/35);
 c=live(c,f,[[f-T+slam,dn&&cut==='gavel'?24:10]],.8,3);
 const txt=T>=slam&&cut==='gavel'?1+.25*Math.exp(-(T-slam)/3):0;
 return <AbsoluteFill><Stage cam={c} light="court">
  <Layer depth={.3}><CourtOut/></Layer><Layer depth={.86}><CourtWall/></Layer>
  <Layer depth={.88}><Actor2 {...judge}/><CourtDais/></Layer>
  <Layer depth={.92}><Motes box={[150,200,700,900]} n={20}/></Layer>
  {cut!=='judge'&&cut!=='gavel'&&<Layer depth={1}><Actor2 {...pros}/><SV><path d="M700 1380H1000V1440H700Z" fill="#8A6A4E" strokeWidth={7}/><path d="M80 1440H420V1500H80Z" fill="#8A6A4E" strokeWidth={7}/></SV><Actor2 {...def}/>
   {cut==='dock'&&<SV><g opacity={.9}><circle cx={1010} cy={700} r={170} fill="#2A2E3A" stroke="none"/><path d="M760 1000Q900 760 1180 820V1920H760Z" fill="#2A2E3A" stroke="none"/></g></SV>}</Layer>}
  {T>=slam&&T<slam+6&&cut==='gavel'&&<SpeedLines t={T-slam} dur={6} center={[660,780]} inner={260} n={22} color="#FFFFFF" opacity={.7}/>}
 </Stage>
 {cut==='pros'&&up>.9&&<Cap y={240} s={96} c={PAPER}>구형 징역 6년</Cap>}
 {txt>0&&<Cap y={220} s={200} sc={txt}>징역 7년</Cap>}
 </AbsoluteFill>;
};

// ================= ③ clinic: posing as a doctor, the forged licence, the money changes hands =================
const Clinic:Sc=({T,cut,f})=>{
 // blocking: he (left, seated behind the clinic desk, stethoscope in hand) pushes a framed licence across at T 6;
 // she (right) picks it up T 30-55 and reads it; at T 60 she slides the envelope over, he takes it at T 74 and tucks it away at T 84.
 const push=kf(T,[[4,0],[16,1]]),pick=kf(T,[[30,0],[38,1]]),give=kf(T,[[58,0],[72,1]]),took=T>=74,tuck=kf(T,[[78,0],[88,1]]);
 const he:Actor2Opt={look:'suit',x:300,y:1600,s:1.0,expr:took?'smug':'talk',seed:2,light:'court',sit:()=>1,eye:[16,0],springs:{props:null},
  pose:(r)=>{r.hands=[[-90,-300],[90+150*push*(1-pick)+190*give*(took?0:1)-60*tuck,-300-20*push]];r.handProps=[hand(0,'grip',STETH),hand(1,took?'grip':'open',took?(tuck>.9?undefined:CASH):undefined)];r.torso+=6*push-4*tuck;}};
 const she:Actor2Opt={look:'lady',x:800,y:1600,s:1.0,expr:pick>.5&&!took?'shock':'normal',seed:5,light:'court',sit:()=>1,eye:[-16,4],springs:{props:null},
  pose:(r)=>{r.hands=[[-90-120*pick*(1-give)-180*give*(took?0:1),-300-140*pick*(1-give)],[90,-300]];r.handProps=[hand(0,'grip',pick>.5&&give<.5?DOC('의사 합격증',120,'합격'):give>.3&&!took?CASH:undefined),hand(1,'relaxed')];r.head=pick>.5&&give<.3?-6:0;}};
 const cams:Record<string,Cam>={meet:on(540,1150,1.0,540,960),read:on(760,1144,1.7,600,720),cash:on(560,1270,1.7,540,920)};
 let c=cams[cut]??cams.meet;if(cut==='meet')c=lerpCam(on(540,1180,1.08,540,960),on(480,1180,1.2,540,930),T/30);
 c=live(c,f,[],.8,4);
 return <Stage cam={c} light="court">
  <Layer depth={.9}><SV><path d="M-200 -100H1280V1180H-200Z" fill="#E8EEF0" stroke="none"/><path d="M-200 1180H1280V2100H-200Z" fill="#B9C2C8" stroke="none"/><path d="M-200 1180H1280" strokeWidth={9}/>
   <g transform="translate(540 330)"><rect x={-230} y={-70} width={460} height={140} rx={14} fill="#FFFFFF" strokeWidth={7}/><path d="M-170 -30h30v-30h30v30h30v30h-30v30h-30v-30h-30Z" fill="#3FA06A" strokeWidth={4}/><text x={40} y={22} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={62} fill={INK} stroke="none">○○의원</text></g>
   <g transform="translate(180 700) rotate(-2)"><rect x={-90} y={-110} width={180} height={220} fill="#C9A06A" strokeWidth={6}/><rect x={-70} y={-90} width={140} height={180} fill="#FFFFFF" strokeWidth={4}/><text y={-40} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={26} fill={INK} stroke="none">면허증</text></g>
   <path d="M760 520H1000V900H760Z" fill="#DDE8EC" strokeWidth={6}/><path d="M880 520V900" strokeWidth={5}/></SV></Layer>
  <Layer depth={1}><Actor2 {...he}/><Actor2 {...she}/>
   <SV><path d="M60 1360H1020V1420H60Z" fill="#9C7A5A" strokeWidth={8}/><path d="M100 1420V1920M980 1420V1920" strokeWidth={14}/>
    {push>0&&pick<.5&&<g transform={`translate(${380+220*push} 1330) rotate(${-8+8*push})`}>{DOC('의사 합격증',120,'합격')}</g>}
    {give>0&&!took&&<g transform={`translate(${760-260*give} 1330)`}>{CASH}</g>}</SV></Layer>
 </Stage>;
};

// ================= ④ detention hearing: the forged balance slides across, the judge reads and nods =================
const Hearing:Sc=({T,cut,f})=>{
 const slide=kf(T,[[4,0],[26,1]]),read=kf(T,[[60,0],[70,1]]),nod=T>60&&T<84?Math.sin((T-60)*.5):0;
 const def:Actor2Opt={look:'suit',x:280,y:1600,s:1.0,expr:T>84?'smug':'serious',seed:2,light:'courtDark',sit:()=>1,eye:[16,2],springs:{props:null},
  pose:(r)=>{r.hands=[[-90,-300],[90+220*slide*(1-read),-300+10*slide]];r.handProps=[hand(0,'relaxed'),hand(1,'open')];r.torso+=5*slide*(1-read);r.head=T>84?-6:0;}};
 const jd:Actor2Opt={look:'judge',x:800,y:1600,s:1.0,expr:'normal',seed:7,light:'courtDark',sit:()=>1,eye:[-10,8],springs:{props:null},
  pose:(r)=>{r.hands=read>0?[[-120-40*read,-360-80*read],[-40,-330-80*read]]:[[-90,-300],[90,-300]];r.handProps=[hand(0,read>.5?'grip':'relaxed',read>.5?DOC('잔액증명서',120):undefined),hand(1,'relaxed')];r.head=6*nod;}};
 const cams:Record<string,Cam>={slide:on(540,1150,1.0,540,960),doc:on(660,1310,2.4,540,880),nod:on(800,1144,1.8,560,700),smirk:on(280,1144,1.9,540,700)};
 let c=cams[cut]??cams.slide;if(cut==='slide')c=lerpCam(on(540,1150,1.0,540,960),on(560,1250,1.25,540,980),T/35);
 c=live(c,f,[],.8,5);
 return <Stage cam={c} light="courtDark">
  <Layer depth={.9}><SV><path d="M-200 -100H1280V1180H-200Z" fill="#5A6478" stroke="none"/>{Array.from({length:8}).map((_,k)=><path key={k} d={`M${-100+k*170} 0V1180`} stroke="#535C70" strokeWidth={16}/>)}
   <g transform="translate(540 300)"><rect x={-200} y={-50} width={400} height={100} rx={10} fill="#2F2A2C" strokeWidth={6}/><text y={18} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={48} fill="#F0D488" stroke="none">구속 전 심문</text></g>
   <path d="M-200 1180H1280V2100H-200Z" fill="#3E4656" stroke="none"/><path d="M-200 1180H1280" strokeWidth={9}/></SV></Layer>
  <Layer depth={1}><Actor2 {...def}/><Actor2 {...jd}/>
   <SV><path d="M60 1360H1020V1420H60Z" fill="#7A5A44" strokeWidth={8}/><path d="M100 1420V1920M980 1420V1920" strokeWidth={14}/>
    {read<.5&&<g transform={`translate(${360+300*slide} 1320) rotate(${-6+6*slide})`}>{DOC('잔액증명서',120)}<text x={0} y={30} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={26} fill={RED} stroke="none">잔고 9억 원</text></g>}</SV></Layer>
 </Stage>;
};

// ================= ⑤ verdict: suspense, the slam, the reasons, led away =================
const Verdict:Sc=({T,cut,f})=>{
 // T 0 = L09. nails T0-28, raise T28-85 (gavel held up), slam at T 87, read T132-180, stamp T180-227, led T227-273
 const slam=87,dn=T>=slam?1:0,raise=kf(T,[[30,0],[70,1]]);
 const def:Actor2Opt={look:'suit',x:260,y:1600,s:1.0,expr:dn?'tired':'scared',seed:2,light:'court',eye:[10,-4],springs:{props:null},fx:{sweat:[f-T,f-T+slam]},
  take:[{at:f-T+slam+2,from:'shock',amt:1.4}],walk:T>=227?{x0:260,v:-4,from:f-T+232,cycle:26,stance:.6,lift:12,arms:2}:undefined,
  pose:(r)=>{if(T<slam){r.hands=[[-20,-420],[40,-250]];r.handProps=[hand(0,'fist'),hand(1,'relaxed')];r.head=-3;}
   else if(T<227){r.hip[1]+=16*kf(T,[[slam,0],[slam+6,1]]);r.hands=[[-60,-150],[60,-150]];r.head=-10;}
   else{r.hands=[[-20,-150],[20,-150]];r.hideHands=[false,false];r.head=-8+10*kf(T,[[250,0],[262,1]]);}}};
 const guard:Actor2Opt={look:'cop',x:600,y:1600,s:1.0,expr:'serious',seed:6,light:'court',eye:[-12,0],springs:{props:null},walk:T>=227?{x0:600,v:-4,from:f-T+232,cycle:26,stance:.6,lift:12,arms:4}:undefined,
  pose:(r)=>{r.hands=[[-230,-260],[78,-118]];r.handProps=[hand(0,'fist'),hand(1,'relaxed')];}};
 const judge:Actor2Opt={look:'judge',x:540,y:1040,s:.78,expr:dn?'angry':'serious',seed:7,light:'court',eye:[-8,6],springs:{hands:null,props:null},
  pose:(r)=>{r.hands=T>=132&&T<180?[[-120,-330],[120,-330]]:[[-78,-200],[150,-240-260*raise*(1-dn)+40*dn]];r.head=T>=132&&T<180?4*Math.sin((T-132)*.3):0;r.handProps=T>=132&&T<180?[hand(0,'grip',DOC('판결문',110)),hand(1,'relaxed')]:[hand(0,'relaxed'),hand(1,'grip',GAVEL,dn?-80:-20+30*raise)];}};
 const cams:Record<string,Cam>={nails:on(260,1010,2.0,540,760),raise:on(600,700,1.5,560,780),slam:on(420,1100,1.05,540,920),read:on(540,600,2.1,540,700),led:on(380,1150,1.05,540,930)};
 let c=cams[cut]??cams.slam;
 if(cut==='raise')c=lerpCam(on(600,760,1.3,560,820),on(600,700,1.9,560,780),(T-28)/57);
 if(cut==='read')c=lerpCam(on(540,640,1.7,540,720),on(560,600,2.4,540,700),(T-132)/48);
 c=live({...c,rot:cut==='raise'?-3:0},f,[[f-T+slam,24]],.8,6);
 if(cut==='stamp'){ // insert on the clerk's desk: the forged papers get stamped one by one
  const k=Math.min(3,Math.floor((T-180)/13)),docs=['의사 합격증','잔액증명서','불기소 이유통지서'];
  return <Stage cam={live(on(540,960,1,540,960),f,[[f-T+180+13*k,8]],.6,7)} light="court"><Layer depth={1}><SV><path d="M-200 -100H1280V2100H-200Z" fill="#8A6A4E" stroke="none"/>{[0,1,2,3,4].map(i=><path key={i} d={`M-200 ${200+i*380}H1280`} stroke="#7A5A40" strokeWidth={10}/>)}
   {docs.map((d,i)=><g key={d} transform={`translate(${220+320*i} ${760+40*(i%2)}) rotate(${-6+6*i})`}>{DOC(d.length>6?d.slice(0,5)+'…':d,240,i<k?'위조':undefined)}<text y={-120} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={30} fill={INK} stroke="none">{d}</text></g>)}
   {k<3&&<g transform={`translate(${220+320*k} ${640-60*Math.abs(Math.sin((T-180)*.25))})`}><rect x={-40} y={-140} width={80} height={110} rx={12} fill="#6A3E1E" strokeWidth={6}/><rect x={-70} y={-34} width={140} height={34} rx={6} fill="#C8372D" strokeWidth={6}/></g>}</SV></Layer></Stage>;}
 return <Stage cam={c} light="court">
  <Layer depth={.3}><CourtOut/></Layer><Layer depth={.86}><CourtWall/></Layer>
  <Layer depth={.88}><Actor2 {...judge}/><CourtDais/></Layer>
  {cut!=='raise'&&cut!=='read'&&<Layer depth={1}><SV><path d="M80 1440H420V1500H80Z" fill="#8A6A4E" strokeWidth={7}/></SV>{(cut==='slam'||cut==='led')&&T>=slam+10&&<Actor2 {...guard}/>}<Actor2 {...def}/>
   {T>=227&&<SV><g transform={`translate(${xAt(def,f)} ${1600-160})`}><circle cx={-24} r={14} fill="none" stroke="#C9CED6" strokeWidth={7}/><circle cx={24} r={14} fill="none" stroke="#C9CED6" strokeWidth={7}/></g></SV>}</Layer>}
  {T>=slam&&T<slam+6&&<SpeedLines t={T-slam} dur={6} center={[640,800]} inner={280} n={22} color="#FFFFFF" opacity={.7}/>}
 </Stage>;
};

const SCENES:Record<string,Sc>={room:Room,court:Court,clinic:Clinic,hearing:Hearing,verdict:Verdict};
export const STORY_Q034={scenes:Object.keys(SCENES),cuts:{room:['screen','hands','lean','grin'],court:['pros','dock','judge','gavel','shock'],clinic:['meet','read','cash'],hearing:['slide','doc','nod','smirk'],verdict:['nails','raise','slam','read','stamp','led']}};
export const Q034Shot:React.FC<{p:StoryShot;t:number}>=({p,t})=>{const f=useCurrentFrame(),T=t<0?0:f-p.from,Sc=SCENES[p.scene];if(!Sc)throw new Error('q034 story: unknown scene '+p.scene);
 return <AbsoluteFill style={{overflow:'hidden'}}><Sc T={T} cut={p.cut} f={f}/></AbsoluteFill>;};
