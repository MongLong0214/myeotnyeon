// the officer after the fall (q056): sitting on the road, bent over, both hands clutching the injured knee (faceless, no injury drawn)
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,Arm} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const t=c.tt,br=Math.sin(t*.2);
 const o=base(c.B==='clerk'?'cop':c.B,540,c.light,{s:.8,y:1411,anonymous:true,seed:4,eye:[0,6],pose:(r,ff)=>{r.torso+=26+2*br;r.head+=-16;r.hands=[[-140,-240+3*br],[-90,-230+3*br]];r.handProps=[hand(0,'grip'),hand(1,'grip')];}});
 const leg=(a:string)=><path d={a} fill="none" stroke="#1E3358" strokeWidth={96} strokeLinecap="round"/>;
 return {actors:[o],car:true,hits:[],focus:[540,1100],key:at(c,.5),
  front:<><SV><path d="M280 1300H900V1760H280Z" fill="#20242E" stroke="none"/></SV><SV>
   <g strokeLinejoin="round">{leg('M560 1300L430 1230L390 1400')}{leg('M590 1310L760 1370')}
   <ellipse cx={385} cy={1432} rx={80} ry={40} fill="#15151A" strokeWidth={8}/><ellipse cx={820} cy={1392} rx={80} ry={40} fill="#15151A" strokeWidth={8}/></g></SV></>};
};
