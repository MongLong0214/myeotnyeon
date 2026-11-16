// 3 s (90 frame) impact beat, test composition for the extreme FX. Lion vs grizzly, both art v3, read-only through ExtremeAnimal.
//  0-11  reaction cutaway: tiger deadpan (hold, twitch, slow sweat drop)      12-21 wide hold (deadpan-to-chaos hold)
//  22-24 explosive charge + zoom push                                         25-27 impact: face press, paper flat, invert frame, teeth/whiskers/dust
//  28-44 dazed grizzly, lion recoil                                           45-54 cutaway: grizzly shock, jaw to chest
//  55-89 decisive move: aura, rays, speed tunnel, rage, spit; grizzly ugly-cries
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {useCurrentFrame} from 'remotion';
import {pose,PoseName} from '../Beasts';
import type {PX} from '../Rig';
import {INK} from '../Beasts';
import {ExtremeAnimal,mouthPoint,headPoint,eyeLag,Cutaway,AuraRays,SpeedTunnel,ZoomInvert,Teeth,Whiskers,Dust,Spit,SweatSpray,paperFlat,facePress,zoomPunch,twitchAt,slowDrop,TIMING,deadpanToChaos} from './index';
import {hs,easeOut,ring} from './physics';

const GY=1330,S=.62,IMP=25;
const mix=(a:number,b:number,u:number)=>a+(b-a)*Math.max(0,Math.min(1,u));
const lionPose=(f:number):PX=>{
 if(f<22)return pose('idle',undefined,0,{smile:0,brow:.2,head:-2});
 if(f<25)return pose('idle','charge',(f-21)/3,{head:mix(-2,18,(f-21)/3),lean:mix(0,9,(f-21)/3)}) as PX;
 if(f<45){const u=(f-IMP)/20;return pose('charge','idle',easeOut(u),{head:mix(18,-6,easeOut(u*1.4)),lean:mix(9,-3,u)}) as PX;}
 if(f<55)return pose('idle') as PX;
 const u=Math.min(1,(f-55)/6);return pose('idle','roar',easeOut(u),{rear:.2*u,lean:-4*u}) as PX;};
const grizPose=(f:number):PX=>f<IMP?pose('idle',undefined,0,{smile:0,brow:0}) as PX:f<45?pose('hit','tired',(f-IMP)/20,{head:mix(-22,14,(f-IMP)/20)}) as PX:pose('hit','idle',.4,{head:-4}) as PX;
const BG:React.FC<{inv?:boolean}>=()=><g><rect width={1080} height={1920} fill="#BFD8E8"/><rect y={GY-10} width={1080} height={700} fill="#D8C79A"/><path d={`M0 ${GY-10}H1080`} stroke={INK} strokeWidth={8}/>
 {Array.from({length:14}).map((_,i)=><path key={i} d={`M${60+i*80} ${GY+40+(i%3)*50}h${30+hs(i,2)*30}`} stroke="#B9A878" strokeWidth={6} strokeLinecap="round"/>)}</g>;

export const Impact:React.FC=()=>{
 const f=useCurrentFrame();
 // hard-cut cutaways
 if(f<12){const hold=deadpanToChaos(f,TIMING.standard);
  return <AbsoluteFill><svg width={1080} height={1920}><Cutaway kind="tiger" p={pose('idle',undefined,0,{smile:0,brow:0,head:-2}) as PX} t={f} f={f} fx={{expr:'deadpan',k:1,twitch:twitchAt(f,[6,9]),sweatSlow:slowDrop(f,1,10),boil:true,boilAmp:1.4,look:.6,wobble:0}} zoom={3.0}/></svg></AbsoluteFill>;
  void hold;}
 if(f>=45&&f<55){const g=f-45,sh=deadpanToChaos(g,{hold:3,burst:6});
  return <AbsoluteFill><svg width={1080} height={1920}><Cutaway kind="grizzly" p={pose('hit','idle',.5,{head:-8,jaw:0}) as PX} t={f} f={g} flip fx={{expr:'shock',k:g<3?.15:Math.min(1.2,.5+g*.15),sweat:1,boil:true,boilAmp:1.8,wobble:g>=3?.6:0}} zoom={2.35} shake={g>=3?sh.shake*26:0} bg="#F2C9C2"/></svg></AbsoluteFill>;}

 const lp=lionPose(f),gp=grizPose(f);
 const chaos=deadpanToChaos(f-12,{hold:10,burst:30});
 // positions
 const lxF=f<22?150:f<25?mix(150,282,easeOut((f-21)/3)):f<=IMP+2?282:mix(282,170,easeOut((f-IMP-3)/17));
 const gx=f<IMP?900:mix(900,990,easeOut((f-IMP)/10)),gTilt=f<IMP?0:-14*ring((f-IMP)/30,.8,3);
 const flatK=paperFlat(f,IMP,3,14),pr=facePress(f,IMP,3);
 const zp=zoomPunch(f,19,6,1.7),aura=f>=55?Math.min(1,(f-55)/4):0;
 const shake=f>=IMP&&f<IMP+12?(hs(f,1)-.5)*34*(1-(f-IMP)/12):f>=55?(hs(f,6)-.5)*14:0;
 const lipM=mouthPoint('grizzly',gp,f,{x:gx,y:GY,s:S,flip:true});
 const whisk=headPoint('lion',lp,f,{x:lxF,y:GY,s:S},[270,-10]);
 const lag=eyeLag('lion',lionPose,f);
 const lionFx=f<12?undefined:f<22?{expr:'rage' as const,k:.35+.65*(f-12)/10,steam:1,wobble:0,boil:true,boilAmp:1.2}
  :f<IMP?{expr:'rage' as const,k:1,lag,boil:true,boilAmp:2.4,wobble:.7}
  :f<IMP+3?{facePress:pr,boil:true,boilAmp:2.2,wobble:.8}
  :f<55?{expr:f<40?'smug' as const:'deadpan' as const,k:1,boil:true,sweat:f>=40?1:0,wobble:f<IMP+12?.5:0}
  :{expr:'rage' as const,k:1,steam:1.4,wobble:.9,boil:true,boilAmp:1.8,aura:{k:aura}};
 const grizFx=f<IMP?{expr:'deadpan' as const,k:1,twitch:twitchAt(f,[14,18]),boil:true,boilAmp:1.2,sweat:f>14?.6:0}
  :f<IMP+3?{expr:'shock' as const,k:1.1,flat:flatK,flatAng:0,boil:true,wobble:1,boilAmp:2.5}
  :f<45?{expr:'dazed' as const,k:Math.min(1,(f-IMP-3)/3),flat:flatK,drool:Math.min(1,(f-IMP)/12),spray:f<IMP+16?(f-IMP-3)/13:0,boil:true,boilAmp:1.8}
  :{expr:'cry' as const,k:1,boil:true,wobble:.6,boilAmp:1.6,flat:flatK};
 const scene=<g>
  <BG/>
  {f>=55&&<AuraRays cx={lxF+280*S} cy={GY-260} t={f} k={aura} r1={820}/>}
  {f>=55&&<SpeedTunnel cx={lxF+300*S} cy={GY-300} t={f} k={aura} speed={.11}/>}
  <ExtremeAnimal kind="grizzly" x={gx} y={GY} s={S} flip p={gp} t={f} art tilt={gTilt} sq={f===IMP?-.08:0} fx={grizFx}/>
  <ExtremeAnimal kind="lion" x={lxF} y={GY} s={S} p={lp} t={f} art vel={f>=22&&f<25?[86,0]:undefined} fx={lionFx}/>
  <Dust x={(lxF+300*S+gx-300*S)/2} y={GY} t={f} t0={IMP} s={1.1}/>
  <Dust x={170} y={GY} t={f} t0={22} s={.7} spread={.6}/>
  <Teeth x={lipM[0]} y={lipM[1]} t={f} t0={IMP} dir={1} n={3} s={1.3}/>
  <Whiskers x={whisk[0]} y={whisk[1]} t={f} t0={IMP} dir={-1} n={5} s={1}/>
  <SweatSpray x={lxF+150} y={GY-380} t={f} t0={IMP+3} s={1.2}/>
  <Spit x={headPoint('lion',lp,f,{x:lxF,y:GY,s:S},[262,10])[0]} y={headPoint('lion',lp,f,{x:lxF,y:GY,s:S},[262,10])[1]} t={f} t0={58} dir={1} n={12} s={1.4} life={16}/>
  <Spit x={headPoint('lion',lp,f,{x:lxF,y:GY,s:S},[262,10])[0]} y={headPoint('lion',lp,f,{x:lxF,y:GY,s:S},[262,10])[1]} t={f} t0={68} dir={1} n={10} s={1.2} life={14}/>
 </g>;
 // push toward the contact point before impact; colour invert lands on the impact frame; after it the camera hard-cuts back
 const zf=f>=55?1+.012*(f-55):zp.z;
 return <AbsoluteFill><svg width={1080} height={1920}><g transform={`translate(${shake} ${shake*.6})`}>
  <ZoomInvert cx={540} cy={GY-260} z={zf} invert={zp.invert}>{scene}</ZoomInvert></g></svg></AbsoluteFill>;
};
void (null as unknown as PoseName);
