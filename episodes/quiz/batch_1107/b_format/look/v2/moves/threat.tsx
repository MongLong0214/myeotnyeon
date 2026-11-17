// ja004 (2026-11-17): a drunk man leans in and points a hand at the cheek of a faceless passenger, who leans away. The blade is never drawn; only the reaction is shown.
import React from 'react';
import {kf} from '../../../Kit';
import {hand} from '../../BActing';
import {POSE} from '../Actor2';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const k=at(c,.4),a=base(c.A,330,c.light,{s:1.0,y:1490,expr:'angry',eye:[20,0],pose:(r,ff)=>{const s=ff-c.t0,w=kf(s,[[0,0],[k,1]]),sw=Math.sin(s*.5)*6*w;r.hands=[[-70,-210],[40+250*w+sw,-380-10*w]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.torso+=10*w;r.hip[0]+=14*w;}});
 const b=base(c.B,740,c.light,{s:1.0,y:1490,anonymous:true,seed:5,eye:[-20,0],pose:(r,ff)=>{const s=ff-c.t0,h=kf(s,[[k,0],[k+10,1]]);POSE.recoil(r,h,1);r.hip[0]+=26*h;r.head+=-14*h;}});
 return {actors:[a,b],hits:[[c.t0+k,10]],focus:[640,1060],key:k,pair:[300,790]};
};
