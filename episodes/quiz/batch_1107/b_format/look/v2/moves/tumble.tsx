// q056 (2026-11-16) police-stop moves. The officer is drawn faceless (anonymous); the fall is suggested (a slide and a pose), no injury drawn.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const CAR=(bob:number,dx:number)=><g transform={`translate(${dx} ${-150+bob})`}><path d="M60 1500Q80 1240 300 1200L420 1060H860L1000 1220Q1080 1260 1080 1500V1700H60Z M440 1090H840L950 1220H340Z" fill="#ECEAE4" fillRule="evenodd" strokeWidth={10}/><path d="M440 1090H840L950 1220H340Z" fill="#9FCFEA" opacity={.18} strokeWidth={6}/><circle cx={300} cy={1700} r={110} fill="#1A1A1E" strokeWidth={10}/><circle cx={300} cy={1700} r={40} fill="#9AA0A8" strokeWidth={6}/><circle cx={880} cy={1700} r={110} fill="#1A1A1E" strokeWidth={10}/><circle cx={880} cy={1700} r={40} fill="#9AA0A8" strokeWidth={6}/></g>;
// the car speeds off to the right; the faceless officer is thrown onto the road: he staggers, goes down and slides (suggested by pose and a dust streak, no injury drawn)
export const move:ActionFn=(c)=>{
 const k=at(c,.3),car=kf(c.tt,[[0,420],[c.dur,1500]]),dn=kf(c.tt,[[k,0],[k+16,1]]),sl=kf(c.tt,[[k+10,0],[c.dur,1]]);
 const o=base(c.B==='clerk'?'cop':c.B,430+60*sl,c.light,{s:1.0,y:1420+10*dn,anonymous:true,seed:4,eye:[24,0],pose:(r)=>{r.torso+=-12+70*dn;r.head+=10*dn;r.hip[1]+=60*dn;r.hands=[[-120-60*dn,-300+150*dn],[140+60*dn,-330+200*dn]];r.handProps=[hand(0,'open'),hand(1,'open')];}});
 const dr=base(c.A,520,c.light,{s:.9,y:1660,expr:'serious',eye:[20,0],sit:()=>1,pose:(r)=>{r.hands=[[60,-250],[190,-240]];r.handProps=[hand(0,'fist'),hand(1,'fist')];}});
 return {actors:[o],hits:[],focus:[520,1250],key:k,pair:[420,900],
  front:<SV><g opacity={c.tt>k?1:0}><path d={`M${300+90*sl} 1690H${760+90*sl}`} stroke="#C9B898" strokeWidth={26} opacity={.6*dn}/></g><g transform={`translate(${car-420} 0)`}><path d="M470 1330H1180V1720H470Z" fill="#D8D6CE" strokeWidth={10}/><path d="M470 1330H1180" strokeWidth={12}/><circle cx={700} cy={1730} r={90} fill="#1A1A1E" strokeWidth={10}/></g></SV>};
};
