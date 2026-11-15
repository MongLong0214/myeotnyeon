// q056 (2026-11-16) police-stop moves. The officer is drawn faceless (anonymous); the fall is suggested (a slide and a pose), no injury drawn.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const CAR=(bob:number,dx:number)=><g transform={`translate(${dx} ${-150+bob})`}><path d="M60 1500Q80 1240 300 1200L420 1060H860L1000 1220Q1080 1260 1080 1500V1700H60Z M440 1090H840L950 1220H340Z" fill="#ECEAE4" fillRule="evenodd" strokeWidth={10}/><path d="M440 1090H840L950 1220H340Z" fill="#9FCFEA" opacity={.18} strokeWidth={6}/><circle cx={300} cy={1700} r={110} fill="#1A1A1E" strokeWidth={10}/><circle cx={300} cy={1700} r={40} fill="#9AA0A8" strokeWidth={6}/><circle cx={880} cy={1700} r={110} fill="#1A1A1E" strokeWidth={10}/><circle cx={880} cy={1700} r={40} fill="#9AA0A8" strokeWidth={6}/></g>;
// close pair: the faceless officer leans in with his right arm through the driver's window; the driver grips the wheel, looks ahead and the car starts to shudder
export const move:ActionFn=(c)=>{
 const k=at(c,.5),sh=c.tt>k?Math.sin(c.tt*1.7)*5:0;
 const d=base(c.A,750,c.light,{s:1.0,y:1450,expr:'angry',eye:[-26,0],sit:()=>1,pose:(r,ff)=>{r.hands=[[-30,-230],[70,-220]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.torso+=4;}});
 const o=base(c.B==='clerk'?'cop':c.B,330,c.light,{s:1.0,y:1450,anonymous:true,seed:4,eye:[24,0],pose:(r,ff)=>{const s=ff-c.t0,u=kf(s,[[0,0],[10,1]]);r.torso+=14*u;r.head+=-8;r.hands=[[170+60*u,-300],[210+80*u,-280]];r.handProps=[hand(0,'open'),hand(1,'open')];}});
 return {actors:[o,d],hits:[],focus:[560,1100],key:k,pair:[250,780],
  front:<SV><g transform={`translate(${sh} 0)`}><path d="M470 1330H1180V1720H470Z" fill="#D8D6CE" strokeWidth={10}/><path d="M470 1330H1180" strokeWidth={12}/><circle cx={700} cy={1730} r={90} fill="#1A1A1E" strokeWidth={10}/></g></SV>};
};
