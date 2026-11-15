// shared pieces for the police-stop moves (q056): the driver seated inside the sedan, the faceless officer, the dust of a fall.
import React from 'react';
import {kf} from '../../Kit';
import {hand} from '../BActing';
import {Actor2,POSE,type Actor2Opt} from './Actor2';
import {base,type Ctx} from './Kit3';
import {BlurSvg} from '../BLook';
import {S} from '../../Kit';
export const SV:React.FC<{children:React.ReactNode}>=({children})=><BlurSvg svgProps={S as React.SVGProps<SVGSVGElement>}>{children}</BlurSvg>;
// the driver sits behind the car body: small (s .5) so the head fits the window; wheel hands, head sway = drunk
export const driverIn=(c:Ctx,dx:number,o:{sway?:number;look?:number;expr?:Actor2Opt['expr']}={}):Actor2Opt=>base(c.A,790+dx,c.light,{s:.76,y:1407,expr:o.expr??'angry',eye:[o.look??26,0],
 pose:(r,ff)=>{const s=ff-c.t0;r.hands=[[-140,-330],[-60,-320]];r.handProps=[hand(0,'fist'),hand(1,'fist')];r.head+=(o.sway??0)*Math.sin(s*.25);r.torso+=(o.sway??0)*.5*Math.sin(s*.25+1);}});
// the faceless officer in front of the car, leaning toward the driver window with the right arm inside it
export const officerAt=(c:Ctx,x:number,pose:(r:any,ff:number)=>void,y=1440):Actor2Opt=>base(c.B==='clerk'?'cop':c.B,x,c.light,{s:.95,y,anonymous:true,seed:4,eye:[24,0],pose});
export const reach=(r:any,u=1)=>{r.torso+=20*u;r.head+=-8*u;r.hands=[[230,-405],[300,-385]];r.handProps=[hand(0,'open'),hand(1,'open')];};
export {Actor2,POSE,kf};
