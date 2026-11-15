// the stopped sedan: the faceless officer leans in with his right arm through the driver's window, the driver grips the wheel and the car starts to shudder
import React from 'react';
import {kf} from '../../../Kit';
import {Sedan} from '../Sedan';
import {Actor2,driverIn,officerAt,reach} from '../CarKit';
import {at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const k=at(c,.45),sh=c.tt>k?Math.sin(c.tt*1.9)*5:0,t=c.tt;
 const d=driverIn(c,sh,{sway:2});
 const o=officerAt(c,430+sh,(r,ff)=>{const u=kf(ff-c.t0,[[0,.6],[10,1]]);reach(r,u);r.torso+=2*Math.sin((ff-c.t0)*.5);});
 return {actors:[d],car:true,hits:[],focus:[620,1250],key:k,pair:[430,790],
  front:<><Sedan f={c.f} dx={sh} speed={c.tt>k?.35:0} spin={c.tt>k?c.f*14:0} bob={c.tt>k?3*Math.sin(c.f*1.6):0}/><Actor2 {...o}/></>};
};
