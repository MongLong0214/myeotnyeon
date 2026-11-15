// q055 (2026-11-15) salt-farm moves. The victims are drawn faceless (anonymous: no eyes, brows or mouth); violence is only suggested (impact flash, recoil), never an injury.
import React from 'react';
import {kf} from '../../../Kit';
import {hand} from '../../BActing';
import {POSE,xAt} from '../Actor2';
import {base,at,type ActionFn} from '../Kit3';
// close work: the owner's man winds a clothesline round a faceless worker's two wrists
const ROPE=(u:number)=><g stroke="#2A2218" strokeWidth={6} fill="none"><path d={`M-20 20Q${40+60*u} ${70-20*u} ${120} ${40}`} stroke="#E8DFC0" strokeWidth={14}/><path d={`M-20 20Q${40+60*u} ${70-20*u} ${120} ${40}`} strokeWidth={4} stroke="#8A7A5A" strokeDasharray="8 8"/></g>;
export const move:ActionFn=(c)=>{
 const k=at(c,.6),a=base(c.A,330,c.light,{s:1.1,expr:'serious',eye:[24,6],pose:(r,ff)=>{const s=ff-c.t0,u=kf(s,[[0,0],[k,1]]);r.hands=[[130-20*u,-215],[90+70*Math.sin(s*.4)*u,-205]];r.handProps=[hand(0,'grip',ROPE(u),0),hand(1,'fist')];r.torso+=10;r.head+=-8;}});
 const b=base(c.B,740,c.light,{s:1.1,anonymous:true,seed:5,eye:[-24,6],pose:(r,ff)=>{const s=ff-c.t0,u=kf(s,[[0,0],[k,1]]);r.hands=[[-250+10*u,-190],[-250-4*u,-150]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.torso+=-4;r.head+=10;}});
 return {actors:[a,b],hits:[],focus:[560,1130],key:k,pair:[330,740]};
};
