// low angle from the road (q056): the sedan looms with a huge spinning wheel, speed streaks tear past, dust at the tyre, the driver small in the window above
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Sedan} from '../Sedan';
import {Actor2,SV,Arm} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const t=c.tt,spin=c.f*34,bob=4*Math.sin(t*.6);
 const d=base(c.A,780,c.light,{s:.5,y:839,expr:'angry',eye:[26,0],pose:(r,ff)=>{r.hands=[[-120,-260],[-40,-250]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.head+=3*Math.sin((ff-c.t0)*.3);}});
 const st=[0,1,2,3,4,5,6].map(k=><path key={k} d={`M${1100-((c.f*(70+k*14)+k*150)%1500)} ${760+k*110}h${220+k*20}`} stroke="#FFFFFF" strokeWidth={9} opacity={.55} strokeLinecap="round"/>);
 const dust=[0,1,2,3].map(k=><circle key={k} cx={120-((c.f*30+k*90)%380)+300} cy={1700-k*14} r={40+k*14} fill="#C9B898" opacity={.5-.1*k} stroke="none"/>);
 return {actors:[d],car:true,hits:[],focus:[540,1000],key:at(c,.5),
  front:<><SV><g transform={`translate(0 ${bob})`}><path d="M-80 300H1160V1220H-80Z M500 420H1010V730H500Z" fill="#7F9DB8" fillRule="evenodd" strokeWidth={12}/><path d="M500 420H1010V730H500Z" fill="#BFE3F2" opacity={.18} strokeWidth={8}/><path d="M-80 1150H1160V1260H-80Z" fill="#5E7690" strokeWidth={10}/><path d="M640 740V1150" strokeWidth={8}/><rect x={700} y={800} width={110} height={26} rx={10} fill="#D8D6CE" strokeWidth={6}/>
   <circle cx={330} cy={1330} r={350} fill="#2A2A30" strokeWidth={10}/><circle cx={330} cy={1330} r={300} fill="#1A1A1E" strokeWidth={8}/><g transform={`rotate(${spin} 330 1330)`}><circle cx={330} cy={1330} r={190} fill="#9AA0A8" strokeWidth={8}/>{[0,45,90,135,180,225,270,315].map(a=><path key={a} d={`M330 1330L${330+170*Math.cos(a*Math.PI/180)} ${1330+170*Math.sin(a*Math.PI/180)}`} stroke="#6B717A" strokeWidth={22}/>)}<circle cx={330} cy={1330} r={52} fill="#5E656E" strokeWidth={8}/></g></g></SV><SV>{st}{dust}</SV></>};
};
