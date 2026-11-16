// q056 rebuild 2: the SAME faceless officer (cap over the eyes, no face) in a close-up: hunched over the bent leg, both hands clutching the knee, rocking, sweat drops fly off.
// The leg is drawn as a leg (thigh, seam stripe, knee, shin, shoe). Pain is shown by the body only; slow push-in from the camera.
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Actor2,SV} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const t=c.tt,br=Math.sin(t*.2),rk=br*10;
 const o=base(c.B==='clerk'?'cop':c.B,620+rk,c.light,{s:1.05,y:1350,anonymous:true,seed:4,eye:[0,10],pose:(r)=>{r.torso+=34+6*br;r.head+=-22+4*br;r.hands=[[-120,-60],[-70,-70]];r.handProps=[hand(0,'relaxed'),hand(1,'relaxed')];r.hip[0]+=rk*.5;}});
 const sw=[0,1,2,3].map(k=>{const u=((t*.035+k*.25)%1);return <path key={k} d={`M${330+k*150+u*40} ${700+u*170}q-12 22 0 34q12 -12 0 -34`} fill="#BFE3F2" strokeWidth={5} opacity={1-u}/>;});
 return {actors:[o],car:true,hits:[],focus:[540,950],key:at(c,.5),
  front:<><SV>{sw}
   <path d="M720 1060L520 1060Q470 1060 440 1120L360 1330" fill="none" stroke="#1E3358" strokeWidth={170} strokeLinecap="round"/><path d="M700 1040L510 1040Q470 1040 445 1100L375 1290" fill="none" stroke="#2F4A7A" strokeWidth={20} transform="translate(0 -30)"/>
   <circle cx={440} cy={1130} r={96} fill="#2F4A7A" strokeWidth={10}/><path d="M370 1090Q440 1040 510 1090" fill="none" stroke="#6F8DC0" strokeWidth={10}/>
   <path d="M310 1315H430V1430H320Q290 1430 290 1370Q290 1315 310 1315Z" fill="#15151A" strokeWidth={9}/>
   <g transform={`translate(${rk} 0)`}><ellipse cx={450} cy={1110} rx={86} ry={60} fill="#E8B996" strokeWidth={9} transform="rotate(-18 450 1110)"/>{[-40,-14,12,38].map(x=><path key={x} d={`M${420+x} 1070Q${430+x} 1120 ${415+x} 1160`} fill="none" stroke={INK} strokeWidth={7}/>)}<ellipse cx={520} cy={1085} rx={74} ry={52} fill="#E8B996" strokeWidth={9} transform="rotate(10 520 1085)"/></g>
  </SV></>};
};
