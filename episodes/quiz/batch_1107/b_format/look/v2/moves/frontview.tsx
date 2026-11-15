// front view through the windshield (q056): the drunk driver's face behind a real steering wheel, wipers, hood and headlights, the officer's arm gripping the left pillar at the edge
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,Arm} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const t=c.tt,sh=3*Math.sin(t*1.1),pulse=1+.025*Math.sin(t*.35);
 const d=base(c.A,540+sh,c.light,{s:.95,y:1301,expr:'tired',eye:[0,0],pose:(r,ff)=>{const s=ff-c.t0;r.hands=[[-150,-150],[150,-150]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.head+=8*Math.sin(s*.17);r.torso+=4*Math.sin(s*.17+1);}});
 const streak=[0,1,2,3,4,5,6,7].map(k=>{const a=k*45*Math.PI/180,u=((c.f*.04+k*.13)%1);return <path key={k} d={`M${540+Math.cos(a)*(250+700*u)} ${760+Math.sin(a)*(150+500*u)}L${540+Math.cos(a)*(330+900*u)} ${760+Math.sin(a)*(190+620*u)}`} stroke="#FFFFFF" strokeWidth={8} opacity={.35*u}/>;});
 return {actors:[d],car:true,hits:[],focus:[540,900],key:at(c,.5),
  front:<><SV>{streak}</SV><SV><g transform={`translate(${sh} 0) translate(540 1100) scale(${pulse}) translate(-540 -1100)`}>
   <path d="M60 480Q60 380 200 380H880Q1020 380 1020 480V1150L1060 1190V1660H20V1190L60 1150Z M190 520H890L970 1140H110Z" fill="#7F9DB8" fillRule="evenodd" strokeWidth={10}/>
   <path d="M190 520H890L970 1140H110Z" fill="#BFE3F2" opacity={.15} strokeWidth={6}/>
   <path d="M170 1080L520 800M900 1080L560 800" stroke="#1B1D22" strokeWidth={12}/>
   <circle cx={540} cy={1010} r={150} fill="none" stroke="#111318" strokeWidth={34}/><circle cx={540} cy={1010} r={150} fill="none" stroke="#3A3F48" strokeWidth={12}/><path d="M540 1010V1160M390 1010H690" stroke="#111318" strokeWidth={26}/><circle cx={540} cy={1010} r={34} fill="#3A3F48" strokeWidth={8}/>
   <path d="M60 1200H1020" stroke="#5E7690" strokeWidth={8}/><circle cx={190} cy={1420} r={72} fill="#FFE07A" strokeWidth={9}/><circle cx={890} cy={1420} r={72} fill="#FFE07A" strokeWidth={9}/>
   <rect x={360} y={1400} width={360} height={170} rx={20} fill="#2A2D34" strokeWidth={8}/>{[1440,1480,1520].map(y=><path key={y} d={`M380 ${y}H700`} stroke="#6B717A" strokeWidth={8}/>)}
   <rect x={40} y={1620} width={200} height={110} rx={20} fill="#1A1A1E" strokeWidth={8}/><rect x={840} y={1620} width={200} height={110} rx={20} fill="#1A1A1E" strokeWidth={8}/></g>
   <Arm x={-60+sh*2} y={830} ang={-6} len={520}/></SV></>};
};
