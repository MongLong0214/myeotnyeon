// q056 (2026-11-16) police-stop moves. The officer is drawn faceless (anonymous); the fall is suggested (a slide and a pose), no injury drawn.
import React from 'react';
import {kf,INK,S} from '../../../Kit';
import {hand} from '../../BActing';
import {BlurSvg} from '../../BLook';
import {POSE,xAt} from '../Actor2';
import {base,at,type ActionFn} from '../Kit3';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
const BOX=(dx:number,bob:number)=><g transform={`translate(${dx} ${bob})`}><path d="M470 1330H1180V1720H470Z" fill="#D8D6CE" strokeWidth={10}/><path d="M470 1330H1180" strokeWidth={12}/><circle cx={700} cy={1730} r={90} fill="#1A1A1E" strokeWidth={10}/><circle cx={700} cy={1730} r={34} fill="#9AA0A8" strokeWidth={6}/></g>;
// the driver at the wheel, head above the door line, road lights streaking past (drunk, flushed, eyes forward)
export const move:ActionFn=(c)=>{
 const bob=3*Math.sin(c.f*.9);
 const d=base(c.A,540,c.light,{s:1.0,y:1450,expr:'serious',eye:[18,0],sit:()=>1,pose:(r,ff)=>{const s=ff-c.t0;r.hands=[[-90,-230+8*Math.sin(s*.3)],[90,-220-8*Math.sin(s*.3)]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.head+=4*Math.sin(s*.15);r.torso+=3*Math.sin(s*.12);}});
 const sp=[0,1,2,3].map(k=><path key={k} d={`M${1200-((c.f*70+k*260)%1500)} ${1400+k*80}h${180}`} stroke="#FFFFFF" strokeWidth={8} opacity={.5}/>);
 return {actors:[d],car:true,front:<SV>{BOX(-220,bob)}{sp}</SV>,hits:[],focus:[540,1100],key:at(c,.5)};
};
