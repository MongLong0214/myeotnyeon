// exterior view of the drunk driver at speed: the sedan weaves (tilt, bob), wheels spin, speed streaks, the driver's head sways inside the window;
// the faceless enforcement officer stands at the roadside with a raised palm (stop signal) as the car blows past
import React from 'react';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,driverIn,officerAt} from '../CarKit';
import {at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const t=c.tt,tilt=2.2*Math.sin(t*.12),bob=5*Math.sin(t*.5),dx=40*Math.sin(t*.08)+40;
 const d=driverIn(c,dx,{sway:6,expr:'serious',look:20});
 const o=officerAt(c,295,(r,ff)=>{const s=ff-c.t0;r.torso+=-4;r.hands=[[-70,-200],[170,-560+8*Math.sin(s*.5)]];r.handProps=[hand(0,'fist'),hand(1,'open')];r.head+=2*Math.sin(s*.3);});
 return {actors:[d],car:true,hits:[],focus:[560,1250],key:at(c,.5),pair:[240,830],
  front:<><Sedan f={c.f} dx={dx} speed={.9} spin={c.f*30} bob={bob} tilt={tilt}/><Actor2 {...o}/></>};
};
