// q056 rebuild: road-level low angle, the faceless officer tumbles toward the camera (1-2 turns), dust cloud behind him, skid marks converge on the horizon
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,officerAt} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';

export const move:ActionFn=(c)=>{
 const T=c.dur,t=c.tt,u=t/T,s0=kf(t,[[0,.78],[T,.9]]),x=kf(t,[[0,590],[T,500]]),y0=kf(t,[[0,915],[T,950]]);
 const roll=Math.sin(t*.2)*42,spinT=kf(t,[[0,30],[T,-30]]);
 const o=base(c.B==='clerk'?'cop':c.B,x,c.light,{s:s0,y:y0+527*s0,anonymous:true,seed:4,eye:[0,0],pose:(r)=>{r.torso+=roll*.8+spinT*.6;r.head+=roll*.2;r.hip[1]+=40;r.hands=[[-210,-200+60*Math.sin(t*.4)],[210,-220-60*Math.sin(t*.4)]];r.handProps=[hand(0,'open'),hand(1,'open')];}});
 const lines=[-420,-250,-90,90,250,420].map((d,k)=><path key={k} d={`M${540+d*.05} 840L${540+d*2.4} 1920`} stroke="#15171C" strokeWidth={12} opacity={.5}/>);
 const dust=[0,1,2,3,4,5].map(k=><circle key={k} cx={x+(k-2.5)*70-(t*3)%40} cy={y0+527*s0-120-k*26} r={30+k*20+u*30} fill="#C9B898" opacity={.5-.06*k} stroke="none"/>);
 return {actors:[],car:true,hits:[],focus:[540,1100],key:at(c,.5),
  front:<><SV><path d="M-100 820H1180V2100H-100Z" fill="#2E3037" stroke="none"/><path d="M-100 820H1180" stroke="#6B717A" strokeWidth={10}/>{lines}</SV><SV>{dust}</SV><Actor2 {...o}/></>};
};
