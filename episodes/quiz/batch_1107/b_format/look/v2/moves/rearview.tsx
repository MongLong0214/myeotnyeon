// rear view (q056): the sedan shrinks toward the horizon while the faceless officer lies sprawled on the road in the foreground
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,Arm} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const T=c.dur,t=c.tt,k=kf(t,[[0,1],[T,.2]]),gy=kf(t,[[0,1000],[T,780]]),sh=2*Math.sin(t*1.3);
 const o=base(c.B==='clerk'?'cop':c.B,460,c.light,{s:.85,y:1215,anonymous:true,seed:4,eye:[0,0],pose:(r)=>{r.torso+=84;r.head+=-10;r.hip[1]+=140;r.hip[0]+=-30;r.hands=[[-210,-120],[200,-90]];r.handProps=[hand(0,'open'),hand(1,'open')];}});
 return {actors:[],car:true,hits:[],focus:[540,1000],key:at(c,.5),
  front:<><SV><g transform={`translate(${540+sh} ${gy}) scale(${k})`}><ellipse cx={0} cy={10} rx={380} ry={26} fill="#000" opacity={.35} stroke="none"/>
   <path d="M-350 -40V-250Q-350 -300 -300 -310L-230 -520Q-210 -560 -160 -560H160Q210 -560 230 -520L300 -310Q350 -300 350 -250V-40Z" fill="#7F9DB8" strokeWidth={12}/><path d="M-190 -500H190L250 -330H-250Z" fill="#BFE3F2" opacity={.45} strokeWidth={8}/>
   <rect x={-330} y={-220} width={110} height={60} rx={14} fill="#D9382E" strokeWidth={8}/><rect x={220} y={-220} width={110} height={60} rx={14} fill="#D9382E" strokeWidth={8}/><rect x={-90} y={-130} width={180} height={64} rx={8} fill="#F2EEE0" strokeWidth={7}/><path d="M-350 -90H350" stroke="#5E7690" strokeWidth={8}/>
   <rect x={-320} y={-50} width={110} height={70} rx={18} fill="#1A1A1E" strokeWidth={8}/><rect x={210} y={-50} width={110} height={70} rx={18} fill="#1A1A1E" strokeWidth={8}/></g></SV><Actor2 {...o}/></>};
};
