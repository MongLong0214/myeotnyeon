// q056 rebuild 2: side-view insert, the bent leg of the officer comes down and the KNEE strikes the asphalt: thigh with a seam stripe, a round kneecap, the shin lying back
// along the road to a black shoe, textured asphalt (gravel, crack, lane dash), grit thrown up, a white impact flash and a shake. No face, no injury drawn.
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Actor2,SV} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const T=c.dur,t=c.tt,k=T*.4,drop=kf(t,[[0,-330],[k,0],[k+4,18],[k+10,0],[T,0]]),sh=t>k&&t<k+14?Math.sin(t*3)*9*(1-(t-k)/14):0;
 const fl=t>k&&t<k+5;
 const grit=[0,1,2,3,4,5,6,7,8].map(i=><circle key={i} cx={640+(i-4)*60+(t>k?(i-4)*(t-k)*8:0)} cy={1255-(t>k?Math.sin(Math.min(1,(t-k)/16)*Math.PI)*(70+i*16):0)} r={8+i%3*5} fill="#9AA0AA" stroke="none" opacity={t>k?1:0}/>);
 const tex=[...Array(14)].map((_,i)=><circle key={i} cx={(i*173)%1080} cy={1330+((i*91)%360)} r={5+(i%3)*3} fill="#4A4D56" stroke="none"/>);
 return {actors:[],car:true,hits:[[c.t0+Math.round(k),26]],focus:[640,1150],key:Math.round(k),
  front:<SV><g transform={`translate(${sh} ${sh*.6})`}>
   <path d="M-100 1270H1180V2100H-100Z" fill="#3A3C44" stroke="none"/><path d="M-100 1270H1180" stroke="#7A808C" strokeWidth={14}/>{tex}<path d="M120 1500L420 1560L520 1700" fill="none" stroke="#23252B" strokeWidth={8}/><path d="M600 1620h260" stroke="#E8E2C0" strokeWidth={22}/>
   <g transform={`translate(0 ${drop})`}>
    <path d="M560 200L610 1085" fill="none" stroke="#1E3358" strokeWidth={200} strokeLinecap="round"/><path d="M560 200L610 1085" fill="none" stroke="#2F4A7A" strokeWidth={26} transform="translate(-60 0)"/>
    <path d="M620 1180L130 1190" fill="none" stroke="#1E3358" strokeWidth={150} strokeLinecap="round"/><path d="M620 1150L150 1160" fill="none" stroke="#2F4A7A" strokeWidth={20}/>
    <circle cx={640} cy={1170} r={108} fill="#2F4A7A" strokeWidth={10}/><path d="M572 1130Q640 1085 708 1130" fill="none" stroke="#6F8DC0" strokeWidth={10}/>
    <path d="M60 1115H190V1235H70Q40 1235 40 1170Q40 1115 60 1115Z" fill="#15151A" strokeWidth={9}/><path d="M60 1235H220" stroke="#6B717A" strokeWidth={9}/>
   </g>
   {grit}{fl?<g><circle cx={640} cy={1255} r={210} fill="#FFFFFF" opacity={.88} stroke="none"/>{[0,40,80,120,160,200,240,280,320].map(a=><path key={a} d={`M640 1255L${640+330*Math.cos(a*Math.PI/180)} ${1255+250*Math.sin(a*Math.PI/180)}`} stroke="#FFFFFF" strokeWidth={14}/>)}</g>:null}
  </g></SV>};
};
