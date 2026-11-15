// the driver seen from inside the cabin at speed (windscreen view): big driver behind the dashboard and wheel rim, A-pillars and mirror frame the shot,
// the road scrolls past the glass, speed streaks, the whole cabin shakes and the head sways (drunk)
import React from 'react';
import {kf,INK} from '../../../Kit';
import {hand} from '../../BActing';
import {Actor2,SV} from '../CarKit';
import {base,at,type ActionFn} from '../Kit3';
export const move:ActionFn=(c)=>{
 const t=c.tt,shx=3*Math.sin(t*.9),shy=4*Math.sin(t*.7+1),sway=Math.sin(t*.16);
 const d=base(c.A,540+shx,c.light,{s:1.0,y:1400+shy,expr:'serious',eye:[14,0],seed:3,
  pose:(r,ff)=>{const s=ff-c.t0;r.hands=[[-150,-250],[150,-250]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.head+=9*Math.sin(s*.16);r.torso+=5*Math.sin(s*.16+.8);}});
 const streak=[0,1,2,3,4,5].map(k=><path key={k} d={`M${540-((c.f*(60+k*9)+k*97)%520)*(k%2?1:-1)} ${300+k*90}h${(k%2?1:-1)*(120+k*14)}`} stroke="#FFFFFF" strokeWidth={7} opacity={.4} strokeLinecap="round"/>);
 const dash=<SV><g transform={`translate(${shx} ${shy})`}>
  <path d="M-60 -100H150L190 1280L-60 1280Z" fill="#23262C" strokeWidth={8}/><path d="M1230 -100H930L890 1280L1230 1280Z" fill="#23262C" strokeWidth={8}/>
  <path d="M150 -100H930V60H150Z" fill="#1B1D22" strokeWidth={8}/><rect x={470} y={70} width={140} height={60} rx={14} fill="#9FCFEA" opacity={.7} strokeWidth={6}/>
  <path d="M-60 1290Q540 1210 1140 1290V2100H-60Z" fill="#2A2D34" strokeWidth={8}/>
  <ellipse cx={540} cy={1400} rx={300} ry={72} fill="none" stroke="#111318" strokeWidth={34}/><ellipse cx={540} cy={1400} rx={300} ry={72} fill="none" stroke="#3A3F48" strokeWidth={14}/>
  <path d="M540 1400V1500" stroke="#111318" strokeWidth={30}/></g></SV>;
 return {actors:[],car:true,hits:[],focus:[540,1050],key:at(c,.5),
  front:<><SV>{streak}</SV><Actor2 {...d}/>{dash}</>};
};
