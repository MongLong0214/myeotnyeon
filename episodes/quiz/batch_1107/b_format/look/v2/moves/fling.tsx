// q056 rebuild: the arm slips out of the window and the faceless officer is flung off the side of the moving car (medium shot): the car streaks away with ghost copies
// for motion blur, the officer flies back with arms thrown up, his cap spins off in an arc
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,officerAt} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';

export const move:ActionFn=(c)=>{
 const T=c.dur,t=c.tt,u=t/T,car=kf(t,[[0,0],[T*.3,130],[T*.58,430],[T,1500]]),fl=kf(t,[[T*.22,0],[T*.55,1]]);
 const ox=kf(t,[[0,520],[T*.3,560],[T,500]]),oy=kf(t,[[0,1440],[T*.45,1290],[T,1400]]);
 const o0=officerAt(c,ox,(r,ff)=>{const s=ff-c.t0,f1=kf(s,[[T*.22,0],[T*.55,1]]);const f2=kf(s,[[T*.55,0],[T,1]]);r.torso+=20-80*f1-60*f2;r.head+=10*f1;r.hip[0]+=-30*f1;r.hip[1]+=-40*f2;r.hands=[[130-240*f1,-405+280*f1],[200-300*f1,-385+300*f1]];r.handProps=[hand(0,'open'),hand(1,'open')];},oy);
 const o={...o0,s:1.0};
 const cx=kf(t,[[T*.2,ox+10],[T,ox-420]]),cy=kf(t,[[T*.2,760],[T*.5,430],[T,900]]);
 return {actors:[],car:true,hits:[[c.t0+Math.round(T*.25),10]],focus:[540,1100],key:at(c,.3),pair:[520,800],
  front:<><Sedan f={c.f} dx={car-80} speed={1} spin={c.f*40} sc={1}/><g opacity={.28}><Sedan f={c.f} dx={car-150} speed={0} spin={c.f*40}/></g><g opacity={.16}><Sedan f={c.f} dx={car-230} speed={0} spin={c.f*40}/></g><Sedan f={c.f} dx={car} speed={1} spin={c.f*40}/><Actor2 {...o}/>
  <SV><g transform={`translate(${cx} ${cy}) rotate(${kf(t,[[T*.2,0],[T,540]])})`}><ellipse rx={74} ry={34} fill="#1E3358" strokeWidth={8}/><rect x={-62} y={14} width={124} height={16} rx={6} fill="#111318" stroke="none"/><circle cy={-4} r={11} fill="#FFD84A" strokeWidth={4}/></g></SV></>};
};
