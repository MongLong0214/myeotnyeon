// 4. Reaction cutaway: a 0.3..0.6 s extreme close-up insert of a face reacting. Hard cut in and out (the caller simply renders it
// for those frames instead of the wide shot). Slow creeping push-in for tension, flat colour + halftone backing.
import React from 'react';
import type {Kind} from '../Beasts';
import type {PX} from '../Rig';
import {ExtremeAnimal,XFx,headCenter} from './ExtremeAnimal';
import {INK} from '../Beasts';
import {hs} from './physics';

export const CUT_ZOOM:Record<string,number>={lion:2.05,tiger:2.7,grizzly:2.45,gorilla:3.3};
export const Cutaway:React.FC<{kind:Kind;p:PX;t:number;f:number;fx:XFx;flip?:boolean;zoom?:number;bg?:string;creep?:number;shake?:number;W?:number;H?:number}>=({kind,p,t,f,fx,flip=false,zoom,bg='#F6E7B4',creep=.006,shake=0,W=1080,H=1920})=>{
 const Z=(zoom??CUT_ZOOM[kind]??2.5)*(1+creep*f),hc=headCenter(kind,p,t),fs=flip?-Z:Z,cx=W/2+(hs(f,41)-.5)*shake,cy=H*.47+(hs(f,42)-.5)*shake;
 const dots:React.ReactNode[]=[];for(let j=0;j<24;j++)for(let i=0;i<14;i++){const d=Math.hypot(i-7,j-12)/14;dots.push(<circle key={i+'-'+j} cx={i*80+(j%2)*40} cy={j*80} r={3+9*d*d} fill="#E4CF8E"/>);}
 return <g>
  <rect x={0} y={0} width={W} height={H} fill={bg}/>{dots}
  <ExtremeAnimal kind={kind} x={cx-fs*hc[0]} y={cy-Z*hc[1]} s={Z} flip={flip} p={p} t={t} art fx={fx}/>
  <rect x={0} y={0} width={W} height={H} fill="none" stroke={INK} strokeWidth={26}/>
 </g>;
};
