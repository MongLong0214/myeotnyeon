// q055 (2026-11-15) salt-farm moves. The victims are drawn faceless (anonymous: no eyes, brows or mouth); violence is only suggested (impact flash, recoil), never an injury.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {ITEMS,base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
// a faceless worker cowers, both forearms raised over the head (reaction only; nothing is shown being hurt)
export const mk=(x:number):ActionFn=>(c)=>{
 const k=at(c,.25),o=base(c.A,x,c.light,{s:1.0,y:1500,anonymous:true,seed:3,eye:[0,4],pose:(r,ff)=>{const s=ff-c.t0,u=kf(s,[[0,0],[k,1]]),tr=Math.sin(s*.7)*3*u;r.hands=[[-60+10*u+tr,-110-420*u],[60-10*u-tr,-110-420*u]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.torso+=-10*u;r.head+=-14*u;r.hip[1]+=12*u;}});
 return {actors:[o],hits:[],focus:[540,1050],key:k};
};
export const move:ActionFn=mk(540);
