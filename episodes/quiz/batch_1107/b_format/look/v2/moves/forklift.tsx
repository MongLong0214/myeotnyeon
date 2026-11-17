// en006 (2026-11-17): the thief drives a forklift, slides the forks under an ATM, lifts it and tips it over; dust, shake. The rig is drawn at 1.3x so the driver reads big; nobody else in frame.
import React from 'react';
import {kf} from '../../../Kit';
import {base,at,type ActionFn} from '../Kit3';
import {Atm,Fork,GROUND,SV} from './forkrig';
const clamp=(v:number)=>Math.max(0,Math.min(1,v));
export const R=1.3;
export const move:ActionFn=(c)=>{
 const t=c.tt,k=at(c,.38),lift=at(c,.52),tip=at(c,.7),ax=600;
 const fx=kf(t,[[0,215],[k,260]]),fy=kf(t,[[0,40],[k,40],[lift,125]]);
 const drv=base(c.A,R*(fx-30),c.light,{s:.72*R,y:GROUND-110*R,expr:'serious',eye:[26,0]});
 const lean=clamp((t-lift)/Math.max(1,tip-lift)),fall=clamp((t-tip)/12),ease=fall*fall;
 const rise=kf(t,[[k,0],[lift,85]]);
 const ang=lean*-4+ease*84;
 const dust=t>=tip+10?clamp((t-tip-10)/22):0;
 return {actors:[drv],hits:[[c.t0+tip+11,26]],focus:[700,1180],key:tip,impact:tip+11,
  front:<SV><g transform={`translate(0 ${GROUND}) scale(${R}) translate(0 ${-GROUND})`}>
   <g transform={`translate(${ax} ${GROUND-rise}) rotate(${ang} 115 ${rise})`}><Atm/></g>
   <Fork fx={fx} fy={fy} spin={fx*.05}/>
   {dust>0&&[0,1,2,3,4].map(i=><circle key={i} cx={ax+120+i*50-dust*10} cy={GROUND-10-dust*40*(1+(i%2)*.4)} r={20+dust*36+i*5} fill="#CFC7B8" stroke="none" opacity={(1-dust)*.7}/>)}
  </g></SV>};
};
