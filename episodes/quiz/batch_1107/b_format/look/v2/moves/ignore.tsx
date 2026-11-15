// the faceless officer points at the ground ("get out") from the roadside while the driver stays in the stopped sedan, jaw set, eyes forward
import React from 'react';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,driverIn,officerAt} from '../CarKit';
import {at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const d=driverIn(c,40,{sway:1.5,expr:'serious',look:30});
 const o=officerAt(c,300,(r,ff)=>{const s=ff-c.t0,p=Math.max(0,Math.sin(s*.3));r.torso+=6;r.hands=[[-60,-200],[210+30*p,-300-80*p]];r.handProps=[hand(0,'fist'),hand(1,'point')];r.head+=3*Math.sin(s*.4);});
 return {actors:[d],car:true,hits:[],focus:[640,1250],key:at(c,.5),pair:[300,830],
  front:<><Sedan f={c.f} dx={40} speed={0}/><Actor2 {...o}/></>};
};
