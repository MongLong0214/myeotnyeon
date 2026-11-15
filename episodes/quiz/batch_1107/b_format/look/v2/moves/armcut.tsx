// insert close-up (q056): the officer's arm lies across the window sill with the glass pane pinning the wrist; the driver's big angry face is behind the opening
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,Arm} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const t=c.tt,jit=4*Math.sin(t*1.9),pane=kf(t,[[0,1020],[10,1100]]);
 const d=base(c.A,600,c.light,{s:1.0,y:1407,expr:'angry',eye:[-26,0],pose:(r,ff)=>{const s=ff-c.t0;r.hands=[[-140,-260],[140,-260]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.head+=3*Math.sin(s*.4);}});
 return {actors:[d],car:true,hits:[],focus:[560,900],key:at(c,.5),
  front:<><SV><path d="M-120 380H1200V1700H-120Z M170 560H910V1180H170Z" fill="#7F9DB8" fillRule="evenodd" strokeWidth={12}/><path d="M60 1180H1020V1300H60Z" fill="#6B88A4" strokeWidth={10}/></SV>
  <SV><Arm x={300+jit} y={1120} ang={-3} len={700}/><path d={`M170 ${pane}H910V1180H170Z`} fill="#BFE3F2" opacity={.38} strokeWidth={6}/><path d={`M170 ${pane}H910`} stroke="#FFFFFF" strokeWidth={8} opacity={.7}/></SV></>};
};
