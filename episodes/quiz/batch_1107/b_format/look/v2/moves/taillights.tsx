// q056 rebuild: wide shot, the officer is hunched low in the foreground (legs below the frame edge, no mask shapes), hands gripping the thigh and rocking; the car's red taillights shrink toward the horizon until the car is gone
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,officerAt} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';

export const move:ActionFn=(c)=>{
 const T=c.dur,t=c.tt,k=kf(t,[[0,.72],[T*.9,.1]]),gy=kf(t,[[0,1000],[T,800]]),rock=Math.sin(t*.22),dim=kf(t,[[T*.75,1],[T,0]]);
 const o=base(c.B==='clerk'?'cop':c.B,430,c.light,{s:.8,y:2060,anonymous:true,seed:4,eye:[0,6],pose:(r)=>{r.torso+=26+7*rock;r.head+=-16+4*rock;r.hands=[[-100,-300],[-40,-290]];r.handProps=[hand(0,'grip'),hand(1,'grip')];}});
 const car=<g transform={`translate(${600} ${gy}) scale(${k})`} opacity={dim}><path d="M-300 -30V-220Q-300 -260 -260 -270L-200 -430Q-180 -470 -140 -470H140Q180 -470 200 -430L260 -270Q300 -260 300 -220V-30Z" fill="#7F9DB8" strokeWidth={12}/><path d="M-170 -420H170L225 -280H-225Z" fill="#BFE3F2" opacity={.45} strokeWidth={8}/><rect x={-290} y={-200} width={110} height={56} rx={14} fill="#FF3B30" strokeWidth={8}/><rect x={180} y={-200} width={110} height={56} rx={14} fill="#FF3B30" strokeWidth={8}/><rect x={-310} y={-220} width={150} height={96} rx={30} fill="#FF3B30" opacity={.22} stroke="none"/><rect x={160} y={-220} width={150} height={96} rx={30} fill="#FF3B30" opacity={.22} stroke="none"/><rect x={-80} y={-110} width={160} height={54} rx={8} fill="#F2EEE0" strokeWidth={6}/></g>;
 return {actors:[],car:true,hits:[],focus:[540,1050],key:at(c,.5),
  front:<><SV>{car}</SV><Actor2 {...o}/></>};
};
