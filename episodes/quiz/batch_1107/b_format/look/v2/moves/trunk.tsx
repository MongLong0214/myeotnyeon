// q055 (2026-11-15) salt-farm moves. The victims are drawn faceless (anonymous: no eyes, brows or mouth); violence is only suggested (impact flash, recoil), never an injury.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {ITEMS,base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
// the owner's man shoves a faceless worker toward a car; the trunk lid slams shut and the car body shakes
export const move:ActionFn=(c)=>{
 const k=at(c,.55),shut=kf(c.tt,[[k,0],[k+5,1]]),inside=c.tt>=k-4;
 const w=base(c.B,560,c.light,{s:1.05,anonymous:true,seed:5,eye:[24,0],pose:(r,ff)=>{const s=ff-c.t0,u=kf(s,[[0,0],[k-6,1]]);r.torso+=16*u;r.head+=-12*u;r.hands=[[-70,-250],[40,-250]];r.hip[0]+=40*u;}});
 const a=base(c.A,250,c.light,{s:1.05,expr:'angry',eye:[24,0],pose:(r,ff)=>{const s=ff-c.t0,u=kf(s,[[0,0],[k-6,1]]);r.hands=[[80+130*u,-300],[120+120*u,-280]];r.handProps=[hand(0,'open'),hand(1,'open')];r.torso+=10*u;r.hip[0]+=26*u;}});
 const shake=c.tt>=k+5&&c.tt<k+20?Math.sin(c.tt*2.2)*5*(1-(c.tt-k-5)/15):0;
 const lid=-70*(1-shut);
 return {actors:inside?[a]:[a,w],hits:[[c.t0+k+5,24]],focus:[760,1200],key:k,pair:[260,760],
  front:<SV><g transform={`translate(${shake} 0)`}><path d="M520 1260H1180V1700H520Z" fill="#ECEAE4" strokeWidth={10}/><path d="M560 1290H1150V1400H560Z" fill="#9FCFEA" opacity={.2} strokeWidth={6}/><circle cx={700} cy={1700} r={92} fill="#1A1A1E" strokeWidth={10}/><circle cx={700} cy={1700} r={34} fill="#9AA0A8" strokeWidth={6}/><g transform={`rotate(${lid} 520 1260)`}><path d="M520 1260H1180V1330H520Z" fill="#DCD9D0" strokeWidth={10}/></g>{!inside&&<path d="M530 1340H1170V1690H530Z" fill="#15151A" strokeWidth={6}/>}</g>{c.tt>=k+5&&c.tt<k+16&&<text x={420} y={1180} fontSize={120} fontFamily="Quiet Sans" fontWeight={800} fill="#FFFFFF" stroke={INK} strokeWidth={14} paintOrder="stroke">쾅</text>}</SV>};
};
