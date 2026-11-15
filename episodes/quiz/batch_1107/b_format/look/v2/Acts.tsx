// Reenactment acts (2026-11-15, owner on q054 v1: "too stale; it needs a lot of reenactment and some directing").
// An act is a full-frame acted shot: a v2 character performs a beat in a set, with its own camera direction (push-ins,
// snap zooms, low angles, door-gap POV, freeze frames). A spec names one with {"scene":"act","act":"<name>"} on any line;
// library.json "acts" lists them. Each act reads t = frames into the shot (negative during the loop line: the act holds
// its first pose so the loop converges on frame 0) and dur = shot length; key moments are fractions of dur.
// Heads stay above the subtitle band (y 1192-1342) in every framing.
import React from 'react';
import {AbsoluteFill,useCurrentFrame} from 'remotion';
import {type} from '../../CourtDynamic';
import {PAPER,RED,GOLD,INK,S,kf,clamp01} from '../../Kit';
import {hand} from '../BActing';
import {Stage,Layer,Beam,Contact,BlurSvg,SpeedLines,shakeAt,drift,type Cam,type LightKey} from '../BLook';
import {CourtOut,CourtWall,CourtDais,CellOut,CellWall} from '../Sets';
import {Actor2,type Actor2Opt,xAt} from './Actor2';
import {snapZoom,slowPush,dutch,ForeBars,Motes} from './Look2';

type Point=[number,number];
export type ActP={t:number;dur:number;p?:{text?:string;label?:string}};
const W=1080,H=1920;
const cam=(c:Partial<Cam>,f:number,hits:[number,number][]=[],hh=1,salt=3):Cam=>{const b={x:0,y:0,zoom:1,rot:0,focus:1,focusAmt:16,blurX:0,blurY:0,...c},s=shakeAt(f,hits),d=drift(f,hh,salt);return {...b,x:b.x+s.x+d.x,y:b.y+s.y+d.y,rot:b.rot+s.r+d.r*.6};};
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const box=(x:number,y:number,w:number,h:number)=>`M${x} ${y}h${w}v${h}h${-w}Z`;
const Txt:React.FC<{x:number;y:number;s:number;c?:string;children:string;rot?:number;op?:number}>=({x,y,s,c=PAPER,children,rot=0,op=1})=>
 <div style={{...type,position:'absolute',left:x-500,top:y,width:1000,fontSize:s,color:c,WebkitTextStroke:`${Math.round(s/9)}px ${INK}`,paintOrder:'stroke fill',transform:`rotate(${rot}deg)`,opacity:op,zIndex:22}}>{children}</div>;
// shot-time helper: the act's own clock (held at 0 during the loop line) and the global frame of t=0
const useAct=(t:number)=>{const f=useCurrentFrame();return {f,t0:f-t,tt:Math.max(0,t)};};

// ---- props ----
export const RICE=(w=160)=><g {...S} strokeWidth={5}><rect x={-w/2} y={-w*.38} width={w} height={w*.38} rx={w*.1} fill="#F4F2EC"/><rect x={-w*.42} y={-w*.34} width={w*.84} height={w*.21} rx={w*.05} fill="#E8503A" stroke="none"/>
 <text x={0} y={-w*.17} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={Math.max(30,w*.23)} fill="#FFF" stroke="none">즉석밥</text></g>;
export const FAN=(spin:number,s=1)=><g transform={`scale(${s})`} {...S} strokeWidth={5}><rect x={-14} y={0} width={28} height={92} fill="#DDE6EA"/><ellipse cx={0} cy={96} rx={60} ry={14} fill="#DDE6EA"/>
 <circle r={78} fill="#EAF3F6" opacity={.6}/><g transform={`rotate(${spin})`}>{[0,1,2].map(k=><path key={k} d="M0 0Q22 -40 0 -70Q-22 -40 0 0Z" fill="#7FB8D8" strokeWidth={4} transform={`rotate(${k*120})`}/>)}</g><circle r={13} fill="#3A4A52" stroke="none"/></g>;

// ---- the management office set (rice shelf right, door left). night: dark room, snow in the window ----
export const Office:React.FC<{rice:number;fan:boolean;door?:number;night?:boolean;spin?:number;doorLight?:number}>=({rice,fan,door=0,night=false,spin=0,doorLight=0})=>{
 const f=useCurrentFrame(),wall=night?'#26302E':'#55665F',floor=night?'#1E2220':'#4A4E48';
 return <SV>
  <path d="M-200 -100H1280V1060H-200Z" fill={wall} stroke="none"/>
  {/* window with weather */}
  <path d={box(420,220,220,260)} fill={night?'#101A2E':'#BFE3F2'} strokeWidth={8}/>
  {night?Array.from({length:22}).map((_,k)=>{const y=220+((k*53+f*2.2)%260),x=430+((k*71+Math.sin(f*.05+k)*12)%200);return <circle key={k} cx={x} cy={y} r={4+(k%3)} fill="#FFFFFF" stroke="none" opacity={.85}/>;})
   :<circle cx={600} cy={260} r={36} fill="#FFF3B0" stroke="none"/>}
  <path d="M530 220V480M420 350H640" strokeWidth={6}/>
  {/* door */}
  <path d="M20 360H330V1060H20Z" fill={doorLight>0?'#FFE6A8':'#0E1110'} strokeWidth={8}/>
  <path d={`M20 360H${330-290*door}V1060H20Z`} fill="#7A8A84" strokeWidth={7}/>
  <g transform={`translate(${175-145*door} 460) scale(${1-door*.9} 1)`}><rect x={-120} y={-40} width={240} height={80} rx={10} fill="#1F3A5A" strokeWidth={6}/><text y={16} textAnchor="middle" fontFamily="Quiet Sans" fontWeight={800} fontSize={40} fill="#FFFFFF" stroke="none">관리사무소</text></g>
  {/* shelf */}
  <rect x={620} y={380} width={420} height={680} fill={night?'#4A5452':'#8C9894'} strokeWidth={8}/>
  {[560,780,1000].map(y=><rect key={y} x={620} y={y} width={420} height={16} fill="#5E6A66" strokeWidth={4}/>)}
  {fan&&<g transform="translate(830 430)">{FAN(spin,.9)}</g>}
  {Array.from({length:rice}).map((_,k)=><g key={k} transform={`translate(${720+(k%2)*170} ${780+Math.floor(k/2)*220})`}>{RICE(150)}</g>)}
  <path d={`M-200 1060H1280V2100H-200Z`} fill={floor} stroke="none"/><path d="M-200 1060H1280" strokeWidth={9}/>
  {doorLight>0&&<path d={`M20 1060H330L${700+200*doorLight} 2000H-200Z`} fill="#FFE6A8" stroke="none" opacity={.35*doorLight}/>}
 </SV>;};
const MAN=(x:number,y:number,s:number,light:LightKey,extra:Partial<Actor2Opt>):Actor2Opt=>({look:'hoodie',x,y,s,expr:'serious',seed:3,light,cast:true,breath:1.2,eye:[0,2],springs:{props:null},...extra});

// =============== grab: summer day, he takes the desk fan and one rice tray off the shelf and heads for the door ===============
export const ActGrab:React.FC<ActP>=({t,dur})=>{
 const {f,t0,tt}=useAct(t),k1=Math.round(dur*.22),k2=Math.round(dur*.5),k3=Math.round(dur*.68);
 const o=MAN(560,1600,1.3,'court',{expr:ff=>ff-t0<k1?'concern':'serious',lookAt:ff=>kf(ff-t0,[[0,.8],[k1*.5,-.8],[k1,0]]),eye:[14,0],
  walk:{x0:560,v:-11,from:t0+k3,cycle:16,stance:.45,lift:28,arms:4},
  pose:(r,ff)=>{const s=ff-t0,a=kf(s,[[k1,0],[k2,1]]),hold=s>=k2;r.hands=[[-78-40*a,-118-60*a],[78+200*a,-118-300*a+(hold?180*kf(s,[[k2,0],[k3,1]]):0)]];
   r.handProps=[hand(0,hold?'grip':'relaxed',hold?<g transform="translate(0 40) rotate(90)">{FAN(0,.55)}</g>:undefined),hand(1,hold?'grip':'open',hold?<g transform="translate(0 30)">{RICE(130)}</g>:undefined)];r.torso+=6*a;r.head=-4*a;}});
 const sz=snapZoom(f,t0+k2-2,1.12,[760,1050]),z=sz.zoom*slowPush(f,t0,dur,.06),x=sz.x+(tt>k3?(xAt(o,f)-560)*.6:0);
 const c=cam({x,y:sz.y,zoom:z,rot:dutch(f,t0+k3,10,-2)},f,[[t0+k2,8]],1,5);
 return <AbsoluteFill style={{overflow:'hidden'}}><Stage cam={c} light="court">
  <Layer depth={.9}><Office rice={tt<k2?3:2} fan={tt<k2} spin={f*40}/></Layer>
  <Layer depth={1}><Contact x={xAt(o,f)} y={1600} rx={130} light="court"/><Actor2 {...o}/></Layer>
  {tt>=k2-1&&tt<k2+5&&<SpeedLines t={tt-k2} dur={5} center={[760,1000]} inner={380} n={18} color="#FFFFFF" opacity={.6}/>}
 </Stage></AbsoluteFill>;
};

// =============== sneak: door-gap POV from inside the dark office; the door opens and he slips in, glancing both ways ===============
export const ActSneak:React.FC<ActP>=({t,dur})=>{
 const {f,t0,tt}=useAct(t),k1=Math.round(dur*.3),k2=Math.round(dur*.65);
 const door=kf(tt,[[0,.04],[k1,.55]]);
 const o=MAN(300,1700,1.45,'homeNight',{expr:'concern',lookAt:ff=>Math.sin((ff-t0)*.22),eye:[0,0],
  walk:{x0:300,v:5,from:t0+k2,cycle:22,stance:.5,lift:16,arms:6},pose:(r)=>{r.torso+=-8;r.head+=-6;r.hip[1]+=14;r.hands=[[-120,-260],[100,-140]];r.handProps=[hand(0,'open'),hand(1,'relaxed')];}});
 const z=1.25-0.18*clamp01(tt/dur),c=cam({x:-120+60*clamp01(tt/dur),zoom:z,focus:1,focusAmt:20},f,[],.8,9);
 const gap=60+520*door;
 return <AbsoluteFill style={{overflow:'hidden',background:'#05070A'}}><Stage cam={c} light="homeNight">
  <Layer depth={.9}><SV><path d="M-200 -100H1280V2100H-200Z" fill="#0B0E12" stroke="none"/>
   <path d={`M${80} 300H${80+gap}V1700H80Z`} fill="#F2D79A" stroke="none" opacity={.9}/>
   <path d={`M${80+gap} 300L${80+gap+140*door} 260V1760L${80+gap} 1700Z`} fill="#3A3226" strokeWidth={8}/>
   <path d={`M80 1700H${80+gap}L${600+700*door} 2100H-200Z`} fill="#F2D79A" stroke="none" opacity={.25}/></SV></Layer>
  <Layer depth={1}>{tt>k1*.6&&<g><Actor2 {...o}/></g>}</Layer>
  <Layer depth={1.35}><SV><path d="M-200 -100H60V2100H-200Z" fill="#06080B" strokeWidth={10}/><circle cx={20} cy={1000} r={22} fill="#8A7A5A" strokeWidth={6}/></SV></Layer>
 </Stage></AbsoluteFill>;
};

// =============== reach: December night, close on the shelf: his hand gathers three rice trays one by one, snow in the window ===============
export const ActReach:React.FC<ActP>=({t,dur})=>{
 const {f,t0,tt}=useAct(t),per=Math.max(8,Math.round(dur*.22));
 const got=Math.min(3,Math.floor(tt/per)),u=(tt%per)/per,reach=Math.sin(Math.PI*Math.min(1,u*1.2));
 const z=slowPush(f,t0,dur,.1)*1.0,c=cam({zoom:z,x:20*Math.sin(tt*.05),focus:1,focusAmt:22},f,[],.9,4);
 const slots:Point[]=[[420,980],[700,980],[560,700]],hx=got<3?slots[got][0]:300,hy=got<3?slots[got][1]:1200;
 const ax=1200-(1200-hx)*reach*.9-(got>=3?400:0),ay=1500-(1500-hy)*reach*.9;
 return <AbsoluteFill style={{overflow:'hidden'}}><Stage cam={c} light="homeNight">
  <Layer depth={.3}><SV><path d={box(-200,-100,1480,600)} fill="#0E1626" stroke="none"/>
   {Array.from({length:40}).map((_,k)=>{const y=-80+((k*47+f*3)%580),x=-150+((k*97)%1400)+20*Math.sin(f*.04+k);return <circle key={k} cx={x} cy={y} r={5+(k%4)} fill="#FFFFFF" stroke="none" opacity={.9}/>;})}</SV></Layer>
  <Layer depth={.9}><SV><path d={`M-200 -100H1280V2100H-200Z ${box(-100,40,1280,420)}`} fill="#2E3836" fillRule="evenodd" stroke="none"/><path d={box(-100,40,1280,420)} fill="none" strokeWidth={10}/>
   <path d="M-200 520H1280V1400H-200Z" fill="#4A5452" strokeWidth={8}/>{[800,1080].map(y=><rect key={y} x={-200} y={y} width={1480} height={24} fill="#3A4442" strokeWidth={5}/>)}
   {slots.map(([x,y],k)=>k>=got&&<g key={k} transform={`translate(${x} ${y+40})`}>{RICE(220)}</g>)}
   <path d="M-200 1400H1280V2100H-200Z" fill="#1A1E1C" stroke="none"/></SV></Layer>
  <Layer depth={1.05}><SV>
   <g transform={`translate(${ax} ${ay}) rotate(${-30-10*reach})`}><path d="M0 0L520 60L560 -70L40 -120Z" fill="#2E3440" strokeWidth={9}/><path d="M0 0Q-60 -20 -70 -70Q-60 -120 40 -120Z" fill="#E8B996" strokeWidth={8}/>
    {got>0&&<g transform="translate(120 -150) rotate(30)">{Array.from({length:got}).map((_,k)=><g key={k} transform={`translate(0 ${-k*60})`}>{RICE(200)}</g>)}</g>}</g></SV></Layer>
 </Stage></AbsoluteFill>;
};

// =============== caught: the door bursts open, a flashlight hits him with three trays in his arms; freeze; the trays drop ===============
export const ActCaught:React.FC<ActP>=({t,dur})=>{
 const {f,t0,tt}=useAct(t),k1=Math.round(dur*.18),k2=k1+3,k3=Math.round(dur*.62);
 const open=kf(tt,[[k1-2,0],[k1+2,1]]),frozen=tt>=k2&&tt<k3,drop=clamp01((tt-k3)/8);
 const man=MAN(640,1650,1.35,'homeNight',{expr:ff=>ff-t0<k1?'concern':'shock',take:[{at:t0+k1+1,from:'concern',amt:1.4}],eye:[-16,0],lookAt:()=>-.6,
  pose:(r,ff)=>{const s=ff-t0,up=kf(s,[[k1,0],[k1+4,1]]),d=clamp01((s-k3)/8);r.hands=[[-90+40*d,-260+120*d-40*up],[90-30*d,-250+110*d-40*up]];
   r.handProps=[hand(0,d>0?'open':'grip',d>0?undefined:<g transform="translate(40 -10)">{[0,1,2].map(k=><g key={k} transform={`translate(0 ${-k*44})`}>{RICE(120)}</g>)}</g>),hand(1,'open')];r.hip[0]+=10*up;r.torso+=-5*up;}});
 const mgr:Actor2Opt={look:'official',x:180,y:1560,s:1.2,expr:'angry',seed:6,light:'homeNight',cast:true,eye:[18,0],springs:{props:null},
  pose:(r)=>{r.hands=[[-90,-140],[200,-330]];r.handProps=[hand(0,'relaxed'),hand(1,'grip',<g><rect x={-18} y={-80} width={36} height={90} rx={8} fill="#3A3F48" stroke={INK} strokeWidth={5}/><circle cy={-84} r={22} fill="#FFF3B0" stroke={INK} strokeWidth={5}/></g>)];}};
 const sz=snapZoom(f,t0+k2,1.2,[640,900]),c=cam({x:sz.x,y:sz.y,zoom:sz.zoom*slowPush(f,t0+k2,k3-k2,.05),rot:dutch(f,t0+k2,4,3)},f,[[t0+k1,18],[t0+k3+8,8]],1,8);
 return <AbsoluteFill style={{overflow:'hidden'}}><Stage cam={c} light="homeNight" impact={tt-k1}>
  <Layer depth={.9}><Office rice={1} fan={false} door={open} night doorLight={open}/></Layer>
  {open>0&&<Layer depth={.95}><Beam id="fl" pts={[[260,1080],[300,1150],[900,700],[900,1500]]} color="#FFF3B0" opacity={.32*open}/></Layer>}
  <Layer depth={1}>
   {open>.3&&<Actor2 {...mgr}/>}
   <Contact x={640} y={1650} rx={130} light="homeNight"/><Actor2 {...man}/>
   {drop>0&&<SV>{[0,1,2].map(k=>{const y=1240+420*Math.min(1,drop*drop*(1+k*.2));return <g key={k} transform={`translate(${560+70*k} ${y}) rotate(${(k-1)*40*drop})`}>{RICE(140)}</g>;})}</SV>}
  </Layer>
  {frozen&&<AbsoluteFill style={{background:'rgba(255,255,255,.06)',boxShadow:'inset 0 0 0 18px #FFFFFF'}}/>}
 </Stage>
 {frozen&&<Txt x={540} y={200} s={130} c="#FFE14D" rot={-4}>적발!</Txt>}
 </AbsoluteFill>;
};

// =============== fridge: his small room at night; he opens the fridge: empty, the light spills on his face ===============
export const ActFridge:React.FC<ActP>=({t,dur})=>{
 const {f,t0,tt}=useAct(t),k1=Math.round(dur*.25);
 const open=kf(tt,[[k1-4,0],[k1+4,1]]);
 const o=MAN(380,1680,1.4,'homeNight',{expr:ff=>ff-t0<k1+6?'normal':'tired',take:[{at:t0+k1+5,from:'normal',amt:.8}],eye:[22,0],
  pose:(r,ff)=>{const s=ff-t0,a=kf(s,[[0,0],[k1,1]]);r.hands=[[-78,-118],[78+180*a,-140-200*a]];r.handProps=[hand(0,'relaxed'),hand(1,a>.6?'fist':'relaxed')];r.head=4*a-6*kf(s,[[k1+8,0],[k1+20,1]]);r.hip[1]+=8*kf(s,[[k1+8,0],[k1+20,1]]);}});
 const c=cam({zoom:slowPush(f,t0+k1,dur-k1,.12)*1.05,x:60,y:-40},f,[],.8,2);
 return <AbsoluteFill style={{overflow:'hidden'}}><Stage cam={c} light="homeNight">
  <Layer depth={.9}><SV><path d="M-200 -100H1280V1240H-200Z" fill="#2A2C3A" stroke="none"/>{Array.from({length:12}).map((_,i)=><path key={i} d={`M${-160+i*110} 0V1240`} stroke="#30323F" strokeWidth={14}/>)}
   <path d="M-200 1240H1280V2100H-200Z" fill="#24201C" stroke="none"/><path d="M-200 1240H1280" strokeWidth={9}/>
   <g transform="translate(760 1240)"><path d="M-180 0V-760H180V0Z" fill="#DCE2E4" strokeWidth={9}/>
    <path d="M-160 -740H160V-20H-160Z" fill={open>0?'#FFFBE8':'#C9D0D2'} strokeWidth={6}/>{open>0&&[-560,-380,-200].map(y=><path key={y} d={`M-150 ${y}H150`} stroke="#B9C2C4" strokeWidth={8}/>)}
    {open>0&&<g transform="translate(60 -230)"><path d="M-30 0V-40H30V0Z" fill="#E8EEF0" strokeWidth={4}/></g>}
    <path d={`M-180 -760L${-180-260*open} ${-700}V${-40}L-180 0Z`} fill="#C9D0D2" strokeWidth={8}/></g></SV></Layer>
  {open>0&&<Layer depth={.95}><Beam id="fr" pts={[[600,500],[920,500],[1100,1900],[100,1900]]} color="#EAF6FF" opacity={.25*open}/></Layer>}
  <Layer depth={1}><Contact x={380} y={1680} rx={130} light="homeNight"/><Actor2 {...o}/></Layer>
 </Stage></AbsoluteFill>;
};

// =============== hungry: close on him, hand on his stomach, sweat; the growl (꼬르륵) wobbles out ===============
export const ActHungry:React.FC<ActP>=({t,dur})=>{
 const {f,t0,tt}=useAct(t),k1=Math.round(dur*.3);
 const o=MAN(540,1820,1.75,'street',{expr:'tired',fx:{sweat:[t0-30,t0+400]},eye:[0,6],breath:2,
  pose:(r,ff)=>{const s=ff-t0,g=kf(s,[[k1-6,0],[k1,1]]);r.hands=[[-40,-220+10*Math.sin(s*.4)*g],[60,-200]];r.handProps=[hand(0,'open'),hand(1,'open')];r.hip[1]+=10*g;r.torso+=-4*g;r.head=-8*g;}});
 const c=cam({zoom:slowPush(f,t0,dur,.1)*1.02,y:-30},f,[[t0+k1,6]],1.2,6);
 const g=tt>=k1?1:0,wob=Math.sin(tt*.9)*4;
 return <AbsoluteFill style={{overflow:'hidden'}}><Stage cam={c} light="street">
  <Layer depth={.6}><SV><path d="M-200 -100H1280V2100H-200Z" fill="#F2C46A" stroke="none"/><circle cx={820} cy={260} r={150} fill="#FFF4C0" stroke="none"/>
   {Array.from({length:10}).map((_,k)=><path key={k} d={`M${-100+k*130} ${1000+20*Math.sin(f*.2+k)}q30 -40 0 -80q-30 -40 0 -80`} fill="none" stroke="#FFE7A8" strokeWidth={6} opacity={.5}/>)}</SV></Layer>
  <Layer depth={1}><Actor2 {...o}/></Layer>
 </Stage>
 {g>0&&<Txt x={540+wob} y={1420} s={120} c="#FFE14D" rot={-6+wob}>꼬르륵</Txt>}
 </AbsoluteFill>;
};

// =============== heat: midday street, blazing sun and heat haze; he trudges across the frame wiping sweat ===============
export const ActHeat:React.FC<ActP>=({t,dur})=>{
 const {f,t0}=useAct(t);
 const o=MAN(820,1520,1.1,'street',{expr:'tired',fx:{sweat:[t0-30,t0+400]},eye:[-12,4],walk:{x0:820,v:-3.2,from:t0-200,cycle:30,stance:.6,lift:12,arms:5},
  pose:(r,ff)=>{const s=ff-t0,w=Math.max(0,Math.sin(s*.12));r.hands=[[-200*w-60,-330*w-120+20],[78,-118]];r.handProps=[hand(0,w>.4?'open':'relaxed'),hand(1,'relaxed')];r.torso+=6;r.head=-4;}});
 const c=cam({zoom:1.04+.05*clamp01(t/dur),x:(xAt(o,f)-700)*.4,rot:-1.5},f,[],1,3);
 return <AbsoluteFill style={{overflow:'hidden',filter:`hue-rotate(-6deg) saturate(1.25)`}}><Stage cam={c} light="street">
  <Layer depth={.3}><SV><path d="M-200 -100H1280V900H-200Z" fill="#FFD27A" stroke="none"/><circle cx={300} cy={300} r={120} fill="#FFF8D0" stroke="none"/>
   <g transform={`translate(300 300) rotate(${f*.6})`}>{Array.from({length:12}).map((_,k)=><path key={k} d="M0 -150L-20 -260H20Z" fill="#FFF0B0" stroke="none" transform={`rotate(${k*30})`}/>)}</g></SV></Layer>
  <Layer depth={.85}><SV>{[[-120,520,260],[160,600,200],[700,480,300]].map(([x,y,w],i)=><g key={i}><path d={box(x,y,w,620)} fill="#D9B48A" strokeWidth={6}/>{Array.from({length:8}).map((_,j)=><path key={j} d={box(x+20+(j%2)*(w/2-10),y+40+Math.floor(j/2)*130,w/2-40,70)} fill="#9FC6D8" strokeWidth={4}/>)}</g>)}
   <path d="M-200 1100H1280V2100H-200Z" fill="#B9A68A" stroke="none"/><path d="M-200 1100H1280" strokeWidth={9}/>
   {Array.from({length:8}).map((_,k)=><path key={k} d={`M${-100+k*170} ${1250+30*Math.sin(f*.25+k)}q40 -14 80 0t80 0`} fill="none" stroke="#FFF2C8" strokeWidth={5} opacity={.55}/>)}</SV></Layer>
  <Layer depth={1}><Contact x={xAt(o,f)} y={1520} rx={110} light="street"/><Actor2 {...o}/></Layer>
 </Stage></AbsoluteFill>;
};

// =============== plead: courtroom, he stands at the dock, head bowed, slow push in ===============
export const ActPlead:React.FC<ActP>=({t,dur})=>{
 const {f,t0}=useAct(t);
 const o=MAN(540,1640,1.35,'court',{expr:'concern',eye:[0,8],breath:1.6,pose:(r)=>{r.hands=[[-30,-160],[30,-160]];r.handProps=[hand(0,'relaxed'),hand(1,'relaxed')];r.head=-6;r.torso=-2;}});
 const c=cam({zoom:slowPush(f,t0,dur,.12)*1.02,y:40+40*clamp01(t/dur),focus:1,focusAmt:20},f,[],.7,2); // y>0 lifts: chin stays above the subtitle band (q054 L05)
 return <AbsoluteFill style={{overflow:'hidden'}}><Stage cam={c} light="court">
  <Layer depth={.3}><CourtOut/></Layer><Layer depth={.86}><CourtWall/><CourtDais/></Layer>
  <Layer depth={.92}><Beam id="pl" pts={[[105,130],[255,130],[760,1300],[420,1300]]} color="#F4FAFF" opacity={.22}/><Motes box={[150,200,600,1000]} n={24}/></Layer>
  <Layer depth={1}><Actor2 {...o}/><SV><path d="M180 1400H900V1470H180Z" fill="#8A6A4E" strokeWidth={8}/><path d="M220 1470V1920M860 1470V1920" strokeWidth={14}/></SV></Layer>
 </Stage></AbsoluteFill>;
};

// =============== gavel: low angle on the bench; the judge lifts the gavel and slams; "징역 1년" snaps in ===============
export const ActGavel:React.FC<ActP>=({t,dur,p})=>{
 const {f,t0,tt}=useAct(t),hit=Math.round(Math.min(dur*.45,26));
 const GAV=<g stroke={INK} strokeWidth={5}><rect x={-8} y={-10} width={16} height={110} fill="#8A5A2A"/><rect x={-60} y={-50} width={120} height={46} rx={10} fill="#6A3E1E"/></g>;
 const j:Actor2Opt={look:'judge',x:540,y:1500,s:1.4,expr:ff=>ff-t0<hit?'serious':'angry',seed:2,light:'courtDark',eye:[0,6],springs:{hands:null,props:null},
  pose:(r,ff)=>{const s=ff-t0,up=kf(s,[[0,0],[hit-6,1]]),dn=s>=hit?1:0;r.hands=[[-78,-160],[160,-260-220*up*(1-dn)+40*dn]];r.handProps=[hand(0,'relaxed'),hand(1,'grip',GAV,dn?-80:-20+30*up)];r.torso+=3*dn;}};
 const sz=snapZoom(f,t0+hit,1.12,[700,1200]),c=cam({x:sz.x,y:sz.y+80,zoom:sz.zoom*1.04,rot:dutch(f,t0+hit,5,-2)},f,[[t0+hit,22]],1,7);
 const txt=tt<hit?0:1+.25*Math.exp(-(tt-hit)/3);
 return <AbsoluteFill style={{overflow:'hidden'}}><Stage cam={c} light="courtDark">
  <Layer depth={.86}><CourtWall/></Layer>
  <Layer depth={1}><Actor2 {...j}/><SV><path d="M-200 1360H1280V2100H-200Z" fill="#5A3A22" strokeWidth={10}/><path d="M-200 1400H1280" stroke="#7A5434" strokeWidth={12}/>
   <g transform="translate(540 1680)"><path d="M-200 0H200" stroke={GOLD} strokeWidth={14}/></g></SV></Layer>
  {tt>=hit&&<SpeedLines t={tt-hit} dur={6} center={[700,1360]} inner={420} n={22} color="#FFFFFF" opacity={.7}/>}
 </Stage>
 {txt>0&&<div style={{...type,position:'absolute',left:40,top:200,width:1000,zIndex:22,transform:`scale(${txt})`,transformOrigin:'50% 70%'}}><div style={{fontSize:Math.min(210,Math.floor(1900/Math.max(1,(p?.text??'').length))),color:'#FFE14D',WebkitTextStroke:`18px ${INK}`,paintOrder:'stroke fill'}}>{p?.text??''}</div></div>}
 </AbsoluteFill>;
};

// =============== bars: cell; the barred door slides shut in front of him (clang), slow push on his face ===============
export const ActBars:React.FC<ActP>=({t,dur})=>{
 const {f,t0,tt}=useAct(t),shut=Math.round(Math.min(dur*.35,18)),slide=kf(tt,[[0,0],[shut,1]]);
 const o=MAN(540,1680,1.5,'cell',{expr:'tired',eye:[0,6],breath:1.6,pose:(r)=>{r.hands=[[-70,-120],[70,-120]];r.handProps=[hand(0,'relaxed'),hand(1,'relaxed')];r.head=-5;}});
 const c=cam({zoom:slowPush(f,t0+shut,dur-shut,.1)*1.02,focus:.95,focusAmt:14},f,[[t0+shut,20]],.7,4);
 const xs=[180,360,540,720,900].map(x=>x-1100*(1-slide));
 return <AbsoluteFill style={{overflow:'hidden'}}><Stage cam={c} light="cell">
  <Layer depth={.3}><CellOut/></Layer><Layer depth={.88}><CellWall/></Layer>
  <Layer depth={1}><Contact x={540} y={1680} rx={130} light="cell"/><Actor2 {...o}/></Layer>
  <Layer depth={1.2}><ForeBars xs={xs}/></Layer>
 </Stage>{tt>=shut&&tt<shut+8&&<Txt x={540} y={260} s={120} c="#E8EEF0" rot={-3}>철컹</Txt>}</AbsoluteFill>;
};

// =============== past: label (e.g. "2006년부터") — the cell door slams three times, each time on the same man in another year's clothes ===============
export const ActPast:React.FC<ActP>=({t,dur,p})=>{
 const {f,t0,tt}=useAct(t),per=Math.max(10,Math.floor(dur/3)),k=Math.min(2,Math.floor(tt/per)),u=tt-k*per,slam=kf(u,[[0,0],[5,1]]);
 const looks=['inmate','inmate2','hoodie'] as const;
 const o:Actor2Opt={look:looks[k],x:540,y:1680,s:1.4,expr:'tired',seed:4+k,light:'cell',cast:true,eye:[0,6],springs:{props:null},pose:(r)=>{r.head=-4;r.hands=[[-70,-120],[70,-120]];}};
 const c=cam({zoom:1.08-.04*k+.03*clamp01(u/per),rot:[-2,2,-1][k]},f,[[t0+k*per+5,18]],.7,3+k);
 const xs=[180,360,540,720,900].map(x=>x-1100*(1-slam));
 return <AbsoluteFill style={{overflow:'hidden',filter:k<2?'grayscale(.7) sepia(.35)':undefined}}><Stage cam={c} light="cell">
  <Layer depth={.3}><CellOut/></Layer><Layer depth={.88}><CellWall/></Layer>
  <Layer depth={1}><Actor2 {...o}/></Layer><Layer depth={1.2}><ForeBars xs={xs}/></Layer>
 </Stage>{p?.label&&<Txt x={540} y={170} s={110} c="#FFE14D">{p.label}</Txt>}</AbsoluteFill>;
};

// =============== release: the prison gate rolls open; he walks out into daylight (then, in the next shot, back to the office) ===============
export const ActRelease:React.FC<ActP>=({t,dur})=>{
 const {f,t0,tt}=useAct(t),k1=Math.round(dur*.35),open=kf(tt,[[0,0],[k1,1]]);
 const o=MAN(540,1540,1.05,'street',{expr:'normal',eye:[0,4],walk:{x0:540,v:0,from:t0},pose:(r,ff)=>{const s=ff-t0;r.hip[1]+=0;r.head=-2;}});
 const scale=1+.35*clamp01((tt-k1)/(dur-k1)),c=cam({zoom:1.02*slowPush(f,t0,dur,.08)},f,[[t0+k1,6]],.8,5);
 return <AbsoluteFill style={{overflow:'hidden'}}><Stage cam={c} light="street">
  <Layer depth={.9}><SV><path d="M-200 -100H1280V1200H-200Z" fill="#9FB4C2" stroke="none"/>
   <path d="M-200 300H1280V1200H-200Z" fill="#8A929A" strokeWidth={8}/>{[400,560,720,880,1040].map(y=><path key={y} d={`M-200 ${y}H1280`} stroke="#7E868E" strokeWidth={6}/>)}
   <path d="M200 520H880V1200H200Z" fill="#F4F0DA" strokeWidth={8}/>
   <path d={`M200 520H${540-340*open}V1200H200Z`} fill="#5A646C" strokeWidth={8}/><path d={`M${540+340*open} 520H880V1200H${540+340*open}Z`} fill="#5A646C" strokeWidth={8}/>
   <path d="M-200 1200H1280V2100H-200Z" fill="#A79C88" stroke="none"/><path d="M-200 1200H1280" strokeWidth={9}/>
   <path d="M380 1200L700 1200L1000 2100H80Z" fill="#F4F0DA" stroke="none" opacity={.35*open}/></SV></Layer>
  <Layer depth={1}>{tt>k1*.6&&<g style={{transform:`scale(${scale})`,transformOrigin:'540px 1540px'}}><Actor2 {...o}/></g>}</Layer>
 </Stage></AbsoluteFill>;
};

export const ACTS:Record<string,React.FC<ActP>>={grab:ActGrab,sneak:ActSneak,reach:ActReach,caught:ActCaught,fridge:ActFridge,hungry:ActHungry,heat:ActHeat,plead:ActPlead,gavel:ActGavel,bars:ActBars,past:ActPast,release:ActRelease};
