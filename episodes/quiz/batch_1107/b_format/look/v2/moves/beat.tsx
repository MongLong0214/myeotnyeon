// q055 (2026-11-15) salt-farm moves. The victims are drawn faceless (anonymous: no eyes, brows or mouth); violence is only suggested (impact flash, recoil), never an injury.
import React from 'react';
import {kf} from '../../../Kit';
import {hand} from '../../BActing';
import {POSE,xAt} from '../Actor2';
import {base,at,type ActionFn} from '../Kit3';
// the owner's man hits a faceless worker with the flat of his hand: wind-up, impact flash, the worker recoils (no injury drawn)
export const move:ActionFn=(c)=>{
 const k=at(c,.45),a=base(c.A,340,c.light,{s:1.0,y:1490,expr:'angry',eye:[20,0],pose:(r,ff)=>{const s=ff-c.t0,w=kf(s,[[0,0],[k-5,1]]),q=kf(s,[[k-1,0],[k+6,1]]),p=s>=k?1:0;r.hands=[[-70,-210],[-50-60*w+300*q,-400-60*w+50*q]];r.handProps=[hand(0,'fist'),hand(1,p?'open':'fist')];r.torso+=-8*w*(1-q)+12*q;r.hip[0]+=-12*w*(1-q)+16*q;}});
 const b=base(c.B,725,c.light,{s:1.0,y:1490,anonymous:true,seed:5,eye:[-20,0],pose:(r,ff)=>{const s=ff-c.t0,h=kf(s,[[k,0],[k+9,1]]);POSE.recoil(r,h,1);r.hip[0]+=30*h;r.head+=-12*h;}});
 return {actors:[a,b],hits:[[c.t0+k,22]],focus:[640,1060],key:k,pair:[300,790]};
};
