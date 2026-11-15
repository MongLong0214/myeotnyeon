// q056 (2026-11-16) police-stop moves. The officer is drawn faceless (anonymous); the fall is suggested (a slide and a pose), no injury drawn.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const CAR=(bob:number,dx:number)=><g transform={`translate(${dx} ${-150+bob})`}><path d="M60 1500Q80 1240 300 1200L420 1060H860L1000 1220Q1080 1260 1080 1500V1700H60Z M440 1090H840L950 1220H340Z" fill="#ECEAE4" fillRule="evenodd" strokeWidth={10}/><path d="M440 1090H840L950 1220H340Z" fill="#9FCFEA" opacity={.18} strokeWidth={6}/><circle cx={300} cy={1700} r={110} fill="#1A1A1E" strokeWidth={10}/><circle cx={300} cy={1700} r={40} fill="#9AA0A8" strokeWidth={6}/><circle cx={880} cy={1700} r={110} fill="#1A1A1E" strokeWidth={10}/><circle cx={880} cy={1700} r={40} fill="#9AA0A8" strokeWidth={6}/></g>;
// the faceless officer points at the ground ("get out") from the roadside while the driver stays in the car, jaw set, eyes forward
export const move:ActionFn=(c)=>{
 const d=base(c.A,750,c.light,{s:1.0,y:1450,expr:'serious',eye:[-30,0],sit:()=>1,pose:(r,ff)=>{const s=ff-c.t0;r.hands=[[-30,-230],[70,-220]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.head+=2*Math.sin(s*.2);}});
 const o=base(c.B==='clerk'?'cop':c.B,330,c.light,{s:1.0,y:1490,anonymous:true,seed:4,eye:[24,0],pose:(r,ff)=>{const s=ff-c.t0,p=Math.max(0,Math.sin(s*.3));r.torso+=6;r.hands=[[-60,-200],[210+30*p,-300-80*p]];r.handProps=[hand(0,'fist'),hand(1,'point')];r.head+=3*Math.sin(s*.4);}});
 return {actors:[o,d],hits:[],focus:[540,1120],key:at(c,.5),pair:[260,780],
  front:<SV><path d="M470 1330H1180V1720H470Z" fill="#D8D6CE" strokeWidth={10}/><path d="M470 1330H1180" strokeWidth={12}/><circle cx={700} cy={1730} r={90} fill="#1A1A1E" strokeWidth={10}/></SV>};
};
