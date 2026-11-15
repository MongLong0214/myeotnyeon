// q056 (2026-11-16) police-stop moves. The officer is drawn faceless (anonymous); the fall is suggested (a slide and a pose), no injury drawn.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const BOX=(dx:number,bob:number)=><g transform={`translate(${dx} ${bob})`}><path d="M470 1330H1180V1720H470Z" fill="#D8D6CE" strokeWidth={10}/><path d="M470 1330H1180" strokeWidth={12}/><circle cx={700} cy={1730} r={90} fill="#1A1A1E" strokeWidth={10}/><circle cx={700} cy={1730} r={34} fill="#9AA0A8" strokeWidth={6}/></g>;
// moving at frame 0: the faceless officer runs beside the car, right arm reaching into the driver's window; the driver floors it (speed streaks, shudder)
export const move:ActionFn=(c)=>{
 const bob=3*Math.sin(c.f*.9);
 const d=base(c.A,750,c.light,{s:1.0,y:1450,expr:'angry',eye:[-30,0],sit:()=>1,pose:(r,ff)=>{r.hands=[[-30,-230],[70,-220]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.torso+=6;}});
 const o=base(c.B==='clerk'?'cop':c.B,340,c.light,{s:1.0,y:1490,anonymous:true,seed:4,eye:[24,0],walk:{x0:340,v:0,from:c.t0-10,cycle:11,stance:.6,lift:34,arms:6},pose:(r)=>{r.torso+=18;r.head+=-6;r.hands=[[170,-330],[260,-300]];r.handProps=[hand(0,'open'),hand(1,'open')];}});
 const sp=[0,1,2,3,4].map(k=><path key={k} d={`M${-100-((c.f*60+k*210)%900)+900} ${1380+k*70}h${160+k*20}`} stroke="#FFFFFF" strokeWidth={8} opacity={.55}/>);
 return {actors:[o,d],car:true,front:<SV>{BOX(0,bob)}{sp}</SV>,hits:[],focus:[560,1150],key:at(c,.5),pair:[300,800]};
};
