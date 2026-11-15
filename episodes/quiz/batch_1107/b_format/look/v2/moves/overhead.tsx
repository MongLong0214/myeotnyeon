// overhead view (q056, establishing): the faceless officer tumbles across the asphalt seen from above while the car's roof leaves the top of the frame
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,Arm} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const T=c.dur,t=c.tt,ang=kf(t,[[0,10],[T,560]]),x=kf(t,[[0,420],[T*.5,560],[T,700]]),y=kf(t,[[0,900],[T,1080]]),car=kf(t,[[0,420],[T,-760]]);
 const dash=[0,1,2,3,4,5].map(k=><rect key={k} x={520} y={((k*360-c.f*40)%2160+2160)%2160-200} width={40} height={190} fill="#E8E2C0" stroke="none"/>);
 return {actors:[],car:true,hits:[],focus:[540,1000],key:at(c,.5),
  front:<><SV><path d="M-100 -100H1180V2100H-100Z" fill="#3A3C42" stroke="none"/>{dash}<path d="M-100 300H1180M-100 1700H1180" stroke="#6B717A" strokeWidth={10} opacity={.5}/></SV>
  <SV><g transform={`translate(0 ${car})`}><rect x={380} y={0} width={320} height={520} rx={60} fill="#7F9DB8" strokeWidth={10}/><rect x={410} y={90} width={260} height={110} rx={20} fill="#BFE3F2" opacity={.6} strokeWidth={6}/><rect x={410} y={330} width={260} height={110} rx={20} fill="#BFE3F2" opacity={.6} strokeWidth={6}/><rect x={400} y={500} width={70} height={26} rx={8} fill="#D9382E" strokeWidth={5}/><rect x={610} y={500} width={70} height={26} rx={8} fill="#D9382E" strokeWidth={5}/></g>
   <ellipse cx={x} cy={y+90} rx={200} ry={60} fill="#000" opacity={.25} stroke="none"/>
   <g transform={`translate(${x} ${y}) rotate(${ang})`}><rect x={-30} y={50} width={52} height={150} rx={20} fill="#1E3358" strokeWidth={8} transform="rotate(8 0 60)"/><rect x={20} y={50} width={52} height={150} rx={20} fill="#1E3358" strokeWidth={8} transform="rotate(-10 40 60)"/>
    <ellipse cx={0} cy={0} rx={150} ry={60} fill="#2F4A7A" strokeWidth={9}/><ellipse cx={-190} cy={-10} rx={90} ry={32} fill="#2F4A7A" strokeWidth={9} transform="rotate(-25 -190 -10)"/><ellipse cx={190} cy={-30} rx={90} ry={32} fill="#2F4A7A" strokeWidth={9} transform="rotate(30 190 -30)"/>
    <circle cx={0} cy={-4} r={62} fill="#1E3358" strokeWidth={9}/><path d="M-30 -44Q0 -78 30 -44" fill="#FFD84A" stroke="none"/></g></SV></>};
};
