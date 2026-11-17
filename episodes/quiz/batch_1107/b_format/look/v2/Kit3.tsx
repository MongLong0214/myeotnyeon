// Reenactment kit (2026-11-15, owner: every 철컹철컹 short must be >= 85% reenactment). A spec composes one acted shot
// from three parts:  set (where) x action (what the characters do) x cam (how the camera tells it), plus who / other
// (character looks), item (the prop in play) and an optional label. library.json "kit" lists every part with the words
// a line must contain to use it (violence, driving, drinking, arrest... only when the line or its fact says so).
// Geometry: actors stand with feet at y 1600-1660 and scale <= 1.3, so heads stay above the subtitle band (y 1192-1342).
import {SignText} from '../Sets';
import React from 'react';
import {AbsoluteFill,useCurrentFrame} from 'remotion';
import {type} from '../../CourtDynamic';
import {PAPER,GOLD,INK,S,kf,clamp01} from '../../Kit';
import type {Look,Expr} from '../../FightRig';
import {hand} from '../BActing';
import {Stage,Layer,Beam,Contact,BlurSvg,SpeedLines,shakeAt,drift,type Cam,type LightKey} from '../BLook';
import {CourtOut,CourtWall,CourtDais,CellOut,CellWall,HomeOut,HomeWall,AlleyOut,AlleyWall} from '../Sets';
import {Actor2,POSE,type Actor2Opt,xAt,hand2Screen} from './Actor2';
import {snapZoom,whipBetween,slowPush,dutch,ForeBars,Motes} from './Look2';
import {Office,RICE,FAN} from './Acts';
import {PLACES} from './places';
import {MOVES} from './moves';
import {Sedan} from './Sedan';

type Point=[number,number];
export type KitShot={set:string;action:string;cam?:string;who?:string;other?:string;item?:string;label?:string;night?:boolean;text?:string};
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const box=(x:number,y:number,w:number,h:number)=>`M${x} ${y}h${w}v${h}h${-w}Z`;

// ================= items (drawn around the hand's grip point) =================
export const ITEMS:Record<string,(s?:number)=>React.ReactElement>={
 rice:(s=1)=><g transform={`scale(${s})`}>{RICE(130)}</g>,
 fan:(s=1)=><g transform={`scale(${s}) translate(0 30) rotate(90)`}>{FAN(0,.55)}</g>,
 cash:(s=1)=><g transform={`scale(${s})`} {...S} strokeWidth={5}>{[0,1,2].map(k=><g key={k} transform={`translate(${k*6} ${-k*16})`}><rect x={-70} y={-16} width={140} height={32} rx={4} fill="#8CC08A"/><path d="M-14 -16V16M14 -16V16" stroke="#F4EBD3" strokeWidth={7}/></g>)}</g>,
 envelope:(s=1)=><g transform={`scale(${s})`} {...S} strokeWidth={5}><path d="M-70 -44H70V44H-70Z" fill="#F4EBD3"/><path d="M-70 -44L0 8L70 -44" fill="none"/></g>,
 bottle:(s=1)=><g transform={`scale(${s}) translate(0 -60)`} {...S} strokeWidth={5}><path d="M-26 70V-10Q-26 -34 -10 -44V-80H10V-44Q26 -34 26 -10V70Z" fill="#3F6E4A"/><rect x={-20} y={0} width={40} height={40} fill="#F4E6C8" strokeWidth={3}/></g>,
 glass:(s=1)=><g transform={`scale(${s}) translate(0 -40)`} {...S} strokeWidth={5}><path d="M-30 -40H30L24 40H-24Z" fill="#E8F0F4" opacity={.8}/><path d="M-27 -10H27L24 40H-24Z" fill="#C98A2E" stroke="none" opacity={.85}/></g>,
 phone:(s=1)=><g transform={`scale(${s})`} {...S} strokeWidth={5}><rect x={-30} y={-56} width={60} height={112} rx={10} fill="#15161C"/><rect x={-22} y={-44} width={44} height={84} rx={4} fill="#7FB8D8" stroke="none"/></g>,
 bag:(s=1)=><g transform={`scale(${s}) translate(0 50)`} {...S} strokeWidth={5}><path d="M-60 -20Q-66 60 0 64Q66 60 60 -20Z" fill="#8A7A5A"/><path d="M-26 -20Q0 -70 26 -20" fill="none"/></g>,
 box:(s=1)=><g transform={`scale(${s}) translate(0 30)`} {...S} strokeWidth={5}><rect x={-60} y={-40} width={120} height={80} fill="#C9A06A"/><path d="M-60 -10H60" stroke="#A9804A"/></g>,
 card:(s=1)=><g transform={`scale(${s})`} {...S} strokeWidth={5}><rect x={-50} y={-32} width={100} height={64} rx={8} fill="#E8C86A"/><rect x={-40} y={-14} width={26} height={18} fill="#C9A04A" stroke="none"/></g>,
 document:(s=1)=><g transform={`scale(${s})`} {...S} strokeWidth={5}><path d="M-50 -66H50V66H-50Z" fill="#FFFFFF"/>{[-36,-14,8,30].map(y=><path key={y} d={`M-34 ${y}H34`} stroke="#9C9580" strokeWidth={5}/>)}</g>,
 none:()=><g/>,
};

// ================= sets: back plane + floor; each tells the light and where a counter/table top is =================
export type SetDef={light:LightKey;night?:boolean;Back:React.FC<{f:number;t:number;night:boolean}>;Far?:React.FC<{night:boolean}>;counter?:boolean;shelfItems?:boolean;
 scroll?:number;front?:React.FC<{f:number}>};
const Bar:SetDef['Back']=({f})=><SV>
 <path d="M-200 -100H1280V1120H-200Z" fill="#2A1C26" stroke="none"/>
 {[0,1,2,3].map(k=><g key={k}><rect x={-100} y={260+k*170} width={1280} height={14} fill="#5A3E2E" strokeWidth={4}/>{Array.from({length:8}).map((_,j)=><path key={j} d={`M${-40+j*160} ${260+k*170}v-70q0 -20 14 -30v-30h20v30q14 10 14 30v70z`} fill={['#7A4A2A','#3F6E4A','#8C2F3A','#C9A04A'][(j+k)%4]} strokeWidth={4} opacity={.85}/>)}</g>)}
 <path d="M0 200Q270 270 540 200T1080 200" fill="none" stroke="#E8C86A" strokeWidth={6}/>{Array.from({length:9}).map((_,k)=><circle key={k} cx={60+k*120} cy={220+8*Math.sin(k)} r={10} fill={['#FF6B9A','#7FE0FF','#FFE07A'][(k+Math.floor(f/8))%3]} strokeWidth={3}/>)}
 <path d="M-200 1120H1280V2100H-200Z" fill="#24181A" stroke="none"/><path d="M-200 1120H1280" strokeWidth={9}/>
</SV>;
const Road:SetDef['Back']=({f,night})=><SV>
 <path d="M-200 -100H1280V900H-200Z" fill={night?'#0E1426':'#9FCFEA'} stroke="none"/>
 {Array.from({length:9}).map((_,k)=><rect key={k} x={((k*170-f*14)%1530+1530)%1530-260} y={380+(k%3)*90} width={120} height={520-(k%3)*90} fill={night?'#1E2840':'#B9C6D0'} strokeWidth={5}/>)}
 {night&&Array.from({length:14}).map((_,k)=><rect key={'w'+k} x={((k*130-f*14)%1820+1820)%1820-300} y={460+(k%4)*90} width={22} height={22} fill="#F2D27A" stroke="none" opacity={.7}/>)}
 <path d="M-200 900H1280V2100H-200Z" fill={night?'#20242E':'#7A7E86'} stroke="none"/><path d="M-200 900H1280" stroke="#8A90A0" strokeWidth={12}/>
 {Array.from({length:7}).map((_,k)=><path key={k} d={`M${((k*300-f*30)%2100+2100)%2100-400} 1880h180`} stroke="#E8E2C0" strokeWidth={16}/>)}
</SV>;
const Bus:SetDef['Back']=({f})=><SV>
 <path d="M-200 -100H1280V2100H-200Z" fill="#C9D2D8" stroke="none"/>
 {[0,1,2].map(k=><g key={k}><path d={box(-120+k*420,260,360,380)} fill="#9FCFEA" strokeWidth={8}/>{Array.from({length:3}).map((_,j)=><path key={j} d={box(((j*240-f*10+k*80)%600+600)%600-240+(-120+k*420),420,140,220)} fill="#B9DCEC" stroke="none" opacity={.8}/>)}</g>)}
 <path d="M-200 180H1280" stroke="#E8C86A" strokeWidth={10}/>{[100,400,700,1000].map(x=><g key={x}><path d={`M${x} 180V260`} strokeWidth={5}/><path d={`M${x-24} 260a24 24 0 0 0 48 0`} fill="none" strokeWidth={6}/></g>)}
 <path d="M-200 700H1280V1080H-200Z" fill="#7F96A6" strokeWidth={6}/>{[60,420,780].map(x=><path key={x} d={box(x,760,260,280)} fill="#3F6E9A" strokeWidth={6}/>)}
 <path d="M-200 1080H1280V2100H-200Z" fill="#5E6A72" stroke="none"/><path d="M-200 1080H1280" strokeWidth={9}/>
</SV>;
const Factory:SetDef['Back']=({f})=><SV>
 <path d="M-200 -100H1280V1100H-200Z" fill="#6E7A80" stroke="none"/>{Array.from({length:6}).map((_,k)=><path key={k} d={`M${-100+k*240} 0V1100`} stroke="#5E6A70" strokeWidth={18}/>)}
 <path d="M-200 220H1280" stroke="#4A545A" strokeWidth={22}/>{[0,1,2,3].map(k=><g key={k} transform={`translate(${120+k*280} 220)`}><path d="M0 0V120" strokeWidth={5}/><path d="M-40 120H40L24 150H-24Z" fill="#E8C86A" strokeWidth={5}/></g>)}
 <path d="M-200 820H1280V900H-200Z" fill="#3A4448" strokeWidth={6}/>{Array.from({length:8}).map((_,k)=><g key={k} transform={`translate(${((k*180+f*4)%1440)-200} 780)`}><rect x={-50} y={-40} width={100} height={80} fill="#C9A06A" strokeWidth={5}/></g>)}
 {[0,1].map(k=><g key={k}><rect x={60+k*700} y={480} width={240} height={340} fill="#E8A040" strokeWidth={7}/><circle cx={180+k*700} cy={600} r={60} fill="#5E6A70" strokeWidth={6}/><path d={`M${180+k*700} 600l${50*Math.cos(f*.2)} ${50*Math.sin(f*.2)}`} strokeWidth={8}/></g>)}
 <path d="M-200 1100H1280V2100H-200Z" fill="#5A5E5C" stroke="none"/><path d="M-200 1100H1280" strokeWidth={9}/>{[1300,1600].map(y=><path key={y} d={`M-200 ${y}H1280`} stroke="#E8C86A" strokeWidth={10} strokeDasharray="60 40"/>)}
</SV>;
const Gate:SetDef['Back']=()=><SV>
 <path d="M-200 -100H1280V1200H-200Z" fill="#9FB4C2" stroke="none"/><path d="M-200 300H1280V1200H-200Z" fill="#8A929A" strokeWidth={8}/>{[400,560,720,880,1040].map(y=><path key={y} d={`M-200 ${y}H1280`} stroke="#7E868E" strokeWidth={6}/>)}
 <path d="M200 520H880V1200H200Z" fill="#5A646C" strokeWidth={8}/><path d="M540 520V1200" strokeWidth={6}/>{[300,440,640,780].map(x=><path key={x} d={`M${x} 560V1160`} stroke="#4A545A" strokeWidth={10}/>)}
 <path d="M-200 1200H1280V2100H-200Z" fill="#A79C88" stroke="none"/><path d="M-200 1200H1280" strokeWidth={9}/>
</SV>;
const Street:SetDef['Back']=({night})=><><AlleyOut night={night}/><AlleyWall night={night}/></>;
const Home:SetDef['Back']=()=><><HomeOut/><HomeWall/></>;
const Court:SetDef['Back']=()=><><CourtOut/><CourtWall/><CourtDais/></>;
const CellB:SetDef['Back']=()=><><CellOut/><CellWall/><SV><path d="M40 330H290V620H40Z" fill="#6F7A82" stroke="none"/><path d="M40 480H290" stroke="#66717A" strokeWidth={6}/></SV></>;
const OfficeB:SetDef['Back']=({f,night})=><Office rice={3} fan spin={f*40} night={night}/>;
export const SETS:Record<string,SetDef>={
 office:{light:'court',Back:OfficeB},bar:{light:'homeNight',night:true,Back:Bar,counter:true},road:{light:'nightStreet',night:true,Back:Road},
 bus:{light:'court',Back:Bus},home:{light:'homeNight',night:true,Back:Home},street:{light:'street',Back:Street},factory:{light:'street',Back:Factory},
 court:{light:'court',Back:Court},cell:{light:'cell',Back:CellB},gate:{light:'street',Back:Gate},
};
const lightOf=(s:SetDef,night:boolean):LightKey=>night&&s.light==='street'?'nightStreet':night&&s.light==='court'?'homeNight':s.light;

// ================= actions: blocking + acting for who (A) and other (B); key times are fractions of the shot =================
export type Blk={actors:Actor2Opt[];over?:React.ReactNode;front?:React.ReactNode;hits:[number,number][];focus:Point;key:number;impact?:number;pair?:[number,number];car?:boolean;cam?:string};
export type Ctx={t0:number;tt:number;dur:number;f:number;A:Look;B:Look;item:string;light:LightKey;text?:string};
const baseA=(look:Look,x:number,light:LightKey,o:Partial<Actor2Opt>={}):Actor2Opt=>({look,x,y:1560,s:1.2,expr:'serious',seed:x%7,light,cast:true,shade:false,breath:1.2,eye:[0,2],springs:{props:null},...o});
export const at=(c:Ctx,u:number)=>Math.round(c.dur*u);
export const Counter:React.FC<{x:number;y:number;item:string;show:boolean}>=({x,y,item,show})=><SV><path d={`M${x-170} ${y}H${x+170}V${y+40}H${x-170}Z`} fill="#7A5A44" strokeWidth={8}/><path d={`M${x-150} ${y+40}V1920M${x+150} ${y+40}V1920`} strokeWidth={12}/>{show&&<g transform={`translate(${x} ${y})`}>{ITEMS[item]?.(1)}</g>}</SV>;
export type ActionFn=(c:Ctx)=>Blk;
export const base=(look:Look,x:number,light:LightKey,o:Partial<Actor2Opt>={}):Actor2Opt=>baseA(look,x,light,o);
export const ACTIONS:Record<string,ActionFn>={
 walk:(c)=>{const o=base(c.A,860,c.light,{expr:'serious',walk:{x0:790,v:-6,from:c.t0-10,cycle:22,stance:.5,lift:22,arms:18},eye:[-14,0]});return {actors:[o],hits:[],focus:[xAt(o,c.f),1100],key:at(c,.5)};},
 sneak:(c)=>{const o=base(c.A,690,c.light,{expr:'concern',lookAt:ff=>Math.sin((ff-c.t0)*.2),eye:[0,0],walk:{x0:690,v:-3.2,from:c.t0-10,cycle:30,stance:.55,lift:14,arms:4},
  pose:(r)=>{r.torso+=-7;r.hip[1]+=16;r.head+=-5;r.hands=[[-110,-230],[90,-150]];r.handProps=[hand(0,'open'),hand(1,'relaxed')];}});return {actors:[o],hits:[],focus:[xAt(o,c.f),1150],key:at(c,.5)};},
 grab:(c)=>{const k=at(c,.45),o=base(c.A,420,c.light,{expr:ff=>ff-c.t0<k?'concern':'serious',lookAt:ff=>kf(ff-c.t0,[[0,.8],[k*.5,-.8],[k,0]]),eye:[16,0],
  pose:(r,ff)=>{const s=ff-c.t0,a=kf(s,[[k*.4,0],[k,1]]),hold=s>=k,back=kf(s,[[k,0],[k+12,1]]);r.hands=[[-78,-118],[78+260*a-200*back,-118-150*a+40*back]];r.torso+=8*a-8*back;r.head=-4*a;
   r.handProps=[hand(0,'relaxed'),hand(1,hold?'grip':'open',hold?ITEMS[c.item]?.(.9):undefined)];}});
  return {actors:[o],front:<Counter x={790} y={1420} item={c.item} show={c.tt<k}/>,hits:[[c.t0+k,8]],focus:[760,1300],key:k};},
 give:(c)=>{const k=at(c,.5),a=base(c.A,270,c.light,{s:1.02,eye:[20,0],expr:'serious',pose:(r,ff)=>{const s=ff-c.t0,e=kf(s,[[0,0],[k,1]]),done=s>=k;r.hands=[[-78,-118],[78+200*e*(done?.6:1),-118-160*e]];r.handProps=[hand(0,'relaxed'),hand(1,done?'open':'grip',done?undefined:ITEMS[c.item]?.(.9))];r.torso+=5*e;}}),
  b=base(c.B,810,c.light,{s:1.02,eye:[-20,0],expr:ff=>ff-c.t0<k?'normal':'smug',seed:5,pose:(r,ff)=>{const s=ff-c.t0,e=kf(s,[[k*.6,0],[k,1]]),done=s>=k;r.hands=[[-78-160*e,-118-160*e],[78,-118]];r.handProps=[hand(0,done?'grip':'open',done?ITEMS[c.item]?.(.9):undefined),hand(1,'relaxed')];}});
  return {actors:[a,b],hits:[],focus:[545,1280],key:k,pair:[270,810]};},
 shove:(c)=>{const k=at(c,.4),a=base(c.A,300,c.light,{s:1.02,expr:'angry',eye:[20,0],pose:(r,ff)=>{const s=ff-c.t0,p=kf(s,[[k-6,0],[k,1]]);r.hands=[[60+160*p,-300],[140+190*p,-280]];r.handProps=[hand(0,'open'),hand(1,'open')];r.torso+=10*p;r.hip[0]+=30*p;}}),
  b=base(c.B,780,c.light,{s:1.02,expr:ff=>ff-c.t0<k?'normal':'shock',seed:5,eye:[-20,0],take:[{at:c.t0+k,from:'normal',amt:1.3}],pose:(r,ff)=>{const s=ff-c.t0,h=kf(s,[[k,0],[k+5,1]]);POSE.recoil(r,h,1);r.hip[0]+=60*h;}});
  return {actors:[a,b],hits:[[c.t0+k,16]],focus:[620,1180],key:k,pair:[300,780],over:c.tt>=k&&c.tt<k+6?<SpeedLines t={c.tt-k} dur={6} center={[640,1150]} inner={300} n={18} color="#FFFFFF" opacity={.6}/>:undefined};},
 strike:(c)=>{const k=at(c,.42),a=base(c.A,300,c.light,{s:1.02,expr:'angry',eye:[20,0],pose:(r,ff)=>{const s=ff-c.t0,w=kf(s,[[0,0],[k-6,1]]),p=s>=k?1:0;r.hands=[[-90,-200],[p?260:-60-60*w,p?-360:-380-40*w]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.torso+=p?12:-8*w;r.hip[0]+=p?26:-14*w;}}),
  b=base(c.B,790,c.light,{s:1.02,expr:ff=>ff-c.t0<k?'scared':'pain',seed:5,eye:[-20,0],pose:(r,ff)=>{const s=ff-c.t0,h=kf(s,[[k,0],[k+4,1]]);POSE.recoil(r,h,1);r.hip[0]+=50*h;r.head+=-10*h;}});
  return {actors:[a,b],hits:[[c.t0+k,24]],focus:[640,1060],key:k,impact:k,pair:[300,790],over:c.tt>=k&&c.tt<k+7?<SpeedLines t={c.tt-k} dur={7} center={[650,1050]} inner={260} n={24} color="#FFFFFF" opacity={.75}/>:undefined};},
 argue:(c)=>{const a=base(c.A,270,c.light,{s:1.02,expr:'angry',eye:[20,0],pose:(r,ff)=>{const s=ff-c.t0,p=Math.max(0,Math.sin(s*.25));POSE.point(r,p,1);r.head+=3*Math.sin(s*.5);}}),
  b=base(c.B,810,c.light,{s:1.02,expr:'angry',seed:5,eye:[-20,0],pose:(r,ff)=>{const s=ff-c.t0,p=Math.max(0,-Math.sin(s*.25));POSE.point(r,p,-1);r.head+=3*Math.sin(s*.5+1);}});
  return {actors:[a,b],hits:[],focus:[545,1100],key:at(c,.5),pair:[270,810]};},
 // drive: the front half of the Sedan at 1.6x (rear cropped by the frame edge) so the driver is big enough for the post subject_size gate (actor box >= 0.40 of frame
 // height); the face and window sit at y~450-950, above the subtitle band y 1190-1320. The driver sits behind the side window; the body hides the legs. The camera is forced to 'wide' (b.cam) because close/push crop the car into a wall.
 drive:(c)=>{const K=1.6,ox=-664,oy=-914,bob=3*Math.sin(c.f*.6),X=(x:number)=>ox+K*x,Y=(y:number)=>oy+K*y+bob;
  const o=base(c.A,X(790),c.light,{s:.76*K,y:Y(1407-47),expr:'serious',eye:[14,0],sit:()=>1,pose:(r,ff)=>{const s=ff-c.t0;r.hands=[[-140,-330+5*Math.sin(s*.3)],[-60,-320-5*Math.sin(s*.3)]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.head+=1.2*Math.sin(s*.25);}});
  return {actors:[o],car:true,cam:'wide',front:<Sedan f={c.f} sc={K} ox={ox} oy={oy} speed={.6} spin={c.f*30} bob={bob/K}/>,hits:[],focus:[540,840],key:at(c,.5)};},
 drink:(c)=>{const o=base(c.A,560,c.light,{expr:ff=>Math.floor((ff-c.t0)/14)%2?'tired':'normal',eye:[0,-4],pose:(r,ff)=>{const s=ff-c.t0,u=Math.min(1,Math.max(0,(s%28)/10)),up=Math.sin(Math.PI*Math.min(1,u));r.hands=[[-78,-118],[60+40*(1-up),-200-260*up]];r.handProps=[hand(0,'relaxed'),hand(1,'grip',ITEMS[c.item==='none'?'glass':c.item]?.(.9),-20-80*up)];r.head=8*up;}});
  return {actors:[o],front:<Counter x={560} y={1500} item="none" show={false}/>,hits:[],focus:[560,1000],key:at(c,.5)};},
 arrest:(c)=>{const k=at(c,.45),
  a=base(c.A,335,c.light,{s:1.05,expr:ff=>ff-c.t0<k?'concern':'shock',take:[{at:c.t0+k,from:'concern',amt:.5}],eye:[20,0],pose:(r,ff)=>{const s=ff-c.t0,h=kf(s,[[k,0],[k+8,1]]);r.hands=[[-78+52*h,-118-14*h],[78-52*h,-118-14*h]];r.handProps=[hand(0,h>.5?'fist':'relaxed'),hand(1,h>.5?'fist':'relaxed')];r.torso+=-6*h;r.head+=-8*h;}}),
  // the cop steps in from 40 px right of his stop (x0 800 whatever the shot length, so his head enters inside the safe area at any k), stops beside the suspect (heads 425 px apart, not overlapping) and takes his cuffed wrists
  b=base(c.B==='hoodie'?'cop':c.B,760,c.light,{s:1.05,expr:'serious',seed:5,eye:[-20,0],walk:{x0:800,v:-40/k,from:c.t0,to:c.t0+k,cycle:18},pose:(r,ff)=>{const s=ff-c.t0,h=kf(s,[[k-4,0],[k,1]]);r.hands=[[-78-246*h,-118-40*h],[78,-118]];r.handProps=[hand(0,h>.5?'grip':'relaxed'),hand(1,'relaxed')];r.torso+=-6*h;}});
  const cuff=c.tt>=k+4?[0,1].map(i=>hand2Screen(a,c.f,i as 0|1)):null;
  return {actors:[a,b],cam:'med',front:cuff?<SV><g fill="none"><path d={`M${cuff[0][0]} ${cuff[0][1]}Q${(cuff[0][0]+cuff[1][0])/2} ${cuff[0][1]+26} ${cuff[1][0]} ${cuff[1][1]}`} stroke={INK} strokeWidth={14}/><path d={`M${cuff[0][0]} ${cuff[0][1]}Q${(cuff[0][0]+cuff[1][0])/2} ${cuff[0][1]+26} ${cuff[1][0]} ${cuff[1][1]}`} stroke="#D5DAE0" strokeWidth={6}/>{cuff.map((q,n)=><g key={n}><circle cx={q[0]} cy={q[1]} r={24} stroke={INK} strokeWidth={16}/><circle cx={q[0]} cy={q[1]} r={24} stroke="#D5DAE0" strokeWidth={8}/></g>)}</g></SV>:undefined,hits:[[c.t0+k,10]],focus:[600,1150],key:k,pair:[330,640],over:c.tt>=k+8?<div style={{...type,position:'absolute',left:40,top:1450,width:1000,fontSize:90,color:PAPER,WebkitTextStroke:`10px ${INK}`,paintOrder:'stroke fill',zIndex:22}}><SignText k="철컥"/></div>:undefined};},
 plead:(c)=>{const o=base(c.A,540,c.light,{s:1.25,y:1620,expr:'concern',eye:[0,8],breath:1.6,pose:(r)=>{r.hands=[[-30,-160],[30,-160]];r.handProps=[hand(0,'relaxed'),hand(1,'relaxed')];r.head=-6;r.torso=-2;}});
  return {actors:[o],front:<SV><path d="M180 1440H900V1510H180Z" fill="#8A6A4E" strokeWidth={8}/><path d="M220 1510V1920M860 1510V1920" strokeWidth={14}/></SV>,hits:[],focus:[540,1050],key:at(c,.5)};},
 sentence:(c)=>{const k=at(c,.45),GAV=<g stroke={INK} strokeWidth={5}><rect x={-8} y={-10} width={16} height={110} fill="#8A5A2A"/><rect x={-60} y={-50} width={120} height={46} rx={10} fill="#6A3E1E"/></g>;
  const j=base('judge',540,c.light,{y:1500,s:1.3,expr:ff=>ff-c.t0<k?'serious':'angry',springs:{hands:null,props:null},eye:[0,6],pose:(r,ff)=>{const s=ff-c.t0,up=kf(s,[[0,0],[k-6,1]]),dn=s>=k?1:0;r.hands=[[-78,-160],[160,-260-220*up*(1-dn)+40*dn]];r.handProps=[hand(0,'relaxed'),hand(1,'grip',GAV,dn?-80:-20+30*up)];}});
  const tx=c.tt<k?0:1+.25*Math.exp(-(c.tt-k)/3);
  return {actors:[j],front:<SV><path d="M-200 1360H1280V2100H-200Z" fill="#5A3A22" strokeWidth={10}/><path d="M-200 1400H1280" stroke="#7A5434" strokeWidth={12}/></SV>,hits:[[c.t0+k,22]],focus:[700,1200],key:k,
   over:tx>0&&c.text?<div style={{...type,position:'absolute',left:40,top:470,width:1000,zIndex:22,transform:`scale(${tx})`,transformOrigin:'50% 70%'}}><div style={{fontSize:Math.min(200,Math.floor(1180/Math.max(1,c.text.length))),color:'#FFE14D',WebkitTextStroke:`18px ${INK}`,paintOrder:'stroke fill'}}>{c.text}</div></div>:undefined};},
 jailed:(c)=>{const k=at(c,.35),sl=kf(c.tt,[[0,0],[k,1]]),o=base(c.A,540,c.light,{s:1.25,y:1620,expr:'tired',eye:[0,6],breath:1.6,pose:(r)=>{r.hands=[[-70,-120],[70,-120]];r.handProps=[hand(0,'relaxed'),hand(1,'relaxed')];r.head=-5;}});
  return {actors:[o],front:<ForeBars xs={[180,360,540,720,900].map(x=>x-1100*(1-sl))}/>,hits:[[c.t0+k,20]],focus:[540,1050],key:k,
   over:c.tt>=k&&c.tt<k+8?<div style={{...type,position:'absolute',left:40,top:260,width:1000,fontSize:120,color:'#E8EEF0',WebkitTextStroke:`13px ${INK}`,paintOrder:'stroke fill',zIndex:22}}><SignText k="철컹"/></div>:undefined};},
};

// ================= cameras =================
const mkCam=(c:Partial<Cam>,f:number,hits:[number,number][],hh=1,salt=3):Cam=>{const b={x:0,y:0,zoom:1,rot:0,focus:1,focusAmt:14,blurX:0,blurY:0,...c},s=shakeAt(f,hits),d=drift(f,hh,salt);return {...b,x:b.x+s.x+d.x,y:b.y+s.y+d.y,rot:b.rot+s.r+d.r*.6};};
export const CAMS:Record<string,(c:Ctx,b:Blk)=>Cam>={
 wide:(c,b)=>mkCam({zoom:1.02+.04*clamp01(c.tt/c.dur),x:30*Math.sin(c.tt*.03)},c.f,b.hits,1,3),
 push:(c,b)=>mkCam({zoom:slowPush(c.f,c.t0,c.dur,.14)*1.02,x:(b.focus[0]-540)*.25*clamp01(c.tt/c.dur),y:(b.focus[1]-960)*.2*clamp01(c.tt/c.dur)},c.f,b.hits,.8,4),
 low:(c,b)=>mkCam({zoom:1.12+.04*clamp01(c.tt/c.dur),y:140,rot:dutch(c.f,c.t0,c.dur,-2.5)},c.f,b.hits,1,5),
 close:(c,b)=>mkCam({zoom:1.38+.06*clamp01(c.tt/c.dur),x:(b.focus[0]-540)*.7,y:90},c.f,b.hits,.8,6), // screen_y = 960 + zoom*(Y-960-y): y>0 lifts heads clear of the subtitle band
 med:(c,b)=>mkCam({zoom:1.05+.03*clamp01(c.tt/c.dur),y:90},c.f,b.hits,.8,6), // both people of a two-hander inside the frame (close at 1.4 crops them); y lifts heads clear of the subtitle band
 snap:(c,b)=>{const s=snapZoom(c.f,c.t0+b.key,1.18,b.focus,6);return mkCam({zoom:s.zoom*1.03,x:s.x,y:s.y,rot:dutch(c.f,c.t0+b.key,4,2.5)},c.f,b.hits,1,7);},
 whip:(c,b)=>{const [xa,xb]=b.pair??[300,780],w=whipBetween(c.f,c.t0+Math.round(c.dur*.45),6,(xa-540)*.8,(xb-540)*.8);return mkCam({zoom:1.25,y:60,x:c.tt<c.dur*.45?(xa-540)*.8:w.x,blurX:w.blurX},c.f,b.hits,1,8);},
 pov:(c,b)=>mkCam({zoom:1.22-.12*clamp01(c.tt/c.dur),x:-90+60*clamp01(c.tt/c.dur),focus:1,focusAmt:20},c.f,b.hits,.8,9),
 dutch:(c,b)=>mkCam({zoom:slowPush(c.f,c.t0,c.dur,.1)*1.05,rot:-5},c.f,b.hits,1,2),
};

// ================= the composed shot =================
export const KitAct:React.FC<{t:number;dur:number;p:KitShot}>=({t,dur,p})=>{
 const f=useCurrentFrame(),tt=Math.max(0,t),t0=f-t,set=SETS[p.set]??PLACES[p.set]??SETS.street,night=p.night??set.night??false,light=lightOf(set,night);
 const c:Ctx={t0,tt,dur,f,A:(p.who??'hoodie') as Look,B:(p.other??'clerk') as Look,item:p.item??'none',light,text:p.text};
 const b=(ACTIONS[p.action]??MOVES[p.action]??ACTIONS.walk)(c),camName=b.cam??p.cam??'push',cm=(CAMS[camName]??CAMS.push)(c,b);
 const Back=set.Back;
 return <AbsoluteFill style={{overflow:'hidden'}}><Stage cam={cm} light={light} impact={b.impact!==undefined?tt-b.impact:-1}>
  <Layer depth={b.car?.95:.9}><Back f={f} t={tt} night={night}/></Layer>
  <Layer depth={.95}><Motes box={[0,300,1080,900]} n={14}/></Layer>
  <Layer depth={1}>{b.actors.map((o,k)=><React.Fragment key={k}>{!b.car&&<Contact x={xAt(o,f)} y={o.y} rx={120*o.s} light={light}/>}<Actor2 {...o}/></React.Fragment>)}{b.front}</Layer>
  {camName==='pov'&&<Layer depth={1.35}><SV><path d="M-200 -100H90V2100H-200Z" fill="#06080B" strokeWidth={10}/><circle cx={50} cy={1000} r={22} fill="#8A7A5A" strokeWidth={6}/></SV></Layer>}
  {b.over}
 </Stage>
 {p.label&&<div style={{...type,position:'absolute',left:40,top:170,width:1000,fontSize:110,color:'#FFE14D',WebkitTextStroke:`12px ${INK}`,paintOrder:'stroke fill',zIndex:22}}>{p.label}</div>}
 </AbsoluteFill>;
};
