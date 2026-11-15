// q055 (2026-11-15) salt-farm moves. The victims are drawn faceless (anonymous: no eyes, brows or mouth); violence is only suggested (impact flash, recoil), never an injury.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {ITEMS,base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
// the owner's man closes a car trunk on a faceless worker who sits inside: lid up with his head and shoulders above the rim, then the lid comes down and he sinks out of sight
export const move:ActionFn=(c)=>{
 const k=at(c,.5),shut=kf(c.tt,[[k,0],[k+7,1]]),sink=0,inside=c.tt>=k+4;
 const w=base(c.B,830,c.light,{s:.95,y:1430+300*sink,anonymous:true,seed:5,eye:[-10,4],pose:(r)=>{r.hands=[[-70,-200],[70,-200]];r.torso+=-6;r.head+=-8;}});
 const a=base(c.A,250,c.light,{s:1.0,y:1430,expr:'angry',eye:[24,0],pose:(r,ff)=>{const s=ff-c.t0,u=kf(s,[[0,0],[k-4,1]]),d=kf(s,[[k-4,0],[k+7,1]]);r.hands=[[100+220*u,-250-250*u+260*d],[130+200*u,-230-250*u+250*d]];r.handProps=[hand(0,'open'),hand(1,'open')];r.torso+=8*u+4*d;r.hip[0]+=24*u;}});
 const shake=c.tt>=k+7&&c.tt<k+20?Math.sin(c.tt*2.2)*4*(1-(c.tt-k-7)/13):0,lid=-78*(1-shut);
 return {actors:[a,w],hits:[[c.t0+k+7,22]],focus:[640,1150],key:k,pair:[250,830],
  front:<SV><g transform={`translate(${shake} 0)`}><path d="M470 1330H1180V1720H470Z" fill="#D8D6CE" strokeWidth={10}/><path d="M470 1330H1180" strokeWidth={12}/><path d="M500 1350H1150V1380H500Z" fill="#15151A" strokeWidth={5}/><path d="M470 1560H530V1620H470Z" fill="#D9382E" strokeWidth={6}/><circle cx={640} cy={1730} r={90} fill="#1A1A1E" strokeWidth={10}/><circle cx={640} cy={1730} r={34} fill="#9AA0A8" strokeWidth={6}/><g transform={`rotate(${lid} 480 1330)`}><path d="M480 1330H1170V1262H480Z" fill="#C9C7BE" strokeWidth={10}/></g></g>{c.tt>=k+7&&c.tt<k+17&&<text x={420} y={1180} fontSize={120} fontFamily="Quiet Sans" fontWeight={800} fill="#FFFFFF" stroke={INK} strokeWidth={14} paintOrder="stroke">쾅</text>}</SV>};
};
