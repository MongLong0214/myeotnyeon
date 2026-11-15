// Sedan side view for reenactment kit moves (library prop, 2026-11-16): body with real window holes (a driver placed behind it shows through),
// glass tint, door line, handle, head/tail lights, two wheels with spinning spokes, ground shadow, speed streaks when speed > 0.
// The car faces right; origin = the frame, car spans x 110..1050 at dx 0, wheels touch y ~1750. The caller draws the driver BEFORE this
// (front-most layer is the car) and any person who must stand in front of the car AFTER it.
import React from 'react';
import {INK,S} from '../../Kit';
import {BlurSvg} from '../BLook';
const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
// the front (driver) window in frame coordinates at dx 0, for placing a driver and an arm
export const SEDAN_FRONT_WINDOW={x0:665,x1:925,y0:880,y1:1165,cx:790,cy:1025}; // the whole car is lifted 260 px so the driver stays above the subtitle band (y 1192-1342)
export const Sedan:React.FC<{f:number;dx?:number;speed?:number;spin?:number;bob?:number;tilt?:number;color?:string;sc?:number;ox?:number;oy?:number}>=({f,dx=0,speed=0,spin=0,bob=0,tilt=0,color='#7F9DB8',sc=1,ox=0,oy=0})=>{
 const wheel=(cx:number)=><g key={cx}><circle cx={cx} cy={1650} r={118} fill="#2A2A30" strokeWidth={8}/><circle cx={cx} cy={1650} r={98} fill="#1A1A1E" strokeWidth={6}/>
  <g transform={`rotate(${spin} ${cx} 1650)`}><circle cx={cx} cy={1650} r={44} fill="#9AA0A8" strokeWidth={6}/>{[0,60,120,180,240,300].map(a=><path key={a} d={`M${cx} 1650L${cx+78*Math.cos(a*Math.PI/180)} ${1650+78*Math.sin(a*Math.PI/180)}`} stroke="#6B717A" strokeWidth={10}/>)}</g></g>;
 const streaks=speed>0?[0,1,2,3,4,5].map(k=><path key={k} d={`M${60-((f*(40+60*speed)+k*170)%520)} ${1250+k*70}h${150+60*speed}`} stroke="#FFFFFF" strokeWidth={8} opacity={.55*speed} strokeLinecap="round"/>):null;
 const hole='M475 1110H625V1425H430Z M650 1110H880L945 1425H650Z';
 return <SV><g transform={`translate(${ox} ${oy}) scale(${sc})`}><g transform={`translate(${dx} ${bob-260}) rotate(${tilt} 580 1700)`}>
  <ellipse cx={580} cy={1752} rx={540} ry={26} fill="#000" opacity={.35} stroke="none"/>
  {streaks}
  <path d={`M110 1630V1530Q110 1480 170 1470L330 1445L420 1100Q430 1070 470 1070H860Q900 1070 920 1110L985 1445L1010 1460Q1050 1480 1050 1535V1630Z ${hole}`} fill={color} fillRule="evenodd" strokeWidth={10}/>
  <path d={hole} fill="#BFE3F2" opacity={.2} fillRule="evenodd" strokeWidth={7}/>
  <path d="M645 1440V1630" strokeWidth={6}/><rect x={700} y={1470} width={64} height={16} rx={6} fill="#D8D6CE" strokeWidth={5}/>
  <rect x={1030} y={1488} width={24} height={52} rx={6} fill="#FFE07A" strokeWidth={5}/><rect x={106} y={1488} width={24} height={52} rx={6} fill="#D9382E" strokeWidth={5}/>
  <path d="M110 1600H1050" stroke="#5E7690" strokeWidth={6}/>
  {wheel(300)}{wheel(860)}
 </g></g></SV>;
};
