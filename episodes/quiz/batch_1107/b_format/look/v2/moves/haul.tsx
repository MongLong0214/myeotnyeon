// q055 (2026-11-15) salt-farm moves. The victims are drawn faceless (anonymous: no eyes, brows or mouth); violence is only suggested (impact flash, recoil), never an injury.
import React from 'react';
import {kf} from '../../../Kit';
import {hand} from '../../BActing';
import {POSE,xAt} from '../Actor2';
import {base,at,type ActionFn} from '../Kit3';
const SACK=<g stroke="#2A2218" strokeWidth={7}><path d="M-90 -40Q-110 -140 -60 -190H80Q130 -140 100 -40Q10 -10 -90 -40Z" fill="#E9E4D6"/><path d="M-50 -190Q10 -230 70 -190" fill="none"/></g>;
// a faceless worker carries a heavy sack of salt across the pans (bent under the load)
export const move:ActionFn=(c)=>{
 const o=base(c.A,780,c.light,{s:1.0,y:1480,anonymous:true,seed:2,eye:[-10,6],walk:{x0:780,v:-2.6,from:c.t0-10,cycle:26,stance:.5,lift:12,arms:4},
  pose:(r,ff)=>{const s=ff-c.t0;r.torso+=11+2*Math.sin(s*.24);r.head+=-8;r.hip[1]+=6;r.hands=[[-30,-420],[60,-390]];r.handProps=[hand(0,'grip',SACK,0),hand(1,'grip')];}});
 return {actors:[o],hits:[],focus:[xAt(o,c.f),1150],key:at(c,.5)};
};
