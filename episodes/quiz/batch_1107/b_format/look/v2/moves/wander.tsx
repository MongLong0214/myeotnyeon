// q055 (2026-11-15) salt-farm moves. The victims are drawn faceless (anonymous: no eyes, brows or mouth); violence is only suggested (impact flash, recoil), never an injury.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {ITEMS,base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
// a faceless worker, bent and swaying, wanders out of the salt farm alone
export const mk=(x:number):ActionFn=>(c)=>{
 const o=base(c.A,x,c.light,{s:1.0,y:1440,anonymous:true,seed:4,eye:[-8,6],walk:{x0:x,v:-1.0,from:c.t0-10,cycle:34,stance:.45,lift:8,arms:3},
  pose:(r,ff)=>{const s=ff-c.t0,sw=Math.sin(s*.11);r.torso+=8*sw+6;r.head+=-10+10*Math.sin(s*.07);r.hip[0]+=14*sw;r.hands=[[-88,-100+20*sw],[70,-140-20*sw]];r.handProps=[hand(0,'open'),hand(1,'open')];}});
 return {actors:[o],hits:[],focus:[xAt(o,c.f),1150],key:at(c,.5)};
};
export const move:ActionFn=mk(560);
