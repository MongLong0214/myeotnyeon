// en006 (2026-11-17): the forklift carries an ATM on its forks, sets it into the bed of a pickup and backs away. Nobody else in frame.
import React from 'react';
import {kf} from '../../../Kit';
import {base,at,type ActionFn} from '../Kit3';
import {Atm,Fork,GROUND,SV} from './forkrig';
export const move:ActionFn=(c)=>{
 const t=c.tt,a=at(c,.42),b=at(c,.62),d=at(c,.92),bedY=GROUND-150;
 const fx=kf(t,[[0,60],[a,330],[b,330],[d,40]]),fy=kf(t,[[0,150],[a,150],[b,300],[d,300]]);
 const drv=base(c.A,fx-30,c.light,{s:.72,y:GROUND-110,expr:'serious',eye:[26,0]});
 const placed=t>=b?1:0,bounce=t>=b&&t<b+8?-6*Math.sin((t-b)*.8):0;
 const ax=placed?800:fx+310,ay=placed?bedY:GROUND-fy+24;
 return {actors:[drv],hits:[[c.t0+b,16]],focus:[620,1200],key:b,impact:b,
  front:<SV>
   <g><path d={`M610 ${bedY}H1130V${bedY+90}H610Z`} fill="#4F6F94" strokeWidth={9}/><path d={`M610 ${bedY}V${bedY-70}M1130 ${bedY}V${bedY-70}`} strokeWidth={10}/><path d={`M1130 ${bedY-70}H1210V${GROUND-40}H1130Z`} fill="#4F6F94" strokeWidth={9}/>{[740,1000].map(x=><g key={x} transform={`translate(${x} ${GROUND-50})`}><circle r={64} fill="#16181C" strokeWidth={8}/><circle r={28} fill="#9AA0A8" strokeWidth={5}/></g>)}</g>
   <g transform={`translate(${ax} ${ay+bounce})`}><Atm w={200} h={300}/></g>
   <Fork fx={fx} fy={fy} spin={fx*.05}/>
  </SV>};
};
