// q056 rebuild: insert close-up, the officer's knee (navy trouser) slams into the asphalt: grit, a white impact flash and a shake; no face, no injury drawn
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,officerAt} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';

export const move:ActionFn=(c)=>{
 const T=c.dur,t=c.tt,k=T*.45,drop=kf(t,[[0,-420],[k,0],[k+5,14],[T,0]]),sh=t>k&&t<k+14?Math.sin(t*3)*9*(1-(t-k)/14):0;
 const fl=t>k&&t<k+4?1:0;
 const grit=[0,1,2,3,4,5,6,7].map(i=><circle key={i} cx={540+(i-3.5)*70+(t>k?(i-3.5)*(t-k)*7:0)} cy={1250-(t>k?Math.sin(Math.min(1,(t-k)/14)*Math.PI)*(80+i*14):0)} r={9+i%3*5} fill="#8A8E98" stroke="none" opacity={t>k?1:0}/>);
 return {actors:[],car:true,hits:[[c.t0+Math.round(k),26]],focus:[540,1100],key:Math.round(k),
  front:<SV><g transform={`translate(${sh} ${sh*.6})`}><path d="M-100 1200H1180V2100H-100Z" fill="#33353C" stroke="none"/><path d="M-100 1200H1180" stroke="#6B717A" strokeWidth={12}/>{[0,1,2,3,4].map(i=><path key={i} d={`M${-60+i*260} ${1300+i*60}h140`} stroke="#23252B" strokeWidth={8}/>)}
   <g transform={`translate(0 ${drop})`}><path d="M300 -200L560 930Q570 1040 700 1040Q820 1040 800 920L760 -200Z" fill="#1E3358" strokeWidth={10}/><ellipse cx={680} cy={1120} rx={150} ry={95} fill="#2F4A7A" strokeWidth={10}/><path d="M560 1010Q690 1060 810 1010" fill="none" stroke="#111318" strokeWidth={8}/></g>
   {grit}{fl?<g><circle cx={680} cy={1220} r={190} fill="#FFFFFF" opacity={.85} stroke="none"/>{[0,45,90,135,180,225,270,315].map(a=><path key={a} d={`M680 1220L${680+300*Math.cos(a*Math.PI/180)} ${1220+240*Math.sin(a*Math.PI/180)}`} stroke="#FFFFFF" strokeWidth={14}/>)}</g>:null}</g></SV>};
};
