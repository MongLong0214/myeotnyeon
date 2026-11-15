// q056 rebuild: close-up of the officer's pained face and hand on the knee (slow push-in from the camera); a cartoon face like every other character, nothing graphic
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,officerAt} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';

export const move:ActionFn=(c)=>{
 const t=c.tt,br=Math.sin(t*.18);
 const o=base(c.B==='clerk'?'cop':c.B,540,c.light,{s:1.1,y:1350,expr:'pain',eye:[0,10],seed:4,pose:(r)=>{r.torso+=18+3*br;r.head+=-10+3*br;r.hands=[[-70,-90],[110,-110]];r.handProps=[hand(0,'grip'),hand(1,'relaxed')];}});
 const sw=[0,1,2].map(k=>{const u=((t*.03+k*.33)%1);return <path key={k} d={`M${300+k*230} ${620+u*180}q-12 22 0 34q12 -12 0 -34`} fill="#BFE3F2" strokeWidth={5} opacity={1-u}/>;});
 return {actors:[o],car:true,hits:[],focus:[540,900],key:at(c,.5),
  front:<SV>{sw}<path d="M360 1120Q520 1180 700 1110L740 1330H320Z" fill="#1E3358" strokeWidth={9}/></SV>};
};
