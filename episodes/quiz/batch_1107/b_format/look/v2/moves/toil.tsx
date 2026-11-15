// q055 (2026-11-15) salt-farm moves. The victims are drawn faceless (anonymous: no eyes, brows or mouth); violence is only suggested (impact flash, recoil), never an injury.
import React from 'react';
import {kf} from '../../../Kit';
import {hand} from '../../BActing';
import {POSE,xAt} from '../Actor2';
import {base,at,type ActionFn} from '../Kit3';
const RAKE=<g stroke="#2A2218" strokeWidth={9} strokeLinecap="round"><path d="M0 40L-90 -330" stroke="#8A6A4E" strokeWidth={14}/><path d="M-170 -360H-30" strokeWidth={14}/>{[-150,-115,-80,-45].map(x=><path key={x} d={`M${x} -360V-315`} strokeWidth={8}/>)}</g>;
// two faceless workers rake salt in the brine pans while the owner stands over them with his arms crossed
export const move:ActionFn=(c)=>{
 const w=(x:number,ph:number)=>base(c.A,x,c.light,{s:1.0,y:1490,anonymous:true,seed:x%7,eye:[0,4],pose:(r,ff)=>{const s=ff-c.t0+ph,sw=Math.sin(s*.16);r.hands=[[-40+34*sw,-190],[64+26*sw,-130]];r.handProps=[hand(0,'grip',RAKE,-8-8*sw),hand(1,'grip')];r.torso+=10+7*sw;r.head+=-6;r.hip[0]+=-10*sw;}});
 const boss=base(c.B,830,c.light,{s:1.0,y:1490,expr:'serious',eye:[-24,0],seed:5,pose:(r)=>{POSE.armsCrossed(r,1);}});
 const a=w(430,0);
 return {actors:[a,boss],hits:[],focus:[550,1100],key:at(c,.5),pair:[300,800]};
};
