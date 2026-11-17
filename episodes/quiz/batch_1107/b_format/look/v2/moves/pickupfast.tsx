// en006 (2026-11-17): side view of the stolen pickup speeding along the road with the ATM strapped in the bed: wheels spin, body bobs, speed streaks and dust trail. The driver is a silhouette in the cab window.
import React from 'react';
import {kf} from '../../../Kit';
import {at,type ActionFn} from '../Kit3';
import {Atm,GROUND,SV} from './forkrig';
export const move:ActionFn=(c)=>{
 const t=c.tt,bob=5*Math.sin(t*.5),sw=2*Math.sin(t*.23),dx=kf(t,[[0,-40],[at(c,.9),60]]),spin=t*.7;
 return {actors:[],car:true,hits:[],focus:[560,1200],key:at(c,.5),
  front:<SV>
   {[0,1,2,3,4,5].map(i=><path key={i} d={`M${-200+((i*230-t*60)%1500+1500)%1500-300} ${1190+i*50}h${240+40*(i%2)}`} stroke={i%2?'#FFFFFF':'#E8E2C0'} strokeWidth={8} opacity={.6}/>)}
   <g transform={`translate(${dx} ${bob})`}>
    {[0,1,2,3].map(i=><circle key={i} cx={90-i*70} cy={1450-i*26+((t*3+i*9)%22)} r={18+i*12} fill="#CFC7B8" stroke="none" opacity={.5-.1*i}/>)}
    <path d="M150 1300H620V1420H150Z" fill="#4F6F94" strokeWidth={9}/><path d="M150 1300V1230M620 1300V1230" strokeWidth={10}/><path d="M620 1420V1300L690 1300L720 1210Q790 1190 880 1210L930 1300Q990 1310 990 1380V1420Z" fill="#4F6F94" strokeWidth={9}/>
    <path d="M740 1228L770 1290H930L890 1228Z" fill="#9FC8E0" strokeWidth={7}/><g fill="#0A0A0E" stroke="none"><circle cx={815} cy={1262} r={20}/><path d="M795 1275H835L845 1292H785Z"/></g>
    <g transform={`translate(400 1300) rotate(${-4+sw})`}><Atm w={190} h={270}/></g>
    <path d="M280 1280L520 1232" stroke="#2A2E36" strokeWidth={9}/>
    {[270,830].map(x=><g key={x} transform={`translate(${x} 1420) rotate(${spin*57})`}><circle r={78} fill="#16181C" strokeWidth={9}/><circle r={30} fill="#9AA0A8" strokeWidth={5}/><path d="M0 0l50 0M0 0l-50 0M0 0l0 50M0 0l0 -50" stroke="#6A6E74" strokeWidth={6}/></g>)}
   </g>
  </SV>};
};
