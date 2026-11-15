// q055 (2026-11-15) salt-farm moves. The victims are drawn faceless (anonymous: no eyes, brows or mouth); violence is only suggested (impact flash, recoil), never an injury.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {ITEMS,base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
// a passer-by holds a phone to his ear and looks back at a faceless figure swaying down the farm track
export const move:ActionFn=(c)=>{
 const k=at(c,.3),a=base(c.A,330,c.light,{s:1.0,y:1470,expr:'concern',eye:[24,0],lookAt:()=>.6,pose:(r,ff)=>{const s=ff-c.t0,u=kf(s,[[0,0],[k,1]]);r.hands=[[-78+30*u,-118-420*u],[78,-118]];r.handProps=[hand(0,'grip',ITEMS.phone(.9),-80*u),hand(1,'relaxed')];r.head+=-4*u;}});
 const w=base(c.B,780,c.light,{s:.7,y:1330,anonymous:true,seed:6,eye:[0,4],walk:{x0:780,v:-1.4,from:c.t0-10,cycle:34,stance:.45,lift:6,arms:2},pose:(r,ff)=>{const sw=Math.sin((ff-c.t0)*.11);r.torso+=8*sw+5;r.head+=-8;r.hip[0]+=10*sw;r.hands=[[-88,-100],[70,-140]];}});
 return {actors:[w,a],hits:[],focus:[560,1100],key:k,pair:[300,780]};
};
