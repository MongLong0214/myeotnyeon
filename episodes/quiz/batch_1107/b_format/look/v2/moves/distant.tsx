// distant wide shot (q056, establishing): the small sedan pulls away along the long road and the small officer is carried along beside it, arm in the window
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,Arm} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const T=c.dur,t=c.tt,k=.42,ox=34+kf(t,[[0,0],[T*.4,90],[T,520]]),oy=604,spin=c.f*30;
 const car=<Sedan f={c.f} sc={k} ox={ox} oy={oy} speed={.8} spin={spin} bob={2*Math.sin(c.f*.8)}/>;
 const dd=base(c.A,ox+790*k,c.light,{s:.27,y:1169,expr:'angry',eye:[26,0],pose:(r)=>{r.hands=[[-120,-300],[-40,-290]];r.handProps=[hand(0,'fist'),hand(1,'fist')];}});
 const off=base(c.B==='clerk'?'cop':c.B,ox+430*k,c.light,{s:.42,y:1236,anonymous:true,seed:4,eye:[24,0],walk:{x0:ox+430*k,v:0,from:c.t0-10,cycle:10,stance:.6,lift:30,arms:8},pose:(r)=>{r.torso+=18;r.head+=-8;r.hands=[[230,-405],[300,-385]];r.handProps=[hand(0,'open'),hand(1,'open')];}});
 return {actors:[dd],car:true,hits:[],focus:[540,1100],key:at(c,.5),front:<>{car}<Actor2 {...off}/></>};
};
