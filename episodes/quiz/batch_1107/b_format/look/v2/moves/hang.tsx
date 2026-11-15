// q055 (2026-11-15) salt-farm moves. The victims are drawn faceless (anonymous: no eyes, brows or mouth); violence is only suggested (impact flash, recoil), never an injury.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {ITEMS,base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
// a faceless worker hangs by the wrists from a roof beam (clothesline), feet off the floor; the owner's man stands by, arms crossed
export const move:ActionFn=(c)=>{
 const k=at(c,.35),lift=kf(c.tt,[[0,.4],[k,1]]),sw=Math.sin(c.tt*.09)*6,y=1560-150*lift;
 const w=base(c.B,540,c.light,{s:1.0,y,anonymous:true,seed:5,eye:[0,0],pose:(r)=>{r.hands=[[-26,-560],[26,-560]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.torso+=-4+sw*.3;r.head+=-14;}});
  const topY=y-(560+40)*1.0;
 return {actors:[w],hits:[],focus:[540,1000],key:k,
  front:<SV><path d="M-100 140H1180V210H-100Z" fill="#6A4C34" strokeWidth={9}/><path d={`M${540+sw*.6} 210L${540} ${topY}`} stroke="#E8DFC0" strokeWidth={14}/><path d={`M${540+sw*.6} 210L${540} ${topY}`} stroke="#8A7A5A" strokeWidth={4} strokeDasharray="10 10"/></SV>};
};
